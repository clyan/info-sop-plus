---
name: video-library
description: 视频素材库管理——把用户下载的视频/音频素材从收件箱归档进 30_素材库,自动查重、问缺失字段、编号建目录、写 meta/项目卡、维护 INDEX 索引;也负责榜单下载素材的登记、索引刷新、原片清理。当用户说"归档收件箱""整理下载的视频""把视频入库/登记""刷新素材库索引""清理原片",或贴了一个本地视频路径要存进素材库时使用。不做拉片拆解/转写/出脚本(那是 video-script-breakdown)。
agent_created: true
---

# Video Library · 视频素材库管理

## Overview

素材库（`30_素材库/`）是整套工作流的数据底座：一条视频 = 一个自包含项目文件夹，全链路资料（原片/画面帧/拆解脚本/提示词/成片）住同一处，靠永久编号 `<V|C><NNN>` 关联。本 skill 负责这个底座的**入库与治理**：把散落在收件箱/临时目录的素材规范归档、查重、编号、写元数据、维护索引、清理膨胀原片。

**它不碰拆解本身**——转写、抽帧、分段、出脚本交给 `video-script-breakdown`。两者共享同一个素材库，靠 `segment_lib.py`（各带一份副本，逻辑一致）和项目文件夹约定衔接。

## When to Use

- 用户说"归档收件箱""整理下载的视频""把视频入库/登记一下""这个视频要存起来"
- 用户贴了一个本地视频/音频路径，且不在任何项目目录里，要存进素材库
- 榜单视频下载后要登记进项目（SOP1 的入库环节）
- "刷新素材库索引""索引对不上""清理原片/释放空间"
- **不需要**用户碰命令、建目录、定编号——这些全自动

不适用：拉片拆解、口播转写、抽帧分段、出脚本 Excel、AI 视频提示词（走 `video-script-breakdown`）。

## ⚠️ 核心数据模型（务必理解，别和拆解 skill 搞混）

- 事实源是每条视频一个的项目文件夹：`30_素材库/视频项目/<V|C><NNN>_<商品>_<链路>/`，内含 `meta.json`、`10_原片/`、`20_画面帧/`、`30_拆解脚本/`、`40_提示词/`、`50_生成视频/`。
- 项目卡由入库脚本写到 `30_素材库/视频项目/<项目目录>/00_项目卡.md`，素材库索引可直达项目卡和视频目录。**写卡是保守行为**：卡已存在就不覆盖（避免整卡重写丢字段），只有新入库才按模板写；模板升级迁移或人工要求刷新时才显式 `force=True` 重生成。卡上字段：身份信息（含来源榜单/综合分/去签名链接/url_hash）、阶段进度勾选、`open_tasks` 遗留待办（有则显示）、产物说明。
- 编号 `V`=大盘选品（有链接）、`C`=自下载/第三方（无链接），两条序列各自递增、永久固定、删目录不复用。由 `30_素材库/.id_counter.json` 在文件锁内分配。
- 查重按整文件 MD5（`content_hash`），换名重复下载也能识别。
- `url_hash`（去签名 URL 的 MD5 前 8 位）用于从大盘链接反查项目。
- `INDEX.md` 是索引产物，由 `register_media.py --rebuild-index` 自动生成，勿手改。

## 收件箱归档 SOP（用户下载视频后的标准流程，4 步）

完整交互规则见 `references/intake_sop.md`。触发后照做，不要再问用户要不要：

### 第 1 步 · 扫描
```bash
python <skill目录>/scripts/intake_media.py scan
```
扫两个收件箱（`30_素材库/_收件箱/`、`10_输入/待归档视频/`）→ 算 content_hash 查重 → 从文件名尽力猜商品/链路 → 写 `.work/intake/pending.json` → 打印"已猜/需补"。

### 第 2 步 · 只问缺失字段（关键）
读 `pending.json`，对 `status=pending` 的项，**只问 answers 里空着的** `product`/`chain`/`account`，已猜出的不要重复问；多条合并成一次提问。来源（account）用 `references/intake_sop.md` 的「常见来源速查」列成选项让用户点选。有大盘链接就问一句填 `answers.url`（决定走 V），没有留空走 C。把结果写回 `pending.json` 的 answers。

