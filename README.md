# workspace · 视频号洗发水类目 · 信息流编导工作区

给剪辑输出可直接照着剪的视频脚本。两条主线：**选品排名**（从投放素材表里客观筛出最值得拆的视频）→ **脚本拆解**（拉片，输出 10 列脚本 Excel）。两条工作流都已固化为 skill。

> - **我是编导，只想知道日常怎么操作** → 看 [`日常操作手册.md`](日常操作手册.md)
> - **AI 助手，对齐规矩** → 看 [`AGENT.md`](AGENT.md)
> - 本文件：目录地图、环境、命令入口、常见问题、Git

## 目录结构

```
workspace/
├── 日常操作手册.md         # 给编导的日常操作说明（不放命令）
├── AGENT.md                # AI 工作指令：角色、协作方式、铁律
├── CLAUDE.md               # Claude Code 入口，引入 AGENT.md
├── README.md               # 本文件
├── source/<日期>/          # 原始投放素材表（个护 / 美妆 xlsx，选品排名的输入，只读）
├── 产出/<周一日期>/         # 按周归档的交付物
│   ├── 洗发水类目视频排行榜_<构建日期>.xlsx   # 榜单：直播榜 / 小店榜 / CID榜 / 指标口径
│   ├── 视频脚本拆解_<周一日期>.xlsx          # 本周脚本合集（由 segments/ 重建，勿手改）
│   └── segments/<链路>_rank<NN>.json         # ★ 唯一事实源：一条视频一个 JSON
└── skills/                  # 所有工作流的唯一载体
    ├── video-selection-ranking/   # 选品排名：源表 → 榜单 Excel
    └── video-script-breakdown/    # 脚本拆解：拉片 → 10 列脚本 Excel
```

另有三个不常用但要知道的目录：`media/`（拉片素材库，自带 `INDEX.md` 索引；原片不进 git）、`.work/`（临时产物，随时可清）、`.workbuddy/memory/`（工作记忆）。

`.gitignore`：`media/**/*.mp4`、`.work/`、`*.ref/`、`__pycache__/`。

## 环境准备

| 依赖 | 用途 | 说明 |
|---|---|---|
| Python 3 | 所有脚本入口 | `python` 不可用时用 `py -3`；`build_ranking.py` 读 xlsx 需要 `openpyxl`（缺了会提示安装） |
| Node.js | 建表引擎 `buildxlsx.mjs` | 需加入 PATH；引擎来自 WorkBuddy 的 `workbuddy-sheetagent` 插件，默认在 `~/.workbuddy/plugins/cache/workbuddy-builtin/workbuddy-sheetagent/` 下自动搜索，可用环境变量 `BUILDXLSX_ENGINE` 指定 |
| ffmpeg | 抽帧 | 可选：PATH 里有就用，否则 `pip install imageio-ffmpeg`；可用 `FFMPEG_PATH` 指定 |

一键装环境（给他人）：见 [`Windows安装Python和Node提示词.md`](Windows安装Python和Node提示词.md)。

## 工作流一 · 选品排名

输入投放素材表 → 按四级类目筛「洗发水」→ 按链路分组算百分位综合分 → 4 张表的榜单 Excel。

```bash
python skills/video-selection-ranking/scripts/build_ranking.py <源表.xlsx> 洗发水 <输出.xlsx>
# 例：python skills/video-selection-ranking/scripts/build_ranking.py source/20261215/个护1211-13.xlsx 洗发水 产出/20261214/洗发水类目视频排行榜_20261216.xlsx
```

只读源表，不修改原始数据。权重、铁律、列映射见 [`skills/video-selection-ranking/SKILL.md`](skills/video-selection-ranking/SKILL.md)。

## 工作流二 · 脚本拆解

榜单视频 → 下载登记 → 口播转写 → 抽帧 → 分段 → **写分段 JSON** → **重建周表** → **校验**。

