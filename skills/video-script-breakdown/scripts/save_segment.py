"""保存/更新单条视频的分段事实源（并发安全：只写自己的文件，原子替换）。

用法：
  python save_segment.py <segment.json 路径或含单视频的 JSON>

segment JSON 结构见 assets/SEGMENT_FORMAT.md。写入前校验，通过后落到
产出/<week>/segments/<chain>_rank<NN>.json，并给出是否触发重建的提示。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from segment_lib import atomic_write_json, segment_filename, segments_dir, validate_segment  # noqa: E402


def main():
    if len(sys.argv) != 2:
        print("用法: python save_segment.py <segment.json>")
        sys.exit(2)
    src = Path(sys.argv[1]).resolve()
    obj = json.loads(src.read_text(encoding="utf-8"))

    errs = validate_segment(obj)
    if errs:
        print("校验失败，未写入：")
        for e in errs:
            print("  -", e)
        sys.exit(1)

    week = str(obj["week"])
    dst = segments_dir(week) / segment_filename(obj["chain"], obj["rank"])
    existed = dst.exists()
    atomic_write_json(dst, obj)

    action = "更新" if existed else "新增"
    print(f"{action}分段: {dst}")
    print(f"  链路={obj['chain']} 排名={obj['rank']} 段数={len(obj['segments'])} 时长={obj['duration']}s")
    print("提示: 运行 python rebuild_weekly.py <week> 生成/刷新周表（如与他人并发，锁会自动串行化）。")


if __name__ == "__main__":
    main()
