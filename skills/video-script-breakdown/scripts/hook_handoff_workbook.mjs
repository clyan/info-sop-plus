import { readFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { homedir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const [source, output] = process.argv.slice(2);
const spec = JSON.parse(await readFile(source, "utf8"));
if (!Array.isArray(spec.shots) || !spec.shots.length || !spec.editor_handoff) {
  throw new Error("hook_spec.json 需要 shots 和 editor_handoff");
}

const runtime = process.env.CODEX_SPREADSHEET_NODE_MODULES ??
  join(homedir(), ".cache", "codex-runtimes", "codex-primary-runtime", "dependencies", "node", "node_modules");
const resolveRuntime = createRequire(join(runtime, "..", "package.json"));
const { Workbook, SpreadsheetFile } = await import(
  pathToFileURL(resolveRuntime.resolve("@oai/artifact-tool")).href
);

const workbook = Workbook.create();
const handoff = spec.editor_handoff;
const shots = spec.shots.map((shot) => {
  const audio = shot.audio_and_dialogue ?? {};
  return [
    shot.shot_id, shot.editor_media_path ?? "待补", shot.orig_time_range,
    shot.ai_gen_duration_sec, shot.editor_use_range, shot.editor_speed,
    audio.dialogue_text ? [audio.speaker_id, audio.dialogue_text, audio.voice_style].filter(Boolean).join("\n") : "无口播",
    shot.editor_visual_note, shot.cut_trigger,
  ];
});
const overlays = (handoff.subtitle_and_overlay_plan ?? []).map((item) => [
  item.t_range, item.subtitle_text, (item.highlight_words ?? []).join("、"),
  item["合规花字替换"], item.overlay_assets,
]);

function addTable(name, headers, widths, rows, notes = []) {
  const sheet = workbook.worksheets.add(name);
  const lastColumn = String.fromCharCode(64 + headers.length);
  const rowCount = rows.length + 1;
  sheet.getRange(`A1:${lastColumn}${rowCount}`).values = [
    headers, ...rows.map((row) => row.map((value) => value ?? "")),
  ];
  const header = sheet.getRange(`A1:${lastColumn}1`);
  header.format.fill = "#214C4A";
  header.format.font.color = "#FFFFFF";
  header.format.font.bold = true;
  header.format.rowHeight = 26;
  sheet.freezePanes.freezeRows(1);
  widths.forEach((width, index) => {
    const col = String.fromCharCode(65 + index);
    sheet.getRange(`${col}:${col}`).format.columnWidthPx = width;
  });
  rows.forEach((row, index) => {
    const range = sheet.getRange(`A${index + 2}:${lastColumn}${index + 2}`);
    range.format.wrapText = true;
    range.format.verticalAlignment = "top";
    const lines = Math.max(...row.map((value, col) => String(value ?? "").split("\n")
      .reduce((count, line) => count + Math.max(1, Math.ceil(line.length * 14 / widths[col])), 0)));
    range.format.rowHeight = Math.min(400, Math.max(28, lines * 16 + 8));
    if (index % 2 === 0) range.format.fill = "#EDF5F4";
  });
  notes.forEach(([label, value], index) => {
    if (!value) return;
    const row = rowCount + index + 2;
    sheet.getRange(`A${row}`).values = [[label]];
    sheet.getRange(`A${row}`).format.font.bold = true;
    const content = sheet.getRange(`B${row}:${lastColumn}${row}`);
    content.merge();
    sheet.getRange(`B${row}`).values = [[value]];
    content.format.wrapText = true;
    content.format.rowHeight = 45;
  });
}

addTable("钩子剪辑", [
  "镜号", "素材文件", "原片时间", "生成时长（秒）", "素材截取", "倍速", "口播与配音", "画面要点", "切镜说明",
], [80, 170, 135, 112, 135, 68, 235, 195, 205], shots, [
  ["接入正文", handoff.hook_to_body_splice_rule],
  ["配音总览", handoff.voiceover_summary],
]);
addTable("字幕与贴片", [
  "成片时间", "字幕", "高亮词", "花字替换", "贴片素材与位置",
], [160, 280, 160, 170, 350], overlays);

const file = await SpreadsheetFile.exportXlsx(workbook);
await file.save(output);
