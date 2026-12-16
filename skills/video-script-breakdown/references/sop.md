# 视频脚本拆解 · 10 步详细 SOP

## 步骤 1 · 选品定位

- 若视频来自榜单，用 `workbuddy-sheetagent` 的 sheet-agent 读榜（禁止主代理预读源表）。
- 榜单结构：第 1 行标题、第 2 行口径说明、第 3 行表头、第 4 行起数据；字段为 排名/综合分/源表行号/视频号/商品名称/CTR/CVR/快滑率/完播率/时长(s)/视频链接。
- 默认取直播榜第 1（`sheet 000001` 第 4 行）；小店榜、CID榜各有自己的第 1，用户未指定时取直播榜并说明。
- 综合分口径：直播/小店榜 = 完播率 35% + CVR 35% + 快滑率反向 20% + 播放时长 10%；CID 榜剔除 CVR = 完播 54% + 快滑反向 31% + 时长 15%。CTR 不进评分。
- 记录：视频链接（K 列超链接 URL）、视频号、商品名、综合分。

## 步骤 2 · 视频入库（→ 由 `video-library` skill 负责）

**本步骤已拆分到 `video-library` skill**，SOP 详见其 `SKILL.md` 与 `references/intake_sop.md`。本 skill 从"素材库里已有一个规范项目（`30_素材库/视频项目/<V|C><NNN>_.../`，含 `10_原片/` + `meta.json`）"开始。

