# 雾汀镇原版光学测绘

三张 PNG 收录原版同一世界域的数值栅格。天光和遮蔽来自固定地形、建筑与铁路，街灯来自场景的灯具、橱窗和遮挡。文件从官方离线版的 `brumere-site` 包逐字节提取，和 Godot 本轮接入的三张源 PNG 完全一致。项目方确认这些数据来自自有场景，并指定归入 LYTHOMERE。原版仓库和馆藏记录没有为这些图授予通用再分发许可。[来源和 SHA-256](survey.json)

| 文件 | 尺寸 | 通道用途 |
| --- | --- | --- |
| `sky.png` | 356 × 300 | 地面以上 0.16、2.1、4.7、8.2 米的可见天光比例 |
| `shelter.png` | 356 × 300 | 地面高度、铺装覆盖、上方遮挡、遮挡顶部高度 |
| `streets.png` | 890 × 750 | 街灯辐照度、地面高度、近地环境遮蔽、暖光占比 |

## 世界坐标与 Godot

`lythomere.world-surveys/1` 在 `survey.json` 登记场景、世界域、图幅、线性通道顺序和校验和。世界域是 `X = −84…94 m`、`Z = −83…67 m`，`+Y` 朝上。PNG 从左到右是 `+X`，从第一行到最后一行是 `+Z`。采用像素中心取样。坐标 `(X, Z)` 映射到 `(u, v) = ((X + 84) / 178, (Z + 83) / 150)`。高度字段把 `0…255` 解码为 `sample * 36 / 255 − 2` 米。第四通道携带数值，可能为零；RGB 仍须保留。

Godot 中使用线性数据采样和边缘夹取。纹理导入用 Lossless，关闭 mipmaps、Fix Alpha Border、Pre-mult Alpha，采样器省略 `source_color`。用 Godot 4.7.2 GL Compatibility 实测过，默认的 Fix Alpha Border 会改写第四通道接近零的采样点，关闭后导入纹理的 RGBA 和原包逐字节一致。这里登记原始数据，Godot 的导入设置由下游项目管理。

| Godot 资源路径 | 表面材质采样器 |
| --- | --- |
| `res://assets/world/surveys/sky.png` | `sky_map` |
| `res://assets/world/surveys/shelter.png` | `shelter_map` |
| `res://assets/world/surveys/streets.png` | `lamp_map` |

## 重建与核对

原版提交 `b85c386e6f5f8c4cdf1d29da3897d4fc494581da` 固定馆藏 `9a73be418d36ded7ffe3d16b3cd953180cf657e6`。验证使用该提交生成的 `dist/index.html`，也可用同一发布的 `Brumere.html`。对锁定的源码运行 `npm ci` 和 `npm run build` 可重建输入。`tools/bake-site.mjs` 单独生成的 gzip 数据也已和发布包核对。

```powershell
python -m pip install 'Pillow>=10,<13'
$surveys = 'collection/atmosphere/brumere-surface-finishes/surveys'
python "$surveys/export_surveys.py" <Brumere.html> "$surveys/survey.json" .cache/brumere-surveys
python "$surveys/export_surveys.py" <Brumere.html> "$surveys/survey.json" $surveys --verify
```

提取器用描述文件选择 `Uint8Array` 数据项，检查数据边界、世界域、哈希和 PNG 解码结果。同一工具可通过自定义描述文件提取其他自有场景数据。`fixture/` 里是自编的 2 × 2 网格，第四通道为零的样点带非零 RGB，可验证其数值完整往返。PNG 容器的压缩字节可能随 Pillow 版本变化，发布记录保留本次容器哈希，通道一致性以原始 RGBA 为准。
