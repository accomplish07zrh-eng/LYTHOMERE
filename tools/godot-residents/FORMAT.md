# Godot 居民播放器协议 v1

`resident-runtime/index.json` 是入口。`format` 为 `lythomere.godot-resident-runtime`，`version` 为 `1`。`characters[character_id].clips[action][direction]` 给出相对于 `index.json` 的片段路径。角色 ID 沿用交付目录，如 `gpt`、`whale-maid`、`wenxin`。`characters.wenxin.variants.wheelchair` 指向 `wenxin-wheelchair`，后者的 `variant_of` 为 `wenxin`。动作和方向以索引为准。

方向按屏幕朝向顺时针排列为 `front`、`front-right`、`right`、`back-right`、`back`、`back-left`、`left`、`front-left`。`front` 面朝摄像机，`right` 朝屏幕右。基础动作是 `idle`、`walk`、`run`。鲸鱼娘的 `wave` 只有 `front-left`，62 帧、2550 ms，`loop: false`。一次播完由播放器回到 `idle`。另外五个馆藏原曲线 `look`、`stretch`、`curtsey`、`listen`、`drowse` 可烘成八方向的单次动作。播放器从 `index.json` 读取实际可用的动作和方向，并决定缺失方向的回退。

## 片段字段

`clip.json` 的 `format` 为 `lythomere.godot-resident-clip`，`version` 为 `1`。`character_id`、`action`、`direction` 标识这段动作。`duration_ms` 是 `frames` 依序相加的总时长，`loop` 决定是否回到第 0 帧。帧时长可含小数。可选动作事件在 `events`，每项含 `frame`、`time_ms`、`name`，时间从动作起点算。

- `canvas: [w, h]` 和 `pivot: [x, y]` 用导出后画布的像素坐标，原点在左上，Y 向下。`pivot` 是角色的落地锚点，可以含小数。
- `pixels_per_metre` 是导出后每米像素数。`projection_degrees` 是源画面俯角，`yaw_degrees` 是这个方向的角度。绘制位置和显示尺寸直接用 `pixels_per_metre` 换算，画面已含俯视效果。
- `stride_metres` 是走完一个完整循环的参考世界距离。`speed_metres_per_second` 是该方向的源动作参考速度。根据世界位移同步步态时，可用 `distance / stride_metres` 推进循环相位，或按实际速度与参考速度的比例推进播放时钟。`in_place: true` 表示图像没有积累的根位移。
- `atlases` 每项含 `file`、`size: [w, h]`、`bytes`、`sha256`。`file` 相对于该 `clip.json`。每页为一张静态、直通 Alpha 的无损 RGBA WebP。
- `frames` 每项含从零开始的 `page`、`rect: [x, y, w, h]`、`offset: [x, y]` 和 `duration_ms`。`rect` 是图集内去掉边沟后的可画区域，`offset` 是这块区域在画布上的左上角。帧可共享同一页和矩形，也可有不同的 `offset`。
- `gutter_px` 是每个矩形外的边沟宽度。用线性过滤、关闭 mipmaps。取样区域限定在帧的矩形，开启 `AtlasTexture.filter_clip`。

## Godot 4.7.2 GL Compatibility

以 `Sprite2D` 为例，给 `AtlasTexture.atlas` 设置这一帧的页纹理、给 `region` 设置 `Rect2(x, y, w, h)`，并令 `centered = false`。用 `offset - pivot` 得到贴图左上角相对角色锚点的位置。世界空间绘制时把位置和大小都乘 `目标每米单位 / pixels_per_metre`。`Sprite3D` 可用相同换算把像素映射到朝向摄像机的平面，Godot 3D 的 Y 朝上。

桌面测试可以放在工程外，用 `FileAccess.get_file_as_bytes()` 读本地 WebP。Web 可把目录作为同源静态文件托管，使用 `HTTPRequest` 读所需动作与朝向的 JSON 和 WebP。对页字节调用 `Image.load_webp_from_buffer()`，再用 `ImageTexture.create_from_image()`。运行时按需加载页，并按场景内角色的朝向变化管理缓存。整套资源装进同一个 Web PCK 会在启动时一起传输。使用项目 PCK 时，若预设的 `include_filter` 目前只有 `*.bin`，需要点名加入居民目录内的 `index.json`、`clip.json` 和需要原字节直读的页。Godot 会把项目内的 `.webp` 自动导入为纹理，PCK 内需要 `FileAccess` 直读时，保留页字节并使用非导入扩展名（例如 `.bin`，同步改 `atlases[].file`），或者由项目预设提供等价的原文件打包方式。同源静态目录可直接使用本导出的 `.json` 和 `.webp`。

`distribution` 给出交付范围。`local-only` 的像素、来源和绝对路径只留在本地。手工核对可读同目录的 `provenance.json` 与 `verification.json`，播放器接入只需要 `index.json` 和它引用的片段及 WebP。

单个 `characters[id]` 可含 `ambient_actions`，列出制作者选定、适合站定后播放一次的动作名。仅在 `clips[action]` 明确提供的朝向播放；每个被选片段的 `loop` 为 `false`。开始和结束的姿势应与同朝向待机衔接。省略此字段的包沿用原待机。运行时可依据游戏节奏选择何时播放。
