class_name BrumereSuperTileMaterials
extends RefCounted
## Open, data-driven multi-scale PBR material & CompressedTexture2DArray registry.
## - Reads open `res://assets/world/materials/registry.json` (zero hardcoded central enum limits).
## - Uses Godot native VRAM-compressed CompressedTexture2DArray assets (0 ms CPU PNG decode/mipmap!).
## - Encodes per-material parameters in an open 2D RGBAF Material LUT texture (supports 4,096+ materials
##   via core OpenGL 3.3 / WebGL 2.0 texelFetch — zero CUSTOM vertex attributes, zero fixed vec4[48] cap).

const Finish := preload("res://assets/world/town_finish.gd")
const SHADER_OPAQUE := preload("res://assets/world/shaders/town_finish_array.gdshader")
const SHADER_LEAF := preload("res://assets/world/shaders/leaf_finish_array.gdshader")
const SHADER_TWO_SIDED := preload("res://assets/world/shaders/two_sided_array.gdshader")
const SHADER_EMISSIVE := preload("res://assets/world/shaders/emissive_array.gdshader")
const SHADER_GLASS := preload("res://assets/world/shaders/greenhouse_glass.gdshader")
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


## Semantic surface-context resolver: maps all 98 GLB material stems + asset context into the
## open 41+ physical material library (zero color-swapped clones; authentic material differentiation).
static func resolve_semantic_id(stem: String, asset_id: String, albedo_col: Color) -> String:
	var aid := asset_id.to_lower()
	match stem:
		"brick":
			if aid.contains("station") or aid.contains("mill") or aid.contains("dyehouse") or aid.contains("railway"):
				return "brick_soot_industrial"
			return "brick_aged_kiln"
		"plaster":
			if aid.contains("waterfront") or aid.contains("washhouse") or aid.contains("mill") or aid.contains("boatshop") or aid.contains("dock"):
				return "plaster_weathered_damp"
			return "plaster_lime_warm"
		"stone":
			if aid.contains("waterfront") or aid.contains("bridge") or aid.contains("river") or aid.contains("quay") or aid.contains("deposit-terrain"):
				return "stone_quay_ashlar"
			if aid.contains("garden") or aid.contains("hillside") or aid.contains("terrace") or aid.contains("orchard"):
				return "stone_hillside_rubble"
			if aid.contains("step") or aid.contains("gauge-steps"):
				return "stone_mossy_cobble_step"
			return "stone_civic_dressed"
		"pave":
			if aid.contains("step") or aid.contains("gauge"):
				return "stone_mossy_cobble_step"
			return "pave_flagstone_square"
		"setts":
			return "setts_cobble_street"
		"macadam":
			return "macadam_gravel_lane"
		"roof":
			if aid.contains("washhouse") or aid.contains("shed") or aid.contains("boatyard"):
				return "wood_roof_shingle"
			return "roof_slate_french"
		"clayTile":
			return "roof_clay_terracotta"
		"wood", "outsidewood":
			if aid.contains("skiff") or aid.contains("boat"):
				return "wood_boat_clinker"
			if aid.contains("waterfront") or aid.contains("dock") or aid.contains("boatyard") or aid.contains("washhouse"):
				return "wood_weathered_dock"
			if stem == "outsidewood" or aid.contains("railway") or aid.contains("bridge") or aid.contains("canopy"):
				return "wood_structural_beam"
			return "wood_interior_oak"
		"paint":
			return "wood_painted_shutter"
		"bark":
			if aid.contains("pine"):
				return "bark_conifer_scaly"
			if aid.contains("willow") or aid.contains("blossom") or aid.contains("sage"):
				return "bark_willow_birch"
			return "bark_rough_oak"
		"iron":
			if aid.contains("railway/railway") or aid.contains("-car"):
				return "metal_steel_rail"
			if aid.contains("waterfront-life") or aid.contains("civic-square") or aid.contains("street"):
				return "metal_cast_lamppost"
			return "metal_forged_iron"
		"brass":
			if aid.contains("orbital-fountain") or aid.contains("bridge"):
				return "metal_bronze_verdigris"
			return "metal_brass_polished"
		"zinc":
			return "metal_zinc_standing_seam"
		"ground":
			if aid.contains("garden") or aid.contains("orchard"):
				return "ground_garden_soil"
			if aid.contains("waterfront"):
				return "ground_riverbank_pebble"
			return "ground_meadow_loam"
		"grass":
			return "foliage_meadow_grass"
		"leaf":
			return "foliage_meadow_grass"
		"petal":
			return "foliage_blossom_petal"
		"linen":
			return "fabric_linen_woven"
		"cloth":
			return "fabric_canvas_awning"
		"ceramic":
			return "ceramic_glazed_terracotta"
		"paper":
			if aid.contains("bindery") and albedo_col.get_luminance() < 0.35:
				return "leather_bookbind"
			return "paper_parchment_rag"
		"inner":
			if albedo_col.r > albedo_col.b + 0.08 and albedo_col.get_luminance() < 0.52:
				return "wood_interior_oak"
			return "interior_warm_plaster"
		"springWater":
			return "water_spring_basin"
		"glass":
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
	var mat: Material
	match family:
		"opaque":
			var sm := ShaderMaterial.new()
			sm.shader = SHADER_OPAQUE
			sm.resource_name = "brumere_batched_opaque"
			sm.set_meta("brumere_finish", true)
			sm.set_shader_parameter("base_array", _pbr_base_arr)
			sm.set_shader_parameter("finish_array", _pbr_ormh_arr)
			sm.set_shader_parameter("normal_array", _pbr_norm_arr)
			sm.set_shader_parameter("detail_array", _pbr_detail_arr)
			sm.set_shader_parameter("shelter_map", Finish.SHELTER)
			sm.set_shader_parameter("sky_map", Finish.SKY)
			sm.set_shader_parameter("lamp_map", Finish.LAMPS)
			sm.set_shader_parameter("shift_map", Finish.SHIFTS)
			Finish._bind_room_lights(sm)
			_apply_lut(sm, "opaque")
			mat = sm
		"leaf":
			var sm := ShaderMaterial.new()
			sm.shader = SHADER_LEAF
			sm.resource_name = "brumere_batched_leaf"
			sm.set_meta("brumere_finish", true)
			sm.set_shader_parameter("leaf_array", _leaf_arr)
			sm.set_shader_parameter("shelter_map", Finish.SHELTER)
			sm.set_shader_parameter("sky_map", Finish.SKY)
			sm.set_shader_parameter("lamp_map", Finish.LAMPS)
			sm.set_shader_parameter("shift_map", Finish.SHIFTS)
			mat = sm
		"two_sided":
			var sm := ShaderMaterial.new()
			sm.shader = SHADER_TWO_SIDED
			sm.resource_name = "brumere_batched_twosided"
			sm.set_meta("brumere_finish", true)
			sm.set_shader_parameter("base_array", _pbr_base_arr)
			sm.set_shader_parameter("finish_array", _pbr_ormh_arr)
			sm.set_shader_parameter("normal_array", _pbr_norm_arr)
			sm.set_shader_parameter("shelter_map", Finish.SHELTER)
			sm.set_shader_parameter("sky_map", Finish.SKY)
			sm.set_shader_parameter("lamp_map", Finish.LAMPS)
			sm.set_shader_parameter("shift_map", Finish.SHIFTS)
			Finish._bind_room_lights(sm)
			_apply_lut(sm, "two_sided")
			mat = sm
		"emissive":
			var sm := ShaderMaterial.new()
			sm.shader = SHADER_EMISSIVE
			sm.resource_name = "brumere_batched_emissive"
			sm.set_shader_parameter("pane_base_array", _pane_base_arr)
			sm.set_shader_parameter("pane_em_array", _pane_em_arr)
			_apply_lut(sm, "emissive")
			mat = sm
		"glass":
			var sm := ShaderMaterial.new()
			sm.shader = SHADER_GLASS
			sm.resource_name = "brumere_batched_glass"
			sm.set_shader_parameter("sky_map", Finish.SKY)
			mat = sm
		"sign":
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
