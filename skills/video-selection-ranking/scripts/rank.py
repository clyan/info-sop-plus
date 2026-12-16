#!/usr/bin/env python3
"""
视频选品排名 skill · 步骤1：源表 → 排行榜数据(ranks.json)

用法（跨平台，Windows 用 py -3 代替 python）：
    python rank.py <源表.xlsx> [类目关键词] [输出.json]

示例：
    python rank.py <源表.xlsx> 洗发水 ranks.json
    python rank.py <源表.xlsx> 头皮护理 ranks2.json

参数：
    源表.xlsx     : 广告素材数据表，第1行为表头
    类目关键词     : 匹配 C 列四级类目后缀，默认"洗发水"；传 ALL 表示全部类目
    输出.json      : 结果文件，默认当前工作目录下的 ranks.json

依赖：仅 Python 标准库（zipfile + xml.etree），无需 openpyxl。
"""
import sys, os, zipfile, xml.etree.ElementTree as ET, re, json
from datetime import datetime

# ============ 可配置项 ============
COL = {  # 源表列字母映射，换表时改这里
    'url': 'A', 'cat': 'C', 'goods': 'D', 'chain': 'G', 'acct': 'H',
    'ctr': 'I', 'cvr': 'J', 'hs': 'K', 'end': 'L', 'dur': 'M',
}
CATEGORY = '洗发水'          # 默认类目关键词；命令行参数可覆盖
WEIGHTS = {'end': 0.35, 'cvr': 0.35, 'hs': 0.20, 'dur': 0.10}  # 四项之和=1
CVR_EXCLUDED_CHAINS = ['CID']  # 这些链路剔除CVR，其余权重按原比例归一化
CHAIN_ORDER = ['直播', '小店', 'CID']  # 出榜顺序，未列出的链路排在后面
# ==================================

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'

def colof(ref):
    return re.match(r'([A-Z]+)', ref).group(1)

def read_xlsx(path):
    z = zipfile.ZipFile(path)
    ss = []
    if 'xl/sharedStrings.xml' in z.namelist():
        for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall(NS + 'si'):
            ss.append(''.join(t.text or '' for t in si.iter(NS + 't')))
    sh = ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
    rows = []
    for rn, row in enumerate(sh.iter(NS + 'row'), 1):
        cells = {'_rn': rn}
        for c in row.findall(NS + 'c'):
            col = colof(c.get('r')); t = c.get('t')
            v = c.find(NS + 'v'); isel = c.find(NS + 'is')
            if t == 's' and v is not None:
                val = ss[int(v.text)]
            elif t == 'inlineStr' and isel is not None:
                val = ''.join(x.text or '' for x in isel.iter(NS + 't'))
            elif v is not None:
                val = v.text
            else:
                val = ''
            cells[col] = val
        rows.append(cells)
    return rows

def fnum(r, c):
    try:
        return round(float(r.get(c, '')), 2)
    except (ValueError, TypeError):
        return None

def pct_rank(vals, x):
    vs = [v for v in vals if v is not None]
    if len(vs) <= 1:
        return 50.0
    if x is None:
        return 0.0
    return round(sum(1 for v in vs if v < x) / (len(vs) - 1) * 100, 1)

def adjust_weights(chain):
    if chain not in CVR_EXCLUDED_CHAINS:
        return WEIGHTS, False
    w = {k: v for k, v in WEIGHTS.items() if k != 'cvr'}
    total = sum(w.values())
    return {k: round(v / total, 4) for k, v in w.items()}, True

def build_board(group, weights):
    end_v = [r['end'] for r in group]; cvr_v = [r['cvr'] for r in group]
    hs_v = [r['hs'] for r in group]; dur_v = [r['dur'] for r in group]
    out = []
    for r in group:
        pe = pct_rank(end_v, r['end'])
        pc = pct_rank(cvr_v, r['cvr'])
        invh = round(100 - pct_rank(hs_v, r['hs']), 1)
        pd = pct_rank(dur_v, r['dur'])
        score = round(pe * weights.get('end', 0) + pc * weights.get('cvr', 0)
                      + invh * weights.get('hs', 0) + pd * weights.get('dur', 0), 1)
        o = dict(r)
        o.update({'p_end': pe, 'p_cvr': pc, 'p_hs_inv': invh, 'p_dur': pd, 'score': score})
        out.append(o)
    out.sort(key=lambda x: -x['score'])
    for i, o in enumerate(out, 1):
        o['rank'] = i
    return out

def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    src = sys.argv[1]
    category = sys.argv[2] if len(sys.argv) > 2 else CATEGORY
    out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.getcwd(), 'ranks.json')

    print(f"源表: {src}")
    print(f"类目关键词: {category}  (ALL=全部)")
    rows = read_xlsx(src)
    if not rows:
        print("错误：源表为空"); sys.exit(2)
    print(f"表头: {[rows[0].get(c,'') for c in sorted(COL.values())]}")

    data = [r for r in rows[1:] if r.get(COL['cat'], '').strip()]
    cat_sel = data if category == 'ALL' else [r for r in data if r.get(COL['cat'], '').endswith(category)]
    linked = [r for r in cat_sel if r.get(COL['url'], '').strip()]

    seen = set(); uniq = []
    for r in linked:
        key = r[COL['url']].split('?')[0]
        if key in seen:
            continue
        seen.add(key); uniq.append(r)

    recs = []
    for r in uniq:
        recs.append({
            'rn': r['_rn'],
            'acct': r.get(COL['acct'], ''),
            'goods': r.get(COL['goods'], '') or r.get(COL['acct'], ''),
            'chain': r.get(COL['chain'], '未分类'),
            'ctr': fnum(r, COL['ctr']), 'cvr': fnum(r, COL['cvr']),
            'hs': fnum(r, COL['hs']), 'end': fnum(r, COL['end']),
            'dur': fnum(r, COL['dur']),
            'url': r.get(COL['url'], ''),
        })

    chains = [c for c in CHAIN_ORDER if any(r['chain'] == c for r in recs)]
    chains += sorted({r['chain'] for r in recs} - set(chains))
    boards, meta = {}, {}
    for chain in chains:
        g = [r for r in recs if r['chain'] == chain]
        w, excluded = adjust_weights(chain)
        boards[chain] = build_board(g, w)
        meta[chain] = {'n': len(g), 'weights': w, 'cvr_excluded': excluded}

    payload = {
        'meta': meta, 'boards': boards,
        'category': category, 'source': os.path.basename(src),
        'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'total_with_link': len(linked), 'total_uniq': len(uniq),
    }
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)

    print(f"\n筛选: {len(cat_sel)} 条 → 带链接 {len(linked)} → 去重 {len(uniq)} 个视频")
    for chain in chains:
        m = meta[chain]
        tag = '（CVR已剔除）' if m['cvr_excluded'] else ''
        print(f"  {chain}: {m['n']} 条 {tag}")
        top = boards[chain][0] if boards[chain] else None
        if top:
            print(f"    第1名: {top['acct'][:20]} 综合分{top['score']} 行{top['rn']}")
    print(f"\n已写入: {out}")

if __name__ == '__main__':
    main()
