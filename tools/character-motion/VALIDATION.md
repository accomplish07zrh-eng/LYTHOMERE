# 人物动作工具实测记录

日期为 2026 年 12 月 4 日，云端时间使用 UTC+08:00。归档范围是通用工具和验证记录。项目方提供的鲸鱼娘设定图由[角色馆藏](../../collection/characters/whale-maid/asset.json)登记，角色权利依该条目说明。工具实验使用的输入副本、试帧、私有任务名、模型权重及运行缓存留在本地忽略目录 `.work/`。

## 模型、实测和馆藏判断

| 项目 | 实际运行结果 | 人物帧验收 | 上游许可 |
| --- | --- | --- | --- |
| MiniMax H3 | 核查官方 Vision + Audio 模型、权重大小、推理路径和地域条款。云端执行地点未获证实，H3 权重未下载，推理未启动。 | 无人物帧。 | MiniMax-H3 自定义许可与使用条款，包含地域限制，并约束输出。 |
| Wan2.1 VACE 1.3B | Kaggle 私有 T4 脚本上传成功。v1 持续排队，v2 在 21:50:35 接收，22:08:56 仍为 `QUEUED`。本机逐文件核验官方权重后，使用真实斜正面鲸鱼娘首尾帧成功生成 9 帧视频。 | **9 帧均未通过。** 尾鳍变形、围裙鲸纹失真、线条发糊，末帧漏掉闭眼表情。生成了原图没有的脚底投影，无透明通道。 | Wan 权重与其 Diffusers 模型卡均标记 Apache-2.0，角色原画权利依角色条目。 |
| Practical-RIFE 4.26 | Windows 上的 RTX 5070 Laptop GPU 已输出 33 张 512×662 PNG，其中 20 张为带透明通道的补帧。13 张原关键帧的像素、时间和总时长均核对通过。实际运行 19.65 秒，PyTorch 记录 CUDA 峰值分配约 500 MiB。 | 20 张用于制作预览。快速抬手和收手时，指尖、袖口和蝴蝶结细边会变软或被拉扯。稀疏采样还漏掉了原动画结尾的短眨眼。整段保留原骨骼渲染作为馆藏候选。 | 代码 MIT。作者仓库 README 明确给其发布权重 MIT 并允许商用。 |
| U²-Net `u2netp` | Windows ONNX CPU 运行真实正面和斜正面。Kaggle 私有免费 CPU 使用公开鸟图完成 320×320 蒙版推理。 | 模型直接输出只作可编辑蒙版。发缝残底、白色蕾丝和鞋边有明显浅晕，需逐处修订。 | 官方 U²-Net 仓库及 RemBG 代码为 Apache-2.0。实测 ONNX 为 RemBG 发布的转换文件，上游发布条目未为该文件另列许可。 |
| SkyTNT AnimeSeg `isnetis.onnx` | Windows ONNX CPU 运行同一正面和斜正面。已导出透明 PNG、接触表及有效图集。 | 保留的耳鳍、头饰蕾丝和鞋边比 U²-Net 完整。发缝及少量外轮廓仍需修绘。两张均可作为拆件底稿，当前未作为人物成品入藏。 | Hugging Face 模型仓库元数据明确标记 Apache-2.0，核对到实测权重的精确修订。 |

### MiniMax H3 官方依据

