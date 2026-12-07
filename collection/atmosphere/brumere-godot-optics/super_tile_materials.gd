class_name BrumereSuperTileMaterials
extends RefCounted
## Canonical material & Texture2DArray registry for Spatial Super-Tiles and baked dynamic rigid assets.
## Uses UV2 material LUTs (zero CUSTOM vertex attributes) for 100% OpenGL 3.3 / WebGL 2.0 fidelity.

const Finish := preload("res://assets/world/town_finish.gd")
const SHADER_OPAQUE := preload("res://assets/world/shaders/town_finish_array.gdshader")
const SHADER_LEAF := preload("res://assets/world/shaders/leaf_finish_array.gdshader")
const SHADER_TWO_SIDED := preload("res://assets/world/shaders/two_sided_array.gdshader")
const SHADER_EMISSIVE := preload("res://assets/world/shaders/emissive_array.gdshader")
const SHADER_GLASS := preload("res://assets/world/shaders/greenhouse_glass.gdshader")
const SHADER_SIGN := preload("res://assets/world/shaders/town_finish.gdshader")

## Layer 0 = untextured solid; layers 1..12 = all 256x256 PBR world textures.
const OPAQUE_LAYERS := [
	"",          # 0: solid white / flat normal
	"bark",      # 1
	"brick",     # 2
	"claytile",  # 3
	"ground",    # 4
	"macadam",   # 5
	"pave",      # 6
	"plaster",   # 7
	"roof",      # 8
	"setts",     # 9
	"stone",     # 10
	"wood",      # 11
	"zinc",      # 12
]

const LEAF_LAYERS := [
	"leafcard-base-color-2.png", # 0
	"flowercard-base-color.png", # 1
	"leafcard-base-color.png",   # 2 (128x128 -> resized cleanly to 256x256)
]

const TWO_SIDED_LAYERS := [
	"",      # 0: solid white / flat normal
	"linen", # 1
]

const PANE_LAYERS := [
	"pane0", # 0
	"pane1", # 1
	"pane2", # 2
	"pane3", # 3
	"",      # 4: solid white for lit0..3, lamp, and fixed emissives
]

const ATELIER_TEXTURES := {
	"atelier_bindery": "atelier-bindery-5-45x4-7-base-color.png",
	"atelier_bakery": "atelier-bakery-5-25x4-7-base-color.png",
	"atelier_boatshop": "atelier-boatshop-5-8x4-7-base-color.png",
}

const TEX_DIR := "res://assets/world/textures/"

static var _cache: Dictionary = {}
static var _luts: Dictionary = {}
static var _arrays_built := false
static var _opaque_base_arr: Texture2DArray
static var _opaque_orm_arr: Texture2DArray
static var _opaque_norm_arr: Texture2DArray
static var _leaf_arr: Texture2DArray
static var _twosided_base_arr: Texture2DArray
static var _twosided_orm_arr: Texture2DArray
static var _twosided_norm_arr: Texture2DArray
static var _pane_base_arr: Texture2DArray
static var _pane_em_arr: Texture2DArray


static func load_luts(luts: Dictionary) -> void:
	_luts = luts
	for fam: String in ["opaque", "two_sided", "emissive"]:
		if _cache.has(fam) and _cache[fam] is ShaderMaterial:
			_apply_lut(_cache[fam] as ShaderMaterial, fam)


