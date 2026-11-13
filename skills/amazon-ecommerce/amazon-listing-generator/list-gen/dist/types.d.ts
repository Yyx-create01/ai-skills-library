/**
 * Listing Generator — Type Definitions
 *
 * Read-only from Stage 3 Contract. NEVER introduces new info units.
 */
export interface Stage3Contract {
    meta: {
        version: string;
        generated_at: string;
        keyword: string;
        marketplace: string;
        brand: string;
    };
    environment: {
        marketplace: string;
        language: string;
        category_type: string;
        unit_system: string;
        variation_scope: {
            theme: string;
            values: string[];
        };
    };
    global_constraints: GlobalConstraints;
    verified_pool: VerifiedInfoUnit[];
    pending_pool: PendingInfoUnit[];
    forbidden_pool: ForbiddenEntry[];
    routing_table: RoutingEntry[];
    module_contracts: ModuleContracts;
    validation_rules: ValidationRules;
    compression_rules: CompressionRules;
}
export interface GlobalConstraints {
    brand: string;
    brand_tone: string;
    banned_words: string[];
    compliance_red_lines: string[];
    anti_positioning: {
        direction: string;
        reason: string;
    }[];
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
}
export interface PendingInfoUnit {
    info_unit_id: string;
    content: string;
    type: string;
    status: string;
    evidence_gap: string;
    verification_suggestion: string;
    affected_modules: string[];
    can_enter_frontend: boolean;
}
export interface ForbiddenEntry {
    term_or_claim: string;
    reason: string;
    scope: 'all_modules' | 'frontend_only' | 'search_terms_only';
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
    evidence_score: number;
    buyer_decision_binding?: 'purchase_trigger' | 'purchase_blocker' | 'trust_signal' | 'misuse_risk' | null;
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
    aplus: {
        strategy: string;
        recommended_modules: string[];
        modules: ModuleContract[];
    };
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
    fallback_if_missing?: string;
    decision_label_hint?: string;
}
export interface ValidationRules {
    cross_module_checks: {
        check_id: string;
        name: string;
        rule: string;
        severity: string;
        modules_involved: string[];
        auto_fix?: string;
    }[];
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
export interface ListingPack {
    meta: {
        generated_at: string;
        contract_version: string;
        keyword: string;
        brand: string;
    };
    title: string;
    item_highlights: string;
    bullet_points: BulletPoint[];
    image_scripts: ImageScript[];
    aplus_content: APlusContent;
    product_description: ProductDescription;
    backend_search_terms: string;
    variant_mode: 'single' | 'multi';
    variant_axis?: string;
    variant_children?: VariantChild[];
    variant_shared_note?: string;
    validation_report: ValidationReport;
    compression_log: CompressionLogEntry[];
    traceability_table: TraceabilityEntry[];
    pending_verification_list: PendingVerificationItem[];
    title_cn?: string;
    item_highlights_cn?: string;
    bullet_points_cn?: BulletPoint[];
    description_cn?: string;
    image_scripts_cn?: {
        image_id: string;
        content_goal: string;
        visual_goal: string;
        visual_composition?: string;
        copy_density?: string;
        copy_candidate?: string;
        brand_style?: string;
        avoid_pattern?: string;
        proof_needed?: string;
        designer_notes?: string;
    }[];
    aplus_content_cn?: {
        module_id: string;
        module_type?: string;
        purpose: string;
        visual_layout?: string;
        content_blocks?: string[];
        summary?: string;
    }[];
    validation_report_cn?: {
        check_id: string;
        name: string;
        passed: boolean;
        detail: string;
    }[];
}
export interface VariantChild {
    variant_value: string;
    variant_label: string;
    title: string;
    bullet_overrides: Record<string, string>;
    image_overrides: Record<string, string>;
}
export interface BulletPoint {
    number: number;
    decision_label: string;
    body: string;
    char_count: number;
}
export interface ImageScript {
    image_id: string;
    content_goal: string;
    visual_goal: string;
    visual_composition: string;
    copy_density: 'none' | 'minimal_label' | 'infographic';
    copy_candidate: string;
    brand_style: string;
    avoid_pattern: string;
    proof_needed: string;
    designer_notes: string;
}
export interface APlusContent {
    strategy: string;
    modules: APlusModule[];
}
export interface APlusModule {
    module_id: string;
    purpose: string;
    visual_layout: string;
    content_blocks: string[];
    image_direction: string;
}
export interface ProductDescription {
    html: string;
    plain_text: string;
}
export interface ValidationReport {
    checks: ValidationCheckResult[];
    all_passed: boolean;
    blocking_failures: number;
}
export interface ValidationCheckResult {
    check_id: string;
    name: string;
    passed: boolean;
    severity: string;
    detail?: string;
}
export interface CompressionLogEntry {
    module: string;
    original_chars: number;
    compressed_chars: number;
    action: string;
    items_removed: string[];
    items_migrated: {
        item: string;
        from: string;
        to: string;
    }[];
}
export interface TraceabilityEntry {
    info_unit_id: string;
    content: string;
    appears_in_modules: string[];
    contract_source: 'verified_pool' | 'pending_pool';
    evidence_level: number;
}
export interface PendingVerificationItem {
    info_unit_id: string;
    content: string;
    evidence_gap: string;
    suggestion: string;
}
