#!/usr/bin/env python3
"""从视频抽取关键帧联系表或钩子高频帧，跨平台 Windows / macOS / Linux。

用法（在任意工作目录执行均可）：
    # 1) 全片拆解模式（默认）：每 2 秒抽 1 帧，按 5x3 拼成 0-30 / 30-60 / 60-90 秒联系表
    python extract_frames.py <视频路径> <输出目录>

    # 2) 钩子复刻模式：按指定秒数高频抽帧（默认 fps=4，每 0.25 秒 1 帧）
    #    同时生成首帧参考图 hook_firstframe.png、高频联系表 hook_grid.png、逐帧图 hook_frames/h_*.png
    python extract_frames.py <视频路径> <输出目录> --hook 6 --fps 4

ffmpeg 定位优先级：
    1. 环境变量 FFMPEG_PATH
    2. PATH 中的 ffmpeg
    3. Python 包 imageio-ffmpeg 自带二进制（pip install imageio-ffmpeg）

依赖：Python 3；ffmpeg 或 imageio-ffmpeg 二选一。
"""
from __future__ import annotations

import argparse
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


def find_ffmpeg() -> str | None:
    env = os.environ.get("FFMPEG_PATH")
    if env and Path(env).is_file():
        return env

    which = shutil.which("ffmpeg")
    if which:
        return which

    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return None


def probe_duration(ff: str, video: Path) -> float:
    """返回视频时长秒数（float）；失败返回 90.0。"""
    r = subprocess.run(
        [ff, "-hide_banner", "-i", str(video)],
        capture_output=True, text=True, errors="replace",
    )
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.?\d*)", r.stderr)
    if not m:
        return 90.0
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def extract_full_sheets(ff: str, video: Path, outdir: Path, duration: float) -> None:
    """默认模式：每 2 秒抽 1 帧，输出 0-30 / 30-60 / 60-90 秒联系表。"""
    for start in (0, 30, 60):
        if start >= duration:
            break
        target = outdir / f"sheet_{start}.png"
        subprocess.run(
            [ff, "-hide_banner", "-loglevel", "error", "-ss", str(start), "-t", "31",
             "-i", str(video), "-vf", "fps=1/2,scale=216:384,tile=5x3",
             "-frames:v", "1", "-y", str(target)],
            check=True,
        )
        print(f"已生成 {target}")


def extract_hook_bundle(ff: str, video: Path, outdir: Path, hook_sec: float, fps: float) -> None:
    """钩子复刻模式：导出首帧参考图 + 逐帧高清图 + 4 列高频联系表。"""
    frames_dir = outdir / "hook_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    # 清理旧的逐帧图，避免残留帧混入新联系表
    for old in frames_dir.glob("h_*.png"):
        old.unlink()

    first_frame = outdir / "hook_firstframe.png"
    subprocess.run(
        [ff, "-hide_banner", "-loglevel", "error", "-i", str(video),
         "-frames:v", "1", "-vf", "scale=720:-1", "-y", str(first_frame)],
        check=True,
    )
    print(f"已生成首帧参考图 {first_frame}")

    pattern = str(frames_dir / "h_%03d.png")
    subprocess.run(
        [ff, "-hide_banner", "-loglevel", "error", "-i", str(video),
         "-t", str(hook_sec), "-vf", f"fps={fps},scale=720:-1", "-y", pattern],
        check=True,
    )
    extracted = sorted(frames_dir.glob("h_*.png"))
    if not extracted:
        raise RuntimeError("未能抽取到钩子逐帧图片，请检查视频文件或 --hook 时长设置")
    print(f"已生成逐帧图 {len(extracted)} 张 -> {frames_dir}")

    cols = 4
    rows = max(1, math.ceil(len(extracted) / cols))
    grid_path = outdir / "hook_grid.png"
    subprocess.run(
        [ff, "-hide_banner", "-loglevel", "error", "-i", pattern,
         "-vf", f"scale=270:-1,tile={cols}x{rows}", "-frames:v", "1", "-y", str(grid_path)],
        check=True,
    )
    print(f"已生成高频联系表 {grid_path}（{cols}x{rows}，覆盖前 {hook_sec}s @ {fps}fps）")


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="视频抽帧工具（支持全片联系表与钩子高频抽帧）")
    ap.add_argument("video", help="输入视频路径")
    ap.add_argument("outdir", help="输出目录路径")
    ap.add_argument("--hook", type=float, default=None, help="钩子秒数；传入后进入钩子高频抽帧模式")
    ap.add_argument("--fps", type=float, default=4.0, help="钩子模式抽帧帧率（默认 4，即每 0.25s 一帧）")
    return ap.parse_args()


def main() -> None:
    args = parse_args()
    video = Path(args.video)
    outdir = Path(args.outdir)

    if not video.is_file():
        print(f"错误：视频不存在: {video}", file=sys.stderr)
        sys.exit(2)
    if args.hook is not None and args.hook <= 0:
        print("错误：--hook 必须大于 0", file=sys.stderr)
        sys.exit(2)
    if args.fps <= 0:
        print("错误：--fps 必须大于 0", file=sys.stderr)
        sys.exit(2)

    outdir.mkdir(parents=True, exist_ok=True)
    ff = find_ffmpeg()
    if not ff:
        print("未找到 ffmpeg。请设置环境变量 FFMPEG_PATH，或执行: pip install imageio-ffmpeg", file=sys.stderr)
        sys.exit(3)

    duration = probe_duration(ff, video)
    print(f"ffmpeg={ff}  时长≈{duration:.1f}s")

    if args.hook is not None:
        extract_hook_bundle(ff, video, outdir, args.hook, args.fps)
    else:
        extract_full_sheets(ff, video, outdir, duration)


if __name__ == "__main__":
    main()
