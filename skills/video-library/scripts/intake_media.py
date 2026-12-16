#!/usr/bin/env python3
"""收件箱导入（跨平台）——用户把下载的视频丢进固定收件箱，脚本扫描并自动归档到素材库。

两段式流程，AI 只引导用户补最少信息，用户不碰命令、不建目录、不定编号：

  python intake_media.py scan               # ① 扫描收件箱 → 写待补信息清单 .work/intake/pending.json
  AI 读清单，只问用户缺失字段（商品/链路/视频号）→ 填入 pending.json 的 answers
  python intake_media.py commit              # ② 读清单 → 自动编号+建目录+移动原片+写 meta/项目卡+刷新索引

收件箱默认：30_素材库/_收件箱/  （也扫 10_输入/待归档视频/；可用 --inbox 指定）
编号：有大盘链接→V，自下载→C；由计数器在锁内分配，永不重复/复用。
查重：按整文件 MD5（content_hash）比对已有项目，重复文件不重复导入、只报告。

依赖：Python 3 标准库。根目录从脚本位置推导，不写死盘符。
"""
from __future__ import annotations

import sys
import re
import json
import shutil
import argparse
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))
from segment_lib import (  # noqa: E402
    library_dir, project_root, project_dirs, file_content_hash,
    atomic_write_json, next_project_id,
)

VIDEO_EXT = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm", ".flv"}
DEFAULT_INBOXES = ["30_素材库/_收件箱", "10_输入/待归档视频"]
WORK = project_root() / ".work" / "intake"
PENDING = WORK / "pending.json"

# 文件名能解析出的链路关键词
CHAIN_HINTS = {"直播": "直播", "小店": "小店", "cid": "CID", "商品卡": "CID"}


def default_inboxes() -> list[Path]:
    return [project_root() / p for p in DEFAULT_INBOXES]


def guess_fields(name: str) -> dict:
    """从文件名尽力猜商品/链路，猜不出留空让 AI 问用户。"""
    stem = Path(name).stem
    chain = ""
    for kw, val in CHAIN_HINTS.items():
        if kw.lower() in stem.lower():
            chain = val
            break
    product = ""
    if "三个魔发匠" in stem or "防脱" in stem:
        product = "三个魔发匠防脱洗发水"
    elif "二硫化硒" in stem:
        product = "科芮二硫化硒洗发水"
    elif "牙膏" in stem:
        product = "修护牙膏"
    return {"product": product, "chain": chain, "account": ""}


def existing_hashes() -> dict[str, str]:
    """已有项目 content_hash → project_id。"""
    out = {}
    for d in project_dirs():
        mp = d / "meta.json"
        if not mp.exists():
            continue
        try:
            m = json.loads(mp.read_text(encoding="utf-8"))
        except Exception:
            continue
        h = m.get("content_hash")
        if h:
            out[h] = m.get("project_id", d.name[:4])
    return out


