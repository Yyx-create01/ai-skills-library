/** Review Normalizer — Shared Types */
export interface RawReviewRow {
    asin: string;
    customer_id: string;
    title: string;
    body: string;
    rating: string;
    reviewer_name: string;
    verified_purchase: string;
    vine: string;
    helpful_count: string;
    review_date: string;
    marketplace: string;
    collected_at: string;
    batch_id: string;
    notes: string;
}
export interface NormalizedReview {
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
    source: {
        customer_id: string;
        reviewer_name: string;
        collected_at: string;
        batch_id: string;
        notes: string;
    };
}
export interface ImportReport {
    status: 'success' | 'partial' | 'failed';
    total_rows: number;
    valid_reviews: number;
    invalid_reviews: number;
    asin_count: number;
    asin_list: string[];
    rating_distribution: {
        positive_4_5: number;
        neutral_3: number;
        negative_1_2: number;
    };
    verified_purchase_count: number;
    vine_count: number;
    recent_12m_count: number;
    mid_13_24m_count: number;
    older_24m_count: number;
    warnings: string[];
    invalid_details: Array<{
        row: number;
        reason: string;
        data: string;
    }>;
}
export interface NormalizerConfig {
    /** Reference date for time bucketing (default: now) */
    referenceDate?: Date;
    /** Minimum body length to consider valid */
    minBodyLength?: number;
    /** Path to input file (.xlsx or .csv) */
    inputPath: string;
}
