# Brumère 42-Layer Open Multi-Scale Physical PBR Material Ecosystem

Open, data-driven 42-layer physical PBR material atlas (`512×512` per layer, `6×7` grid) and 4-layer close-up dual-frequency micro-detail normal/height atlas (`512×512` per layer, `2×2` grid) authored with [`tools/material-forge/material_forge.py`](../../../tools/material-forge/material_forge.py).

## Channel Layout

- `pbr_base_array.png` (`RGB`, sRGB): Photometrically balanced architectural & natural albedos designed to multiply cleanly with authored vertex pigments.
- `pbr_ormh_array.png` (`RGBA`, linear):
  - `R` = Multi-scale Cavity Ambient Occlusion
  - `G` = Micro-surface Roughness
  - `B` = Metallic mask (brass, bronze verdigris, wrought iron, standing-seam zinc, steel rail)
  - `A` = Physical Height (drives crevice-first rainwater pooling, pocket-first snow accumulation, and waterline moss)
- `pbr_normal_array.png` (`RGB`, tangent-space normal)
- `pbr_detail_array.png` (`RGBA`, `2×2` seamless micro-detail layers: `mineral`, `wood`, `metal`, `organic` tiled 4× at close range and auto-faded by `fwidth(UV)`).
- `registry.json`: Open schema indexing all 42 layers and material physics constants (`water_absorb`, `snow_retention`, `polish`, `normal_scale`, `detail_layer`).

## Extending or Regenerating 1024px Archival Masters

```bash
python tools/material-forge/material_forge.py --out-dir out_1024 --size 1024 --detail-size 512 --masters-dir masters_1024
```
