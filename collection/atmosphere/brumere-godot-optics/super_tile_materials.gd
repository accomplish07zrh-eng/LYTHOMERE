class_name BrumereSuperTileMaterials
extends RefCounted
## Open, data-driven multi-scale PBR material & CompressedTexture2DArray registry.
## - Reads open `res://assets/world/materials/registry.json` (zero hardcoded central enum limits).
## - Uses Godot native VRAM-compressed CompressedTexture2DArray assets (0 ms CPU PNG decode/mipmap!).
## - Encodes per-material parameters in an open 2D RGBAF Material LUT texture (supports 4,096+ materials
##   via core OpenGL 3.3 / WebGL 2.0 texelFetch — zero CUSTOM vertex attributes, zero fixed vec4[48] cap).

const Finish := preload("res://assets/world/town_finish.gd")
const Tier := preload("res://assets/world/render_tier.gd")
const SHADER_OPAQUE := preload("res://assets/world/shaders/town_finish_array.gdshader")
const SHADER_OPAQUE_CPU := preload("res://assets/world/shaders/town_finish_array_cpu.gdshader")
const SHADER_LEAF := preload("res://assets/world/shaders/leaf_finish_array.gdshader")
const SHADER_LEAF_CPU := preload("res://assets/world/shaders/leaf_finish_array_cpu.gdshader")
const SHADER_TWO_SIDED := preload("res://assets/world/shaders/two_sided_array.gdshader")
const SHADER_TWO_SIDED_CPU := preload("res://assets/world/shaders/two_sided_array_cpu.gdshader")
const SHADER_EMISSIVE := preload("res://assets/world/shaders/emissive_array.gdshader")
const SHADER_EMISSIVE_CPU := preload("res://assets/world/shaders/emissive_array_cpu.gdshader")
const SHADER_GLASS := preload("res://assets/world/shaders/greenhouse_glass.gdshader")
const SHADER_GLASS_CPU := preload("res://assets/world/shaders/greenhouse_glass_cpu.gdshader")
const SHADER_SIGN := preload("res://assets/world/shaders/town_finish.gdshader")

const REGISTRY_PATH := "res://assets/world/materials/registry.json"
const TEX_DIR := "res://assets/world/textures/"

## Legacy path lookup kept for backward compatibility with unit tests & fallback tools.
const OPAQUE_LAYERS := [
	"", "bark", "brick", "claytile", "ground", "macadam",
	"pave", "plaster", "roof", "setts", "stone", "wood", "zinc",
]

const LEAF_LAYERS := [
	"leafcard-base-color-2.png", # 0
	"flowercard-base-color.png", # 1
	"leafcard-base-color.png",   # 2
]

const PANE_LAYERS := [
	"pane0", "pane1", "pane2", "pane3", "",
]

const ATELIER_TEXTURES := {
	"atelier_bindery": "atelier-bindery-5-45x4-7-base-color.png",
	"atelier_bakery": "atelier-bakery-5-25x4-7-base-color.png",
	"atelier_boatshop": "atelier-boatshop-5-8x4-7-base-color.png",
}

static var _registry: Dictionary = {}
static var _mat_by_id: Dictionary = {}
static var _cache: Dictionary = {}
static var _luts: Dictionary = {}
static var _lut_textures: Dictionary = {}
static var _arrays_built := false
static var _pbr_base_arr: TextureLayered
static var _pbr_ormh_arr: TextureLayered
static var _pbr_norm_arr: TextureLayered
static var _pbr_detail_arr: TextureLayered
static var _leaf_arr: Texture2DArray
static var _pane_base_arr: Texture2DArray
static var _pane_em_arr: Texture2DArray
static var _light_cache_tex: Texture2D
static var _mist_amount := 0.2
static var _light_cache_listeners: Array[ShaderMaterial] = []


static func register_light_cache_material(sm: ShaderMaterial) -> void:
	if sm == null:
		return
	if not _light_cache_listeners.has(sm):
		_light_cache_listeners.append(sm)
	if _light_cache_tex != null:
		sm.set_shader_parameter("world_light_cache", _light_cache_tex)
	sm.set_shader_parameter("mist_amount", _mist_amount)


static func get_light_cache_texture() -> Texture2D:
	return _light_cache_tex


