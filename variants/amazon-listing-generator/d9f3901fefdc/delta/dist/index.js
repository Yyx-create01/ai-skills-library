#!/usr/bin/env node
"use strict";
/**
 * Delta Applier — CLI
 *
 * Applies Review Delta or Visual Delta to a Stage 3 Contract.
 *
 * Usage:
 *   npx ts-node index.ts apply-review --contract <path> --delta <path> [--output <path>]
 *   npx ts-node index.ts apply-visual --contract <path> --delta <path> [--output <path>]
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
const applyPatchOps_1 = require("./applyPatchOps");
function main() {
    const args = process.argv.slice(2);
    const command = args[0];
    let contractPath = '';
    let deltaPath = '';
    let outputPath = '';
    for (let i = 1; i < args.length; i++) {
        if (args[i] === '--contract' || args[i] === '-c')
            contractPath = args[++i] || '';
        if (args[i] === '--delta' || args[i] === '-d')
            deltaPath = args[++i] || '';
        if (args[i] === '--output' || args[i] === '-o')
            outputPath = args[++i] || '';
    }
    if (!contractPath || !deltaPath) {
        console.error('Usage:');
        console.error('  npx ts-node index.ts apply-review --contract <path> --delta <path> [--output <path>]');
        process.exit(1);
    }
    if (!outputPath) {
        outputPath = contractPath.replace('.json', '_v2.json');
    }
    console.log(`Contract: ${contractPath}`);
    console.log(`Delta:    ${deltaPath}`);
    console.log(`Output:   ${outputPath}\n`);
    // Load
    let contract;
    let delta;
    try {
        contract = JSON.parse(fs.readFileSync(contractPath, 'utf-8'));
    }
    catch (e) {
        console.error(`Invalid contract: ${e.message}`);
        process.exit(1);
    }
    try {
        delta = JSON.parse(fs.readFileSync(deltaPath, 'utf-8'));
    }
    catch (e) {
        console.error(`Invalid delta: ${e.message}`);
        process.exit(1);
    }
    // Apply
    let result;
    if (command === 'apply-review') {
        result = (0, applyPatchOps_1.applyReviewDelta)(contract, delta);
    }
    else if (command === 'apply-visual') {
        result = (0, applyPatchOps_1.applyVisualDelta)(contract, delta);
    }
    else {
        console.error(`Unknown command: ${command}. Use apply-review or apply-visual.`);
        process.exit(1);
    }
    // Report
    console.log(`Success: ${result.success ? '✅' : '❌'}`);
    console.log(`Applied:`);
    console.log(`  routing_updates:   ${result.applied.routing_updates}`);
    console.log(`  module_patches:    ${result.applied.module_patches}`);
    console.log(`  pool_updates:      ${result.applied.pool_updates}`);
    console.log(`  forbidden_updates: ${result.applied.forbidden_updates}`);
    if (result.skipped.length > 0) {
        console.log(`\nSkipped (${result.skipped.length}):`);
        for (const s of result.skipped) {
            console.log(`  ⚠ [${s.op}] ${s.target}: ${s.reason}`);
        }
    }
    if (result.errors.length > 0) {
        console.log(`\nErrors (${result.errors.length}):`);
        for (const e of result.errors) {
            console.log(`  ❌ ${e}`);
        }
    }
    // Write
    const dir = path.dirname(outputPath);
    if (!fs.existsSync(dir))
        fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(outputPath, JSON.stringify(result.contract, null, 2), 'utf-8');
    console.log(`\nOutput: ${outputPath}`);
    console.log(`Meta:   v${result.contract.meta.version} | review_delta: ${result.contract.meta.review_delta_applied} | affected: ${(result.contract.meta.affected_modules || []).join(', ')}`);
    console.log(`Size:   ${(fs.statSync(outputPath).size / 1024).toFixed(1)} KB\n`);
    process.exit(result.success ? 0 : 1);
}
main();
