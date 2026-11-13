/**
 * buildRoutingTable.ts
 *
 * Generates the routing_table from Phase 2 analysis.
 * Each info_unit gets assigned:
 *   - allowed_modules: which frontend modules this info can appear in
 *   - required_module:  if this info MUST appear in exactly one module
 *   - forbidden_modules: which modules this info CANNOT appear in
 *   - priority:         fill order priority (0-10)
 *   - compression_rank: survival priority when trimming for char limits
 *
 * Routing logic derives from:
 *   info_router.json  → 17-tag type system + default placement rules
 *   selling_point_ranking.json → priority scores + module assignments
 *   keyword_layering.json → module assignments for search terms
 *   buyer_decision_path.json → signal → module bindings
 */
import { VerifiedInfoUnit, PendingInfoUnit, SellingPointRanking, KeywordLayering, InfoRouter, BuyerDecisionPath, RoutingEntry } from './types';
export declare function buildRoutingTable(verifiedPool: VerifiedInfoUnit[], pendingPool: PendingInfoUnit[], sellingPoints: SellingPointRanking, keywords: KeywordLayering, infoRouter: InfoRouter, buyerDecision: BuyerDecisionPath): RoutingEntry[];
//# sourceMappingURL=buildRoutingTable.d.ts.map
