extends SceneTree

const Clock = preload("res://assets/world/world_clock.gd")
const LocalStore = preload("res://net/store.gd")
const CharacterBillboardScript = preload("res://characters/character_billboard.gd")
const GroundHeight = preload("res://assets/world/ground_height.gd")

var out_dir: String
var views_path: String
var run_tag := "baseline_C"
var save_shots := false
var full_46 := false
var skip_matrix := false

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
	return 1000.0 / maxf(0.001, s / float(n))

func _measure_vp(vp: RID, count: int, warmup: int, tick_cb: Callable = Callable()) -> Dictionary:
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
		"avg_fps": snappedf(1000.0 / maxf(0.001, avg_ms), 0.1),
		"avg_ms": snappedf(avg_ms, 0.001),
		"p50_ms": snappedf(_percentile(times, 0.50), 0.001),
		"p95_ms": snappedf(_percentile(times, 0.95), 0.001),
		"p99_ms": snappedf(_percentile(times, 0.99), 0.001),
		"max_ms": snappedf(times[times.size() - 1], 0.001),
		"fps_1pct_low": snappedf(_low_fps(times, 0.01), 0.1),
		"fps_01pct_low": snappedf(_low_fps(times, 0.001), 0.1),
		"gpu_p50_ms": snappedf(_percentile(gpu, 0.50), 0.001),
		"gpu_p95_ms": snappedf(_percentile(gpu, 0.95), 0.001),
		"cpu_p50_ms": snappedf(_percentile(cpu, 0.50), 0.001),
		"cpu_p95_ms": snappedf(_percentile(cpu, 0.95), 0.001),
		"draws_p50": int(_percentile(draws, 0.50)),
		"draws_max": int(draws[draws.size() - 1]),
		"tris_p50": int(_percentile(prims, 0.50)),
		"tris_max": int(prims[prims.size() - 1]),
		"vram_mb": snappedf(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0, 0.01),
		"tex_mb": snappedf(Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0, 0.01),
		"ram_mb": snappedf(Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0, 0.01),
		"nodes": int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)),
		"objects": int(Performance.get_monitor(Performance.OBJECT_COUNT)),
	}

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

func _make_res_viewport(res: Vector2i, town: Node) -> SubViewport:
	var svp := SubViewport.new()
	svp.name = "BenchVP_%dx%d" % [res.x, res.y]
	svp.size = res
	svp.world_3d = root.world_3d
	svp.msaa_3d = root.msaa_3d
	svp.use_debanding = root.use_debanding
	svp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var src_cam: Camera3D = town.get_node("Camera3D")
	var cam := Camera3D.new()
	cam.projection = src_cam.projection
	cam.size = src_cam.size
	cam.fov = src_cam.fov
	cam.near = src_cam.near
	cam.far = src_cam.far
	cam.cull_mask = src_cam.cull_mask
	cam.global_transform = src_cam.global_transform
	cam.current = true
	svp.add_child(cam)
	root.add_child(svp)
	RenderingServer.viewport_set_measure_render_time(svp.get_viewport_rid(), true)
	return svp

