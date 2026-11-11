/** Check 4: Evidence traceability — every claim must trace to a verified_info_unit */
import { ListingPack, Stage3Contract, CheckResult, FailedItem } from '../types';
export declare function evidenceTraceCheck(pack: ListingPack, contract: Stage3Contract): {
    result: CheckResult;
    failures: FailedItem[];
};