```bash
SKILL=skills/video-script-breakdown

# 下载到 media/_incoming/ 后登记（签名链接会过期，拿到立即下载）
python $SKILL/scripts/register_media.py media/_incoming/video.mp4 \
  --account "<视频号>" --product "<商品名>" --chain 直播 --rank 3 --score 91.6 --url "<视频链接>" --move

# 抽帧：每 2 秒一帧，输出 sheet_0.png / sheet_30.png / sheet_60.png
python $SKILL/scripts/extract_frames.py media/<目录>/video.mp4 media/<目录>/

# ★ 写好分段 JSON 后（格式见 assets/SEGMENT_FORMAT.md）：
python $SKILL/scripts/save_segment.py <seg.json>             # 校验 + 原子保存，只写这一条
python $SKILL/scripts/rebuild_weekly.py <周>                 # 从全部分段重建周表（带锁）
python $SKILL/scripts/check_weekly.py <周>                   # 只读校验，直解 XML，输出简短摘要

# 脚本交付后回填脚本路径并刷新索引
python $SKILL/scripts/register_media.py --rebuild-index

# 原片膨胀治理（默认 dry-run 只报告；真删须加 --apply，需用户确认）
python $SKILL/scripts/prune_media.py --days 7
```

**核心原则：xlsx 不是事实源。** 追加新视频 = 写它自己的分段 JSON + 重建；修改 = 改那条 JSON + 重建；改排名 = 改 JSON 里的 rank + 重建自动重排。**永远不读整张周表，也不用 sheet-agent 往 xlsx 里写。** 详细 9 步与踩坑见 [`skills/video-script-breakdown/SKILL.md`](skills/video-script-breakdown/SKILL.md) 与 [`references/sop.md`](skills/video-script-breakdown/references/sop.md)。

10 列格式、合并规则、标签体系、分段 JSON 字段见 skill 的 [`references/output_format.md`](skills/video-script-breakdown/references/output_format.md) 与 [`assets/SEGMENT_FORMAT.md`](skills/video-script-breakdown/assets/SEGMENT_FORMAT.md)。

## 产出约定（摘要，细节看 skill）

- **按周归档**：`产出/<周一日期>/`（`20261214` = 2026-12-14 那周）。下周新建目录，不混放。
- **一周一个 xlsx**：`视频脚本拆解_<周一日期>.xlsx`，单 sheet「脚本拆解」连续往下排，视频之间不空行。
- **主表是 AI 基准**，由分段重建，不手改；人工调整复制一份 `_人工精修版.xlsx` 去改。

## 常见问题

| 现象 | 处理 |
|---|---|
| 引擎报文件已存在 | `buildxlsx.mjs` 不覆盖，先归档旧文件或换新文件名 |
| 建表成功但内容不对 | exit=0 只证明公式/格式 OK，必须跑 `check_weekly.py <周>` 核对 |
| 引擎报 EBUSY rename | Windows 常见；`rebuild_weekly.py` 已自动接管 `*.building-*.xlsx` 并原子替换，不要重跑 |
| sheet-agent 回读与实际不符 | 它有缓存，以 `check_weekly.py` 直解结果为准 |
| 榜单时长与视频不符 | 榜单「时长(s)」是播放口径，分段以转写时间戳为准 |
| 报错找不到 ranks.json | 手动跑 spec 前须先把 `ranks.json` 放到 `skills/video-selection-ranking/assets/`（一键脚本会自动放） |
| Windows 提示 python 不是命令 | 用 `py -3`，或重装 Python 时勾选 Add Python to PATH |

## Git

- 主分支 `main`。提交信息用 conventional commits：`feat / fix / refactor / docs / chore`。
- 不进 git：`.work/`、`media/**/*.mp4`、`__pycache__/`、`*.ref/`。
- 进 git：`产出/`（含 `segments/*.json`）、`.workbuddy/memory/`、`media/INDEX.md`、各 `meta.json`。

---

最近更新：2026-12-16
