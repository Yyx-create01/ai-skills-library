/**
 * validateListing.ts — Orchestrator
 *
 * Runs all 10 checks, builds comprehensive validation report.
 */
import { ListingPack, Stage3Contract, Rules, ValidationReport } from './types';
import { contractIntegrityCheck } from './checks/contractIntegrityCheck';
export { contractIntegrityCheck };
export declare function validateListing(pack: ListingPack, contract: Stage3Contract, rules: Rules): ValidationReport;