- 用户说"归档收件箱/整理下载的视频/登记素材"→ 切到 `video-library`：扫描→只问缺失字段→自动编号建目录→写 meta/项目卡→刷新索引。用户不碰命令、不建目录、不定编号。
- 榜单视频（SOP1）：CDN 链接带 `dis_k`/`dis_t`/`sha256` 签名，**拿到立即下载**（过期返回 403 或空文件），再由 `video-library` 的 `register_media.py` 登记。
- 腾讯妙思 `ads_svp_video__*.f32.m4a` 多为误命名的竖版 MP4（文件头 `ftypisom`），先验文件头、按 MP4 处理。
- 不要硬编码 `~`、`/Users/`、`C:\` 或盘符——`Path.cwd()` / pathlib 自动适配当前系统。
- 步骤 4 抽帧后，抽帧表要放进同一个规范目录（把输出目录指到该目录即可）。
- 下载过渡文件（如 `_incoming/`）属于临时产物，用完即删；其他中间文件（素材 JSON、spec 骨架等）一律放 `.work/<任务名>/`，不要散落在项目文件夹或 `50_交付/` 旁边。

## 步骤 3 · 口播转写

- 用带时间戳语音转写工具（如当前环境的 AudioTranscribe 或等效 ASR）直接传入 mp4，得到带 `[起止时间]` 的逐句文本，作为分段时间轴基准。**不要用表格或榜单的播放时长**。
- 返回逐句文本，格式 `[0:0.000,0:2.600,0] 文本` —— 第一段是起始秒，第二段是结束秒，第三段是说话人编号。
- **关键**：这些时间戳是分段唯一可靠基准。榜单的 `时长(s)` 是播放时长口径（用户平均看多久），远小于视频全长，绝不能用来排时间轴。本次案例榜单 28.46s、实际 91.74s。

## 步骤 4 · 画面抽帧

用 skill 自带的抽帧脚本（跨平台，路径从 skill 根目录算，不在项目根目录）：

```bash
python <skill目录>/scripts/extract_frames.py <视频路径> <输出目录>
# Windows 若 python 不可用，用 py -3
```

- 脚本自动定位 ffmpeg：环境变量 `FFMPEG_PATH` → PATH 中的 ffmpeg → `imageio-ffmpeg` 自带二进制。
- 系统无 ffmpeg 时：`pip install imageio-ffmpeg`（Win/Mac/Linux 通用，比 brew 快）。
- 每 2 秒抽 1 帧，每 30 秒按 5×3 拼成一张联系表，覆盖到原片片尾。文件按起始秒数命名，如 `sheet_0.png`、`sheet_30.png`、`sheet_60.png`。竖版 1080×1920 素材缩放到 216×384。
- **若需复刻钩子生成 AI 视频提示词**：加 `--hook <秒数>`（默认 `fps=2`，复杂动作可 `--fps 4`）额外导出 `hook_firstframe.png`、分页 `hook_grid.png` 与 `hook_frames/h_*.png`，并直接按 `references/ai_video_prompt.md` 主干 + `references/category/`、`references/channel/` 对应 overlay 与 `assets/HOOK_SPEC_FORMAT.md` 执行（不适用表格推断画面）。
- **场景检测 `--scene <阈值>` 仅硬切多镜混剪用**；单镜头连续动画/动作驱动素材走等密度 fps，不要开场景检测（实测无硬切时会全帧放行）。详见 `ai_video_prompt.md` §2.2。
- 用多模态读图能力逐张看联系表，把真实画面内容与口播时间点对齐。

## 步骤 5 · 时间轴分段

- 依据：口播语义转折（钩子结束、进入痛点、出方案、讲成分、背书、口碑、CTA）+ 画面切换。
- **正向写/改脚本**（不只是拆解）时查 `references/script_playbook.md`：5 类钩子（利益直给/恐惧冲突/反常识/权威科普/反向筛选）、4 段节奏流（13/19/21/12s）、6 套分段框架、卡审词速查，以及本品「三个魔发匠防脱精华洗发水」的逐段改写规则。
- 单段 5–12 秒；太短信息碎，太长剪辑不好用。
- 时间区间连续不重叠：`00:00-00:06` → `00:06-00:14` → …
- 每段时长之和 ≈ 视频全长；最后一段收尾到结束时间。
- 功能标签沿用截图体系：钩子 / 痛点 / 痛点放大 / 解决方案 / 信任·合规 / 信任·承诺 / 要点·成分 / 要点·复配 / 信任·背书 / 口碑·证言 / CTA / CTA·促单。允许组合（如"痛点/信任"）。

## 步骤 6 · 填写脚本三要素

- **口播/字幕**：用转写原文，修正明显 ASR 错字（如"马拉"→"马拉色菌"、"击打"→"击中打击"按实际听感），但保留口语风格，不要写成书面语。
- **画面与剪辑**：写清该段画面内容（特写/动画/中景/街采/证书等）与剪辑提示（字卡/花字/画中画对比/打勾等）。
- **运镜/节奏/节奏**：写运镜方式 + 节奏（开场冲击/恐惧递进/慢镜转折/理性递进/定格重锤等）。
- 合规话术原样保留：广告编号、违禁词规避说法、"免费试用""不满意都能退""运费险"等，**不要自行改写或删掉**——这是素材的合规设计。

## 步骤 7 · 建表输出

1. 复制 skill 目录下 `assets/spec_template.mjs` 到项目的 `.work/<表名>/spec.mjs`（临时产物目录，不进 git）。
2. 填 `videoUrl`、`objectLabel` 和各段 `segs` 数组（t 时间区间、d 时长、fn 功能、say 口播、pic 画面、cam 运镜）。
3. 用 workbuddy-sheet-generation 的引擎构建：

```bash
node "<buildxlsx.mjs 绝对路径>" "<spec.mjs 绝对路径>" "<输出.xlsx 绝对路径>"
```

- 引擎在 `Path.home()/.workbuddy/plugins/cache/workbuddy-builtin/workbuddy-sheetagent/` 下（Win/Mac/Linux 同构），可用环境变量 `BUILDXLSX_ENGINE` 覆盖；node 需已加入 PATH。
- 引擎自动做公式门禁、写 AIGC 合规标识、保存文件。
- **同名文件已存在时引擎拒绝覆盖** —— 先归档旧文件或换新文件名（加时间戳）。
- `spec.mjs` 中中文文本里若需引号，用「」；英文双引号嵌套会破坏 JS 语法。

## 步骤 8 · 回读校验

- 委派 sheet-agent 只读回查：sheet 名、10 列表头、数据行数、A/B/C 列按组合并范围、D 列段落序号连续、F 列时长合计 = 视频全长、抽样行 H/I/J 完整、无乱码错位空行。
- 引擎 exit=0 只证明公式与格式 OK，**内容对错必须回读**。
- 校验不通过则定向修 spec 重建；不要交付未通过校验的文件。

## 步骤 9 · 归档复用与素材治理（→ 由 `video-library` skill 负责）

索引刷新与原片清理已拆分到 `video-library`，命令见其 `SKILL.md`（`register_media.py --rebuild-index` / `prune_media.py`）。本 skill 只做工作日志与长期记忆同步。

- 素材追溯靠三样：`INDEX.md`（全局一览）、`meta.json`（单条全字段+链接）、抽帧联系表（画面证据）。**原片可删**——需要重看时凭 meta 里的视频链接从榜单重新拉片。
- 原片清理默认 dry-run，真删 `--apply` 须经用户确认；脚本只删含 meta.json 规范目录下的 `video.mp4`，保留 meta/抽帧表/脚本路径。
- **钩子逐帧收尾清理**：spec 定稿、首帧锁定、成片归档后，跑 `scripts/cleanup_hook_frames.py`（默认 dry-run，`--apply` 才删）。只保留 spec `source_frame_ref` 点名的源帧；未被引用的 `hook_frames/h_*.png` 中间帧清掉省空间。联系表 `hook_grid*.png`、首帧参考图、`hook_firstframe_clean_S*.jpg` 一律保留。spec 未点名任何帧时脚本自动跳过，交人工确认，不误删全集。
- spec 留在 `.work/<表名>/`（临时产物目录，可随时清空；需要改表时从 xlsx 反推或从 JSON 重建）。
- 把本次结论追加到 `.workbuddy/memory/YYYY-MM-DD.md`（append-only）；稳定流程写入 `MEMORY.md`。
- 下次同格式拆解：只改 spec 的 `videoUrl`/`objectLabel`/`segs` 重建，不必重复拉片（除非换视频）。

## 步骤 10 · 收尾复盘与自优化

交付校验通过后强制收尾，规则与模板见 `references/retrospective.md`：

- 产出两个 `.work/<pid>/` 文件：`retrospective.md`（步骤全记录 / 卡点 / 人工介入点 / 猜测越界 / 抽帧合理性 / 流程不顺点 / 遗留问题）与 `generation_log.json`（模型档位、调用次数、产物规格、重试失败、人工补全点）。
- **复盘不进业务目录**：项目文件夹只放交付物与事实源；`.work/` 保留到用户看完再清。
- 复盘结论按分级映射回写：项目遗留进项目卡/meta；通用坑进主干铁律；品类写法进 `category/`；链路口径进 `channel/`；默认参数进脚本/sop；品牌口径进品牌卡与 memory。
- 门禁：单次偶发标「待验证」，同类复现 ≥2 条再固化；主干铁律与默认参数变更先经用户过目；字典外新类目先补 overlay 骨架。

---

## 【2026-12-16 架构升级】分段事实源 + 可重建周表（覆盖上面步骤 7-8 的旧做法）

### 背景：为什么要改

多个会话/agent 并发拆解同一周时，若都"读整张 xlsx → 追加几行 → 写回"，后写者会用自己读入时的旧快照覆盖先写者，导致已写入的视频莫名丢失（本项目第3名曾被 rank4-6 会话冲掉）。同时周表越滚越大，每次读全表进上下文最终会爆。

### 新架构（唯一正确做法）

- **事实源**：每条视频一个独立 JSON，`30_素材库/视频项目/<V|C><NNN>_<商品>_<链路>/30_拆解脚本/segments.json`；格式见 `assets/SEGMENT_FORMAT.md`。
- **编译产物**：周表 xlsx 由全部分段脚本重建，随时可弃、可再生（已验证逐格零差异）。
- **拆解新视频永远不读周表**：只读榜单目标行 + 本视频转写/抽帧。周表再大也不进上下文。
- **并发安全**：各 agent 写各自的分段文件（文件名含链路+rank，天然隔离），用原子写（`save_segment.py`）；重建由 `rebuild_weekly.py` 加文件锁串行化，每次基于全量分段，杜绝旧快照覆盖。

### 操作步骤（拆解一条新视频）

```bash
# 1~6 步同前：读榜(仅目标行) → 下载登记 → 转写 → 抽帧 → 分段 → 写三要素

