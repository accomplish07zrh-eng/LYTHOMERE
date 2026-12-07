# 雾汀镇 Godot 4 光学着色器与超块材质套件 · Brumère Godot Optics

> 精致而合理，唯美又朦胧 —— 面向 Godot 4 `gl_compatibility`（OpenGL 3.3 / WebGL 2.0）的高性能光学着色器合集。

![雾汀镇四时光学预览：正午 / 深夜 / 细雨 / 降雪](preview.jpg)

## 核心技术特性

1. **零 `CUSTOM` 顶点属性的 UV2-LUT `Texture2DArray` 超块着色管线**
   - `town_finish_array.gdshader` / `leaf_finish_array.gdshader` / `two_sided_array.gdshader` / `emissive_array.gdshader` 与 `super_tile_materials.gd`。
   - 规避 Godot 4.7.2 GLES3 后端 `ARRAY_CUSTOM_RGBA8_UNORM` 仅绑定 `.r` 通道的底层缺陷：用标准 `UV2` 索引精确 Uniform LUT（`mat_c0` / `mat_c1`），实现零量化误差、单超块每材质族 1 次 Draw Call，全镇静动态合批将宽景 Draw Calls 从 `12,409` 压降至 `426`（**29.1×**）。
2. **昼夜河面光学与岸灯碎金倒影（`river_flow.gdshader`）**
   - 接入 `sky_map` 桥洞与驳岸遮蔽、午夜蓝绒水面调性，以及由 `192×4 RGBAF` `bank_lamps` 查找表驱动的岸灯波光碎金反射（`quayside_glints`）与柔和 ACES 高光滚降。
3. **雨天湿润路面屏空间反射与统一山谷云雾（`valley_mist.gdshader` + `noise-lut.png`）**
   - 预烘焙 `256×256` 无损 `noise-lut.png` 消除启动期 65,536 次 GDScript 噪声循环。
   - 仅在雨天/雨后（`brumere_weather.z > 0.07`）激活屏幕空间湿石板倒影，晴/夜/雪天气零额外 GPU 成本。
4. **有机冬雪、霜花树冠与细腻烟囱水汽（`town_finish_array.gdshader` / `leaf_finish_array.gdshader` / `vapour.gdshader`）**
   - 消除屋顶烟囱投影黑斑与路面对角条纹，为冬季树冠赋予霜雪质感；修正烟囱蒸汽世界尺度缩放。
5. **人物牌匾光学融合与多角色零点光源（`resident_billboard.gdshader`）**
   - 直接采样小镇测绘纹理（`shelter_map` / `sky_map` / `lamp_map` / `shift_map` / `room_grid`），完全替代 57 盏角色专用 `OmniLight3D`；采用单共享 `QuadMesh` + `ShaderMaterial` + Per-Instance Uniform，支持脚底锚定双帧平滑过渡、呼吸微动与角色专属质感标记。

## 配套工具

离线空间超块烘焙器与全 46 机位性能/视觉对照脚本归档于 [`tools/godot-world-baker/`](../../../tools/godot-world-baker/)。

## 权限说明

本作品仅收录原创 Godot 着色器代码、程序生成的噪声查找表及无角色建筑风景预览图，不包含任何受限人物图像资产。
