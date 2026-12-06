# Painted Loops · 从角色转面烘焙循环动作

每个方向用自己的一张透明全身稿。工具把脚底对齐到同一张画布，切出可编辑的身体和腿，再烘焙 `idle`、`walk`、`run`。八个方向各自交付，左右方向各用自己的画稿。动作在原地循环，游戏可按 `locomotion.json` 给出的参考速度移动角色。

## 安装和试跑

在 LYTHOMERE 检出目录里执行以下 PowerShell 命令。需要 Python 3.11 或更新版本，以及 [requirements.txt](requirements.txt) 中的 NumPy、Pillow 和 OpenCV。图集打包与校验复用上一级 `character-motion` 工具，保留完整工具目录。只有透明稿时无需模型或视频依赖。

```powershell
$tool = 'tools/character-motion/painted-loops'
$work = '.work/loops'
python -m pip install -r "$tool/requirements.txt"
python "$tool/painted_loops.py" build example --workspace $work --view front --action walk
```

上面的例子读取 `$work/actors.json` 中的 `example`，以及 `$work/turns/example/front.png`。对应输出是 `$work/delivery/example/front/walk/`。省略 `--workspace` 时，工作区用脚本旁的 `.work/`。命令行传入的相对路径以执行命令的目录为起点。

### 放入一个角色

角色 ID 同时用作 profile 的键、画稿文件夹名和输出文件夹名。`--profiles FILE` 可直接选择一份 JSON。省略时优先用工作区的 `actors.json`，再用工具自带的 `actors.json`。工具内带一个可修改的 `example` 配置。角色的实测参数随各自的制作母版供给。

可以把下面的 `actors.json` 放进自己的工作区，再按角色调整。

```json
{
  "example": {
    "name": "角色名",
    "style": "轻步行走，发尾稍微滞后",
    "heightMetres": 1.55,
    "idleSeconds": 3.5,
    "walk": [1.12, 0.05, 0.025, 0.64, 0.55],
    "run": [0.77, 0.085, 0.05, 0.36, 0.75],
    "secondary": [0.016, 0.022, 0.012]
  }
}
```

`heightMetres` 用于把动画速度换算成米每秒。`walk` 和 `run` 的五项依次是周期秒数、步幅系数、抬脚高度系数、单脚支撑时长占比（大于 0、至多为 1）、手臂摆动幅度。步幅和抬脚高度按注册后的角色高度缩放。`secondary` 的三项依次控制衣摆、发梢等软部件、尾部摆动。可选 `factor` 调整角色在统一画布上的比例，默认 `1`。可选 `views` 保存板图坐标下的校准点，适用于有 `sourceBoxPx` 的 `design` 或板图缓存。可选 `lidGuides` 按方向提供眼部区域 `[x, y, rx, ry]`，坐标和半径以宽 200、高 400 为基准，用于 `turns` 里的待机眨眼。

### 放入透明画稿

画稿目录按优先级读取 `--override DIR`、工作区 `turns/`、`design/`、`rgba/`。四个目录都按 `<目录>/<id>/<方向>.png` 放画稿。`--turns`、`--design`、`--rgba` 可分别指定路径，`--output` 可指定输出目录。`--override` 可以只放要替换的某个方向。

方向名依次为 `front`、`front-right`、`right`、`back-right`、`back`、`back-left`、`left`、`front-left`。正面为 0°，鼻尖朝画面右侧用正角度，朝左侧用负角度，背面用 180°。在 `design` 中还可用 `side` 或 `three-quarter`，按登记的角度匹配到相应的一侧。单独交每张全身稿，鞋尖、饰物和头发需要留在画内。

同一个角色目录可以放 `views.json`。坐标从裁好的 PNG 左上角开始，X 向右，Y 向下。直接给透明图时工具会尝试从轮廓判断脚底。标点来源会写入 `editable/rig.json` 的 `calibration`。裙摆、尾巴和鞋子挨得近时，可用 `motionGuide` 标出要分层的位置。

```json
{
  "source": {"note": "单独绘制的斜正面"},
  "views": {
    "front-right": {
      "file": "front-right.png",
      "yaw": {"degreesApprox": 40},
      "screenFacing": "screen-right",
      "footRegistration": {"anchorPx": [219, 652]},
      "motionGuide": {
        "soles": [[192, 652], [246, 645]],
        "join": [537, 535],
        "limits": [[157, 219], [219, 285]],
        "waist": [222, 425],
        "neck": [234, 304],
        "arm": [[298, 441, 29, 55, 0.65]],
        "soft": [[335, 489, 64, 94, 0.8]],
        "tail": [[359, 567, 64, 49, 0.9]]
      }
    }
  }
}
```

