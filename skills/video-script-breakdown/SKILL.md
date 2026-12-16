---
name: video-script-breakdown
description: 把视频号/广告带货视频拉片拆解成可直接交给剪辑的 10 列脚本 Excel。适用于拉片、拆解排行榜视频、按截图格式输出分镜脚本，也用于按指定周汇总已拆分段并交付或重建周表。
agent_created: true
---

# Video Script Breakdown · 视频脚本拆解

## Overview

把一条视频（本地 mp4 或广告 CDN 链接）拆成按时间轴排列的脚本表，产出可直接交给剪辑的 Excel。这是信息流编导的核心交付物：不是分析结论，是能照着剪的脚本。

本 skill 固化了 10 步 SOP（末步为收尾复盘与自优化闭环）、10 列输出格式规范，以及分段事实源 + 可重建周表的三个脚本。适用于任何"看视频 → 拆脚本 → 出 Excel"的任务。

## When to Use

- 用户给出视频链接/视频文件，要求"拆解脚本/拉片/拆成分镜/按截图格式出脚本 excel"
- 用户要求拆解排行榜/榜单里的某条视频
- **入库类需求**（"归档收件箱""整理下载的视频""素材登记/刷新索引/清理原片"）→ 走 `video-library` skill，本 skill 只负责入库之后的拆解
- 需要把视频口播转成带时间戳的文字，再按时间段拆功能标签
- 产出物是 Excel 脚本表，不是剪辑成片
- 用户要「复刻原视频钩子 / 生成跟原视频长得差不多的结构化 AI 视频提示词 / 给任意视频生成模型出钩子并给剪辑出衔接脚本」——走 `references/ai_video_prompt.md` 与 `assets/HOOK_SPEC_FORMAT.md`（AI 无关双模型解耦协议：先写 `hook_spec.json`，导出 `钩子剪辑衔接单.xlsx`，再编译结构化分栏与逐镜首帧与图生视频提示词；必读原片高频抽帧，绝不用表格推断画面）

不适用： merely 转写音频为纯文字（用 AudioTranscribe 即可）、分析视频数据指标、剪辑视频本身。

## 交付指定周的脚本

收到「交付本周的视频脚本拆解」「交付 2026-12-14 这一周的脚本」或「重建指定周周表」时，按周一日期运行 `python scripts/rebuild_weekly.py 20261214`，将示例日期换成用户指定周的周一。脚本汇总该周已保存的分段 JSON，校验通过后写入 `50_交付/<周一日期>/视频脚本拆解_<周一日期>.xlsx`。回报 Excel 路径与视频数。找不到该周分段时，回报缺少已拆解记录。

## ⚠️ 核心架构：分段事实源 + 可重建产物（务必先读）

**周表 xlsx 不是事实源，是编译产物。** 唯一事实源是每条视频一个的独立分段 JSON：
`30_素材库/视频项目/V<NNN>_<商品>_<链路>/30_拆解脚本/segments.json`（格式见 `assets/SEGMENT_FORMAT.md`）。
一条视频的全部资料（原片/画面帧/脚本/提示词/成片）都住在同一个项目文件夹，靠永久编号 `<V|C><NNN>`（V=大盘选品、C=自下载）和 `url_hash` 关联。编号由 `.id_counter.json` 在锁内分配，V/C 各自递增、永不复用。

- **拆解新视频时，绝不读整张周表 xlsx**——只读榜单小表 + 本条视频转写，然后把本条写成分段 JSON。周表再大也不进上下文。
- **多个会话/agent 可并发拆解**：各写各的分段文件，天然不冲突；不会像以前那样"各自拿旧快照覆盖写、把别人刚写的冲掉"。
- **xlsx 随时可弃可再生**：跑 `python scripts/rebuild_weekly.py <week>` 从全部分段重建（带文件锁串行化），已验证逐格零差异。误改/覆盖/删除都能一键还原。

