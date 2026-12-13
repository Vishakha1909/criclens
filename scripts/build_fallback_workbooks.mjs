import fs from "node:fs/promises";
import path from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const [packetPath, outputDir] = process.argv.slice(2);
if (!packetPath || !outputDir) {
  throw new Error("Usage: node build_fallback_workbooks.mjs PACKET_JSON OUTPUT_DIR");
}

const packet = JSON.parse(await fs.readFile(packetPath, "utf8"));
await fs.mkdir(outputDir, { recursive: true });

const palette = {
  dark: "#173B2A",
  green: "#2E6B4B",
  pale: "#EAF3ED",
  cream: "#FFF9EA",
  gold: "#D6A84B",
  red: "#A63D40",
  ink: "#1F2722",
  gray: "#F2F2F2",
  line: "#C9D6CD",
  input: "#FFF2CC",
};
const font = "Helvetica Neue";

function applyBase(sheet, lastColumn, lastRow) {
  sheet.showGridLines = false;
  sheet.getRange(`A1:${lastColumn}${lastRow}`).format.font = {
    name: font,
    size: 10,
    color: palette.ink,
  };
  sheet.getRange("A:A").format.columnWidth = 2.83203125;
  sheet.getRange(`B2:${lastColumn}2`).format.borders = {
    bottom: { style: "thin", color: palette.gold },
  };
  sheet.getRange("B2").format.font = { name: font, size: 14, bold: true, color: palette.dark };
  sheet.getRange("B3").format.font = { name: font, size: 10, italic: true, color: palette.green };
  sheet.getRange(`B1:${lastColumn}${lastRow}`).format.verticalAlignment = "center";
}

function styleHeader(sheet, range) {
  sheet.getRange(range).format = {
    fill: palette.dark,
    font: { name: font, size: 10, bold: true, color: "#FFFFFF" },
    horizontalAlignment: "center",
    verticalAlignment: "center",
    wrapText: true,
    borders: { preset: "inside", style: "thin", color: "#FFFFFF" },
  };
}

