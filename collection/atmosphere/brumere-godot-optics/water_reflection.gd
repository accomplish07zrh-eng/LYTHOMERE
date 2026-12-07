## 用同一 World3D 的镜像相机渲染河面倒影，供 Compatibility 和 WebGL2 使用。
## 第二轮升级：近景自适应高达 1024px 高精倒影 + 相机/列车/小舟/天时真脏驱动按需刷新（静止零冗余重绘）。
extends Node3D

const MAX_RT_EDGE_CLOSE := 1024.0
const MAX_RT_EDGE_MID := 768.0
const MAX_RT_EDGE_WIDE := 576.0
const DYNAMIC_INTERVAL := 0.033
const AMBIENT_REFRESH_INTERVAL := 0.35
const ORTHOGRAPHIC_REFLECTION_FAR := 340.0

var _viewport: SubViewport
var _mirror_cam: Camera3D
var _mat: ShaderMaterial
var _nodes_fn: Callable
var _surface_y := 0.0
var _excluded_layers := 0
var _elapsed := INF
var _last_pose: Transform3D
var _last_projection: Projection
var _last_dyn_sig := -1
var _last_light_sig := -1


func setup(mat: ShaderMaterial, nodes_fn: Callable, surface_y: float, excluded_layers: int) -> void:
	_mat = mat
	_nodes_fn = nodes_fn
	_surface_y = surface_y
	_excluded_layers = excluded_layers


func _ready() -> void:
	ensure_built()


func ensure_built() -> void:
	if _viewport != null:
		return
	_viewport = SubViewport.new()
	_viewport.size = Vector2i(256, 144)
	_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_viewport.transparent_bg = true
	_viewport.msaa_3d = Viewport.MSAA_DISABLED
	_viewport.positional_shadow_atlas_size = 0
	add_child(_viewport)
	_mirror_cam = Camera3D.new()
	_mirror_cam.cull_mask &= ~_excluded_layers
	_viewport.add_child(_mirror_cam)
	_mirror_cam.make_current()


func _dynamic_signature() -> int:
	# Track moving train cars, skiffs, and active riverside residents via pure GDScript properties
	# (NEVER call RenderingServer.global_shader_parameter_get at runtime).
	var sig := 0
	var parent := get_parent()
	if parent != null:
		var rail := parent.get_node_or_null("BrumereRailTransit")
		if rail != null:
			var t_val: Variant = rail.get("_t")
			if t_val != null:
				sig = hash([sig, roundi(float(t_val) * 30.0)])
		var dm: Variant = parent.get("_detail_motion")
		if dm != null and dm.has_method("visible_skiff_poses"):
			var skiffs: Array = dm.visible_skiff_poses()
			if not skiffs.is_empty():
				var p0: Vector3 = (skiffs[0] as Transform3D).origin
				sig = hash([sig, skiffs.size(), roundi(p0.y * 100.0), roundi(p0.x * 40.0)])
		var town := parent.get_parent()
		if town != null:
			var crowd := town.get_node_or_null("ResidentCrowd")
			if crowd != null:
				sig = hash([sig, int(crowd.get("riverside_motion_tick"))])
	return sig


func _light_signature() -> int:
	var parent := get_parent()
	if parent == null:
		return 0
	var lamp := parent.get_node_or_null("BrumereDayLight")
	if lamp == null:
		return 0
	return hash([
		roundi(float(lamp.get("hour")) * 100.0),
		roundi(float(lamp.get("night")) * 100.0),
		roundi(float(lamp.get("cloud")) * 100.0),
	])


