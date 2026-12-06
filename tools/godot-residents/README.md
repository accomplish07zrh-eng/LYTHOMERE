# LYTHOMERE 居民 Godot 导出器

将馆藏现有的帧图集转换成 [Godot 居民协议 v1](FORMAT.md)。每段动作的每个方向有独立的 JSON 与透明无损 WebP。默认将源帧宽高各减半，页边长不超过 1024 px。`--divisor 1` 保留源像素尺寸，`--divisor 4` 可用于更小的展示。输出目录需是新目录，全部片段验证完才会出现入口索引。

## 从本地交付导出

需要 Python 3.11 或更新版本。烘焙鲸鱼娘原曲线时另需 Node.js 22 或更新版本。

```powershell
python -m pip install -r tools/godot-residents/requirements.txt
python tools/godot-residents/export_residents.py `
  --release <解压后的-packages> `
  --delivery <可选的-unpacked-delivery> `
  --check-sequences --whale-gestures `
  --output <新的-resident-runtime>
```

`--release` 读取 `game/characters.json`、来源、审片和每角色包哈希。提供 `--delivery` 时会核对共同片段的 `clip.json`、`locomotion.json` 和 PNG 页哈希。只有未打包的交付树时，也可单独用 `--delivery`。`--character <id>` 可多次传入，方便单独复查人物。`--check-sequences` 会回切每一帧原图集，逐像素和独立 PNG 核对透明度与所有可见 RGB。

缩小在注册画布网格上进行，滤镜先按 Alpha 加权 RGB，完全透明像素的颜色对缩小结果没有贡献。图集在每个裁片周围加独立的透明 RGB 扩边，逐页解码并验证像素、页尺寸、区域隔离与扩边。画布、落地锚点、每帧时长、步幅与方向由源数据确定。`provenance.json` 记录各自来源及哈希。`verification.json` 记录逐段帧数、页数、运行时大小和校验用时。

`--whale-gestures` 用当前馆藏的原画、加权网格和骨骼曲线烘焙还没有图集的动作。本地交付原有的左前 `wave` 优先，以其余五个原动作的八向试播版补齐。新增动作经像素和解码技术校验，审片状态记为 `pending`。运行包的 `index.json` 是实际动作覆盖的准绳。

## 只使用馆藏的鲸鱼娘

原画、贴图、网格和曲线都在版本管理中。用这条路径可以在没有私人交付包的电脑上重建八向待机、走和跑。工具支持另加 `--whale-gestures`，生成馆藏曲线的八向动作试播。不同的图像库构建版本会影响重新栅格化的边缘值。需要与已审片交付逐像素一致时，直接转换那份归档图集。

```powershell
python -m pip install -r tools/character-motion/requirements.txt
python collection/characters/whale-maid/source/export-sequences.py .cache/whale-sequences
python tools/godot-residents/export_residents.py `
  --catalogue-whale .cache/whale-sequences --check-sequences `
  --output .cache/whale-runtime
```

鲸鱼娘已登记的参考原画与游戏运行来源是 `collection/characters/whale-maid/source/design.webp`、`runtime/paint.webp`、`runtime/rig.json`、`runtime/mesh.bin` 和 `runtime/motions.json`。权利见 [馆藏登记](../../collection/characters/whale-maid/asset.json) 和 [序列记录](../../collection/characters/whale-maid/sequences/README.md)。原馆藏沿用璃境项目发布范围。由这些像素生成的新序列、十一位居民、本地挥手和轮椅交付均为 `local-only`。团队现有的授权鲸鱼娘底图沿用团队的既有项目范围。提交可公开的代码、协议和合成测试素材，生成的角色像素留在 Git 工作树外或 `.cache/` 内。

团队新 checkout 也可仅使用已经入库的八张鲸鱼静姿，离线重建八向待机、走和跑。见[团队静姿重建命令](TEAM-WHALE.md)。

## 验证

```powershell
python -m unittest discover -s tools/godot-residents -v
godot --headless --path tools/godot-residents/godot-probe -- <resident-runtime目录>
```

独立 Godot 工程逐页核对哈希和 RGBA 解码，逐帧读取矩形和时长。Web 预设可用同版本模板导出，将包含十二位居民和鲸鱼原曲线的本地运行目录以 `resident-runtime/` 路径挂载到探针的同源静态目录。网页按动作与朝向请求所需图集，有挥手、回待机、转向、轮椅与 GPT 样例，不依赖镇服。

旧 Action 47532739123 的三个 ZIP 有单独的审计入口。它校验原始 ZIP 的 SHA-256 和 CRC，解码图集、审片 PNG、规则切图、接触表和动态 WebP。旧图集与自己的注册 PNG 的可见 RGBA 一致。规则切图的半透明 RGB 与注册 PNG 有差异，旧走跑的速度、步幅和周期也与新版的本地交付不同。

```powershell
python tools/godot-residents/verify_action.py <三个原始ZIP的目录> --output <核验记录.json>
```

## 合并独立交付包

`assemble_residents.py` 将基础包和独立审片通过的补包组装到新目录。可重复给出 `--base-action` 选择基础包内的动作，其后各补包按自己的索引收录。输出沿用 v1 图集，逐页检查字节数与 SHA-256，并在 `assembly.json` 记录各输入索引的哈希。完整来源保存在各自的制作包。`--demo-roster` 为私下多人演示生成按角色 ID 分配外观的绑定文件。

```powershell
python tools/godot-residents/assemble_residents.py base-runtime reviewed-runtime --base-action idle --base-action walk --base-action run --ambient doubao foot-tap --demo-roster --output resident-runtime
```
