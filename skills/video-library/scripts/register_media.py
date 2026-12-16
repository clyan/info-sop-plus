#!/usr/bin/env python3
"""视频素材登记（跨平台 Windows / macOS / Linux）——按视频项目聚合结构。

把下载的视频归档到 30_素材库/<V编号>_<商品>_<链路>/10_原片/，写项目 meta.json，
并自动维护 30_素材库/INDEX.md。解决"大盘链接找不到对应素材"的问题。

用法：
    python register_media.py <视频路径> --account <视频号> [--product <商品名>] \
        [--chain <链路>] [--rank <排名>] [--score <综合分>] [--url <视频链接>] \
        [--project-id <V编号>] [--date YYYY-MM-DD] [--move]

行为：
    1. 定位项目：--project-id → url_hash 反查 → 自动分配新 V<NNN> 号
    2. 原片复制到 <项目>/10_原片/video.mp4，抽帧表复制到 <项目>/20_画面帧/
    3. 更新 meta.json（含 url_hash 稳定指纹 + 阶段勾选）
    4. 重建 30_素材库/INDEX.md

单独刷新索引：python register_media.py --rebuild-index
依赖：Python 3 标准库。根目录从脚本位置推导，不写死盘符。
"""
import sys
import re
import json
import shutil
import argparse
from pathlib import Path
from datetime import datetime
from urllib.parse import urlsplit

INDEX_NAME = "INDEX.md"
META_NAME = "meta.json"
ROOT = Path(__file__).resolve().parents[3]
LIB = ROOT / "30_素材库"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from segment_lib import next_project_id, file_content_hash  # noqa: E402  统一编号分配（持久化计数+锁）


def safe_name(s, maxlen=12):
    s = re.sub(r'[\\/:*?"<>|\r\n\t]', "", s or "").strip()
    s = re.sub(r"\s+", "", s)
    return (s[:maxlen] or "未命名")


def url_hash(url: str) -> str:
    import hashlib
    try:
        u = urlsplit(url)._replace(query="", fragment="").geturl()
    except Exception:
        u = url or ""
    return hashlib.md5(u.encode("utf-8")).hexdigest()[:8]


def clean_url(url: str) -> str:
    try:
        return urlsplit(url)._replace(query="", fragment="").geturl()
    except Exception:
        return url


def short_name(s: str) -> str:
    s = s or ""
    if "三个魔发匠" in s:
        return "三个魔发匠防脱"
    if "二硫化硒" in s:
        return "科芮二硫化硒"
    if "牙膏" in s:
        return "于震修护牙膏"
    return safe_name(s.split("·")[0] if "·" in s else s, 12)


def all_projects():
    return sorted((p for p in LIB.glob("*") if p.is_dir() and re.match(r"^[VC]\d{3,}_", p.name)), key=lambda p: p.name)


def find_by_hash(uh, url):
    for d in all_projects():
        mp = d / META_NAME
        if not mp.exists():
            continue
        try:
            m = json.loads(mp.read_text(encoding="utf-8"))
        except Exception:
            continue
        if uh and m.get("url_hash") == uh:
            return d
        if url and m.get("url") and clean_url(m["url"]) == clean_url(url):
            return d
    return None