static func set_light_cache_texture(tex: Texture2D, mist_amt: float = -1.0) -> void:
	_light_cache_tex = tex
	if mist_amt >= 0.0:
		_mist_amount = mist_amt
	for fam: String in ["opaque", "leaf", "two_sided"]:
		if _cache.has(fam) and _cache[fam] is ShaderMaterial:
			var sm := _cache[fam] as ShaderMaterial
			if tex != null:
				sm.set_shader_parameter("world_light_cache", tex)
			if mist_amt >= 0.0:
				sm.set_shader_parameter("mist_amount", mist_amt)
	var alive: Array[ShaderMaterial] = []
	for sm in _light_cache_listeners:
		if is_instance_valid(sm):
			alive.append(sm)
			if tex != null:
				sm.set_shader_parameter("world_light_cache", tex)
			if mist_amt >= 0.0:
				sm.set_shader_parameter("mist_amount", mist_amt)
	_light_cache_listeners = alive


static func ensure_registry() -> Dictionary:
	if not _registry.is_empty():
		return _registry
	if FileAccess.file_exists(REGISTRY_PATH):
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(REGISTRY_PATH))
		if parsed is Dictionary and parsed.has("materials"):
			_registry = parsed
			_mat_by_id.clear()
			for entry: Dictionary in _registry["materials"]:
				_mat_by_id[String(entry["id"])] = entry
	return _registry


static func material_spec(mat_id: String) -> Dictionary:
	ensure_registry()
	if _mat_by_id.has(mat_id):
		return _mat_by_id[mat_id]
	return _mat_by_id.get("neutral_solid", {
		"layer": 0, "id": "neutral_solid", "detail_layer": 0,
		"normal_scale": 0.0, "default_roughness": 0.85, "default_metallic": 0.0,
		"water_absorb": 0.96, "snow_retention": 1.08, "polish": 0.0,
	})


static func registry_material_count() -> int:
	ensure_registry()
	return _mat_by_id.size()


