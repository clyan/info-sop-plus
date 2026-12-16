"""分段事实源的公共工具：路径、原子写、文件锁、校验。跨平台 Windows/macOS/Linux。

目录模型（2026-12-16 升级为「按视频项目聚合」）：
  一条视频 = 30_素材库/视频项目/<前缀><NNN>_<商品>_<链路>/ 一个自包含文件夹
    前缀 V = 大盘选品（SOP1，有大盘链接）；C = 自己下载 / 第三方（SOP2，无大盘链接）
  事实源 = <项目>/30_拆解脚本/segments.json（每视频一份）
  周表   = 50_交付/<week>/视频脚本拆解_<week>.xlsx（由全部分段汇总编译，非事实源）
  编号   = 30_素材库/.id_counter.json 持久化计数，V/C 两条序列各自递增，锁内分配不复用
"""
from __future__ import annotations

import json
import re
import os
import tempfile
import time
from pathlib import Path

# 链路排序：直播 / 小店 / CID；未知链路排最后
CHAIN_ORDER = {"直播": 0, "小店": 1, "CID": 2}
HEADER = ["视频序号", "视频链接", "脚本拆解", "序号", "时间区间", "时长(秒)", "脚本功能", "口播/字幕", "画面与剪辑", "运镜/节奏/节奏"]


# ---------- 路径：一律从脚本位置推导项目根，不写死盘符 ----------
def project_root() -> Path:
    # scripts/ -> video-script-breakdown/ -> skills/ -> 项目根
    return Path(__file__).resolve().parents[3]


def library_dir() -> Path:
    return project_root() / "30_素材库"


def video_projects_dir() -> Path:
    return library_dir() / "视频项目"


def deliver_dir(week: str) -> Path:
    return project_root() / "50_交付" / str(week)


def xlsx_path(week: str) -> Path:
    return deliver_dir(week) / f"视频脚本拆解_{week}.xlsx"


def project_dirs() -> list[Path]:
    """所有视频项目目录 V*/ + C*/（按目录名排序）。V=大盘选品，C=自下载/第三方。"""
    lib = video_projects_dir()
    if not lib.exists():
        return []
    dirs = [p for p in lib.glob("*") if p.is_dir() and re.match(r"^[VC]\d{3,}_", p.name)]
    return sorted(dirs, key=lambda p: p.name)


def project_dir_by_id(project_id: str) -> Path | None:
    """按 <前缀><NNN> 前缀定位项目目录（V 或 C）。"""
    return next((path for path in project_dirs() if path.name.split("_", 1)[0] == project_id), None)


def write_project_card(proj: Path, meta: dict, force: bool = False) -> None:
    """生成项目卡（编译产物）。

    保守行为（默认 ``force=False``）：卡片已存在则不覆盖，避免整卡重写丢失
    旧版/手工字段；只有新入库（卡不存在）时按模板写卡。``force=True`` 才按
    模板重生成，用于模板升级迁移或人工明确要求刷新。
    """
    pid = meta["project_id"]
    card = proj / "00_项目卡.md"
    if card.exists() and not force:
        return

    # 标题简称取目录名第二段（<pid>_<简称>_<链路>）；label 是长描述，不用于标题
    parts = proj.name.split("_", 2)
    short = parts[1] if len(parts) > 1 else meta.get("product", "")
    chain = meta.get("chain", "")
    stage = meta.get("stage", {})

    def check(name):
        return "x" if stage.get(name) else " "

    tags = meta.get("category_tags") or []
    channel_key = meta.get("channel_key") or "—"
    url_clean = meta.get("url_clean") or ""
    url_raw = meta.get("url") or ""
    week = meta.get("week", "")

    lines = [
        f"# {pid} · {short} · {chain}",
        "", "## 身份",
        f"- 项目ID：`{pid}`（永久固定，与排名解耦）",
        f"- 来源：{meta.get('source_sop') or ('SOP1_大盘选品' if pid.startswith('V') else 'SOP2_第三方本地')}",
    ]
    if meta.get("source_board"):
        lines.append(f"- 来源榜单：{meta['source_board']}")
    lines += [
        f"- 视频号：{meta.get('account', '—')}",
        f"- 商品：{meta.get('product') or short}",
        f"- 链路 / 排名：{chain or '—'} / 第 {meta.get('rank') or '—'} 名",
    ]
    if meta.get("score") not in ("", None):
        lines.append(f"- 综合分：{meta['score']}")
    lines.append(f"- 类目标签：{', '.join(tags) if tags else '—'}（链路标签：{channel_key}）")
    if url_clean or url_raw:
        lines.append(f"- 原始链接（去签名）：{url_clean or url_raw}")
    else:
        lines.append("- 原始链接：无（自下载裸视频）")
    if meta.get("url_hash"):
        lines.append(f"- url_hash：`{meta['url_hash']}`")
    if meta.get("content_hash"):
        lines.append(f"- content_hash：`{meta['content_hash']}`")
    if meta.get("imported_from"):
        lines.append(f"- 原文件名：{meta['imported_from']}")

    lines += [
        "", "## 阶段进度",
        f"- [{check('原片')}] 原片 `10_原片/`",
        f"- [{check('画面帧')}] 画面帧 `20_画面帧/`",
        f"- [{check('拆解脚本')}] 拆解脚本 `30_拆解脚本/segments.json`",
        f"- [{check('提示词')}] 提示词 `40_提示词/`",
        f"- [{check('生成视频')}] 生成视频 `50_生成视频/`",
        "",
    ]
    if meta.get("open_tasks"):
        lines += ["## 遗留待办", ""]
        for t in meta["open_tasks"]:
            blocker = "【阻断】" if t.get("blocking") else "【不阻断】"
            lines.append(f"- {blocker}{t.get('task', '')}（负责：{t.get('owner', '—')}）")
        lines.append("")
    week_ref = f"50_交付/{week}/视频脚本拆解_{week}.xlsx" if week else "50_交付/<week>/视频脚本拆解_<week>.xlsx"
    lines += [
        "## 产物说明",
        f"拆解脚本是事实源；周表 `{week_ref}` 由全部项目分段汇总编译。",
        "",
    ]
    card.write_text("\n".join(lines), encoding="utf-8")


