import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const files = [
  "C:/Users/Administrator/Desktop/yyx工作文件/关键词反查结果_US_B08MF4VN2L_20260722~20260728.xlsx",
  "C:/Users/Administrator/Desktop/yyx工作文件/关键词反查结果_US_B0CYM4Q816_20260721~20260727.xlsx",
];

for (const file of files) {
  const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(file));
  const sheets = [];
  for (let i = 0; i < workbook.worksheets.items.length; i += 1) {
    const sheet = workbook.worksheets.getItemAt(i);
    const used = sheet.getUsedRange(true);
    sheets.push({ name: sheet.name, sample: used ? used.values.slice(0, 8).map((row) => row.slice(0, 24)) : [] });
  }
  console.log(JSON.stringify({ file, sheets }));
}
