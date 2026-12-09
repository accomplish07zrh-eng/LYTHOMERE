# 浮岛小镇 · 渔获图标

| 游戏键 | 名称 | 绘制细节 |
|---|---|---|
| `silver_minnow` | 小银鱼 | 窄长冷银鱼身，浅蓝叉尾，一道偏冷的银色侧线。 |
| `green_scale` | 青鳞 | 青绿圆背、叶形鳍，鳞片由玉绿、苔色和淡黄绿叠画。 |
| `floating_perch` | 浮岛鲈 | 暖铜鱼身带深褐竖纹，背鳍每根棘刺单独起笔。 |
| `moonlight_carp` | 月光鲤 | 月白珠光、淡紫长鳍与两条卷曲的长须。 |
| `old_boot` | 旧靴子 | 低帮棕皮鞋，鞋头磨痕、歪斜的鞋带、缝补和旧鞋底。 |

`source/` 中的五张 SVG 可以逐张编辑。贝塞尔轮廓、鳞片、鳍条和磨痕逐项绘制，色洗与颗粒纹理也保存在源图中。图形和纹理均为本次原创。`exports/` 中是交给 Godot 的 192×144、8 位 RGBA 透明 PNG。

[接触表](previews/contact-sheet.png) 的上排按 192×144 原尺寸绘制。下排按 46×34 的收竿结果位、42×30 的渔获卡片位及 32×32 格子等比居中。[32 像素透明预览](previews/preview-32px.png) 按表格顺序横排，共 160×32 像素。两份预览都从 `exports/` 的正式 PNG 生成。

在 Windows 上用 Chrome、Python 和 Pillow 重导。馆藏会保留正式 PNG、两份预览和 [SHA-256 校验清单](SHA256SUMS.txt)。命令中的两个目录会收到对应文件的逐字节副本。

```powershell
python export.py --game-dir /work/town/godot/assets/fish --review-dir /art/river-field/catch-art
```

请把命令中的目录换成本机的游戏仓库与输出位置。Chrome 安装在其他位置时可用 `--browser` 指定。
