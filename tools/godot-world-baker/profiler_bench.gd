extends SceneTree

const Clock = preload("res://assets/world/world_clock.gd")
const LocalStore = preload("res://net/store.gd")
const CharacterBillboardScript = preload("res://characters/character_billboard.gd")
const GroundHeight = preload("res://assets/world/ground_height.gd")

var out_dir: String
var views_path: String
var run_tag := "baseline"
var save_shots := false
var full_46 := false

func _init() -> void:
	run.call_deferred()

func _percentile(sorted_arr: Array[float], p: float) -> float:
	if sorted_arr.is_empty():
		return 0.0
	var idx := clampi(ceili(sorted_arr.size() * p) - 1, 0, sorted_arr.size() - 1)
	return sorted_arr[idx]

func _avg(arr: Array[float]) -> float:
	if arr.is_empty():
		return 0.0
	var s := 0.0
	for v in arr:
		s += v
	return s / float(arr.size())

func _low_fps(sorted_ms: Array[float], tail_frac: float) -> float:
	if sorted_ms.is_empty():
		return 0.0
	var n := maxi(1, ceili(sorted_ms.size() * tail_frac))
	var s := 0.0
	for i in range(sorted_ms.size() - n, sorted_ms.size()):
		s += sorted_ms[i]
	var mean_tail := s / float(n)
	return 1000.0 / maxf(0.001, mean_tail)

func _measure_frames(count: int, warmup: int, tick_cb: Callable = Callable()) -> Dictionary:
	var vp := root.get_viewport_rid()
	for i in warmup:
		if tick_cb.is_valid():
			tick_cb.call(i, true)
		await RenderingServer.frame_post_draw
	var times: Array[float] = []
	var gpu: Array[float] = []
	var cpu: Array[float] = []
	var draws: Array[float] = []
	var prims: Array[float] = []
	var last := Time.get_ticks_usec()
	for i in count:
		if tick_cb.is_valid():
			tick_cb.call(i, false)
		await RenderingServer.frame_post_draw
		var now := Time.get_ticks_usec()
		times.append(float(now - last) / 1000.0)
		last = now
		gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(vp))
		cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(vp))
		draws.append(float(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
		prims.append(float(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)))
	times.sort()
	gpu.sort()
	cpu.sort()
	draws.sort()
	prims.sort()
	var avg_ms := _avg(times)
	return {
		"samples": count,
		"avg_fps": 1000.0 / maxf(0.001, avg_ms),
		"avg_ms": snappedf(avg_ms, 0.001),
		"p50_ms": snappedf(_percentile(times, 0.50), 0.001),
		"p95_ms": snappedf(_percentile(times, 0.95), 0.001),
		"p99_ms": snappedf(_percentile(times, 0.99), 0.001),
		"max_ms": snappedf(times[times.size() - 1], 0.001),
		"fps_1pct_low": snappedf(_low_fps(times, 0.01), 0.1),
		"fps_01pct_low": snappedf(_low_fps(times, 0.001), 0.1),
		"gpu_avg_ms": snappedf(_avg(gpu), 0.001),
		"gpu_p50_ms": snappedf(_percentile(gpu, 0.50), 0.001),
		"gpu_p95_ms": snappedf(_percentile(gpu, 0.95), 0.001),
		"cpu_render_avg_ms": snappedf(_avg(cpu), 0.001),
		"cpu_render_p50_ms": snappedf(_percentile(cpu, 0.50), 0.001),
		"cpu_render_p95_ms": snappedf(_percentile(cpu, 0.95), 0.001),
		"draw_calls_p50": int(_percentile(draws, 0.50)),
		"draw_calls_max": int(draws[draws.size() - 1]),
		"primitives_p50": int(_percentile(prims, 0.50)),
		"primitives_max": int(prims[prims.size() - 1]),
		"texture_mem_mb": snappedf(Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0, 0.01),
		"video_mem_mb": snappedf(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0, 0.01),
		"static_mem_mb": snappedf(Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0, 0.01),
		"objects": int(Performance.get_monitor(Performance.OBJECT_COUNT)),
		"nodes": int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)),
	}

