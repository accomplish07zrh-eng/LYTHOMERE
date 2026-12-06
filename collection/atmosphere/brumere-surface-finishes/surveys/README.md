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

## 街灯四回路测绘

[`shifts.png`](shifts.png) 从同一原版 `brumere-site` 包的 `shifts` 字段提取，对应 `src/street-light.js` 生成并绑定到 `air.streetShifts` 的纹理。[`shifts.json`](shifts.json) 单独登记源包、世界域、通道和校验和，原 `survey.json` 可继续使用。

网格和 `streets.png` 同为 890 × 750，每格 0.2 米。RGBA 依次是公共、晚班、早班、夜间值守四路的辐照度。四个原始字节逐格相加，等于 `streets.png` 的 R。原作用采样后的四路与 `shiftGains` 点积，得到当时的街灯能量。原采样采用线性过滤和边缘夹取。第四通道按数值读，导入设置沿用上文的 Lossless 和通道保护设置。

在馆藏根目录运行同一提取器。`--verify` 用锁定的离线 HTML 对比 PNG 解码后的 RGBA。

```powershell
$surveys = 'collection/atmosphere/brumere-surface-finishes/surveys'
$site = 'D:/dev/aureth-art-evidence-20261206/original/baseline/dist/index.html'
python "$surveys/export_surveys.py" $site "$surveys/shifts.json" .cache/brumere-shifts
python "$surveys/export_surveys.py" $site "$surveys/shifts.json" $surveys --verify
```

## 可选的房间灯光测绘

[`rooms/rooms.json`](rooms/rooms.json) 登记 `lythomere.world-room-lights/1`，包含原版 40 盏灯和第 0 行空记录的完整数据，可独立于 `survey.json` 的三张图使用。离线 HTML 的 `brumere-site` 包并未收录此表，原版在运行时以锁定的 `src/room-lighting.js` 调用 `surveyRoomLights(layout())`。本目录导出器执行这条路径并读取两个纹理中的原始字节。

- [`room-grid.png`](rooms/room-grid.png) 是 178 × 150 RGBA8，每个通道都是独立的灯 ID，0 表示空。单元格为一米，从左到右是 `+X`，从首行到末行是 `+Z`，世界域与原测绘相同。使用最近邻和边缘夹取。Godot 读取原始 PNG 或用 Lossless 导入，关闭 Fix Alpha Border、Premult Alpha 和 mipmaps，采样器省略 `source_color`。第四通道可为 0，同时前三个通道照常保留灯 ID。
- [`room-values.bin`](rooms/room-values.bin) 是 1,968 字节的小端 Float32，3 × 41 RGBA texels，每行 48 字节。灯 ID `i` 对应偏移 `i * 48`。每行依序是 `p.xyz, range`、`axis.xyz, power`、`shift, amber, floor, reserved`。位置、距离和楼板高度用米，`axis` 从灯朝目标，`shift` 的 0–3 是 public、evening、morning、duty。`floor = -1000` 表示不裁地板。第 0 行与保留通道保留原值零。
- JSON 的 `rows` 保留原顺序和 Float32 数值，按每行 `<12f` 回写可得到相同的 `.bin`。精确同步用 PNG 解码后的 RGBA 哈希和 `.bin` 哈希，JSON 同时登记发布 PNG 的容器哈希。

以原版提交 `b85c386e6f5f8c4cdf1d29da3897d4fc494581da` 和其已初始化的馆藏子模块为输入。先在原版 checkout 运行 `npm ci`，再在本馆藏根目录以 Python 3.11+ 和 Node.js 22+ 运行。

```powershell
$rooms = 'collection/atmosphere/brumere-surface-finishes/surveys/rooms'
$original = 'D:/dev/aureth-art-evidence-20261206/original/baseline'
python "$rooms/export_rooms.py" $original .cache/brumere-rooms
python "$rooms/export_rooms.py" $original $rooms --verify
```