def write_project_card(proj: Path, meta: dict) -> None:
    pid = meta["project_id"]
    card = proj.parent / "项目卡" / f"{pid}.md"
    if card.exists():
        return
    card.parent.mkdir(parents=True, exist_ok=True)
    stage = meta.get("stage", {})

    def check(name):
        return "x" if stage.get(name) else " "

    lines = [
        f"# {pid} · {meta.get('product', '')} · {meta.get('chain', '')}",
        "", f"[打开项目目录](../{proj.name}/)", "", "## 身份",
        f"- 项目ID：`{pid}`（永久固定，与排名解耦）",
        f"- 来源：{meta.get('source_sop') or ('SOP1_大盘选品' if pid.startswith('V') else 'SOP2_第三方本地')}",
        f"- 视频号：{meta.get('account', '—')}",
        f"- 商品：{meta.get('product', '—')}",
        f"- 链路 / 排名：{meta.get('chain', '—')} / 第 {meta.get('rank') or '—'} 名",
        f"- 原始链接：{meta.get('url') or '无（自下载裸视频）'}",
        f"- content_hash：`{meta.get('content_hash', '')}`",
        f"- 原文件名：{meta.get('imported_from', '')}",
        "", "## 阶段进度",
        f"- [{check('原片')}] 原片 `10_原片/`",
        f"- [{check('画面帧')}] 画面帧 `20_画面帧/`",
        f"- [{check('拆解脚本')}] 拆解脚本 `30_拆解脚本/segments.json`",
        f"- [{check('提示词')}] 提示词 `40_提示词/`",
        f"- [{check('生成视频')}] 生成视频 `50_生成视频/`",
        "",
    ]
    card.write_text("\n".join(lines), encoding="utf-8")


