# 雾汀树木 · 离线整形与核对

持有相应本地资产的作者可以从原始树木 GLB 重建 170 份改动。另有 12 份与原件相同，保留即可。树冠、根系和四档主干分别核过，详见[双端验证报告](VERIFICATION.md)。

本工具包含独立实现的几何算法、本轮修订参数、相对文件名、摘要和合成测试。原模型、成品、贴图、照片、布局坐标、生产明细与游戏源码均须留在本地。请自行确认原资产的使用与分发许可，生成的文件仍受原许可约束。工具不会下载文件、运行游戏、执行本地布局脚本或改动输入。

## 先检查工具

从库根执行以下 PowerShell 命令。GLB 重建、清单和自测只用 Python 3.11+ 标准库。参考环境为 64 位 CPython 3.13.14。

```powershell
$tool = 'tools/brumere-arbor'
python -B -I -S -X utf8 "$tool/arbor.py" check
python -B -I -S -X utf8 tests/test_brumere_arbor.py -v
```

`check` 校验三份 JSON 及其关联。测试用程序生成一小段带接缝的方管和一片三角形，临时目录用后清理。这两条命令不需要任何游戏资产。

## 选对输入和输出

| 快照 | `verify --stage` | 作用 |
|---|---|---|
| `e998837` | `source` | 所有 `build` 的输入，使用当时未改的原始 GLB |
| `1bc4ddf` | `crown` | 树冠与枝条修订完成，可作根系覆盖前的参照 |
| `f679091` | `final` | 本次终态，后续门棚和铁路工具的起点 |

版本号供找档。工具以原始文件 SHA-256 为准。以下路径均为例子，请指向自有的快照和库外输出位置。先试默认的内存重建，只有 `--out` 才会写文件。

```powershell
$src = '../local-input/e998837/godot/assets/world'
$mid = '../local-input/1bc4ddf/godot/assets/world'
$end = '../local-input/f679091/godot/assets/world'
$trees = "$src/models/trees"
python -B -I -S -X utf8 "$tool/arbor.py" build $trees
```

有终态原件时可加 `--compare` 逐字节比对。下例在校验通过后，只写出 170 份有变化的 GLB。也可将输入换成单个登记文件，如 `"$trees/pine.glb"`。`--compare` 对目录模式只检查本次操作选中的文件。

```powershell
python -B -I -S -X utf8 "$tool/arbor.py" build $trees --compare "$end/models/trees" --out '../local-output/trees-final'
```

输出的父目录应已存在。目标必须为独立的新目录，与原件和对照目录互不嵌套。程序先逐份验输入和输出摘要、完成可选字节对比，再逐份重算、独占创建、回读。若写入中途因磁盘等原因中断，请换一个新目录重试。保留原来 12 份未变文件，在自己的工作副本上使用结果。

### 分阶段复核

若要重放两个阶段，可分别输出到两个新目录。按树冠 143 份、根系 72 份的顺序覆盖工作副本，其中 45 份两步都有。已有一次性 `final` 输出就不必再覆盖。

```powershell
python -B -I -S -X utf8 "$tool/arbor.py" build $trees --stage crown --compare "$mid/models/trees" --out '../local-output/trees-crown'
python -B -I -S -X utf8 "$tool/arbor.py" build $trees --stage roots --prior "$mid/models/trees" --compare "$end/models/trees" --out '../local-output/trees-roots'
```

**两次都从 `$trees` 原件计算。** `--prior` 只核对中态对应的 72 个文件，其中 27 份在第一阶段未改。直接把树冠阶段的输出目录拿来做输入会缺文件，也会让两次修订重叠的树重复舍入法线。工具会拒绝错版。没有完整对照时可省略 `--compare` 和 `--prior`，内建的输入和输出哈希检查始终生效。

### 核对完整快照与历史记录

`verify` 检查目录内全部 182 个 GLB。`--baked` 另查 110 份普通地块与清单。`--related` 另查五份关联文件。只拥有 GLB 时省略后两项。`audit.py models` 同时需要三套完整的树目录，会复算三个操作，逐字节比对并检查实际改动边界。

```powershell
python -B -I -S -X utf8 "$tool/arbor.py" verify "$end/models/trees" --stage final --baked "$end/baked" --related $end
python -B -I -S -X utf8 "$tool/audit.py" models $trees "$mid/models/trees" "$end/models/trees"
```

以下命令只适用于持有对应原始生产 CSV 的作者。读取后会比对记录的 SHA、样本和结果。换行转换也会改变原文件 SHA。程序不会生成或输出场景坐标。

```powershell
$records = '../local-input/tree210'
python -B -I -S -X utf8 "$tool/audit.py" ground "$records/grove232/before236.csv" "$records/grove232/C248f.csv"
python -B -I -S -X utf8 "$tool/audit.py" imports crown "$records/r222/import-check.csv"
python -B -I -S -X utf8 "$tool/audit.py" imports final "$records/r240/import-check.csv"
```

### 可选的四档网格核对

只有 `stems.py` 解压 `.res` 时需要本机能导入 `zstandard`，参考版本 0.25.0。因此这一步去掉 `-S`。按顺序执行，每次只读一套世界目录。

```powershell
python -B -I -X utf8 "$tool/stems.py" $end
python -B -I -X utf8 "$tool/stems.py" $end --all-wood
```

默认对比地下连通主干。`--all-wood` 把侧枝一并计算。传 `$src --stage source` 或 `$mid --stage crown` 可重查旧档。脚本只读匹配的布局、树木、清单和第一层为不透明网格的普通地块，并核对报告。版本不符、缺少输入或结果偏离时返回非零退出码。

## 原理与适用范围

- `recipes.json` 为每个改动文件记录 `source`、`crown`、`target` 三个 SHA 及局部规则。`target` 对应 `final`。未变文件单列在 `unchanged`。`batches.json` 保存基础指纹、两次覆盖及五项关联文件的分版指纹。`verification.json` 保存[实测摘要](verification.json)。
- 顶点以 Y 为高度。从地下连通木材出发，按万分之一单位归组接缝，依高度差超过 5 厘米划出四或五个等点数环。归组只用于识别，保留原索引及接缝。
- 成树保留下两环，按 `scale_y`、`offset_y`、`drift` 调整上部与树枝。幼树按倾斜主轴收拢枝梢，叶簇横向缩至 80%。叶片使用节点矩阵，避开地面和金属附件。
- 根系延伸仅降低首环。过渡环按局部斜率校正方向，法线用逆转置，切线用正向变换，保留手性。三组属性的上下界用实际存储的 float32 重新计算。
- 这是指定快照的重建工具。仅支持登记的内嵌 GLB 布局和指定批次格式。编辑参数研究自己的模型时可以单独调用 `fit_wood` 等数学函数。修改过的配方或资产无法通过本版本的重建证明。

四档合批、河岸植被、碰撞与加载数据均只读核对。工具不提供这些资源的生产器。单独更新 GLB 无法同步已经合批的运行场景。