func _audit_scene(world: Node) -> Dictionary:
	var vis_mi := 0
	var hid_mi := 0
	var vis_mm := 0
	var vis_surfaces := 0
	var multi_surf_override := 0
	var unique_meshes := {}
	var unique_mats := {}
	var by_shader := {}
	var by_category := {}
	var omni_count := 0
	var stack: Array = [world]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		for c in n.get_children():
			stack.append(c)
		if n is OmniLight3D:
			omni_count += 1
		if n is MultiMeshInstance3D:
			var mmi := n as MultiMeshInstance3D
			if mmi.is_visible_in_tree() and mmi.multimesh != null:
				vis_mm += 1
				var sc := mmi.multimesh.mesh.get_surface_count() if mmi.multimesh.mesh != null else 1
				vis_surfaces += sc
				var m: Material = mmi.material_override
				if m == null and mmi.multimesh.mesh != null and sc > 0:
					m = mmi.multimesh.mesh.surface_get_material(0)
				_count_mat(m, unique_mats, by_shader, sc)
		elif n is MeshInstance3D:
			var mi := n as MeshInstance3D
			if mi.mesh == null:
				continue
			if not mi.is_visible_in_tree():
				hid_mi += 1
				continue
			vis_mi += 1
			unique_meshes[mi.mesh.get_rid()] = true
			var sc := mi.mesh.get_surface_count()
			vis_surfaces += sc
			var cat := _asset_category(mi)
			by_category[cat] = int(by_category.get(cat, 0)) + sc
			var has_surf_ovr := false
			for s in sc:
				var ov := mi.get_surface_override_material(s)
				if ov != null:
					has_surf_ovr = true
				var mat := mi.material_override if mi.material_override != null else (ov if ov != null else mi.mesh.surface_get_material(s))
				_count_mat(mat, unique_mats, by_shader, 1)
			if sc > 1 and has_surf_ovr:
				multi_surf_override += 1
	return {
		"visible_mesh_instances": vis_mi,
		"hidden_mesh_instances": hid_mi,
		"visible_multimeshes": vis_mm,
		"visible_surfaces_total": vis_surfaces,
		"unique_visible_meshes": unique_meshes.size(),
		"unique_visible_materials": unique_mats.size(),
		"multi_surface_with_override": multi_surf_override,
		"omni_lights_in_world": omni_count,
		"surfaces_by_shader": by_shader,
		"surfaces_by_category": by_category,
	}

func _asset_category(n: Node) -> String:
	var cur := n
	while cur != null:
		if cur.has_meta("asset"):
			var a := str(cur.get_meta("asset"))
			var slash := a.find("/")
			return a.substr(0, slash) if slash > 0 else a
		cur = cur.get_parent()
	return n.name

func _count_mat(mat: Material, unique_mats: Dictionary, by_shader: Dictionary, weight: int) -> void:
	if mat == null:
		by_shader["<null>"] = int(by_shader.get("<null>", 0)) + weight
		return
	unique_mats[mat.get_rid()] = true
	var label := mat.get_class()
	if mat is ShaderMaterial:
		var sm := mat as ShaderMaterial
		if sm.shader != null and not sm.shader.resource_path.is_empty():
			label = sm.shader.resource_path.get_file()
		else:
			label = "ShaderMaterial(inline)"
	elif mat is BaseMaterial3D:
		var bm := mat as BaseMaterial3D
		label = "StdMat(%s%s)" % [
			"emissive:" if bm.emission_enabled else "",
			bm.resource_name if not bm.resource_name.is_empty() else "unnamed"
		]
	by_shader[label] = int(by_shader.get(label, 0)) + weight

func _apply_shot(town: Node, shot: Dictionary) -> void:
	var focus := Vector3(shot.target.x, shot.target.y, shot.target.z)
	LocalStore.set_value("world_hour", str(shot.hour))
	LocalStore.set_value("world_weather", str(shot.weather) if shot.weather != null else "fair")
	LocalStore.set_value("world_weather_auto", "1" if shot.weather == null or shot.weather == "auto" else "0")
	Clock.hour_override = float(shot.hour)
	Clock.weather_seed = 0
	Clock.on_snapshot({"serverTime": maxi(1, roundi(shot.t * 1000))})
	town._on_settings_changed()
	await process_frame
	var world = town._world
	town._local_pos = focus
	town._vis_y = focus.y
	town._vis_y_ready = true
	town._cam_height = float(shot.span)
	town._cam_height_cur = float(shot.span)
	town._cam_focus_ready = true
	town._cam_focus = focus
	if "_mouse_in_window" in town:
		town._mouse_in_window = false
	town._apply_camera()
	town._refresh_world_center(true)
	world.process_pending()
	var rail = world.get_node_or_null("BrumereRailTransit")
	if rail:
		rail.set_process(false)
		rail.seek(float(shot.t))
	var lamp = world.get_node_or_null("BrumereDayLight")
	if lamp != null:
		lamp.hour = float(shot.hour)
		lamp.refresh(true, float(shot.t))

