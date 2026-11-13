/**
 * buildModuleContracts.ts
 *
 * Generates module-level contracts for all 7 listing modules.
 * Each contract tells Phase 3 exactly:
 *   - purpose: what this module must achieve for the buyer
 *   - required_info_units: info that MUST appear here
 *   - forbidden_info_units: info that MUST NOT appear here
 *   - evidence_min: minimum evidence score for claims here
 *   - format / tone / char constraints
 */
import { SellingPointRanking, DifferentiationStatement, BuyerDecisionPath, KeywordLayering, InfoRouter, ModuleContracts, RoutingEntry } from './types';
export declare function buildModuleContracts(sellingPoints: SellingPointRanking, diff: DifferentiationStatement, buyerDecision: BuyerDecisionPath, keywords: KeywordLayering, infoRouter: InfoRouter, routingTable: RoutingEntry[]): ModuleContracts;
//# sourceMappingURL=buildModuleContracts.d.ts.map
