"use strict";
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
/**
 * Destructive Test Suite — critical failure scenarios
 * Run: npm run build && node dist/destructive.test.js
 */
const fs = __importStar(require("fs"));
const path = __importStar(require("path"));
const validator = require('../../validator/dist/validateListing');
const { loadRules } = require('../../validator/dist/loadRules');
let passed = 0;
let failed = 0;
function test(name, fn) {
    try {
        fn();
        passed++;
        console.log('✅ ' + name);
    }
    catch (e) {
        failed++;
        console.log('❌ ' + name + '\n   ' + e.message);
    }
}
function assert(cond, msg) { if (!cond)
    throw new Error(msg); }
const baseContract = JSON.parse(fs.readFileSync(path.join(__dirname, '..', '..', 'output', 'stage3_contract.json'), 'utf-8'));
const rulesResult = loadRules();
const rules = rulesResult.rules;
// ── Helper ──
function makePack(ctr) {
    return {
        meta: { keyword: ctr.meta.keyword, brand: ctr.meta.brand, generated_at: new Date().toISOString() },
        title: ctr.meta.brand + ' Nylon Spade Connectors Kit, 22-10 AWG',
        item_highlights: 'Color-Coded Sizes, Organized Storage Case',
        bullet_points: [
            { number: 1, decision_label: 'Compat', body: 'Fits 22-10 AWG.', char_count: 30 },
            { number: 2, decision_label: 'Material', body: 'Tinned copper.', char_count: 25 },
            { number: 3, decision_label: 'Use', body: 'Auto and marine.', char_count: 25 },
            { number: 4, decision_label: 'Kit', body: 'Multiple sizes.', char_count: 25 },
            { number: 5, decision_label: 'Note', body: 'Crimp tool needed.', char_count: 25 },
        ],
        image_scripts: [],
        aplus_content: { strategy: 'trust_clarity', modules: [] },
        product_description: { html: '<p>Test.</p>', plain_text: 'Test.' },
        backend_search_terms: 'spade terminal wire connector crimp electrical',
    };
}
// ═══ Test 1: Fake required_info_unit → C000 ═══
test('C000: fake required_info_unit ID → CONTRACT_INVALID', () => {
    const c = JSON.parse(JSON.stringify(baseContract));
    c.module_contracts.bullets[0].required_info_units.push('spec_999_fake_id');
    const result = validator.contractIntegrityCheck(c);
    assert(!result.contractValid, 'Should be invalid');
    const ff = result.failures.find((f) => f.found && f.found.includes('spec_999_fake_id'));
    assert(ff && ff.issue === 'REQUIRED_INFO_UNIT_NOT_FOUND', 'Should report NOT_FOUND');
});
// ═══ Test 2: Forbidden word in Bullet → C002 ═══
test('C002: forbidden term in Bullet → detected', () => {
    const pack = makePack(baseContract);
    pack.bullet_points[0].body = 'This is guaranteed best perfect product.';
    const report = validator.validateListing(pack, baseContract, rules);
    const c002 = report.checks.find((c) => c.check_id === 'C002');
    assert(c002 && !c002.passed, 'C002 should fail');
});
// ═══ Test 3: Low-evidence claim → C004 ═══
test('C004: untraceable claim in Title → detected', () => {
    const pack = makePack(baseContract);
    pack.title = 'TestBrand SuperNano Military-Grade Connectors Kit, 22-10 AWG';
    const report = validator.validateListing(pack, baseContract, rules);
    const c004 = report.checks.find((c) => c.check_id === 'C004');
    const c003 = report.checks.find((c) => c.check_id === 'C003');
    const caught = (c004 && !c004.passed) || (c003 && !c003.passed);
    assert(caught, 'C003 or C004 should catch untraceable/military-grade claim');
});
// ═══ Test 4: Title > 75 chars → C001 ═══
test('C001: Title over 75 chars → detected', () => {
    const pack = makePack(baseContract);
    pack.title = 'TestBrand Nylon Spade Connectors Kit UL Listed 22-10 AWG Tinned Copper Male Female 120 Pcs Extra Long Here';
    assert(pack.title.length > 75, 'Title must be >75 chars');
    const report = validator.validateListing(pack, baseContract, rules);
    const c001 = report.checks.find((c) => c.check_id === 'C001');
    assert(c001 && !c001.passed, 'C001 should fail');
});
// ═══ Test 5: Search Terms with brand + ASIN + forbidden → C010 ═══
test('C010: brand/ASIN/forbidden in Search Terms → detected', () => {
    const pack = makePack(baseContract);
    pack.backend_search_terms = 'B0XXXXXXXX TICONN BEST guaranteed';
    const report = validator.validateListing(pack, baseContract, rules);
    const c010 = report.checks.find((c) => c.check_id === 'C010');
    assert(c010 && !c010.passed, 'C010 should fail');
});
// ═══ Test 6: Orphan routing entry with evidence below module threshold → C000 ═══
test('C000: routing entry below evidence threshold → detected', () => {
    const c = JSON.parse(JSON.stringify(baseContract));
    // Add a unit that's ONLY in routing_table but with evidence below module requirement
    c.routing_table.push({
        info_unit_id: 'kw_low_ev_orphan', content: 'low evidence term', type: 'search_synonym',
        type_tags: ['search_synonym'], title_role: null,
        allowed_modules: ['backend_search_terms'], required_module: 'backend_search_terms',
        forbidden_modules: [], priority: 3, compression_rank: 'delete_early', evidence_score: 1,
    });
    // Set backend_search_terms evidence_min higher than the entry's evidence
    c.module_contracts.backend_search_terms.evidence_min = 5;
    c.module_contracts.backend_search_terms.required_info_units.push('kw_low_ev_orphan');
    const result = validator.contractIntegrityCheck(c);
    const orphanFail = result.failures.find((f) => f.found && f.found.includes('kw_low_ev_orphan'));
    assert(!result.contractValid && orphanFail, 'C000 should fail: evidence 1 < module threshold 5');
});
// ═══ Test 7: Forbidden term in Highlights → C002 ═══
test('C002: forbidden word in Highlights → detected', () => {
    const pack = makePack(baseContract);
    pack.item_highlights = 'BEST Quality, Guaranteed Performance, Eco-Friendly Materials';
    const report = validator.validateListing(pack, baseContract, rules);
    const c002 = report.checks.find((c) => c.check_id === 'C002');
    assert(c002 && !c002.passed, 'C002 should fail on forbidden in highlights');
});
// ═══ Test 8: Title-owned selection fact in Highlights → C005 ═══
test('C005: Title AWG repeated in Highlights → detected', () => {
    const pack = makePack(baseContract);
    pack.item_highlights = '22-10 AWG, Organized Storage Case';
    const report = validator.validateListing(pack, baseContract, rules);
    const c005 = report.checks.find((c) => c.check_id === 'C005');
    assert(c005 && !c005.passed, 'C005 should fail on repeated Title selection facts');
});
// ═══ Test 9: Direct comparative wording in Highlights → C005 ═══
test('C005: comparative Highlights sentence → detected', () => {
    const pack = makePack(baseContract);
    pack.item_highlights = 'More Durable Than Competitors, Organized Storage Case';
    const report = validator.validateListing(pack, baseContract, rules);
    const c005 = report.checks.find((c) => c.check_id === 'C005');
    assert(c005 && !c005.passed, 'C005 should fail on comparative Highlights wording');
});
// ── Summary ──
console.log('\n═══════════════════════════════════════');
console.log('  Destructive Test Results');
console.log('═══════════════════════════════════════');
console.log('  Passed: ' + passed + '/' + (passed + failed));
if (failed > 0) {
    console.log('  ❌ ' + failed + ' failures');
    process.exit(1);
}
else {
    console.log('  ✅ ALL ' + passed + ' PASSED');
}
