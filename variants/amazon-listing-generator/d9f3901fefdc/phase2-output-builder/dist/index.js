#!/usr/bin/env node
"use strict";
/**
 * Phase 2 Output Builder — CLI
 *
 * Two modes:
 *   merge  — Merge 9 separate Phase 2 JSONs into one phase2_output.json
 *   validate — Validate a phase2_output.json against structural requirements
 *
 * Usage:
 *   npx ts-node index.ts merge --input <dir> --output <file>
 *   npx ts-node index.ts validate --input <file>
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
const buildPhase2Output_1 = require("./buildPhase2Output");
const validatePhase2Output_1 = require("./validatePhase2Output");
function main() {
    const args = process.argv.slice(2);
    const command = args[0];
    let inputPath = '';
    let outputPath = '';
    for (let i = 1; i < args.length; i++) {
        if (args[i] === '--input' || args[i] === '-i')
            inputPath = args[++i] || '';
        if (args[i] === '--output' || args[i] === '-o')
            outputPath = args[++i] || '';
    }
    if (!inputPath) {
        console.error('ERROR: --input <path> is required');
        process.exit(1);
    }
    if (command === 'merge') {
        if (!outputPath)
            outputPath = path.join(path.dirname(inputPath), 'phase2_output.json');
        console.log(`Merging from: ${inputPath}`);
        const merged = (0, buildPhase2Output_1.mergeFromDirectory)(inputPath);
        fs.writeFileSync(outputPath, JSON.stringify(merged, null, 2), 'utf-8');
        console.log(`Output: ${outputPath}`);
        console.log(`Size: ${(fs.statSync(outputPath).size / 1024).toFixed(1)} KB`);
        // Auto-validate
        const validation = (0, validatePhase2Output_1.validatePhase2Output)(outputPath);
        console.log(`\nValidation: ${validation.valid ? 'PASSED ✅' : 'FAILED ❌'}`);
        console.log(`  anchor_specs: ${validation.stats.anchor_specs}`);
        console.log(`  competitor_p0: ${validation.stats.competitor_p0}`);
        console.log(`  selling_points: ${validation.stats.selling_points}`);
        console.log(`  anti_positioning: ${validation.stats.anti_positioning}`);
        console.log(`  info_units: ${validation.stats.info_units}`);
        if (validation.errors.length > 0) {
            console.log(`\nErrors:`);
            validation.errors.forEach(e => console.log(`  ❌ ${e}`));
        }
        if (validation.warnings.length > 0) {
            console.log(`\nWarnings:`);
            validation.warnings.forEach(w => console.log(`  ⚠ ${w}`));
        }
    }
    else if (command === 'validate') {
        console.log(`Validating: ${inputPath}`);
        const result = (0, validatePhase2Output_1.validatePhase2Output)(inputPath);
        console.log(`\nResult: ${result.valid ? 'PASSED ✅' : 'FAILED ❌'}`);
        console.log(`Stats: ${JSON.stringify(result.stats)}`);
        if (result.errors.length > 0) {
            console.log(`\nErrors (${result.errors.length}):`);
            result.errors.forEach(e => console.log(`  ❌ ${e}`));
        }
        if (result.warnings.length > 0) {
            console.log(`\nWarnings (${result.warnings.length}):`);
            result.warnings.forEach(w => console.log(`  ⚠ ${w}`));
        }
        process.exit(result.valid ? 0 : 1);
    }
    else {
        console.error('Usage:');
        console.error('  npx ts-node index.ts merge    --input <dir>  [--output <file>]');
        console.error('  npx ts-node index.ts validate --input <file>');
        process.exit(1);
    }
}
main();
