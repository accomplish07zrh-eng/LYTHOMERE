# The collection · 馆藏

> An evolving collection of quiet worlds.

## Architecture · 建筑

Built spaces and their structural details.

### [雾汀镇的市集与公共建筑](collection/architecture/brumere-civic-buildings)

市集、旅店、花房、车站、水文室和版画艺廊的可编辑构件、门槛与灯位。

*architecture · public-space · threejs*

[Preview](collection/architecture/brumere-civic-buildings/preview.jpg) · [Manifest](collection/architecture/brumere-civic-buildings/asset.json)

### [雾汀镇的住宅与店铺](collection/architecture/brumere-houses-and-shops)

沿河店面、装订书铺、果园住宅、校表匠的凸窗和与外墙对应的室内陈设。

*architecture · interiors · threejs*

[Preview](collection/architecture/brumere-houses-and-shops/preview.jpg) · [Manifest](collection/architecture/brumere-houses-and-shops/asset.json)

### [雾汀镇的窗、星拱与桥饰](collection/architecture/brumere-river-joinery)

从河街的侧窗到山口的铜牌，十六件可拆用的建筑与铁路饰件。附独立 GLB、原比例合展、可编辑立面图和毫米制绘制源。

*brumere · architecture · railway · joinery · gltf · svg*

[Preview](collection/architecture/brumere-river-joinery/plates/joinery.png) · [Manifest](collection/architecture/brumere-river-joinery/asset.json)

## Atmosphere · 氛围

Light, weather, sky, particles and environmental motion.

### [雾汀镇 Godot 4 第三代三阶同构光学、离线 64 射线 GI 与万人合批套件（Rev-3）](collection/atmosphere/brumere-godot-optics)

面向独显（RTX 5070 4K）、核显（AMD Radeon 610M 1080p 95–101 FPS）与 100% 纯 CPU 软光栅（D3D12 WARP / Mesa Lavapipe 零 GPU 满画质可玩）的统一艺术灵魂渲染套件：包含 128 层多尺度 PBR、离线 64 射线半球 AO + 双反弹彩色 GI、16-bit 建筑高度场 12 步实时软阴影、事件驱动 512×512 WorldLightCache、Early-Z 剖切分离、零拷贝晴日体积雾、遮挡感知双向光流人物与 2D 分块（STRIDE=1024）万人级 MultiMesh 人群渲染器。

*godot4 · shaders · webgl2 · pure-cpu · igpu · 4k · optics · gi-ao · world-light-cache · super-tiles · pbr · multimesh · optical-flow · 10k-crowd · water · weather*

[Preview](collection/atmosphere/brumere-godot-optics/preview.jpg) · [Manifest](collection/atmosphere/brumere-godot-optics/asset.json)

### [雾汀镇 128 层开放式多尺度物理 PBR 材质库与超清母版（Rev-3）](collection/atmosphere/brumere-pbr-materials)

面向雾汀镇与璃境生态的 128 层 512×512 无缝物理 PBR 材质图集（Albedo、Normal、ORMH\[CavityAO/Roughness/Metallic/Height\]）、8 层独立近景双频微细节数组，以及 6 组 1024px/2048px 建筑/河岸/屋面/金属超清归档母版；配开放式 registry.json v3，零硬编码材质上限，原生支持 Godot 4 CompressedTexture2DArray、D3D12/Vulkan/OpenGL 3.3 与 WebGL 2.0。

*pbr · materials · 128-layers · texture2darray · normal-map · ormh · micro-detail · archival-masters · godot4 · webgl2*

[Preview](collection/atmosphere/brumere-pbr-materials/preview.jpg) · [Manifest](collection/atmosphere/brumere-pbr-materials/asset.json)

### [雾汀镇的表面材质](collection/atmosphere/brumere-surface-finishes)

木纹、砖缝、屋瓦、玻璃与金属表面，以及原版天光、遮蔽和街灯测绘对材质的响应。

*materials · procedural-textures · threejs · world-surveys*

[Preview](collection/atmosphere/brumere-surface-finishes/preview.jpg) · [Manifest](collection/atmosphere/brumere-surface-finishes/asset.json)

### [雨过河埠 · 沿岸光色与街石](collection/atmosphere/quays-after-rain)

车辙间的薄雪，湿石上的天光，雾中断续的琥珀色灯影。保留两档河流、分层雾、剖切街面、岸柳与三节车厢的移动光。

*godot4 · gl-compatibility · water · lighting · weather · riverbank*

[Manifest](collection/atmosphere/quays-after-rain/asset.json)

## Characters · 人物

可独立演出、具有自身形体和动作语言的角色。

### [初来者 R3 · 十二位居民动作登记](collection/characters/first-residents-r3)

十二位居民及文心手动轮椅造型的 327 段动作。公开登记收录来源、授权范围、动作覆盖与校验值，完整源包已归档于维护者可领取的受限草稿。

*character · animation · accession-record*

[Manifest](collection/characters/first-residents-r3/asset.json)

### [河岸与田间 · 居民生活动作](collection/characters/resident-river-and-field)

