---
name: video-script-breakdown
description: 把视频号/广告带货视频拉片拆解成可直接交给剪辑的 10 列脚本 Excel（视频序号/视频链接/脚本拆解/序号/时间区间/时长/脚本功能/口播字幕/画面剪辑/运镜节奏）。当用户要求"拆解视频输出脚本""按截图格式输出脚本excel""拉片""拆解排行榜视频""把视频拆成分镜脚本"等，或需要复现洗发水/个护类目视频的脚本拆解工作流时使用。适用于已有视频链接或视频文件、需要产出文字脚本交付给剪辑的场景。
agent_created: true
---

# Video Script Breakdown · 视频脚本拆解

## Overview

把一条视频（本地 mp4 或广告 CDN 链接）拆成按时间轴排列的脚本表，产出可直接交给剪辑的 Excel。这是信息流编导的核心交付物：不是分析结论，是能照着剪的脚本。

本 skill 固化了 9 步 SOP、10 列输出格式规范，以及分段事实源 + 可重建周表的三个脚本。适用于任何"看视频 → 拆脚本 → 出 Excel"的任务。

## When to Use

- 用户给出视频链接/视频文件，要求"拆解脚本/拉片/拆成分镜/按截图格式出脚本 excel"
- 用户要求拆解排行榜/榜单里的某条视频
- **用户说"下载了视频放收件箱了 / 归档一下 / 整理下载的视频"**——走 `references/intake_sop.md`（扫描收件箱→只问缺失字段→自动编号建目录→接着拆解），不要让用户体验命令、建目录、定编号
- 需要把视频口播转成带时间戳的文字，再按时间段拆功能标签
- 产出物是 Excel 脚本表，不是剪辑成片
- 用户要「跟原视频一模一样的 AI 提示词 / 按某段画面写生成提示词 / 复刻某段真实画面」——走 `references/ai_video_prompt.md`（读原视频抽帧看真实画面，不是照表格推断画面）

不适用： merely 转写音频为纯文字（用 AudioTranscribe 即可）、分析视频数据指标、剪辑视频本身。

## ⚠️ 核心架构：分段事实源 + 可重建产物（务必先读）

**周表 xlsx 不是事实源，是编译产物。** 唯一事实源是每条视频一个的独立分段 JSON：
`30_素材库/V<NNN>_<商品>_<链路>/30_拆解脚本/segments.json`（格式见 `assets/SEGMENT_FORMAT.md`）。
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

## Workflow（9 步）

按顺序执行，每一步的细节与踩坑见 `references/sop.md`。

1. **视频入库** — 两条入口，按来源选：
   - **榜单视频（SOP1）**：选品定位 → 下载 CDN mp4 → `scripts/register_media.py` 登记到 `30_素材库/V<NNN>_.../`。
   - **用户自己下载的视频（SOP2）**：用户丢进收件箱 → 走 `references/intake_sop.md`：`intake_media.py scan` → 只问缺失字段 → `intake_media.py commit` → 自动建 `C<NNN>` 项目。**不让用户建目录/定编号/敲命令。**
2. **拉片下载 + 登记** — （榜单线）下载 CDN mp4，用 `scripts/register_media.py` 归档到 `30_素材库/V<NNN>_<商品>_<链路>/10_原片/`，抽帧进 `20_画面帧/`，写 `meta.json`。签名链接有时效，立即下载。详见下方「素材管理」。
3. **口播转写** — AudioTranscribe 直接传 mp4，得到带 `[起止时间]` 的逐句文本，作为分段时间轴基准。**不要信榜单的时长字段**（那是播放时长口径，非全长）。
4. **画面抽帧** — 用 skill 目录下 `scripts/extract_frames.py`（跨平台，不在项目根）每 2 秒抽帧拼 3 张联系表（0-30/30-60/60-90s），看画面与口播对齐。
5. **时间轴分段** — 按口播语义转折 + 画面切换拆段，单段 5–12 秒，定功能标签（钩子/痛点/信任/要点/口碑/CTA）。
6. **填写脚本三要素** — 逐段写口播原文、画面与剪辑、运镜/节奏。修 ASR 错字但保留原话风格，合规话术原样保留。**写/改脚本（选钩子、定结构、套框架、避卡审、按本品口径改写口播）查 `references/script_playbook.md`**（钉钉「洗发水」资料库沉淀：5 类钩子 / 4 段节奏流 / 6 套框架 / 卡审词速查 / 三个魔发匠防脱改写规则）。
7. **保存分段事实源** — 按 `assets/SEGMENT_FORMAT.md` 写一条视频的 segment JSON（临时放 `.work/<任务>/`，建议带 `project_id`），跑 `python scripts/save_segment.py <seg.json>` 校验并原子落到对应项目的 `30_拆解脚本/segments.json`。**这一步只写自己一条，不碰周表。**
8. **重建周表 + 校验** — 跑 `python scripts/rebuild_weekly.py <week>` 从全部分段重建 xlsx；再跑 `python scripts/check_weekly.py <week>` 只读核对（表头/序号/视频序号/合并区/超链接/时长）。多个会话并发时文件锁会自动串行化。
9. **归档复用** — 刷新 `30_素材库/INDEX.md`（`register_media.py --rebuild-index`）；同步工作日志与长期记忆。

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
| H | 口播/字幕 | 逐段口播原文（修错字） |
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