## Semantic surface-context resolver (Rev-3): maps all 98+ GLB material stems, district/lot identity,
## and architectural context across the open 128-layer physical PBR material library (zero color-swapped clones).
static func resolve_semantic_id(stem: String, asset_id: String, albedo_col: Color) -> String:
	var aid := asset_id.to_lower()
	var lum := albedo_col.get_luminance()
	var lot_hash := absi(aid.hash())
	match stem:
		"brick":
			if aid.contains("bakery"):
				return "brick_bakery_oven"
			if aid.contains("station") or aid.contains("railway") or aid.contains("bore"):
				return "brick_station_arch"
			if aid.contains("kiln") or aid.contains("dyehouse"):
				return "brick_chimney_charred"
			if aid.contains("mill"):
				return "brick_soot_industrial"
			if aid.contains("waterfront") or aid.contains("dock") or aid.contains("washhouse") or aid.contains("wharf") or aid.contains("landing"):
				return "brick_riverbank_damp"
			if aid.contains("courtyard") or aid.contains("square"):
				return "brick_herringbone_paver"
			if aid.contains("garden") or aid.contains("orchard"):
				return "brick_garden_wall"
			if aid.contains("cellar"):
				return "brick_cellar_vault"
			if aid.contains("cottage") or aid.contains("timber"):
				return "brick_limewashed_cottage"
			if aid.contains("hall") or aid.contains("court-house") or aid.contains("mansard"):
				return "brick_flemish_bond"
			if aid.contains("dutch") or aid.contains("gable-lodge"):
				return "brick_terracotta_roman"
			if aid.contains("weavers"):
				return "brick_moss_mortar"
			if lum > 0.62:
				return "brick_glazed_trim"
			return "brick_aged_kiln"
		"plaster":
			if aid.contains("timber"):
				return "plaster_timber_infill"
			if aid.contains("waterfront") or aid.contains("washhouse") or aid.contains("mill") or aid.contains("boatshop") or aid.contains("dock"):
				return "plaster_quay_salt" if (lot_hash & 1) == 0 else "plaster_weathered_damp"
			if aid.contains("hall") or aid.contains("gallery") or aid.contains("readingroom") or aid.contains("mansard"):
				return "plaster_civic_fresco" if lum > 0.55 else "plaster_venetian_smooth"
			if aid.contains("atelier") or aid.contains("bindery") or aid.contains("bakery") or aid.contains("tearoom"):
				return "plaster_atelier_dry"
			if aid.contains("cellar"):
				return "plaster_cellar_lime"
			if aid.contains("garden") or aid.contains("orchard") or aid.contains("terrace"):
				return "plaster_moss_plinth" if lum < 0.50 else "plaster_sun_bleached"
			if aid.contains("cottage") or aid.contains("workshop"):
				return "plaster_trowel_coarse" if (lot_hash % 3) == 0 else "plaster_cracked_alley"
			if albedo_col.r > albedo_col.b + 0.08:
				return "plaster_ochre_wash"
			if aid.contains("cornice") or aid.contains("bay") or aid.contains("dutch"):
				return "plaster_cornice_molding" if (lot_hash % 4) == 0 else "plaster_lime_warm"
			return "plaster_lime_warm"
		"stone":
			if aid.contains("orbital-fountain"):
				return "stone_fountain_travertine"
			if aid.contains("arch-bridge") or aid.contains("railway"):
				return "stone_bridge_voussoir" if lum > 0.44 else "masonry_arch_keystone"
			if aid.contains("bridge"):
				return "stone_river_retaining"
			if aid.contains("waterfront") or aid.contains("quay") or aid.contains("wharf") or aid.contains("landing") or aid.contains("deposit-terrain"):
				return "stone_quay_ashlar" if lum > 0.38 else "stone_river_retaining"
			if aid.contains("step") or aid.contains("gauge-steps"):
				return "stone_mossy_cobble_step"
			if aid.contains("garden") or aid.contains("orchard"):
				return "stone_garden_drywall"
			if aid.contains("hillside") or aid.contains("terrace") or aid.contains("bore"):
				return "stone_hillside_rubble"
			if aid.contains("civic-square") or aid.contains("hall") or aid.contains("gallery"):
				return "stone_monument_fluted" if lum > 0.60 else "stone_civic_dressed"
			if aid.contains("street") or aid.contains("route"):
				return "stone_granite_kerb"
			if lum < 0.34:
				return "stone_slate_plinth"
			return "stone_limestone_carved" if (lot_hash & 1) == 0 else "stone_civic_dressed"
		"pave":
			if aid.contains("step") or aid.contains("gauge"):
				return "stone_mossy_cobble_step"
			if aid.contains("civic-square") or aid.contains("fountain"):
				return "pave_radial_plaza"
			if aid.contains("waterfront") or aid.contains("wharf") or aid.contains("landing") or aid.contains("dock"):
				return "pave_herringbone_quay"
			return "pave_flagstone_square"
		"setts":
			if aid.contains("route") or aid.contains("bridge"):
				return "setts_worn_wheelrut"
			if aid.contains("waterfront") or aid.contains("gutter"):
				return "stone_cobble_gutter"
			return "setts_cobble_street"
		"macadam":
			if aid.contains("railway") or aid.contains("station"):
				return "ground_ballast_crushed"
			return "macadam_gravel_lane"
		"roof":
			if aid.contains("washhouse") or aid.contains("shed") or aid.contains("boatyard") or aid.contains("boatshop"):
				return "roof_shingle_aged" if (lot_hash & 1) == 0 else "wood_roof_shingle"
			if aid.contains("station") or aid.contains("canopy"):
				return "roof_tar_felt"
			if aid.contains("mansard") or aid.contains("hall") or aid.contains("gallery") or aid.contains("cornerinn"):
				return "roof_slate_diamond"
			if aid.contains("mill") or aid.contains("waterfront") or aid.contains("cottage"):
				return "roof_slate_mossy"
			if aid.contains("glasshouse") or aid.contains("gaugehouse"):
				return "roof_copper_seam"
			return "roof_slate_french"
		"clayTile":
			if aid.contains("kiln") or aid.contains("bakery") or aid.contains("inn"):
				return "roof_clay_barrel"
			if aid.contains("waterfront") or aid.contains("mill") or aid.contains("cottage"):
				return "roof_clay_weathered"
			if (lot_hash % 3) == 0:
				return "roof_pantile_ridge"
			return "roof_clay_terracotta"
		"wood", "outsidewood":
			if aid.contains("-car"):
				return "wood_lacquer_coach"
			if aid.contains("skiff") or aid.contains("boat"):
				return "wood_boat_clinker"
			if aid.contains("mill-wheel") or aid.contains("mill"):
				return "wood_mill_waterwheel"
			if aid.contains("railway") or aid.contains("station"):
				return "wood_railway_sleeper"
			if aid.contains("bridge"):
				return "wood_bridge_decking"
			if aid.contains("dock") or aid.contains("wharf") or aid.contains("landing") or aid.contains("washhouse"):
				return "wood_weathered_dock"
			if aid.contains("bakery"):
				return "wood_bakery_counter"
			if aid.contains("bindery") or aid.contains("readingroom"):
				return "wood_bindery_shelf"
			if aid.contains("garden") or aid.contains("orchard"):
				return "wood_fencing_split"
			if aid.contains("square") or aid.contains("waterfront-life"):
				return "wood_bench_slats" if lum > 0.35 else "wood_barrel_stave"
			if aid.contains("markethall") or aid.contains("warehouse") or aid.contains("workshop"):
				return "wood_crate_stenciled"
			if aid.contains("gallery") or aid.contains("hall") or aid.contains("tearoom"):
				return "wood_parquet_chevron" if lum > 0.42 else "wood_wainscot_panel"
			if stem == "outsidewood" or aid.contains("canopy") or aid.contains("timber"):
				return "wood_structural_beam"
			return "wood_interior_oak"
		"paint":
			if aid.contains("-car"):
				return "wood_lacquer_coach"
			if aid.contains("sign") or aid.contains("station"):
				return "wood_signboard_carved"
			return "wood_painted_shutter"
		"bark":
			if aid.contains("pine"):
				return "bark_conifer_scaly"
			if aid.contains("willow") or aid.contains("blossom") or aid.contains("sage"):
				return "bark_willow_birch"
			return "bark_rough_oak"
		"iron":
			if aid.contains("leading-car"):
				return "metal_boiler_black"
			if aid.contains("railway/railway") or aid.contains("-car"):
				return "metal_steel_rail"
			if aid.contains("bridge") or aid.contains("truss"):
				return "metal_riveted_girder"
			if aid.contains("dock") or aid.contains("wharf") or aid.contains("boatyard"):
				return "metal_anchor_rusted"
			if aid.contains("waterfront-life") or aid.contains("civic-square") or aid.contains("street"):
				return "metal_cast_lamppost"
			if aid.contains("bakery") or aid.contains("tearoom"):
				return "metal_tinned_canister"
			return "metal_forged_iron"
		"brass":
			if aid.contains("orbital-fountain") or aid.contains("bridge"):
				return "metal_bronze_verdigris"
			if aid.contains("clock") or aid.contains("gauge") or aid.contains("station"):
				return "metal_clockwork_gilt"
			if aid.contains("waterfront") or aid.contains("boat"):
				return "metal_copper_oxidized"
			if aid.contains("atelier") or aid.contains("bindery"):
				return "metal_pewter_aged"
			return "metal_brass_polished"
		"zinc":
			if aid.contains("shed") or aid.contains("workshop") or aid.contains("dyehouse"):
				return "metal_galvanized_sheet"
			if aid.contains("signal") or aid.contains("station"):
				return "metal_enamel_sign"
			if aid.contains("mill") or aid.contains("washhouse"):
				return "roof_lead_flashing"
			return "metal_zinc_standing_seam"
		"ground":
			if aid.contains("railway"):
				return "ground_ballast_crushed"
			if aid.contains("orchard"):
				return "ground_orchard_mulch"
			if aid.contains("garden"):
				return "ground_garden_soil"
			if aid.contains("waterfront") or aid.contains("landing"):
				return "ground_silt_sandbank" if lum > 0.45 else "ground_riverbank_pebble"
			if aid.contains("hillside") or aid.contains("bore"):
				return "ground_hillside_scree"
			if aid.contains("street") or aid.contains("route") or aid.contains("courtyard"):
				return "ground_cobble_dirt"
			if aid.contains("mill") or aid.contains("washhouse"):
				return "ground_moss_carpet"
			return "ground_meadow_loam"
		"grass":
			return "foliage_meadow_grass"
		"leaf":
			if aid.contains("wall") or aid.contains("garden") or aid.contains("courtyard"):
				return "foliage_ivy_wall"
			return "foliage_meadow_grass"
		"petal":
			return "foliage_blossom_petal"
		"linen":
			if aid.contains("boat") or aid.contains("sail"):
				return "fabric_sailcloth_stitched"
			return "fabric_linen_woven"
		"cloth":
			if aid.contains("bakery") or aid.contains("tearoom") or aid.contains("inn") or aid.contains("markethall"):
				return "fabric_awning_striped"
			if aid.contains("mill") or aid.contains("dock") or aid.contains("wharf"):
				return "fabric_burlap_sack"
			if aid.contains("gallery") or aid.contains("hall") or aid.contains("readingroom"):
				return "fabric_wool_tapestry"
			return "fabric_canvas_awning"
		"ceramic":
			if aid.contains("bakery") or aid.contains("tearoom") or aid.contains("washhouse"):
				return "ceramic_porcelain_tile"
			if aid.contains("kiln") or aid.contains("dyehouse") or aid.contains("garden"):
				return "ceramic_stoneware_jug"
			return "ceramic_glazed_terracotta"
		"paper":
			if aid.contains("bindery") and lum < 0.35:
				return "leather_tooled_folio" if (lot_hash & 1) == 0 else "leather_bookbind"
			if aid.contains("bindery") or aid.contains("readingroom"):
				return "paper_ledger_lined"
			if aid.contains("boatshop") or aid.contains("atelier"):
				return "paper_blueprint_laid"
			return "paper_parchment_rag"
		"inner":
			if albedo_col.r > albedo_col.b + 0.08 and lum < 0.52:
				return "wood_interior_oak"
			return "interior_warm_plaster"
		"springWater":
			if aid.contains("mill"):
				return "water_millrace_foam"
			return "water_spring_basin"
		"glass":
			if aid.contains("atelier") or aid.contains("gallery") or aid.contains("bindery") or aid.contains("glasshouse"):
				return "glass_leaded_atelier"
			return "glass_frosted_pane"
	return "neutral_solid"


