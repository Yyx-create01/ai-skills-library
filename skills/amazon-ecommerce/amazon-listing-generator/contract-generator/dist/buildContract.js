"use strict";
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
exports.buildContract = buildContract;
exports.loadInputs = loadInputs;
exports.validateContract = validateContract;
const fs = __importStar(require("fs"));
const path = __importStar(require("path"));
const buildPools_1 = require("./buildPools");
const validateInfoRouter_1 = require("./validateInfoRouter");
const buildRoutingTable_1 = require("./buildRoutingTable");
const buildModuleContracts_1 = require("./buildModuleContracts");
const buildValidationRules_1 = require("./buildValidationRules");
const buildCompressionRules_1 = require("./buildCompressionRules");
function buildContract(inputs, keyword, marketplace) {
    const now = new Date().toISOString();
    const brand = inputs.anchorCard.product_identity.product_name.split(' ')[0] || '';
    // ── C6: Validate info_router cross-references BEFORE building pools ──
    const routerErrors = (0, validateInfoRouter_1.validateInfoRouterReferences)(inputs.infoRouter, inputs.anchorCard, inputs.sellingPointRanking, inputs.keywordLayering, inputs.buyerDecisionPath);
    const blockingRouterErrors = routerErrors.filter(e => e.level === 'error');
    const warningRouterErrors = routerErrors.filter(e => e.level === 'warning');
    // ── Build pools ──
    // Pass infoRouter so declared types are used (not keyword-guessed)
    const verifiedPool = (0, buildPools_1.buildVerifiedPool)(inputs.anchorCard, inputs.parameterMatrix, inputs.sellingPointRanking, inputs.keywordLayering, inputs.infoRouter);
    // Collect type-inference warnings (TYPE_INFERRED = keyword fallback was used)
    const typeWarnings = (0, buildPools_1.getWarnings)();
    (0, buildPools_1.clearWarnings)();
    const pendingPool = (0, buildPools_1.buildPendingPool)(inputs.anchorCard, inputs.parameterMatrix, inputs.sellingPointRanking, inputs.infoRouter);
    const forbiddenPool = (0, buildPools_1.buildForbiddenPool)(inputs.differentiationStatement, inputs.keywordLayering, inputs.complianceRules, inputs.anchorCard);
    const keywordPool = (0, buildPools_1.buildKeywordPool)(inputs.keywordLayering);
    // ── Build routing table ──
    const routingTable = (0, buildRoutingTable_1.buildRoutingTable)(verifiedPool, pendingPool, inputs.sellingPointRanking, inputs.keywordLayering, inputs.infoRouter, inputs.buyerDecisionPath);
    // ── Build module contracts ──
    const moduleContracts = (0, buildModuleContracts_1.buildModuleContracts)(inputs.sellingPointRanking, inputs.differentiationStatement, inputs.buyerDecisionPath, inputs.keywordLayering, inputs.infoRouter, routingTable);
    // ── Reverse pass: ensure required_info_units have their modules in allowed_modules ──
    // Prevents Validator C000 "REQUIRED_INFO_UNIT_NOT_ALLOWED_IN_MODULE" failures
    const ensureModuleAllowed = function (infoUnitId, moduleName) {
        const entry = routingTable.find(function (r) { return r.info_unit_id === infoUnitId; });
        if (entry && !entry.allowed_modules.includes(moduleName)) {
            entry.allowed_modules.push(moduleName);
        }
    };
    // Scan all module_contracts for required_info_units
    const allModuleContracts = [
        { name: 'title', mc: moduleContracts.title },
        { name: 'item_highlights', mc: moduleContracts.item_highlights },
        ...moduleContracts.bullets.map(function (b, i) { return { name: 'bullet_' + (i + 1), mc: b }; }),
        ...moduleContracts.image_scripts.map(function (s, i) { return { name: 'image_' + (i + 1), mc: s }; }),
        { name: 'product_description', mc: moduleContracts.product_description },
        { name: 'backend_search_terms', mc: moduleContracts.backend_search_terms },
    ];
    for (const { name, mc } of allModuleContracts) {
        if (!mc || !mc.required_info_units)
            continue;
        for (const id of mc.required_info_units) {
            ensureModuleAllowed(id, name);
        }
    }
    // A+ modules
    if (moduleContracts.aplus?.modules) {
        for (let ai = 0; ai < moduleContracts.aplus.modules.length; ai++) {
            const am = moduleContracts.aplus.modules[ai];
            const aplusModName = 'aplus_' + (ai + 1);
            for (const id of (am.required_info_units || [])) {
                ensureModuleAllowed(id, aplusModName);
                ensureModuleAllowed(id, 'aplus');
            }
        }
    }
    // ── Build validation rules ──
    const validationRules = (0, buildValidationRules_1.buildValidationRules)();
    // ── Build compression rules ──
    const compressionRules = (0, buildCompressionRules_1.buildCompressionRules)();
    // ── Build global constraints ──
    const safeConnectives = {
        allowed: [
            'designed for', 'built for', 'made for', 'helps', 'helps organize',
            'makes it easy to', 'intended for', 'ideal for', 'suitable for',
            'includes', 'comes with', 'features', 'fits', 'works with',
            'measures', 'weighs', 'dimensions', 'designed to', 'engineered to',
            'crafted with',
        ],
        forbidden: [
            'guaranteed', '100%', 'absolutely', 'best', 'perfect', 'ultimate',
            'superior', 'professional grade', 'medical grade', 'odor-free',
            'chemical-free', 'waterproof', 'eco-friendly', 'sustainable',
            'lifetime', 'forever', 'never',
        ],
    };
    const globalConstraints = {
        brand,
        brand_tone: inputs.anchorCard.brand_perspective?.tone_constraints?.join(', ') || 'clear, factual, non-promotional',
        banned_words: [
            ...(inputs.anchorCard.brand_perspective?.banned_words || []),
            ...inputs.complianceRules.banned_content,
        ],
        compliance_red_lines: inputs.complianceRules.banned_content,
        anti_positioning: inputs.differentiationStatement.anti_positioning,
        char_limits: {
            title_max: inputs.complianceRules.char_limits.title,
            highlights_max: inputs.complianceRules.char_limits.item_highlights,
            bullet_min: inputs.complianceRules.char_limits.bullet_min,
            bullet_max: inputs.complianceRules.char_limits.bullet_max,
            search_terms_max_bytes: inputs.complianceRules.char_limits.search_terms_bytes,
        },
        evidence_gates: {
            title_core_differentiator: 8,
            highlights: 6,
            bullet_main: 6,
            image_aplus_strong: 6,
            spec_area_neutral: 4,
        },
        safe_connective_language: safeConnectives,
        differentiation_strategy: inputs.differentiationStatement.strategy,
        differentiation_internal: inputs.differentiationStatement.internal_statement,
        differentiation_external_safe: inputs.differentiationStatement.external_safe_statement,
    };
    // ── Assembly ──
    const contract = {
        meta: {
            version: '2.0.0',
            generated_at: now,
            keyword,
            marketplace,
            brand,
            phase2_build_id: `build_${now.replace(/[:.]/g, '-')}`,
            review_delta_applied: false,
            visual_delta_applied: false,
            type_inference_warnings: typeWarnings.length,
            info_router_validation: {
                blocking_errors: blockingRouterErrors.length,
                warnings: warningRouterErrors.length,
            },
        },
        environment: {
            marketplace,
            language: 'en_US',
            category_type: inputs.anchorCard.product_identity.category_path.join(' > '),
            unit_system: 'imperial', // default, configurable
            variation_scope: {
                theme: 'piece_count',
                values: Object.values(inputs.anchorCard.product_identity.variation_structure).flat(),
            },
        },
        global_constraints: globalConstraints,
        verified_pool: verifiedPool,
        pending_pool: pendingPool,
        forbidden_pool: forbiddenPool,
        keyword_pool: keywordPool,
        routing_table: routingTable,
        module_contracts: moduleContracts,
        validation_rules: validationRules,
        compression_rules: compressionRules,
        _warnings: typeWarnings,
        _info_router_errors: routerErrors,
    };
    return contract;
}
/**
 * Load Phase 2 inputs — supports TWO formats:
 *
 *   Format A: Single phase2_output.json
 *     { _meta: {...}, anchor_card: {...}, competitor_grading: {...}, ... }
 *
 *   Format B: Directory of 9 separate JSONs
 *     anchor_card.json, competitor_grading.json, parameter_matrix.json, ...
 */
