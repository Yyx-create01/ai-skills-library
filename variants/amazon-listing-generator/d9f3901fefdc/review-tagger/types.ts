/**
 * review-tagger/types.ts — Shared type definitions
 *
 * Defines the 12-dimension listing tag schema, tagged review structure,
 * and the ReviewStats output contract that feeds Phase 2.5 Step B.
 */

// ═══════════════════════════════════════════════════════════════
// 12-Dimension Listing Tag Schema
// ═══════════════════════════════════════════════════════════════

export interface ListingTagSchema {
  /** Material quality assessment */
  quality_material:     '优秀' | '良好' | '一般' | '差' | '未提及';
  /** Workmanship / build quality */
  quality_workmanship:  '精细' | '一般' | '粗糙' | '未提及';
  /** Durability / longevity */
  quality_durability:   '耐用' | '一般' | '易坏' | '未提及';
  /** Overall function satisfaction vs expectations */
  function_satisfaction: '超出预期' | '符合预期' | '低于预期' | '未提及';
  /** User-mentioned specific feature / function (free text, short) */
  function_specific:    string;
  /** Ease of use / installation */
  experience_ease:      '简单' | '适中' | '困难' | '未提及';
  /** Price perception */
  experience_price:     '超值' | '合理' | '偏贵' | '未提及';
  /** Competitor comparison — brand name or "无" */
  competitor_comparison: string;
  /** Repurchase / recommendation intent */
  repurchase_intent:    '会复购' | '可能' | '不会' | '未提及';
  /** Primary usage scenario */
  scenario_usage:       string;
  /** Overall sentiment classification (may differ from star rating) */
  sentiment_overall:    '强烈推荐' | '推荐' | '中立' | '不推荐' | '强烈不推荐';
  /** Information value score 1-20 (higher = more useful for analysis) */
  info_value_score:     number;
}

// ═══════════════════════════════════════════════════════════════
// Tagged Review — extends normalized review with tags
// ═══════════════════════════════════════════════════════════════

export interface TaggedReview {
  asin: string;
  review_title: string;
  review_text: string;
  rating: number;
  review_date: string;
  verified_purchase: boolean;
  vine: boolean;
  helpful_votes: number;
  marketplace: string;
  _meta: {
    time_bucket: 'recent_12m' | 'mid_13_24m' | 'older_24m_plus';
    time_weight: number;
    helpful_weight: number;
    combined_weight: number;
    sentiment: 'positive' | 'neutral' | 'negative';
  };
  tags: ListingTagSchema;
}

// ═══════════════════════════════════════════════════════════════
// ReviewStats — output contract for Phase 2.5 Step B
// ═══════════════════════════════════════════════════════════════

export interface ReviewStats {
  meta: ReviewStatsMeta;
  rating_distribution: Record<string, number>;
  sentiment_counts: Record<string, number>;
  dimensional_stats: Record<string, Record<string, number>>;
  top_tags: Record<string, number>;
  weighted_stats: DimensionWeightedStat[];
  buyer_language_candidates: BuyerLanguageCandidate[];
  risk_signals: RiskSignal[];
  tag_completeness: Record<string, TagCompleteness>;
}

export interface ReviewStatsMeta {
  total_reviews: number;
  tagged_reviews: number;
  untagged_reviews: number;
  asin_count: number;
  asin_list: string[];
  date_range: { earliest: string; latest: string };
  generated_at: string;
}

export interface DimensionWeightedStat {
  dimension: string;
  value: string;
  raw_count: number;
  weighted_count: number;
  asin_coverage: string;
  rating_distribution: string;
  recent_12m_count: number;
  mid_13_24m_count: number;
  older_24m_count: number;
  confidence: 'high' | 'medium' | 'low' | 'product_specific';
}

export interface BuyerLanguageCandidate {
  dimension: string;
  value: string;
  count: number;
  safe_expression: string;
  allowed_modules: string[];
  confidence: 'high' | 'medium' | 'low';
}

export interface RiskSignal {
  dimension: string;
  value: string;
  count: number;
  weighted_count: number;
  severity: 'high' | 'medium' | 'low';
  description: string;
  affected_dimension: string;
}

export interface TagCompleteness {
  total: number;
  missing: number;
  fill_rate: number;
}

// ═══════════════════════════════════════════════════════════════
// Tag Validation
// ═══════════════════════════════════════════════════════════════

export interface TagValidationReport {
  valid: boolean;
  total_reviews: number;
  valid_reviews: number;
  invalid_reviews: number;
  errors: TagValidationError[];
  warnings: string[];
  dimension_completeness: Record<string, TagCompleteness>;
}

export interface TagValidationError {
  review_index: number;
  asin: string;
  field: string;
  issue: string;
  value?: string;
}

// ═══════════════════════════════════════════════════════════════
// Tagging prompt config (used by CLI help, referenced by SKILL.md)
// ═══════════════════════════════════════════════════════════════

export const TAG_DIMENSIONS = [
  { key: 'quality_material',     type: 'enum',   values: ['优秀', '良好', '一般', '差', '未提及'] },
  { key: 'quality_workmanship',  type: 'enum',   values: ['精细', '一般', '粗糙', '未提及'] },
  { key: 'quality_durability',   type: 'enum',   values: ['耐用', '一般', '易坏', '未提及'] },
  { key: 'function_satisfaction',type: 'enum',   values: ['超出预期', '符合预期', '低于预期', '未提及'] },
  { key: 'function_specific',    type: 'text',   values: [] },
  { key: 'experience_ease',      type: 'enum',   values: ['简单', '适中', '困难', '未提及'] },
  { key: 'experience_price',     type: 'enum',   values: ['超值', '合理', '偏贵', '未提及'] },
  { key: 'competitor_comparison',type: 'text',   values: [] },
  { key: 'repurchase_intent',    type: 'enum',   values: ['会复购', '可能', '不会', '未提及'] },
  { key: 'scenario_usage',       type: 'text',   values: [] },
  { key: 'sentiment_overall',    type: 'enum',   values: ['强烈推荐', '推荐', '中立', '不推荐', '强烈不推荐'] },
  { key: 'info_value_score',     type: 'number', values: [] },
] as const;

/** Dimensions useful for buyer language extraction (free-text fields) */
export const TEXT_DIMENSIONS = ['function_specific', 'scenario_usage', 'competitor_comparison'];

/** Enum dimensions where "未提及" counts as missing signal */
export const ENUM_DIMENSIONS = TAG_DIMENSIONS
  .filter(d => d.type === 'enum')
  .map(d => d.key);