func _run_ablation(town: Node, vp: RID, res_label: String, view_key: String) -> Dictionary:
	var world = town._world
	var lamp = world.get_node_or_null("BrumereDayLight")
	var refl = world.get_node_or_null("WaterReflection")
	var mist = lamp.get_node_or_null("ValleyMist") if lamp else null
	var key_l: DirectionalLight3D = lamp.get_node_or_null("BrumereKeyLight") if lamp else null
	var precip = world.get_node_or_null("BrumerePrecip")
	var vapour = world.get_node_or_null("BrumereVapour")
	var haze = world.get_node_or_null("BrumereLampHaze")
	var ab := {}
	ab["full"] = await _measure_vp(vp, 32, 12)
	print("  [ABL %s %s full] fps=%.1f gpu=%.2fms cpu=%.2fms draws=%d tris=%d" % [
		res_label, view_key, ab.full.avg_fps, ab.full.gpu_p50_ms, ab.full.cpu_p50_ms, ab.full.draws_p50, ab.full.tris_p50])
	if refl != null:
		refl.set_process(false)
		refl._disable()
		ab["no_reflection"] = await _measure_vp(vp, 32, 8)
		print("  [ABL %s %s no_refl] fps=%.1f gpu=%.2fms cpu=%.2fms draws=%d tris=%d" % [
			res_label, view_key, ab.no_reflection.avg_fps, ab.no_reflection.gpu_p50_ms, ab.no_reflection.cpu_p50_ms, ab.no_reflection.draws_p50, ab.no_reflection.tris_p50])
		refl.set_process(true)
	if key_l != null:
		var was_sh := key_l.shadow_enabled
		var was_lp: bool = lamp.is_processing() if lamp != null else false
		if lamp:
			lamp.set_process(false)
		key_l.shadow_enabled = false
		ab["no_shadows"] = await _measure_vp(vp, 32, 8)
		print("  [ABL %s %s no_shadow] fps=%.1f gpu=%.2fms cpu=%.2fms draws=%d tris=%d" % [
			res_label, view_key, ab.no_shadows.avg_fps, ab.no_shadows.gpu_p50_ms, ab.no_shadows.cpu_p50_ms, ab.no_shadows.draws_p50, ab.no_shadows.tris_p50])
		key_l.shadow_enabled = was_sh
		if lamp:
			lamp.set_process(was_lp)
	if mist != null:
		mist.visible = false
		ab["no_mist"] = await _measure_vp(vp, 32, 8)
		print("  [ABL %s %s no_mist] fps=%.1f gpu=%.2fms cpu=%.2fms draws=%d tris=%d" % [
			res_label, view_key, ab.no_mist.avg_fps, ab.no_mist.gpu_p50_ms, ab.no_mist.cpu_p50_ms, ab.no_mist.draws_p50, ab.no_mist.tris_p50])
		mist.visible = true
	# Raw world pass (no reflection, no shadows, no mist, no precip/vapour/haze)
	if refl != null:
		refl.set_process(false)
		refl._disable()
	var old_lp: bool = lamp.is_processing() if lamp != null else false
	if lamp:
		lamp.set_process(false)
	var old_sh := key_l.shadow_enabled if key_l else false
	if key_l != null:
		key_l.shadow_enabled = false
	if mist != null:
		mist.visible = false
	if precip != null:
		precip.visible = false
	if vapour != null:
		vapour.visible = false
	if haze != null:
		haze.visible = false
	ab["raw_geometry"] = await _measure_vp(vp, 32, 8)
	print("  [ABL %s %s raw_geom] fps=%.1f gpu=%.2fms cpu=%.2fms draws=%d tris=%d" % [
		res_label, view_key, ab.raw_geometry.avg_fps, ab.raw_geometry.gpu_p50_ms, ab.raw_geometry.cpu_p50_ms, ab.raw_geometry.draws_p50, ab.raw_geometry.tris_p50])
	# Restore
	if refl != null:
		refl.set_process(true)
	if key_l != null:
		key_l.shadow_enabled = old_sh
	if lamp:
		lamp.set_process(old_lp)
	if mist != null:
		mist.visible = true
	if precip != null:
		precip.visible = true
	if vapour != null:
		vapour.visible = true
	if haze != null:
		haze.visible = true
	return ab

