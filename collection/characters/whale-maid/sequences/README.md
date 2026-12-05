# 序列动画 · Sequences

本分区为鲸鱼娘现有八向分层画稿与加权骨骼的离线烘焙结果保留位置，不更改原角色运行时。序列动画与实时骨骼共存；它们不是新画的人物。

| 动作 | 每方向采样帧 | 方向 |
| --- | ---: | ---: |
| idle · 待机 | 32 | 8 |
| walk · 行走 | 12 | 8 |
| run · 跑步 | 12 | 8 |

构建目标：24 段循环、448 张透明帧。实际是否生成并通过验证，以构建记录为准。

每个动作/方向输出 `sheet.png` + `sheet.json`（等尺寸切图）、`clip.json` + `atlas-*.png`（已有运动工具的打包格式）、`locomotion.json`（实际步幅、速度、周期及原地动作说明）以及工具生成的质量记录和预览。全部方向使用同一画布与足底锚点，不以镜像替代已有独立转面。

## 构建

从仓库根目录执行（Python 3.11+、Node 22+）：

```sh
python -m pip install -r tools/character-motion/requirements.txt
python collection/characters/whale-maid/source/export-sequences.py .work/whale-sequences
```

可加 `--action walk --view side` 只导出一个片段。构建目录需为新目录或不含同名片段。原始骨骼和画稿不变。

[Actions 构建产物](https://github.com/accomplish07zrh-eng/LYTHOMERE/actions/workflows/character-sequences.yml) 分动作打包。下载后先复查连续动作和脚底对齐，再选择需要的运行资产入藏。此目录初始只保存说明，不把尚未构建的图片登记为正式馆藏。

现有角色的来源及使用权限见 [人物档案](../README.md) 与 [资产清单](../asset.json)。
