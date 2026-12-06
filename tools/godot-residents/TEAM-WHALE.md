# 从团队已入库的八张静姿重建鲸鱼步态

这个离线入口读取团队 Git checkout 中的八张 706 × 814 `projected-rest.png`。先按现有素材清单验证各 PNG 的 SHA-256、锚点、俯角和密度，再用本馆藏的 `runtime/mesh.bin`、`runtime/rig.json`、`runtime/motions.json`、`pose.js` 和 `source/sample-loop.mjs` 驱动连续网格。输出八向待机、走、跑，共 24 段、448 帧，遵循[居民协议 v1](FORMAT.md)。八张已入库静姿可追溯至团队提交 `2574a0ec2a914cea8115dda1dcd862ba33c5d32c`。每次输出的 `provenance.json` 保留实际 Git 提交和文件哈希。静姿、图集、角色审片结论由团队的本地目录管理。

这里使用的是单层静姿。像素取自该团队 checkout，馆藏仅提供绑定、网格和步态曲线。被遮住的衣服和手脚细节不会自动出现，原画表情替换也超出该输入。输出适合离线集成和试播。已复核的上游许可按各原作适用，团队的既有静姿记录和馆藏登记没有给这批新烘动画提供独立发行许可。输出标为 `local-only`。

在 LYTHOMERE 根目录运行。装好 Python 3.11+、Node.js 22+ 和 Python 依赖后可断网重建。第二个参数必须是新的本地目录。

```powershell
python -m pip install -r tools/godot-residents/requirements.txt
$team = 'D:/dev/aureth-restoration-20261206'
$pack = 'D:/dev/whale-walk-local'
python tools/godot-residents/rebuild_team_whale.py $team $pack
$env:AURETH_CHARACTER_PACK = $pack
godot --path "$team/godot"
```

播放器读取 `AURETH_CHARACTER_PACK` 需要包含居民图集加载器的团队版本。还在原始团队基线的 checkout 可先用独立探针解码全部方向，原始基线仍可作为八张画稿的输入。

```powershell
godot --headless --path tools/godot-residents/godot-probe -- $pack
```
