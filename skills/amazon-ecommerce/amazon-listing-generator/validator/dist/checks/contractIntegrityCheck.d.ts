/**
 * C000: Contract Integrity Check
 *
 * Runs BEFORE all other checks. Validates that the Contract is internally
 * consistent — required_info_unit IDs exist, are allowed in their modules,
 * meet evidence thresholds, and are not in forbidden_pool.
 *
 * If C000 fails → CONTRACT_INVALID — downstream checks are unreliable.
 */
import { Stage3Contract, CheckResult, FailedItem } from '../types';
export declare function contractIntegrityCheck(contract: Stage3Contract): {
    result: CheckResult;
    failures: FailedItem[];
    contractValid: boolean;
};
