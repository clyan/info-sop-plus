# workspace · 视频号洗发水类目 · 信息流编导工作区

给剪辑输出可直接照着剪的视频脚本。两条主线：**选品排名**（从投放素材表里客观筛出最值得拆的视频）→ **脚本拆解**（拉片，输出 9 列脚本 Excel）。两条工作流都已固化为 skill，所有说明从 `AGENT.md` 读起。

> 岗位背景与协作约定见 [`AGENT.md`](AGENT.md)；长期记忆见 [`.workbuddy/memory/MEMORY.md`](.workbuddy/memory/MEMORY.md)。

## 目录结构

```
workspace/
├── AGENT.md                 # 工作指令：角色、协作方式、目录约定、脚本产出规范
├── README.md                # 本文件
├── source/<日期>/           # 原始投放素材表（个护 / 美妆 xlsx，选品排名的输入）
├── 产出/<周一日期>/          # 按周归档的交付物
│   ├── 洗发水类目视频排行榜_<构建日期>.xlsx   # 榜单：直播榜 / 小店榜 / CID榜 / 指标口径
│   └── 视频脚本拆解_<周一日期>.xlsx          # 本周脚本合集：单 sheet 连续往下排
├── media/                   # 拉片素材库（自带索引）
│   ├── INDEX.md             #   总索引：日期 / 链路 / 视频号 / 商品 / 排名 / 综合分 / 脚本 / 目录
│   └── <日期>_<链路>_<视频号>/               #   meta.json + video.mp4 + 抽帧联系表 sheet_*.png
├── skills/                  # 所有工作流的唯一载体
│   ├── video-selection-ranking/   # 选品排名：源表 → 榜单 Excel
│   └── video-script-breakdown/    # 脚本拆解：拉片 → 9 列脚本 Excel（含素材登记 / 抽帧 / 清理脚本）
├── .workbuddy/memory/       # 工作记忆：按日日志（append-only）+ 长期 MEMORY.md
├── .work/                   # 临时产物（中间 JSON / spec 骨架），交付后清空，不进 git
└── Windows安装Python和Node提示词.md   # 给他人装环境用的提示词
```

`.gitignore`：`media/**/*.mp4`（原片不进 git，meta / 抽帧表 / 索引进）、`.work/`、`*.ref/`、`__pycache__/`。

## 环境准备

| 依赖 | 用途 | 说明 |
|---|---|---|
| Python 3 | 所有脚本入口 | `python` 不可用时用 `py -3`；脚本只用标准库 + `openpyxl`（`build_ranking.py` 读 xlsx 用，缺了会提示安装） |
| Node.js | 建表引擎 `buildxlsx.mjs` | 需加入 PATH；引擎来自 WorkBuddy 的 `workbuddy-sheetagent` 插件，默认在 `~/.workbuddy/plugins/cache/workbuddy-builtin/workbuddy-sheetagent/` 下自动搜索，可用环境变量 `BUILDXLSX_ENGINE` 指定路径 |
| ffmpeg | 抽帧 | 可选：PATH 里有就用，否则 `pip install imageio-ffmpeg`；可用 `FFMPEG_PATH` 指定 |

一键装环境（给他人）：见 [`Windows安装Python和Node提示词.md`](Windows安装Python和Node提示词.md)。

## 工作流一 · 选品排名

输入投放素材表 → 按四级类目筛「洗发水」→ 按链路分组算百分位综合分 → 4 张表的榜单 Excel。

```bash
python skills/video-selection-ranking/scripts/build_ranking.py <源表.xlsx> 洗发水 <输出.xlsx>
# 例：python skills/video-selection-ranking/scripts/build_ranking.py source/20261215/个护1211-13.xlsx 洗发水 产出/20261214/洗发水类目视频排行榜_20261216.xlsx
```

- 权重：3s 完播 35% + 浅层 CVR 35% + 3s 快滑反向 20% + 平均播放时长 10%；CTR 仅展示不计分。
- 三条铁律：链路不混排、CID 榜剔除 CVR 后其余权重归一化、按视频链接去重（忽略签名参数）。
- 只读源表，不修改原始数据。详见 [`skills/video-selection-ranking/SKILL.md`](skills/video-selection-ranking/SKILL.md)。

