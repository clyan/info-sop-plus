"""从分段事实源重建整张周表（xlsx 降级为可随时重生的编译产物）。

用法：
  python rebuild_weekly.py <week>            # 如 20261214
  python rebuild_weekly.py <week> --out <xlsx路径>

流程：拿文件锁 → 读全部 segment JSON 按链路+rank 排序 → 全局重排序号/视频序号
→ 生成临时 spec.mjs → 调用 buildxlsx 引擎 → 原子替换正式 xlsx → 释放锁。
任何 agent 都可随时调用；锁保证同一时刻只有一个重建，且每次都基于全量分段，
因此不存在"旧快照覆盖新数据"的问题。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_weekly import check_xlsx  # noqa: E402
from segment_lib import HEADER, FileLock, load_all_segments, xlsx_path  # noqa: E402


def find_engine() -> Path:
    env = os.environ.get("BUILDXLSX_ENGINE")
    if env and Path(env).exists():
        return Path(env)
    base = Path.home() / ".workbuddy" / "plugins" / "cache" / "workbuddy-builtin" / "workbuddy-sheetagent"
    hits = list(base.rglob("buildxlsx.mjs")) if base.exists() else []
    if not hits:
        raise FileNotFoundError("未找到 buildxlsx.mjs，请用环境变量 BUILDXLSX_ENGINE 指定")
    return hits[0]


def add_source_links(workbook: Path, groups: list[dict]) -> None:
    """把来源地址写成 Excel 原生单元格链接。"""
    links = [(f"B{group['start_row']}", group["url"]) for group in groups if group["url"]]
    if not links:
        return
    main_ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    link_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    rel_ns = "http://schemas.openxmlformats.org/package/2006/relationships"
    sheet_name = "xl/worksheets/sheet1.xml"
    rel_name = "xl/worksheets/_rels/sheet1.xml.rels"
    output = workbook.with_name("linked.xlsx")
    with zipfile.ZipFile(workbook) as source:
        sheet = ET.fromstring(source.read(sheet_name))
        relationships = (ET.fromstring(source.read(rel_name)) if rel_name in source.namelist()
                         else ET.Element(f"{{{rel_ns}}}Relationships"))
        container = ET.Element(f"{{{main_ns}}}hyperlinks")
        # OOXML 规定 hyperlinks 在 mergeCells 后、页面设置前。
        following = {"printOptions", "pageMargins", "pageSetup", "headerFooter", "drawing", "extLst"}
        index = next((i for i, child in enumerate(sheet) if child.tag.split("}")[-1] in following), len(sheet))
        sheet.insert(index, container)
        for cell, url in links:
            link_id = f"sourceLink{cell}"
            ET.SubElement(container, f"{{{main_ns}}}hyperlink", {"ref": cell, f"{{{link_ns}}}id": link_id})
            ET.SubElement(relationships, f"{{{rel_ns}}}Relationship", {
                "Id": link_id, "Type": f"{link_ns}/hyperlink", "Target": url, "TargetMode": "External",
            })
        with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as target:
            for name in source.namelist():
                if name not in (sheet_name, rel_name):
                    target.writestr(name, source.read(name))
            target.writestr(sheet_name, ET.tostring(sheet, encoding="utf-8"))
            target.writestr(rel_name, ET.tostring(relationships, encoding="utf-8"))
    os.replace(output, workbook)


SPEC = r'''// 由 rebuild_weekly.py 生成，勿手改
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
const here = dirname(fileURLToPath(import.meta.url));
const data = JSON.parse(readFileSync(join(here, '__DATA__'), 'utf8'));
const header = data.header;
const rows = [header.map(h => ({ v: h, style: 'th' }))];
const merges = [];
data.groups.forEach((g, gi) => {
  g.rows.forEach((r, i) => {
    rows.push([
      i === 0 ? { v: gi + 1, style: 'grp' } : null,
      i === 0 ? { v: g.url, ...(g.url ? { link: g.url } : {}), style: 'meta' } : null,
      i === 0 ? { v: g.label, style: 'meta' } : null,
      { v: r['序号'], style: 'num' },
      { v: r['时间区间'], style: 'td' },
      { v: r['时长(秒)'], style: 'num' },
      { v: r['脚本功能'], style: 'fn' },
      { v: r['口播/字幕'], style: 'td' },
      { v: r['画面与剪辑'], style: 'td' },
      { v: r['运镜/节奏/节奏'], style: 'td' },
    ]);
  });
  if (g.start_row < g.end_row) {
    merges.push(`A${g.start_row}:A${g.end_row}`, `B${g.start_row}:B${g.end_row}`, `C${g.start_row}:C${g.end_row}`);
  }
});
export default {
  sheets: [{
    name: '脚本拆解', rows,
    styles: {
      th:   { bold: true, fill: '#F2F2F2', color: '#1A1A1A', align: 'center', valign: 'center', wrap: true, border: 'thin', size: 11 },
      grp:  { bold: true, align: 'center', valign: 'center', border: 'thin', size: 12 },
      td:   { align: 'left', valign: 'top', wrap: true, border: 'thin', size: 10 },
      num:  { align: 'center', valign: 'center', border: 'thin', size: 10 },
      fn:   { align: 'center', valign: 'center', wrap: true, bold: true, fill: '#E2EFDA', border: 'thin', size: 10 },
      meta: { align: 'left', valign: 'center', wrap: true, border: 'thin', size: 9, color: '#595959' },
    },
    merges, freeze: { rows: 1, cols: 1 },
    columns: { A: 10, B: 30, C: 26, D: 6, E: 14, F: 11, G: 18, H: 58, I: 38, J: 38 },
  }],
};
'''


def main():
    parser = argparse.ArgumentParser(description="从分段 JSON 重建并校验指定周的交付 Excel")
    parser.add_argument("week", help="周一日期，YYYYMMDD 或 YYYY-MM-DD")
    parser.add_argument("--out", type=Path, help="指定输出路径")
    args = parser.parse_args()
    try:
        pattern = "%Y-%m-%d" if "-" in args.week else "%Y%m%d"
        monday = datetime.strptime(args.week, pattern).date()
    except ValueError:
        parser.error("日期格式应为 YYYYMMDD 或 YYYY-MM-DD")
    if monday.weekday() != 0:
        parser.error("请使用要交付那一周的周一日期")
    week = monday.strftime("%Y%m%d")

    with FileLock("rebuild"):
        segs = load_all_segments(week)
        if not segs:
            print(f"未找到 {week} 周的已拆解视频")
            sys.exit(1)

        # 按全量分段生成数据：视频序号/段落序号全局重排
        groups = []
        seq = 1
        row = 2
        for s in segs:
            n = len(s["segments"])
            rows = []
            for seg in s["segments"]:
                rows.append({
                    "序号": seq, "时间区间": seg["t"], "时长(秒)": seg["d"],
                    "脚本功能": seg["fn"], "口播/字幕": seg["say"],
                    "画面与剪辑": seg["pic"], "运镜/节奏/节奏": seg["cam"],
                })
                seq += 1
            groups.append({
                "url": s["url"], "label": s["label"],
                "start_row": row, "end_row": row + n - 1,
                "chain": s["chain"], "rank": s["rank"], "rows": rows,
            })
            row += n

        build_data = {"header": HEADER, "groups": groups}
        target = (args.out or xlsx_path(week)).resolve()
        target.parent.mkdir(parents=True, exist_ok=True)

        # 临时目录里生成 spec + data，引擎在那里完成 building→rename（避开正式路径占用）
        with tempfile.TemporaryDirectory(prefix=".rebuild_", dir=target.parent) as td:
            tmpdir = Path(td)
            datafile = "data.json"
            (tmpdir / datafile).write_text(json.dumps(build_data, ensure_ascii=False), encoding="utf-8")
            spec = tmpdir / "spec.mjs"
            spec.write_text(SPEC.replace("__DATA__", datafile), encoding="utf-8")
            staged = tmpdir / "staged.xlsx"
            builder = Path(__file__).with_name("weekly_workbook.mjs")
            if os.environ.get("BUILDXLSX_ENGINE"):
                proc = None
            else:
                proc = subprocess.run(["node", str(builder), str(spec), str(staged)],
                                      capture_output=True, text=True)
            if proc is None or proc.returncode == 3:
                proc = subprocess.run(["node", str(find_engine()), str(spec), str(staged)],
                                      capture_output=True, text=True)
            elif proc.returncode == 0:
                add_source_links(staged, groups)
            # 引擎在 Windows 上最后一步 rename 常报 EBUSY，但 .building-*.xlsx 已完整生成。
            # 接管 building 文件作为产物；只有两者都不存在才算真失败。
            product = staged if staged.exists() else None
            if product is None:
                buildings = sorted(tmpdir.glob("staged.xlsx.building-*.xlsx"))
                if buildings:
                    product = buildings[-1]
            if product is None:
                print("引擎构建失败：")
                print(proc.stderr[-2000:])
                sys.exit(1)

            # 先校验生成文件，再在同一文件系统原子发布。
            check_xlsx(week, path=product, expected_segments=segs)
            os.replace(product, target)

        total_dur = sum(s.get("duration", 0) for s in segs)
        print(f"重建完成: {target}")
        print(f"  视频={len(segs)} 段数={seq-1} 总时长={total_dur}s")
        for g in groups:
            print(f"  视频序号{g['chain']}_rank{g['rank']:02d}: 行{g['start_row']}-{g['end_row']}")


if __name__ == "__main__":
    main()
