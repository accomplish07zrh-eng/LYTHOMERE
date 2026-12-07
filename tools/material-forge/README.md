# LYTHOMERE Material Forge & Offline World GI Baker (Rev-3)

## 1. `material_forge_v3.py` — 128-Layer Multi-Scale Physical PBR Generator
- Generates **128 genuinely distinct physical PBR materials** across 10 architectural & natural families (`16x8` grid, 512x512 runtime arrays + arbitrary `1024px / 2048px / 4096px` archival hero masters via `--masters-dir`).
- Generates **8 independent micro-detail maps** (`4x2` grid: `mineral_fine`, `stone_chisel`, `wood_grain`, `metal_brush`, `fabric_weave`, `foliage_vein`, `brick_pitted`, `water_glaze`).
- Emits open `registry.json` (`version: 3`) and Godot 4.7 UTF-8 (no BOM) `CompressedTexture2DArray` `.import` metadata.

## 2. `bake_world_gi_ao.py` — Offline 64-Ray Hemispherical AO, 2-Bounce Colored GI & 16-bit Shadow Height Baker
- Consumes exact world-space triangles streamed from `bake_world_batches.gd` (`BAKE_GI_BIN`).
- Computes 64-azimuth hemispherical horizon AO, warm sunlit-courtyard facade radiosity, turquoise canal caustic under-glow, and `0.55mm`-precision 16-bit world shadow caster heightfields for real-time 12-step soft penumbra shadows on GPU, iGPU, and 100% Pure CPU!
