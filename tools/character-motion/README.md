# Character motion tools · 人物动作制作

工具接受本地视频、绘画帧和骨骼渲染帧。既可以整理成透明逐帧动画，也可以从视频里标出动作轨迹，还可以用已有姿态生成待审的中间帧。路径、骨名和动作名由素材作者决定。

已有角色透明转面时，可用 [Painted Loops](painted-loops/README.md) 烘焙原地待机、走路与跑步，并导出同一格式的逐帧图集。

模型来源、许可证、运行证据与人物帧验收见 [人物动作工具实测记录](VALIDATION.md)。

## 安装与处理流程

在本目录用 Python 3.11 或更新版本运行。基本工具需要 Pillow、NumPy、OpenCV 和 PyAV，后者负责保存视频原始呈现时刻。

```powershell
python -m pip install -r requirements.txt
python motion.py extract input.mp4 .work/take
python motion.py annotate .work/take/source.json .work/keys.json
python motion.py track .work/take/source.json .work/keys.json .work/tracks.json
python motion.py guides .work/take/source.json .work/tracks.json .work/guides --root ground --overlay
python motion.py prepare .work/take/source.json .work/wave-fr --name wave --direction front-right --size 640 828 --pivot 320 774 --tracks .work/tracks.json --review
python motion.py validate .work/wave-fr/clip.json
```

上面的 `prepare` 示例使用已有透明通道的素材。若视频来自有底色的编码，按下面的方式添加蒙版参数。连续 PNG、单张原画或含合成图层的 OpenRaster 通过 `extract` 指定 `--fps 12` 或 `--fps 24000/1001`。`--crop LEFT TOP RIGHT BOTTOM` 先按源文件像素裁去版头和外框。视频自动按呈现时刻解码，`source.json` 保留帧时长和图像哈希。每次导出用新目录，成品确认后再把资源加入馆藏。

### 抠图、脚位和检查

- 已有透明帧可以直接打包。`--masks DIR` 接受逐帧编辑的灰度 PNG 或 Alpha PNG，与抽帧文件同名同尺寸。白色保留，黑色透明，也接受半透明边缘。
- 已知纯背景用 `--key 28ad67`。有干净实景背景板时用 `--plate clean.png`。阈值由 `--threshold 7 46` 控制。如果另外提供蒙版，加 `--known-background` 可对遮罩边缘的 RGB 去掉背景色。在浅底图和白衣接近时，以人工或 AI 蒙版为基础。
- `--refine-key 2` 允许对有已知背景的粗蒙版缩窄边缘。`--hole X Y` 可重复添加，用来打开被发束围住的背景空隙。坐标按源帧填写，并须落在每帧相同的空隙内。形状在移动的部位宜逐帧修蒙版。请在深底和浅底检查蕾丝、耳鳍、辫尾及半透明细节。
- 固定原地姿态可以用 `--anchor X Y`。有机位漂移时，把地面参考点记录成 `ground` 轨迹，再传 `--tracks`。选择代表角色世界落脚点的地面锚，别把抬起的脚当成每帧的地面高度。`--size`、`--pivot` 和 `--scale` 使同一角色的各方向共享统一画布和尺度。
- 使用 `--loop` 描述可循环动作。`quality.json` 记录首尾差、相邻帧差、重复帧、色跳、锐变、裁边、遮罩碎点和轮廓颜色等提示。相邻完全相同的裁片可共享图集位置，每个时间槽仍保留原时长。指标只能指出需要看哪一帧，动作和表情由实际预览决定。
- `--review` 保存全分辨率注册后 PNG，在适合的尺寸与长度下另产连续 `preview.webp`。`contact.jpg` 用深浅双底显示选帧，细小错帧可以直接查看 `review/`。长片保留逐帧预览和时间数据。

可选的本地 AI 蒙版依赖 `onnxruntime>=1.20,<2`。已验证 U²-Net 的 `u2netp.onnx` 和 SkyTNT AnimeSeg 的 `isnetis.onnx`。模型应接受 NCHW RGB。按权重配置设置 `--size`、`--output-index`、归一化方式和输出是否已经过 sigmoid。

```powershell
python -m pip install 'onnxruntime>=1.20,<2'
python motion.py ai-matte .work/take/source.json .work/models/u2netp.onnx .work/masks --size 320 --output-index 0 --probabilities
python motion.py ai-matte .work/take/source.json .work/models/isnetis.onnx .work/anime-masks --size 1024 --output-index 0 --normalization unit --probabilities
```

模型独立下载到 `.work/models/`。AI 蒙版用于进一步修订。先在两种背景上检查发丝、鞋尖和白色布料，再手工修改灰度蒙版，最后走同一 `prepare` 入口。

### 可编辑的关键点

`annotate` 是本机素材制作窗口。左右键换帧，点击图像添加当前点位，Delete 移除当前帧的点，Ctrl+S 保存。也可以直接编辑同一个 JSON，尤其适合给远侧或被遮挡的关节加关键帧。骨骼连接可选，`parent` 只影响导出的相对关节角度。

