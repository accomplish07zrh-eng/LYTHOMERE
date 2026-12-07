# LYTHOMERE Open Multi-Scale PBR Material Forge

Reproducible procedural PBR authoring pipeline (`Python + NumPy + SciPy + Pillow`) that generates seamless multi-scale architectural, mineral, timber, metallic, botanical, and craft PBR material libraries (`Albedo`, `Normal`, `ORMH[CavityAO/Roughness/Metallic/Height]`, plus 4× close-up micro-detail maps) together with Godot 4 `CompressedTexture2DArray` `.import` manifests and an extensible `registry.json`.

## Usage

```bash
# Runtime 512px CompressedTexture2DArray sheets (42 layers + 4 micro-detail layers)
python tools/material-forge/material_forge.py --out-dir godot/assets/world/materials --size 512 --detail-size 512

# Archival 1024px masters + QA contact sheets
python tools/material-forge/material_forge.py --out-dir out_1024 --size 1024 --detail-size 512 --masters-dir masters_1024 --contact-sheet qa_contact.jpg
```
