# 浮岛小镇 · 田间作物

胡萝卜、小麦、红白萝卜各有种子、幼苗、生长、成熟、收获物五张独立透明图，另有一张斜俯视耕地。胡萝卜有羽状叶与橙色根，小麦由窄叶长成金麦穗，红白萝卜有宽波边叶与红皮白尖。

- `asset.json` 登记文件路径、画布、锚点、透明边界与 PNG 的 SHA-256 校验值。
- `source/` 含 16 张可编辑 SVG。轮廓、枝叶、描边、高光与部分笔触可在矢量编辑器中逐组编辑。
- `exports/` 含对应的 16 张 192 × 160 RGBA8 PNG，与 `res://assets/crops/` 的 PNG 逐字节一致。
- `previews/` 含三张原创作物图。[作物总览](previews/contact-sheet.png) · [Godot 实际尺寸](previews/ui-size.png) · [摆放与抓点](previews/placement-guide.png)

## 摆放与采收

`soil_plot.png` 放底层。`*_seed.png`、`*_sprout.png`、`*_growing.png` 或 `*_mature.png` 按当前阶段放在上层。两层左上角对齐，共用落地锚点 `[96, 112]`。坐标从原图左上角量，以原图像素计。缩放两层时一起缩放锚点。用 Godot `Sprite2D` 的默认居中方式时，可把节点放在落地点，把绘制偏移设为 `(0, -32)`。

`*_harvest.png` 是可手持或放背包的整份收获物。抓点为胡萝卜 `[72, 51]`、小麦麻绳 `[67, 113]`、红白萝卜茎束 `[84, 49]`。图标按可见范围等比缩放，留约 2 px 内边距。

红白萝卜在田间用 `radish_mature.png`，拔出后用红皮白尖的 `radish_harvest.png`。手持时把收获图的茎束抓点 `[84, 49]` 对到掌心。

## 小尺寸验证与重导出

Godot 4.7.2 的 OpenGL Compatibility 临时预览用同源 PNG、无损导入、线性过滤与 mipmaps，实际渲染并目检了 96 个样格。田格为 72 × 60、48 × 40、32 × 27 px，收获格为 46 × 34、42 × 30、32 × 32 px，均使用两种底色。48 px 宽的田格保留可辨认的叶形。压到 32 px 宽时，种子还看得出已播种，胡萝卜与红白萝卜的单粒形状难以细分。三种收获物在 32 × 32 px 仍有不同剪影。

修改 SVG 后，可用已有的 Chromium、Chrome 或 Edge 与 Python Pillow 执行 `python export.py`。工具读取馆藏中登记的矢量画面和本图内部的渐变、裁切定义，从 3 倍大小采样回原尺寸，并更新 `asset.json` 中的 PNG 校验值。用 `--output` 可另存 PNG 到暂存目录，用 `--browser` 可指定浏览器。
