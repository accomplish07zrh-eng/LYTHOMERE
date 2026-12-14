# R3 居民动作修订与收获制版

此目录接在上一级 `bake.py`、`painting.py`、`fieldwork.py` 和 `install.py` 之后。保留历史工具，用同一批母版复现 161 段修订动作，也可直接从已接入修订的镇服制作三种收获物。仓库中只放源码和手工标注。母版、临时图、角色像素、审片和生成包留在授权的私有目录。

## 输入与版本

- 以璃境 `c311ded` 的 `tools/godot-residents/fishing` 为起点，配合同仓库 `godot-residents`、`character-motion`。需要 `first-residents-r3` 的 `First-Residents-Masters.zip`、已有 `anchors/*.json` 和镇服 `godot`。鲸鱼娘使用原来的 `manifest.json` 与八向 `projected-rest.png`。每个造型需要已注册的 `idle`、活动索引 `resident-runtime/index.json`、片段和图集。
- 复现环境为 CPython 3.13.14 x64、Pillow 12.2.0、NumPy 2.3.3、OpenCV 5.0.0、SciPy 1.16.2。依赖范围见上一级 `requirements.txt`。打包用 Godot 4.7.2 stable 控制台版，直接运行 `--headless --script`。依赖版本或母版变化可能影响像素和 WebP 字节。两个命令都用一个 CPU 工作进程，示例不启动图形窗口或执行资源导入。
- 若当前镇服已有分袖、轮弧、掌心与举麦修订，可直接做收获制版。需要 `godot/tools/bake_garden_harvest.py`、`pack_garden_harvest.gd` 的配套版本和 `godot/assets/crops/{carrot,wheat,rice}_harvest.png` 中所选的透明整图。不要使用竖立的成熟作物或裁掉透明边。

| 作物 | 原图抓点 | 倍率 | 额外倾角 |
| --- | --- | --- | --- |
| carrot | (72, 51) | 0.66 | 无 |
| wheat | (67, 113) | 0.68 | 14 向 |
| rice | (67, 113) | 0.66 | 16 向，末段单独收势 |

画布均为 192 × 160。坐标从左上角起算。收获帧从 0 开始，第 5 帧前固定在种植点，第 5 帧抓取，第 7 帧拔起，第 9 帧举高。旋转和镜像都绕抓点完成。`angles.py` 保存按角色、方向及作物区分的转角。手和物体在母版坐标中对齐，再沿原像素网格缩小一半。`eyes.py` 用闭眼层估算眼区，鲸鱼娘用标注点，正背与后斜无可见眼区。检查结果用于挑选审片帧。

## 在现有镇服追加或重烘收获物

以下 PowerShell 示例将 `$Art`、`$Godot`、`$Master`、`$Private`、`$Engine` 分别设为璃境根目录、镇服的 `godot` 目录、R3 压缩包、私有工作目录和 Godot 控制台程序的绝对路径。`$Private` 放在两个仓库之外。`$Batch` 每轮取一个新目录。

```powershell
$Fish = Join-Path $Art 'tools/godot-residents/fishing'
$Bake = Join-Path $Godot 'tools/bake_garden_harvest.py'
$Pack = Join-Path $Godot 'tools/pack_garden_harvest.gd'
$Batch = Join-Path $Private 'rice-pass'
$Sheets = Join-Path $Batch 'sheets'
$Audit = Join-Path $Batch 'metrics'
$Output = Join-Path $Batch 'harvest'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:OPENCV_OPENCL_RUNTIME = 'disabled'
python -B -X utf8 "$Fish/registered_cast/test_registered.py"
python -B -X utf8 $Bake $Art $Master $Sheets --workers 1 --crops rice --report $Audit
if ($LASTEXITCODE) { throw 'Bake failed' }
& $Engine --headless --single-threaded-scene --audio-driver Dummy --path $Godot --script $Pack -- $Sheets --crops rice --output $Output
if ($LASTEXITCODE) { throw 'Pack failed' }
& $Engine --headless --single-threaded-scene --audio-driver Dummy --path $Godot --script $Pack -- $Sheets --crops rice --output $Output --verify
if ($LASTEXITCODE) { throw 'Readback failed' }
```

- `--crops` 在制图和打包两端传入相同的空格分隔名单。可单选或多选，同时省略则完整重烘三种作物。制图的 `--actors grok --views back-left` 可在一批已完成的裁片中定向重做。打包要求所选作物涵盖活动索引中的所有角色与方向，避免漏装。`--report` 可省略，给出时保存每帧的可见像素哈希、眼区变化量、握点和倾角。
- `--base` 默认读镇服 `garden/harvest`。若上一轮还在外部暂存，传 `--base $Output` 并改用另一个 `--output`。打包器保留未选键及额外元数据。省略 `--output` 写到 `$Sheets/harvest`。输出与来源和在用目录分开。`--verify` 只回读核对。审片通过后才由接入方安装输出的 `<actor>.res`。
- 新旧片段必须对齐。`harvest.py` 逐帧重画原萝卜，与活动图集的可见像素核对后才计算替换矩形。若报 `Base differs`，先检查所选底片、图集和依赖。历史背向动作有两套伸手曲线，直接调用旧版通用姿态可能把肩膀也烘进作物差分。增量追加保留全部旧键，显式重烘所选作物时采用活动底片的握姿。
- 水稻单选会在 13 份资源中添加或更新 104 个键。完整三种合计 312 个键。中间 `.json` 绑定底片、作物图和 WebP 摘要。每个运行键仍只含 `ppm`、`frames` 和 `bytes`。按帧高纵拼，拼回时整块替换，含透明像素。不要用透明混合叠在原萝卜上。

## 复现修订底片

`poses.py` 选择需修的片段并恢复背向手位。`chair_water.py` 处理前臂、轮弧和壶嘴，`cloth.py`、`detail.py` 拆分裙摆、袖口、挂件和握竿挡脸层。前后景遮挡在原画分辨率完成。`fieldwork` 的姿态和浇水函数只在上下文内暂换并在退出时恢复，同一进程内顺序执行。已装好的收获底片无需再做这一步。

重建全套时 `$Sequences` 指向原始 R3 发行动作的 `sequences`，包含 `<actor>/<action>/<direction>/frames/000.png` 等母版帧。原有翻土和播种的锄头、种子及粒子层从这里保留。只重建收获或钓鱼无需此目录。`$Before` 可指向修订前的 `resident-runtime/index.json` 备份，备份引用的原始片段须仍在镇服 `resident-runtime` 下。没有备份时省略 `--reference-index`，读取当前片段的画布、事件和时长。

```powershell
$Rebuild = Join-Path $Fish 'registered_cast/rebuild.py'
$Clips = Join-Path $Private 'registered-clips'
python -B -X utf8 $Rebuild --master $Master --godot $Godot --out $Clips --sequences $Sequences --reference-index $Before --verify-active
if ($LASTEXITCODE) { throw 'Rebuild failed' }
```

`--verify-active` 要求每个新片段的元数据和图集摘要与已安装的修订版一致。若在修订前的镇服生产新片段，省略此选项，在全新目录输出。用 `--actions farm-harvest` 只做 15 段修订收获底片，另可用 `--actors`、`--views` 缩小范围。`selection.txt` 每行对应上一级 `install.py --clip` 的单个参数，`--src` 用 `$Clips`。该清单是不完整方向集合，接入时只选清单内的片段。运行时索引与各档缓存由现有安装流程负责，此工具不发布文件。