static func load_luts(luts: Dictionary) -> void:
	_luts = luts
	_lut_textures.clear()
	for fam: String in ["opaque", "two_sided", "emissive"]:
		if _cache.has(fam) and _cache[fam] is ShaderMaterial:
			_apply_lut(_cache[fam] as ShaderMaterial, fam)


static func _build_lut_texture(fam: String) -> ImageTexture:
	if _lut_textures.has(fam):
		return _lut_textures[fam]
	var entry: Dictionary = _luts.get(fam, {})
	var src0: Array = entry.get("c0", [])
	var src1: Array = entry.get("c1", [])
	var src2: Array = entry.get("c2", [])
	var count := maxi(1, src0.size())
	var rows := 3 if not src2.is_empty() else 2
	var floats := PackedFloat32Array()
	floats.resize(count * rows * 4)
	for i in src0.size():
		var v0: Array = src0[i]
		var o0 := i * 4
		floats[o0] = float(v0[0]); floats[o0 + 1] = float(v0[1]); floats[o0 + 2] = float(v0[2]); floats[o0 + 3] = float(v0[3])
	for i in mini(count, src1.size()):
		var v1: Array = src1[i]
		var o1 := (count + i) * 4
		floats[o1] = float(v1[0]); floats[o1 + 1] = float(v1[1]); floats[o1 + 2] = float(v1[2]); floats[o1 + 3] = float(v1[3])
	if rows >= 3:
		for i in mini(count, src2.size()):
			var v2: Array = src2[i]
			var o2 := (count * 2 + i) * 4
			floats[o2] = float(v2[0]); floats[o2 + 1] = float(v2[1]); floats[o2 + 2] = float(v2[2]); floats[o2 + 3] = float(v2[3])
	var img := Image.create_from_data(count, rows, false, Image.FORMAT_RGBAF, floats.to_byte_array())
	var tex := ImageTexture.create_from_image(img)
	_lut_textures[fam] = tex
	return tex


