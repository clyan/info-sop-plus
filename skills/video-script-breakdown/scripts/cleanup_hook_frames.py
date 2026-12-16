#!/usr/bin/env python3
"""收尾清理钩子逐帧原图（跨平台）——只删未被 spec / 提示词引用的 h_*.png。

背景：`hook_frames/h_*.png` 是钩子段抽出来的逐帧全集；定稿后只有 spec
`source_frame_ref` 点名的少数几张作为首帧重绘垫图保留，其余挑选过程中的
中间帧不再被任何产物引用，可在收尾阶段清掉省空间。

保留：点名源帧、`hook_grid*.png` 联系表、`hook_firstframe*.png`、
`hook_firstframe_clean_S*.jpg`、spec / prompt / 衔接单。

默认 dry-run：只列出待删项与体积，不删除。加 --apply 才真正删。
安全闸：spec 未点名任何帧时跳过该项目，避免 spec 缺失误删全集。

用法：
    python cleanup_hook_frames.py                # 全部项目 dry-run
    python cleanup_hook_frames.py --project-id V008
    python cleanup_hook_frames.py --apply       # 真正删除
"""
import argparse
import json
import re
import sys
from pathlib import Path

from segment_lib import project_dirs

FRAME_RE = re.compile(r"h_\d+\.png")


def referenced_frames(spec_path: Path, prompt_path: Path) -> set[str]:
    """从 spec JSON 与 prompt.md 文本收集被引用的逐帧文件名。"""
    refs: set[str] = set()
    if spec_path.is_file():
        try:
            spec = json.loads(spec_path.read_text(encoding="utf-8"))

            def walk(o):
                if isinstance(o, dict):
                    for v in o.values():
                        walk(v)
                elif isinstance(o, list):
                    for v in o:
                        walk(v)
                elif isinstance(o, str):
                    refs.update(FRAME_RE.findall(o))

            walk(spec)
        except Exception:
            pass
    if prompt_path.is_file():
        refs.update(FRAME_RE.findall(prompt_path.read_text(encoding="utf-8")))
    return refs


def collect_targets(proj: Path):
    """返回 (保留集, 待删列表, 目录)；spec 未点名任何帧时待删为 None（跳过）。"""
    hint_dir = proj / "40_提示词"
    frames_dir = hint_dir / "hook_frames"
    if not frames_dir.is_dir():
        return None
    spec_path = hint_dir / "hook_spec.json"
    prompt_path = hint_dir / "hook_prompt.md"
    refs = referenced_frames(spec_path, prompt_path)

    existing = sorted(frames_dir.glob("h_*.png"))
    existing_names = {f.name for f in existing}
    keep = existing_names & refs
    unreferenced = sorted(existing_names - refs)

    # 安全闸：spec 与 prompt 都没点名任何帧，不自动删，交人工确认
    if not refs:
        return keep, None, frames_dir
    return keep, [frames_dir / n for n in unreferenced], frames_dir


def main() -> None:
    ap = argparse.ArgumentParser(description="清理未被引用的钩子逐帧原图（默认 dry-run）")
    ap.add_argument("--project-id", default="", help="只处理指定项目编号（如 V008）；不传则遍历全部")
    ap.add_argument("--apply", action="store_true", help="真正删除；不加则只报告")
    args = ap.parse_args()

    targets = []
    skipped = []
    total_mb = 0.0

    for proj in project_dirs():
        pid = proj.name.split("_", 1)[0]
        if args.project_id and pid != args.project_id:
            continue
        result = collect_targets(proj)
        if result is None:
            continue
        keep, to_delete, frames_dir = result
        if to_delete is None:
            skipped.append((pid, proj.name, len(list(frames_dir.glob("h_*.png")))))
            continue
        if not to_delete:
            continue
        mb = sum(f.stat().st_size for f in to_delete) / 1024 / 1024
        total_mb += mb
        targets.append((pid, proj.name, keep, to_delete, mb))

    mode = "实际删除" if args.apply else "DRY-RUN（不删除）"
    print(f"==> {mode}：{len(targets)} 个项目，待删 {sum(len(t[3]) for t in targets)} 张，合计 {total_mb:.1f} MB\n")

    for pid, dname, keep, to_delete, mb in targets:
        print(f"[{ '删除' if args.apply else '待删' }] {pid}  留 {len(keep)} 张 / 删 {len(to_delete)} 张  {mb:.1f}MB  {dname}")
        for f in to_delete:
            print(f"      - {f.name}")

    for pid, dname, n in skipped:
        print(f"[跳过] {pid}  spec 未点名任何帧（现存 {n} 张），交人工确认后再清  {dname}")

    if args.apply and targets:
        for _, _, _, to_delete, _ in targets:
            for f in to_delete:
                f.unlink()
        print(f"\n已清理 {sum(len(t[3]) for t in targets)} 张未引用逐帧，释放 {total_mb:.1f} MB")
    elif not targets:
        print("没有可清理的未引用逐帧。")
    else:
        print("\n确认无误后加 --apply 真正删除。")


if __name__ == "__main__":
    main()
