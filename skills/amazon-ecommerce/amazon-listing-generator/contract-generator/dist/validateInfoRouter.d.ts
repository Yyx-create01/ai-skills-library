/**
 * validateInfoRouter.ts — Cross-Reference Validator
 *
 * Ensures every info_unit_id in info_router exists in at least one
 * Phase 2 Output source. Classifies missing IDs by severity.
 *
 * BLOCKING (error): hard_spec, critical_spec, performance_claim, certification
 *   → These CANNOT be inferred. ID must exist or Contract is invalid.
 *
 * WARNING: search_synonym, backend_keyword, scenario, audience, package_contents
 *   → These can fall back to keyword inference, but MUST warn.
 */
import { AnchorCard, SellingPointRanking, KeywordLayering, InfoRouter, BuyerDecisionPath } from './types';
export interface InfoRouterValidationError {
    level: 'error' | 'warning';
    code: 'INFO_UNIT_ID_NOT_FOUND' | 'INFO_UNIT_ID_AMBIGUOUS';
    info_unit_id: string;
    source: string;
    referenced_by: string;
    message: string;
}
/**
 * Validate that every info_unit in info_router references a real source.
 * Returns blocking errors AND warnings.
 */
export declare function validateInfoRouterReferences(infoRouter: InfoRouter, anchorCard: AnchorCard, sellingPoints: SellingPointRanking, keywords: KeywordLayering, buyerDecision: BuyerDecisionPath): InfoRouterValidationError[];
//# sourceMappingURL=validateInfoRouter.d.ts.map