static func _apply_lut(sm: ShaderMaterial, fam: String) -> void:
	if not _luts.has(fam):
		return
	if fam == "emissive":
		# Emissive family stays small (<24 slots); keep uniform array compatibility cleanly.
		var entry: Dictionary = _luts[fam]
		var cap := 24
		var c0 := PackedVector4Array()
		var c1 := PackedVector4Array()
		c0.resize(cap)
		c1.resize(cap)
		var src0: Array = entry.get("c0", [])
		var src1: Array = entry.get("c1", [])
		for i in mini(cap, src0.size()):
			var v: Array = src0[i]
			c0[i] = Vector4(float(v[0]), float(v[1]), float(v[2]), float(v[3]))
		for i in mini(cap, src1.size()):
			var v: Array = src1[i]
			c1[i] = Vector4(float(v[0]), float(v[1]), float(v[2]), float(v[3]))
		sm.set_shader_parameter("mat_c0", c0)
		sm.set_shader_parameter("mat_c1", c1)
	else:
		# Open unlimited 2D RGBAF Material LUT texture (texelFetch, core OpenGL 3.3 / WebGL 2.0!)
		var tex := _build_lut_texture(fam)
		sm.set_shader_parameter("mat_lut", tex)
		sm.set_shader_parameter("mat_lut_count", tex.get_width())