# 7. 写本条视频的 segment JSON 到临时目录，例如 .work/<任务>/seg.json
#    结构严格按 assets/SEGMENT_FORMAT.md；segments 的 t 必须首尾相接

# 8. 校验并原子保存到分段目录（只写这一条，不碰周表）
python <skill目录>/scripts/save_segment.py .work/<任务>/seg.json

# 9. 从全部分段重建周表（带锁；Windows 引擎 EBUSY 已自动接管 building 文件）
python <skill目录>/scripts/rebuild_weekly.py 20261214

# 10. 只读校验，输出简短摘要（不把全表塞进上下文）
python <skill目录>/scripts/check_weekly.py 20261214
```

### 关键约束

- **不要用 sheet-agent 原位往 xlsx 追加行**——那又回到"读表→写回"的并发老路；即便单次看似安全，多会话并行必出事。
- **不要因为引擎报 EBUSY 就手工改名或重跑**：`rebuild_weekly.py` 已处理，它读 building 文件原子替换目标。
- **校验以 `check_weekly.py` 为准**：sheet-agent 对该文件有缓存，重建后回读可能仍是旧内容（曾误报第3名缺失）。
- **修正某条视频**：只改它对应的 segment JSON（`save_segment.py` 覆盖保存），再重建；其他视频零影响。
- **改排名/重新排序**：改 segment 里的 chain/rank，重建即自动按链路+rank 重排并全局重编号，无需手工挪行。
