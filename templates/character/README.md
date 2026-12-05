# Character accession template · 新居民入藏模板

将本页中的建议应用于 `collection/characters/<stable-id>/`。目录按作品需要建立；无需全部创建。可直接参照[现有鲸鱼娘](../../collection/characters/whale-maid/)的真实资产结构。

```text
collection/characters/<stable-id>/
  asset.json           # 已有通用馆藏清单
  README.md            # 角色身份、来源、制作与使用说明
  source/              # 原始设定、独立视图、表情、配色、服饰细节
    editable/          # 可选分层源稿
    turns/             # 可选游戏视角转面
  runtime/             # 可选可用的图集、骨骼、网格和动作清单
    clips/             # 可选逐动作/朝向图集；按实际格式组织
  preview/             # 设定板、动作接触表或连续预览
```

人物资料建议包含稳定 ID、显示名称、角色气质、形体与比例、服装和识别部件、基础配色、出处与作者、授权范围。不同作品可添加自己的字段和资源角色。

复制 [asset.example.json](asset.example.json) 后将其命名为 `asset.json`，填写真实内容。示例中的路径须换为实际存在的文件；仅引用已交付资源。可自由新增 `files` 角色和其他元数据，无须注册固定动画类型。

动画可沿用 [Motion tools](../../tools/character-motion/) 的 clip.json 或现有[绘画绑定实例](../../collection/characters/whale-maid/)。不要把未制作的动画登记成可用资产。

完整要求见[人物制作与入藏](../../docs/CHARACTERS.md)。完成后从根目录重新生成并检查馆藏索引。
