extends SceneTree

const Clock = preload("res://assets/world/world_clock.gd")
const LocalStore = preload("res://net/store.gd")

var out_dir := ""
var views_path := ""
var run_tag := "rev3"
var mode := "matrix" # matrix | energy | all46
var res_filter := "720p,1080p,1440p,4K"
var view_filter := "day,night,rain,snow,fountain"
var frames_count := 48
var warmup_count := 12
var abl_frames := 24
var abl_warmup := 8
var save_shots := true
var hold_seconds := 6.0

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

func _measure_vp(vp: RID, count: int, warmup: int) -> Dictionary:
	for _i in warmup:
		await RenderingServer.frame_post_draw
	var times: Array[float] = []
	var gpu: Array[float] = []
	var cpu: Array[float] = []
	var draws: Array[float] = []
	var prims: Array[float] = []
	var last := Time.get_ticks_usec()
	for _i in count:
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
		"avg_ms": snappedf(avg_ms, 0.01),
		"p50_ms": snappedf(_percentile(times, 0.50), 0.01),
		"p95_ms": snappedf(_percentile(times, 0.95), 0.01),
		"p99_ms": snappedf(_percentile(times, 0.99), 0.01),
		"max_ms": snappedf(times[times.size() - 1], 0.01),
		"fps_1pct_low": snappedf(_low_fps(times, 0.01), 0.1),
		"gpu_p50_ms": snappedf(_percentile(gpu, 0.50), 0.01),
		"gpu_p95_ms": snappedf(_percentile(gpu, 0.95), 0.01),
		"cpu_p50_ms": snappedf(_percentile(cpu, 0.50), 0.01),
		"cpu_p95_ms": snappedf(_percentile(cpu, 0.95), 0.01),
		"draws_p50": int(_percentile(draws, 0.50)),
		"draws_max": int(draws[draws.size() - 1]),
		"tris_p50": int(_percentile(prims, 0.50)),
		"tris_max": int(prims[prims.size() - 1]),
		"vram_mb": snappedf(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0, 0.1),
		"tex_mb": snappedf(Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0, 0.1),
		"ram_mb": snappedf(Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0, 0.1),
		"nodes": int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)),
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

