# 通道修订 · 校验记录

用四个自备原件按配方重建，在本地读回全部 **1,400 个访问器**。四份新成品的 **2,800 组极值** 与二进制内实际分量全部一致。逐项核对新旧成品的访问器布局、有效数据字节和完整 BIN 块，读取结果没有变化。前三件整文件与旧版一致。凸窗另从旧成品独立修正 JSON，与从原件重建的结果逐字节一致。

| 文件 | 原件字节 | 重建字节 | 访问器 | 本次与旧成品比较 |
| --- | ---: | ---: | ---: | --- |
| `courtyards.glb` | 6,737,152 | 6,737,152 | 600 | 整文件一致 |
| `waterfront-life.glb` | 2,100,072 | 2,100,068 | 472 | 整文件一致 |
| `build-neighbourhood-routes.glb` | 2,861,516 | 2,861,528 | 225 | 整文件一致 |
| `lot-28-bay.glb` | 334,236 | 334,248 | 103 | 只修 JSON 四个数值 |

四份成品共 12,032,996 字节。下方的 SHA-256 包括头部、JSON、对齐填充和二进制块。可对照 [recipes.json](recipes.json)。

```text
courtyards.glb
  原件  01186ae126ad2011e292e616f928c09e3e1c3fa951bbb7930a1adcb900b44728
  成品  32e4e9a7079fac788cf70f3b297544a6fbb83e36e6ee5413eebf5434b1f064ba
waterfront-life.glb
  原件  3f10352fe7dba18b7f5d4c32d9834218a0abae30f714435e64bfc4c2dc7059fa
  成品  32664b40496208ffafabe094ee195b209d0754bf41bbb062a07346dfc445fb5a
build-neighbourhood-routes.glb
  原件  702f18e4958744e588ed00b3cf3853b2b21fd7e03d1c470c5c04f1c5b21d7f73
  成品  e16b5a94c84c080d0a0854dafd056c5c56b7ab5cf1cad64d6717398b0a172db0
lot-28-bay.glb
  原件  4c0a1600b745771027d5c116c45d725d506ae02a00c99660d105637072c94128
  旧版  1c8e4c8e832117ae0c38bbfec195c529508c3e254521eda93cb1cd91265381bb
  成品  abeedaf688099f154f0c7b2150b7f19c1affdd73a688626366818afcf893ad8f
```

## 凸窗修正

旧成品的法线向量已经更新，有两处访问器仍记录原件的范围。按二进制中实际的每列最小值和最大值更新三个字段，其余字段及未变的分量保持原样。下表按零起始编号列出四个更正分量。

| 访问器 | 字段 | 分量 | 新旧值绝对差 |
| ---: | --- | --- | ---: |
| 61 | `min` | Z | 0.09234398603439331 |
| 61 | `max` | Y | 0.2470577359199524 |
| 61 | `max` | Z | 0.09234398603439331 |
| 66 | `min` | Z | 5.078452325335547 × 10⁻⁹ |

其中最小的差异在单精度下仍然存在。校验按访问器的存储类型比较，不用全局容差掩盖偏差。凸窗旧成品与修正版的 BIN 同为 301,264 字节，SHA-256 均为 `475fc7f7b4b007932fb4ffeee25483c13d8f5e3ba6ec69ef1da89b96760785c0`。从原件到成品仍包含原有的建模操作，只有从旧成品升级时才完全保留原有 BIN。

## 复验

在璃境根目录运行，合成测试仅使用标准库，在测试目录内临时读写并清理样例。CPython 3.13.14 普通模式和优化模式各通过 13 项。测试覆盖四种几何操作、跨选区保护、法切同步、极小偏差、未声明的可选极值、无效值、错误版本、旧成品升级、拒绝重复应用、写前整批检查和写后回读。

```sh
python -X utf8 -B -m unittest discover -s tests -p test_brumere_passage.py -v
python -X utf8 -B -O -m unittest discover -s tests -p test_brumere_passage.py
```

有自备原件和成品时，按 [说明](README.md) 平铺在两个目录中。`reference` 应含本次修正后的凸窗。也可单独检查一个文件。`--compare` 每次比较 64 KiB，包括末尾长度和填充，遇到差异会报告从零计数的首个字节位置。

```sh
python -X utf8 -B tools/brumere-passage/passage.py originals --compare reference
python -X utf8 -B tools/brumere-passage/passage.py previous/lot-28-bay.glb --from-previous --compare reference/lot-28-bay.glb
```

每个文件应出现 `ALL ACCESSOR BOUNDS OK`、`SHA-256 OK` 和 `BYTE MATCH`。两条命令应分别以 `VERIFY OK  4` 和 `VERIFY OK  1` 结束。合成样例只验证程序行为。此处范围核验针对登记文件的静态访问器，不涵盖引擎导入、材质视觉或碰撞。摘要只用于识别版本，模型授权仍由权利人决定。
