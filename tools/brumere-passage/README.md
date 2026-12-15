# 雾汀镇 · 通道边缘与凸窗修订

这组工具把四项局部建模修订保存为可读的参数和计算步骤。作者提供对应版本的原始 GLB，就能在本地重建指定成品。没有原件也可以通过合成样例学习和测试规则。

- [passage.py](passage.py) 读取 GLB、调整局部构件、逐项核对访问器极值，并检查输入与输出的 SHA-256。
- [recipes.json](recipes.json) 记录每个文件的局部参数、预期顶点数和两端校验值。
- [校验记录](VERIFICATION.md) 列出真实文件比对结果、凸窗法线范围修正和复测方法。
- [独立测试](../../tests/test_brumere_passage.py) 使用程序构造的小样例，不需要游戏文件。

## 使用

在璃境根目录执行。使用 Python 3 标准库，实测版本为 CPython 3.13。`-B` 关闭字节码缓存，`-X utf8` 让中文诊断在重定向时也按 UTF-8 输出。命令中的 `originals` 和 `reference` 均指作者自己的本地目录。

只验证一个原件时，文件名须与下表完全一致。默认在内存中完成重建和双向哈希检查，无需提供成品。

```sh
python -X utf8 -B tools/brumere-passage/passage.py originals/lot-28-bay.glb
```

批量处理时把四个原件平铺在同一目录。如果已有对照成品，按同名文件逐字节核对。省略 `--compare` 仍会检查两端的 SHA-256。

```sh
python -X utf8 -B tools/brumere-passage/passage.py originals --compare reference
```

需要保存时，加 `--out` 指定一个**尚不存在**的目录，父目录需已存在。所有指定文件先通过校验，再逐一写入和回读。程序不覆盖原件、既有结果或对照文件。写盘中断可能留下不完整的新目录，应检查退出状态和回读结果。

```sh
python -X utf8 -B tools/brumere-passage/passage.py originals --out rebuilt
```

不必把四个原件集中到一起。也可以逐个指定原文件和对照文件，路径与模型内部引用互不影响。

```sh
python -X utf8 -B tools/brumere-passage/passage.py originals/courtyards.glb --compare reference/courtyards.glb
```

## 已有上一版凸窗成品时

旧成品中凸窗已经收窄。指定 `--from-previous` 后，工具会先核对旧成品的完整 SHA-256，直接读取第 61、66 号法线访问器的单精度分量，只修正 JSON 里过期的极值。它不再执行几何变形，并核验整个 BIN 块逐字节相同。只接受一个旧版 `lot-28-bay.glb`，传原件、修正版、目录或其他文件都会失败。两种重建方式必须产生同一个新摘要。

```sh
python -X utf8 -B tools/brumere-passage/passage.py previous/lot-28-bay.glb --from-previous --out fixed
python -X utf8 -B tools/brumere-passage/passage.py originals/lot-28-bay.glb --compare fixed/lot-28-bay.glb
```

其他三份成品与上一版完全一致。已经有这三份成品时，只需更新凸窗。请用修正后的凸窗作为 `--compare` 的新对照。

## 四项改动

所有筛选都在对应 mesh 的局部坐标中完成，单位为米，Y 轴向上。顶点数按 GLB 中的记录计，含同一角点因不同面而拆开的记录。编号从零开始。

| 原始文件名 | 选中顶点 | 做法 |
| --- | ---: | --- |
| `courtyards.glb` | 523 | 用 X 范围、最低高度和 XZ 斜向投影选出临通道的一条边。铺面、石构、铁件、木件一起沿该方向挪 0.14 米。只动选中一侧。 |
| `waterfront-life.glb` | 252 | 以木件网格自身的最大 X 为边界，在指定高度范围内选取距边界不足 15 毫米的端点。沿 X 收回 0.145 米。 |
| `build-neighbourhood-routes.glb` | 192 | 把八个石构件排成四对立板与压顶。以首块中心为锚，读取各块原朝向后重定向。逐级前进 0.24 米、下降 0.15 米、半宽增加 0.026 米。 |
| `lot-28-bay.glb` | 3,848 | 以 Z 为 1.95 米的平面为基准，将整组凸窗的进深压到原来的 43%。按三角形连接关系和重合角点排除延伸出选区的构件。 |

**局部计算。** 庭院的 `axis_xz` 同时决定筛选方向和移动方向。台阶的 `origin_from_first_box` 是相对偏移，`yaw_cos_sin` 给出新朝向。每块保留原来八个角的对应关系，法线与切线同步旋转。凸窗用 `z′ = pivot + (z − pivot) × ratio`。法线 Z 除以比例，切线 Z 乘以比例，然后分别归一化，保留切线第四分量。索引、UV 和材质均沿用输入。凸窗法线和切线的可选极值按写回后的单精度值更新，保留未变化的数字写法。

**编辑副本。** 如需研究别的尺寸，可复制规则为 `study.json`，只调整所需条目的 `parameters`，用 `--recipes study.json` 指定。原件哈希、顶点数和成品哈希始终生效。修改参数导致输出变化时，程序报告实际摘要并停止写入。新方案应另行审核并在自己的规则副本中登记独立的目标摘要，不能当作原版复现结果。请保留发布的规则和校验记录。

## 使用边界

本目录仅提供原创修订参数、数学操作和验证代码。未收录基础模型、逐点替换表、贴图、世界布局、碰撞、导航或运行时工程。原件及其衍生文件的使用与分发由各自的授权决定。不要把自备原件、对照文件或重建结果随本工具发布。

工具支持四份登记原件，以及专供 `--from-previous` 使用的一份旧成品。重新导出、调整顶点顺序、改写 JSON 或换用其他版本都会改变原件摘要。GLB 中保留的外部资源引用仍由作者在本地解析。工具不读取引用的贴图，不联网，也不生成运行时分块。
