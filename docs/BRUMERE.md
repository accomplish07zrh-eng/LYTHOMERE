# 雾汀镇的馆藏 · Brumère

[雾汀镇](https://github.com/accomplish07zrh-eng/brumere-river-town)沿着河谷生长。这里保存镇中作品的建模和材质源码，游戏仓库保存地块编排、时间、天气和实时渲染。每份预览都取自作品实际运行的画面。

| 馆藏 | 可编辑内容 |
| --- | --- |
| [住宅与店铺](../collection/architecture/brumere-houses-and-shops) | 屋身、屋顶、室内、店铺窗景与门窗细木作 |
| [市集与公共建筑](../collection/architecture/brumere-civic-buildings) | 市集、旅店、水文室、坡顶艺廊，以及门槛和灯位的坐标 |
| [河谷线列车与站桥](../collection/infrastructure/brumere-river-line) | 三节客车、座椅与窗帘、顶灯位置、月台顶棚与桥梁 |
| [街边器物与小艇](../collection/objects/brumere-everyday-objects) | 家具、自行车、杯碟、小艇与共用几何工具 |
| [河岸与坡地花园](../collection/nature/brumere-river-gardens) | 枝叶、岸柳、砾石浅滩、果园泉池与育苗庭院 |
| [环带泉雕](../collection/objects/brumere-orbital-fountain) | 青铜带、玻璃内芯、星芒、池体与水流 |
| [表面材质](../collection/atmosphere/brumere-surface-finishes) | 纹理、粗糙度与日照、潮湿、积雪的材质响应，含[原版天光、遮蔽和街灯测绘](../collection/atmosphere/brumere-surface-finishes/surveys/README.md) |

## 使用源码

每个目录的 `asset.json` 列出入口、组成文件、预览和依赖。单位为米，`+Y` 向上。基础几何和多数独立构件使用局部坐标。例如，河谷线的 `trainCar(materials, index)` 接收材质表和 `0` 至 `2` 的车厢序号，返回 Three.js 对象。沿 `+X` 是车长方向，安装和行驶的位置由使用方决定。

河岸基础、嵌坡建筑和天气材质还需要场景提供地面高度、河岸位置或光照状态。相关模块以 `#brumere/scene/` 导入，每项馆藏在 `dependencies.sceneAdapters` 记录用到的接口。游戏的 Node 包和浏览器导入映射都将它指到游戏自己的 `src/`。馆藏之间的共用构件使用相对模块路径。

游戏的每个提交通过 Git 子模块选择一个确切的馆藏版本。可在[游戏仓库](https://github.com/accomplish07zrh-eng/brumere-river-town)查看启动说明，或在[馆藏目录](../CATALOG.md)浏览作品。
