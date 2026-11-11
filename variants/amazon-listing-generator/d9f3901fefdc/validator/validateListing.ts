/**
 * validateListing.ts — Orchestrator
 *
 * Runs all 10 checks, builds comprehensive validation report.
 */

import { ListingPack, Stage3Contract, Rules, ValidationReport, CheckResult, FailedItem } from './types';
import { contractIntegrityCheck } from './checks/contractIntegrityCheck';
export { contractIntegrityCheck };
import { characterCheck } from './checks/characterCheck';
import { forbiddenCheck } from './checks/forbiddenCheck';
import { complianceCheck } from './checks/complianceCheck';
import { evidenceTraceCheck } from './checks/evidenceCheck';
import { titleHighlightsDedupCheck, semanticDuplicateCheck } from './checks/dedupCheck';
import { requiredInfoCoverageCheck, buyerBlockerCoverageCheck } from './checks/coverageCheck';
import { unitSystemCheck } from './checks/unitSystemCheck';
import { backendTermsCheck } from './checks/backendTermsCheck';

export function validateListing(
  pack: ListingPack,
  contract: Stage3Contract,
  rules: Rules
): ValidationReport {
  const allResults: CheckResult[] = [];
  const allFailures: FailedItem[] = [];

  // ── C000: Contract Integrity — runs FIRST, blocks downstream if failed ──
  const c000 = contractIntegrityCheck(contract);
  allResults.push(c000.result);
  allFailures.push(...c000.failures);

  if (!c000.contractValid) {
    // Mark all downstream checks as SKIPPED
    const skippedChecks = [
      'C001', 'C002', 'C003', 'C004', 'C005', 'C006', 'C007', 'C008', 'C009', 'C010',
    ];
    for (const id of skippedChecks) {
      allResults.push({
        check_id: id,
        name: 'SKIPPED — Contract integrity failed',
        description: 'C000 found ' + c000.failures.length + ' contract integrity violations. Fix contract before running this check.',
        passed: false,
        severity: 'blocking',
        detail: 'CONTRACT_INVALID',
      });
    }
  } else {
    // Run all 10 checks normally
    const checks = [
      () => characterCheck(pack, contract, rules),
      () => forbiddenCheck(pack, contract),
      () => complianceCheck(pack, rules),
      () => evidenceTraceCheck(pack, contract),
      () => titleHighlightsDedupCheck(pack, contract),
      () => semanticDuplicateCheck(pack),
      () => requiredInfoCoverageCheck(pack, contract),
      () => buyerBlockerCoverageCheck(pack, contract),
      () => unitSystemCheck(pack),
      () => backendTermsCheck(pack, contract, rules),
    ];

    for (const checkFn of checks) {
      const { result, failures } = checkFn();
      allResults.push(result);
      allFailures.push(...failures);
    }
  }

  const passed = allResults.filter(r => r.passed).length;
  const failed = allResults.filter(r => !r.passed && r.severity === 'blocking').length;
  const warnings = allResults.filter(r => !r.passed && r.severity === 'warning').length;

  return {
    meta: {
      generated_at: new Date().toISOString(),
      listing_keyword: pack.meta.keyword,
      listing_brand: pack.meta.brand,
      rule_baseline: rules.rule_baseline_date,
    },
    summary: {
      total: allResults.length,
      passed,
      failed,
      warnings,
    },
    checks: allResults,
    failed_items: allFailures,
  };
}