```json
{
  "version": 1,
  "points": {
    "ground": { "method": "linear", "keys": { "0": [320, 774] } },
    "shoulder.right": { "method": "flow", "keys": { "0": [369, 527], "6": [370, 529] } },
    "elbow.right": { "method": "flow", "keys": { "0": [402, 563], "6": [411, 542] } },
    "hand.right": { "method": "flow", "keys": { "0": [423, 600], "6": [432, 576] } }
  },
  "bones": {
    "upper.right": { "ends": ["shoulder.right", "elbow.right"] },
    "fore.right": { "ends": ["elbow.right", "hand.right"], "parent": "upper.right" }
  }
}
```

帧下标从 0 开始，原点在画面左上。`linear` 用实际毫秒间隔插值。`flow` 在两侧人工锚之间跟踪可见纹理。`flow.one-way` 和 `review` 表示需要看画面，并在遮挡、交叉和画面变形处补人工锚。`guides` 同时输出无文字引导 PNG `maps/`、可选的标注参考 `overlay/` 及 `poses.json`。后者含每帧时刻、原点像素坐标、相对源画面高度的关节位置和基于静置帧的父级局部角度差，可按具体绑定选取轨道。根据模型所需的关键点体系调整骨名和连接后，再用作姿态引导。导出的骨段图使用通用连线，像素颜色不等同于某一模型预训练的姿态输入规范。

### 透明补帧与首尾图生成

`rife_inbetweens.py` 使用 RIFE 4.26 从现有姿态生成中间帧，保留锚点原帧的时间与像素。模型依据 RGB 推断像素如何移动，同一位移也应用到透明度和预乘的线性 RGB，输出直通 Alpha PNG。支援 CPU 和 CUDA，GPU 并非必要。将受信任的 Practical-RIFE 源和作者发布的检查点放在工具工作缓存，再执行以下命令。带透明度的绘画帧或已完成蒙版处理的帧适合这个入口。最后一帧保留原有停留时间。相邻关键姿态节奏由源素材决定。`--hold 7 8` 保留指定关键帧到下一原帧的停留，适合保持眨眼切换。`interpolation.json` 标记了输入关键帧、保留区间和模型生成帧，便于复查。

```powershell
python rife_inbetweens.py .work/sparse/source.json .work/inbetween --upstream .work/models/Practical-RIFE --weights .work/models/RIFEv4.26_0921 --factor 3
```

Wan VACE 的试验入口为 `wan_vace.py`，依赖 CUDA 版 PyTorch 和 `requirements-vace.txt`。提供 `--first`、可选的 `--last`、`--prompt`，并用 `--cache` 指定本机或私有运行时缓存。`--encoder-cpu` 先在 CPU 计算文字嵌入，再把小型嵌入张量交给 GPU。`--offline` 使用已下载的固定版本。也可用 `--checkpoint` 指向独立下载并已核对版本的同一 Diffusers 快照目录。`--demo-public` 只获取 Diffusers 的公开示例图。实测设备、占用和结果见验证记录。 本机 Windows 若在线程并行加载文本权重时退出，可像本次实测一样，在同一 PowerShell 窗口先设置 `$env:HF_DEACTIVATE_ASYNC_LOAD = '1'`。

```powershell
python -m pip install -r requirements-vace.txt
python wan_vace.py .work/vace-take --first first.png --last last.png --prompt 'Fixed camera, same pose proportions, subtle motion' --width 384 --height 384 --frames 17 --steps 24 --seed 42 --cache .work/models/hf --encoder-cpu
```

## 游戏交接格式

`clip.json` 的 `format` 是 `lythomere.motion.clip`，`version` 是 `1`。发布导出目录中的 `clip.json` 和所引用的 `atlas-*.png`。同一角色可逐方向、逐动作使用不同清单。原画、分层、骨骼和世界代码可继续使用各自的生产路径。

| 字段 | 读取方法 |
|---|---|
| `name`, `direction`, `loop` | 动作语义、方向语义、是否循环 |
| `width`, `height`, `pivot` | 注册画布的像素尺寸和共同脚锚 `[x,y]` |
| `atlases[]` | PNG 相对路径及实际像素尺寸。PNG 为 sRGB 编码，直通 Alpha |
| `frames[].page`, `rect` | 图集下标和左上原点的 `[x,y,w,h]` |
| `frames[].offset` | 被裁图块左上角在注册画布中的 `[x,y]` |
| `frames[].durationMs`, `durationMs` | 当前帧与整段动画的毫秒数，允许小数 |
| `events[]` | 任意命名的 `{frame,timeMs,name,data?}`，对应该帧开始时刻 |
| `padding` | 裁片外侧的透明扩色像素数，默认 8 |

以像素坐标绘制时，图块左上角等于 `offset - pivot`，尺寸取自 `rect` 的宽高。若纹理 V 轴向上，从页高换算 Y。每个裁片内外透明像素都扩展邻近色，Alpha 维持为零。按最小显示尺寸检验采样。较深的 mip 层经过的范围可能超过图集间隙，缩得很小时要选更宽的间隙、单图或与现有渲染器使用匹配的 mip 策略。

事件文件示例 `[{"frame":12,"name":"gesture.crest"}]`，由 `--events` 加载。测试命令为 `python -m unittest -v test_motion`。模型、自动生成素材和私有运行证据放进 `.work/`。
