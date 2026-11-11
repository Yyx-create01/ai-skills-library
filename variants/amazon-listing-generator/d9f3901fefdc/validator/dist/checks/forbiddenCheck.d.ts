/** Check 2: Forbidden pool — banned words, claims, anti-positioning must not appear */
import { ListingPack, Stage3Contract, CheckResult, FailedItem } from '../types';
export declare function forbiddenCheck(pack: ListingPack, contract: Stage3Contract): {
    result: CheckResult;
    failures: FailedItem[];
};
