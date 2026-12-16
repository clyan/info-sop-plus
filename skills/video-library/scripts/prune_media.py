#!/usr/bin/env python3
"""项目原片清理（跨平台）——只删原片，保留项目卡 / meta.json / 抽帧表 / 脚本 / 提示词

默认 dry-run：只列出可清理项，不删除。加 --apply 才真正删。
安全约束：只处理含 meta.json 的 V*/C* 项目目录，绝不碰其他文件；删除目标是 <项目>/10_原片/video.mp4。

用法：
    python prune_media.py [--days N] [--apply]

策略：
    --days N   清理登记日期距今天数 >= N 的原片（默认 7；脚本已交付才安全）
    --all      忽略日期，列出全部原片（配合 --apply 全清，谨慎）

示例：
    python prune_media.py                 # 看哪些能清（不删）
    python prune_media.py --days 3 --apply # 真的删 3 天前的原片

删后再刷新索引：python register_media.py --rebuild-index
"""
import sys
import re
import json
import argparse
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parents[3]
LIB = ROOT / "30_素材库"


def parse_args():
    ap = argparse.ArgumentParser(description="项目原片清理（默认 dry-run）")
    ap.add_argument("--days", type=int, default=7, help="清理多少天前的原片（默认 7）")
    ap.add_argument("--all", action="store_true", help="忽略日期，处理全部原片")
    ap.add_argument("--apply", action="store_true", help="真正删除；不加则只报告")
    return ap.parse_args()


def main():
    args = parse_args()
    if not LIB.is_dir():
        print(f"错误：素材库不存在: {LIB}", file=sys.stderr)
        sys.exit(2)

    today = datetime.now().date()
    targets = []
    total_mb = 0.0

    for d in sorted(p for p in LIB.glob("*") if p.is_dir() and re.match(r"^[VC]\d{3}_", p.name)):
        mp = d / "meta.json"
        if not mp.is_file():
            continue
        try:
            meta = json.loads(mp.read_text(encoding="utf-8"))
        except Exception:
            continue

        video = d / "10_原片" / "video.mp4"
        if not video.is_file():
            continue

        date_str = meta.get("date", "") or ""
        try:
            age = (today - datetime.strptime(date_str, "%Y-%m-%d").date()).days
        except (ValueError, TypeError):
            age = 0

        if not args.all and age < args.days:
            continue

        mb = video.stat().st_size / 1024 / 1024
        total_mb += mb
        targets.append((video, mb, age, d.name, meta.get("project_id", d.name[:4])))

    mode = "实际删除" if args.apply else "DRY-RUN（不删除）"
    print(f"==> {mode}：{len(targets)} 个原片，合计 {total_mb:.1f} MB")
    print("保留：项目卡 / meta.json / 抽帧表 / 脚本 / 提示词；删除后可凭链接重新拉片。\n")

    if not targets:
        print("没有符合条件的原片。")
        return

    for video, mb, age, dname, pid in targets:
        flag = "删除" if args.apply else "待删"
        print(f"[{flag}] {pid}  {mb:.1f}MB  登记{age}天  {dname}")

    if args.apply:
        for video, _, _, _, _ in targets:
            video.unlink()
        print(f"\n已删除 {len(targets)} 个原片，释放 {total_mb:.1f} MB")
        print("刷新索引：python register_media.py --rebuild-index")
    else:
        print("\n确认无误后加 --apply 真正删除。")


if __name__ == "__main__":
    main()
