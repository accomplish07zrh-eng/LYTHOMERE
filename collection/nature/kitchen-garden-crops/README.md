# 浮岛小镇 · 田间作物

胡萝卜、小麦、红白萝卜和水稻各有种子、幼苗、生长、成熟、收获物五张独立透明图，另有一张斜俯视耕地、一层浅水和四幅独立稻株。稻穗向两侧垂下，收获时系上青绿色绳结。胡萝卜有羽状叶与橙色根，小麦由窄叶长成金麦穗，红白萝卜有宽波边叶与红皮白尖。

- `asset.json` 登记文件路径、画布、锚点、透明边界与 PNG 的 SHA-256 校验值。
- `source/` 含 26 张可编辑 SVG。轮廓、枝叶、描边、高光与部分笔触可在矢量编辑器中逐组编辑。
- `exports/` 含对应的 26 张 192 × 160 RGBA8 PNG。镇服使用其中 21 张，文件与清单中的 `godotPath` 逐字节对应。
- `previews/` 含五张原创作物图。[作物总览](previews/contact-sheet.png) · [Godot 实际尺寸](previews/ui-size.png) · [摆放与抓点](previews/placement-guide.png)

[水稻与小麦对照](previews/rice-placement-guide.png) · [水稻缩小预览](previews/rice-ui-size.png)

## 浅水田

二维画面将 `rice_seed` 至 `rice_mature` 的整幅作物图与 `soil_plot` 叠放。这四幅自带水面。单独的 `rice_paddy` 可用于空浅水田。三维场景改用 `exports/plant-only/` 内的四张透明图，让水光留在地面。实际游戏将种子贴水平面，出苗后竖起纸片。`Sprite3D` 的绘制偏移为 `(0, 32)`。手里的 `rice_harvest` 用 `[67, 113]` 对齐绳结，制版倍率为 0.66。

## 摆放与采收

`soil_plot.png` 放底层。`*_seed.png`、`*_sprout.png`、`*_growing.png` 或 `*_mature.png` 按当前阶段放在上层。两层左上角对齐，共用落地锚点 `[96, 112]`。坐标从原图左上角量，以原图像素计。缩放两层时一起缩放锚点。用 Godot `Sprite2D` 的默认居中方式时，可把节点放在落地点，把绘制偏移设为 `(0, -32)`。

`*_harvest.png` 是可手持或放背包的整份收获物。抓点为胡萝卜 `[72, 51]`、小麦麻绳和水稻绿结 `[67, 113]`、红白萝卜茎束 `[84, 49]`。图标按可见范围等比缩放，留约 2 px 内边距。

红白萝卜在田间用 `radish_mature.png`，拔出后用红皮白尖的 `radish_harvest.png`。手持时把收获图的茎束抓点 `[84, 49]` 对到掌心。

## 小尺寸验证与重导出

最初三种旱地作物在 Godot 4.7.2 的 OpenGL Compatibility 临时预览用同源 PNG、无损导入、线性过滤与 mipmaps，实际渲染并目检了 96 个样格。田格为 72 × 60、48 × 40、32 × 27 px，收获格为 46 × 34、42 × 30、32 × 32 px，均使用两种底色。48 px 宽的田格保留可辨认的叶形。压到 32 px 宽时，种子还看得出已播种，胡萝卜与红白萝卜的单粒形状难以细分。三种收获物在 32 × 32 px 仍有不同剪影。

修改 SVG 后，在本目录执行 `python -B export.py`。地块和旱地作物沿用 Chromium、Chrome 或 Edge 的三倍采样。水田、稻穗和独立稻株使用 PySide6 6.9.3 的 Qt SVG 在透明画布上四倍采样。两者均只读取自包含的矢量图，使用 Pillow 12.2.0 的 Lanczos 滤镜缩到原尺寸。工具随导出更新 `asset.json` 中的校验值。用 `--output` 另存 PNG 到暂存目录时保留原清单，用 `--browser` 可指定浏览器。
