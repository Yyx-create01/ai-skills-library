/** Checks 7 & 8: Required info coverage + Buyer blocker coverage */
import { ListingPack, Stage3Contract, CheckResult, FailedItem } from '../types';
export declare function requiredInfoCoverageCheck(pack: ListingPack, contract: Stage3Contract): {
    result: CheckResult;
    failures: FailedItem[];
};
export declare function buyerBlockerCoverageCheck(pack: ListingPack, contract: Stage3Contract): {
    result: CheckResult;
    failures: FailedItem[];
};