- `soles` 从画面左到右标记每只可见鞋的接地点，贴近有实色的鞋底。一只鞋被挡住时只标可见的那只，走路和跑步会复用那条腿的画片。`footRegistration.soles` 也可用 `[{ "pixel": [x, y] }]` 标点。`anchorPx` 的 X 用来调整重心位置，接地高度由工具在鞋底附近确认。
- `join` 按鞋的顺序填腿的切入高度，通常接近裙边或裤口。`limits` 按同一顺序填每条腿的左右 X 范围，给靴尖留余量。可选 `legPolygons` 给每条可见腿一个由至少三个 `[x, y]` 点构成的轮廓，顺序与 `soles` 相同，用于分开相邻腿、尾巴或道具。`limits` 仍用于寻找脚底。
- `waist` 和 `neck` 分别标腰和颈根。可选 `arm`、`soft`、`tail` 为局部摆动区域，每项是 `[x, y, 横向半径, 纵向半径, 权重]`，可填多项。手腕和袖口用 `arm`，发梢用 `soft`，尾尖用 `tail`。

## 从设定板裁透明稿（可选）

手头只有三视图板时，可用 `prepare_sources.py` 和本地 AnimeSeg ONNX 权重，以 CPU 抠出正面、朝画面左侧的侧面和背面。`--boards` 指定板图目录，默认是工作区的 `boards/`。`--model` 指定本地权重文件，兼容模型说明见 [人物动作工具实测记录](../VALIDATION.md)。`--board-spec` 指定裁切 JSON，省略时优先用工作区 `boards.json`，再用工具自带的配置。

```powershell
python -m pip install 'onnxruntime>=1.20,<2'
python "$tool/prepare_sources.py" example --workspace $work --boards "$work/boards" --board-spec "$work/boards.json" --model "$work/models/isnetis.onnx"
```

裁切 JSON 也是以角色 ID 为键。`file` 对应 `--boards` 里的板图文件，其余三个字段各填 `[左, 上, 右, 下]`。需要盖掉版面旁注时可用 `erase`，按方向给出若干同格式的矩形，坐标仍相对于整个板图。

```json
{
  "example": {
    "file": "example-board.png",
    "front": [24, 100, 390, 760],
    "side": [420, 100, 770, 760],
    "back": [805, 100, 1170, 760]
  }
}
```

抠出的稿子和 `views.json` 默认写到工作区的 `rgba/<id>/`。如果准备板图时用了 `--output`，烘焙时可用 `--rgba` 指向同一目录。先检查鞋尖、发丝和浅色衣服等边缘，再决定是否用作最终画稿。画稿、模型、工作缓存和产物由使用者单独管理。只分享有权发布的素材。

## 交付、复跑和还原

每个方向产出 `editable/rig.json`、原地参考图、身体和腿图层。精修时可编辑 `body.png`、`leg-*.png` 与 `rig.json`，保持同一画布，再给原命令加 `--reuse-layers`。工具沿用已有分层。更换画稿时使用普通构建，让工具重新分层。`--view` 和 `--action` 都可重复指定。省略动作时烘焙全部三个动作，省略方向时尝试八个方向。

每个动作都带 `sheet.png`、`sheet.json` 和一个或多个 `atlas-*.png`。帧表按行从左到右排列完整的 560×512 等格帧。`clip.json` 采用 `lythomere.motion.clip` v1，记录裁片位置、画布偏移、脚锚和帧时长。图集裁片周围有 5 像素透明扩边。传 `--pack png` 可同时保存单张 PNG。下方命令可从任一种打包结果还原。

```powershell
$clip = "$work/delivery/example/front/walk"
python "$tool/painted_loops.py" unpack $clip --from atlas
python "$tool/painted_loops.py" unpack $clip --from sheet
```

两条命令都在该动作的 `frames/` 里生成按序编号的 PNG。`atlas` 使用 `clip.json` 和图集页，`sheet` 使用帧表和对应 JSON。构建时会用已有图集校验器查格式、图块和时序，再逐帧比对两种还原方式的 Alpha 和可见 RGB。要保留完全透明像素里的原始 RGB，请用 `sheet` 还原。`quality.json` 记录技术检查，画面审核可查看循环 `preview.webp` 和带支撑脚标记的 `contact.jpg`。

`delivery.json` 里的 `rendered` 表示文件已通过校验并写入输出目录。渲染、校验或写入失败会记录 `blocked` 并返回非零退出码。显式选中的方向缺画稿也返回非零。未指定 `--view` 时，缺画稿的方向标为 `missing-art`，只要该角色有可烘焙的方向就会继续。构建中断可能留下 `building`，可在文件解除占用后用原命令复跑。工具逐个替换完整文件，清理本次动作的旧图集页和多余的编号帧。`--pack sheet` 也会清掉该动作先前生成的编号 PNG。`--jobs` 可在同一次构建中并行处理方向。