static func opaque_layer_for_path(tex_path: String) -> int:
	if tex_path.is_empty():
		return 0
	var fname := tex_path.get_file()
	for i in range(1, OPAQUE_LAYERS.size()):
		if fname == OPAQUE_LAYERS[i] + "-base-color.png":
			return i
	return -1


static func leaf_layer_for_path(tex_path: String) -> int:
	var fname := tex_path.get_file()
	for i in LEAF_LAYERS.size():
		if fname == LEAF_LAYERS[i]:
			return i
	return 0


static func two_sided_layer_for_path(tex_path: String) -> int:
	if tex_path.is_empty():
		return 0
	if tex_path.get_file() == "linen-base-color.png":
		return 1
	return 0


static func emissive_slot_for_name(mat_name: String) -> int:
	match mat_name:
		"pane0": return 0
		"pane1": return 1
		"pane2": return 2
		"pane3": return 3
		"lit0": return 4
		"lit1": return 5
		"lit2": return 6
		"lit3": return 7
		"lamp": return 8
		"oven-glow", "coach-lamp-0", "coach-lamp-1", "coach-lamp-2", "redLens": return 9
	return -1


static func atelier_family_for_path(tex_path: String) -> String:
	var fname := tex_path.get_file()
	for fam: String in ATELIER_TEXTURES:
		if fname == ATELIER_TEXTURES[fam]:
			return fam
	return ""


