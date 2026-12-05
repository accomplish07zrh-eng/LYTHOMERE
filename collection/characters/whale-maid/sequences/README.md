# 鲸鱼娘逐帧动画

| 动作 | 方向 | 每方向帧数 | 循环时长 | 整循环步幅 | 参考速度 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 待机 `idle` | 8 | 32 | 4.545 s | — | 0 m/s |
| 行走 `walk` | 8 | 12 | 0.558 s | 0.48 m | 0.86 m/s |
| 跑步 `run` | 8 | 12 | 0.433 s | 0.78 m | 1.80 m/s |

整循环步幅是同一只脚两次落地之间，角色在地面上走过的距离。另一只脚相隔半个周期落地。八向都使用 353 × 407 画布和 `[180,345]` 地面锚点，画布比例为 255 px/m。导出沿用八套已登记的画层。

每个 `<动作>/<方向>/` 目录包含以下文件。

- `frames/000000.png` 起为整画布透明 PNG。
- `sheet.png`、`sheet.json` 提供固定格子，先从左到右，再换到下一行。
- `clip.json` 引用同目录的 `atlas-*.png`。每个裁片有 8 px 的扩色边，Alpha 为零。裁片按 `offset - pivot` 绘制，页号从零起，`rect` 以页左上为原点。移动目录时保留清单与其图集的相对位置。
- `preview.webp` 为循环预览，`contact.jpg` 为选帧检查图，`quality.json` 记录剪裁、透明边与接缝检查。
- `locomotion.json` 记录速度、步幅、支撑时段、朝向、逐帧相位和投影参数。行走支撑段占每条腿一个周期的 55%，跑步为 42%。

角色移动和计步可以直接使用同一份累积地面距离。逐帧版以 `distance / strideMetres` 的小数部分匹配 `framePhases`，帧之间按清单时长取样。跑步以半帧为采样起点，每个循环包含两帧双脚都处于摆动阶段的姿态。连续播放也可以用 `实际速度 / 参考速度` 缩放播放速率。沿正侧方向时，移动 1 m 对应画布 255 px；沿正前或正后时，再乘 `sin(33.18°)`。实时骨骼的 `solve(view, travelAngleDegrees)` 接受相机相对的实际移动角，角度约定与 `view.angle` 一致，省略时使用该转面的角度。现有的 `pose.js`、`runtime/rig.json`、`runtime/motions.json`、`runtime/mesh.bin` 和 `runtime/paint.webp` 可作为一组接入。

## 构建与复查

从仓库根目录运行，使用 Python 3.11+ 和 Node 22+。

```sh
python -m pip install -r tools/character-motion/requirements.txt
python collection/characters/whale-maid/source/export-sequences.py .work/whale-sequences
python collection/characters/whale-maid/source/audit-feet.py .work/whale-verification walk
python collection/characters/whale-maid/source/audit-feet.py .work/whale-verification run
```

可加 `--action walk --view side` 单独烘焙左侧走路。使用空目录或未包含同名片段的目录。鞋底复查每方向采 24 帧，沿图集纹理追踪真实鞋底色块，扣除其他画层遮挡。以至少 80% 的取样色块可见为统计条件。橙色十字是预期落点，青色圆点是实际可见鞋底的位置。侧面、斜向与背面仍受原画遮挡和固定层序影响。

本次更新使用馆藏既有图集，保留原画的字节和像素位置。鞋底的网格权重、发层边缘的三角面、足部动作和采样工具已更新。上游资料记录了非商业二创和若干未核明的来源，新增透明帧包在本地项目交接。

[上游作品权利记录](https://github.com/lmy414/ai-chan-sheets/blob/main/RIGHTS.md) · [人物档案](../README.md) · [资产清单](../asset.json)
