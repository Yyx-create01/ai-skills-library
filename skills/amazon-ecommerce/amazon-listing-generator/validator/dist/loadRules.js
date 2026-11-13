"use strict";
/**
 * loadRules.ts — Layered rule loading with priority merge
 *
 * Priority: project rules > brand rules > category rules > marketplace rules > DEFAULT
 *
 * If no rules files found, uses DEFAULT_RULES and marks rules_source = "default_fallback".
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
exports.DEFAULT_RULES = void 0;
exports.loadRules = loadRules;
const fs = __importStar(require("fs"));
const path = __importStar(require("path"));
// ─── Default fallback (always available) ──────────────────────────
exports.DEFAULT_RULES = {
    marketplace: 'amazon.com',
    rule_baseline_date: '2026-07-27',
    char_limits: { title: 75, item_highlights: 125, bullet_min: 10, bullet_max: 255, search_terms_bytes: 250 },
    banned_content: ['best', 'guaranteed', '100%', 'professional grade', 'medical grade', 'military grade',
        'eco-friendly', 'sustainable', 'antimicrobial', 'bamboo', 'odor-free', 'chemical-free', 'waterproof',
        'lifetime', 'forever', 'never', 'perfect', 'ultimate', 'superior'],
    category_specific_bans: [],
    required_disclaimers: [],
};
function loadRules(projectRulesPath, brandRulesPath, categoryRulesPath, marketplaceRulesPath) {
    const layers = [];
    const sources = [];
    // Layer 1: marketplace default
    const mpPath = marketplaceRulesPath || defaultRulesPath('amazon-us.default.rules.json');
    if (fs.existsSync(mpPath)) {
        layers.push({ source: path.basename(mpPath, '.json'), rules: readJsonFile(mpPath) });
        sources.push(path.basename(mpPath, '.json'));
    }
    // Layer 2: category
    if (categoryRulesPath && fs.existsSync(categoryRulesPath)) {
        layers.push({ source: path.basename(categoryRulesPath, '.json'), rules: readJsonFile(categoryRulesPath) });
        sources.push(path.basename(categoryRulesPath, '.json'));
    }
    // Layer 3: brand
    if (brandRulesPath && fs.existsSync(brandRulesPath)) {
        layers.push({ source: path.basename(brandRulesPath, '.json'), rules: readJsonFile(brandRulesPath) });
        sources.push(path.basename(brandRulesPath, '.json'));
    }
    // Layer 4: project rules (highest priority)
    if (projectRulesPath && fs.existsSync(projectRulesPath)) {
        layers.push({ source: path.basename(projectRulesPath, '.json'), rules: readJsonFile(projectRulesPath) });
        sources.push(path.basename(projectRulesPath, '.json'));
    }
    // If nothing loaded, use default
    if (layers.length === 0) {
        return { rules: exports.DEFAULT_RULES, source: 'default_fallback' };
    }
    // Merge: later layers override earlier ones
    const merged = { ...exports.DEFAULT_RULES };
    for (const layer of layers) {
        const r = layer.rules;
        if (r.marketplace)
            merged.marketplace = r.marketplace;
        if (r.rule_baseline_date)
            merged.rule_baseline_date = r.rule_baseline_date;
        if (r.char_limits)
            merged.char_limits = { ...merged.char_limits, ...r.char_limits };
        if (r.banned_terms) {
            // Flatten banned_terms categories into banned_content
            const bt = r.banned_terms;
            const flattened = [];
            for (const key of Object.keys(bt)) {
                if (Array.isArray(bt[key]))
                    flattened.push(...bt[key]);
            }
            merged.banned_content = [...new Set([...merged.banned_content, ...flattened])];
        }
        if (r.banned_content) {
            merged.banned_content = [...new Set([...merged.banned_content, ...r.banned_content])];
        }
        if (r.category_specific_bans) {
            merged.category_specific_bans = [...new Set([...merged.category_specific_bans, ...r.category_specific_bans])];
        }
        if (r.brand_rules?.banned_terms) {
            merged.banned_content = [...new Set([...merged.banned_content, ...r.brand_rules.banned_terms])];
        }
        if (r.limits) {
            const l = r.limits;
            if (l.title_max_chars)
                merged.char_limits.title = l.title_max_chars;
            if (l.item_highlights_max_chars)
                merged.char_limits.item_highlights = l.item_highlights_max_chars;
            if (l.bullet_max_chars)
                merged.char_limits.bullet_max = l.bullet_max_chars;
            if (l.bullet_min_chars)
                merged.char_limits.bullet_min = l.bullet_min_chars;
            if (l.backend_search_terms_max_bytes)
                merged.char_limits.search_terms_bytes = l.backend_search_terms_max_bytes;
        }
    }
    return { rules: merged, source: sources.join(' > ') };
}
// ─── Helpers ───────────────────────────────────────────────────────
function defaultRulesPath(filename) {
    return path.join(__dirname, '..', '..', 'rules', filename);
}
function readJsonFile(filePath) {
    try {
        return JSON.parse(fs.readFileSync(filePath, 'utf-8'));
    }
    catch (e) {
        return {};
    }
}
//# sourceMappingURL=loadRules.js.map
