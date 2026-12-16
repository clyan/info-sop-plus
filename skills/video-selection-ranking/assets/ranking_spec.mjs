// 视频选品排名 skill · 榜单 Excel 的 spec 模板
// 由 buildxlsx.mjs 加载。数据来源：同目录 ranks.json
// （由 scripts/rank.py 生成，scripts/build_ranking.py 自动复制到 assets/）
// 一般无需改动；需要调整文案/列宽/条件格式阈值时改这里。
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

// 用 fileURLToPath 解码，兼容中文/空格路径（直接用 .pathname 会得到 URL 编码路径而打不开文件）
const HERE = fileURLToPath(new URL('.', import.meta.url));
const DATA = JSON.parse(readFileSync(HERE + 'ranks.json', 'utf-8'));

const STYLES = {
  title:  { bold: true, size: 14, fill: "#2F5597", color: "#FFFFFF", align: "left", valign: "center" },
  note:   { size: 10, fill: "#FFF2CC", color: "#7F6000", align: "left", valign: "center", wrap: true },
  th:     { bold: true, fill: "#4472C4", color: "#FFFFFF", align: "center", valign: "center", border: "thin" },
  cell:   { align: "center", valign: "center", border: "thin" },
  goods:  { align: "left", valign: "center", border: "thin", wrap: true },
  acct:   { align: "left", valign: "center", border: "thin", wrap: true },
  score:  { bold: true, align: "center", valign: "center", border: "thin", format: "0.0" },
  num:    { align: "center", valign: "center", border: "thin", format: "0.00" },
  link:   { align: "center", valign: "center", border: "thin", color: "#0563C1", underline: true },
  k:      { bold: true, fill: "#E8EEF7", color: "#2F5597", align: "left", valign: "center", border: "thin", wrap: true },
  v:      { align: "left", valign: "center", border: "thin", wrap: true },
};

const HEAD = ["排名","综合分","源表行号","视频号","商品名称","CTR(%)","CVR(%)","快滑率(%)","完播率(%)","时长(s)","视频链接"];
const WEIGHT_DESC = (chain, m) => {
  const w = m.weights;
  const p = x => Math.round(x * 100);
  return m.cvr_excluded
    ? `权重：完播率${p(w.end)}% + 快滑率反向${p(w.hs)}% + 播放时长${p(w.dur)}%；CVR口径不可比，已剔除、不计入评分（表中仍展示）。`
    : `权重：完播率${p(w.end)}% + CVR${p(w.cvr)}% + 快滑率反向${p(w.hs)}% + 播放时长${p(w.dur)}%；CTR不进评分，仅参考。`;
};

function boardSheet(chain, rows, meta) {
  const grid = [];
  grid.push([{ v: `${DATA.category}·${chain}榜（综合分排序）`, style: "title" }, ...Array(10).fill({ v: null, style: "title" })]);
  grid.push([{ v: `样本 ${rows.length} 条（已按视频去重）｜${WEIGHT_DESC(chain, meta)} 综合分越高越值得借鉴。`, style: "note" }, ...Array(10).fill({ v: null, style: "note" })]);
  grid.push(HEAD.map(h => ({ v: h, style: "th" })));
  for (const r of rows) {
    grid.push([
      { v: r.rank, style: "cell" },
      { v: r.score, style: "score" },
      { v: r.rn, style: "cell" },
      { v: r.acct, style: "acct" },
      { v: r.goods, style: "goods" },
      { v: r.ctr, style: "num" },
      { v: r.cvr, style: "num" },
      { v: r.hs, style: "num" },
      { v: r.end, style: "num" },
      { v: r.dur, style: "num" },
      { v: "观看视频", style: "link", link: r.url },
    ]);
  }
  return {
    name: `${chain}榜`, styles: STYLES, rows: grid,
    merges: ["A1:K1", "A2:K2"], freeze: { rows: 3 },
    filter: `A3:K${grid.length}`,
    columns: { A: 7, B: 9, C: 10, D: 24, E: 52, F: 10, G: 10, H: 11, I: 11, J: 10, K: 12 },
    conditionalFormats: [
      { range: `B4:B${grid.length}`, op: ">=", value: 90, style: { fill: "#C6EFCE", color: "#006100" } },
      { range: `B4:B${grid.length}`, op: "<", value: 60, style: { fill: "#FFC7CE", color: "#9C0006" } },
    ],
  };
}

function guideSheet() {
  const rows = [
    [{ v: "视频选品排行榜 · 指标与方法说明", style: "title" }, { v: null, style: "title" }],
    [{ v: "综合分越高，前3秒留人 + 转化效率的整体表现越好。从每榜TOP开始逐条拉片。", style: "note" }, { v: null, style: "note" }],
    [{ v: "项目", style: "th" }, { v: "说明", style: "th" }],
    [{ v: "数据来源", style: "k" }, { v: `${DATA.source}；四级类目=${DATA.category}；带视频链接；按链接去重。`, style: "v" }],
    [{ v: "样本规模", style: "k" }, { v: `带链接${DATA.total_with_link}条 → 去重${DATA.total_uniq}个视频；生成于 ${DATA.generated_at}。`, style: "v" }],
    [{ v: "为什么分组", style: "k" }, { v: "浅层CVR口径因链路而异，跨链路比转化率会失真，故分链路出榜。", style: "v" }],
    [{ v: "3s完播率（主）", style: "k" }, { v: "前3秒留人能力，编导最能借鉴的钩子指标。", style: "v" }],
    [{ v: "浅层CVR（主）", style: "k" }, { v: "转化力，同链路内比较。", style: "v" }],
    [{ v: "3s快滑率（反向）", style: "k" }, { v: "越低越好，取反向百分位参与评分。", style: "v" }],
    [{ v: "平均播放时长", style: "k" }, { v: "验证中段是否有内容撑住，而非只有开头。", style: "v" }],
    [{ v: "CTR（仅参考）", style: "k" }, { v: "不进评分——最易被标题党污染，仅作展示。", style: "v" }],
    [{ v: "综合分算法", style: "k" }, { v: "组内每指标做百分位排名(0-100)，快滑取反向，按权重加权求和。≥90绿、<60红。", style: "v" }],
    [{ v: "去重规则", style: "k" }, { v: "同一视频链接（忽略签名参数）只保留首次出现的一条。", style: "v" }],
    [{ v: "如何使用", style: "k" }, { v: "从每榜TOP开始点“观看视频”拉片，重点抄前3秒钩子 + 权威背书 + 买赠促单话术。", style: "v" }],
    [{ v: "数据边界", style: "k" }, { v: "若源表无播放量/消耗/ROI，本榜为素材效率榜而非爆款榜，需结合投放数据判断跑量。", style: "v" }],
  ];
  return { name: "指标口径", styles: STYLES, rows, merges: ["A1:B1", "A2:B2"], freeze: { rows: 3 }, columns: { A: 20, B: 92 } };
}

const sheets = Object.entries(DATA.boards).map(([chain, rows]) => boardSheet(chain, rows, DATA.meta[chain]));
sheets.push(guideSheet());
export default { sheets };