function loadInputs(inputPath) {
    // ── Format A: Single phase2_output.json ──
    if (fs.existsSync(inputPath) && fs.statSync(inputPath).isFile() && inputPath.endsWith('.json')) {
        const data = JSON.parse(fs.readFileSync(inputPath, 'utf-8'));
        if (data.anchor_card && data.competitor_grading) {
            return {
                anchorCard: data.anchor_card,
                competitorGrading: data.competitor_grading,
                parameterMatrix: data.parameter_matrix,
                sellingPointRanking: data.selling_point_ranking,
                differentiationStatement: data.differentiation_statement,
                buyerDecisionPath: data.buyer_decision_path,
                keywordLayering: data.keyword_layering,
                infoRouter: data.info_router,
                complianceRules: data.compliance_rules,
            };
        }
        throw new Error(`File ${inputPath} exists but doesn't contain Phase 2 output structure (missing anchor_card or competitor_grading)`);
    }
    // ── Format B: Directory of 9 separate JSONs ──
    const read = (filename) => {
        const filePath = path.join(inputPath, filename);
        if (!fs.existsSync(filePath)) {
            throw new Error(`Missing required input file: ${filePath}`);
        }
        return JSON.parse(fs.readFileSync(filePath, 'utf-8'));
    };
    return {
        anchorCard: read('anchor_card.json'),
        competitorGrading: read('competitor_grading.json'),
        parameterMatrix: read('parameter_matrix.json'),
        sellingPointRanking: read('selling_point_ranking.json'),
        differentiationStatement: read('differentiation_statement.json'),
        buyerDecisionPath: read('buyer_decision_path.json'),
        keywordLayering: read('keyword_layering.json'),
        infoRouter: read('info_router.json'),
        complianceRules: read('compliance_rules.json'),
    };
}
/**
 * Validate the generated contract against the JSON Schema
 */
