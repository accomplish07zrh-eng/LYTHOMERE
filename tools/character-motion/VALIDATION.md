# 人物动作工具实测记录

日期为 2026 年 12 月 4 日，云端时间使用 UTC+08:00。归档范围是通用工具和验证记录。项目方提供的鲸鱼娘设定图由[角色馆藏](../../collection/characters/whale-maid/asset.json)登记，角色权利依该条目说明。工具实验使用的输入副本、试帧、私有任务名、模型权重及运行缓存留在本地忽略目录 `.work/`。

## 模型、实测和馆藏判断

| 项目 | 实际运行结果 | 人物帧验收 | 上游许可 |
| --- | --- | --- | --- |
| MiniMax H3 | 核查官方 Vision + Audio 模型、权重大小、推理路径和地域条款。云端执行地点未获证实，H3 权重未下载，推理未启动。 | 无人物帧。 | MiniMax-H3 自定义许可与使用条款，包含地域限制，并约束输出。 |
| Wan2.1 VACE 1.3B | Windows 成功运行。最终用当前 `source/proof.py` 的 `fr` 睁眼待机和 1.3 秒挥手姿态，输出 17 帧 384×480 视频。Kaggle 任务仍排队，未产生输出。 | **最终试验 0/17 帧通过。** 眼睛保持睁开，袖口与手指仍变形，末段丢失参考的嘴形，蕾丝和刺绣被改写。 | Wan 权重及模型卡标记 Apache-2.0。角色原画权利依角色条目。 |
| Practical-RIFE 4.26 | Windows 上的 RTX 5070 Laptop GPU 已输出 33 张 512×662 PNG，其中 20 张为带透明通道的补帧。13 张原关键帧的像素与时间、整段 3.25 秒的总时长均核对通过。实际运行 19.65 秒，PyTorch 记录 CUDA 峰值分配约 500 MiB。 | 20 张用于制作预览。快速抬手和收手时，指尖、袖口和蝴蝶结细边会变软或被拉扯。稀疏采样还漏掉了原动画结尾的短眨眼。整段保留原骨骼渲染作为馆藏候选。 | 代码 MIT。作者仓库 README 明确给其发布权重 MIT 并允许商用。 |
| U²-Net `u2netp` | Windows ONNX CPU 运行真实正面和斜正面。Kaggle 私有免费 CPU 使用公开鸟图完成 320×320 蒙版推理。 | 模型直接输出只作可编辑蒙版。发缝残底、白色蕾丝和鞋边有明显浅晕，需逐处修订。 | U²-Net 官方代码为 Apache-2.0，rembg 代码为 MIT。rembg 明确区分代码许可和模型权重许可，实测 `u2netp.onnx` 发布条目未另列该转换文件的再分发条款。 |
| SkyTNT AnimeSeg `isnetis.onnx` | Windows ONNX CPU 运行同一正面和斜正面。已导出透明 PNG、接触表及有效图集。 | 保留的耳鳍、头饰蕾丝和鞋边比 U²-Net 完整。发缝及少量外轮廓仍需修绘。两张均可作为拆件底稿，当前未作为人物成品入藏。 | Hugging Face 模型仓库元数据明确标记 Apache-2.0，核对到实测权重的精确修订。 |

### MiniMax H3 官方依据

