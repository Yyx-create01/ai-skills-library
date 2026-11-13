/** Check 3: Compliance red-line check — promo words, superlatives, guarantees, category bans */
import { ListingPack, Rules, CheckResult, FailedItem } from '../types';
export declare function complianceCheck(pack: ListingPack, rules: Rules): {
    result: CheckResult;
    failures: FailedItem[];
};
