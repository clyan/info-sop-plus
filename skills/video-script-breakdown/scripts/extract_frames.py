#!/usr/bin/env python3
"""从视频抽取关键帧联系表或钩子高频帧，跨平台 Windows / macOS / Linux。

用法（在任意工作目录执行均可）：
    # 1) 全片拆解模式（默认）：每 2 秒抽 1 帧，每 30 秒拼一张 5x3 联系表，覆盖至片尾
    python extract_frames.py <视频路径> <输出目录>

    # 2) 钩子复刻模式：按指定秒数高频抽帧（默认 fps=2，每 0.5 秒 1 帧；动作复杂可 --fps 4 加密）
    #    同时生成首帧参考图 hook_firstframe.png、分页高频联系表 hook_grid.png / hook_grid_2.png、逐帧图 hook_frames/h_*.png
    python extract_frames.py <视频路径> <输出目录> --hook 6 --fps 2
    # 2b) 场景检测模式：select 挑切点 + 每秒保底一帧，帧数通常更少；阈值 0.3 起步，漏帧就调低
    python extract_frames.py <视频路径> <输出目录> --hook 6 --scene 0.3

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


def probe_duration(ff: str, video: Path) -> float | None:
    """返回视频时长秒数，无法读取时返回 None。"""
    r = subprocess.run(
        [ff, "-hide_banner", "-i", str(video)],
        capture_output=True, text=True, errors="replace",
    )
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.?\d*)", r.stderr)
    if not m:
        return None
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def probe_fps(ff: str, video: Path) -> float:
    """返回输入帧率（fps），读不到时按 24 兜底。兼容 ffmpeg stderr 的 `30 fps` 写法。"""
    r = subprocess.run(
        [ff, "-hide_banner", "-i", str(video)],
        capture_output=True, text=True, errors="replace",
    )
    m = re.search(r"(\d+(?:\.\d+)?)\s*fps", r.stderr)
    if not m:
        return 24.0
    return float(m.group(1))


def extract_full_sheets(ff: str, video: Path, outdir: Path, duration: float) -> None:
    """默认模式：每 2 秒抽 1 帧，每 30 秒输出一张联系表。"""
    for start in range(0, math.ceil(duration), 30):
        target = outdir / f"sheet_{start}.png"
        subprocess.run(
            [ff, "-hide_banner", "-loglevel", "error", "-ss", str(start), "-t", "30",
             "-i", str(video), "-vf", "fps=1/2:start_time=0:round=up,scale=216:384,tile=5x3",
             "-frames:v", "1", "-y", str(target)],
            check=True,
        )
        if not target.is_file():
            raise RuntimeError(f"未能生成第 {start} 秒的联系表")
        print(f"已生成 {target}")


PAGE_FRAMES = 20  # 每张联系表最多 20 帧（4 列 × 5 行），避免拼出超长长条图
SCENE_FALLBACK_SEC = 1.0  # 场景检测模式下的保底抽帧间隔（秒）：静态段每 1s 留一张，防漏


def extract_hook_bundle(ff: str, video: Path, outdir: Path, hook_sec: float,
                        fps: float, scene_thr: float | None = None) -> None:
    """钩子复刻模式：导出首帧参考图 + 逐帧高清图 + 分页高频联系表。

    scene_thr 为 None：按 ``fps`` 等密度抽帧。
    scene_thr 给定（0~1 场景分数阈值）：ffmpeg select 挑场景切点帧，
    并每隔 ``SCENE_FALLBACK_SEC`` 保底留一张，避免静态段漏帧。
    """
    frames_dir = outdir / "hook_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    # 清理旧的逐帧图与旧联系表，避免残留帧/旧长条图混入
    for old in frames_dir.glob("h_*.png"):
        old.unlink()
    for old in outdir.glob("hook_grid*.png"):
        old.unlink()

    first_frame = outdir / "hook_firstframe.png"
    subprocess.run(
        [ff, "-hide_banner", "-loglevel", "error", "-i", str(video),
         "-frames:v", "1", "-vf", "scale=720:-1", "-y", str(first_frame)],
        check=True,
    )
    print(f"已生成首帧参考图 {first_frame}")

    if scene_thr is not None:
        src_fps = probe_fps(ff, video)
        keep_every = max(1, round(src_fps * SCENE_FALLBACK_SEC))
        # 滤镜参数内逗号须转义 \,，否则会被当成滤镜链分隔符（Python 里写双反斜杠）
        vf = (f"select=gt(scene\\,{scene_thr})+not(mod(n\\,{keep_every})),"
              f"scale=720:-1")
        mode_note = f"场景检测 thr={scene_thr}（源 {src_fps:.1f}fps，保底每 {SCENE_FALLBACK_SEC:g}s 一张）"
    else:
        vf = f"fps={fps},scale=720:-1"
        mode_note = f"等密度 {fps}fps"

    pattern = str(frames_dir / "h_%03d.png")
    subprocess.run(
        [ff, "-hide_banner", "-loglevel", "error", "-i", str(video),
         "-t", str(hook_sec), "-vf", vf, "-y", pattern],
        check=True,
    )
    extracted = sorted(frames_dir.glob("h_*.png"))
    if not extracted:
        raise RuntimeError("未能抽取到钩子逐帧图片，请检查视频文件或 --hook 时长/场景阈值设置")
    print(f"已生成逐帧图 {len(extracted)} 张（{mode_note}）-> {frames_dir}")

    cols, rows = 4, 5
    pages = [extracted[i:i + PAGE_FRAMES] for i in range(0, len(extracted), PAGE_FRAMES)]
    for page_idx, page in enumerate(pages, start=1):
        start_no = (page_idx - 1) * PAGE_FRAMES + 1
        grid_path = outdir / ("hook_grid.png" if page_idx == 1 else f"hook_grid_{page_idx}.png")
        subprocess.run(
            [ff, "-hide_banner", "-loglevel", "error", "-start_number", str(start_no),
             "-i", pattern, "-vf", f"scale=270:-1,tile={cols}x{rows}",
             "-frames:v", "1", "-y", str(grid_path)],
            check=True,
        )
        print(f"已生成联系表 {grid_path}（{cols}x{rows}，本页 {len(page)} 帧，覆盖前 {hook_sec}s，{mode_note}）")


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="视频抽帧工具（支持全片联系表与钩子高频抽帧）")
    ap.add_argument("video", help="输入视频路径")
    ap.add_argument("outdir", help="输出目录路径")
    ap.add_argument("--hook", type=float, default=None, help="钩子秒数；传入后进入钩子高频抽帧模式")
    ap.add_argument("--fps", type=float, default=2.0, help="等密度模式抽帧帧率（默认 2，即每 0.5s 一帧；动作复杂可加密到 4）")
    ap.add_argument("--scene", type=float, default=None, metavar="THR",
                    help="场景检测阈值 0~1（如 0.3）；传入后改用 ffmpeg 场景切点 + 每秒保底一帧，替代等密度 fps")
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
    if args.scene is not None and not (0 < args.scene <= 1):
        print("错误：--scene 阈值必须在 0~1 之间", file=sys.stderr)
        sys.exit(2)

    outdir.mkdir(parents=True, exist_ok=True)
    ff = find_ffmpeg()
    if not ff:
        print("未找到 ffmpeg。请设置环境变量 FFMPEG_PATH，或执行: pip install imageio-ffmpeg", file=sys.stderr)
        sys.exit(3)

    duration = probe_duration(ff, video)
    duration_text = f"≈{duration:.1f}s" if duration is not None else "未知"
    print(f"ffmpeg={ff}  时长{duration_text}")

    if args.hook is not None:
        extract_hook_bundle(ff, video, outdir, args.hook, args.fps, scene_thr=args.scene)
    else:
        if duration is None or duration <= 0:
            sys.exit("错误：无法读取有效的视频时长")
        extract_full_sheets(ff, video, outdir, duration)


if __name__ == "__main__":
    main()
