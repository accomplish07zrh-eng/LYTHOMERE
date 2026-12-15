# 璃境 · 浮光乐园 | 建筑差异化加强版 V2

本包为完整、直接可解压的 V2 分件馆藏。原 353 个独立资产 ID 均保留，31 个集合重塑结构、体量及立面；其中 9 组原有动效受到对应的重新导出核验。其余 322 件独立 GLB 保持已验基版逐字节原样。此版本与原版本分开，不覆盖原有作品。

- aurelune.blend：V2 可编辑 Blender 4.3.2 母版，米制。
- asset-index.json：全部 353 资产，原点、宿主、分区、动效、SHA256。
- packs/：18 个直接可解压 ZIP，每个含独立 GLB 和对应索引。source/extract_assets.py 可按 ID/区/类别选择提取。
- revision-manifest.json 与 v2-audit.json/md：31 组建筑改造证据与限定复验。baseline-* 是 353 件首次全园基版的独立审计和设计说明；不会将基版审计冒充 V2 所有局部再次验收。
- previews/v2/：真实 V2 Blender 新图；previews/v2-catalog/ 为更新后的全套分件图板，其余 previews/baseline-reference/ 仅为首次基线参考，不是 V2 外观。
- source/ 保留原版完整程序化构建、所有修订模块及渲染工具。复现：先在工作目录以 Blender 4.3.2 执行 source/build_park.py -- --out baseline，得到原版。随后加载 baseline/aurelune.blend 并执行 source/apply_architecture_revision.py -- --out rebuilt-v2 --baseline-index baseline/asset-index.json --baseline-manifest baseline/build-manifest.json --modules revision_variants_misty_street revision_variants_central revision_variants_fantasy revision_variants_interiors revision_variants_thrills revision_variants_water。本机文件、模型种子和版本信息另见 manifest。
- 全部是视觉展示几何与独立资产，不是实建工程设计、安全验收或可运营模拟。

V2 母版 SHA256 bc88de431c5ec8ef599712a76304ce2d2dc2920add5dfc84514a5d2d3b61acdf。

## GitHub 分卷取用

运行 `python3 reassemble.py`（Python 3.11+）逐卷校验及恢复全部大文件。亦可指定 `python3 reassemble.py aurelune.blend` 或单个 `packs/名称.zip`。小于分卷上限的 ZIP 直接解压。完整预览归档 previews.zip 解压得到 previews/，与原交付完全相同。每一分卷及恢复文件 SHA-256 详见 [archive-parts.json](archive-parts.json)。
