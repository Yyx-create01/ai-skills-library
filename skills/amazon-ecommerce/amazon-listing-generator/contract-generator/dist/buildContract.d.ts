/**
 * buildContract.ts — Orchestrator
 *
 * Reads Phase 2 JSON input files, calls all builders, assembles Stage3Contract.
 *
 * Input files (in data/contract-inputs/):
 *   anchor_card.json
 *   competitor_grading.json
 *   parameter_matrix.json
 *   selling_point_ranking.json
 *   differentiation_statement.json
 *   buyer_decision_path.json
 *   keyword_layering.json
 *   info_router.json
 *   compliance_rules.json
 *
 * Output:
 *   stage3_contract.json — the sole input to Phase 3
 */
import { AnchorCard, CompetitorGrading, ParameterMatrix, SellingPointRanking, DifferentiationStatement, BuyerDecisionPath, KeywordLayering, InfoRouter, ComplianceRules, Stage3Contract } from './types';
export interface ContractInputs {
    anchorCard: AnchorCard;
    competitorGrading: CompetitorGrading;
    parameterMatrix: ParameterMatrix;
    sellingPointRanking: SellingPointRanking;
    differentiationStatement: DifferentiationStatement;
    buyerDecisionPath: BuyerDecisionPath;
    keywordLayering: KeywordLayering;
    infoRouter: InfoRouter;
    complianceRules: ComplianceRules;
}
export declare function buildContract(inputs: ContractInputs, keyword: string, marketplace: string): Stage3Contract;
/**
 * Load Phase 2 inputs — supports TWO formats:
 *
 *   Format A: Single phase2_output.json
 *     { _meta: {...}, anchor_card: {...}, competitor_grading: {...}, ... }
 *
 *   Format B: Directory of 9 separate JSONs
 *     anchor_card.json, competitor_grading.json, parameter_matrix.json, ...
 */
export declare function loadInputs(inputPath: string): ContractInputs;
/**
 * Validate the generated contract against the JSON Schema
 */
export declare function validateContract(contract: Stage3Contract): {
    valid: boolean;
    errors: string[];
};
//# sourceMappingURL=buildContract.d.ts.map