## 素材管理（避免"不知道哪个是哪个"+ 膨胀）

`30_素材库/` 是**按视频项目聚合、自带索引的素材库**——一条视频的全链路资料住同一个文件夹：

```
30_素材库/
├── INDEX.md                          # 总索引：项目ID/视频号/商品/rank/url_hash/各环节状态
├── _收件箱/                           # ★用户把下载的视频丢这里（另一个位置：10_输入/待归档视频/）
├── V005_三个魔发匠防脱_直播/            # V=大盘选品，编号永久固定
└── C001_xxx_直播/                    # C=自己下载/第三方
    ├── 00_项目卡.md                   # 关联中枢：从哪来/第几名/到哪步/产物在哪
    ├── meta.json                      # 完整元数据 + url_hash 稳定指纹
    ├── 10_原片/video.mp4              # 原片（可按需清理）
    ├── 20_画面帧/sheet_*.png          # 抽帧联系表（小，永久保留）
    ├── 30_拆解脚本/segments.json      # ★事实源
    ├── 40_提示词/*.md                 # 钩子提示词 / AI视频提示词
    └── 50_生成视频/*.mp4              # 豆包成片
```

**登记**（下载后立刻做，别等拆完）：
```bash
python <skill目录>/scripts/register_media.py <视频路径> \
  --account "<视频号>" --product "<商品名>" --chain 直播 \
  --rank 1 --score 94.1 --url "<视频链接>" --move
# 自动按 --project-id → url_hash 反查 → 新建编号定位项目（有链接=V / 无链接=C）；加 --move 移动而非复制
```

**查素材**：看 `30_素材库/INDEX.md`；从大盘链接反查则算去签名 URL 的 MD5 前 8 位（url_hash）在索引里搜。

**膨胀治理**：原片（约 110MB/条）是主要占用，抽帧表约 5MB。脚本交付后原片可删，靠 INDEX 里的视频链接 + 抽帧表 + 脚本即可追溯；需要重看时从榜单重新拉片。清理用 `prune_media.py`（默认 dry-run 只报告不删）——见 `references/sop.md` 步骤 9。

## Resources

- `references/intake_sop.md` — **收件箱导入 SOP**：用户下载视频后，扫描→只问缺失字段→自动编号建目录→接着拆解（触发话术与交互规则）
- `references/sop.md` — 9 步详细 SOP、命令、踩坑与判断口径
- `references/output_format.md` — 10 列格式规范、脚本功能标签体系、样式参数
- `references/script_playbook.md` — 脚本创作方法论（源自钉钉「洗发水」资料库）：5 类钩子 / 脚本结构节奏流 / 6 套分段框架 / 卡审词速查 / 本品口播样本与改写规则
- `references/ai_video_prompt.md` — 把原视频真实画面翻译成 AI 视频生成提示词：4 步流程（定位原片→抽帧→逐秒拆解→三段式提示词）/ 视频5前8秒完整案例 / 表格画面≠真实画面的判断铁律
- `assets/SEGMENT_FORMAT.md` — 分段 JSON 字段定义（唯一事实源的格式）
- `assets/spec_template.mjs` — 旧版单视频建表 spec 模板（重建周表已由 `rebuild_weekly.py` 接管，仅供改样式参考）
- `scripts/save_segment.py` — 校验并原子保存单条视频分段
- `scripts/rebuild_weekly.py` — 从全部分段重建周表 xlsx（带锁、接管 EBUSY）
- `scripts/check_weekly.py` — 只读校验，直解 XML 输出简短摘要
- `scripts/extract_frames.py` — 关键帧联系表抽取脚本（跨平台，自动定位 ffmpeg）
- `scripts/intake_media.py` — **收件箱导入**：`scan` 扫描+查重+生成待补清单 / `commit` 自动编号建目录归档+刷新索引
- `scripts/register_media.py` — 素材登记脚本：规范目录名 + meta.json + 自动维护 INDEX.md
- `scripts/prune_media.py` — 原片清理脚本（默认 dry-run，保留 meta/抽帧表/脚本）

## 跨平台约定（Windows / macOS / Linux）

skill 可在三种系统直接执行，路径相关一律遵守：

- **脚本入口全部是 Python**（`.py`），无 `.sh` 依赖；用 `python <skill目录>/scripts/<脚本>.py` 调用。
- **路径用 `pathlib` 拼接**，不要硬编码 `/` 或 `\`、`~`、`/Users/`、`C:\`；文档里的 `<skill目录>`、`<项目根>` 是占位符，按实际替换。
- **ffmpeg / 建表引擎**可用环境变量覆盖：`FFMPEG_PATH`、`BUILDXLSX_ENGINE`；否则自动在 PATH 与 `Path.home()/.workbuddy/` 下查找。
- **中文路径**已处理：Python 侧用 pathlib，JS spec 用 `fileURLToPath(new URL('.', import.meta.url))`，不要用 `.pathname`。
- Windows 上若 `python` 命令不可用，用 `py -3`；node 需已加入 PATH。
