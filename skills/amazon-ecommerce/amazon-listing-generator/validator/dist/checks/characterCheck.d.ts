/** Check 1: Character count validation */
import { ListingPack, Stage3Contract, Rules, CheckResult, FailedItem } from '../types';
export declare function characterCheck(pack: ListingPack, contract: Stage3Contract, rules: Rules): {
    result: CheckResult;
    failures: FailedItem[];
};
