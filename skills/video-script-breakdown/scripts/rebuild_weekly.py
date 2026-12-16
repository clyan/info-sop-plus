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

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from segment_lib import (  # noqa: E402
    CHAIN_ORDER, HEADER, FileLock, load_all_segments, week_dir, xlsx_path,
)


def find_engine() -> Path:
    env = os.environ.get("BUILDXLSX_ENGINE")
    if env and Path(env).exists():
        return Path(env)
    base = Path.home() / ".workbuddy" / "plugins" / "cache" / "workbuddy-builtin" / "workbuddy-sheetagent"
    hits = list(base.rglob("buildxlsx.mjs")) if base.exists() else []
    if not hits:
        raise FileNotFoundError("未找到 buildxlsx.mjs，请用环境变量 BUILDXLSX_ENGINE 指定")
    return hits[0]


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
      i === 0 ? { v: g.url, link: g.url, style: 'meta' } : null,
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
  merges.push(`A${g.start_row}:A${g.end_row}`, `B${g.start_row}:B${g.end_row}`, `C${g.start_row}:C${g.end_row}`);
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
    if len(sys.argv) < 2:
        print("用法: python rebuild_weekly.py <week> [--out <xlsx路径>]")
        sys.exit(2)
    week = sys.argv[1]
    out = None
    if "--out" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--out") + 1])

    with FileLock("rebuild"):
        segs = load_all_segments(week)
        if not segs:
            print(f"无分段文件：30_素材库/V*/30_拆解脚本/segments.json（week={week}），未生成")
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
        target = (out or xlsx_path(week)).resolve()
        target.parent.mkdir(parents=True, exist_ok=True)

        # 临时目录里生成 spec + data，引擎在那里完成 building→rename（避开正式路径占用）
        with tempfile.TemporaryDirectory(prefix=".rebuild_") as td:
            tmpdir = Path(td)
            datafile = "data.json"
            (tmpdir / datafile).write_text(json.dumps(build_data, ensure_ascii=False), encoding="utf-8")
            spec = tmpdir / "spec.mjs"
            spec.write_text(SPEC.replace("__DATA__", datafile), encoding="utf-8")
            engine = find_engine()

            # 引擎先把文件生成到临时目标，再原子搬到正式路径
            staged = tmpdir / "staged.xlsx"
            proc = subprocess.run(["node", str(engine), str(spec), str(staged)],
                                  capture_output=True, text=True)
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

            # 原子替换：先移走旧文件（预览器锁随之释放），再 rename 新文件
            if target.exists():
                os.remove(target)
            try:
                os.replace(product, target)
            except OSError:
                shutil.move(str(product), str(target))

        total_dur = sum(s.get("duration", 0) for s in segs)
        print(f"重建完成: {target}")
        print(f"  视频={len(segs)} 段数={seq-1} 总时长={total_dur}s")
        for g in groups:
            print(f"  视频序号{g['chain']}_rank{g['rank']:02d}: 行{g['start_row']}-{g['end_row']}")


if __name__ == "__main__":
    main()
