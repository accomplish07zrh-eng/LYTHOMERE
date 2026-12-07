# Godot World Spatial Super-Tile Baker & Profiler Suite

Reusable offline spatial batching compiler and multi-view performance/visual regression toolkit for Godot 4 `gl_compatibility` worlds (OpenGL 3.3 & WebGL 2.0).

## Contents

- `bake_world_batches.gd`: Offline headless Godot `SceneTree` compiler that merges static GLB placements into spatially partitioned `ArrayMesh` Super-Tiles (`36m` architectural tiles + `48m` shadow-off terrain tiles) and rigid/cutaway dynamic meshes, using **UV2-indexed uniform material LUTs** (zero `CUSTOM0/CUSTOM1` vertex attributes) + exact `big_idxs` oversized-asset records and `256×256` lossless `noise-lut.png`.
- `profiler_bench.gd`: Real GPU/CPU/Draw-Call/Memory/Startup/Pan-Zoom/1–128-Resident stress profiler and 46-view deterministic screenshot capture harness.
- `compare_46_views.py`: Deterministic 8×8 block SSIM, PSNR, and MAE visual comparator across reference (A), baseline (B), and candidate (D) renders.

## Usage

```powershell
# 1. Bake Super-Tiles, rigid dynamic meshes, manifest.json, and noise-lut.png
Godot_v4.7.2-stable_win64_console.exe --headless --path <godot_project> --script res://tools/bake_world_batches.gd

# 2. Capture & profile all 46 official camera views at 1280x720
Godot_v4.7.2-stable_win64_console.exe --path <godot_project> --resolution 1280x720 --script profiler_bench.gd -- <out_dir> <views.json> final46 --all46 --shots

# 3. Compare visual fidelity against Three.js reference (A) and previous Godot baseline (B)
python compare_46_views.py --ref <A_dir> --base <B_dir> --cand <out_dir>
```

## Companion Shaders

See [`collection/atmosphere/brumere-godot-optics/`](../../collection/atmosphere/brumere-godot-optics/) for the companion `Texture2DArray` shaders and runtime material registry.