# ---------- 编号分配：持久化计数 + 锁内递增，杜绝并发重复与删后复用 ----------
ID_COUNTER = ".id_counter.json"


def _read_counter() -> dict:
    """读计数文件；不存在则从现有项目目录推导，保证与历史数据兼容。"""
    p = library_dir() / ID_COUNTER
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    counter = {}
    for d in project_dirs():
        m = re.match(r"^([VC])(\d{3,})_", d.name)
        if m:
            pre, num = m.group(1), int(m.group(2))
            counter[pre] = max(counter.get(pre, 0), num)
    return counter


def next_project_id(prefix: str = "V") -> str:
    """分配下一个项目号。prefix: V=大盘选品 / C=自下载。锁内读-增-写，永不重复。"""
    prefix = "C" if str(prefix).upper().startswith("C") else "V"
    with FileLock("id"):
        counter = _read_counter()
        n = counter.get(prefix, 0) + 1
        # 若该号目录已存在（计数文件与目录不同步），继续往上找空号
        while project_dir_by_id(f"{prefix}{n:03d}") is not None:
            n += 1
        counter[prefix] = n
        atomic_write_json(library_dir() / ID_COUNTER, counter)
    return f"{prefix}{n:03d}"


# 兼容旧 import（保留名称，语义指向新位置）
def week_dir(week: str) -> Path:
    return deliver_dir(week)


def segments_dir(week: str) -> Path:
    return library_dir()


def segment_filename(chain: str, rank: int) -> str:
    return "segments.json"


def file_content_hash(path: Path, chunk: int = 1024 * 1024) -> str:
    """整文件 MD5（分块读，支持大视频）。无链接视频靠它查重，避免重复导入。"""
    import hashlib
    h = hashlib.md5()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def atomic_write_json(path: Path, obj: dict) -> None:
    """同目录临时文件 + os.replace，保证读方永远看到完整文件或旧文件，不会读到半个。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


class FileLock:
    """跨进程文件锁（O_EXCL 创建）；scope 区分不同临界区，互不阻塞。"""

    def __init__(self, scope: str = "rebuild", timeout: float = 120.0):
        self.lock_path = library_dir() / f".lock_{scope}"
        self.timeout = timeout
        self._fd = None

    def __enter__(self):
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.time() + self.timeout
        while True:
            try:
                self._fd = os.open(str(self.lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(self._fd, str(os.getpid()).encode())
                return self
            except FileExistsError:
                if time.time() >= deadline:
                    raise TimeoutError(f"等待重建锁超时：{self.lock_path}（可能有会话卡死，确认后手动删除该锁文件）")
                time.sleep(0.5)

    def __exit__(self, exc_type, exc, tb):
        if self._fd is not None:
            os.close(self._fd)
            try:
                self.lock_path.unlink()
            except FileNotFoundError:
                pass


def validate_segment(obj: dict) -> list[str]:
    """校验单条分段文件，返回错误列表（空=通过）。"""
    errs = []
    for k in ("week", "chain", "rank", "label", "url", "segments"):
        if k not in obj:
            errs.append(f"缺字段 {k}")
    if errs:
        return errs
    if obj["chain"] not in CHAIN_ORDER:
        errs.append(f"未知链路 {obj['chain']}（应为 直播/小店/CID）")
    if not isinstance(obj["rank"], int) or obj["rank"] < 1:
        errs.append(f"rank 非法：{obj['rank']}")
    segs = obj["segments"]
    if not isinstance(segs, list) or not segs:
        errs.append("segments 为空")
        return errs
    prev_end = 0
    total = 0
    for i, s in enumerate(segs):
        for k in ("t", "d", "fn", "say", "pic", "cam"):
            if k not in s:
                errs.append(f"第{i+1}段缺 {k}")
        d = s.get("d")
        if not isinstance(d, int) or d <= 0:
            errs.append(f"第{i+1}段时长非法：{d}")
            continue
        total += d
        # 时间区间连续性：解析 mm:ss-mm:ss
        t = s.get("t", "")
        try:
            a, b = t.split("-")
            start = int(a.split(":")[0]) * 60 + int(a.split(":")[1])
            end = int(b.split(":")[0]) * 60 + int(b.split(":")[1])
            if start != prev_end:
                errs.append(f"第{i+1}段时间不连续：起点{start}≠上段终点{prev_end}（{t}）")
            prev_end = end
        except Exception:
            errs.append(f"第{i+1}段时间格式错误：{t}")
    obj["duration"] = total
    return errs


def load_all_segments(week: str) -> list[dict]:
    """扫描所有视频项目的 segments.json，按 week 过滤，再按链路+rank 排序。"""
    items = []
    for d in project_dirs():
        sp = d / "30_拆解脚本" / "segments.json"
        if not sp.exists():
            continue
        try:
            obj = json.loads(sp.read_text(encoding="utf-8"))
        except Exception:
            continue
        if str(obj.get("week")) != str(week):
            continue
        obj.setdefault("project_id", d.name.split("_", 1)[0])
        obj["_dir"] = d
        items.append(obj)
    items.sort(key=lambda o: (CHAIN_ORDER.get(o["chain"], 99), o["rank"]))
    return items
