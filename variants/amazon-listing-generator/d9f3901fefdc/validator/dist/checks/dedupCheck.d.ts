/** Checks 5 & 6: Cross-module deduplication and Highlights eligibility */
import { ListingPack, Stage3Contract, CheckResult, FailedItem } from '../types';
export declare function titleHighlightsDedupCheck(pack: ListingPack, contract: Stage3Contract): {
    result: CheckResult;
    failures: FailedItem[];
};
export declare function semanticDuplicateCheck(pack: ListingPack): {
    result: CheckResult;
    failures: FailedItem[];
};
