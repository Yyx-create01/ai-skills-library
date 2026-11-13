/**
 * validators.ts — Execute the 10 cross-module validation rules
 *
 * Reads validation_rules from the Contract and runs each check against
 * the generated listing content.
 */
import { Stage3Contract, ValidationReport, ListingPack } from '../types';
export declare function runValidator(contract: Stage3Contract, pack: ListingPack): ValidationReport;