func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() < 2:
		push_error("Usage: -- <out_dir> <views.json> [tag] [--shots] [--all46]")
		quit(2)
		return
	out_dir = args[0]
	views_path = args[1]
	for a in args.slice(2):
		if a == "--shots":
			save_shots = true
		elif a == "--all46":
			full_46 = true
		else:
			run_tag = a
	DirAccess.make_dir_recursive_absolute(out_dir)
	LocalStore.desktop_path = out_dir.path_join("bench-settings.cfg")
	LocalStore.set_value("world_hour_mode", "fixed")
	LocalStore.set_value("world_weather_auto", "0")
	LocalStore.set_value("cam_mode", "topdown")
	LocalStore.set_value("cam_proj", "ortho")
	for feature in ["world_water", "world_lights", "world_reflection", "world_vapour", "world_precip", "world_lamphaze"]:
		LocalStore.set_value(feature, "1")
	root.get_node("TownApi").base_url = "http://127.0.0.1:1/v1"
	OS.low_processor_usage_mode = false
	Engine.max_fps = 0
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	DisplayServer.window_move_to_foreground()
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)

	var listed: Array = JSON.parse_string(FileAccess.get_file_as_string(views_path))
	var view_map := {}
	for v in listed:
		view_map[v.key] = v

	var t0 := Time.get_ticks_usec()
	var town = load("res://scenes/town.tscn").instantiate()
	root.add_child(town)
	var t_inst := float(Time.get_ticks_usec() - t0) / 1000.0
	var world = town._world
	var t_warm0 := Time.get_ticks_usec()
	while world.warm_progress() < 1.0:
		await process_frame
	var warm_ms := float(Time.get_ticks_usec() - t_warm0) / 1000.0
	var t_build0 := Time.get_ticks_usec()
	world.process_pending()
	var build_ms := float(Time.get_ticks_usec() - t_build0) / 1000.0
	var cold_total_ms := float(Time.get_ticks_usec() - t0) / 1000.0
	town.get_node("HUD").hide()

	var report := {
		"tag": run_tag,
		"renderer": RenderingServer.get_current_rendering_method(),
		"adapter": RenderingServer.get_video_adapter_name(),
		"engine": Engine.get_version_info().string,
		"viewport": [root.size.x, root.size.y],
		"startup": {
			"instantiate_ms": snappedf(t_inst, 0.1),
			"warm_cache_ms": snappedf(warm_ms, 0.1),
			"initial_build_ms": snappedf(build_ms, 0.1),
			"cold_total_ms": snappedf(cold_total_ms, 0.1),
		},
		"views": {},
		"ablation": {},
		"pan_zoom": {},
		"residents_stress": {},
		"anatomy": {},
	}

	# 1. Core views benchmark (5 official + key extras)
	var core_keys := ["day", "night", "rain", "snow", "dawn", "house-windows", "station-interior", "bindery", "fountain"]
	if full_46:
		core_keys = []
		for v in listed:
			core_keys.append(v.key)

	for k in core_keys:
		if not view_map.has(k):
			continue
		var shot: Dictionary = view_map[k]
		await _apply_shot(town, shot)
		world = town._world
		if k == "day":
			report["anatomy"] = _audit_scene(world)
			var pack_omnis := 0
			for c in town._resident_atlases.get_children():
				if c is OmniLight3D:
					pack_omnis += 1
			report["anatomy"]["omni_lights_in_resident_pack"] = pack_omnis
		if save_shots:
			var lamp = world.get_node_or_null("BrumereDayLight")
			var rail = world.get_node_or_null("BrumereRailTransit")
			for _w in 24:
				await process_frame
			Clock.on_snapshot({"serverTime": maxi(1, roundi(shot.t * 1000))})
			if lamp != null:
				lamp.set_process(false)
				lamp._t = float(shot.t)
				lamp.refresh(true, float(shot.t))
			if rail:
				rail.seek(float(shot.t))
			if world.get("_detail_motion") != null:
				world.set_process(false)
				world._detail_motion.seek(float(shot.t), float(shot.hour), lamp.weather_sample() if lamp else {})
			await RenderingServer.frame_post_draw
			var img: Image = root.get_texture().get_image()
			img.save_png(out_dir.path_join(k + ".png"))
			world.set_process(true)
			if lamp != null:
				lamp.set_process(true)
			if rail:
				rail.set_process(true)
		var is_primary: bool = k in ["day", "night", "rain", "house-windows", "station-interior"]
		var m := await _measure_frames(96 if is_primary else 36, 36 if is_primary else 16)
		m["world_stats"] = world.stats.duplicate()
		report["views"][k] = m
		print("[VIEW %s] avg=%.1f FPS (p50=%.2fms p95=%.2fms p99=%.2fms) GPU=%.2f/%.2fms CPU=%.2fms draws=%d/%d tris=%d" % [
			k, m.avg_fps, m.p50_ms, m.p95_ms, m.p99_ms, m.gpu_p50_ms, m.gpu_p95_ms, m.cpu_render_p50_ms,
			m.draw_calls_p50, m.draw_calls_max, m.primitives_p50])

	if not full_46:
		# 2. Subsystem ablation on day, night, rain
		for ab_key in ["day", "night", "rain"]:
			var shot: Dictionary = view_map[ab_key]
			await _apply_shot(town, shot)
			world = town._world
			var lamp = world.get_node_or_null("BrumereDayLight")
			var refl = world.get_node_or_null("WaterReflection")
			var mist = lamp.get_node_or_null("ValleyMist") if lamp else null
			var bfog = world.get_node_or_null("BrumereBoundaryFog")
			var key_l: DirectionalLight3D = lamp.get_node_or_null("BrumereKeyLight") if lamp else null
			var street_pools = lamp.get_node_or_null("StreetLightPools") if lamp else null
			var precip = world.get_node_or_null("BrumerePrecip")
			var ab := {}
			ab["full"] = await _measure_frames(64, 24)
			if refl != null:
				refl.set_process(false)
				refl._disable()
				ab["no_reflection"] = await _measure_frames(64, 16)
				refl.set_process(true)
			if key_l != null:
				var prev_mode := key_l.directional_shadow_mode
				var prev_en := key_l.shadow_enabled
				key_l.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
				if lamp != null:
					lamp.set_process(false)
				ab["shadow_1split"] = await _measure_frames(64, 16)
				key_l.shadow_enabled = false
				ab["no_shadows"] = await _measure_frames(64, 16)
				key_l.shadow_enabled = prev_en
				key_l.directional_shadow_mode = prev_mode
				if lamp != null:
					lamp.set_process(true)
			if mist != null:
				mist.visible = false
				ab["no_mist"] = await _measure_frames(64, 16)
				mist.visible = true
			if bfog != null:
				bfog.visible = false
				ab["no_boundary_fog"] = await _measure_frames(64, 16)
				bfog.visible = true
			if street_pools != null:
				if lamp != null:
					lamp.set_process(false)
				street_pools.visible = false
				for c in town._resident_atlases.get_children():
					if c is OmniLight3D:
						c.visible = false
				ab["no_omnis"] = await _measure_frames(64, 16)
				street_pools.visible = true
				if lamp != null:
					lamp.set_process(true)
			if ab_key == "rain" and precip != null:
				precip.visible = false
				ab["no_precip"] = await _measure_frames(64, 16)
				precip.visible = true
			report["ablation"][ab_key] = ab
			print("[ABLATION %s] full=%.2fms(GPU %.2f,d=%d) noRefl=%.2f(d=%d) 1split=%.2f(d=%d) noShad=%.2f(d=%d) noMist=%.2f noBfog=%.2f noOmni=%.2f" % [
				ab_key,
				ab.full.p50_ms, ab.full.gpu_p50_ms, ab.full.draw_calls_max,
				ab.get("no_reflection", {}).get("p50_ms", -1.0), ab.get("no_reflection", {}).get("draw_calls_max", -1),
				ab.get("shadow_1split", {}).get("p50_ms", -1.0), ab.get("shadow_1split", {}).get("draw_calls_max", -1),
				ab.get("no_shadows", {}).get("p50_ms", -1.0), ab.get("no_shadows", {}).get("draw_calls_max", -1),
				ab.get("no_mist", {}).get("p50_ms", -1.0),
				ab.get("no_boundary_fog", {}).get("p50_ms", -1.0),
				ab.get("no_omnis", {}).get("p50_ms", -1.0),
			])

		# 3. Dynamic Pan & Zoom Sweep across town + cutaway
		await _apply_shot(town, view_map["day"])
		var pan_m := await _measure_frames(150, 20, func(idx: int, is_warm: bool) -> void:
			if is_warm:
				return
			var u := float(idx) / 150.0
			var focus := Vector3(lerpf(-42.0, 45.0, u), 2.0, lerpf(-28.0, 22.0, sin(u * PI)))
			var span := lerpf(92.0, 10.0, sin(u * PI))
			town._cam_focus = focus
			town._local_pos = focus
			town._cam_height = span
			town._cam_height_cur = span
			town._apply_camera()
			town._refresh_world_center(false)
		)
		report["pan_zoom"] = pan_m
		print("[PAN_ZOOM] avg=%.1f FPS p50=%.2fms p95=%.2fms p99=%.2fms max=%.2fms GPU=%.2fms draws=%d/%d" % [
			pan_m.avg_fps, pan_m.p50_ms, pan_m.p95_ms, pan_m.p99_ms, pan_m.max_ms, pan_m.gpu_p50_ms, pan_m.draw_calls_p50, pan_m.draw_calls_max])

		# 4. Multi-resident scalability stress test (1, 12, 32, 64, 128 moving residents at town square)
		await _apply_shot(town, view_map["fountain"])
		town._cam_height = 28.0
		town._cam_height_cur = 28.0
		town._apply_camera()
		town._refresh_world_center(true)
		town._world.process_pending()
		var players_root: Node3D = town.get_node("Players")
		var pack = town._resident_atlases
		var roster: Array = ["whale-maid", "claude", "doubao", "gemini", "glm", "gpt", "grok", "kimi", "minimax", "mistral", "qwen", "wenxin"]
		var spawned: Array = []
		for target_n in [1, 12, 32, 64, 128]:
			while spawned.size() < target_n:
				var idx := spawned.size()
				var char_id: String = roster[idx % roster.size()]
				var angle := float(idx) * 2.39996
				var rad := 1.2 + sqrt(float(idx)) * 1.15
				var px := -15.5 + cos(angle) * rad
				var pz := -7.92 + sin(angle) * rad
				var py := GroundHeight.height_at(px, pz, 2.5, 2.5)
				var av: Node3D = town._make_avatar("R%03d" % idx, "actor", str(idx + 1))
				var bb = av.get_node("Billboard")
				bb.set_appearance(char_id)
				av.position = Vector3(px, py, pz)
				players_root.add_child(av)
				spawned.append({"node": av, "bb": bb, "angle": angle, "rad": rad, "speed": 0.9 if idx % 2 == 0 else 1.85})
			# Let resident pack decode initial pages briefly (bounded)
			for _w in 30:
				for item in spawned:
					item.bb.advance_motion(Vector3(0.015, 0.0, 0.0), 0.016, town._camera, item.node.position)
				await process_frame
			var sm := await _measure_frames(64, 16, func(fidx: int, _w: bool) -> void:
				var dt := 0.016
				for item in spawned:
					item.angle = float(item.angle) + (float(item.speed) / maxf(1.5, float(item.rad))) * dt
					var nx: float = -15.5 + cos(float(item.angle)) * float(item.rad)
					var nz: float = -7.92 + sin(float(item.angle)) * float(item.rad)
					var prev_p: Vector3 = item.node.position
					var ny := GroundHeight.height_at(nx, nz, prev_p.y, prev_p.y)
					var np := Vector3(nx, ny, nz)
					item.node.position = np
					item.bb.advance_motion(np - prev_p, dt, town._camera, np)
			)
			report["residents_stress"][str(target_n)] = sm
			print("[RESIDENTS %3d] avg=%.1f FPS p50=%.2fms p95=%.2fms max=%.2fms GPU=%.2fms CPU=%.2fms draws=%d/%d tex=%.1fMB ram=%.1fMB" % [
				target_n, sm.avg_fps, sm.p50_ms, sm.p95_ms, sm.max_ms, sm.gpu_p50_ms, sm.cpu_render_p50_ms,
				sm.draw_calls_p50, sm.draw_calls_max, sm.texture_mem_mb, sm.static_mem_mb])
		for item in spawned:
			item.node.queue_free()

	var f := FileAccess.open(out_dir.path_join("profile_" + run_tag + ".json"), FileAccess.WRITE)
	f.store_string(JSON.stringify(report, "\t"))
	f.close()
	print("PROFILE_DONE => ", out_dir.path_join("profile_" + run_tag + ".json"))
	quit(0)
