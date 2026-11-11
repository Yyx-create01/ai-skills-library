/** Check 9: Unit system consistency — no mixing of inch/mm without dual notation */
import { ListingPack, CheckResult, FailedItem } from '../types';
export declare function unitSystemCheck(pack: ListingPack): {
    result: CheckResult;
    failures: FailedItem[];
};