func _process(delta: float) -> void:
	if _mat == null or not _nodes_fn.is_valid():
		return
	if get_parent().is_queued_for_deletion():
		return
	var cam := get_viewport().get_camera_3d()
	if cam == null or cam.global_position.y <= _surface_y or not _visible_water(cam):
		_disable()
		return
	var viewport_size := get_viewport().get_visible_rect().size
	var edge_budget := MAX_RT_EDGE_WIDE
	if cam.projection == Camera3D.PROJECTION_ORTHOGONAL:
		if cam.size < 28.0:
			edge_budget = MAX_RT_EDGE_CLOSE
		elif cam.size < 52.0:
			edge_budget = MAX_RT_EDGE_MID
	else:
		edge_budget = MAX_RT_EDGE_MID
	var scale_factor := minf(0.75, edge_budget / maxf(1.0, maxf(viewport_size.x, viewport_size.y)))
	var rt_size := Vector2i(viewport_size * scale_factor).max(Vector2i(2, 2))
	var pose := cam.get_camera_transform()
	var projection := cam.get_camera_projection()
	_elapsed += delta
	var cam_changed := not pose.is_equal_approx(_last_pose) or projection != _last_projection
	var size_changed := (rt_size != _viewport.size)
	# Early-exit before scanning dynamic signatures when inside the minimum dynamic refresh throttle.
	if not size_changed and _elapsed < DYNAMIC_INTERVAL:
		return
	var dyn_sig := _dynamic_signature()
	var light_sig := _light_signature()
	var scene_changed := (dyn_sig != _last_dyn_sig) or (light_sig != _last_light_sig)
	if not size_changed and not cam_changed and not scene_changed and _elapsed < AMBIENT_REFRESH_INTERVAL:
		return
	_last_pose = pose
	_last_projection = projection
	_last_dyn_sig = dyn_sig
	_last_light_sig = light_sig
	_elapsed = 0.0
	if size_changed:
		_viewport.size = rt_size
	_sync_mirror(cam, _surface_y)
	_viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
	_mat.set_shader_parameter("reflection_tex", _viewport.get_texture())
	_mat.set_shader_parameter("mirror_texel", Vector2.ONE / Vector2(rt_size))
	_mat.set_shader_parameter("mirror_matrix", _mirror_matrix())
	_mat.set_shader_parameter("reflection_enabled", 1.0)


func _visible_water(cam: Camera3D) -> bool:
	var planes := cam.get_frustum()
	for surface: MeshInstance3D in _nodes_fn.call():
		if not (get_parent().is_ancestor_of(surface) and surface.is_visible_in_tree()):
			continue
		if surface.mesh == null or planes.is_empty():
			return true
		var box := (surface.global_transform * surface.mesh.get_aabb()).grow(2.0)
		var outside := false
		for p in planes:
			# Godot frustum planes face outward (distance > 0 = outside); test the most-inside corner (n-vertex).
			var v := Vector3(
				box.position.x if p.normal.x >= 0.0 else box.end.x,
				box.position.y if p.normal.y >= 0.0 else box.end.y,
				box.position.z if p.normal.z >= 0.0 else box.end.z
			)
			if p.distance_to(v) > 0.0:
				outside = true
				break
		if not outside:
			return true
	return false


func _disable() -> void:
	_elapsed = INF
	_last_dyn_sig = -1
	_last_light_sig = -1
	_mat.set_shader_parameter("reflection_enabled", 0.0)
	_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED


func _exit_tree() -> void:
	if _mat != null and _viewport != null and _mat.get_shader_parameter("reflection_tex") == _viewport.get_texture():
		_mat.set_shader_parameter("reflection_enabled", 0.0)
		_mat.set_shader_parameter("reflection_tex", null)


func _sync_mirror(cam: Camera3D, surface_y: float) -> void:
	var xf := cam.get_camera_transform()
	var origin := Vector3(xf.origin.x, 2.0 * surface_y - xf.origin.y, xf.origin.z)
	var forward := -xf.basis.z
	var up := xf.basis.y
	_mirror_cam.global_transform = Transform3D(
			Basis.looking_at(Vector3(forward.x, -forward.y, forward.z), Vector3(up.x, -up.y, up.z)), origin)
	_mirror_cam.keep_aspect = cam.keep_aspect
	_mirror_cam.cull_mask = cam.cull_mask & ~_excluded_layers
	if cam.projection == Camera3D.PROJECTION_ORTHOGONAL:
		var mirror_far := minf(cam.far, maxf(ORTHOGRAPHIC_REFLECTION_FAR, cam.near + 1.0))
		_mirror_cam.set_orthogonal(cam.size, cam.near, mirror_far)
	elif cam.projection == Camera3D.PROJECTION_FRUSTUM:
		_mirror_cam.set_frustum(cam.size, Vector2(-cam.frustum_offset.x, cam.frustum_offset.y), cam.near, cam.far)
	else:
		_mirror_cam.set_perspective(cam.fov, cam.near, cam.far)


func _mirror_matrix() -> Projection:
	var bias := Projection(
		Vector4(0.5, 0.0, 0.0, 0.0),
		Vector4(0.0, -0.5, 0.0, 0.0),
		Vector4(0.0, 0.0, 0.5, 0.0),
		Vector4(0.5, 0.5, 0.5, 1.0))
	return bias * _mirror_cam.get_camera_projection() * Projection(_mirror_cam.global_transform.affine_inverse())
