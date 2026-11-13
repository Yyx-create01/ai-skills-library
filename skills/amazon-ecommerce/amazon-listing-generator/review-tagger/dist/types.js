"use strict";
/**
 * review-tagger/types.ts — Shared type definitions
 *
 * Defines the 12-dimension listing tag schema, tagged review structure,
 * and the ReviewStats output contract that feeds Phase 2.5 Step B.
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.ENUM_DIMENSIONS = exports.TEXT_DIMENSIONS = exports.TAG_DIMENSIONS = void 0;
// ═══════════════════════════════════════════════════════════════
// Tagging prompt config (used by CLI help, referenced by SKILL.md)
// ═══════════════════════════════════════════════════════════════
exports.TAG_DIMENSIONS = [
    { key: 'quality_material', type: 'enum', values: ['优秀', '良好', '一般', '差', '未提及'] },
    { key: 'quality_workmanship', type: 'enum', values: ['精细', '一般', '粗糙', '未提及'] },
    { key: 'quality_durability', type: 'enum', values: ['耐用', '一般', '易坏', '未提及'] },
    { key: 'function_satisfaction', type: 'enum', values: ['超出预期', '符合预期', '低于预期', '未提及'] },
    { key: 'function_specific', type: 'text', values: [] },
    { key: 'experience_ease', type: 'enum', values: ['简单', '适中', '困难', '未提及'] },
    { key: 'experience_price', type: 'enum', values: ['超值', '合理', '偏贵', '未提及'] },
    { key: 'competitor_comparison', type: 'text', values: [] },
    { key: 'repurchase_intent', type: 'enum', values: ['会复购', '可能', '不会', '未提及'] },
    { key: 'scenario_usage', type: 'text', values: [] },
    { key: 'sentiment_overall', type: 'enum', values: ['强烈推荐', '推荐', '中立', '不推荐', '强烈不推荐'] },
    { key: 'info_value_score', type: 'number', values: [] },
];
/** Dimensions useful for buyer language extraction (free-text fields) */
exports.TEXT_DIMENSIONS = ['function_specific', 'scenario_usage', 'competitor_comparison'];
/** Enum dimensions where "未提及" counts as missing signal */
exports.ENUM_DIMENSIONS = exports.TAG_DIMENSIONS
    .filter(d => d.type === 'enum')
    .map(d => d.key);
//# sourceMappingURL=types.js.map