def cmd_scan(args):
    inboxes = [Path(args.inbox)] if args.inbox else default_inboxes()
    files = []
    for box in inboxes:
        if not box.is_dir():
            continue
        for p in sorted(box.rglob("*")):
            if p.is_file() and p.suffix.lower() in VIDEO_EXT:
                files.append(p)

    # 复用上次结果里的 hash（同一文件未变则不重算）
    prev = {}
    if PENDING.exists():
        try:
            old = json.loads(PENDING.read_text(encoding="utf-8"))
            for it in old.get("items", []):
                prev[it["path"]] = it
        except Exception:
            pass

    known = existing_hashes()
    items = []
    seen_in_scan: dict[str, str] = {}
    for p in files:
        key = str(p.resolve())
        old = prev.get(key, {})
        stable = old.get("size_mb") == round(p.stat().st_size / 1024 / 1024, 2)
        h = old.get("content_hash") if stable and old.get("content_hash") else file_content_hash(p)
        guess = guess_fields(p.name)
        dup = known.get(h) or seen_in_scan.get(h)
        seen_in_scan[h] = dup or p.stem[:12]
        answers = old.get("answers") or {"product": "", "chain": "", "account": "", "prefix": "", "url": ""}
        # 上次猜的若用户已确认进 answers，保留；否则用本次猜测填充空值
        for k in ("product", "chain", "account"):
            if not answers.get(k):
                answers[k] = guess[k]
        items.append({
            "file": p.name, "path": key,
            "size_mb": round(p.stat().st_size / 1024 / 1024, 2),
            "content_hash": h,
            "duplicate_of": dup,
            "status": "duplicate" if dup else "pending",
            "answers": answers,
        })

    WORK.mkdir(parents=True, exist_ok=True)
    payload = {
        "scanned_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "inboxes": [str(x) for x in inboxes if x.is_dir()],
        "items": items,
    }
    atomic_write_json(PENDING, payload)

    print(f"扫描完成：{len(items)} 个视频 → {PENDING}")
    if not items:
        print("收件箱为空。把下载的视频放进 30_素材库/_收件箱/ 再扫。")
        return
    for i, it in enumerate(items, 1):
        tag = f"重复(已归档为 {it['duplicate_of']})" if it["duplicate_of"] else "待归档"
        print(f"  [{i}] {tag}  {it['file']}  {it['size_mb']}MB")
        if it["duplicate_of"]:
            continue
        a = it["answers"]
        missing = [k for k in ("product", "chain", "account") if not a.get(k)]
        print(f"      已猜: 商品={a.get('product') or '—'} 链路={a.get('chain') or '—'}"
              f" 视频号={a.get('account') or '—'}")
        if missing:
            print(f"      需补: {', '.join(missing)}（填进 {PENDING} 的 answers）")
    print("\n下一步：AI 只问上面「需补」的字段，填好 answers 后跑：python intake_media.py commit")


def safe_name(s: str, maxlen: int = 12) -> str:
    s = re.sub(r'[\\/:*?"<>|\r\n\t]', "", s or "").strip()
    s = re.sub(r"\s+", "", s)
    return s[:maxlen] or "未命名"


def short_name(s: str) -> str:
    if "三个魔发匠" in s or "防脱" in s:
        return "三个魔发匠防脱"
    if "二硫化硒" in s:
        return "科芮二硫化硒"
    if "牙膏" in s:
        return "修护牙膏"
    return safe_name(s.split("·")[0] if "·" in s else s)


def write_project_card(proj: Path, meta: dict) -> None:
    pid = meta["project_id"]
    lines = [
        f"# {pid} · {meta.get('product', '')} · {meta.get('chain', '')}",
        "", "## 身份",
        f"- 项目ID：`{pid}`（永久固定，与排名解耦）",
        f"- 来源：{meta.get('source_sop', 'SOP2_第三方本地')}",
        f"- 视频号：{meta.get('account', '—')}",
        f"- 商品：{meta.get('product', '—')}",
        f"- 链路 / 排名：{meta.get('chain', '—')} / 第 {meta.get('rank') or '—'} 名",
        f"- 原始链接：{meta.get('url') or '无（自下载裸视频）'}",
        f"- content_hash：`{meta.get('content_hash', '')}`",
        f"- 原文件名：{meta.get('imported_from', '')}",
        "", "## 阶段进度",
        "- [x] 原片 `10_原片/`",
        "- [ ] 画面帧 `20_画面帧/`",
        "- [ ] 拆解脚本 `30_拆解脚本/segments.json`",
        "- [ ] 提示词 `40_提示词/`",
        "- [ ] 生成视频 `50_生成视频/`",
        "",
    ]
    (proj / "00_项目卡.md").write_text("\n".join(lines), encoding="utf-8")


