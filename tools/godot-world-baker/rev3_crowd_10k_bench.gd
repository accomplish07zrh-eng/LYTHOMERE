extends SceneTree
## Rev-3 Character Animation Bidirectional Optical Flow Showcase + 1 -> 10,000 Data-Oriented Crowd Benchmark!
## Measures BOTH:
## 1) Real 13-resident close-up motion frames (Doubao, Wenxin-wheelchair, Claude, Whale-Maid, Gemini, GPT, etc.)
##    across RTX 5070 / Radeon 610M / Pure CPU!
## 2) Live moving data-oriented crowd scaling: 1 -> 12 -> 64 -> 256 -> 1,000 -> 2,000 -> 5,000 -> 10,000 residents!

const Clock = preload("res://assets/world/world_clock.gd")
const LocalStore = preload("res://net/store.gd")
const GroundHeight = preload("res://assets/world/ground_height.gd")
const CharacterBillboardScript = preload("res://characters/character_billboard.gd")
const AtlasPackScript = preload("res://characters/resident_atlas_pack.gd")
const RenderTierScript = preload("res://assets/world/render_tier.gd")

const CAST_13 := [
	"whale-maid", "claude", "doubao", "gemini", "glm", "gpt",
	"grok", "kimi", "minimax", "mistral", "qwen", "wenxin", "wenxin-wheelchair"
]

var out_dir := ""

func _init() -> void:
	run.call_deferred()

func _percentile(sorted_arr: Array[float], p: float) -> float:
	if sorted_arr.is_empty():
		return 0.0
	return sorted_arr[clampi(ceili(sorted_arr.size() * p) - 1, 0, sorted_arr.size() - 1)]

func _set_shot(town: Node, target: Vector3, span: float, hour: float, weather: String, t_val: float = 1.0) -> void:
	LocalStore.set_value("world_hour", str(hour))
	LocalStore.set_value("world_weather", weather)
	LocalStore.set_value("world_weather_auto", "0")
	LocalStore.set_value("world_reflection", "1")
	Clock.hour_override = hour
	Clock.weather_seed = 0
	Clock.on_snapshot({"serverTime": maxi(1, roundi(t_val * 1000.0))})
	town._on_settings_changed()
	await process_frame
	var world = town._world
	town._local_pos = target
	town._vis_y = target.y
	town._vis_y_ready = true
	town._cam_height = span
	town._cam_height_cur = span
	town._cam_focus_ready = true
	town._cam_focus = target
	town._apply_camera()
	town._refresh_world_center(true)
	world.process_pending()
	var rail = world.get_node_or_null("BrumereRailTransit")
	if rail:
		rail.set_process(false)
		rail.seek(t_val)
	var lamp = world.get_node_or_null("BrumereDayLight")
	if lamp != null:
		lamp.hour = hour
		lamp.refresh(true, t_val)

func _spawn_13_showcase(town: Node) -> Array:
	var players: Node3D = town._players_root
	for ch in players.get_children():
		ch.queue_free()
	await process_frame
	await process_frame
	var spawned: Array = []
	var cam: Camera3D = town.get_node("Camera3D")
	for i in CAST_13.size():
		var cid: String = CAST_13[i]
		var nd: Node3D = town._make_avatar(cid, "actor", "show_%02d" % i)
		var bb: CharacterBillboardScript = nd.get_node("Billboard")
		bb.set_appearance(cid)
		var nick: Node3D = nd.get_node_or_null("Nick")
		if nick != null:
			nick.visible = false
		var px := -12.6 + float(i) * 2.02
		var pz := -1.5 + (1.05 if (i % 2 == 1) else 0.0)
		var py := GroundHeight.height_at(px, pz)
		nd.position = Vector3(px, py, pz)
		players.add_child(nd)
		var vel := Vector3(1.15 if (i % 2 == 0) else -1.15, 0.0, 0.35 if (i % 3 == 0) else -0.25)
		spawned.append({"nd": nd, "bb": bb, "vel": vel, "cid": cid})
	for f in 160:
		for item in spawned:
			item["bb"].advance_motion(item["vel"] * 0.016, 0.016, cam, item["nd"].position)
		town._sync_batched_shadows()
		if town._resident_crowd != null:
			town._resident_crowd.flush()
		await RenderingServer.frame_post_draw
		if f >= 18 and town._resident_crowd != null and town._resident_crowd.active_resident_count() >= CAST_13.size():
			break
	return spawned

