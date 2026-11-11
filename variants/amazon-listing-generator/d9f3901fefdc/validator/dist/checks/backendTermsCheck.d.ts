/** Check 10: Backend Search Terms format validation */
import { ListingPack, Stage3Contract, Rules, CheckResult, FailedItem } from '../types';
export declare function backendTermsCheck(pack: ListingPack, contract: Stage3Contract, rules: Rules): {
    result: CheckResult;
    failures: FailedItem[];
};