def cmd_commit(args):
    if not PENDING.exists():
        print(f"错误：找不到待归档清单 {PENDING}，请先跑 scan", file=sys.stderr)
        sys.exit(2)
    payload = json.loads(PENDING.read_text(encoding="utf-8"))

    # 先查完整性，缺字段的直接报告，不写半截
    todo = [it for it in payload["items"] if it.get("status") == "pending"]
    if not todo:
        print("没有待归档项（都已归档或都是重复）。")
        return
    incomplete = []
    for it in todo:
        a = it.get("answers", {})
        miss = [k for k in ("product", "chain") if not a.get(k)]
        if miss:
            incomplete.append((it["file"], miss))
    if incomplete:
        print("以下视频缺必填信息（商品/链路），先补齐 answers 再 commit：", file=sys.stderr)
        for f, m in incomplete:
            print(f"  - {f}: 缺 {', '.join(m)}", file=sys.stderr)
        sys.exit(1)

    with __import__("segment_lib").FileLock("intake"):
        known = existing_hashes()
        for it in todo:
            h = it["content_hash"]
            if h in known:
                it["status"] = "duplicate"
                it["duplicate_of"] = known[h]
                print(f"跳过重复: {it['file']} → 已归档为 {known[h]}")
                continue

            a = it["answers"]
            url = (a.get("url") or "").strip()
            prefix = (a.get("prefix") or ("V" if url.lower().startswith("http") else "C")).upper()
            pid = next_project_id(prefix)
            chain = a["chain"]
            dname = f"{pid}_{short_name(a['product'])}_{chain}"
            proj = library_dir() / dname
            for sub in ("10_原片", "20_画面帧", "30_拆解脚本", "40_提示词", "50_生成视频"):
                (proj / sub).mkdir(parents=True, exist_ok=True)

            src = Path(it["path"])
            dst = proj / "10_原片" / "video.mp4"
            if src.exists():
                shutil.move(str(src), str(dst))
            # 同目录抽帧表一并带走
            frames = []
            for f in sorted(src.parent.glob("sheet_*.png")):
                target = proj / "20_画面帧" / f.name
                if not target.exists():
                    shutil.copy2(str(f), str(target))
                frames.append(f.name)

            from urllib.parse import urlsplit
            def clean(u):
                return urlsplit(u)._replace(query="", fragment="").geturl() if u else ""
            import hashlib
            uh = hashlib.md5(clean(url).encode("utf-8")).hexdigest()[:8] if url else ""

            meta = {
                "project_id": pid,
                "date": datetime.now().strftime("%Y-%m-%d"),
                "source_sop": "SOP1_大盘选品" if url.lower().startswith("http") else "SOP2_第三方本地",
                "chain": chain, "rank": a.get("rank", ""), "score": a.get("score", ""),
                "account": a.get("account", ""), "product": a["product"],
                "url": url, "url_clean": clean(url), "url_hash": uh,
                "content_hash": h, "imported_from": it["file"],
                "video": "10_原片/video.mp4", "frames": frames,
                "stage": {"原片": True, "画面帧": bool(frames), "拆解脚本": False, "提示词": False, "生成视频": False},
                "registered_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            atomic_write_json(proj / "meta.json", meta)
            write_project_card(proj, meta)
            it["status"] = "done"
            it["project_id"] = pid
            it["project_dir"] = proj.name
            known[h] = pid
            print(f"已归档: {it['file']} → {proj}（{pid}）")

    atomic_write_json(PENDING, payload)

    # 刷新索引（复用登记脚本的索引构建）
    try:
        from register_media import rebuild_index
        idx, n = rebuild_index()
        print(f"索引已刷新: {idx}（{n} 条）")
    except Exception as e:
        print(f"警告：索引刷新失败（{e}），可手动跑 register_media.py --rebuild-index")

    done = [it for it in payload["items"] if it["status"] == "done"]
    print(f"\n完成 {len(done)} 条。下一步：对每条走拆解 SOP（转写→抽帧→分段→重建周表）。")


def main():
    ap = argparse.ArgumentParser(description="收件箱导入：扫描下载视频→补信息→自动归档到素材库")
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("scan", help="扫描收件箱，生成待补信息清单")
    s.add_argument("--inbox", help="自定义收件箱目录（默认扫两个内置位置）")
    s.set_defaults(func=cmd_scan)
    c = sub.add_parser("commit", help="按填好 answers 的清单自动归档")
    c.set_defaults(func=cmd_commit)
    args = ap.parse_args()
    if not getattr(args, "cmd", None):
        ap.print_help()
        return
    args.func(args)


if __name__ == "__main__":
    main()
