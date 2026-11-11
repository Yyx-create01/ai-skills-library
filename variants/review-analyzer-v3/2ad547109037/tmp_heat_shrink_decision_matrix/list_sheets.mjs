import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

for (const file of process.argv.slice(2)) {
  const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(file));
  console.log(JSON.stringify({ file, sheets: workbook.worksheets.items.map((sheet) => sheet.name) }));
}
