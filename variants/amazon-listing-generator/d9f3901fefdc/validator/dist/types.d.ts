/**
 * Validator — Shared Types
 *
 * Input:  listing_pack.json + stage3_contract.json + rules.json
 * Output: validation_report.json
 */
export interface ListingPack {
    meta: {
        keyword: string;
        brand: string;
        generated_at: string;
    };
    title: string;
    item_highlights: string;
    bullet_points: {
        number: number;
        decision_label: string;
        body: string;
        char_count: number;
    }[];
    image_scripts: {
        image_id: string;
        content_goal: string;
        copy_candidate: string;
        visual_composition: string;
        designer_notes: string;
    }[];
    aplus_content: {
        strategy: string;
        modules: {
            module_id: string;
            content_blocks: string[];
        }[];
    };
    product_description: {
        html: string;
        plain_text: string;
    };
    backend_search_terms: string;
}
export interface Stage3Contract {
    meta: {
        keyword: string;
        brand: string;
    };
    global_constraints: {
        brand: string;
        banned_words: string[];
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
        };
        safe_connective_language: {
            allowed: string[];
            forbidden: string[];
        };
        differentiation_strategy: string;
    };
    verified_pool: {
        info_unit_id: string;
        content: string;
        type: string;
        evidence_score: number;
    }[];
    pending_pool: {
        info_unit_id: string;
        content: string;
        status: string;
    }[];
    forbidden_pool: {
        term_or_claim: string;
        reason: string;
        scope: string;
    }[];
    routing_table: {
        info_unit_id: string;
        content: string;
        type?: string;
        type_tags?: string[];
        title_role?: string | null;
        required_module: string | null;
        allowed_modules: string[];
        forbidden_modules: string[];
        evidence_score: number;
        priority: number;
    }[];
    module_contracts: {
        title: {
            required_info_units: string[];
            max_chars: number;
        };
        item_highlights: {
            required_info_units: string[];
            max_chars: number;
        };
        bullets: {
            module: string;
            required_info_units: string[];
            decision_label_hint?: string;
        }[];
        image_scripts: {
            module: string;
            required_info_units: string[];
        }[];
        aplus: {
            modules: {
                module: string;
                required_info_units: string[];
            }[];
        };
        product_description: {
            required_info_units: string[];
        };
        backend_search_terms: {
            max_bytes: number;
        };
    };
    validation_rules: {
        cross_module_checks: {
            check_id: string;
            name: string;
            severity: string;
        }[];
    };
}
export interface Rules {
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
export interface ValidationReport {
    meta: {
        generated_at: string;
        listing_keyword: string;
        listing_brand: string;
        rule_baseline: string;
    };
    summary: {
        total: number;
        passed: number;
        failed: number;
        warnings: number;
    };
    checks: CheckResult[];
    failed_items: FailedItem[];
}
export interface CheckResult {
    check_id: string;
    name: string;
    description: string;
    passed: boolean;
    severity: 'blocking' | 'warning';
    detail?: string;
    evidence?: string[];
}
export interface FailedItem {
    check_id: string;
    module: string;
    issue: string;
    found: string;
    suggestion: string;
}