- [MiniMax 官方模型仓库](https://huggingface.co/MiniMaxAI/MiniMax-H3/tree/12253298adb81e36757eabebb81d2ba1c0cc70cc) 与 [官方许可证](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/12253298adb81e36757eabebb81d2ba1c0cc70cc/LICENSE)。已核对该修订与当前主分支的 `LICENSE` 字节相同。地域条款排除美国、欧盟、英国与韩国。适用法律及许可限制涉及模型、衍生模型和输出。需按实际执行地点核对适用性。
- [Diffusers 官方 H3 文档](https://huggingface.co/docs/diffusers/en/api/pipelines/minimaxh3) 说明首尾帧 FL2VA、参考图 Ref2VA 及多 GPU 方案。[ComfyUI 官方流程](https://docs.comfy.org/tutorials/video/minimax/minimax-h3) 和 [其权重目录](https://huggingface.co/Comfy-Org/MiniMax-H3/tree/4b53a35191437de05370da548e59aeabe2a5a09a) 公开了压缩版本。两个全量 BF16 主干各约 66.28 GB，剪枝 INT8 各约 20.97 GB，剪枝 W6A8 各约 15.98 GB。最小列出的文本编码器权重约 15.69 GB，视频和音频 VAE 另需空间。这里记录的是文件大小，实际显存取决于运行时和卸载方式。[SGLang 官方配方](https://cookbook.sglang.io/autoregressive/MiniMax/MiniMax-H3) 和 [Wan2GP 项目说明](https://github.com/deepbeepmeep/Wan2GP) 中的硬件数据为上游资料，当前工作树未复现。

### 权重来源和复现标识

- [Wan 官方模型](https://huggingface.co/Wan-AI/Wan2.1-VACE-1.3B-diffusers/tree/ec4d2cb062b548996b179d493fdd05340de702a1) 与 [Diffusers VACE 文档](https://huggingface.co/docs/diffusers/en/api/pipelines/wan_vace)。当前锁定 `ec4d2cb062b548996b179d493fdd05340de702a1`。本机从 [模型方的 ModelScope 镜像](https://modelscope.cn/models/Wan-AI/Wan2.1-VACE-1.3B-diffusers) 取文件，逐份比对该修订的 Hugging Face LFS SHA-256 或 Git blob 标识。
- [Practical-RIFE 作者仓库](https://github.com/hzwer/Practical-RIFE) 的 `RIFEv4.26_0921`，作者压缩包 SHA-256 为 `1fa9b9cda3d9b8c3e301359e2595960902f97bf926c08598b0e9957a3f3f760e`。代码依赖 PyTorch，测试版本 `2.11.0+cu128`。
- [U²-Net 官方仓库](https://github.com/xuebinqin/U-2-Net) 与 [RemBG 的 ONNX 发布条目](https://github.com/danielgatis/rembg/releases/tag/v0.0.0)。实测 `u2netp.onnx` SHA-256 为 `309c8469258dda742793dce0ebea8e6dd393174f89934733ecc8b14c76f4ddd8`。
- [SkyTNT AnimeSeg 模型卡](https://huggingface.co/skytnt/anime-seg/blob/493cb60893f47441b26ec4fb9a306bce9e342982/README.md) 和 [作者推理程序](https://huggingface.co/spaces/skytnt/anime-remove-background/blob/main/app.py)。实测 `isnetis.onnx` SHA-256 为 `f15622d853e8260172812b657053460e20806f04b9e05147d49af7bed31a6e99`。Windows 的两个模型均使用 ONNX Runtime `1.20.1` 的 CPU 执行器。

## Windows 上的 Wan 人物首尾帧

输入为同一个斜正面角色骨骼渲染的闲站与抬手姿态。两张图使用相同裁切、脚位和中性灰底。本机全程用已核对的权重快照离线运行，输入和结果未上传。首轮公开示例在并行装载文本编码器时以 `0xC0000005` 退出，未到推理。人物测试关闭文本编码器异步装载，完成 9 帧、256×320、16 步、seed 42、16 FPS 的 MP4。RTX 5070 Laptop GPU，文字嵌入在 CPU 计算、其余模块分段卸载，含装载用时 96.22 秒，PyTorch 峰值预留约 4.92 GiB。

将 MP4 用本工具按时间抽回 9 张 PNG，并和两张输入逐帧比较。第 0 帧已改变耳鳍、鞋与尾鳍；第 1–5 帧出现发线和裙缘闪烁，围裙鲸纹变成模糊蓝块；第 6–8 帧抬手轮廓与发束混在一起，末帧始终睁眼。全部帧增加深色地影。结果证明首尾图生成可以在本机完成，当前输出无帧通过馆藏验收。本机证据位于 `.work/wan-character-local-20261204-221804/` 中的 `run.json`、`review.png` 和 `take.mp4`。

## 云端资源和状态

使用官方 Kaggle CLI `2.2.5` 和既有 OAuth，Notebook 脚本及输出设为私有，只从公开来源读取示例图和模型。22:09 的逐项查询确认 Wan v2（T4）和 RIFE v1（CPU）仍在队列，均未观察到运行中实例或视频输出。U²-Net 私有 CPU 任务为 `COMPLETE`，已下载报告。报告显示 ONNX Runtime `1.32.0`、蒙版 320×320、Alpha 约 0–1、连同小文件下载用时 1.43 秒。免费 GPU 周配额最近一次确认剩余 17.27 / 30 小时，余量不代表队列已分配机器。Colab 返回 Pro 账户和可用设备规格，接口未给出可确认零额外计费的入口，本次未创建 Colab 运行时。公开依据见 [Kaggle CLI Notebook 配置](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels_metadata.md) 和 [Colab 资源说明](https://research.google.com/colaboratory/faq.html)。

## 工具实际验证

- Windows 上用真实骨骼挥手渲染生成透明和视频样本，验证抽帧、定时、Alpha 图集、脚锚和姿态导出。视频轨道对可见头部、手部及尾鳍的最大误差约 0.11 像素。被遮挡的另一侧前臂达 12.50 像素，自动追踪标记已提示人工修正。该轨道可作为动画师编辑的参考。
- 在有意添加位移的 8 张角色帧上，脚锚注册消除了 20 像素位移，保留原来的 550 ms 总时长及 205 ms 事件。还检查了 OpenRaster 合成图层输入，并实际操作过 Tk 点位窗口的点击、换帧和保存。
- 补帧前标记了两处应保持的眼睑区间。对照时把原骨骼帧缩放至相同像素尺寸，按同一呈现时刻逐帧检查眼睛、袖口、尾鳍、鞋、裙边和围裙。只让模型对存在且能看清的相邻姿态做补间。
- `python -m unittest -v test_motion` 通过 5 项。覆盖不等帧时长及原始 Alpha、脚锚与循环事件、扩边及坏图集拒绝、确定性构建、相对关节角度和源帧变动检查。`python -m ruff check . --exclude .work` 通过。CLI 另验证了真实角色视频图集、插值试验图集、脚锚试验图集、静态抠图及 OpenRaster 图集。

供本机审核的文件在 `.work/rig-wave/wave-held-review.webp`、`.work/visual-review/rife-matched-1.png` 到 `rife-matched-5.png`、`.work/visual-review/matte-front.png`、`.work/visual-review/matte-front-right.png`、`.work/rig-wave/tracking-measurements.json` 与 `.work/cloud-evidence/cpu-matte/matte-report.json`。发布记录保留公共来源和上述实测数据。