function validateContract(contract) {
    const errors = [];
    // Structural validations (schema-level validation done by JSON Schema validator externally)
    if (!contract.verified_pool || contract.verified_pool.length === 0) {
        errors.push('verified_pool is empty — at minimum brand and category must be verified');
    }
    if (!contract.routing_table || contract.routing_table.length === 0) {
        errors.push('routing_table is empty — no info units routed to modules');
    }
    if (!contract.module_contracts || !contract.module_contracts.title) {
        errors.push('module_contracts missing required title contract');
    }
    if (!contract.forbidden_pool || contract.forbidden_pool.length === 0) {
        errors.push('forbidden_pool is empty — at minimum safe_connective forbidden terms must be included');
    }
    // Check for info unit ID uniqueness
    const ids = new Set();
    for (const unit of contract.verified_pool) {
        if (ids.has(unit.info_unit_id))
            errors.push(`Duplicate info_unit_id in verified_pool: ${unit.info_unit_id}`);
        ids.add(unit.info_unit_id);
    }
    for (const unit of contract.pending_pool) {
        if (ids.has(unit.info_unit_id))
            errors.push(`Duplicate info_unit_id across pools: ${unit.info_unit_id}`);
        ids.add(unit.info_unit_id);
    }
    // Check routing table references valid pool entries
    const poolIds = new Set([
        ...contract.verified_pool.map(u => u.info_unit_id),
        ...contract.pending_pool.map(u => u.info_unit_id),
        ...(contract.keyword_pool || []).map(u => u.info_unit_id),
    ]);
    for (const route of contract.routing_table) {
        if (!poolIds.has(route.info_unit_id)) {
            errors.push(`routing_table references unknown info_unit_id: ${route.info_unit_id}`);
        }
    }
    return { valid: errors.length === 0, errors };
}
//# sourceMappingURL=buildContract.js.map
