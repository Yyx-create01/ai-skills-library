import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const source = "C:/Users/Administrator/Desktop/项目文件/产品listing优化_各ASIN十大核心用户搜索词.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(source));
console.log((await workbook.inspect({ kind: "sheet", include: "id,name", maxChars: 12000 })).ndjson);

const terms = [
  "male and female wire connectors", "bullet connectors", "bullet wire connectors",
  "heat shrink butt connectors", "electrical connectors", "fork connectors",
];
const asins = ["B08FT2JX32", "B0BMFLN9Z6", "B09KBF7T6R", "B08JGFGQXL", "B08811DFGZ"];

for (const sheet of workbook.worksheets.items) {
  const rows = sheet.getUsedRange()?.values ?? [];
  const hits = rows.slice(1).map((row, i) => ({ excelRow: i + 2, row })).filter(({ row }) => {
    const line = row.map((v) => String(v ?? "")).join(" | ").toLowerCase();
    return terms.some((term) => line.includes(term)) && asins.some((asin) => line.includes(asin.toLowerCase()));
  });
  if (hits.length) {
    console.log(`SHEET ${sheet.name}`);
    console.log(JSON.stringify({ header: rows[0], hits }, null, 2));
  }
}