- [MiniMax 官方实现](https://github.com/MiniMax-AI/MiniMax-H3)、[官方模型仓库](https://huggingface.co/MiniMaxAI/MiniMax-H3/tree/12253298adb81e36757eabebb81d2ba1c0cc70cc) 与 [官方许可证](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/12253298adb81e36757eabebb81d2ba1c0cc70cc/LICENSE)。已核对该修订与当前主分支的 `LICENSE` 字节相同。地域条款排除美国、欧盟、英国与韩国。许可第 V.4 条把地域限制延伸至输出的使用、修改、分发和展示。另有商业条款和可接受使用条款。官方许可把文本编码器所用 Qwen3-VL-32B 的 Apache-2.0 另行列明。
- [Diffusers 官方 H3 文档](https://github.com/huggingface/diffusers/blob/f53d552036a0d1bd5570782a39cd40cfabf112bc/docs/source/en/api/pipelines/minimax_h3.md) 说明首尾帧 FL2VA、参考图 Ref2VA 及多 GPU 方案。[ComfyUI 官方流程](https://docs.comfy.org/tutorials/video/minimax/minimax-h3) 和 [其权重目录](https://huggingface.co/Comfy-Org/MiniMax-H3/tree/4b53a35191437de05370da548e59aeabe2a5a09a) 公开了压缩版本。两个全量 BF16 主干各约 66.28 GB，剪枝 INT8 各约 20.97 GB，剪枝 W6A8 各约 15.98 GB。最小列出的文本编码器权重约 15.69 GB，视频和音频 VAE 另需空间。这里记录的是文件大小，实际显存取决于运行时和卸载方式。[SGLang 官方配方](https://docs.sglang.io/cookbook/diffusion/MiniMax/MiniMax-H3) 和 [Wan2GP 项目说明](https://github.com/deepbeepmeep/Wan2GP) 中的硬件数据为上游资料，当前工作树未复现。

### 权重来源和复现标识

- [Wan 官方模型](https://huggingface.co/Wan-AI/Wan2.1-VACE-1.3B-diffusers/tree/ec4d2cb062b548996b179d493fdd05340de702a1) 与 [Diffusers VACE 文档](https://huggingface.co/docs/diffusers/en/api/pipelines/wan_vace)。当前锁定 `ec4d2cb062b548996b179d493fdd05340de702a1`。本机从 [模型方的 ModelScope 镜像](https://modelscope.cn/models/Wan-AI/Wan2.1-VACE-1.3B-diffusers) 取文件，逐份比对该修订的 Hugging Face LFS SHA-256 或 Git blob 标识。
- [Practical-RIFE 作者仓库](https://github.com/hzwer/Practical-RIFE) 的 `RIFEv4.26_0921`，作者压缩包 SHA-256 为 `1fa9b9cda3d9b8c3e301359e2595960902f97bf926c08598b0e9957a3f3f760e`。代码依赖 PyTorch，测试版本 `2.11.0+cu128`。
- [U²-Net 官方仓库](https://github.com/xuebinqin/U-2-Net) 与 [rembg 的模型许可说明](https://github.com/danielgatis/rembg#models)及 [ONNX 发布条目](https://github.com/danielgatis/rembg/releases/tag/v0.0.0)。实测 `u2netp.onnx` SHA-256 为 `309c8469258dda742793dce0ebea8e6dd393174f89934733ecc8b14c76f4ddd8`。
- [SkyTNT AnimeSeg 模型卡](https://huggingface.co/skytnt/anime-seg/blob/493cb60893f47441b26ec4fb9a306bce9e342982/README.md) 和 [作者推理程序](https://huggingface.co/spaces/skytnt/anime-remove-background/blob/main/app.py)。实测 `isnetis.onnx` SHA-256 为 `f15622d853e8260172812b657053460e20806f04b9e05147d49af7bed31a6e99`。Windows 的两个模型均使用 ONNX Runtime `1.20.1` 的 CPU 执行器。

## Windows 上的 Wan 人物首尾帧

早期两档试验使用旧版闭眼挥手末帧。第一档由本机产生 9 帧 256×320 MP4，含装载 96.22 秒，峰值预留约 4.92 GiB。末帧漏掉闭眼，尾鳍、围裙图案和线稿均有变化，生成了额外的脚底投影，9 帧均未通过。第二档以 384×480 产生 17 帧，用于确认参数能在本机运行。早期素材的结论不能代表当前定稿。更早的公开鸟图试验曾在并行装载文本编码器时以 `0xC0000005` 退出。关闭文本编码器异步装载后，本机角色推理可完成。

最后一次试验用当前角色的 `source/proof.py` 和 `source/sample-motion.mjs`，在 `fr` 方向按 30 Hz 取第 39 次采样，对应 1.300 秒的待机和挥手。原画的普通眼睛与睁眼微笑均在输入接触表上复核。两帧共用相同裁切和中性灰底。输入来自当时的 `runtime/paint.webp`，SHA-256 为 `bb9d5de1fc409b321e656d0323b19fa4c360c66852603edf183f5cf9ea694f6d`。应用同样的 384×480、17 帧、24 步、引导强度 3.5、16 FPS、seed 42 配置。本机 RTX 5070 Laptop GPU，型号总显存 8518041600 字节。CPU 计算文字嵌入、GPU 分段加载模型，含装载 216.88 秒，PyTorch 峰值预留 5643436032 字节（约 5.26 GiB）。

将 MP4 按呈现时刻抽回 17 张 PNG，逐帧和两张输入对照。第 0–8 帧保住睁眼与基本轮廓，头饰蕾丝和裙缘已随背景采样变软。第 9–16 帧手指边缘出现亮碎块，袖口形状随手势漂移，末帧仍缺少输入末帧的微张嘴形。金线和围裙鲸纹的细节在过程中也出现变化。RGB 视频无透明层，17 帧均只留作本机评审，未加入馆藏动画。证据为 `.work/wan-character-current-endpoints/provenance.json`、`.work/wan-character-current-20261204-223641/run.json`、`review-1.png` 至 `review-3.png` 及 `take.mp4`。源画稿、模型及人物视频未上传云端。

## Kaggle 免费任务与清理状态

使用官方 Kaggle CLI `2.2.5` 和既有 OAuth。Notebook 和输出均为私有，只读取公开示例图和模型。2026 年 12 月 4 日 22:49（UTC+08:00）再次通过官方 SDK 与同一 OAuth 确认两项任务仍在排队。抠图任务在 22:41 确认为完成。

| 私有任务 | 最后状态 | 会话及产物 |
| --- | --- | --- |
| Wan T4 | v1、v2 均 `QUEUED` | 未观察到运行中机器，无 MP4。v2 在 21:50:35 接收。 |
| RIFE CPU | v1 `QUEUED` | 未观察到运行中机器，无云端补帧。 |
| U²-Net CPU | v1 `COMPLETE` | 执行已结束，已取回并验证报告。ONNX Runtime `1.32.0`、320×320 蒙版、Alpha 约 0–1，含小文件下载用时 1.43 秒。 |

两项排队任务仍保留在私有队列。所用 CLI 没有按版本取消入口。官方 SDK 的取消调用需要会话 ID。状态、产物列表和日志查询均未返回该 ID，私有 Notebook 及其排队记录仍保留。免费 GPU 周配额复查仍剩余 17.27 / 30 小时。Colab 返回 Pro 账户和可用设备规格，接口无法确认零额外计费入口，本次未创建 Colab 运行时。公开依据见 [Kaggle CLI Notebook 配置](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels_metadata.md) 和 [Colab 资源说明](https://research.google.com/colaboratory/faq.html)。

## 工具实际验证

- Windows 上用真实骨骼挥手渲染生成透明和视频样本，验证抽帧、定时、Alpha 图集、脚锚和姿态导出。视频轨道对可见头部、手部及尾鳍的最大误差约 0.11 像素。被遮挡的另一侧前臂达 12.50 像素，自动追踪标记已提示人工修正。该轨道可作为动画师编辑的参考。
- 在有意添加位移的 8 张角色帧上，脚锚注册消除了 20 像素位移，保留原来的 550 ms 总时长及 205 ms 事件。还检查了 OpenRaster 合成图层输入，并实际操作过 Tk 点位窗口的点击、换帧和保存。
- 补帧前标记了两处应保持的眼睑区间。对照时把原骨骼帧缩放至相同像素尺寸，按同一呈现时刻逐帧检查眼睛、袖口、尾鳍、鞋、裙边和围裙。只让模型对存在且能看清的相邻姿态做补间。
- `python -m unittest -v test_motion` 通过 5 项。覆盖不等帧时长及原始 Alpha、脚锚与循环事件、扩边及坏图集拒绝、确定性构建、相对关节角度和源帧变动检查。`python -m ruff check . --exclude .work` 通过。CLI 另验证了真实角色视频图集、插值试验图集、脚锚试验图集、静态抠图及 OpenRaster 图集。

供本机审核的文件在 `.work/rig-wave/wave-held-review.webp`、`.work/visual-review/rife-matched-1.png` 到 `rife-matched-5.png`、`.work/visual-review/matte-front.png`、`.work/visual-review/matte-front-right.png`、`.work/rig-wave/tracking-measurements.json` 与 `.work/cloud-evidence/cpu-matte/matte-report.json`。发布记录保留公共来源和上述实测数据。
