#!/usr/bin/env python3
"""媒体原片清理（跨平台）——只删原片，保留 meta.json / 抽帧表 / 脚本

默认 dry-run：只列出可清理项，不删除。加 --apply 才真正删。
安全约束：只处理含 meta.json 的规范目录，绝不碰其他文件；删除目标是该目录下的 video.mp4。

用法：
    python prune_media.py [--media-root <目录>] [--days N] [--apply]

策略：
    --days N   清理登记日期距今天数 >= N 的原片（默认 7；脚本已交付才安全）
    --all      忽略日期，列出全部原片（配合 --apply 全清，谨慎）

示例：
    python prune_media.py                 # 看哪些能清（不删）
    python prune_media.py --days 3 --apply # 真的删 3 天前的原片
    python prune_media.py --all --apply    # 清空所有原片

删后再刷新索引：python register_media.py --rebuild-index
"""
import sys
import argparse
from datetime import datetime
from pathlib import Path


def parse_args():
    ap = argparse.ArgumentParser(description="媒体原片清理（默认 dry-run）")
    ap.add_argument("--media-root", default="", help="media 根目录，默认当前工作目录/media")
    ap.add_argument("--days", type=int, default=7, help="清理多少天前的原片（默认 7）")
    ap.add_argument("--all", action="store_true", help="忽略日期，处理全部原片")
    ap.add_argument("--apply", action="store_true", help="真正删除；不加则只报告")
    return ap.parse_args()


def main():
    args = parse_args()
    media_root = Path(args.media_root) if args.media_root else Path.cwd() / "media"
    if not media_root.is_dir():
        print(f"错误：media 目录不存在: {media_root}", file=sys.stderr)
        sys.exit(2)

    today = datetime.now().date()
    targets = []
    total_mb = 0.0

    for meta_path in sorted(media_root.glob("*/meta.json")):
        d = meta_path.parent
        try:
            import json
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue

        video = d / meta.get("video", "video.mp4")
        if not video.is_file():
            continue

        date_str = meta.get("date", "")
        try:
            age = (today - datetime.strptime(date_str, "%Y-%m-%d").date()).days
        except ValueError:
            age = 0

        if not args.all and age < args.days:
            continue

        mb = video.stat().st_size / 1024 / 1024
        total_mb += mb
        targets.append((video, mb, age, meta.get("script") or "无脚本"))

    mode = "实际删除" if args.apply else "DRY-RUN（不删除）"
    print(f"==> {mode}：{len(targets)} 个原片，合计 {total_mb:.1f} MB")
    print("保留：meta.json / 抽帧表 / 脚本路径；删除后可从 INDEX.md 的链接重新拉片。\n")

    if not targets:
        print("没有符合条件的原片。")
        return

    for video, mb, age, script in targets:
        flag = "删除" if args.apply else "待删"
        print(f"[{flag}] {video}  {mb:.1f}MB  登记{age}天  脚本:{script}")

    if args.apply:
        for video, _, _, _ in targets:
            video.unlink()
        print(f"\n已删除 {len(targets)} 个原片，释放 {total_mb:.1f} MB")
        print("刷新索引：python register_media.py --rebuild-index")
    else:
        print("\n确认无误后加 --apply 真正删除。")


if __name__ == "__main__":
    main()
