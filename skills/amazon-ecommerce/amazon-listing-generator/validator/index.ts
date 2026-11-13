#!/usr/bin/env node
/**
 * Validator — CLI Entry Point
 *
 * Input:  listing_pack.json + stage3_contract.json + rules.json
 * Output: validation_report.json + validation_report.html
 *
 * Usage:
 *   npx ts-node index.ts --listing <path> --contract <path> [--rules <path>] [--output <path>]
 */

import * as fs from 'fs';
import * as path from 'path';
import { validateListing } from './validateListing';
import { formatConsoleReport, buildHtmlReport } from './report/buildValidationReport';
import { ListingPack, Stage3Contract } from './types';
import { loadRules, DEFAULT_RULES } from './loadRules';

function main() {
  console.log('═══════════════════════════════════════════');
  console.log('  Listing Validator v1.0.0');
  console.log('  10-Check Cross-Module Validation');
  console.log('═══════════════════════════════════════════\n');

  const args = process.argv.slice(2);
  let listingPath = '';
  let contractPath = '';
  let rulesPath = '';
  let outputPath = '';

  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--listing' || args[i] === '-l') listingPath = args[++i] || '';
    if (args[i] === '--contract' || args[i] === '-c') contractPath = args[++i] || '';
    if (args[i] === '--rules' || args[i] === '-r') rulesPath = args[++i] || '';
    if (args[i] === '--output' || args[i] === '-o') outputPath = args[++i] || '';
  }

  if (!listingPath) listingPath = path.join(__dirname, '..', 'output', 'listing_pack.json');
  if (!contractPath) contractPath = path.join(__dirname, '..', 'output', 'stage3_contract.json');
  if (!outputPath) outputPath = path.join(__dirname, '..', 'output', 'validation_report.json');

  // Load files
  if (!fs.existsSync(listingPath)) { console.error(`ERROR: Listing not found: ${listingPath}`); process.exit(1); }
  if (!fs.existsSync(contractPath)) { console.error(`ERROR: Contract not found: ${contractPath}`); process.exit(1); }

  console.log(`Listing:  ${listingPath}`);
  console.log(`Contract: ${contractPath}`);
  console.log(`Rules:    ${rulesPath || 'built-in defaults'}`);
  console.log(`Output:   ${outputPath}\n`);

  let pack: ListingPack;
  let contract: Stage3Contract;
  var rules = DEFAULT_RULES;

  try { pack = JSON.parse(fs.readFileSync(listingPath, 'utf-8')); }
  catch (e: any) { console.error('ERROR: Invalid listing JSON:', e.message); process.exit(1); }
  try { contract = JSON.parse(fs.readFileSync(contractPath, 'utf-8')); }
  catch (e: any) { console.error('ERROR: Invalid contract JSON:', e.message); process.exit(1); }

  // Load layered rules: project > brand > category > marketplace > default
  var brandPath = path.join(__dirname, '..', '..', 'rules', 'brand.ExampleBrand.rules.json');
  var catPath = ''; // category rules optional
  var mpPath = path.join(__dirname, '..', '..', 'rules', 'amazon-us.default.rules.json');
  const rulesResult = loadRules(rulesPath || undefined, brandPath, catPath || undefined, mpPath);
  rules = rulesResult.rules;
  console.log('Rules source:', rulesResult.source);

  // Validate
  const report = validateListing(pack, contract, rules);
  // Stamp rules source
  (report.meta as any).rules_source = rulesResult.source;

  // Console output
  console.log(formatConsoleReport(report));

  // Write JSON
  const outputDir = path.dirname(outputPath);
  if (!fs.existsSync(outputDir)) fs.mkdirSync(outputDir, { recursive: true });
  fs.writeFileSync(outputPath, JSON.stringify(report, null, 2), 'utf-8');
  console.log(`JSON report: ${outputPath}`);

  // Write HTML
  const htmlPath = outputPath.replace('.json', '.html');
  fs.writeFileSync(htmlPath, buildHtmlReport(report), 'utf-8');
  console.log(`HTML report: ${htmlPath}\n`);

  // Exit code
  const exitCode = report.summary.failed > 0 ? 1 : 0;
  if (exitCode === 0) console.log('ALL CHECKS PASSED ✅\n');
  else console.log(`${report.summary.failed} BLOCKING FAILURES — fix before upload ❌\n`);
  process.exit(exitCode);
}

main();