三个新脚本（`scripts/` 下，跨平台 Python）：
| 脚本 | 作用 |
|---|---|
| `save_segment.py <seg.json>` | 校验并原子保存单条视频分段（只碰自己的文件，并发安全） |
| `rebuild_weekly.py <week> [--out <path>]` | 读全部分段→按链路+rank 排序重建周表 xlsx（带锁、接管引擎 EBUSY） |
| `check_weekly.py <week> [--segments]` | 只读校验，输出简短摘要（不把全表塞进上下文） |

## Workflow（10 步）

按顺序执行，每一步的细节与踩坑见 `references/sop.md`。

1. **视频入库** — **由 `video-library` skill 负责**（选品定位→下载→归档登记→编号建目录→写 meta/项目卡）。本 skill 从"素材库里已有一个规范项目"开始。用户说"归档收件箱/整理下载的视频"时直接切到 `video-library`，不要让用户体验命令、建目录、定编号。
2. **确认项目就绪** — 入库后项目已具备 `30_素材库/视频项目/<V|C><NNN>_.../10_原片/` 的原片与 `meta.json`。若刚从榜单下载，签名链接有时效，立即落盘并登记。素材库结构/编号/查重规则见 `video-library` 的 SKILL.md。
3. **口播转写** — AudioTranscribe 直接传 mp4，得到带 `[起止时间]` 的逐句文本，作为分段时间轴基准。**不要信榜单的时长字段**（那是播放时长口径，非全长）。
4. **画面抽帧** — 用 skill 目录下 `scripts/extract_frames.py`，每 2 秒抽一帧，每 30 秒拼一张联系表，按原片时长覆盖到片尾，看画面与口播对齐。
5. **时间轴分段** — 按口播语义转折 + 画面切换拆段，单段 5–12 秒，定功能标签（钩子/痛点/信任/要点/口碑/CTA）。
6. **填写脚本三要素** — 逐段写口播原文、画面与剪辑、运镜/节奏。修 ASR 错字但保留原话风格，合规话术原样保留。专有名词（品牌/成分/人名/数字/促销）按 sop 步骤 6 清单对照事实源核对，ASR 默认可疑，不靠音近字脑补。**写/改脚本（选钩子、定结构、套框架、避卡审、按本品口径改写口播）查 `references/script_playbook.md`**（钉钉「洗发水」资料库沉淀：5 类钩子 / 4 段节奏流 / 6 套框架 / 卡审词速查 / 三个魔发匠防脱改写规则）。
7. **保存分段事实源** — 按 `assets/SEGMENT_FORMAT.md` 写一条视频的 segment JSON（临时放 `.work/<任务>/`，建议带 `project_id`），跑 `python scripts/save_segment.py <seg.json>` 校验并原子落到对应项目的 `30_拆解脚本/segments.json`。**这一步只写自己一条，不碰周表。**
8. **重建周表 + 校验** — 跑 `python scripts/rebuild_weekly.py <week>`。脚本持锁汇总该周分段，并调用周表校验逻辑，通过后发布 Excel。
9. **归档复用** — 索引刷新/原片清理属 `video-library` skill（`register_media.py --rebuild-index` / `prune_media.py`）；本 skill 只同步工作日志与长期记忆。
10. **收尾复盘与自优化** — 交付后按 `references/retrospective.md` 出项目级复盘与消耗日志（落 `.work/<pid>/`，不进业务目录）；可复用经验按分级映射回写 skill，单次偶发问题标「待验证」、主干与默认参数变更需人工过目。

## Output Format（10 列，首列视频序号为 2026-12-16 新增）

列定义、样式、标签体系见 `references/output_format.md`。

| 列 | 字段 | 说明 |
|---|---|---|
| A | 视频序号 | 每条视频一个号 1..N，按组纵向合并（新增列） |
| B | 视频链接 | 超链接，按视频组纵向合并 |
| C | 脚本拆解 | 对象标识（视频号·商品·排名），按组纵向合并 |
| D | 序号 | 全局 1..M 连续，跨视频不重置 |
| E | 时间区间 | `00:00-00:06` 格式，连续不重叠 |
| F | 时长(秒) | 整数，合计 = 视频全长 |
| G | 脚本功能 | 钩子/痛点/信任/要点/口碑/CTA 等 |
| H | 口播/字幕 | 逐段口播原文（修错字；专有名词对照事实源核对） |
| I | 画面与剪辑 | 画面内容 + 剪辑提示 |
| J | 运镜/节奏/节奏 | 运镜与节奏说明（表头照抄截图，含重复"节奏"） |

