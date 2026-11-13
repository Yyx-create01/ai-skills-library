/**
 * buildPools.ts
 *
 * Generates the three information pools from Phase 2 analysis outputs:
 *   - verified_pool:  info that CAN safely enter frontend content
 *   - pending_pool:   info that buyers care about but lacks sufficient evidence
 *   - forbidden_pool: info/claims/terms that MUST NOT appear in any module
 *
 * Pool assignment rules:
 *   evidence_score >= 6 + source_count >= 2 → verified_pool
 *   evidence_score >= 4 OR buyer_importance == 'high' → pending_pool
 *   type == 'risk_claim' AND evidence < 6                 → forbidden_pool
 *   type == 'promo_or_subjective'                         → forbidden_pool
 *   ANY anti-positioning direction match                  → forbidden_pool
 *   AI inference (source contains '[AI推测]')              → pending_pool ONLY
 */
import { AnchorCard, ParameterMatrix, SellingPointRanking, DifferentiationStatement, KeywordLayering, ComplianceRules, InfoRouter, VerifiedInfoUnit, PendingInfoUnit, ForbiddenEntry, KeywordUnit } from './types';
/** Warning emitted when Contract Generator has to infer (not read) an info unit's type */
export interface TypeInferenceWarning {
    warning_code: 'TYPE_INFERRED';
    info_unit_id: string;
    content: string;
    inferred_type: string;
    message: string;
}
export declare function getWarnings(): TypeInferenceWarning[];
export declare function clearWarnings(): void;
export declare function buildVerifiedPool(anchor: AnchorCard, paramMatrix: ParameterMatrix, sellingPoints: SellingPointRanking, keywords: KeywordLayering, infoRouter?: InfoRouter): VerifiedInfoUnit[];
export declare function buildPendingPool(anchor: AnchorCard, paramMatrix: ParameterMatrix, sellingPoints: SellingPointRanking, infoRouter?: InfoRouter): PendingInfoUnit[];
export declare function buildForbiddenPool(diff: DifferentiationStatement, keywords: KeywordLayering, compliance: ComplianceRules, anchor: AnchorCard): ForbiddenEntry[];
export declare function buildKeywordPool(keywords: KeywordLayering): KeywordUnit[];
//# sourceMappingURL=buildPools.d.ts.map
