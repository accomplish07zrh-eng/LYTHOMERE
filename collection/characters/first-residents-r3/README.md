# 初来者 R3 · 十二位居民

`first-residents-r3` 登记了 12 位角色和文心的手动轮椅造型，共 327 段、7,896 帧、414 页 WebP 图集。制作序列采用透明 PNG。Godot 运行格式用 JSON 记录各帧时长、画布锚点、图集页和裁切位置。逐角色的原设定 SHA-256、母版记录 SHA-256、授权范围、动作及帧数见[机器可读登记](register.json)。

## 人物与动作

Claude、豆包、Gemini、智谱 GLM、GPT · 白龙、Grok、Kimi、MiniMax、Mistral、Qwen、文心一言、鲸鱼娘均有八向待机、走路、跑步。文心另有同样八向的轮椅待机、推行与加快推行。13 种造型各 24 段，合计 312 段。方向依次为正前、右前、正右、右后、正后、左后、正左、左前。

另有 15 段单次动作，在下列朝向制作。

| 角色 | 动作 | 朝向 | 段数 |
| --- | --- | --- | ---: |
| 豆包 | 跺脚 `foot-tap` | 左前 | 1 |
| 鲸鱼娘 | 挥手 `wave` | 左前 | 1 |
| 鲸鱼娘 | 伸懒腰 `stretch` | 正前、右前、正右、正左、左前 | 5 |
| 鲸鱼娘 | 提裙礼 `curtsey` | 正前、右前、左前 | 3 |
| 鲸鱼娘 | 犯困 `drowse` | 正前、右前、正右、正左、左前 | 5 |

## 来源与授权

十二份设定板由项目方提供。十一位角色沿用各自交付档案中的 `pending-originator-permission`，对外发行和再授权待权利方核明。文心的轮椅造型归在文心名下。鲸鱼娘既有公开作品按[原馆藏的指定项目归档条款](../whale-maid/asset.json)使用。R3 交付记录为 `project-archive-only`，新烘焙动作仅供内部交接与评审，独立公开发行权待核。公开登记的校验值用于核对文件身份。原型项目的来源说明可参阅[上游权利记录](https://github.com/lmy414/ai-chan-sheets/blob/main/RIGHTS.md)。

## 维护者领取与还原

完整源包及图集已归档在受限的 `first-residents-r3` 草稿。维护者已逐件核对 6 个附件的字节数和 SHA-256。具有本库写入权限的维护者登录 GitHub，在[璃境 Releases](https://github.com/accomplish07zrh-eng/LYTHOMERE/releases) 打开标为 **Draft** 的该版本，把以下六个附件下载到同一目录。

| 附件 | 字节数或用途 |
| --- | ---: |
| `Aureth-First-Residents-Complete-R3.zip.001` | 1,073,741,824 |
| `Aureth-First-Residents-Complete-R3.zip.002` | 1,073,741,824 |
| `Aureth-First-Residents-Complete-R3.zip.003` | 1,073,741,824 |
| `Aureth-First-Residents-Complete-R3.zip.004` | 364,169,556 |
| `SHA256SUMS.txt` | 546 字节，四片和完整 ZIP 的五个 SHA-256 |
| `README.md` | 1,271 字节，领取与还原说明 |

四片是同一 ZIP 的连续字节。从璃境仓库根目录执行下列命令，把 `DOWNLOADS` 换成附件所在目录。工具读取本页随附的[校验清单](SHA256SUMS.txt)，核对下载清单和各片字节数，按 `.001` 至 `.004` 原序拼接并验证每片及整包。还原需要额外约 3.59 GB 空间。

```sh
python collection/characters/first-residents-r3/restore.py DOWNLOADS
```

校验成功后，在下载目录打开 `Aureth-First-Residents-Complete-R3.zip`。需核对完整源包时请使用第一行。第二行仅标识同版独立 Godot 运行包。

| 已核验的文件 | 字节数 | SHA-256 |
| --- | ---: | --- |
| `Aureth-First-Residents-Complete-R3.zip` | 3,585,395,028 | `5fdf7290edb66fad74b323fca98470dbde7c813f7d18137fe746e73c557ac696` |
| `First-Residents-Godot-Local.zip` | 257,946,429 | `9678e12533050bb26f34b2063a529a04667852405f3b8968c914ae75fb0223c2` |

完整 ZIP 根目录的 `First-Residents-Masters.zip` 收录制作母版。`First-Residents-Portable.zip` 收录逐帧 PNG 和规则切图。从这一层打开 `sequences.json` 可按人物、动作、朝向找到帧，从 `resident-runtime/index.json` 可找到相应运行图集。整包里面另有同名的 `SHA256SUMS.txt`，用于核验解压出的内部文件。