func _run_ablation(town: Node, vp_node: Viewport, res_label: String, view_key: String) -> Dictionary:
	var vp := vp_node.get_viewport_rid()
	var world = town._world
	var lamp = world.get_node_or_null("BrumereDayLight")
	var refl = world.get_node_or_null("WaterReflection")
	var mist = lamp.get_node_or_null("ValleyMist") if lamp else null
	var key_l: DirectionalLight3D = lamp.get_node_or_null("BrumereKeyLight") if lamp else null
	var precip = world.get_node_or_null("BrumerePrecip")
	var vapour = world.get_node_or_null("BrumereVapour")
	var haze = world.get_node_or_null("BrumereLampHaze")
	var orig_msaa := vp_node.msaa_3d
	var ab := {}

	ab["full"] = await _measure_vp(vp, abl_frames, abl_warmup)
	print("  [ABL %s %s full] avg=%.2fms (%.1ffps) gpu=%.2fms cpu=%.2fms draws=%d tris=%d" % [
		res_label, view_key, ab.full.avg_ms, ab.full.avg_fps, ab.full.gpu_p50_ms, ab.full.cpu_p50_ms, ab.full.draws_p50, ab.full.tris_p50])

	if mist != null:
		mist.visible = false
		ab["no_mist"] = await _measure_vp(vp, abl_frames, abl_warmup)
		print("  [ABL %s %s no_mist] avg=%.2fms gpu=%.2fms delta_gpu=%.2fms" % [
			res_label, view_key, ab.no_mist.avg_ms, ab.no_mist.gpu_p50_ms, ab.full.gpu_p50_ms - ab.no_mist.gpu_p50_ms])
		mist.visible = true

	if refl != null and refl.has_method("set_enabled"):
		refl.set_enabled(false)
		ab["no_refl"] = await _measure_vp(vp, abl_frames, abl_warmup)
		print("  [ABL %s %s no_refl] avg=%.2fms gpu=%.2fms tris=%d delta_gpu=%.2fms" % [
			res_label, view_key, ab.no_refl.avg_ms, ab.no_refl.gpu_p50_ms, ab.no_refl.tris_p50, ab.full.gpu_p50_ms - ab.no_refl.gpu_p50_ms])
		refl.set_enabled(true)

	if key_l != null:
		var old_sh := key_l.shadow_enabled
		key_l.shadow_enabled = false
		ab["no_shadow"] = await _measure_vp(vp, abl_frames, abl_warmup)
		print("  [ABL %s %s no_shadow] avg=%.2fms gpu=%.2fms tris=%d delta_gpu=%.2fms" % [
			res_label, view_key, ab.no_shadow.avg_ms, ab.no_shadow.gpu_p50_ms, ab.no_shadow.tris_p50, ab.full.gpu_p50_ms - ab.no_shadow.gpu_p50_ms])
		key_l.shadow_enabled = old_sh

	vp_node.msaa_3d = Viewport.MSAA_DISABLED
	ab["no_msaa"] = await _measure_vp(vp, abl_frames, abl_warmup)
	print("  [ABL %s %s no_msaa] avg=%.2fms gpu=%.2fms delta_gpu=%.2fms" % [
		res_label, view_key, ab.no_msaa.avg_ms, ab.no_msaa.gpu_p50_ms, ab.full.gpu_p50_ms - ab.no_msaa.gpu_p50_ms])
	vp_node.msaa_3d = orig_msaa

	# Raw geometry only
	if mist != null:
		mist.visible = false
	if refl != null and refl.has_method("set_enabled"):
		refl.set_enabled(false)
	var old_sh2 := false
	if key_l != null:
		old_sh2 = key_l.shadow_enabled
		key_l.shadow_enabled = false
	if precip != null:
		precip.visible = false
	if vapour != null:
		vapour.visible = false
	if haze != null:
		haze.visible = false
	vp_node.msaa_3d = Viewport.MSAA_DISABLED
	ab["raw_geom"] = await _measure_vp(vp, abl_frames, abl_warmup)
	print("  [ABL %s %s raw_geom] avg=%.2fms gpu=%.2fms draws=%d tris=%d" % [
		res_label, view_key, ab.raw_geom.avg_ms, ab.raw_geom.gpu_p50_ms, ab.raw_geom.draws_p50, ab.raw_geom.tris_p50])

	# Restore
	vp_node.msaa_3d = orig_msaa
	if key_l != null:
		key_l.shadow_enabled = old_sh2
	if refl != null and refl.has_method("set_enabled"):
		refl.set_enabled(true)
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
	out_dir = OS.get_environment("REV3_OUT_DIR")
	views_path = OS.get_environment("REV3_VIEWS_PATH")
	if out_dir == "" or views_path == "":
		push_error("Set REV3_OUT_DIR and REV3_VIEWS_PATH")
		quit(2)
		return
	if OS.get_environment("REV3_TAG") != "":
		run_tag = OS.get_environment("REV3_TAG")
	if OS.get_environment("REV3_MODE") != "":
		mode = OS.get_environment("REV3_MODE")
	if OS.get_environment("REV3_RES") != "":
		res_filter = OS.get_environment("REV3_RES")
	if OS.get_environment("REV3_VIEWS") != "":
		view_filter = OS.get_environment("REV3_VIEWS")
	if OS.get_environment("REV3_FRAMES") != "":
		frames_count = int(OS.get_environment("REV3_FRAMES"))
	if OS.get_environment("REV3_WARMUP") != "":
		warmup_count = int(OS.get_environment("REV3_WARMUP"))
	if OS.get_environment("REV3_ABL_FRAMES") != "":
		abl_frames = int(OS.get_environment("REV3_ABL_FRAMES"))
	if OS.get_environment("REV3_ABL_WARMUP") != "":
		abl_warmup = int(OS.get_environment("REV3_ABL_WARMUP"))
	if OS.get_environment("REV3_SAVE_SHOTS") == "0":
		save_shots = false
	if OS.get_environment("REV3_HOLD_SEC") != "":
		hold_seconds = float(OS.get_environment("REV3_HOLD_SEC"))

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
	if mode != "energy":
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

	print("[INFO] tag=%s method=%s adapter=%s api=%s cold=%.0fms" % [
		run_tag, RenderingServer.get_current_rendering_method(),
		RenderingServer.get_video_adapter_name(),
		RenderingServer.get_video_adapter_api_version(),
		cold_total_ms])

	var report := {
		"tag": run_tag,
		"renderer": RenderingServer.get_current_rendering_method(),
		"adapter": RenderingServer.get_video_adapter_name(),
		"vendor": RenderingServer.get_video_adapter_vendor(),
		"api": RenderingServer.get_video_adapter_api_version(),
		"engine": Engine.get_version_info().string,
		"startup": {
			"instantiate_ms": snappedf(t_inst, 0.1),
			"warm_cache_ms": snappedf(warm_ms, 0.1),
			"initial_build_ms": snappedf(build_ms, 0.1),
			"cold_total_ms": snappedf(cold_total_ms, 0.1),
		},
		"resolutions": {},
		"ablation": {},
	}

	if mode == "energy":
		await _apply_shot(town, view_map["day"])
		for _i in 15:
			await RenderingServer.frame_post_draw
		print("ENERGY_START")
		var start_us := Time.get_ticks_usec()
		var times: Array[float] = []
		var gpu: Array[float] = []
		var cpu: Array[float] = []
		var last := start_us
		while float(Time.get_ticks_usec() - start_us) / 1000000.0 < hold_seconds:
			await RenderingServer.frame_post_draw
			var now := Time.get_ticks_usec()
			times.append(float(now - last) / 1000.0)
			last = now
			gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid()))
			cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(root.get_viewport_rid()))
		print("ENERGY_END")
		times.sort()
		gpu.sort()
		cpu.sort()
		var avg_ms := _avg(times)
		report["energy_run"] = {
			"frames": times.size(),
			"avg_fps": snappedf(1000.0 / maxf(0.001, avg_ms), 0.1),
			"p95_ms": snappedf(_percentile(times, 0.95), 0.01),
			"gpu_p50_ms": snappedf(_percentile(gpu, 0.50), 0.01),
			"cpu_p50_ms": snappedf(_percentile(cpu, 0.50), 0.01),
			"vram_mb": snappedf(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0, 0.1),
		}
		print("[ENERGY] frames=%d fps=%.1f p95=%.2fms gpu=%.2fms cpu=%.2fms" % [
			times.size(), report.energy_run.avg_fps, report.energy_run.p95_ms,
			report.energy_run.gpu_p50_ms, report.energy_run.cpu_p50_ms])
		var jf := FileAccess.open(out_dir.path_join(run_tag + ".json"), FileAccess.WRITE)
		jf.store_string(JSON.stringify(report, "\t"))
		jf.close()
		quit(0)
		return

	var res_map := {
		"720p": Vector2i(1280, 720),
		"1080p": Vector2i(1920, 1080),
		"1440p": Vector2i(2560, 1440),
		"4K": Vector2i(3840, 2160),
	}
	var wanted_res := res_filter.split(",", false)
	var wanted_views := view_filter.split(",", false)
	var root_cam: Camera3D = town.get_node("Camera3D")
	var abl_target := OS.get_environment("REV3_ABL_RES") # e.g. "4K" or "720p" or "1080p"

	for rlabel in wanted_res:
		if not res_map.has(rlabel):
			continue
		var rsize: Vector2i = res_map[rlabel]
		report.resolutions[rlabel] = {}
		if rlabel == "720p":
			root_cam.current = true
			for vk in wanted_views:
				if not view_map.has(vk):
					continue
				await _apply_shot(town, view_map[vk])
				var m := await _measure_vp(root.get_viewport_rid(), frames_count, warmup_count)
				report.resolutions[rlabel][vk] = m
				print("[RES %s %s] fps=%.1f (1%%=%.1f p95=%.2fms) gpu=%.2fms cpu=%.2fms draws=%d tris=%d vram=%.1fMB" % [
					rlabel, vk, m.avg_fps, m.fps_1pct_low, m.p95_ms, m.gpu_p50_ms, m.cpu_p50_ms, m.draws_p50, m.tris_p50, m.vram_mb])
				if save_shots:
					var img := root.get_texture().get_image()
					if img != null:
						img.save_png(out_dir.path_join("%s_%s_%s.png" % [run_tag, rlabel, vk]))
				if abl_target == rlabel and vk == "day":
					report.ablation[rlabel + "_day"] = await _run_ablation(town, root, rlabel, "day")
		else:
			for vk in wanted_views:
				if not view_map.has(vk):
					continue
				await _apply_shot(town, view_map[vk])
				var svp := _make_res_viewport(rsize, town)
				var old_mask := root_cam.cull_mask
				root_cam.cull_mask = 0
				var m := await _measure_vp(svp.get_viewport_rid(), frames_count, warmup_count)
				report.resolutions[rlabel][vk] = m
				print("[RES %s %s] fps=%.1f (1%%=%.1f p95=%.2fms) gpu=%.2fms cpu=%.2fms draws=%d tris=%d vram=%.1fMB" % [
					rlabel, vk, m.avg_fps, m.fps_1pct_low, m.p95_ms, m.gpu_p50_ms, m.cpu_p50_ms, m.draws_p50, m.tris_p50, m.vram_mb])
				if save_shots and (vk == "day" or vk == "night"):
					var img := svp.get_texture().get_image()
					if img != null:
						img.save_png(out_dir.path_join("%s_%s_%s.png" % [run_tag, rlabel, vk]))
				if abl_target == rlabel and vk == "day":
					report.ablation[rlabel + "_day"] = await _run_ablation(town, svp, rlabel, "day")
				root_cam.cull_mask = old_mask
				svp.queue_free()
				await process_frame

	var f := FileAccess.open(out_dir.path_join(run_tag + ".json"), FileAccess.WRITE)
	f.store_string(JSON.stringify(report, "\t"))
	f.close()
	print("DONE ", out_dir.path_join(run_tag + ".json"))
	quit(0)
