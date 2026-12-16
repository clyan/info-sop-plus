#!/usr/bin/env python3
"""从视频每 2 秒抽 1 帧，按 5x3 拼成联系表（0-30 / 30-60 / 60-90 秒三段）
   跨平台 Windows / macOS / Linux

用法（在任意工作目录执行均可）：
    python extract_frames.py <视频路径> <输出目录>

ffmpeg 定位优先级：
    1. 环境变量 FFMPEG_PATH
    2. PATH 中的 ffmpeg
    3. Python 包 imageio-ffmpeg 自带二进制（pip install imageio-ffmpeg）

依赖：Python 3；ffmpeg 或 imageio-ffmpeg 二选一。
"""
import os
import re
import sys
import shutil
import subprocess
from pathlib import Path


def find_ffmpeg():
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


def probe_duration(ff, video):
    """返回视频时长秒数（float）；失败返回 90.0。"""
    r = subprocess.run([ff, "-hide_banner", "-i", str(video)],
                       capture_output=True, text=True, errors="replace")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.?\d*)", r.stderr)
    if not m:
        return 90.0
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    video = Path(sys.argv[1])
    outdir = Path(sys.argv[2])
    if not video.is_file():
        print(f"错误：视频不存在: {video}", file=sys.stderr)
        sys.exit(2)
    outdir.mkdir(parents=True, exist_ok=True)

    ff = find_ffmpeg()
    if not ff:
        print("未找到 ffmpeg。请设置环境变量 FFMPEG_PATH，或执行: pip install imageio-ffmpeg", file=sys.stderr)
        sys.exit(3)

    duration = probe_duration(ff, video)
    print(f"ffmpeg={ff}  时长≈{duration:.1f}s")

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


if __name__ == "__main__":
    main()
