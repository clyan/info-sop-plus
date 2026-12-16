# workspace · 视频号洗发水类目 · 信息流编导工作区

给剪辑输出可直接照着剪的视频脚本。三条 SOP：①**大盘选品**→拆解→AI 复刻；②**第三方视频**→拆解→AI 复刻；③**每周品牌/剪辑数据复盘**。目录按「一条视频一个项目」聚合，详见 `00_说明/目录结构说明.md`。

> - **我是编导，只想知道日常怎么操作** → 看 [`日常操作手册.md`](00_说明/日常操作手册.md)
> - **AI 助手，对齐规矩** → 看 [`AGENT.md`](AGENT.md)
> - 本文件：目录地图、环境、命令入口、常见问题、Git

## 目录结构

```
workspace/
├── 00_说明/                  # 说明文档（日常手册 / 目录设计 / 安装提示 / 踩坑点）
├── AGENT.md / CLAUDE.md      # 工作规矩（AI 读）
├── INDEX.md                 # 全局导航：按需求找资料
├── README.md                # 目录地图 / 环境 / 命令入口
├── 10_输入/                 # 只读原始输入
│   ├── 待归档视频/           # 收件箱（备用）：下载的视频丢这里
│   ├── 大盘数据/<日期>/      # SOP1 投放素材表
│   ├── 自有品牌数据/<周>/    # SOP3 品牌数据
│   └── 剪辑台账/<周>/        # SOP3 剪辑情况表
├── 20_榜单/<日期>/          # 选品排名产物
├── 30_素材库/               # ★核心：一条视频 = 一个自包含项目
│   ├── INDEX.md            # 素材库总索引
│   ├── _收件箱/             # 收件箱：下载的视频丢这里，自动归档
│   ├── 品牌资产/    # 通用资产：产品图/我方代言人/剪辑贴片/品牌视觉卡（全视频共用）
│   ├── 项目卡/                 # 按项目编号保存项目卡
│   ├── V<NNN>_<商品>_<链路>/   # 大盘选品（单条链接专用）
│   └── C<NNN>_<商品>_<链路>/   # 自下载/第三方（单条视频专用）
│       ├── meta.json       # 含 url_hash 稳定指纹
│       ├── 10_原片/ 20_画面帧/
│       ├── 30_拆解脚本/segments.json   # ★唯一事实源
│       └── 40_提示词/ 50_生成视频/
├── 40_周复盘/<周>/          # SOP3 分析产物（含周复盘模板）
├── 50_交付/<周>/            # 给剪辑的脚本（由分段编译，勿手改）
└── skills/                  # 三个工作流 skill：选品出榜 / 素材入库 / 拉片拆解
```

`.work/`（临时产物，随时可清）、`.workbuddy/memory/`（工作记忆）。`.gitignore`：`*.mp4`、`.work/`、`*.ref/`、`__pycache__/`。完整设计见 `00_说明/目录结构说明.md`。

## 环境准备

| 依赖 | 用途 | 说明 |
|---|---|---|
| Python 3 | 所有脚本入口 | `python` 不可用时用 `py -3`；`build_ranking.py` 读 xlsx 需要 `openpyxl`（缺了会提示安装） |
| Node.js | 建表引擎 `buildxlsx.mjs` | 需加入 PATH；引擎来自 WorkBuddy 的 `workbuddy-sheetagent` 插件，默认在 `~/.workbuddy/plugins/cache/workbuddy-builtin/workbuddy-sheetagent/` 下自动搜索，可用环境变量 `BUILDXLSX_ENGINE` 指定 |
| ffmpeg | 抽帧 | 可选：PATH 里有就用，否则 `pip install imageio-ffmpeg`；可用 `FFMPEG_PATH` 指定 |

一键装环境（给他人）：见 [`Windows安装Python和Node提示词.md`](00_说明/Windows安装Python和Node提示词.md)。

## 工作流一 · 选品排名

输入投放素材表 → 按四级类目筛「洗发水」→ 按链路分组算百分位综合分 → 4 张表的榜单 Excel。

```bash
python skills/video-selection-ranking/scripts/build_ranking.py <源表.xlsx> 洗发水 <输出.xlsx>
# 例：python skills/video-selection-ranking/scripts/build_ranking.py 10_输入/大盘数据/20261215/个护1211-13.xlsx 洗发水 20_榜单/20261215/洗发水类目视频排行榜_20261215.xlsx
```

