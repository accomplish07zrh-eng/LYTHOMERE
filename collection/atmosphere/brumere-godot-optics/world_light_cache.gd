class_name WorldLightCache
extends Node
## Event-driven 512x512 World Radiance, 12-Step Soft Shadow & 64-Ray GI Cache (Rev-3).
## Updates via SubViewport(UPDATE_ONCE) ONLY when sun/moon direction, hour, or lamplight shifts.
## Collapses 5+ world survey texture fetches + 12 shadow raymarch steps into ONE L2-cached RGBA8 read!

const CACHE_SHADER := preload("res://assets/world/shaders/world_light_cache.gdshader")
const Finish := preload("res://assets/world/town_finish.gd")

const CACHE_RES := 512

var _vp: SubViewport
var _rect: ColorRect
var _mat: ShaderMaterial
var _last_sig := -1


func _ready() -> void:
	ensure_built()


func ensure_built() -> void:
	if _vp != null:
		return
	_vp = SubViewport.new()
	_vp.name = "WorldLightCacheVP"
	_vp.size = Vector2i(CACHE_RES, CACHE_RES)
	_vp.disable_3d = true
	_vp.transparent_bg = false
	_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_vp.render_target_clear_mode = SubViewport.CLEAR_MODE_NEVER
	add_child(_vp)

	_mat = ShaderMaterial.new()
	_mat.shader = CACHE_SHADER
	_mat.set_shader_parameter("shadow_height_map", Finish.SHADOW_HEIGHT)
	_mat.set_shader_parameter("baked_gi_map", Finish.BAKED_GI)
	_mat.set_shader_parameter("shelter_map", Finish.SHELTER)
	_mat.set_shader_parameter("sky_map", Finish.SKY)
	_mat.set_shader_parameter("lamp_map", Finish.LAMPS)
	_mat.set_shader_parameter("shift_map", Finish.SHIFTS)

	_rect = ColorRect.new()
	_rect.name = "BakeQuad"
	_rect.size = Vector2(CACHE_RES, CACHE_RES)
	_rect.material = _mat
	_vp.add_child(_rect)


func get_texture() -> Texture2D:
	ensure_built()
	return _vp.get_texture()


func update_state(key_dir: Vector4, shifts: Vector4, lamplight: float, force: bool = false) -> void:
	ensure_built()
	var sig := hash([
		roundi(key_dir.x * 120.0),
		roundi(key_dir.y * 120.0),
		roundi(key_dir.z * 120.0),
		roundi(key_dir.w * 80.0),
		roundi(shifts.x * 60.0),
		roundi(shifts.y * 60.0),
		roundi(shifts.z * 60.0),
		roundi(shifts.w * 60.0),
		roundi(lamplight * 80.0),
	])
	if not force and sig == _last_sig:
		return
	_last_sig = sig
	_mat.set_shader_parameter("key_dir", key_dir)
	_mat.set_shader_parameter("shifts", shifts)
	_mat.set_shader_parameter("lamplight", lamplight)
	_vp.render_target_update_mode = SubViewport.UPDATE_ONCE
