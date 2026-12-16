# 类目增量覆盖层（Category Overlays）

> 主干 `../ai_video_prompt.md` 只放跨类目通用规则；本目录每个文件只回答「这个品类镜头容易崩在哪、质感词怎么写、哪些功效词不能说」。
> 一条商品可命中多个标签（如「二硫化硒去屑止痒控油」= `hair_dandruff` + `hair_oil_control`），多个 overlay 叠加挂载，不互斥。

## 一、标签字典与关键词（入库时自动打标，可人工修正）

| category_key | 类目 | 触发关键词（商品名/账号名） | overlay 文件 |
|---|---|---|---|
| `hair_anti_loss` | 防脱固发 | 防脱、固发、密发、掉发、断发、可比落、持证防脱 | `hair_anti_loss.md` |
| `hair_dandruff` | 去屑止痒 | 二硫化硒、去屑、头屑、头痒、止痒、康王 | `hair_dandruff.md` |
| `hair_oil_control` | 控油蓬松 | 控油、蓬松、清爽、头油 | `hair_oil_control.md` |
| `hair_herbal` | 草本植萃 | 乌斯曼草、草本、植物精华 | `hair_herbal.md` |
| `hair_dye` | 染发 | 染发霜、染发膏、自然黑、上色、染剂 | `hair_dye.md` |
| `oral_care` | 口腔护理 | 牙膏、牙刷、牙龈、口腔 | `oral_care.md` |
| `generic_personal_care` | 兜底 | 未命中以上任一关键词 | 无文件，只挂主干 + 品牌视觉卡 |

## 二、挂载规则（Stage 1 / Stage 2）

1. **Stage 1（模型 A 拆 spec）**：按商品名/账号名关键词打 `meta.category_tags[]`；命中多个就列多个；都没命中填 `["generic_personal_care"]`。
2. **Stage 2（模型 B 编译提示词）**：先读主干，再按 `category_tags` 逐个追加对应 overlay 的「高频崩坏镜头写法 / 物理质感词库 / 类目合规红线」。
3. overlay 只补增量，不覆盖主干铁律（I2V 不重复静态描写、后期层剥离、音画分离等仍以主干为准）。
4. 新类目实战沉淀后，按上表补一个 `<key>.md` 空骨架：含「高频崩坏镜头表 / 质感词库 / 合规红线 / 典型人群场景」四节。
