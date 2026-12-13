// Package full-precision aggregate tables as searchable Excel workbooks.
import fs from "node:fs/promises";
import path from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const [input, output, previewDirectory] = process.argv.slice(2);
if (!input || !output || !previewDirectory) {
  throw new Error("Usage: node workbooks.mjs typed-tables.json Appendices private-preview-dir");
}
const payload = JSON.parse(await fs.readFile(input, "utf8"));
const NAVY = "#142840";
const TEAL = "#13736F";
const TEXT = "#162944";
const FONT = "Arial";

function tableSheet(workbook, name, title, source, rows) {
  const sheet = workbook.worksheets.add(name);
  sheet.showGridLines = false;
  sheet.tabColor = TEAL;
  sheet.getRange("A:A").format.columnWidth = 2;
  sheet.getRange("B:B").format.columnWidth = 2;
  const [headers, ...records] = rows;
  const entire = sheet.getRangeByIndexes(1, 2, rows.length + 4, headers.length);
  entire.format.font = { name: FONT, size: 10, color: TEXT };
  sheet.getCell(1, 2).values = [[title]];
  sheet.getCell(1, 2).format.font = { name: FONT, size: 14, bold: true, color: NAVY };
  sheet.getRangeByIndexes(2, 2, 1, headers.length).merge();
  sheet.getCell(2, 2).values = [[source]];
  sheet.getCell(2, 2).format.font = { name: FONT, size: 9, color: TEAL };
  const header = sheet.getRangeByIndexes(4, 2, 1, headers.length);
  header.values = [headers];
  header.format = { fill: NAVY, font: { name: FONT, size: 10, bold: true, color: "#FFFFFF" },
                    rowHeight: 23, verticalAlignment: "center" };
  if (records.length) {
    const body = sheet.getRangeByIndexes(5, 2, records.length, headers.length);
    body.values = records;
    body.format.rowHeight = 14;
  }
  for (const [index, label] of headers.entries()) {
    const values = records.map((row) => row[index]).filter((value) => value !== null);
    const width = Math.min(label === "Companion CSV" ? 84 : 49, Math.max(13, label.length + 3,
      ...values.filter((value) => typeof value === "string").map((value) => value.length + 1)));
    sheet.getRangeByIndexes(4, index + 2, rows.length, 1).format.columnWidth = width;
    if (values.length && values.every((value) => typeof value === "number")) {
      const numeric = sheet.getRangeByIndexes(5, index + 2, records.length, 1);
      if (values.some((value) => value !== Math.trunc(value))) {
        numeric.setNumberFormat(/(^p$|^p_|pvalue|_p$)/i.test(label) ? "0.000E+00" : "0.000000");
      }
    }
    if (label !== "Companion CSV" &&
        values.some((value) => typeof value === "string" && value.length > 47)) {
      const column = sheet.getRangeByIndexes(5, index + 2, records.length, 1);
      column.format.wrapText = true;
      for (const [rowIndex, value] of records.map((row) => row[index]).entries()) {
        if (typeof value === "string" && value.length > 47) {
          sheet.getCell(rowIndex + 5, index + 2).format.rowHeight =
            Math.min(112, 14 * Math.ceil(value.length / 43));
        }
      }
    }
  }
  sheet.freezePanes.freezeRows(5);
}

for (const [kind, tables] of Object.entries(payload)) {
  const wb = Workbook.create();
  const title = kind === "quality" ? "Data quality audit" : "Statistical results";
  const names = new Set(["Index"]);
  const records = tables.map((table) => {
    const base = table.title.replaceAll("_", " ");
    let name = base.slice(0, 31);
    for (let suffix = 2; names.has(name); suffix++) {
      name = `${base.slice(0, 28)} ${suffix}`;
    }
    names.add(name);
    return { ...table, name };
  });
  tableSheet(wb, "Index", title, "Online Dissent Expression, Civic Participation, and Psychological Well-Being",
    [["Worksheet", "Companion CSV", "Aggregate rows"],
      ...records.map((table) => [table.name, table.source, table.rows.length - 1])]);
  for (const table of records) {
    tableSheet(wb, table.name, table.title.replaceAll("_", " "), table.source, table.rows);
  }
  const filename = kind === "quality" ? "Data-quality-audit.xlsx" : "Statistical-results.xlsx";
  const file = await SpreadsheetFile.exportXlsx(wb);
  const target = path.join(output, filename);
  await file.save(target);
  await fs.rm(`${target}.inspect.ndjson`, { force: true });
  const preview = await wb.render({ sheetName: "Index", range: "B1:E18", format: "png" });
  await fs.writeFile(path.join(previewDirectory, `${kind}-workbook.png`),
    new Uint8Array(await preview.arrayBuffer()));
}