## 工作流二 · 脚本拆解

榜单视频 → 下载登记 → 口播转写 → 抽帧对齐 → 按时间轴分段 → 追加进本周 `视频脚本拆解_<周一日期>.xlsx`。

```bash
SKILL=skills/video-script-breakdown

# 下载到 media/_incoming/ 后登记（签名链接会过期，拿到立即下载）
python $SKILL/scripts/register_media.py media/_incoming/video.mp4 \
  --account "<视频号>" --product "<商品名>" --chain 直播 --rank 3 --score 91.6 --url "<视频链接>" --move

# 抽帧：每 2 秒一帧，输出 sheet_0.png / sheet_30.png / sheet_60.png 到该视频目录
python $SKILL/scripts/extract_frames.py media/<目录>/video.mp4 media/<目录>/

# 脚本交付后回填脚本路径并刷新索引（手改 meta.json 后也可用 --rebuild-index）
python $SKILL/scripts/register_media.py --rebuild-index

# 原片膨胀治理（默认 dry-run 只报告；真删须加 --apply，需用户确认）
python $SKILL/scripts/prune_media.py --days 7
```

- **转写**用 AudioTranscribe 直接传 mp4，逐句时间戳是分段唯一基准——榜单「时长(s)」是播放口径，不是视频全长。
- **建表**复制 `skills/video-script-breakdown/assets/spec_template.mjs` 到 `.work/<表名>/spec.mjs`，填好后 `node <buildxlsx.mjs> <spec.mjs> <输出.xlsx>`；引擎不覆盖已有文件；构建后必须用 sheet-agent 回读校验。
- 9 列格式、功能标签体系、每步踩坑见 [`skills/video-script-breakdown/SKILL.md`](skills/video-script-breakdown/SKILL.md) 与 [`references/sop.md`](skills/video-script-breakdown/references/sop.md)。

## 产出约定

- **按周归档**：`产出/<周一日期>/`（`20261214` = 2026-12-14 那周）。下周新建目录，不混放。
- **脚本一周一个 xlsx**，单 sheet「脚本拆解」连续往下排：视频之间不空行；A/B 列按视频组分别纵向合并（每组首行写链接 + 对象标识）；序号全局连续；时间区间从 `00:00` 起连续不重叠。
- **追加新视频** = 在末尾续行 + 新增一组 A/B 合并 + 序号接着排。多视频合并的写法参考上一次的 spec（`ranks.json`-style 的素材 JSON 读入、按视频组累加序号），不手抄数据。
- **素材目录** = `media/<日期>_<链路>_<视频号>/`，同账号多条视频加 `_R<排名>` 后缀防撞名；`meta.json` 记录完整元数据与关联脚本。

## 常见问题

| 现象 | 处理 |
|---|--- refers to the output format spec |
| 引擎报文件已存在 | `buildxlsx.mjs` 不覆盖，先归档旧文件或换新文件名 |
| 建表成功但内容不对 | exit=0 只证明公式/格式 OK，必须 sheet-agent 回读：表头 / 合并 / 序号 / 时长合计 / 抽样 G-H-I |
| 榜单时长与视频不符 | 榜单「时长(s)」是播放口径，分段以转写时间戳为准 |
| 报错找不到 ranks.json | 手动跑 spec 前须先把 `ranks.json` 放到 `skills/video-selection-ranking/assets/`（一键脚本会自动放） |
| Windows 提示 python 不是命令 | 用 `py -3`，或重装 Python 时勾选 Add Python to PATH |

## Git

- 主分支 `main`（本地默认分支名为 `master`，提交前确认）。提交信息用 conventional commits：`feat / fix / refactor / docs / chore`。
- `.work/`、`media/**/*.mp4`、`__pycache__/`、`*.ref/` 不进 git；`.workbuddy/memory/` 日志与 `media/INDEX.md`、各 `meta.json` 进 git。

---

最近更新：2026-12-16
