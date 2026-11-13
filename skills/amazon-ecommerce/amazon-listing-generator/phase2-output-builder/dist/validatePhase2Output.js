"use strict";
/**
 * validatePhase2Output.ts
 *
 * Validates a phase2_output.json against structural requirements.
 * Errors here must be fixed BEFORE passing to Contract Generator.
 */
var __createBinding = (this && this.__createBinding) || (Object.create ? (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    var desc = Object.getOwnPropertyDescriptor(m, k);
    if (!desc || ("get" in desc ? !m.__esModule : desc.writable || desc.configurable)) {
      desc = { enumerable: true, get: function() { return m[k]; } };
    }
    Object.defineProperty(o, k2, desc);
}) : (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    o[k2] = m[k];
}));
var __setModuleDefault = (this && this.__setModuleDefault) || (Object.create ? (function(o, v) {
    Object.defineProperty(o, "default", { enumerable: true, value: v });
}) : function(o, v) {
    o["default"] = v;
});
var __importStar = (this && this.__importStar) || (function () {
    var ownKeys = function(o) {
        ownKeys = Object.getOwnPropertyNames || function (o) {
            var ar = [];
            for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) ar[ar.length] = k;
            return ar;
        };
        return ownKeys(o);
    };
    return function (mod) {
        if (mod && mod.__esModule) return mod;
        var result = {};
        if (mod != null) for (var k = ownKeys(mod), i = 0; i < k.length; i++) if (k[i] !== "default") __createBinding(result, mod, k[i]);
        __setModuleDefault(result, mod);
        return result;
    };
})();
Object.defineProperty(exports, "__esModule", { value: true });
exports.validatePhase2Output = validatePhase2Output;
const fs = __importStar(require("fs"));
function validatePhase2Output(filePath) {
    const errors = [];
    const warnings = [];
    if (!fs.existsSync(filePath)) {
        return { valid: false, errors: [`File not found: ${filePath}`], warnings: [], stats: emptyStats() };
    }
    let data;
    try {
        data = JSON.parse(fs.readFileSync(filePath, 'utf-8'));
    }
    catch (e) {
        return { valid: false, errors: [`Invalid JSON: ${e.message}`], warnings: [], stats: emptyStats() };
    }
    // ── Required top-level keys ──
    const requiredKeys = [
        '_meta', 'anchor_card', 'competitor_grading', 'parameter_matrix',
        'selling_point_ranking', 'differentiation_statement', 'buyer_decision_path',
        'keyword_layering', 'info_router', 'compliance_rules',
    ];
    for (const key of requiredKeys) {
        if (!data[key])
            errors.push(`Missing required section: ${key}`);
    }
    // ── _meta ──
    if (data._meta) {
        if (!data._meta.keyword)
            errors.push('_meta.keyword is required');
        if (!data._meta.brand)
            errors.push('_meta.brand is required');
        if (!data._meta.marketplace)
            warnings.push('_meta.marketplace missing — defaulting to amazon.com');
    }
    // ── anchor_card ──
    const ac = data.anchor_card;
    if (ac) {
        if (!ac.product_identity?.product_name)
            errors.push('anchor_card.product_identity.product_name is required');
        if (!ac.confirmed_hard_specs || ac.confirmed_hard_specs.length === 0)
            errors.push('anchor_card.confirmed_hard_specs must have at least 1 entry');
        if (!ac.target_user_scenario?.excluded_scenarios || ac.target_user_scenario.excluded_scenarios.length === 0) {
            errors.push('anchor_card.target_user_scenario.excluded_scenarios must have at least 1 entry');
        }
    }
    // ── competitor_grading ──
    const cg = data.competitor_grading;
    if (cg) {
        if (!cg.p0_competitors || cg.p0_competitors.length === 0)
            errors.push('competitor_grading.p0_competitors must have at least 1 entry');
        if (!cg.grading_rules_applied || cg.grading_rules_applied.length === 0)
            warnings.push('competitor_grading.grading_rules_applied is empty');
    }
    // ── parameter_matrix ──
    const pm = data.parameter_matrix;
    if (pm && (!pm.main_matrix || pm.main_matrix.length === 0)) {
        errors.push('parameter_matrix.main_matrix must have at least 1 row');
    }
    // ── differentiation_statement ──
    const ds = data.differentiation_statement;
    if (ds) {
        const validStrategies = ['frontal_surpass', 'dimension_shift', 'scene_exclusivity', 'trust_clarity'];
        if (!validStrategies.includes(ds.strategy))
            errors.push(`differentiation_statement.strategy must be one of: ${validStrategies.join(', ')}`);
        if (!ds.anti_positioning || ds.anti_positioning.length === 0)
            errors.push('differentiation_statement.anti_positioning must have at least 1 rule');
    }
    // ── info_router ──
    const ir = data.info_router;
    if (ir && (!ir.info_units || ir.info_units.length === 0)) {
        errors.push('info_router.info_units must have at least 1 entry');
    }
    // ── compliance_rules ──
    const cr = data.compliance_rules;
    if (cr) {
        if (!cr.rule_baseline_date)
            errors.push('compliance_rules.rule_baseline_date is required');
        if (!cr.banned_content || cr.banned_content.length === 0)
            warnings.push('compliance_rules.banned_content is empty');
    }
    // ── Stats ──
    const stats = {
        anchor_specs: ac?.confirmed_hard_specs?.length || 0,
        competitor_p0: cg?.p0_competitors?.length || 0,
        competitor_excluded: cg?.excluded?.length || 0,
        param_rows: pm?.main_matrix?.length || 0,
        selling_points: data.selling_point_ranking?.ranked_points?.length || 0,
        anti_positioning: ds?.anti_positioning?.length || 0,
        info_units: ir?.info_units?.length || 0,
        keyword_backend: data.keyword_layering?.backend_keywords?.length || 0,
        keyword_forbidden: data.keyword_layering?.forbidden_pool_keywords?.length || 0,
    };
    return {
        valid: errors.length === 0,
        errors,
        warnings,
        stats,
    };
}
function emptyStats() {
    return { anchor_specs: 0, competitor_p0: 0, competitor_excluded: 0, param_rows: 0, selling_points: 0, anti_positioning: 0, info_units: 0, keyword_backend: 0, keyword_forbidden: 0 };
}