## Iron Rules（血泪经验，务必遵守）

1. **绝不读整张周表来追加** —— 事实源是 `segments/*.json`，每条视频独立；追加新视频只写自己的分段，再 `rebuild_weekly.py`。违反此条＝并发覆盖 + 上下文爆掉（第3名曾被冲掉就是这个原因）。
2. **榜单时长 ≠ 视频全长** —— 以 AudioTranscribe 的时间戳为准，用实际时长安排分段。
3. **CDN 链接立即下载** —— 带 `dis_k`/`dis_t`/`sha256` 签名会过期。
4. **系统常无 ffmpeg** —— 用 `pip install imageio-ffmpeg` 拿二进制（Win/Mac/Linux 通用），不要 brew 装。抽帧脚本支持 `FFMPEG_PATH` 环境变量指定。
5. **构建后必须校验** —— 跑 `check_weekly.py <week>`，别只看引擎 exit=0；sheet-agent 有缓存，重建后直读可能拿到旧内容，以 `check_weekly.py` 直解 XML 为准。
6. **引擎 Windows 常报 EBUSY** —— 它生成完整 `*.building-*.xlsx` 后 rename 失败；`rebuild_weekly.py` 已自动接管 building 文件并原子替换，不要因报错就重跑或判定失败。
7. **spec 里避免中文文本嵌套英文双引号** —— 用「」代替，否则 JS 语法错误。
8. **分段 JSON 不手写进周表** —— 用 `save_segment.py` 校验时间连续与字段完整后再落盘。
9. **复盘与日志只落 `.work/`** —— retrospective、消耗日志、草稿、调研提案属程序侧临时产物，不写进项目业务目录；沉淀成规则才进 `skills/`。回写主干铁律或默认参数前先经用户过目。

## 素材管理（避免"不知道哪个是哪个"+ 膨胀）

`30_素材库/` 是**按视频项目聚合、自带索引的素材库**——一条视频的全链路资料住同一个文件夹：

```
30_素材库/
├── INDEX.md                          # 总索引：项目ID/视频号/商品/rank/url_hash/各环节状态
├── _收件箱/                           # ★用户把下载的视频丢这里（另一个位置：10_输入/待归档视频/）
├── 品牌资产/                  # ★通用资产：产品图/我方代言人/剪辑贴片/00_品牌视觉卡.md（全视频共用）
└── 视频项目/
    └── <V|C><编号>_<商品>_<链路>/
        ├── 00_项目卡.md
        ├── meta.json                      # 完整元数据 + url_hash 稳定指纹
        ├── 10_原片/video.mp4              # 原片（可按需清理）
        ├── 20_画面帧/sheet_*.png          # 抽帧联系表（小，永久保留）
        ├── 30_拆解脚本/segments.json      # ★事实源
        ├── 40_提示词/                      # hook_spec.json + hook_prompt.md + 钩子剪辑衔接单.xlsx + 首帧参考图
        └── 50_生成视频/*.mp4              # AI 生成钩子成片
```

> 入库（登记/查重/编号/建目录）、索引维护、原片清理都由 **`video-library` skill** 负责。本 skill 只消费已就绪的项目目录。需要"归档收件箱/登记素材/刷新索引/清理原片"时切到 `video-library`。

**查素材**：看 `30_素材库/INDEX.md`；从大盘链接反查则算去签名 URL 的 MD5 前 8 位（url_hash）在索引里搜。

**膨胀治理**：原片（约 110MB/条）是主要占用，抽帧表约 5MB。脚本交付后原片可删，靠 INDEX 里的视频链接 + 抽帧表 + 脚本即可追溯——清理走 `video-library` 的 `prune_media.py`。

## Resources

