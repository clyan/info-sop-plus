// 视频脚本拆解 spec 模板 —— 复制后只改 videoUrl / objectLabel / segs 即可
// 用 workbuddy-sheet-generation 的 buildxlsx.mjs 构建

const videoUrl = "<视频 CDN 链接>";
const objectLabel = "<视频号·商品名（榜单/排名/综合分）>";

// 每段：t 时间区间 / d 时长秒 / fn 功能标签 / say 口播 / pic 画面与剪辑 / cam 运镜与节奏
const segs = [
  {
    t: "00:00-00:06", d: 6, fn: "钩子",
    say: "开场口播原文。",
    pic: "画面内容与剪辑提示。",
    cam: "运镜方式与节奏说明。",
  },
  // ... 按视频实际继续添加，单段 5-12 秒，时间连续不重叠
];

const header = ["视频链接", "脚本拆解", "序号", "时间区间", "时长(秒)", "脚本功能", "口播/字幕", "画面与剪辑", "运镜/节奏/节奏"];

const rows = [
  header.map(h => ({ v: h, style: "th" })),
  ...segs.map((s, i) => [
    i === 0 ? { v: videoUrl, link: videoUrl, style: "meta" } : null,
    i === 0 ? { v: objectLabel, style: "meta" } : null,
    { v: i + 1, style: "num" },
    { v: s.t, style: "td" },
    { v: s.d, style: "num" },
    { v: s.fn, style: "fn" },
    { v: s.say, style: "td" },
    { v: s.pic, style: "td" },
    { v: s.cam, style: "td" },
  ]),
];

const lastRow = rows.length;

export default {
  sheets: [{
    name: "脚本拆解",
    rows,
    styles: {
      th:   { bold: true, fill: "#F2F2F2", color: "#1A1A1A", align: "center", valign: "center", wrap: true, border: "thin", size: 11 },
      td:   { align: "left", valign: "top", wrap: true, border: "thin", size: 10 },
      num:  { align: "center", valign: "center", border: "thin", size: 10 },
      fn:   { align: "center", valign: "center", wrap: true, bold: true, fill: "#E2EFDA", border: "thin", size: 10 },
      meta: { align: "left", valign: "center", wrap: true, border: "thin", size: 9, color: "#595959" },
    },
    merges: [`A2:A${lastRow}`, `B2:B${lastRow}`],
    freeze: { rows: 1, cols: 0 },
    columns: { A: 30, B: 26, C: 6, D: 14, E: 11, F: 18, G: 58, H: 38, I: 38 },
  }],
};
