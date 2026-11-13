/** Delta Applier — Shared Types */

export interface Stage3Contract {
  meta: ContractMeta;
  verified_pool: VerifiedInfoUnit[];
  pending_pool: PendingInfoUnit[];
  forbidden_pool: ForbiddenEntry[];
  routing_table: RoutingEntry[];
  module_contracts: any;
}

export interface ContractMeta {
  version: string;
  generated_at: string;
  keyword: string;
  marketplace: string;
  brand: string;
  review_delta_applied: boolean;
  visual_delta_applied: boolean;
  review_delta_id?: string;
  visual_delta_id?: string;
  phase2_build_id?: string;
  affected_modules?: string[];
}

export interface VerifiedInfoUnit {
  info_unit_id: string;
  content: string;
  type: string;
  type_tags: string[];
  evidence_score: number;
  source: string[];
  buyer_importance: string;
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
  compression_rank: string;
  evidence_score: number;
}

// ─── Review Delta Contract ───────────────────────────────────────

export interface ReviewDeltaContract {
  meta: {
    version: string;
    base_contract_id: string;
    delta_source: string;
    generated_at: string;
    review_scope: {
      p0_asin_count: number;
      total_reviews: number;
      english_reviews_used: number;
      recent_12m_reviews: number;
    };
    confidence: 'high' | 'medium' | 'low';
  };
  signal_summary: {
    upgraded_decision_factors: Array<{ factor: string; old_importance: string; new_importance: string; reason: string }>;
    downgraded_decision_factors: string[];
    new_purchase_triggers: string[];
    new_purchase_blockers: string[];
    new_misuse_risks: string[];
    buyer_language_terms: string[];
    risk_flags: string[];
  };
  routing_table_updates: Array<{
    op: 'add' | 'modify' | 'remove';
    info_unit_id: string;
    pool_target?: 'verified_pool' | 'keyword_pool' | 'buyer_language_pool';
    content?: string;
    safe_expression?: string;
    type?: string;
    type_tags?: string[];
    allowed_modules?: string[];
    forbidden_modules?: string[];
    priority?: number;
    source_summary?: { review_count: number; asin_coverage: string; rating_distribution: string; recency: string };
    confidence?: 'high' | 'medium' | 'low';
  }>;
  module_contract_patches: Array<{
    op: 'replace' | 'append' | 'remove';
    path: string;
    value?: string[] | string;
    reason?: string;
    source_signal_id?: string;
  }>;
  pending_pool_updates: Array<{
    info_unit_id: string;
    old_status: string;
    new_status: 'buyer_validated' | 'still_pending' | 'risk_detected';
    reason: string;
    evidence_score_delta?: number;
  }>;
  forbidden_pool_updates: Array<{
    op: 'add' | 'remove';
    term_or_claim: string;
    reason?: string;
    scope?: 'all_modules' | 'frontend_only' | 'search_terms_only';
  }>;
  affected_modules: Array<{
    module: string;
    priority: 'high' | 'medium' | 'low';
    change_type: string;
    reason: string;
  }>;
  validation_requirements: string[];
}

export interface DeltaResult {
  success: boolean;
  contract: Stage3Contract;
  applied: {
    routing_updates: number;
    module_patches: number;
    pool_updates: number;
    forbidden_updates: number;
  };
  skipped: Array<{ op: string; target: string; reason: string }>;
  errors: string[];
}

export interface VisualDeltaContract {
  meta: { version: string; base_listing_pack: string; scope: string; source: string };
  visual_competitor_map: Array<{ asin: string; main_image_pattern: string; secondary_image_patterns: string[]; aplus_patterns: string[]; visual_strengths: string[]; visual_weaknesses: string[]; confidence: string }>;
  visual_homogeneity_axes: Array<{ axis: string; p0_coverage: string; risk: string; recommendation: string }>;
  visual_gap_axes: Array<{ gap: string; buyer_value: string; related_info_units: string[]; recommendation: string; evidence_status: string }>;
  visual_delta_patches: Array<{ op: 'modify' | 'append'; path: string; value?: string; old_value?: string; reason: string }>;
  anchor_card_opportunity_updates: Array<{ opportunity_type: string; content: string; suggested_action: string; affected_modules: string[] }>;
  content_feedback_to_contract: Array<{ issue: string; affected_module: string; recommendation: string; severity: string; requires_stage2_review: boolean }>;
}
