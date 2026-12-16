import { createRequire } from "node:module";
import { homedir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const [specPath, output] = process.argv.slice(2);
const runtime = process.env.CODEX_SPREADSHEET_NODE_MODULES ??
  join(homedir(), ".cache", "codex-runtimes", "codex-primary-runtime", "dependencies", "node", "node_modules");
const resolveRuntime = createRequire(join(runtime, "..", "package.json"));
let artifact;
try {
  artifact = resolveRuntime.resolve("@oai/artifact-tool");
} catch (error) {
  if (error.code !== "MODULE_NOT_FOUND") throw error;
  process.exit(3);
}
const { Workbook, SpreadsheetFile } = await import(pathToFileURL(artifact).href);
const { default: spec } = await import(pathToFileURL(specPath).href);
const [layout] = spec.sheets;
const workbook = Workbook.create();
const sheet = workbook.worksheets.add(layout.name);
const rows = layout.rows.map((row) => row.map((cell) => cell?.v ?? ""));
sheet.getRange(`A1:J${rows.length}`).values = rows;
sheet.freezePanes.freezeRows(layout.freeze.rows);
for (const [column, width] of Object.entries(layout.columns)) {
  sheet.getRange(`${column}:${column}`).format.columnWidth = width;
}

const body = sheet.getRange(`A1:J${rows.length}`);
body.format.wrapText = true;
body.format.verticalAlignment = "top";
body.format.font.size = 10;
for (const address of layout.merges) sheet.getRange(address).merge();
for (const address of [`A2:A${rows.length}`, `D2:G${rows.length}`]) {
  sheet.getRange(address).format.horizontalAlignment = "center";
}
sheet.getRange(`G2:G${rows.length}`).format.fill = layout.styles.fn.fill;
sheet.getRange(`B2:B${rows.length}`).format.font.color = "#155A8A";
const header = sheet.getRange("A1:J1");
header.format.fill = layout.styles.th.fill;
header.format.font.bold = true;
header.format.horizontalAlignment = "center";
body.format.autofitRows();
const file = await SpreadsheetFile.exportXlsx(workbook);
await file.save(output);
