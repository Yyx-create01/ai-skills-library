#!/usr/bin/env node
/**
 * Contract Generator — CLI Entry Point
 *
 * Usage:
 *   npx ts-node index.ts --input <dir> --keyword <keyword> --marketplace <domain> [--output <path>]
 *
 * Example:
 *   npx ts-node index.ts \
 *     --input ../data/phase2-outputs/ \
 *     --keyword "Nylon Spade Connectors" \
 *     --marketplace "amazon.com" \
 *     --output ../output/stage3_contract.json
 *
 * Input directory must contain:
 *   anchor_card.json
 *   competitor_grading.json
 *   parameter_matrix.json
 *   selling_point_ranking.json
 *   differentiation_statement.json
 *   buyer_decision_path.json
 *   keyword_layering.json
 *   info_router.json
 *   compliance_rules.json
 *
 * Output:
 *   stage3_contract.json — ready for Phase 3 consumption
 */

import * as fs from 'fs';
import * as path from 'path';
import { buildContract, loadInputs, validateContract } from './buildContract';

interface CLIOptions {
  inputDir: string;
  keyword: string;
  marketplace: string;
  outputPath: string;
}

function parseArgs(): CLIOptions {
  const args = process.argv.slice(2);
  const opts: Partial<CLIOptions> = {};

  for (let i = 0; i < args.length; i++) {
    switch (args[i]) {
      case '--input':
      case '-i':
        opts.inputDir = args[++i];
        break;
      case '--keyword':
      case '-k':
        opts.keyword = args[++i];
        break;
      case '--marketplace':
      case '-m':
        opts.marketplace = args[++i];
        break;
      case '--output':
      case '-o':
        opts.outputPath = args[++i];
        break;
      default:
        // skip unknown
    }
  }

  const inputDir = opts.inputDir || path.join(__dirname, '..', 'data', 'contract-inputs');
  const keyword = opts.keyword || '';
  const marketplace = opts.marketplace || 'amazon.com';
  const outputPath = opts.outputPath || path.join(__dirname, '..', 'output', 'stage3_contract.json');

  return { inputDir, keyword, marketplace, outputPath };
}

function main() {
  console.log('═══════════════════════════════════════════');
  console.log('  Stage 3 Contract Generator v2.0.0');
  console.log('═══════════════════════════════════════════\n');

  const opts = parseArgs();

  // ── Validate inputs ──
  if (!opts.keyword) {
    console.error('ERROR: --keyword is required');
    process.exit(1);
  }

  console.log(`Input dir:   ${opts.inputDir}`);
  console.log(`Keyword:     ${opts.keyword}`);
  console.log(`Marketplace: ${opts.marketplace}`);
  console.log(`Output:      ${opts.outputPath}\n`);

  // ── Check input files exist ──
  const requiredFiles = [
    'anchor_card.json',
    'competitor_grading.json',
    'parameter_matrix.json',
    'selling_point_ranking.json',
    'differentiation_statement.json',
    'buyer_decision_path.json',
    'keyword_layering.json',
    'info_router.json',
    'compliance_rules.json',
  ];

  const missing: string[] = [];
  for (const file of requiredFiles) {
    if (!fs.existsSync(path.join(opts.inputDir, file))) {
      missing.push(file);
    }
  }

  // Check if input is a single phase2_output.json or a directory
  const isSingleFile = fs.existsSync(opts.inputDir) && fs.statSync(opts.inputDir).isFile();
  if (isSingleFile) {
    console.log('Input: single phase2_output.json ✓\n');
  } else {
    if (missing.length > 0) {
      console.error('ERROR: Missing required input files:');
      for (const file of missing) {
        console.error(`  ✗ ${file}`);
      }
      console.error(`\nPlace these files in: ${opts.inputDir} or provide a single phase2_output.json`);
      process.exit(1);
    }
    console.log('All 9 input files found ✓\n');
  }

  // ── Load inputs ──
  let inputs;
  try {
    inputs = loadInputs(opts.inputDir);
  } catch (err: any) {
    console.error('ERROR loading inputs:', err.message);
    process.exit(1);
  }

  // ── Build contract ──
  console.log('Building contract...');
  console.log('  1/6  buildVerifiedPool...');
  console.log('  2/6  buildPendingPool...');
  console.log('  3/6  buildForbiddenPool...');
  console.log('  4/6  buildRoutingTable...');
  console.log('  5/6  buildModuleContracts...');
  console.log('  6/6  buildValidationRules + buildCompressionRules...\n');

  const contract = buildContract(inputs, opts.keyword, opts.marketplace);

  // ── Validate ──
  const validation = validateContract(contract);
  if (!validation.valid) {
    console.error('WARNING: Contract validation found issues:');
    for (const err of validation.errors) {
      console.error(`  ⚠ ${err}`);
    }
    console.error();
  } else {
    console.log('Contract validation: PASSED ✓\n');
  }

  // ── Stats ──
  console.log('───────────────────────────────────────────');
  console.log('  Contract Stats');
  console.log('───────────────────────────────────────────');
  console.log(`  Verified pool:    ${contract.verified_pool.length} units`);
  console.log(`  Pending pool:     ${contract.pending_pool.length} units`);
  console.log(`  Forbidden pool:   ${contract.forbidden_pool.length} entries`);
  console.log(`  Routing table:    ${contract.routing_table.length} entries`);
  console.log(`  Module contracts: ${7 + contract.module_contracts.aplus.modules.length} modules`);
  console.log(`  Validation rules: ${contract.validation_rules.cross_module_checks.length} cross-module checks`);
  console.log(`  Anti-positioning: ${contract.global_constraints.anti_positioning.length} rules\n`);

  // ── Write output ──
  const outputDir = path.dirname(opts.outputPath);
  if (!fs.existsSync(outputDir)) {
    fs.mkdirSync(outputDir, { recursive: true });
  }

  fs.writeFileSync(opts.outputPath, JSON.stringify(contract, null, 2), 'utf-8');
  console.log(`Output written: ${opts.outputPath}`);
  console.log(`File size:      ${(fs.statSync(opts.outputPath).size / 1024).toFixed(1)} KB\n`);

  console.log('═══════════════════════════════════════════');
  console.log('  Contract generated successfully.');
  console.log('  Ready for Phase 3: Listing Generation.');
  console.log('═══════════════════════════════════════════');

  // ── Also write inputs used for traceability ──
  const traceFile = path.join(outputDir, 'contract_build_trace.json');
  fs.writeFileSync(traceFile, JSON.stringify({
    generated_at: contract.meta.generated_at,
    phase2_build_id: contract.meta.phase2_build_id,
    keyword: opts.keyword,
    marketplace: opts.marketplace,
    input_files: requiredFiles.map(f => path.join(opts.inputDir, f)),
    pool_counts: {
      verified: contract.verified_pool.length,
      pending: contract.pending_pool.length,
      forbidden: contract.forbidden_pool.length,
      routing: contract.routing_table.length,
    },
    validation_passed: validation.valid,
    validation_errors: validation.errors,
  }, null, 2), 'utf-8');
  console.log(`Trace written:   ${traceFile}\n`);
}

main();
