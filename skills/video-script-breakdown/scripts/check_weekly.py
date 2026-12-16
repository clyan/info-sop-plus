"""只读校验周表，输出简短摘要（不把全表内容塞进上下文）。

用法：
  python check_weekly.py <week>           # 直解 xlsx XML 校验结构
  python check_weekly.py <week> --segments  # 仅校验分段事实源之间的连续性
"""
from __future__ import annotations

import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from segment_lib import HEADER, load_all_segments, xlsx_path  # noqa: E402

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
T = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t"
RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def check_segments(week: str):
    segs = load_all_segments(week)
    print(f"分段事实源: {len(segs)} 条")
    for s in segs:
        print(f"  {s['chain']}_rank{s['rank']:02d}: {len(s['segments'])}段 / {s.get('duration','?')}s / {s['label'][:32]}")
    urls = [s["url"] for s in segs]
    print(f"  链接唯一: {len(urls) == len(set(urls))}")
    return segs


def check_xlsx(week: str, *, path: Path | None = None, expected_segments: list[dict] | None = None):
    p = path or xlsx_path(week)
    if not p.exists():
        print(f"XLSX 不存在: {p}")
        sys.exit(1)
    with zipfile.ZipFile(p) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
                shared.append("".join(t.text or "" for t in si.iter(T)))
        s = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        rows = s.findall(".//m:sheetData/m:row", NS)
        data = {}
        for row in rows:
            for c in row.findall("m:c", NS):
                v = c.find("m:v", NS)
                data[c.get("r")] = shared[int(v.text)] if c.get("t") == "s" and v is not None else (v.text if v is not None else "")
        merges = [m.get("ref") for m in s.findall("m:mergeCells/m:mergeCell", NS)]
        rels = {}
        rp = "xl/worksheets/_rels/sheet1.xml.rels"
        if rp in z.namelist():
            rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read(rp))}
        links = {}
        for h in s.findall(".//m:hyperlink", NS):
            rid = h.get(RNS + "id")
            links[h.get("ref")] = rels.get(rid, "") if rid else h.get("location", "")

    last = len(rows)
    errs = []
    header = [data.get(c + "1", "") for c in "ABCDEFGHIJ"]
    if header != HEADER:
        errs.append(f"表头不符: {header}")
    seq = [int(float(data.get("D" + str(r), 0) or 0)) for r in range(2, last + 1)]
    if seq != list(range(1, len(seq) + 1)):
        errs.append("段落序号非 1..N 连续")
    # 锚点：A 列非空处即视频组首行
    anchors = [r for r in range(2, last + 1) if data.get("A" + str(r), "") != ""]
    grp_vals = [data.get("A" + str(r)) for r in anchors]
    if grp_vals != [str(i) for i in range(1, len(anchors) + 1)]:
        errs.append(f"视频序号非 1..N: {grp_vals}")
    # 合并区：每组 A/B/C 各一
    exp = []
    for i, a in enumerate(anchors):
        b = anchors[i + 1] - 1 if i + 1 < len(anchors) else last
        if a < b:
            exp += [f"A{a}:A{b}", f"B{a}:B{b}", f"C{a}:C{b}"]
    if set(merges) != set(exp) or len(merges) != len(exp):
        errs.append(f"合并区不符: 实际{len(merges)}个/期望{len(exp)}个")
    # 有来源链接的视频保留超链接，本地视频允许留空。
    for a in anchors:
        if data.get(f"B{a}") and f"B{a}" not in links:
            errs.append(f"行{a} B列缺超链接")
    total = sum(int(float(data.get("F" + str(r), 0) or 0)) for r in range(2, last + 1))
    if expected_segments is not None:
        expected_rows = sum(len(video["segments"]) for video in expected_segments)
        expected_total = sum(segment["d"] for video in expected_segments for segment in video["segments"])
        if (len(anchors), last - 1, total) != (len(expected_segments), expected_rows, expected_total):
            errs.append("视频数、段数或总时长与分段 JSON 不符")
    print(f"XLSX: {p.name}  数据行={last-1}  视频组={len(anchors)}  时长合计={total}s")
    if errs:
        print("校验失败:")
        for e in errs:
            print("  -", e)
        sys.exit(1)
    print("校验通过: 表头/序号/视频序号/合并区/超链接/时长 全部一致")


def main():
    if len(sys.argv) < 2:
        print("用法: python check_weekly.py <week> [--segments]")
        sys.exit(2)
    week = sys.argv[1]
    if "--segments" in sys.argv:
        check_segments(week)
    else:
        check_xlsx(week)


if __name__ == "__main__":
    main()
