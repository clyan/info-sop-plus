---
name: video-selection-ranking
description: 从广告投放素材表（含视频链接与效果指标）中，用可复现的指标和权重客观筛出最值得拉片学习的视频，按链路分组导出可点击观看的排行榜 Excel。当用户要求"视频选品""选片""排行榜""按指标筛视频""找最值得拆的素材""生成类目视频榜""复现洗发水榜单"等，或需要把选片标准统一成可复述的方法时使用。适用于已有投放素材数据表、需要产出选品排行榜的场景。
agent_created: true
---

# Video Selection Ranking · 视频选品排名

## Overview

解决"一堆素材不知道先拆哪条""每个人凭感觉选片"的问题：用统一指标和权重给素材打分，按消费链路分组出榜，导出带可点击视频链接的 Excel。产出的榜单是后续「视频脚本拆解」skill 的选品入口。

本 skill 固化了指标口径、三条铁律、两步执行脚本与一个已验证的建表 spec。适用于任何"素材数据表 → 客观选片 → 排行榜 Excel"的任务。

## When to Use

- 用户给出投放素材数据表（xlsx，含视频链接 + 效果比率指标），要求选品/出榜/找参考片
- 需要把"选哪条片拆"的标准固化成团队可复述的方法
- 需要复现某个类目（如洗发水）的视频排行榜

不适用：数据里没有视频链接、没有可用的效果指标；或用户要的是爆款/跑量榜而非素材效率榜（此时需播放量、消耗、ROI 数据）。

## Workflow（2 步）

按顺序执行。指标口径、参数调整、避坑见 `references/metrics.md`；数据列映射与产物结构见 `references/data_contract.md`。

1. **排名分析** — `python <skill目录>/scripts/rank.py <源表.xlsx> [类目关键词] [输出.json]`，只读源表。按四级类目筛选、视频链接去重、按链路分组算百分位综合分，产出 `ranks.json`。默认类目「洗发水」；传 `ALL` 表示全部类目。
2. **构建榜单** — `python <skill目录>/scripts/build_ranking.py <源表.xlsx> <类目关键词> <输出.xlsx> [ranks.json]` 一键跑完两步（推荐，脚本自动复制 ranks.json 到 assets/ 并定位引擎）。产物含「直播榜 / 小店榜 / CID榜 / 指标口径」四张表。若手动分步：须先把 ranks.json 放到 `assets/ranks.json`（该目录默认只有 `ranks_example.json`，直接跑 spec 会因缺文件失败）。

```bash
# 一键示例（跨平台；在任意工作目录执行均可，脚本用自身路径定位资源）
python <skill目录>/scripts/build_ranking.py <源表.xlsx> 洗发水 洗发水类目视频排行榜.xlsx
# Windows 若 python 不可用，用 py -3

# 分步示例
python <skill目录>/scripts/rank.py <源表.xlsx> 洗发水 ranks.json
# 把 ranks.json 放到 <skill目录>/assets/ranks.json 后：
node <buildxlsx.mjs 绝对路径> <skill目录>/assets/ranking_spec.mjs 洗发水类目视频排行榜.xlsx
```

## 指标体系（摘要）

| 指标 | 角色 | 权重 | 理由 |
|---|---|---|---|
| 3s 完播率 | 主指标 | 35% | 前 3 秒钩子，编导最能借鉴 |
| 浅层 CVR | 主指标 | 35% | 转化力，必须同链路内比 |
| 3s 快滑率 | 反向 | 20% | 越低越好，与完播互相验证 |
| 平均播放时长 | 辅助 | 10% | 验证中段有内容撑住 |
| CTR | 仅参考 | 0% | 易被标题党污染，不进评分 |

**三条铁律**：按链路分组不混排；CID 榜剔除 CVR 后其余权重归一化；按视频链接（忽略签名参数）去重。综合分 = 组内各指标百分位排名按权重加权求和，≥90 绿底、<60 红底。

## Iron Rules（血泪经验，务必遵守）

1. **只读源表** — 全流程不修改源数据，产物另存。
2. **链路不可混排** — CVR 口径因落点而异，跨链路比转化必然失真。
3. **CID 剔除 CVR** — 口径不可比，剔除后其余三项按原比例归一化，表中仍展示数值。
4. **按链接去重** — 忽略 URL 签名参数，同一视频只留首次出现，否则头部被同素材刷屏。
5. **CTR 不进评分** — 高 CTR 不等于好素材，务必与 CVR 对照看。
6. **中文/空格路径用 `fileURLToPath`** — spec 里不要改成 `URL.pathname`，否则拿到 URL 编码路径打不开文件。
7. **引擎不可用要报错** — 建表引擎缺失时明确失败，不要降级产出残缺 Excel；构建后用 sheet-agent 回读校验。

## Resources

- `references/metrics.md` — 指标设计理由、三条铁律、算法、避坑清单、实战记录
- `references/data_contract.md` — 输入列映射、产物结构、参数调整与复用指南
- `scripts/rank.py` — 步骤 1：源表 → ranks.json（仅标准库，无需 openpyxl）
- `scripts/build_ranking.py` — 一键构建：排名分析 + Excel 生成（跨平台）
- `assets/ranking_spec.mjs` — 已验证的建表 spec 模板，读取同目录 ranks.json
- `assets/ranks_example.json` — 2026-12-15 洗发水实战中间数据，可作格式样例或回归验证

## 跨平台约定（Windows / macOS / Linux）

- 脚本入口全部是 Python（`.py`），无 `.sh` 依赖；路径用 `pathlib` 拼接，不硬编码盘符、`~`、`/Users/`。
- 建表引擎可用环境变量 `BUILDXLSX_ENGINE` 覆盖；否则在 `Path.home()/.workbuddy/plugins/cache/...` 下自动搜索（三系统同构）。
- JS spec 用 `fileURLToPath(new URL('.', import.meta.url))` 定位同目录数据，中文/空格路径安全，不要改成 `.pathname`。
- Windows 上若 `python` 不可用用 `py -3`；node 需已加入 PATH。
