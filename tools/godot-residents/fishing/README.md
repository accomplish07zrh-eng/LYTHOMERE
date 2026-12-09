# 河岸与田间 · 烘焙居民动作

输入为璃境 `first-residents-r3` 的 `First-Residents-Masters.zip` 及镇服 `godot` 目录。保留该目录中原始鲸鱼娘的 `manifest.json`、八张 `projected-rest.png` 以及各造型的已注册 `idle` 图集。工具从母版读取每个方向的原画、轮椅着地点和已有闭眼层。人物像素沿用原角色的使用范围。

在璃境仓库根目录安装 `requirements.txt` 中的依赖，然后运行下面的命令。`--actors` 和 `--views` 可只烘一个人物、一个朝向。`--group` 可选 `fishing`、`farm` 或 `both`。

```sh
python -m pip install -r tools/godot-residents/fishing/requirements.txt
python tools/godot-residents/fishing/bake.py --masters /art/First-Residents-Masters.zip --godot /work/town/godot --out /art/river-field --group both --workers 4
python tools/godot-residents/fishing/verify.py --release /art/river-field --workers 2
python tools/godot-residents/fishing/install.py --src /art/river-field/runtime --godot /work/town/godot
python tools/godot-residents/fishing/package_work.py --release /art/river-field
```

`anchors/<角色>.json` 记录原方向画布像素坐标下的肩、肘、掌心与被遮挡的握位。`performance.py`、`fieldwork.py` 记录动作重心、手部轨迹、节奏和事件，`tackle.py`、`field_props.py`、`field_effects.py` 分别绘制随姿态变化的工具、种子、水流和土屑。握竿、握锄的手盖在手柄前，背向被遮住的手由原画遮挡。所有角色沿用对应视图原画的外观，原画已持书、扇或灯的视图保留原有道具，握位以各自标记为准。

同一版可以续烘中断的任务。调整原画、握点或曲线后，使用新的输出目录重烘相应动作，再安装定稿。运行图集使用[现有居民片段格式](../FORMAT.md)。钓鱼根据游戏事件切换片段；田间动作可以直接按名字播放一次。游戏逻辑、农田坐标、鱼种表和网络协议均由使用方管理。