static func _apply_lut(sm: ShaderMaterial, fam: String) -> void:
	if not _luts.has(fam):
		return
	var entry: Dictionary = _luts[fam]
	var cap := 48 if fam == "opaque" else 24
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
			sm.set_shader_parameter("base_array", _opaque_base_arr)
			sm.set_shader_parameter("finish_array", _opaque_orm_arr)
			sm.set_shader_parameter("normal_array", _opaque_norm_arr)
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
			sm.set_shader_parameter("leaf_array", _leaf_arr)
			sm.set_shader_parameter("shelter_map", Finish.SHELTER)
			sm.set_shader_parameter("sky_map", Finish.SKY)
			sm.set_shader_parameter("lamp_map", Finish.LAMPS)
			sm.set_shader_parameter("shift_map", Finish.SHIFTS)
			mat = sm
		"two_sided":
			var sm := ShaderMaterial.new()
			sm.shader = SHADER_TWO_SIDED
			sm.resource_name = "brumere_batched_two_sided"
			sm.set_meta("brumere_finish", true)
			sm.set_shader_parameter("base_array", _twosided_base_arr)
			sm.set_shader_parameter("finish_array", _twosided_orm_arr)
			sm.set_shader_parameter("normal_array", _twosided_norm_arr)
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
			sm.set_meta("brumere_finish", true)
			sm.set_shader_parameter("pane_base_array", _pane_base_arr)
			sm.set_shader_parameter("pane_emissive_array", _pane_em_arr)
			_apply_lut(sm, "emissive")
			mat = sm
		"sign":
			var sm := ShaderMaterial.new()
			sm.shader = SHADER_SIGN
			sm.resource_name = "brumere_batched_sign"
			sm.set_meta("brumere_finish", true)
			sm.set_shader_parameter("base_map", load(TEX_DIR + "sign-base-color.png"))
			sm.set_shader_parameter("base_tint", Color.WHITE)
			sm.set_shader_parameter("finish", Vector4(0.84, 0.0, 0.5, 0.0))
			sm.set_shader_parameter("settlement", Vector2(0.96, 1.08))
			sm.set_shader_parameter("shelter_map", Finish.SHELTER)
			sm.set_shader_parameter("sky_map", Finish.SKY)
			sm.set_shader_parameter("lamp_map", Finish.LAMPS)
			sm.set_shader_parameter("shift_map", Finish.SHIFTS)
			Finish._bind_room_lights(sm)
			mat = sm
		"glass":
			var sm := ShaderMaterial.new()
			sm.shader = SHADER_GLASS
			sm.resource_name = "brumere_batched_glass"
			sm.set_meta("brumere_finish", true)
			sm.set_shader_parameter("sky_map", Finish.SKY)
			mat = sm
		"civic_lamp":
			var std := StandardMaterial3D.new()
			std.resource_name = "Reflected civic lamplight"
			std.vertex_color_use_as_albedo = true
			std.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			std.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			std.cull_mode = BaseMaterial3D.CULL_DISABLED
			std.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
			std.albedo_texture = load(TEX_DIR + "reflected-civic-lamplight-base-color.png")
			mat = std
		"coach_glass_0", "coach_glass_1", "coach_glass_2":
			var car := int(family.get_slice("_", 2))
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


static func _ensure_arrays() -> void:
	if _arrays_built:
		return
	_arrays_built = true
	var white := _solid_image(256, Color(1.0, 1.0, 1.0, 1.0))
	var flat_norm := _solid_image(256, Color(0.5, 0.5, 1.0, 1.0))

	var ob: Array[Image] = [white]
	var oo: Array[Image] = [white]
	var on: Array[Image] = [flat_norm]
	for i in range(1, OPAQUE_LAYERS.size()):
		var prefix: String = OPAQUE_LAYERS[i]
		ob.append(_load_layer_image(TEX_DIR + prefix + "-base-color.png", 256, white))
		oo.append(_load_layer_image(TEX_DIR + prefix + "-roughness-metallic.png", 256, white))
		on.append(_load_layer_image(TEX_DIR + prefix + "-normal.png", 256, flat_norm))
	_opaque_base_arr = _make_array(ob)
	_opaque_orm_arr = _make_array(oo)
	_opaque_norm_arr = _make_array(on)

	var lf: Array[Image] = []
	for fname: String in LEAF_LAYERS:
		lf.append(_load_layer_image(TEX_DIR + fname, 256, white))
	_leaf_arr = _make_array(lf)

	var tb: Array[Image] = [white, _load_layer_image(TEX_DIR + "linen-base-color.png", 256, white)]
	var to: Array[Image] = [white, _load_layer_image(TEX_DIR + "linen-roughness-metallic.png", 256, white)]
	var tn: Array[Image] = [flat_norm, _load_layer_image(TEX_DIR + "linen-normal.png", 256, flat_norm)]
	_twosided_base_arr = _make_array(tb)
	_twosided_orm_arr = _make_array(to)
	_twosided_norm_arr = _make_array(tn)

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
