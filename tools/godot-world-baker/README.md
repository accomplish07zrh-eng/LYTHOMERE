# Godot World Baker & 3-Tier Performance/Parity Bench Suite (Rev-3)

- `bake_world_batches.gd`: Super-Tile v4 compiler with C++ `meshoptimizer` (`ImporterMesh.generate_lods`), vertex-cache optimization, structural edge protection (`max_edge >= 0.62m`), area-compensating foliage thinning (`LOD0 -> LOD1 -> LOD2 -> LOD3`), rigid/cutaway dynamic compilation (`cpu_path` LODs), and GI triangle streaming (`BAKE_GI_BIN`).
- `rev3_bench.gd`: Reproducible 3-tier hardware benchmark (`RTX 5070 / AMD Radeon 610M / Pure CPU WARP & Lavapipe`) across `720p / 1080p / 1440p / 4K` + full ablation pass isolation.
- `rev3_crowd_10k_bench.gd`: 13-resident bidirectional optical-flow showcase + `1 -> 10,000` data-oriented crowd scalability benchmark.
- `audit_tier_parity.py`: Quantitative SSIM / PSNR / MAE / Luma / Sharpness cross-tier and 46-view visual parity verifier.