static func material(family: String) -> Material:
	if _cache.has(family):
		return _cache[family]
	_ensure_arrays()
	var use_fast_tier := Tier.is_cpu() or Tier.is_igpu()
	var mat: Material
	match family:
		"opaque":
			var sm := ShaderMaterial.new()
			sm.shader = SHADER_OPAQUE_CPU if use_fast_tier else SHADER_OPAQUE
			sm.resource_name = "brumere_batched_opaque"
			sm.set_meta("brumere_finish", true)
			sm.set_shader_parameter("base_array", _pbr_base_arr)
			sm.set_shader_parameter("shelter_map", Finish.SHELTER)
			if not use_fast_tier:
				sm.set_shader_parameter("finish_array", _pbr_ormh_arr)
				sm.set_shader_parameter("normal_array", _pbr_norm_arr)
				sm.set_shader_parameter("detail_array", _pbr_detail_arr)
				sm.set_shader_parameter("sky_map", Finish.SKY)
				sm.set_shader_parameter("lamp_map", Finish.LAMPS)
				sm.set_shader_parameter("shift_map", Finish.SHIFTS)
				sm.set_shader_parameter("baked_gi_map", Finish.BAKED_GI)
				Finish._bind_room_lights(sm)
			else:
				if _light_cache_tex != null:
					sm.set_shader_parameter("world_light_cache", _light_cache_tex)
				sm.set_shader_parameter("mist_amount", _mist_amount)
			_apply_lut(sm, "opaque")
			mat = sm
		"leaf":
			var sm := ShaderMaterial.new()
			sm.shader = SHADER_LEAF_CPU if use_fast_tier else SHADER_LEAF
			sm.resource_name = "brumere_batched_leaf"
			sm.set_meta("brumere_finish", true)
			sm.set_shader_parameter("leaf_array", _leaf_arr)
			if not use_fast_tier:
				sm.set_shader_parameter("shelter_map", Finish.SHELTER)
				sm.set_shader_parameter("sky_map", Finish.SKY)
				sm.set_shader_parameter("lamp_map", Finish.LAMPS)
				sm.set_shader_parameter("shift_map", Finish.SHIFTS)
			else:
				if _light_cache_tex != null:
					sm.set_shader_parameter("world_light_cache", _light_cache_tex)
				sm.set_shader_parameter("mist_amount", _mist_amount)
			mat = sm
		"two_sided":
			var sm := ShaderMaterial.new()
			sm.shader = SHADER_TWO_SIDED_CPU if use_fast_tier else SHADER_TWO_SIDED
			sm.resource_name = "brumere_batched_twosided"
			sm.set_meta("brumere_finish", true)
			sm.set_shader_parameter("base_array", _pbr_base_arr)
			if not use_fast_tier:
				sm.set_shader_parameter("finish_array", _pbr_ormh_arr)
				sm.set_shader_parameter("normal_array", _pbr_norm_arr)
				sm.set_shader_parameter("shelter_map", Finish.SHELTER)
				sm.set_shader_parameter("sky_map", Finish.SKY)
				sm.set_shader_parameter("lamp_map", Finish.LAMPS)
				sm.set_shader_parameter("shift_map", Finish.SHIFTS)
				Finish._bind_room_lights(sm)
			else:
				if _light_cache_tex != null:
					sm.set_shader_parameter("world_light_cache", _light_cache_tex)
				sm.set_shader_parameter("mist_amount", _mist_amount)
			_apply_lut(sm, "two_sided")
			mat = sm
		"emissive":
			var sm := ShaderMaterial.new()
			sm.shader = SHADER_EMISSIVE_CPU if use_fast_tier else SHADER_EMISSIVE
			sm.resource_name = "brumere_batched_emissive"
			sm.set_shader_parameter("pane_base_array", _pane_base_arr)
			sm.set_shader_parameter("pane_emissive_array", _pane_em_arr)
			_apply_lut(sm, "emissive")
			mat = sm
		"glass":
			var sm := ShaderMaterial.new()
			sm.shader = SHADER_GLASS_CPU if use_fast_tier else SHADER_GLASS
			sm.resource_name = "brumere_batched_glass"
			if not use_fast_tier:
				sm.set_shader_parameter("sky_map", Finish.SKY)
			mat = sm
		"sign":
			if use_fast_tier:
				var bm := StandardMaterial3D.new()
				bm.resource_name = "brumere_batched_sign"
				bm.albedo_texture = load(TEX_DIR + "sign-base-color.png")
				bm.vertex_color_use_as_albedo = true
				bm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				mat = bm
			else:
				var sm := ShaderMaterial.new()
				sm.shader = SHADER_SIGN
				sm.resource_name = "brumere_batched_sign"
				sm.set_meta("brumere_finish", true)
				sm.set_shader_parameter("base_map", load(TEX_DIR + "sign-base-color.png"))
				sm.set_shader_parameter("base_tint", Color.WHITE)
				sm.set_shader_parameter("finish", Vector4(0.86, 0.0, 0.5, 0.0))
				sm.set_shader_parameter("settlement", Vector2(0.96, 1.08))
				sm.set_shader_parameter("shelter_map", Finish.SHELTER)
				sm.set_shader_parameter("sky_map", Finish.SKY)
				sm.set_shader_parameter("lamp_map", Finish.LAMPS)
				sm.set_shader_parameter("shift_map", Finish.SHIFTS)
				Finish._bind_room_lights(sm)
				mat = sm
		"civic_lamp":
			var bm := StandardMaterial3D.new()
			bm.resource_name = "brumere_batched_civic_lamp"
			bm.albedo_texture = load(TEX_DIR + "reflected-civic-lamplight-base-color.png")
			bm.vertex_color_use_as_albedo = true
			bm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			bm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			bm.cull_mode = BaseMaterial3D.CULL_DISABLED
			mat = bm
		"coach_glass_0", "coach_glass_1", "coach_glass_2":
			var car := family.get_slice("_", 2).to_int()
			var sm := ShaderMaterial.new()
			sm.shader = Finish.COACH_GLASS
			sm.resource_name = "coach-glazing-%d" % car
			sm.set_shader_parameter("car_number", float(car))
			sm.set_shader_parameter("shelter_map", Finish.SHELTER)
			sm.set_shader_parameter("saloon_tint", Finish.COACH_COLORS[car])
			mat = sm
		_:
			if ATELIER_TEXTURES.has(family):
				var sm := ShaderMaterial.new()
				sm.shader = SHADER_SIGN
				sm.resource_name = family
				sm.set_meta("brumere_finish", true)
				sm.set_shader_parameter("base_map", load(TEX_DIR + ATELIER_TEXTURES[family]))
				sm.set_shader_parameter("base_tint", Color.WHITE)
				sm.set_shader_parameter("finish", Vector4(0.88, 0.0, 0.5, 0.0))
				sm.set_shader_parameter("settlement", Vector2(0.96, 1.08))
				sm.set_shader_parameter("shelter_map", Finish.SHELTER)
				sm.set_shader_parameter("sky_map", Finish.SKY)
				sm.set_shader_parameter("lamp_map", Finish.LAMPS)
				sm.set_shader_parameter("shift_map", Finish.SHIFTS)
				Finish._bind_room_lights(sm)
				mat = sm
	if mat != null:
		_cache[family] = mat
	return mat


