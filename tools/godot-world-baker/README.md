# Godot World Spatial Super-Tile Baker (v3) & Multi-Resolution Profiler Suite

Reusable offline spatial batching compiler and multi-resolution (`720p / 1080p / 1440p / 4K`) GPU/CPU/Pass-Ablation/Crowd/Soak verification toolkit for Godot 4 `gl_compatibility` worlds (OpenGL 3.3 & WebGL 2.0).

## Contents

- `bake_world_batches.gd` (v3): Offline headless Godot `SceneTree` compiler that:
  - Maps all 98+ scene material stems into an open 42+ layer physical PBR ecosystem (`registry.json`) backed by a 3-row 2D `RGBAF` Material LUT (zero `CUSTOM` vertex attributes, zero fixed array cap).
  - Automatically computes world-space box-projected UVs + orthonormal tangents for untextured GLB surfaces and normalizes 90°-rotated masonry wall UVs.
  - Decouples micro-detail geometry (`grass`, `petal`, `inner`, 348K+ tris) into `micro_*` tiles (`shadow=false`, `reflect=false`) with zero visible geometry loss.
- `rev2_bench.gd`: Multi-resolution (`720p / 1080p / 1440p / 4K` via exact offscreen `SubViewport`), 4K pass-by-pass ablation, pan/zoom, `1 -> 1,000` live resident crowd scaling, 600-frame stability soak, and 46-view screenshot benchmark harness.
- `profiler_bench.gd` & `compare_46_views.py`: Round-1 baseline profiler and deterministic 46-view SSIM/PSNR/MAE comparator.
