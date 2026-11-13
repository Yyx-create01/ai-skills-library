#!/usr/bin/env node
"use strict";
/**
 * Validator — CLI Entry Point
 *
 * Input:  listing_pack.json + stage3_contract.json + rules.json
 * Output: validation_report.json + validation_report.html
 *
 * Usage:
 *   npx ts-node index.ts --listing <path> --contract <path> [--rules <path>] [--output <path>]
 */
var __createBinding = (this && this.__createBinding) || (Object.create ? (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    var desc = Object.getOwnPropertyDescriptor(m, k);
    if (!desc || ("get" in desc ? !m.__esModule : desc.writable || desc.configurable)) {
      desc = { enumerable: true, get: function() { return m[k]; } };
    }
    Object.defineProperty(o, k2, desc);
}) : (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    o[k2] = m[k];
}));
var __setModuleDefault = (this && this.__setModuleDefault) || (Object.create ? (function(o, v) {
    Object.defineProperty(o, "default", { enumerable: true, value: v });
}) : function(o, v) {
    o["default"] = v;
});
var __importStar = (this && this.__importStar) || (function () {
    var ownKeys = function(o) {
        ownKeys = Object.getOwnPropertyNames || function (o) {
            var ar = [];
            for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) ar[ar.length] = k;
            return ar;
        };
        return ownKeys(o);
    };
    return function (mod) {
        if (mod && mod.__esModule) return mod;
        var result = {};
        if (mod != null) for (var k = ownKeys(mod), i = 0; i < k.length; i++) if (k[i] !== "default") __createBinding(result, mod, k[i]);
        __setModuleDefault(result, mod);
        return result;
    };
})();
Object.defineProperty(exports, "__esModule", { value: true });
const fs = __importStar(require("fs"));
const path = __importStar(require("path"));
const validateListing_1 = require("./validateListing");
const buildValidationReport_1 = require("./report/buildValidationReport");
const loadRules_1 = require("./loadRules");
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
        if (args[i] === '--listing' || args[i] === '-l')
            listingPath = args[++i] || '';
        if (args[i] === '--contract' || args[i] === '-c')
            contractPath = args[++i] || '';
        if (args[i] === '--rules' || args[i] === '-r')
            rulesPath = args[++i] || '';
        if (args[i] === '--output' || args[i] === '-o')
            outputPath = args[++i] || '';
    }
    if (!listingPath)
        listingPath = path.join(__dirname, '..', 'output', 'listing_pack.json');
    if (!contractPath)
        contractPath = path.join(__dirname, '..', 'output', 'stage3_contract.json');
    if (!outputPath)
        outputPath = path.join(__dirname, '..', 'output', 'validation_report.json');
    // Load files
    if (!fs.existsSync(listingPath)) {
        console.error(`ERROR: Listing not found: ${listingPath}`);
        process.exit(1);
    }
    if (!fs.existsSync(contractPath)) {
        console.error(`ERROR: Contract not found: ${contractPath}`);
        process.exit(1);
    }
    console.log(`Listing:  ${listingPath}`);
    console.log(`Contract: ${contractPath}`);
    console.log(`Rules:    ${rulesPath || 'built-in defaults'}`);
    console.log(`Output:   ${outputPath}\n`);
    let pack;
    let contract;
    var rules = loadRules_1.DEFAULT_RULES;
    try {
        pack = JSON.parse(fs.readFileSync(listingPath, 'utf-8'));
    }
    catch (e) {
        console.error('ERROR: Invalid listing JSON:', e.message);
        process.exit(1);
    }
    try {
        contract = JSON.parse(fs.readFileSync(contractPath, 'utf-8'));
    }
    catch (e) {
        console.error('ERROR: Invalid contract JSON:', e.message);
        process.exit(1);
    }
    // Load layered rules: project > brand > category > marketplace > default
    var brandPath = path.join(__dirname, '..', '..', 'rules', 'brand.ExampleBrand.rules.json');
    var catPath = ''; // category rules optional
    var mpPath = path.join(__dirname, '..', '..', 'rules', 'amazon-us.default.rules.json');
    const rulesResult = (0, loadRules_1.loadRules)(rulesPath || undefined, brandPath, catPath || undefined, mpPath);
    rules = rulesResult.rules;
    console.log('Rules source:', rulesResult.source);
    // Validate
    const report = (0, validateListing_1.validateListing)(pack, contract, rules);
    // Stamp rules source
    report.meta.rules_source = rulesResult.source;
    // Console output
    console.log((0, buildValidationReport_1.formatConsoleReport)(report));
    // Write JSON
    const outputDir = path.dirname(outputPath);
    if (!fs.existsSync(outputDir))
        fs.mkdirSync(outputDir, { recursive: true });
    fs.writeFileSync(outputPath, JSON.stringify(report, null, 2), 'utf-8');
    console.log(`JSON report: ${outputPath}`);
    // Write HTML
    const htmlPath = outputPath.replace('.json', '.html');
    fs.writeFileSync(htmlPath, (0, buildValidationReport_1.buildHtmlReport)(report), 'utf-8');
    console.log(`HTML report: ${htmlPath}\n`);
    // Exit code
    const exitCode = report.summary.failed > 0 ? 1 : 0;
    if (exitCode === 0)
        console.log('ALL CHECKS PASSED ✅\n');
    else
        console.log(`${report.summary.failed} BLOCKING FAILURES — fix before upload ❌\n`);
    process.exit(exitCode);
}
main();
//# sourceMappingURL=index.js.map