static func _load_native_array(path: String) -> TextureLayered:
	if not ResourceLoader.exists(path):
		return null
	var res := load(path)
	if res is TextureLayered:
		return res as TextureLayered
	return null


static func _ensure_arrays() -> void:
	if _arrays_built:
		return
	_arrays_built = true
	var reg := ensure_registry()
	var arrs: Dictionary = reg.get("arrays", {})
	# Zero-CPU-cost GPU-compressed CompressedTexture2DArray fast path!
	_pbr_base_arr = _load_native_array(String(arrs.get("base", "")))
	_pbr_ormh_arr = _load_native_array(String(arrs.get("ormh", "")))
	_pbr_norm_arr = _load_native_array(String(arrs.get("normal", "")))
	_pbr_detail_arr = _load_native_array(String(arrs.get("detail", "")))

	var white := _solid_image(256, Color(1.0, 1.0, 1.0, 1.0))
	var flat_norm := _solid_image(256, Color(0.5, 0.5, 1.0, 1.0))
	if _pbr_base_arr == null or _pbr_ormh_arr == null or _pbr_norm_arr == null:
		# Graceful fallback if Godot editor/CLI hasn't imported the new array sheets yet
		var ob: Array[Image] = [white]
		var oo: Array[Image] = [white]
		var on: Array[Image] = [flat_norm]
		for i in range(1, OPAQUE_LAYERS.size()):
			var prefix: String = OPAQUE_LAYERS[i]
			ob.append(_load_layer_image(TEX_DIR + prefix + "-base-color.png", 256, white))
			oo.append(_load_layer_image(TEX_DIR + prefix + "-roughness-metallic.png", 256, white))
			on.append(_load_layer_image(TEX_DIR + prefix + "-normal.png", 256, flat_norm))
		_pbr_base_arr = _make_array(ob)
		_pbr_ormh_arr = _make_array(oo)
		_pbr_norm_arr = _make_array(on)
	if _pbr_detail_arr == null:
		_pbr_detail_arr = _make_array([flat_norm, flat_norm, flat_norm, flat_norm])

	var lf: Array[Image] = []
	for fname: String in LEAF_LAYERS:
		lf.append(_load_layer_image(TEX_DIR + fname, 256, white))
	_leaf_arr = _make_array(lf)

	var pb: Array[Image] = []
	var pe: Array[Image] = []
	for i in range(4):
		var pfx: String = PANE_LAYERS[i]
		pb.append(_load_layer_image(TEX_DIR + pfx + "-base-color.png", 256, white))
		pe.append(_load_layer_image(TEX_DIR + pfx + "-emission.png", 256, white))
	pb.append(white)
	pe.append(white)
	_pane_base_arr = _make_array(pb)
	_pane_em_arr = _make_array(pe)


static func _solid_image(dim: int, color: Color) -> Image:
	var im := Image.create(dim, dim, true, Image.FORMAT_RGBA8)
	im.fill(color)
	im.generate_mipmaps()
	return im


static func _load_layer_image(path: String, dim: int, fallback: Image) -> Image:
	var tex := load(path) as Texture2D
	if tex == null:
		return fallback.duplicate()
	var im := tex.get_image()
	if im == null:
		return fallback.duplicate()
	if im.is_compressed():
		im.decompress()
	if im.get_format() != Image.FORMAT_RGBA8:
		im.convert(Image.FORMAT_RGBA8)
	if im.get_width() != dim or im.get_height() != dim:
		im.resize(dim, dim, Image.INTERPOLATE_LANCZOS)
	if not im.has_mipmaps():
		im.generate_mipmaps()
	return im


static func _make_array(imgs: Array[Image]) -> Texture2DArray:
	var arr := Texture2DArray.new()
	var err := arr.create_from_images(imgs)
	if err != OK:
		push_error("BrumereSuperTileMaterials: Texture2DArray create failed err=%d" % err)
	return arr