def rebuild_index():
    rows = []
    for d in all_projects():
        mp = d / META_NAME
        if not mp.exists():
            continue
        try:
            m = json.loads(mp.read_text(encoding="utf-8"))
        except Exception:
            continue
        video = d / "10_原片" / "video.mp4"
        frames = list((d / "20_画面帧").glob("sheet_*.png"))
        st = m.get("stage", {})
        rows.append({
            "pid": m.get("project_id", d.name.split("_", 1)[0]), "dir": d.name,
            "chain": m.get("chain", ""), "rank": m.get("rank", ""),
            "score": m.get("score", ""), "account": m.get("account", ""),
            "product": m.get("product", ""), "uh": m.get("url_hash", ""),
            "size": round(video.stat().st_size / 1024 / 1024, 1) if video.is_file() else None,
            "frames": len(frames),
            "orig": "✓" if st.get("原片") else "—",
            "script": "✓" if (d / "30_拆解脚本" / "segments.json").exists() else "—",
            "prompt": "✓" if list((d / "40_提示词").glob("*.md")) else "—",
            "gen": "✓" if list((d / "50_生成视频").glob("*.mp4")) else "—",
        })
    rows.sort(key=lambda r: r["pid"])

    lines = [
        "# 素材库索引 · 一条视频一个项目",
        "",
        "每个 `<前缀><编号>_<商品>_<链路>/` 是自包含文件夹：原片 / 画面帧 / 拆解脚本 / 提示词 / 生成视频。",
        "前缀：`V`=大盘选品(SOP1)，`C`=自己下载/第三方(SOP2)；两条序列各自递增、永久固定、与排名解耦。",
        "编号由计数器在锁内分配，删了项目目录也不会复用；`url_hash` 是从大盘链接反查项目的稳定指纹（去签名参数）。",
        "",
        "| 项目ID | 目录 | 链路 | 排名 | 综合分 | 视频号 | 商品 | url_hash | 原片 | 帧 | 脚本 | 提示词 | 成片 |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        pid = r["pid"]
        card = Path("项目卡") / f"{pid}.md"
        project_label = f"[{pid}]({card.as_posix()})" if (LIB / card).is_file() else pid
        lines.append(
            f"| {project_label} | [{r['dir']}]({r['dir']}/) | {r['chain']} | {r['rank']} | {r['score'] or '—'} | "
            f"{r['account']} | {r['product'][:24]} | `{r['uh']}` | {r['orig']} | {r['frames']} | "
            f"{r['script']} | {r['prompt']} | {r['gen']} |"
        )
    lines += ["", f"共 {len(rows)} 条。此文件由 register_media.py 自动生成，勿手改。", ""]
    idx = LIB / INDEX_NAME
    idx.parent.mkdir(parents=True, exist_ok=True)
    idx.write_text("\n".join(lines), encoding="utf-8")
    return idx, len(rows)


def main():
    ap = argparse.ArgumentParser(description="视频素材登记与索引（按视频项目聚合）")
    ap.add_argument("video", nargs="?", help="视频文件路径")
    ap.add_argument("--account", help="视频号")
    ap.add_argument("--product", default="", help="商品名")
    ap.add_argument("--chain", default="直播", help="链路（直播/小店/CID）")
    ap.add_argument("--rank", default="", help="排名")
    ap.add_argument("--score", default="", help="综合分")
    ap.add_argument("--url", default="", help="视频链接")
    ap.add_argument("--project-id", default="", help="项目编号（V/C）；不给则按 url_hash 反查或自动分配")
    ap.add_argument("--prefix", default="", help="新项目前缀：V=大盘选品 / C=自下载(第三方)；不给则按有无 URL 判断")
    ap.add_argument("--date", default="", help="日期 YYYY-MM-DD，默认今天")
    ap.add_argument("--move", action="store_true", help="移动视频而非复制")
    ap.add_argument("--rebuild-index", action="store_true", help="只重建 INDEX.md")
    args = ap.parse_args()

    if args.rebuild_index:
        idx, n = rebuild_index()
        print(f"索引已重建: {idx}（{n} 条）")
        return

    if not args.video or not args.account:
        ap.error("登记视频时 video 与 --account 必填")

    video_src = Path(args.video)
    if not video_src.is_file():
        print(f"错误：视频不存在: {video_src}", file=sys.stderr)
        sys.exit(2)

    date = args.date or datetime.now().strftime("%Y-%m-%d")
    uh = url_hash(args.url)
    # 定位项目
    proj = None
    pid = args.project_id.strip()
    if pid:
        hits = list(LIB.glob(f"{pid}_*"))
        proj = hits[0] if hits else None
    if proj is None:
        proj = find_by_hash(uh, args.url)
    if proj is None:
        # 新项目前缀：显式 --prefix 优先；否则有链接→V（大盘），无链接→C（自下载）
        prefix = args.prefix.strip().upper() if args.prefix else ("V" if args.url.lower().startswith("http") else "C")
        pid = next_project_id(prefix)
        dname = f"{pid}_{short_name(args.product or args.account)}_{args.chain}"
        proj = LIB / dname
    for sub in ("10_原片", "20_画面帧", "30_拆解脚本", "40_提示词", "50_生成视频"):
        (proj / sub).mkdir(parents=True, exist_ok=True)

    video_dst = proj / "10_原片" / "video.mp4"
    if video_src.resolve() != video_dst.resolve():
        if args.move:
            shutil.move(str(video_src), str(video_dst))
        else:
            shutil.copy2(str(video_src), str(video_dst))

    frames = sorted(p.name for p in video_src.parent.glob("sheet_*.png"))
    for name in frames:
        target = proj / "20_画面帧" / name
        if not target.exists():
            shutil.copy2(str(video_src.parent / name), str(target))

    mp = proj / META_NAME
    meta = {}
    if mp.exists():
        try:
            meta = json.loads(mp.read_text(encoding="utf-8"))
        except Exception:
            meta = {}
    pid = meta.get("project_id") or proj.name.split("_", 1)[0]
    st = meta.get("stage", {})
    st["原片"] = True
    if frames:
        st["画面帧"] = True
    meta.update({
        "project_id": pid, "date": date, "chain": args.chain, "rank": args.rank,
        "score": args.score, "account": args.account, "product": args.product,
        "url": args.url, "url_clean": clean_url(args.url), "url_hash": uh,
        "content_hash": file_content_hash(video_dst) if video_dst.is_file() else "",
        "video": "10_原片/video.mp4", "frames": frames, "stage": st,
        "registered_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })
    mp.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    write_project_card(proj, meta)
    idx, n = rebuild_index()
    print(f"已登记: {proj}")
    print(f"项目ID: {pid}  url_hash: {uh}")
    print(f"索引: {idx}（{n} 条）")


if __name__ == "__main__":
    main()