func _build_clip_cache(pack: AtlasPackScript) -> Array:
	# Extract one live walk clip + loaded atlas page for each of the 13 residents so 10,000 agents
	# use genuine 13-resident animated atlas frames with zero Node3D overhead!
	var entries := []
	var dir0: String = AtlasPackScript.DIRECTIONS[0]
	for cid: String in CAST_13:
		if not pack.has_character(cid):
			continue
		var clip := pack.get_clip(cid, "walk", dir0)
		if clip.is_empty():
			clip = pack.get_clip(cid, "idle", dir0)
		if clip.is_empty():
			continue
		var frames: Array = clip["frames"]
		var page: Texture2D = null
		for _try in 120:
			page = pack.get_page(frames[0]["page"], true)
			if page != null:
				break
			await process_frame
		if page == null:
			continue
		var psize := page.get_size()
		var inv_w := 1.0 / maxf(1.0, psize.x)
		var inv_h := 1.0 / maxf(1.0, psize.y)
		var ppm := float(clip["ppm"])
		var pivot: Vector2 = clip["pivot"]
		var sig := CharacterBillboardScript._life_signature_for(cid)
		var pre_frames := []
		for fi in frames.size():
			var fr: Dictionary = frames[fi]
			if fr["page"] != frames[0]["page"]:
				continue
			var nfi := (fi + 1) % frames.size()
			var nfr: Dictionary = frames[nfi]
			if nfr["page"] != fr["page"]:
				nfr = fr
			var anc_a: Vector2 = fr["offset"] - pivot
			var anc_b: Vector2 = nfr["offset"] - pivot
			var ra: Rect2 = fr["rect"]
			var rb: Rect2 = nfr["rect"]
			var uva := ra.grow(-0.5)
			var uvb := rb.grow(-0.5)
			var q_size := ra.size / ppm
			var q_off := Vector2((anc_a.x + ra.size.x * 0.5) / ppm, (-anc_a.y - ra.size.y * 0.5) / ppm)
			var du := (anc_b.x - anc_a.x) / maxf(1.0, ra.size.x)
			var dv := (anc_b.y - anc_a.y) / maxf(1.0, ra.size.y)
			var su := ra.size.x / maxf(1.0, rb.size.x)
			var sv := ra.size.y / maxf(1.0, rb.size.y)
			pre_frames.append({
				"r0": Vector4(q_size.x, q_size.y, q_off.x, q_off.y),
				"r1": Vector4(uva.position.x * inv_w, uva.position.y * inv_h, uva.size.x * inv_w, uva.size.y * inv_h),
				"r2": Vector4(uvb.position.x * inv_w, uvb.position.y * inv_h, uvb.size.x * inv_w, uvb.size.y * inv_h),
				"r3": Vector4(du, dv, su, sv),
			})
		if pre_frames.is_empty():
			continue
		entries.append({"cid": cid, "page": page, "frames": pre_frames, "sig": sig})
	return entries

