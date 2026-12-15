# 雾汀门棚与铁路 · 离线重建

本目录可随 `tools/brumere-rail` 一起迁移。公开内容限本次修订的算法、选择参数、相对文件名、计数和 SHA-256。作者需自行合法持有对应的本地资产。包中没有原件、成品网格、坐标表、贴图、实拍或游戏运行代码。生成物仍受原资产授权约束，整个输出目录请留在本地。

## 选对输入

顺序为 **`f679091` → 门棚 `garden246` → 铁路主层 `bridge` → 垫座 `seats`**。`--world` 指向合法快照内的 `godot/assets/world`。版本名用于找快照，实际按文件字节核对。换行转换、重烘和混用新版文件都会影响 SHA。

| `--part` | 起点和所需文件 | 生成的 `patch/` |
|---|---|---|
| `all`（默认） | `f679091`，下列两组所需文件都取门棚前的版本，共 368 项 | 59 项，含十栋 GLB、47 个批次、清单和净空表 |
| `awning` | `f679091`，十栋原始 GLB、布局、清单、净空表和 351 个被引用批次，共 364 项 | 39 项，完成 `garden246` |
| `rail` | 已完成 `garden246`，34 个铁路相关批次、清单、净空表、布局、铁路与桁架 GLB、`rail_survey.gd`、`rail_transit.gd`，共 41 项 | 34 项，已合并铁路两层 |

铁路主层用同格近景几何恢复远景缺面，垫座层随后处理柱帽和一处杆脚。最后一层没有 `tile_1_0_lod2.res`、`tile_1_0_lod3.res`，这两份必须保留主层结果。优先使用工具合成的 `patch/`。

## 复现

从库根目录运行。只读检查及测试仅需 Python 3.11+ 标准库。重建另需本机 Godot 4.7.2 稳定版。含铁路时还需 NumPy、SciPy、zstandard。参考环境是 64 位 Python 3.13.14、NumPy 2.3.3、SciPy 1.16.2、zstandard 0.25.0。请用能在 `-I` 下找到这些包的解释器。工具不下载依赖。

```powershell
$tool = 'tools/brumere-rail/rebuild.py'
python -B -I -S -X utf8 $tool check
python -B -I -S -X utf8 tests/test_brumere_rail.py -v
```

下例假设快照、引擎和新输出都在库外。按本地情况替换相对路径。若已持有门棚完成态，只需将 `$part` 改为 `rail`，将 `$world` 指向该快照，并选另一个新输出目录。

```powershell
$part = 'all'
$world = '../local-input/f679091/godot/assets/world'
$godot = '../local-tools/Godot_v4.7.2-stable_win64.exe'
$out = '../local-output/rebuild-01'
python -B -I -S -X utf8 $tool preflight --part $part --world $world
if ($LASTEXITCODE) { throw '输入版本不匹配' }
python -B -I -X utf8 $tool build --part $part --world $world --godot $godot --out $out
if ($LASTEXITCODE) { throw '重建中止，请勿安装残留文件' }
python -B -I -S -X utf8 $tool verify --part $part --out $out
```

只有 `build` 写文件。`--out` 必须是库和输入工程之外尚不存在的目录。工具复制空工程到输出区，串行以 headless 读写指定批次，不开源工程、不导入、不重烘。为整套重建预留约 150 MB 本地工作空间。数值库、Godot 版本和压缩器可能影响字节结果，任何一层签名不符都会中止。

`verify` 通过后，按 `install.json` 将 **`patch/` 的内容** 覆盖到同一输入版本的可写副本内 `godot/assets/world/`。工具不会安装。`runs/`、`models/`、`engine/`、`runtime/` 是本地中间物，可能含私有坐标和路径，切勿入库。只验补丁或核对安装后的副本可分别使用以下命令。

```powershell
python -B -I -S -X utf8 $tool verify --part $part --patch "$out/patch"
python -B -I -S -X utf8 $tool installed --part $part --world '../local-copy/godot/assets/world'
```

完整链路安装后使用 `installed --part all`。如按两项分开安装，先核对 `installed --part awning`，再核对 `preflight --part rail`，最后使用 `installed --part rail`。详见 [验证边界](VERIFICATION.md)。