func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() < 2:
		push_error("Usage: -- <out_dir> <views.json> [tag] [--shots] [--all46] [--skip-matrix]")
		quit(2)
		return
	out_dir = args[0]
	views_path = args[1]
	for a in args.slice(2):
		if a == "--shots":
			save_shots = true
		elif a == "--all46":
			full_46 = true
		elif a == "--skip-matrix":
			skip_matrix = true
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
		"startup": {
			"instantiate_ms": snappedf(t_inst, 0.1),
			"warm_cache_ms": snappedf(warm_ms, 0.1),
			"initial_build_ms": snappedf(build_ms, 0.1),
			"cold_total_ms": snappedf(cold_total_ms, 0.1),
		},
		"resolutions": {},
		"ablation": {},
		"pan_zoom": {},
		"residents": {},
		"views_720p": {},
	}

	# 1. Multi-resolution matrix on core views (720p, 1080p, 1440p, 4K)
	if not skip_matrix:
		var res_list := [
			["720p", Vector2i(1280, 720)],
			["1080p", Vector2i(1920, 1080)],
			["1440p", Vector2i(2560, 1440)],
			["4K", Vector2i(3840, 2160)],
		]
		var res_views := ["day", "night", "rain", "snow", "fountain"]
		var root_cam: Camera3D = town.get_node("Camera3D")
		for rpair in res_list:
			var rlabel: String = rpair[0]
			var rsize: Vector2i = rpair[1]
			DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
			DisplayServer.window_move_to_foreground()
			Engine.max_fps = 0
			report.resolutions[rlabel] = {}
			if rlabel == "720p":
				root_cam.current = true
				for vk in res_views:
					await _apply_shot(town, view_map[vk])
					var m := await _measure_vp(root.get_viewport_rid(), 64, 20)
					report.resolutions[rlabel][vk] = m
					print("[RES %s %s] fps=%.1f (1%%=%.1f p95=%.2fms) gpu=%.2fms cpu=%.2fms draws=%d tris=%d vram=%.1fMB" % [
						rlabel, vk, m.avg_fps, m.fps_1pct_low, m.p95_ms, m.gpu_p50_ms, m.cpu_p50_ms, m.draws_p50, m.tris_p50, m.vram_mb])
			else:
				# Use genuine offscreen SubViewport at exact target pixels, suspending root 3D draw via cull_mask=0
				for vk in res_views:
					await _apply_shot(town, view_map[vk])
					var svp := _make_res_viewport(rsize, town)
					# Temporarily disable root camera culling so root renders minimal empty clear while svp renders true target res
					var old_mask := root_cam.cull_mask
					root_cam.cull_mask = 0
					var m := await _measure_vp(svp.get_viewport_rid(), 48, 16)
					report.resolutions[rlabel][vk] = m
					print("[RES %s %s] fps=%.1f (1%%=%.1f p95=%.2fms) gpu=%.2fms cpu=%.2fms draws=%d tris=%d vram=%.1fMB" % [
						rlabel, vk, m.avg_fps, m.fps_1pct_low, m.p95_ms, m.gpu_p50_ms, m.cpu_p50_ms, m.draws_p50, m.tris_p50, m.vram_mb])
					if rlabel == "4K" and vk == "day":
						report.ablation["4K_day"] = await _run_ablation(town, svp.get_viewport_rid(), "4K", "day")
					root_cam.cull_mask = old_mask
					svp.queue_free()
					await process_frame

		# 2. Deep pass ablation at 720p on day, night, rain
		for ak in ["day", "night", "rain"]:
			await _apply_shot(town, view_map[ak])
			report.ablation["720p_" + ak] = await _run_ablation(town, root.get_viewport_rid(), "720p", ak)

		# 3. Continuous camera pan & zoom sweep (120 frames each)
		await _apply_shot(town, view_map["day"])
		var pan_m := await _measure_vp(root.get_viewport_rid(), 120, 16, func(fi: int, _w: bool) -> void:
			var u := float(fi) / 120.0
			var focus := Vector3(lerpf(-42.0, 48.0, u), 2.5, lerpf(-18.0, 22.0, sin(u * PI)))
			town._local_pos = focus
			town._cam_focus = focus
			town._cam_height_cur = 34.0
			town._cam_height = 34.0
			town._apply_camera()
			town._refresh_world_center(false)
		)
		report.pan_zoom["pan"] = pan_m
		print("[PAN 120f] fps=%.1f (1%%=%.1f p95=%.2fms max=%.2fms) gpu=%.2fms cpu=%.2fms draws=%d" % [
			pan_m.avg_fps, pan_m.fps_1pct_low, pan_m.p95_ms, pan_m.max_ms, pan_m.gpu_p50_ms, pan_m.cpu_p50_ms, pan_m.draws_p50])

		var zoom_m := await _measure_vp(root.get_viewport_rid(), 120, 16, func(fi: int, _w: bool) -> void:
			var u := float(fi) / 120.0
			var span := lerpf(74.0, 14.0, 0.5 - 0.5 * cos(u * TAU))
			var focus := Vector3(0.0, 2.5, 4.0)
			town._local_pos = focus
			town._cam_focus = focus
			town._cam_height_cur = span
			town._cam_height = span
			town._apply_camera()
			town._refresh_world_center(false)
		)
		report.pan_zoom["zoom"] = zoom_m
		print("[ZOOM 120f] fps=%.1f (1%%=%.1f p95=%.2fms max=%.2fms) gpu=%.2fms cpu=%.2fms draws=%d" % [
			zoom_m.avg_fps, zoom_m.fps_1pct_low, zoom_m.p95_ms, zoom_m.max_ms, zoom_m.gpu_p50_ms, zoom_m.cpu_p50_ms, zoom_m.draws_p50])

		# 4. 1 -> 1000 moving residents stress matrix around Fountain Plaza
		await _apply_shot(town, view_map["fountain"])
		DisplayServer.window_move_to_foreground()
		var skins: Array[String] = [
			"whale-maid", "claude", "gpt", "gemini", "kimi", "qwen",
			"minimax", "grok", "glm", "wenxin", "mistral", "doubao", "wenxin-wheelchair"
		]
		var players_root: Node3D = town.get_node("Players")
		var spawned: Array[Dictionary] = []
		var rng := RandomNumberGenerator.new()
		rng.seed = 20261207
		var res_cam: Camera3D = town.get_node("Camera3D")
		for target_n in [1, 12, 32, 64, 128, 256, 512, 1000]:
			while spawned.size() < target_n:
				var idx := spawned.size()
				var skin := skins[idx % skins.size()]
				var av: Node3D = town._make_avatar("R%d" % idx, "bot", "bench_%d" % idx)
				var nick_lbl := av.get_node_or_null("Nick") as Node3D
				if nick_lbl != null:
					nick_lbl.visible = false
				var a := rng.randf_range(0.0, TAU)
				var r := sqrt(rng.randf_range(0.05, 1.0)) * 18.0
				var x := -3.0 + cos(a) * r
				var z := 6.0 + sin(a) * r * 0.78
				var y := GroundHeight.height_at(x, z)
				av.position = Vector3(x, y, z)
				players_root.add_child(av)
				var bb := av.get_node_or_null("Billboard") as CharacterBillboard
				if bb != null:
					bb.set_appearance(skin)
					bb.advance_motion(Vector3(cos(a + 1.5), 0.0, sin(a + 1.5)) * 0.03, 0.016, res_cam, av.position)
				spawned.append({"node": av, "bb": bb, "cx": x, "cz": z, "phase": a, "rad": rng.randf_range(1.2, 3.0), "spd": rng.randf_range(0.8, 1.8)})
			# Wait for async worker-thread S3TC atlas pages to finish decoding
			for _w in 45:
				for item in spawned:
					var bb: CharacterBillboard = item.bb
					if bb != null:
						bb.advance_motion(Vector3(0.01, 0.0, 0.0), 0.016, res_cam, (item.node as Node3D).position)
				town._sync_batched_shadows()
				if town.get("_resident_crowd") != null:
					town._resident_crowd.flush()
				await process_frame
				if town.get("_resident_crowd") != null and town._resident_crowd.active_resident_count() >= target_n and _w >= 12:
					break
			var rm := await _measure_vp(root.get_viewport_rid(), 36, 10, func(fi: int, _w: bool) -> void:
				var tt := float(fi) * 0.016
				for item in spawned:
					var ang: float = float(item.phase) + tt * float(item.spd)
					var nx: float = float(item.cx) + cos(ang) * float(item.rad)
					var nz: float = float(item.cz) + sin(ang) * float(item.rad)
					var nd: Node3D = item.node
					var disp := Vector3(nx - nd.position.x, 0.0, nz - nd.position.z)
					nd.position.x = nx
					nd.position.z = nz
					var bb: CharacterBillboard = item.bb
					if bb != null:
						bb.advance_motion(disp, 0.016, res_cam, nd.position)
				town._sync_batched_shadows()
				if town.get("_resident_crowd") != null:
					town._resident_crowd.flush()
			)
			if town.get("_resident_crowd") != null:
				rm["crowd_buckets"] = town._resident_crowd.active_bucket_count()
				rm["crowd_active"] = town._resident_crowd.active_resident_count()
			report.residents[str(target_n)] = rm
			print("[RESIDENTS N=%4d] fps=%.1f (p95=%.2fms) gpu=%.2fms cpu=%.2fms draws=%d/%d buckets=%d ram=%.1fMB vram=%.1fMB" % [
				target_n, rm.avg_fps, rm.p95_ms, rm.gpu_p50_ms, rm.cpu_p50_ms, rm.draws_p50, rm.draws_max,
				int(rm.get("crowd_buckets", 0)), rm.ram_mb, rm.vram_mb])
		for item in spawned:
			(item.node as Node3D).queue_free()
		spawned.clear()
		await process_frame
		await process_frame
		if town.get("_resident_crowd") != null:
			town._resident_crowd.flush()

		# 4b. 600-frame continuous long-run stability soak test (pan + zoom + continuous hour cycle)
		await _apply_shot(town, view_map["day"])
		var soak_start_ram := snappedf(Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0, 0.1)
		var soak_start_vram := snappedf(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0, 0.1)
		var soak_start_obj := int(Performance.get_monitor(Performance.OBJECT_COUNT))
		var soak_lamp = town._world.get_node_or_null("BrumereDayLight")
		var soak_m := await _measure_vp(root.get_viewport_rid(), 600, 16, func(fi: int, _w: bool) -> void:
			var u := float(fi) / 600.0
			var focus := Vector3(sin(u * TAU) * 32.0, 2.0, cos(u * TAU) * 18.0)
			var span := lerpf(64.0, 18.0, 0.5 - 0.5 * cos(u * TAU * 2.0))
			town._local_pos = focus
			town._cam_focus = focus
			town._cam_height_cur = span
			town._cam_height = span
			town._apply_camera()
			town._refresh_world_center(false)
			if soak_lamp != null and (fi % 6) == 0:
				soak_lamp.hour = fposmod(6.0 + u * 18.0, 24.0)
				soak_lamp.refresh(true, float(fi) * 0.05)
		)
		soak_m["start_ram_mb"] = soak_start_ram
		soak_m["end_ram_mb"] = soak_m.ram_mb
		soak_m["delta_ram_mb"] = snappedf(soak_m.ram_mb - soak_start_ram, 0.1)
		soak_m["start_vram_mb"] = soak_start_vram
		soak_m["end_vram_mb"] = soak_m.vram_mb
		soak_m["delta_vram_mb"] = snappedf(soak_m.vram_mb - soak_start_vram, 0.1)
		soak_m["start_objects"] = soak_start_obj
		soak_m["end_objects"] = soak_m.objects
		report["soak_600f"] = soak_m
		print("[SOAK 600f] fps=%.1f (1%%=%.1f) gpu=%.2fms dRAM=%.1fMB dVRAM=%.1fMB obj=%d->%d" % [
			soak_m.avg_fps, soak_m.fps_1pct_low, soak_m.gpu_p50_ms,
			soak_m.delta_ram_mb, soak_m.delta_vram_mb, soak_start_obj, soak_m.objects])

	# 5. Optional 46-view capture
	if full_46:
		for shot in listed:
			var k: String = shot.key
			await _apply_shot(town, shot)
			world = town._world
			if save_shots:
				var lamp = world.get_node_or_null("BrumereDayLight")
				var rail = world.get_node_or_null("BrumereRailTransit")
				for _w in 20:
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
				root.get_texture().get_image().save_png(out_dir.path_join(k + ".png"))
				world.set_process(true)
				if lamp != null:
					lamp.set_process(true)
				if rail:
					rail.set_process(true)
			var m := await _measure_vp(root.get_viewport_rid(), 36, 12)
			report.views_720p[k] = m

	var fp := out_dir.path_join("rev2_%s.json" % run_tag)
	var f := FileAccess.open(fp, FileAccess.WRITE)
	f.store_string(JSON.stringify(report, "\t"))
	f.close()
	print("REV2_BENCH_DONE => ", fp)
	quit(0)
