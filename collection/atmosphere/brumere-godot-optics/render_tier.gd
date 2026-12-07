class_name RenderTier
extends RefCounted
## Hardware-aware unified rendering tier detector (GPU / iGPU / Pure CPU).
## Single world, single 128-material PBR asset contract, single artistic soul across all tiers:
## - Tier.GPU  (0): Discrete GPUs (RTX / RX / Arc) — native 4K ultra optics, 1024px reflections, 4-split shadows, full detail.
## - Tier.IGPU (1): Integrated GPUs (AMD Radeon 610M / Intel UHD/Iris) — 1080p 60+ FPS, FXAA, tuned LOD & analytic GI/AO.
## - Tier.CPU  (2): Pure CPU Software Rasterizers (D3D12 WARP / Mesa llvmpipe / SwiftShader) — 720p 60+ / 1080p 30+ FPS,
##                  full 128-layer PBR + 64-ray baked GI/AO + real-time heightfield soft shadows + dynamic reflections + mist.

enum Tier {
	GPU = 0,
	IGPU = 1,
	CPU = 2,
}

static var _resolved := false
static var _tier: int = Tier.GPU
static var _adapter_cached := ""


static func reset_cache() -> void:
	_resolved = false


static func current() -> int:
	if _resolved:
		return _tier
	_resolved = true
	var ov := OS.get_environment("AURETH_RENDER_TIER").strip_edges().to_lower()
	if ov == "cpu" or ov == "software":
		_tier = Tier.CPU
		return _tier
	if ov == "igpu" or ov == "integrated":
		_tier = Tier.IGPU
		return _tier
	if ov == "gpu" or ov == "dgpu" or ov == "high":
		_tier = Tier.GPU
		return _tier

	var adapter := RenderingServer.get_video_adapter_name()
	_adapter_cached = adapter
	var low := adapter.to_lower()
	if low.is_empty():
		# Headless CLI / unit test environment defaults to GPU path unless overridden.
		_tier = Tier.GPU
		return _tier

	for tok in ["llvmpipe", "basic render", "warp", "swiftshader", "lavapipe", "software", "gdi generic", "softpipe"]:
		if low.contains(tok):
			_tier = Tier.CPU
			return _tier

	# Discrete GPU whitelist checked BEFORE integrated substrings (prevents false positive on discrete Radeon RX).
	for dtok in ["rtx", "gtx", "geforce", "quadro", "radeon rx", "radeon pro", "rx 5", "rx 6", "rx 7", "rx 8", "rx 9", "arc a", "arc b"]:
		if low.contains(dtok):
			_tier = Tier.GPU
			return _tier

	for itok in ["610m", "660m", "680m", "740m", "760m", "780m", "uhd graphics", "hd graphics", "iris", "radeon(tm) graphics", "radeon graphics", "vega 3", "vega 6", "vega 7", "vega 8", "mali", "adreno", "powervr"]:
		if low.contains(itok):
			_tier = Tier.IGPU
			return _tier

	_tier = Tier.GPU
	return _tier


static func is_cpu() -> bool:
	return current() == Tier.CPU


static func is_igpu() -> bool:
	return current() == Tier.IGPU


static func is_gpu() -> bool:
	return current() == Tier.GPU


static func tier_name() -> String:
	match current():
		Tier.CPU: return "cpu"
		Tier.IGPU: return "igpu"
		_: return "gpu"


static func configure_viewport(vp: Viewport) -> void:
	if vp == null:
		return
	match current():
		Tier.CPU:
			vp.msaa_3d = Viewport.MSAA_DISABLED
			vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
			vp.use_debanding = false
		Tier.IGPU:
			vp.msaa_3d = Viewport.MSAA_DISABLED
			vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA
			vp.use_debanding = true
		Tier.GPU:
			# Keep crisp MSAA_2X on discrete GPU (default project setting).
			pass


static func reflection_edge_budget(cam_span: float, is_ortho: bool) -> float:
	match current():
		Tier.CPU:
			return 256.0 if (not is_ortho or cam_span >= 30.0) else 360.0
		Tier.IGPU:
			if is_ortho and cam_span < 28.0:
				return 576.0
			return 448.0
		_:
			if is_ortho:
				if cam_span < 28.0:
					return 1024.0
				elif cam_span < 52.0:
					return 768.0
				return 576.0
			return 768.0


static func reflection_dynamic_interval() -> float:
	match current():
		Tier.CPU: return 0.50
		Tier.IGPU: return 0.10
		_: return 0.033


static func lod_level_for_span(cam_span: float, is_ortho: bool) -> int:
	# 0 = full LOD0 craftsmanship, 1 = overview high-precision (<0.5px error),
	# 2 = compact architectural LOD2, 3 = Pure-CPU ultra-lean LOD3 (intact buildings & crowns)
	var t := current()
	if t == Tier.CPU:
		if not is_ortho or cam_span < 20.0:
			return 2
		return 3
	if t == Tier.IGPU:
		if not is_ortho or cam_span < 20.0:
			return 1
		return 2
	# Tier.GPU: full LOD0 at close/mid, provably <0.5px LOD1 at wide town overview
	if is_ortho and cam_span >= 44.0:
		return 1
	return 0


static func hide_micro_tiles_for_span(cam_span: float, is_ortho: bool) -> bool:
	if not is_ortho:
		return false
	match current():
		Tier.CPU: return cam_span >= 9.0
		Tier.IGPU: return cam_span >= 24.0
		_: return cam_span >= 44.0
