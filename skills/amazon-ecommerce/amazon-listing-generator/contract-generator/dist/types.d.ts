/**
 * Contract Generator — Type Definitions
 *
 * Input:  Phase 2 analysis JSON files
 * Output: Stage 3 Generation Contract (stage3_contract.json)
 */
export interface AnchorCard {
    product_identity: {
        product_name: string;
        variant_form: string;
        category_path: string[];
        cluster_id: string;
        variation_structure: Record<string, string[]>;
    };
    confirmed_hard_specs: ConfirmedSpec[];
    pending_verification: PendingSpec[];
    differentiation: {
        core_selling_point: string;
        supporting_points: string[];
        diff_axis_position: string;
        vs_competitor_statement?: string;
    };
    target_user_scenario: {
        user_profile: string;
        primary_scenario: string;
        secondary_scenarios: string[];
        purchase_motivation: string;
        excluded_scenarios: string[];
    };
    competition_boundary?: {
        direct_competitor_rules: string;
        weak_competitor_rules: string;
        excluded_product_types: string[];
        price_band: string;
        brand_tone: string;
    };
    brand_perspective?: {
        brand_story_angle?: string;
        tone_constraints?: string[];
        banned_words?: string[];
        visual_content_style?: string;
    };
}
export interface ConfirmedSpec {
    param_name: string;
    param_value: string;
    source: string[];
    confidence: 'high' | 'medium' | 'low';
    participate_in_competitor_matching: boolean;
}
export interface PendingSpec {
    param_name: string;
    ai_inferred_value: string;
    inference_basis: string;
    requires_user_confirmation: boolean;
}
export interface CompetitorGrading {
    p0_competitors: TieredCompetitor[];
    p1_competitors: TieredCompetitor[];
    p2_competitors: TieredCompetitor[];
    excluded: ExcludedProduct[];
    grading_rules_applied: string[];
}
export interface TieredCompetitor {
    asin: string;
    brand: string;
    title: string;
    product_fit_score: number;
    strategic_value_score: number;
    tier: 'P0' | 'P1' | 'P2';
    key_differences: string[];
    learning_value: string;
}
export interface ExcludedProduct {
    asin: string;
    title: string;
    exclusion_reason: string;
}
export interface ParameterMatrix {
    main_matrix: ParameterComparison[];
    reference_matrix: ParameterComparison[];
    risk_matrix: ParameterComparison[];
}
export interface ParameterComparison {
    param_name: string;
    our_value: string;
    p0_values: Record<string, string>;
    direction_rule: 'higher_better' | 'lower_better' | 'range_better' | 'match_better' | 'positional' | 'more_options_better' | 'context_dependent';
    result: 'advantage' | 'parity' | 'disadvantage' | 'differentiated' | 'unconfirmed' | 'not_applicable';
    buyer_importance: 'high' | 'medium' | 'low' | 'unknown';
    comprehensive_rating: 'core_selling_point' | 'supporting_point' | 'category_must_answer' | 'differentiation_path' | 'strategic_weakness' | 'pending_verification' | 'ignorable';
}
export interface SellingPointRanking {
    ranked_points: RankedSellingPoint[];
    category_must_answers: string[];
    strategic_weaknesses: string[];
}
export interface RankedSellingPoint {
    name: string;
    buyer_decision_weight: number;
    lead_magnitude: number;
    replication_difficulty: number;
    short_char_clarity: number;
    buyer_understanding: number;
    search_expression_value: number;
    evidence_strength: number;
    total_score: number;
    assigned_modules: string[];
}
export interface DifferentiationStatement {
    p0_positioning_map: Record<string, string>;
    battlefield_axes: string[];
    gap_axes: GapAxis[];
    strategy: 'frontal_surpass' | 'dimension_shift' | 'scene_exclusivity' | 'trust_clarity';
    internal_statement: string;
    external_safe_statement: string;
    anti_positioning: AntiPositioningRule[];
    statement_evidence: string[];
}
export interface GapAxis {
    axis: string;
    buyer_care: number;
    our_advantage: number;
    competitor_absence: number;
    passed_threshold: boolean;
}
export interface AntiPositioningRule {
    direction: string;
    reason: string;
}
export interface BuyerDecisionPath {
    decision_stages: DecisionStage[];
    purchase_triggers: BuyerSignal[];
    purchase_blockers: BuyerSignal[];
    trust_signals: BuyerSignal[];
    misuse_risks: BuyerSignal[];
    verification_contact_order: VerificationStep[];
    information_gaps: string[];
}
export interface DecisionStage {
    stage: 'click' | 'purchase' | 'hesitation';
    factors: string[];
}
export interface BuyerSignal {
    signal: string;
    importance: 'high' | 'medium' | 'low';
    downstream_action: string;
    bound_modules: string[];
    evidence_source: string;
    evidence_confidence: 'high' | 'medium' | 'low';
    related_info_unit_ids?: string[];
    review_evidence?: {
        independent_review_count: number;
        weighted_count?: number;
        recent_12m_count?: number;
        asin_coverage?: string;
    };
}
export interface VerificationStep {
    order: number;
    touchpoint: string;
    buyer_checks: string;
    evidence_source: string;
    confidence: 'high' | 'medium' | 'low';
}
export interface KeywordLayering {
    title_keywords: KeywordSlot[];
    highlights_keywords: KeywordSlot[];
    bullet_keywords: KeywordSlot[];
    backend_keywords: KeywordSlot[];
    forbidden_pool_keywords: string[];
}
export interface KeywordSlot {
    keyword: string;
    intent_level: 'highest' | 'attribute_long_tail' | 'scene_detail' | 'synonym_backfill';
    search_volume?: 'high' | 'medium' | 'low';
    assigned_module: string;
}
export interface InfoRouter {
    info_units: InfoUnit[];
    title_structure: TitleStructureRule;
    highlights_dedup_rules: string[];
}
export interface InfoUnit {
    info_unit_id: string;
    content: string;
    type_tags: string[];
    title_role?: string;
    default_allowed_modules: string[];
    default_forbidden_modules: string[];
    default_priority: number;
    evidence_score: number;
    buyer_importance: 'high' | 'medium' | 'low' | 'unknown';
}
export interface TitleStructureRule {
    required: string[];
    optional: string[];
    priority_order: string[];
    ad_slot_first_50_chars: string[];
}
export interface ComplianceRules {
    marketplace: string;
    rule_baseline_date: string;
    char_limits: {
        title: number;
        item_highlights: number;
        bullet_min: number;
        bullet_max: number;
        search_terms_bytes: number;
    };
    banned_content: string[];
    category_specific_bans: string[];
    required_disclaimers: string[];
}
export interface Stage3Contract {
    meta: ContractMeta;
    environment: ContractEnvironment;
    global_constraints: GlobalConstraints;
    verified_pool: VerifiedInfoUnit[];
    pending_pool: PendingInfoUnit[];
    forbidden_pool: ForbiddenEntry[];
    keyword_pool: KeywordUnit[];
    routing_table: RoutingEntry[];
    module_contracts: ModuleContracts;
    validation_rules: ValidationRules;
    compression_rules: CompressionRules;
    _warnings?: Array<{
        warning_code: string;
        info_unit_id: string;
        content: string;
        inferred_type: string;
        message: string;
    }>;
    _info_router_errors?: Array<{
        level: string;
        code: string;
        info_unit_id: string;
        source: string;
        referenced_by: string;
        message: string;
    }>;
}
export interface ContractMeta {
    version: string;
    generated_at: string;
    keyword: string;
    marketplace: string;
    brand: string;
    phase2_build_id: string;
    review_delta_applied: boolean;
    visual_delta_applied: boolean;
    type_inference_warnings?: number;
    info_router_validation?: {
        blocking_errors: number;
        warnings: number;
    };
}
export interface ContractEnvironment {
    marketplace: string;
    language: string;
    category_type: string;
    unit_system: 'imperial' | 'metric' | 'dual';
    variation_scope: {
        theme: string;
        values: string[];
    };
}
export interface GlobalConstraints {
    brand: string;
    brand_tone: string;
    banned_words: string[];
    compliance_red_lines: string[];
    anti_positioning: AntiPositioningRule[];
    char_limits: {
        title_max: number;
        highlights_max: number;
        bullet_min: number;
        bullet_max: number;
        search_terms_max_bytes: number;
    };
    evidence_gates: {
        title_core_differentiator: number;
        highlights: number;
        bullet_main: number;
        image_aplus_strong: number;
        spec_area_neutral: number;
    };
    safe_connective_language: {
        allowed: string[];
        forbidden: string[];
    };
    differentiation_strategy: string;
    differentiation_internal: string;
    differentiation_external_safe: string;
}
export interface VerifiedInfoUnit {
    info_unit_id: string;
    content: string;
    type: string;
    type_tags: string[];
    evidence_score: number;
    source: string[];
    buyer_importance: 'high' | 'medium' | 'low' | 'unknown';
    can_enter_frontend: boolean;
}
export interface PendingInfoUnit {
    info_unit_id: string;
    content: string;
    type: string;
    status: 'pending' | 'buyer_validated' | 'still_pending' | 'risk_detected';
    evidence_gap: string;
    verification_suggestion: string;
    affected_modules: string[];
    can_enter_frontend: boolean;
}
export interface KeywordUnit {
    info_unit_id: string;
    content: string;
    type: string;
    source: string;
    allowed_modules: string[];
    evidence_score: null;
    claim_status: 'non_claim_keyword';
}
export interface ForbiddenEntry {
    term_or_claim: string;
    reason: string;
    scope: 'all_modules' | 'frontend_only' | 'search_terms_only';
    module_override?: string[];
}
export interface RoutingEntry {
    info_unit_id: string;
    content: string;
    type: string;
    type_tags: string[];
    title_role: string | null;
    allowed_modules: string[];
    required_module: string | null;
    forbidden_modules: string[];
    priority: number;
    compression_rank: 'cannot_delete' | 'delete_last' | 'delete_early' | 'conditional';
    compression_condition?: string;
    evidence_score: number;
    buyer_decision_binding: 'purchase_trigger' | 'purchase_blocker' | 'trust_signal' | 'misuse_risk' | null;
    decision_evidence_tier?: 'review_sufficient' | 'review_limited' | 'q_and_a' | 'competitor_consensus' | 'listing_only' | 'product_fact' | 'unknown';
    decision_evidence_confidence?: 'high' | 'medium' | 'low';
    review_support_count?: number;
    review_weighted_count?: number;
    review_recent_12m_count?: number;
    variant_scope?: 'shared' | 'variant_specific' | 'variant_label';
}
export interface ModuleContracts {
    title: ModuleContract;
    item_highlights: ModuleContract;
    bullets: ModuleContract[];
    image_scripts: ModuleContract[];
    aplus: APlusContracts;
    product_description: ModuleContract;
    backend_search_terms: ModuleContract;
}
export interface ModuleContract {
    module: string;
    purpose: string;
    required_info_units: string[];
    forbidden_info_units: string[];
    evidence_min: number;
    max_chars?: number;
    min_chars?: number;
    max_bytes?: number;
    tone: string;
    format?: string;
    fallback_if_missing: string;
    decision_label_hint?: string;
    label_source?: string;
    buyer_signal_binding?: {
        signal_type: 'purchase_trigger' | 'purchase_blocker' | 'trust_signal' | 'misuse_risk';
        signal_description: string;
    };
}
export interface APlusContracts {
    strategy: string;
    recommended_modules: string[];
    modules: ModuleContract[];
}
export interface ValidationRules {
    cross_module_checks: ValidationCheck[];
    claim_evidence_rules: ClaimEvidenceRule[];
}
export interface ValidationCheck {
    check_id: string;
    name: string;
    rule: string;
    severity: 'blocking' | 'warning' | 'info';
    modules_involved: string[];
    auto_fix?: string;
}
export interface ClaimEvidenceRule {
    claim_type: string;
    title_min_evidence: number;
    highlights_min_evidence: number;
}
export interface CompressionRules {
    title_compression_order: string[];
    highlights_compression_order: string;
    bullet_compression_order: string;
    search_terms_optimization: string;
    cannot_delete: string[];
    delete_first: string[];
    title_exception: string;
}
//# sourceMappingURL=types.d.ts.map
