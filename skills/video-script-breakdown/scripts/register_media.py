#!/usr/bin/env python3
"""视频素材登记（跨平台 Windows / macOS / Linux）

把下载的视频归档成可读目录名，写入 meta.json，并自动维护 media/INDEX.md 总索引。
解决"media 里都是时间戳、不知道哪个是哪个"的问题。

用法：
    python register_media.py <视频路径> --account <视频号> --product <商品名> \
        --chain <链路> --rank <排名> --score <综合分> --url <视频链接> \
        [--script <脚本相对路径>] [--date YYYY-MM-DD] [--media-root <目录>]

示例：
    python register_media.py /path/video.mp4 \
        --account "科芮实验室专注去屑" --product "二硫化硒去屑洗发水" \
        --chain 直播 --rank 1 --score 94.1 --url "http://..." \
        --script "产出/20261214/视频脚本拆解_20261214.xlsx" \
        --source-board "产出/20261214/洗发水类目视频排行榜_20261215.xlsx"

行为：
    1. 目标目录 = <media-root>/<日期>_<链路>_<视频号简称>/
    2. 视频复制/移动为 video.mp4（默认复制，加 --move 则移动）
    3. 写 meta.json（含全部元数据 + 抽帧表清单 + 关联脚本）
    4. 重建 INDEX.md（扫描所有 meta.json，按日期倒序）

单独刷新索引（不登记新视频）：
    python register_media.py --rebuild-index [--media-root <目录>]

依赖：Python 3 标准库。默认 media-root = 当前工作目录/media。
"""
import os
import re
import sys
import json
import shutil
import argparse
from datetime import datetime
from pathlib import Path

INDEX_NAME = "INDEX.md"
META_NAME = "meta.json"


def safe_name(s, maxlen=24):
    """把视频号转成可作目录名的安全短名。"""
    s = re.sub(r'[\\/:*?"<>|\r\n\t]', "", s).strip()
    s = re.sub(r"\s+", "", s)
    return (s[:maxlen] or "未命名")


def rebuild_index(media_root):
    """扫描所有视频目录下的 meta.json，重建 INDEX.md。"""
    rows = []
    for meta_path in sorted(media_root.glob(f"*/{META_NAME}")):
        try:
            m = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        d = meta_path.parent
        video = d / m.get("video", "video.mp4")
        frames = m.get("frames", [])
        script = m.get("script") or ""
        rows.append({
            "date": m.get("date", ""),
            "chain": m.get("chain", ""),
            "account": m.get("account", ""),
            "product": m.get("product", ""),
            "rank": m.get("rank", ""),
            "score": m.get("score", ""),
            "dir": d.name,
            "size_mb": round(video.stat().st_size / 1024 / 1024, 1) if video.is_file() else None,
            "frames": len(frames),
            "script": script,
        })

    rows.sort(key=lambda r: (r["date"], str(r["rank"])), reverse=True)

    lines = [
        "# media 素材索引",
        "",
        "每行一个已登记视频。目录名 = `日期_链路_视频号`；点目录进去看 meta.json 与抽帧表。",
        "原片可按需用 `prune_media.py` 清理，元数据与抽帧表会保留。",
        "",
        "| 日期 | 链路 | 视频号 | 商品 | 排名 | 综合分 | 原片(MB) | 抽帧 | 脚本 | 目录 |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        size = r["size_mb"] if r["size_mb"] is not None else "已删"
        script = f"[{Path(r['script']).name}]({r['script'].replace(os.sep, '/')})" if r["script"] else "—"
        product = r["product"].replace("|", "/")[:40]
        lines.append(
            f"| {r['date']} | {r['chain']} | {r['account']} | {product} | "
            f"{r['rank']} | {r['score']} | {size} | {r['frames']} | {script} | [{r['dir']}]({r['dir']}/) |"
        )
    lines += ["", f"共 {len(rows)} 条。登记新视频用 `register_media.py`；此文件由脚本自动生成，勿手改。", ""]

    idx = media_root / INDEX_NAME
    idx.write_text("\n".join(lines), encoding="utf-8")
    return idx, len(rows)


def main():
    ap = argparse.ArgumentParser(description="视频素材登记与索引")
    ap.add_argument("video", nargs="?", help="视频文件路径")
    ap.add_argument("--account", help="视频号")
    ap.add_argument("--product", default="", help="商品名")
    ap.add_argument("--chain", default="", help="链路（直播/小店/CID）")
    ap.add_argument("--rank", default="", help="排名")
    ap.add_argument("--score", default="", help="综合分")
    ap.add_argument("--url", default="", help="视频链接")
    ap.add_argument("--script", default="", help="关联脚本相对路径（相对项目根）")
    ap.add_argument("--source-board", default="", help="来源榜单相对路径（按周归档后路径每周不同，按需传入）")
    ap.add_argument("--date", default="", help="日期 YYYY-MM-DD，默认今天")
    ap.add_argument("--media-root", default="", help="media 根目录，默认当前工作目录/media")
    ap.add_argument("--move", action="store_true", help="移动视频而非复制")
    ap.add_argument("--rebuild-index", action="store_true", help="只重建 INDEX.md")
    args = ap.parse_args()

    media_root = Path(args.media_root) if args.media_root else Path.cwd() / "media"
    media_root.mkdir(parents=True, exist_ok=True)

    if args.rebuild_index:
        idx, n = rebuild_index(media_root)
        print(f"索引已重建: {idx}（{n} 条）")
        return

    if not args.video or not args.account:
        ap.error("登记视频时 video 与 --account 必填")

    video_src = Path(args.video)
    if not video_src.is_file():
        print(f"错误：视频不存在: {video_src}", file=sys.stderr)
        sys.exit(2)

    date = args.date or datetime.now().strftime("%Y-%m-%d")
    dirname = f"{date}_{args.chain}_{safe_name(args.account)}".rstrip("_")
    dest_dir = media_root / dirname
    dest_dir.mkdir(parents=True, exist_ok=True)

    video_dst = dest_dir / "video.mp4"
    if video_src.resolve() != video_dst.resolve():
        if args.move:
            shutil.move(str(video_src), str(video_dst))
        else:
            shutil.copy2(str(video_src), str(video_dst))

    # 抽帧表：若视频同目录已有 sheet_*.png，一并纳入
    frames = sorted(p.name for p in video_src.parent.glob("sheet_*.png"))
    for name in frames:
        target = dest_dir / name
        if not target.exists():
            shutil.copy2(str(video_src.parent / name), str(target))

    meta = {
        "date": date,
        "chain": args.chain,
        "rank": args.rank,
        "score": args.score,
        "account": args.account,
        "product": args.product,
        "url": args.url,
        "source_board": args.source_board,
        "video": "video.mp4",
        "frames": frames,
        "script": args.script,
        "registered_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    (dest_dir / META_NAME).write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    idx, n = rebuild_index(media_root)
    print(f"已登记: {dest_dir}")
    print(f"索引: {idx}（{n} 条）")


if __name__ == "__main__":
    main()
