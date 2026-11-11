"use strict";
/**
 * buildPhase2Output.ts
 *
 * Merges 9 separate Phase 2 JSONs into a single phase2_output.json.
 * Also normalizes: strips analysis-only fields, ensures required keys exist.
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
exports.mergeFromDirectory = mergeFromDirectory;
const fs = __importStar(require("fs"));
const path = __importStar(require("path"));
function mergeFromDirectory(inputDir) {
    const read = (filename) => {
        const p = path.join(inputDir, filename);
        return fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, 'utf-8')) : {};
    };
    const anchor_card = read('anchor_card.json');
    const competitor_grading = read('competitor_grading.json');
    const parameter_matrix = read('parameter_matrix.json');
    const selling_point_ranking = read('selling_point_ranking.json');
    const differentiation_statement = read('differentiation_statement.json');
    const buyer_decision_path = read('buyer_decision_path.json');
    const keyword_layering = read('keyword_layering.json');
    const info_router = read('info_router.json');
    const compliance_rules = read('compliance_rules.json');
    const keyword = anchor_card?.product_identity?.product_name?.split(' ').slice(1).join(' ') || '';
    const brand = anchor_card?.product_identity?.product_name?.split(' ')[0] || '';
    return {
        _meta: {
            version: '1.0.0',
            generated_at: new Date().toISOString(),
            keyword: keyword || 'unknown',
            marketplace: compliance_rules?.marketplace || 'amazon.com',
            brand: brand || 'unknown',
            phase1_build_id: `merged_${Date.now()}`,
            analysis_engine: 'claude',
            data_sources: {},
        },
        anchor_card,
        competitor_grading,
        parameter_matrix,
        selling_point_ranking,
        differentiation_statement,
        buyer_decision_path,
        keyword_layering,
        info_router,
        compliance_rules,
    };
}
