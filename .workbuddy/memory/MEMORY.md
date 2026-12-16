# 项目长期记忆 · workspace

## 用户角色与工作目标
- yan 是**信息流编导**，负责**视频号洗发水类目**。
- 核心产出：**给剪辑输出视频脚本**（编导不直接剪，脚本是交付物）。
- 因此本 workspace 的工作应围绕：选品数据 → 卖点提炼 → 脚本产出（含分镜/口播/字幕/时长结构）展开。

## 目录约定（用户明确，2026-12-15）
- **所有工作流统一做成 skill 格式，放 `~/Desktop/workspace/skills/`**，不放 `.workbuddy/skills/`（跨平台通用诉求）；不再用散装目录或 Excel 表承载工作流。
- 现有两个 skill：`skills/video-script-breakdown/`（视频脚本拆解）、`skills/video-selection-ranking/`（视频选品排名）。
- 新增工作流一律按此结构：`SKILL.md`（frontmatter）+ `references/` + `scripts/` + `assets/`，并用 skill-creator 的 quick_validate 校验。
- **产出按周分目录（用户明确 2026-12-15）**：`产出/<周一日期>/`（如 `20261214/` = 2026-12-14 那周），本周所有分析与榜单放同一周目录。
  - **脚本一周一个 xlsx**：`视频脚本拆解_<周一日期>.xlsx`，**单 sheet 往下排**（用户 2026-12-15 明确改为此形式，弃用「一视频一 sheet」）：多视频段落连续排、中间不空行；A/B 列按视频组分别纵向合并（每组首行写链接+标识），C 列序号全局连续；沿用 9 列格式；不再每条视频单独一个 xlsx。
  - 榜单按日期命名放同目录：`洗发水类目视频排行榜_<YYYYMMDD>.xlsx`。
  - 合并旧单条脚本用 sheet-agent 读源表导出素材 JSON → 生成子流程读 JSON 写单 sheet spec（数据不手抄，按视频组累加序号/合并区）→ 引擎构建 → sheet-agent 回读校验。
  - 旧版单条 xlsx 已合并进周表后不再留档（原 `_旧版单条与骨架/` 约定已于 2026-12-16 移除）。
- **临时产物一律放 `.work/`（用户明确 2026-12-16）**：中间 JSON、spec 骨架、过渡文件都写 `.work/<任务名>/`，交付后清掉；`.work/`、`*.ref/`、`media/`、`__pycache__/` 均不进 git。原 `.sheet-materials/` 已删除，不要再按该路径找文件。
- **skill 必须在 Windows 可执行（用户明确 2026-12-15）**：脚本入口一律 Python（`.py`），不写 `.sh`；路径用 `pathlib`，不硬编码盘符/`~`/`/Users/`；外部工具（引擎/ffmpeg）用环境变量 `BUILDXLSX_ENGINE` / `FFMPEG_PATH` 覆盖，否则在 `Path.home()/.workbuddy/...` 或 PATH 下自动搜索；JS spec 用 `fileURLToPath` 兼容中文路径。

## 现有资产
- `产出/洗发水类目视频排行榜.xlsx`：4 张表（直播榜 87 / 小店榜 54 / CID榜 19 / 指标口径），按四级类目=洗发水筛选、视频链接去重、链路分组综合分排序。
- `skills/video-selection-ranking/`：原 `视频选品工作流/` 改造而成，含 rank.py、build_ranking.py、ranking_spec.mjs、ranks_example.json、指标与数据契约参考；示例数据回归验证通过。
- `产出/排行榜第一条视频脚本拆解.xlsx`：按截图 9 列格式拆解直播榜 TOP1（科芮实验室二硫化硒），13 段/92 秒；SOP 见 `skills/video-script-breakdown/`。

## 目录结构（整理后，2026-12-15）
- `产出/` — 交付成品：榜单 xlsx + 脚本拆解 xlsx
- `media/` — **所有视频下载/拉片素材统一放这里**（`<时间戳>/` 子目录），用户明确要求 2026-12-15
- `skills/` — 所有工作流的 skill（跨平台通用，唯一工作流载体）
- 根目录保留：`AGENT.md`
- 用户已删除（2026-12-15 22:51）：`工作流资产/`（旧版 README/Excel SOP/.ref 骨架）、`信息流编导工作档案.md`。不要再按这些路径找文件；新产出的 spec 骨架按需在工作区新建目录存放即可。

