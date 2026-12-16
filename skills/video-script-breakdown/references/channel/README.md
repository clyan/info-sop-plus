# 链路增量覆盖层（Channel Overlays）

> 链路来自榜单分组：直播榜 / 小店榜 / CID 榜。它决定素材节奏、口播密度与画面风格，不决定品类镜头写法（那是 `../category/` 的事）。

## 标签字典

| channel_key | 榜单分组 | overlay 文件 |
|---|---|---|
| `live` | 直播榜 | `live.md` |
| `shop` | 小店榜 | `shop.md` |
| `cid` | CID 榜 | `cid.md` |

## 挂载规则

1. 入库时 `chain`（直播/小店/CID）映射为 `channel_key` 写入 `meta.json` 与 `hook_spec.json.meta`。
2. Stage 2 编译时按 `channel_key` 追加对应 overlay 的节奏与口播口径；与类目 overlay 叠加。
3. 链路 overlay 只影响节奏、口播密度、画面风格倾向，不改动主干的两步法、I2V 避坑与交付规则。
