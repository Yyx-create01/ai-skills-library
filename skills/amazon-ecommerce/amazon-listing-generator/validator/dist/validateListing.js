"use strict";
/**
 * validateListing.ts — Orchestrator
 *
 * Runs all 10 checks, builds comprehensive validation report.
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.contractIntegrityCheck = void 0;
exports.validateListing = validateListing;
const contractIntegrityCheck_1 = require("./checks/contractIntegrityCheck");
Object.defineProperty(exports, "contractIntegrityCheck", { enumerable: true, get: function () { return contractIntegrityCheck_1.contractIntegrityCheck; } });
const characterCheck_1 = require("./checks/characterCheck");
const forbiddenCheck_1 = require("./checks/forbiddenCheck");
const complianceCheck_1 = require("./checks/complianceCheck");
const evidenceCheck_1 = require("./checks/evidenceCheck");
const dedupCheck_1 = require("./checks/dedupCheck");
const coverageCheck_1 = require("./checks/coverageCheck");
const unitSystemCheck_1 = require("./checks/unitSystemCheck");
const backendTermsCheck_1 = require("./checks/backendTermsCheck");
function validateListing(pack, contract, rules) {
    const allResults = [];
    const allFailures = [];
    // ── C000: Contract Integrity — runs FIRST, blocks downstream if failed ──
    const c000 = (0, contractIntegrityCheck_1.contractIntegrityCheck)(contract);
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
    }
    else {
        // Run all 10 checks normally
        const checks = [
            () => (0, characterCheck_1.characterCheck)(pack, contract, rules),
            () => (0, forbiddenCheck_1.forbiddenCheck)(pack, contract),
            () => (0, complianceCheck_1.complianceCheck)(pack, rules),
            () => (0, evidenceCheck_1.evidenceTraceCheck)(pack, contract),
            () => (0, dedupCheck_1.titleHighlightsDedupCheck)(pack, contract),
            () => (0, dedupCheck_1.semanticDuplicateCheck)(pack),
            () => (0, coverageCheck_1.requiredInfoCoverageCheck)(pack, contract),
            () => (0, coverageCheck_1.buyerBlockerCoverageCheck)(pack, contract),
            () => (0, unitSystemCheck_1.unitSystemCheck)(pack),
            () => (0, backendTermsCheck_1.backendTermsCheck)(pack, contract, rules),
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
//# sourceMappingURL=validateListing.js.map