func run() -> void:
	out_dir = OS.get_environment("REV3_CROWD_OUT")
	var tag := OS.get_environment("REV3_CROWD_TAG")
	var do_10k := OS.get_environment("REV3_DO_10K") != "0"
	var counts_str := OS.get_environment("REV3_COUNTS")
	if counts_str.is_empty():
		counts_str = "1,12,64,256,1000,2000,5000,10000"
	DirAccess.make_dir_recursive_absolute(out_dir)

	LocalStore.desktop_path = "user://rev3-crowd-bench.cfg"
	LocalStore.set_value("cam_mode", "topdown")
	LocalStore.set_value("cam_proj", "ortho")
	LocalStore.set_value("cam_height", "46.0")
	LocalStore.set_value("world_reflection", "1")
	LocalStore.set_value("world_water", "1")
	LocalStore.set_value("world_lights", "1")
	LocalStore.set_value("world_precip", "1")
	LocalStore.set_value("world_vapour", "1")
	LocalStore.set_value("world_lamphaze", "1")
	root.get_node("TownApi").base_url = "http://127.0.0.1:1/v1"
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0

	var town := (load("res://scenes/town.tscn") as PackedScene).instantiate()
	root.add_child(town)
	await process_frame
	while not town._world.warm_scene_cache_step(16.0):
		await process_frame
	var hud := town.get_node_or_null("HUD")
	if hud != null:
		hud.visible = false
	var cam := town.get_node("Camera3D") as Camera3D
	cam.current = true
	var root_vp := root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(root_vp, true)

	print("[CROWD_INFO] tag=%s tier=%s adapter=%s" % [tag, RenderTierScript.tier_name(), RenderingServer.get_video_adapter_name()])

	# 1) All 13 Residents Showcase along the Canal Quay + Ultra-Close-Up Bidirectional Optical Flow!
	await _set_shot(town, Vector3(-1.5, 1.2, 4.5), 17.5, 13.0, "fair", 1.0)
	var cast13 := await _spawn_13_showcase(town)
	for _f in 10:
		for item in cast13:
			item["bb"].advance_motion(item["vel"] * 0.016, 0.016, cam, item["nd"].position)
		town._sync_batched_shadows()
		town._resident_crowd.flush()
		await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out_dir.path_join("%s_cast13_quay_day.png" % tag))

	# Ultra-close-up on Doubao, Claude, Whale-Maid, Gemini, GLM, GPT (testing bidirectional optical flow mid-stride!)
	await _set_shot(town, Vector3(-6.2, 1.2, 1.8), 7.8, 13.5, "fair", 1.0)
	for _f in 12:
		for item in cast13:
			item["bb"].advance_motion(item["vel"] * 0.016, 0.016, cam, item["nd"].position)
		town._sync_batched_shadows()
		town._resident_crowd.flush()
		await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out_dir.path_join("%s_cast13_closeup_flow.png" % tag))

	# Night quay showcase with glowing lamps & river reflections
	await _set_shot(town, Vector3(-1.5, 1.2, 4.5), 17.5, 22.0, "fair", 1.0)
	for _f in 10:
		for item in cast13:
			item["bb"].advance_motion(item["vel"] * 0.016, 0.016, cam, item["nd"].position)
		town._sync_batched_shadows()
		town._resident_crowd.flush()
		await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out_dir.path_join("%s_cast13_quay_night.png" % tag))

	var stress_out := {
		"tag": tag,
		"tier": RenderTierScript.tier_name(),
		"adapter": RenderingServer.get_video_adapter_name(),
		"cast13_buckets": town._resident_crowd.bucket_stats(),
		"scaling": {},
	}

	if do_10k:
		# Clear node-based showcase avatars & benchmark flat data-oriented 1 -> 10,000 live moving crowd!
		for ch in town._players_root.get_children():
			ch.queue_free()
		await process_frame
		await process_frame
		town._resident_crowd.clear_all_buckets()
		var clip_cache := await _build_clip_cache(town._resident_atlases)
		var n_pages := clip_cache.size()
		print("[CROWD_CACHE] pages=%d" % n_pages)

		await _set_shot(town, Vector3(-2.0, 2.0, -4.0), 58.0, 12.8, "fair", 1.0)
		var bounds := AABB(Vector3(-76.0, -4.0, -56.0), Vector3(152.0, 28.0, 112.0))

		for cs in counts_str.split(","):
			var n_res := int(cs.strip_edges())
			if n_res <= 0 or n_pages <= 0:
				continue
			town._resident_crowd.clear_all_buckets()
			# Partition N agents cleanly across the 13 distinct resident pages (1 MultiMesh draw per page!)
			var per_page_data := []
			var base_per := n_res / n_pages
			var rem := n_res % n_pages
			var global_idx := 0
			for p in n_pages:
				var cnt := base_per + (1 if p < rem else 0)
				if cnt <= 0:
					continue
				var entry: Dictionary = clip_cache[p]
				var pos_x := PackedFloat32Array(); pos_x.resize(cnt)
				var pos_y := PackedFloat32Array(); pos_y.resize(cnt)
				var pos_z := PackedFloat32Array(); pos_z.resize(cnt)
				var vel_x := PackedFloat32Array(); vel_x.resize(cnt)
				var vel_z := PackedFloat32Array(); vel_z.resize(cnt)
				var phase := PackedFloat32Array(); phase.resize(cnt)
				var xbuf := PackedFloat32Array(); xbuf.resize(cnt * 12)
				var r0s := PackedVector4Array(); r0s.resize(cnt)
				var r1s := PackedVector4Array(); r1s.resize(cnt)
				var r2s := PackedVector4Array(); r2s.resize(cnt)
				var r3s := PackedVector4Array(); r3s.resize(cnt)
				var r4s := PackedVector4Array(); r4s.resize(cnt)
				var r5s := PackedVector4Array(); r5s.resize(cnt)
				var r6s := PackedVector4Array(); r6s.resize(cnt)
				var sig: Vector4 = entry["sig"]
				for k in cnt:
					var gid := global_idx
					global_idx += 1
					var ring := int(gid / 96)
					var ang := float(gid % 96) / 96.0 * TAU + float(ring) * 0.17
					var rad := 3.5 + float(ring) * 0.62
					var px := clampf(-3.0 + cos(ang) * rad * 1.15, -66.0, 66.0)
					var pz := clampf(-4.0 + sin(ang) * rad * 0.76, -46.0, 44.0)
					var py := GroundHeight.height_at(px, pz)
					pos_x[k] = px; pos_y[k] = py; pos_z[k] = pz
					vel_x[k] = cos(ang + 1.57) * 0.95
					vel_z[k] = sin(ang + 1.57) * 0.95
					phase[k] = fposmod(float(gid) * 0.137, 1.0)
					var o := k * 12
					xbuf[o] = 1.0; xbuf[o + 5] = 1.0; xbuf[o + 10] = 1.0
					xbuf[o + 3] = px; xbuf[o + 7] = py; xbuf[o + 11] = pz
					r5s[k] = Vector4(1.0, 1.0, 1.0, 0.0)
					r6s[k] = sig
				per_page_data.append({
					"entry": entry, "cnt": cnt,
					"px": pos_x, "py": pos_y, "pz": pos_z,
					"vx": vel_x, "vz": vel_z, "ph": phase,
					"xbuf": xbuf, "r0s": r0s, "r1s": r1s, "r2s": r2s, "r3s": r3s, "r4s": r4s, "r5s": r5s, "r6s": r6s,
				})

			# Warmup + measure live stepping & rendering!
			var sim_ms_arr: Array[float] = []
			var gpu_arr: Array[float] = []
			var cpu_arr: Array[float] = []
			var frame_arr: Array[float] = []
			var draws_arr: Array[float] = []
			var prims_arr: Array[float] = []
			var total_frames := 28
			var warmup := 8
			for f in total_frames:
				var tf0 := Time.get_ticks_usec()
				var ts0 := Time.get_ticks_usec()
				for pd in per_page_data:
					var cnt: int = pd["cnt"]
					var frames_a: Array = pd["entry"]["frames"]
					var nf := frames_a.size()
					var px: PackedFloat32Array = pd["px"]
					var py: PackedFloat32Array = pd["py"]
					var pz: PackedFloat32Array = pd["pz"]
					var vx: PackedFloat32Array = pd["vx"]
					var vz: PackedFloat32Array = pd["vz"]
					var ph: PackedFloat32Array = pd["ph"]
					var xbuf: PackedFloat32Array = pd["xbuf"]
					var r0s: PackedVector4Array = pd["r0s"]
					var r1s: PackedVector4Array = pd["r1s"]
					var r2s: PackedVector4Array = pd["r2s"]
					var r3s: PackedVector4Array = pd["r3s"]
					var r4s: PackedVector4Array = pd["r4s"]
					var r5s: PackedVector4Array = pd["r5s"]
					var r6s: PackedVector4Array = pd["r6s"]
					for k in cnt:
						var nx := px[k] + vx[k] * 0.016
						var nz := pz[k] + vz[k] * 0.016
						if nx < -66.0 or nx > 66.0:
							vx[k] = -vx[k]; nx = clampf(nx, -66.0, 66.0)
						if nz < -46.0 or nz > 44.0:
							vz[k] = -vz[k]; nz = clampf(nz, -46.0, 44.0)
						px[k] = nx; pz[k] = nz
						var o := k * 12
						xbuf[o + 3] = nx; xbuf[o + 11] = nz
						var p_val := fposmod(ph[k] + 0.025, 1.0)
						ph[k] = p_val
						var fi_f := p_val * float(nf)
						var fi := int(fi_f) % nf
						var frac := fi_f - floorf(fi_f)
						var pf: Dictionary = frames_a[fi]
						r0s[k] = pf["r0"]; r1s[k] = pf["r1"]; r2s[k] = pf["r2"]; r3s[k] = pf["r3"]
						r4s[k] = Vector4(smoothstep(0.28, 0.96, frac) * 0.85, vx[k] * 0.25, float(k) * 0.17, 0.72)
					town._resident_crowd.bulk_set_page_agents(
						pd["entry"]["page"], cnt, xbuf, r0s, r1s, r2s, r3s, r4s, r5s, r6s, bounds)
				var sim_ms := float(Time.get_ticks_usec() - ts0) / 1000.0
				await RenderingServer.frame_post_draw
				var f_ms := float(Time.get_ticks_usec() - tf0) / 1000.0
				if f >= warmup:
					sim_ms_arr.append(sim_ms)
					frame_arr.append(f_ms)
					gpu_arr.append(RenderingServer.viewport_get_measured_render_time_gpu(root_vp))
					cpu_arr.append(RenderingServer.viewport_get_measured_render_time_cpu(root_vp))
					draws_arr.append(float(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
					prims_arr.append(float(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)))
			sim_ms_arr.sort(); frame_arr.sort(); gpu_arr.sort(); cpu_arr.sort(); draws_arr.sort(); prims_arr.sort()
			var avg_f := 0.0
			for v in frame_arr: avg_f += v
			avg_f /= float(maxi(1, frame_arr.size()))
			var bstats: Dictionary = town._resident_crowd.bucket_stats()
			var rec := {
				"avg_fps": snappedf(1000.0 / maxf(0.01, avg_f), 0.1),
				"frame_p50_ms": snappedf(_percentile(frame_arr, 0.50), 0.02),
				"frame_p95_ms": snappedf(_percentile(frame_arr, 0.95), 0.02),
				"sim_upload_p50_ms": snappedf(_percentile(sim_ms_arr, 0.50), 0.02),
				"gpu_p50_ms": snappedf(_percentile(gpu_arr, 0.50), 0.02),
				"gpu_p95_ms": snappedf(_percentile(gpu_arr, 0.95), 0.02),
				"cpu_p50_ms": snappedf(_percentile(cpu_arr, 0.50), 0.02),
				"draws_p50": int(_percentile(draws_arr, 0.50)),
				"prims_p50": int(_percentile(prims_arr, 0.50)),
				"crowd_buckets": int(bstats["active_buckets"]),
				"crowd_active": int(bstats["total_residents"]),
				"ram_mb": snappedf(Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0, 0.1),
				"vram_mb": snappedf(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0, 0.1),
			}
			stress_out["scaling"][str(n_res)] = rec
			print("[CROWD N=%5d] fps=%6.1f gpu=%5.2fms render_cpu=%5.2fms sim_upload=%5.2fms draws=%3d buckets=%2d active=%5d ram=%.1fMB vram=%.1fMB" % [
				n_res, rec["avg_fps"], rec["gpu_p50_ms"], rec["cpu_p50_ms"], rec["sim_upload_p50_ms"],
				rec["draws_p50"], rec["crowd_buckets"], rec["crowd_active"], rec["ram_mb"], rec["vram_mb"]
			])
			if n_res in [1000, 10000]:
				root.get_texture().get_image().save_png(out_dir.path_join("%s_crowd_%d.png" % [tag, n_res]))

	var jf := FileAccess.open(out_dir.path_join("%s_crowd.json" % tag), FileAccess.WRITE)
	jf.store_string(JSON.stringify(stress_out, "\t"))
	jf.close()
	print("REV3_CROWD_DONE %s" % tag)
	quit(0)