function buildWorkbook(annotatorId) {
  const workbook = Workbook.create();
  const instructions = workbook.worksheets.add("Instructions");
  const summaries = workbook.worksheets.add("Summary review");
  const coverage = workbook.worksheets.add("Coverage");
  const claims = workbook.worksheets.add("Claims");

  applyBase(instructions, "H", 28);
  instructions.getRange("B2").values = [["CricLens blinded summary evaluation"]];
  instructions.getRange("B3").values = [["Instructions"]];
  instructions.getRange("B5").values = [["Annotator ID"]];
  instructions.getRange("C5").values = [[annotatorId]];
  instructions.getRange("B7:C7").values = [["Task", "What to do"]];
  styleHeader(instructions, "B7:C7");
  instructions.getRange("B8:C15").values = [
    ["1. Read", "Read each commentary window and its two blinded summaries on Summary review."],
    ["2. Coverage", "On Coverage, mark whether the summary expresses each listed human-consensus salient unit: yes, partial, or no."],
    ["3. Support", "On Claims, judge each atomic summary claim against the original commentary: supported, partial, unsupported, or contradicted."],
    ["4. Link", "If a claim corresponds to a listed consensus unit, enter its gold unit ID. Leave blank when none applies."],
    ["5. Redundancy", "If a claim repeats another claim in the same summary, enter the earlier claim ID under Duplicate of."],
    ["6. Work independently", "Do not compare labels with the other annotator until both files are complete."],
    ["Coverage rule", "Yes means the full unit is expressed. Partial means only part is present. No means it is absent."],
    ["Support rule", "Supported is fully grounded; partial is partly grounded; unsupported lacks evidence; contradicted conflicts with the commentary."],
  ];
  instructions.getRange("B8:B15").format.font = { name: font, size: 10, bold: true, color: palette.dark };
  instructions.getRange("B8:C15").format.wrapText = true;
  instructions.getRange("B8:C15").format.borders = {
    insideHorizontal: { style: "thin", color: palette.line },
  };
  instructions.getRange("B17").values = [["Important"]];
  instructions.getRange("B17").format.font = { name: font, size: 10, bold: true, color: palette.red };
  instructions.getRange("C17").values = [["System identities are intentionally hidden. Do not infer or record which method produced a summary."]];
  instructions.getRange("C17").format.wrapText = true;
  instructions.getRange("B:B").format.columnWidth = 22;
  instructions.getRange("C:C").format.columnWidth = 86;
  instructions.getRange("5:17").format.rowHeight = 28;

  const summaryRows = [];
  for (const window of packet.windows) {
    for (const summary of window.blind_summaries) {
      summaryRows.push([
        window.window_number,
        summary.blind_summary_id,
        window.window_id,
        window.source_commentary,
        summary.summary,
        "",
      ]);
    }
  }
  applyBase(summaries, "G", 6 + summaryRows.length);
  summaries.getRange("B2").values = [["Blinded summaries and source commentary"]];
  summaries.getRange("B3").values = [["Summary review"]];
  summaries.getRange("B6:G6").values = [["Window #", "Blind summary ID", "Window ID", "Source commentary", "Summary", "Annotator notes"]];
  styleHeader(summaries, "B6:G6");
  summaries.getRange("B7").write(summaryRows);
  summaries.getRange(`B7:G${6 + summaryRows.length}`).format.wrapText = true;
  summaries.getRange(`G7:G${6 + summaryRows.length}`).format.fill = palette.input;
  summaries.getRange("B:B").format.columnWidth = 10;
  summaries.getRange("C:C").format.columnWidth = 18;
  summaries.getRange("D:D").format.columnWidth = 24;
  summaries.getRange("E:E").format.columnWidth = 84;
  summaries.getRange("F:F").format.columnWidth = 62;
  summaries.getRange("G:G").format.columnWidth = 36;
  summaries.getRange(`7:${6 + summaryRows.length}`).format.rowHeight = 220;
  summaries.freezePanes.freezeRows(6);
  summaries.freezePanes.freezeColumns(4);

  const coverageRows = [];
  for (const window of packet.windows) {
    for (const summary of window.blind_summaries) {
      for (const unit of window.consensus_salient_units) {
        coverageRows.push([
          summary.blind_summary_id,
          window.window_id,
          unit.gold_unit_id,
          unit.text,
          unit.salience,
          "",
          "",
        ]);
      }
    }
  }
  applyBase(coverage, "H", 6 + coverageRows.length);
  coverage.getRange("B2").values = [["Salient information-unit coverage"]];
  coverage.getRange("B3").values = [["Coverage"]];
  coverage.getRange("B6:H6").values = [["Blind summary ID", "Window ID", "Gold unit ID", "Consensus unit", "Salience", "Present", "Notes"]];
  styleHeader(coverage, "B6:H6");
  coverage.getRange("B7").write(coverageRows);
  coverage.getRange(`B7:H${6 + coverageRows.length}`).format.wrapText = true;
  coverage.getRange(`G7:H${6 + coverageRows.length}`).format.fill = palette.input;
  coverage.getRange(`G7:G${6 + coverageRows.length}`).dataValidation = {
    rule: { type: "list", values: ["yes", "partial", "no"] },
  };
  coverage.getRange("B:B").format.columnWidth = 18;
  coverage.getRange("C:C").format.columnWidth = 24;
  coverage.getRange("D:D").format.columnWidth = 30;
  coverage.getRange("E:E").format.columnWidth = 58;
  coverage.getRange("F:F").format.columnWidth = 10;
  coverage.getRange("G:G").format.columnWidth = 14;
  coverage.getRange("H:H").format.columnWidth = 34;
  coverage.getRange(`7:${6 + coverageRows.length}`).format.rowHeight = 42;
  coverage.freezePanes.freezeRows(6);
  coverage.freezePanes.freezeColumns(4);

  const claimRows = [];
  for (const window of packet.windows) {
    for (const summary of window.blind_summaries) {
      for (const claim of summary.claims) {
        claimRows.push([
          summary.blind_summary_id,
          window.window_id,
          claim.claim_id,
          claim.text,
          "",
          "",
          "",
          "",
        ]);
      }
    }
  }
  applyBase(claims, "I", 6 + claimRows.length);
  claims.getRange("B2").values = [["Atomic claim support and redundancy"]];
  claims.getRange("B3").values = [["Claims"]];
  claims.getRange("B6:I6").values = [["Blind summary ID", "Window ID", "Claim ID", "Claim text", "Support label", "Matched gold unit ID", "Duplicate of", "Notes"]];
  styleHeader(claims, "B6:I6");
  claims.getRange("B7").write(claimRows);
  claims.getRange(`B7:I${6 + claimRows.length}`).format.wrapText = true;
  claims.getRange(`F7:I${6 + claimRows.length}`).format.fill = palette.input;
  claims.getRange(`F7:F${6 + claimRows.length}`).dataValidation = {
    rule: { type: "list", values: ["supported", "partial", "unsupported", "contradicted"] },
  };
  claims.getRange("B:B").format.columnWidth = 18;
  claims.getRange("C:C").format.columnWidth = 24;
  claims.getRange("D:D").format.columnWidth = 22;
  claims.getRange("E:E").format.columnWidth = 62;
  claims.getRange("F:F").format.columnWidth = 18;
  claims.getRange("G:G").format.columnWidth = 30;
  claims.getRange("H:H").format.columnWidth = 24;
  claims.getRange("I:I").format.columnWidth = 34;
  claims.getRange(`7:${6 + claimRows.length}`).format.rowHeight = 40;
  claims.freezePanes.freezeRows(6);
  claims.freezePanes.freezeColumns(4);

  workbook.recalculate();
  return workbook;
}

for (const annotatorId of ["annotator_01", "annotator_02"]) {
  const workbook = buildWorkbook(annotatorId);
  const inspect = await workbook.inspect({
    kind: "table",
    range: "Coverage!B2:H12",
    include: "values,formulas",
    tableMaxRows: 12,
    tableMaxCols: 8,
  });
  console.log(inspect.ndjson);
  const errors = await workbook.inspect({
    kind: "match",
    searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",
    options: { useRegex: true, maxResults: 100 },
    summary: "formula error scan",
  });
  console.log(errors.ndjson);
  for (const sheetName of ["Instructions", "Summary review", "Coverage", "Claims"]) {
    const preview = await workbook.render({ sheetName, autoCrop: "all", scale: 1, format: "png" });
    await fs.writeFile(
      path.join(outputDir, `${annotatorId}_${sheetName.toLowerCase().replaceAll(" ", "_")}.png`),
      new Uint8Array(await preview.arrayBuffer()),
    );
  }
  const output = await SpreadsheetFile.exportXlsx(workbook);
  await output.save(path.join(outputDir, `criclens_fallback_${annotatorId}.xlsx`));
}