只读源表，不修改原始数据。权重、铁律、列映射见 [`skills/video-selection-ranking/SKILL.md`](skills/video-selection-ranking/SKILL.md)。

## 工作流二 · 脚本拆解

榜单视频 → 下载登记 → 口播转写 → 抽帧 → 分段 → **写分段 JSON** → **重建周表** → **校验**。

**入库/归档由 `video-library` skill 负责**，拆解由 `video-script-breakdown` 负责。脚本入口（AI 用，用户不碰）：

```bash
LIB=skills/video-library
BREAKDOWN=skills/video-script-breakdown

# —— 入库：自己下载的视频丢收件箱，说"归档收件箱"，AI 只问缺的信息 ——
python $LIB/scripts/intake_media.py scan     # 扫收件箱→查重→生成待补清单 .work/intake/pending.json
# AI 把用户补的字段填进 pending.json 的 answers
python $LIB/scripts/intake_media.py commit   # 自动编号(V/C)+建目录+归档+刷新索引

# 榜单素材登记（V=大盘链接 / C=自下载；url_hash 反查）
python $LIB/scripts/register_media.py <临时video.mp4> \
  --account "<视频号>" --product "<商品名>" --chain 直播 --rank 3 --score 91.6 --url "<视频链接>" --move

# 索引刷新 + 原片治理（默认 dry-run；真删须 --apply 且经用户确认）
python $LIB/scripts/register_media.py --rebuild-index
python $LIB/scripts/prune_media.py --days 7

# —— 拆解与钩子提取：消费上面建好的项目目录 ——
python $BREAKDOWN/scripts/extract_frames.py 30_素材库/V003_.../10_原片/video.mp4 30_素材库/V003_.../20_画面帧/
python $BREAKDOWN/scripts/extract_frames.py 30_素材库/V005_.../10_原片/video.mp4 30_素材库/V005_.../40_提示词/ --hook 6

# ★ 写好分段 JSON 后（格式见 skills/video-script-breakdown/assets/SEGMENT_FORMAT.md）：
python $BREAKDOWN/scripts/save_segment.py <seg.json>             # 校验 + 原子保存，只写这一条
python $BREAKDOWN/scripts/rebuild_weekly.py <周>                 # 从全部分段重建周表（带锁）
python $BREAKDOWN/scripts/check_weekly.py <周>                   # 只读校验，直解 XML，输出简短摘要
```

**核心原则：xlsx 不是事实源。** 追加新视频 = 写它自己的分段 JSON + 重建；修改 = 改那条 JSON + 重建；改排名 = 改 JSON 里的 rank + 重建自动重排。**永远不读整张周表，也不用 sheet-agent 往 xlsx 里写。** 详细 9 步与踩坑见 [`skills/video-script-breakdown/SKILL.md`](skills/video-script-breakdown/SKILL.md) 与 [`references/sop.md`](skills/video-script-breakdown/references/sop.md)；入库细节见 [`skills/video-library/SKILL.md`](skills/video-library/SKILL.md)。

10 列格式、合并规则、标签体系、分段 JSON 字段、AI 钩子复刻协议见 skill 的 [`references/output_format.md`](skills/video-script-breakdown/references/output_format.md)、[`assets/SEGMENT_FORMAT.md`](skills/video-script-breakdown/assets/SEGMENT_FORMAT.md)、[`references/ai_video_prompt.md`](skills/video-script-breakdown/references/ai_video_prompt.md) 与 [`assets/HOOK_SPEC_FORMAT.md`](skills/video-script-breakdown/assets/HOOK_SPEC_FORMAT.md)。

## 产出约定（摘要，细节看 skill）

- **按视频项目聚合**：`30_素材库/<V|C><NNN>_<商品>_<链路>/`，`V`=大盘选品、`C`=自下载；编号永久固定、与排名解耦，一条视频的全链路资料住一起。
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
- 不进 git：`.work/`、`*.mp4`、`__pycache__/`、`*.ref/`。
- 进 git：`10_输入/`~`50_交付/`（含项目卡、meta.json、segments.json、INDEX.md）、`.workbuddy/memory/`、各说明文档。

---

最近更新：2026-12-16


`.workbuddy/apps/` stores persistent WorkBuddy application configuration and is tracked with the repository.