## 视频脚本拆解工作流（SOP，2026-12-15 固化）
已沉淀为 skill：`skills/video-script-breakdown/`（按用户约定放 workspace/skills，不用 .workbuddy）。以后遇到"拆解视频输出脚本/按截图格式出脚本excel/拉片"等请求，读取该目录的 SKILL.md 按流程执行（含 9 步 SOP、9 列格式规范、抽帧脚本、spec 模板）。以下为要点摘要，完整版见该 skill。

适用：榜单视频 → 拉片 → 按截图 9 列格式输出脚本 Excel。全程约 25 分钟。
1. **选品定位**：sheet-agent 读榜，默认取直播榜第 1；拿到视频号/商品名/综合分/CDN 链接。综合分口径：完播35%+CVR35%+快滑反向20%+时长10%，CTR 不计分。三榜各有第一，用户未指定时取直播榜。
2. **拉片下载**：`curl -L` 下 K 列 CDN 链接到 `media/<时间戳>/`。链接含 dis_k/dis_t/sha256 签名会过期，拿到就下。
3. **口播转写**：AudioTranscribe 直接传 mp4，得到带 `[起止时间]` 的逐句文本，作为分段时间轴基准。**榜单"时长(s)"是播放时长口径，不是视频全长**——以转写时间戳为准（本次榜单 28.46s，实际 91.7s）。
4. **画面抽帧**：系统无 ffmpeg → `pip install imageio-ffmpeg` 取二进制；每 2 秒抽帧按 5x3 tile 拼 3 张联系表（0-30/30-60/60-90s），看画面与口播对齐。竖版 1080x1920。
5. **时间轴分段**：按口播语义转折+画面切换拆段，单段 5-12 秒，定脚本功能标签（钩子/痛点/信任/要点/口碑/CTA），段时间连续不重叠。
6. **填写脚本三要素**：逐段写口播原文、画面与剪辑、运镜节奏。口播按转录修正明显 ASR 错字（如"马拉"→"马拉色菌"）但保留原话风格；合规话术（编号/免费试用/运费险）原样保留。
7. **建表输出**：写声明式 `spec.mjs`，用 `workbuddy-sheet-generation` 的 `buildxlsx.mjs` 构建；9 列布局、前两列纵向合并、长文本列 wrap、表头冻结。
8. **回读校验**：引擎构建成功≠内容正确，再用 sheet-agent 只读核对表头/合并/序号连续/时长合计/抽样段落。
9. **归档复用**：spec 存 `.work/<表名>/`（临时产物，可随时清空），视频素材存 `media/<时间戳>/`，日志与长期记忆同步。下次同格式拆解只改 spec 分段数据重建。

## 视频选品排名 skill（2026-12-15 改造完成）
`skills/video-selection-ranking/`，原散装 `视频选品工作流/` 就地改造。遇到"视频选品/排行榜/按指标筛视频/找最值得拆的素材"时读取其 SKILL.md。要点：
1. **排名分析**：`python scripts/rank.py <源表.xlsx> [类目] [ranks.json]`，只读源表；按四级类目筛选、忽略 URL 签名去重、按链路分组算百分位综合分。
2. **构建榜单**：`python scripts/build_ranking.py <源表.xlsx> <类目> <输出.xlsx>` 一键跑完（已全 Python 化，无 .sh）；spec 固定读 `assets/ranks.json`，脚本会自动放置。引擎路径可用环境变量 `BUILDXLSX_ENGINE` 指定，跨平台不写死。
3. **权重铁律**：完播 35% + CVR 35% + 快滑反向 20% + 时长 10%；CTR 仅参考不进评分；CID 剔除 CVR 后其余权重归一化；链路不混排。
4. **回归验证**：用 `assets/ranks_example.json` 跑通建表链路，4 张表（直播榜/小店榜/CID榜/指标口径）正常产出。