### 第 3 步 · 归档
```bash
python <skill目录>/scripts/intake_media.py commit
```
校验必填 → 锁内分配编号 → 建全套目录 → 移动原片+抽帧表 → 写 meta.json/项目卡 → 刷新 INDEX。重复内容自动跳过。

### 第 4 步 · 交接（如果用户还要拆解）
归档完每条已是规范项目。转写/抽帧/分段/建表走 `video-script-breakdown` 的主 SOP——**本 skill 到此为止**。

## 榜单素材登记（SOP1 入库环节）

从榜单拿到 CDN 链接后立即下载（签名有时效），再登记：
```bash
python <skill目录>/scripts/register_media.py "<临时视频路径>" \
  --account "<视频号>" --product "<商品名>" --chain 直播 \
  --rank 3 --score 91.6 --url "<视频链接>" --move
```
定位优先级：`--project-id` → `url_hash`/url 反查 → 自动分配新号。有链接默认 V，无链接默认 C（可用 `--prefix` 强制）。

> ⚠️ 腾讯妙思等平台下载的 `ads_svp_video__*.f32.m4a` 常被误命名为音频，实际是竖版 MP4（文件头 `ftypisom`）。**先验文件头**：是 MP4 就改后缀为 `.mp4` 再归档，不要当成 m4a 入库，也不要为它改脚本白名单。

## 索引与清理

```bash
python <skill目录>/scripts/register_media.py --rebuild-index          # 手动刷新 INDEX.md
python <skill目录>/scripts/prune_media.py                            # dry-run：列出 ≥7 天原片，不删
python <skill目录>/scripts/prune_media.py --days 3 --apply            # 真删（须用户确认）
```
`prune_media.py` 只删 `10_原片/video.mp4`，保留项目卡/meta/抽帧表/脚本/提示词；删后刷新索引。默认 dry-run，**真删前必须征得用户确认**。

## Iron Rules

1. **不替用户瞎填商品/链路**：猜不出就问，用户答"不知道"才填占位。
2. **只问一次、只问缺口**：所有视频的缺失字段合并成一次提问。
3. **编号不用用户管**：V/C 由有无链接决定，号码由计数器在锁内分配，绝不问用户几号。
4. **查重按内容不按文件名**：content_hash 命中已有项目就跳过，不建两个项目。
5. **commit 前查完整性**：缺商品/链路直接拒绝，不建半截目录。
6. **m4a 先验文件头**：`ads_svp_video__*.m4a` 多为误命名的 MP4，按视频处理。
7. **INDEX 是产物**：只由脚本生成，勿手改；数据改动走 meta.json + rebuild-index。
8. **真删原片须确认**：prune 默认 dry-run，`--apply` 前先给用户看清单。

## 与 video-script-breakdown 的分工

| 职责 | 本 skill (video-library) | video-script-breakdown |
|---|---|---|
| 收件箱归档 / 查重 / 编号建目录 | ✅ | — |
| 榜单素材登记 / 索引 / 原片清理 | ✅ | — |
| 口播转写 / 抽帧 / 分段 | — | ✅ |
| 写 segments.json / 重建周表 / 校验 | — | ✅ |
| AI 视频提示词 | — | ✅ |
| `segment_lib.py` | 自带副本 | 自带副本（逻辑一致，指向同一素材库） |

## Resources

- `references/intake_sop.md` — **收件箱导入 SOP**：扫描→只问缺失字段→自动编号建目录→交接拆解（触发话术、来源速查表、铁律）
- `scripts/intake_media.py` — 收件箱导入：`scan` 扫描+查重+生成待补清单 / `commit` 自动编号建目录归档+刷新索引
- `scripts/register_media.py` — 素材登记 + INDEX 重建（`--rebuild-index`）
- `scripts/prune_media.py` — 原片清理（默认 dry-run）
- `scripts/segment_lib.py` — 公共工具：路径/编号分配/文件锁/原子写/查重（与拆解 skill 各带一份副本）

## 跨平台约定（Windows / macOS / Linux）

- 脚本入口全部是 Python（`.py`），无 `.sh`；`python <skill目录>/scripts/<脚本>.py` 调用，Windows 上 `python` 不可用则用 `py -3`。
- 路径用 `pathlib` 从脚本位置推导（`parents[3]` = 项目根），不硬编码盘符/`~`/`/Users/`。
- 中文路径已处理；两个收件箱位置、编号计数器、索引均相对项目根定位。