- `references/sop.md` — 10 步详细 SOP、命令、踩坑与判断口径
- **入库/归档相关见 `video-library` skill**（本 skill 不含：intake_media / register_media / prune_media / intake_sop）
- `references/output_format.md` — 10 列格式规范、脚本功能标签体系、样式参数
- `references/script_playbook.md` — 脚本创作方法论（源自钉钉「洗发水」资料库）：5 类钩子 / 脚本结构节奏流 / 6 套分段框架 / 卡审词速查 / 本品口播样本与改写规则
- `references/ai_video_prompt.md` — AI 钩子复刻与结构化提示词 SOP 主干（AI 无关双模型解耦、7 维视觉 DNA、首帧去字换品 + 图生视频、通用真实感/风控铁律、V005 实战示范）。**§4.5 生成前门禁检查：任何生图/生视频前必须先出 hook_spec.json + hook_prompt.md、校验 spec 可导出、首帧按 9:16 目标规格生成并缓存到英文短路径、选定模型、过合规预检，全绿才生成（违反＝白烧积分返工）**
- `references/category/` — 类目增量覆盖层：各品类崩坏镜头写法、质感词库、合规红线（`README.md` 为标签字典与挂载规则）
- `references/channel/` — 链路增量覆盖层：直播/小店/CID 的节奏与口播口径（`README.md` 为标签字典）
- `assets/HOOK_SPEC_FORMAT.md` — AI 无关《钩子复刻结构化协议（HookReplicationSpec v1.0）》、可直接复制给任意分析 AI / 生成 AI 的元提示词、剪辑衔接交付单模板
- `assets/SEGMENT_FORMAT.md` — 分段 JSON 字段定义（唯一事实源的格式）
- `references/retrospective.md` — 收尾复盘与自优化闭环：复盘清单、`generation_log.json` 字段、分级回写映射与门禁、文件归属边界
- `assets/spec_template.mjs` — 旧版单视频建表 spec 模板（重建周表已由 `rebuild_weekly.py` 接管，仅供改样式参考）
- `scripts/save_segment.py` — 校验并原子保存单条视频分段
- `scripts/rebuild_weekly.py` — 从全部分段重建周表 xlsx（带锁、接管 EBUSY）
- `scripts/check_weekly.py` — 只读校验，直解 XML 输出简短摘要
- `scripts/export_hook_handoff.py <hook_spec.json>` — 重建剪辑衔接 Excel，默认输出到 JSON 同目录。需要 Node.js 和 `@oai/artifact-tool`，可用 `CODEX_SPREADSHEET_NODE_MODULES` 指定依赖目录。
- `scripts/extract_frames.py` — 关键帧联系表抽取脚本（默认全片 `fps=1/2`；加 `--hook <秒>` 进入钩子高频抽帧，默认 `fps=2`、联系表 20 帧/页分页；可选 `--scene <阈值>` 场景检测，仅硬切多镜混剪用，跨平台自动定位 ffmpeg）
- `scripts/cleanup_hook_frames.py` — 收尾清理未被 spec 引用的钩子逐帧原图（默认 dry-run，`--apply` 删除；只留 `source_frame_ref` 点名帧，联系表/首帧/clean 首帧保留；spec 未点名则跳过）

## 跨平台约定（Windows / macOS / Linux）

skill 可在三种系统直接执行，路径相关一律遵守：

- **脚本入口全部是 Python**（`.py`），无 `.sh` 依赖；用 `python <skill目录>/scripts/<脚本>.py` 调用。
- **路径用 `pathlib` 拼接**，不要硬编码 `/` 或 `\`、`~`、`/Users/`、`C:\`；文档里的 `<skill目录>`、`<项目根>` 是占位符，按实际替换。
- **ffmpeg / 建表引擎**可用环境变量覆盖：`FFMPEG_PATH`、`BUILDXLSX_ENGINE`；否则自动在 PATH 与 `Path.home()/.workbuddy/` 下查找。
- **中文路径**已处理：Python 侧用 pathlib，JS spec 用 `fileURLToPath(new URL('.', import.meta.url))`，不要用 `.pathname`。
- Windows 上若 `python` 命令不可用，用 `py -3`；node 需已加入 PATH。
