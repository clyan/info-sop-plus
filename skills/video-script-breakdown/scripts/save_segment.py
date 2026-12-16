"""保存/更新单条视频的分段事实源（并发安全：只写自己的文件，原子替换）。

用法：
  python save_segment.py <segment.json 路径>

segment JSON 结构见 assets/SEGMENT_FORMAT.md。写入前校验，通过后落到
30_素材库/视频项目/<project_id>_<商品>_<链路>/30_拆解脚本/segments.json，并提示重建周表。

project_id 定位优先级：
  1. seg.json 里的 project_id（推荐，如 V008）
  2. 按 url_hash 反查已有项目 meta.json（大盘链接重复时归到同一项目）
  3. 都没有 → 自动分配下一个 V<NNN> 号并建项目骨架（裸视频 SOP2 也能用）
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from segment_lib import (  # noqa: E402
    atomic_write_json, project_dir_by_id, video_projects_dir, write_project_card,
    next_project_id, project_dirs, validate_segment,
)


def url_hash(url: str) -> str:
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


def safe_name(s: str, maxlen: int = 12) -> str:
    import re
    s = re.sub(r'[\\/:*?"<>|\r\n\t]', "", s or "").strip()
    s = re.sub(r"\s+", "", s)
    return (s[:maxlen] or "未命名")


def short_name(label: str) -> str:
    s = label or ""
    if "三个魔发匠" in s:
        return "三个魔发匠防脱"
    if "二硫化硒" in s:
        return "科芮二硫化硒"
    if "牙膏" in s:
        return "于震修护牙膏"
    return safe_name(s.split("·")[0], 12)


def find_by_urlhash(uh: str) -> Path | None:
    for d in project_dirs():
        mp = d / "meta.json"
        if not mp.exists():
            continue
        try:
            m = json.loads(mp.read_text(encoding="utf-8"))
        except Exception:
            continue
        if m.get("url_hash") == uh:
            return d
    return None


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
    url = obj.get("url", "")
    uh = obj.get("url_hash") or url_hash(url)

    # 定位项目
    pid = obj.get("project_id")
    proj = project_dir_by_id(pid) if pid else None
    if proj is None:
        proj = find_by_urlhash(uh)
    if proj is None:
        # 自动建项目：有大盘 http 链接 → V；自下载/第三方裸视频 → C
        prefix = "V" if url.lower().startswith("http") else "C"
        pid = next_project_id(prefix)
        chain = obj.get("chain", "直播")
        dname = f"{pid}_{short_name(obj.get('label',''))}_{chain}"
        proj = video_projects_dir() / dname
        for sub in ("10_原片", "20_画面帧", "30_拆解脚本", "40_提示词", "50_生成视频"):
            (proj / sub).mkdir(parents=True, exist_ok=True)
        meta = {
            "project_id": pid, "week": week, "chain": chain, "rank": obj.get("rank"),
            "score": obj.get("score"), "label": obj.get("label", ""),
            "url": url, "url_clean": clean_url(url), "url_hash": uh,
            "source_sop": "SOP2_第三方本地" if not url.startswith("http") else "SOP1_大盘选品",
            "stage": {"原片": False, "画面帧": False, "拆解脚本": True, "提示词": False, "生成视频": False},
        }
        atomic_write_json(proj / "meta.json", meta)
        print(f"新建项目: {proj}")

    pid = proj.name.split("_", 1)[0]
    obj["project_id"] = pid
    obj["url_hash"] = uh
    dst = proj / "30_拆解脚本" / "segments.json"
    existed = dst.exists()
    atomic_write_json(dst, obj)
    meta_path = proj / "meta.json"
    if meta_path.is_file() and not (proj / "00_项目卡.md").exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta.setdefault("project_id", pid)
        meta.setdefault("stage", {})["拆解脚本"] = True
        write_project_card(proj, meta)

    action = "更新" if existed else "新增"
    print(f"{action}分段: {dst}")
    print(f"  项目={pid} 链路={obj['chain']} 排名={obj['rank']} 段数={len(obj['segments'])} 时长={obj['duration']}s")
    print(f"提示: 运行 python rebuild_weekly.py {week} 生成/刷新周表（如并发，锁会自动串行化）。")


if __name__ == "__main__":
    main()