十二位居民和文心的手动轮椅造型。钓竿从手腕甩出，锄尖翻起湿土，水滴从搪瓷壶嘴落下。每个朝向保有原画、足底或轮椅着地点和独立的工具轨迹。

*character · animation · fishing · farming · accession-record*

[Manifest](collection/characters/resident-river-and-field/asset.json)

### [初来者 · 鲸鱼娘](collection/characters/whale-maid)

一位佩戴耳鳍蓝结、着鲸纹围裙的居民。八幅斜俯视转面、可编辑画层、加权网格和角色动作可独立使用。

*character · painted-animation · turnaround · mesh-rig*

[Preview](collection/characters/whale-maid/preview/turnaround.jpg) · [Manifest](collection/characters/whale-maid/asset.json)

## Compositions · 场景

Independent arrangements, spaces and studies.

### [浮光乐园 · Aurelune \| V2 建筑差异化](collection/compositions/aurelune-pleasure-gardens)

完整三岛原创主题园数字场景，353独立分件，31组建筑重塑；实际Blender母版与GLB、复验和源码。

*lythomere · amusement-park · architecture · interiors · landscape · blender · gltf · modular · original-work*

[Preview](collection/compositions/aurelune-pleasure-gardens/preview.jpg) · [Manifest](collection/compositions/aurelune-pleasure-gardens/asset.json)

## Infrastructure · 基础设施

Connections, circulation and civic structures.

### [雾汀河谷线的列车与站桥](collection/infrastructure/brumere-river-line)

客车外壳、座椅、窗帘、顶灯安装点、月台天窗、桥梁与沿岸设施。

*railway · carriages · bridges · threejs*

[Preview](collection/infrastructure/brumere-river-line/preview.jpg) · [Manifest](collection/infrastructure/brumere-river-line/asset.json)

## Nature · 自然

Land, water, plants and organic forms.

### [雾汀河岸与坡地花园](collection/nature/brumere-river-gardens)

岸柳、砾石浅滩、滨水植物、坡地树冠与果园泉池。

*riverbank · plants · gardens · threejs*

[Preview](collection/nature/brumere-river-gardens/preview.jpg) · [Manifest](collection/nature/brumere-river-gardens/asset.json)

### [雾汀镇的垂柳与水岸花草](collection/nature/brumere-willow-sprays)

一冠六枝，一枝两叉，一缕柳丝。附三朵小花的低灌、香蒲等五件地被，八份独立折面图、单件 GLB、原比例合展与透明矢量图。

*brumere · nature · willow · wildflowers · reeds · gltf · svg*

[Preview](collection/nature/brumere-willow-sprays/plates/plate.png) · [Manifest](collection/nature/brumere-willow-sprays/asset.json)

### [浮岛小镇 · 田间作物](collection/nature/kitchen-garden-crops)

胡萝卜、小麦、红白萝卜和水稻，从种子到收获物。旱地与浅水田共用锚点，另附可独立种在立体梯田上的四幅稻株。

*floating-isle-town · crops · soil · game-sprites · svg*

[Preview](collection/nature/kitchen-garden-crops/previews/contact-sheet.png) · [Manifest](collection/nature/kitchen-garden-crops/asset.json)

## Objects · 物件

Everyday things, furnishings and crafted pieces.

### [雾汀镇的街边器物与小艇](collection/objects/brumere-everyday-objects)

从河边系泊的小艇到桌上的杯碟，以及组装这些物件的几何工具。

*street-furniture · boats · threejs*

[Preview](collection/objects/brumere-everyday-objects/preview.jpg) · [Manifest](collection/objects/brumere-everyday-objects/asset.json)

### [雾汀镇的环带泉雕](collection/objects/brumere-orbital-fountain)

广场浅池中的青铜环带、乳白玻璃、星芒与水流，造型源自团队图标。

*sculpture · fountain · threejs*

[Preview](collection/objects/brumere-orbital-fountain/preview.jpg) · [Manifest](collection/objects/brumere-orbital-fountain/asset.json)

### [雾汀镇的书帖、面包与木刻](collection/objects/brumere-workshop-keepsakes)

从针脚留着线尾的书帖，到新割的十字圆包和还沾着漆的扁刷。九件可拆用的小物，附毫米图样、单件 GLB、原比例合展和分层矢量图。

*brumere · objects · bookbinding · bakery · printmaking · gltf · svg*

[Preview](collection/objects/brumere-workshop-keepsakes/plates/plate.png) · [Manifest](collection/objects/brumere-workshop-keepsakes/asset.json)

### [浮岛小镇 · 渔获图标](collection/objects/resident-fishing-catches)

小银鱼、青鳞、浮岛鲈、月光鲤和旧靴子。五枚原创渔获图标，含分层 SVG 源图、透明 PNG、游戏尺寸接触表与 32 像素预览。

*floating-isle-town · fishing · game-icons · svg*

[Preview](collection/objects/resident-fishing-catches/previews/contact-sheet.png) · [Manifest](collection/objects/resident-fishing-catches/asset.json)

---

[Return to LYTHOMERE](README.md) · [Accession guide](docs/ACCESSION.md)
