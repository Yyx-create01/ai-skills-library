/**
 * applyPatchOps.ts — JSON Patch Operations Engine
 *
 * Applies structured patches to the Contract's routing_table,
 * module_contracts, pending_pool, and forbidden_pool.
 *
 * Operations:
 *   routing_table: add | modify | remove info_units
 *   module_contracts: replace | append | remove on required/forbidden info_units
 *   pending_pool: status transitions (pending → buyer_validated | still_pending | risk_detected)
 *   forbidden_pool: add | remove terms
 */

import { Stage3Contract, ReviewDeltaContract, DeltaResult, RoutingEntry } from './types';

export function applyReviewDelta(
  contract: Stage3Contract,
  delta: ReviewDeltaContract
): DeltaResult {
  const skipped: DeltaResult['skipped'] = [];
  const errors: string[] = [];
  let routingUpdates = 0;
  let modulePatches = 0;
  let poolUpdates = 0;
  let forbiddenUpdates = 0;

  // ── 1. Pool updates FIRST (must precede routing_table) ──
  for (const update of delta.routing_table_updates) {
    if (update.op === 'add') {
      const poolResult = applyPoolAdd(contract, update, skipped);
      if (poolResult === 'error') {
        errors.push('Pool add failed: ' + update.info_unit_id + ' — pool_target required');
        continue;
      }
    }
  }

  // ── 2. Routing table updates ──
  for (const update of delta.routing_table_updates) {
    const result = applyRoutingOp(contract, update, skipped);
    if (result === 'applied') routingUpdates++;
    else if (result === 'skipped') { /* already tracked */ }
    else errors.push('Routing op failed: ' + update.op + ' ' + update.info_unit_id);
  }

  // ── 3. Module contract patches ──
  for (const patch of delta.module_contract_patches) {
    const result = applyModuleContractPatch(contract, patch, skipped);
    if (result === 'applied') modulePatches++;
    else if (result === 'skipped') { /* already tracked */ }
    else errors.push('Module patch failed: ' + patch.op + ' ' + patch.path);
  }

  // ── 4. Pending pool updates ──
  for (const update of delta.pending_pool_updates) {
    const unit = contract.pending_pool.find(u => u.info_unit_id === update.info_unit_id);
    if (!unit) {
      skipped.push({ op: 'pending_pool_update', target: update.info_unit_id, reason: 'info_unit not found in pending_pool' });
      continue;
    }
    unit.status = update.new_status;
    if (update.evidence_score_delta && unit.evidence_gap) {
      unit.evidence_gap += ` | Review Delta: ${update.reason}`;
    }
    poolUpdates++;
  }

  // ── 4. Forbidden pool updates ──
  for (const update of delta.forbidden_pool_updates) {
    if (update.op === 'add') {
      const exists = contract.forbidden_pool.some(f => f.term_or_claim === update.term_or_claim);
      if (exists) {
        skipped.push({ op: 'forbidden_add', target: update.term_or_claim, reason: 'already in forbidden_pool' });
        continue;
      }
      contract.forbidden_pool.push({
        term_or_claim: update.term_or_claim,
        reason: update.reason || 'Added by Review Delta',
        scope: update.scope || 'all_modules',
      });
      forbiddenUpdates++;
    } else if (update.op === 'remove') {
      const idx = contract.forbidden_pool.findIndex(f => f.term_or_claim === update.term_or_claim);
      if (idx >= 0) {
        contract.forbidden_pool.splice(idx, 1);
        forbiddenUpdates++;
      } else {
        skipped.push({ op: 'forbidden_remove', target: update.term_or_claim, reason: 'not found in forbidden_pool' });
      }
    }
  }

  // ── 5. Update meta ──
  contract.meta.version = '2.0.0';
  contract.meta.review_delta_applied = true;
  contract.meta.review_delta_id = `review_delta_${new Date().toISOString().replace(/[:.]/g, '-').substring(0, 10)}`;
  contract.meta.affected_modules = delta.affected_modules.map(m => m.module);

  // ── 6. Verify validation requirements ──
  for (const req of delta.validation_requirements) {
    const validRequirements = [
      'affected_module_self_check',
      'semantic_duplicate_check',
      'forbidden_pool_scan',
      'anti_positioning_scan',
      'claim_traceability_check',
      'required_info_coverage_check',
    ];
    if (!validRequirements.includes(req)) {
      errors.push(`Unknown validation requirement: ${req}`);
    }
  }

  return {
    success: errors.length === 0,
    contract,
    applied: {
      routing_updates: routingUpdates,
      module_patches: modulePatches,
      pool_updates: poolUpdates,
      forbidden_updates: forbiddenUpdates,
    },
    skipped,
    errors,
  };
}

// ─── Pool Add (must precede routing_table add) ─────────────────────

function applyPoolAdd(
  contract: Stage3Contract,
  update: ReviewDeltaContract['routing_table_updates'][number],
  skipped: DeltaResult['skipped']
): 'applied' | 'error' {
  const { info_unit_id, pool_target } = update as any;

  if (!pool_target) {
    skipped.push({ op: 'pool_add', target: info_unit_id, reason: 'pool_target is required for add operations — specify verified_pool, keyword_pool, or buyer_language_pool' });
    return 'error';
  }

  const content = update.content || '';
  const type = update.type || update.type_tags?.[0] || 'buyer_language';
  const type_tags = update.type_tags || [];
  const confidence = update.confidence || 'medium';
  const evidenceMap: Record<string, number> = { high: 7, medium: 5, low: 3 };
  const evidence_score = evidenceMap[confidence] || 5;

  const newUnit = {
    info_unit_id,
    content,
    type,
    type_tags,
    evidence_score,
    source: ['review_delta'],
    buyer_importance: 'medium' as const,
    can_enter_frontend: true,
  };

  switch (pool_target) {
    case 'verified_pool': {
      const exists = contract.verified_pool.find(u => u.info_unit_id === info_unit_id);
      if (exists) {
        skipped.push({ op: 'pool_add', target: info_unit_id, reason: 'already in verified_pool' });
        return 'error';
      }
      contract.verified_pool.push(newUnit);
      return 'applied';
    }

    case 'keyword_pool': {
      const kp = (contract as any).keyword_pool || [];
      const exists = kp.find((u: any) => u.info_unit_id === info_unit_id);
      if (exists) {
        skipped.push({ op: 'pool_add', target: info_unit_id, reason: 'already in keyword_pool' });
        return 'error';
      }
      kp.push({
        info_unit_id,
        content,
        type: 'search_synonym',
        source: 'review_delta',
        allowed_modules: update.allowed_modules || ['backend_search_terms'],
        evidence_score: null,
        claim_status: 'non_claim_keyword',
      });
      (contract as any).keyword_pool = kp;
      return 'applied';
    }

    case 'buyer_language_pool': {
      // Buyer language pool — stored with safe_expression
      const blp = (contract as any).buyer_language_pool || [];
      blp.push({
        info_unit_id,
        content: (update as any).safe_expression || content,
        raw_phrase: content,
        type: 'buyer_language',
        source: 'review_delta',
        allowed_modules: update.allowed_modules || [],
        evidence_score: confidence === 'high' ? 7 : 5,
        claim_status: 'buyer_validated',
      });
      (contract as any).buyer_language_pool = blp;
      return 'applied';
    }

    default:
      skipped.push({ op: 'pool_add', target: info_unit_id, reason: 'Unknown pool_target: ' + pool_target + '. Use verified_pool, keyword_pool, or buyer_language_pool.' });
      return 'error';
  }
}

// ─── Routing Table Ops ─────────────────────────────────────────────

function applyRoutingOp(
  contract: Stage3Contract,
  update: ReviewDeltaContract['routing_table_updates'][number],
  skipped: DeltaResult['skipped']
): 'applied' | 'skipped' | 'error' {
  const { op, info_unit_id } = update;

  if (op === 'add') {
    const exists = contract.routing_table.find(r => r.info_unit_id === info_unit_id);
    if (exists) {
      skipped.push({ op: 'routing_add', target: info_unit_id, reason: 'info_unit_id already exists' });
      return 'skipped';
    }
    contract.routing_table.push({
      info_unit_id,
      content: update.content || '',
      type: update.type || update.type_tags?.[0] || 'buyer_language',
      type_tags: update.type_tags || [],
      title_role: null,
      allowed_modules: update.allowed_modules || [],
      required_module: null,
      forbidden_modules: update.forbidden_modules || [],
      priority: update.priority || 5,
      compression_rank: 'delete_early',
      evidence_score: update.confidence === 'high' ? 7 : update.confidence === 'medium' ? 5 : 3,
    });
    return 'applied';
  }

  if (op === 'modify') {
    const entry = contract.routing_table.find(r => r.info_unit_id === info_unit_id);
    if (!entry) {
      skipped.push({ op: 'routing_modify', target: info_unit_id, reason: 'info_unit_id not found' });
      return 'skipped';
    }
    if (update.content !== undefined) entry.content = update.content;
    if (update.type_tags !== undefined) entry.type_tags = update.type_tags;
    if (update.allowed_modules !== undefined) entry.allowed_modules = update.allowed_modules;
    if (update.forbidden_modules !== undefined) entry.forbidden_modules = update.forbidden_modules;
    if (update.priority !== undefined) entry.priority = update.priority;
    return 'applied';
  }

  if (op === 'remove') {
    const idx = contract.routing_table.findIndex(r => r.info_unit_id === info_unit_id);
    if (idx >= 0) {
      contract.routing_table.splice(idx, 1);
      return 'applied';
    }
    skipped.push({ op: 'routing_remove', target: info_unit_id, reason: 'info_unit_id not found' });
    return 'skipped';
  }

  return 'error';
}

// ─── Module Contract Patches ────────────────────────────────────────

function applyModuleContractPatch(
  contract: Stage3Contract,
  patch: ReviewDeltaContract['module_contract_patches'][number],
  skipped: DeltaResult['skipped']
): 'applied' | 'skipped' | 'error' {
  const { op, path } = patch;

  // Path format: "bullet_1.required_info_units" or "title.forbidden_info_units"
  const [moduleName, field] = path.split('.');
  if (!moduleName || !field) {
    skipped.push({ op: 'module_patch', target: path, reason: 'invalid path format' });
    return 'error';
  }

  // Navigate to the module contract
  let target: any;
  if (moduleName.startsWith('bullet_')) {
    const num = parseInt(moduleName.replace('bullet_', '')) - 1;
    target = contract.module_contracts?.bullets?.[num];
  } else if (moduleName.startsWith('image_')) {
    const num = parseInt(moduleName.replace('image_', '')) - 1;
    target = contract.module_contracts?.image_scripts?.[num];
  } else if (moduleName.startsWith('aplus_')) {
    const num = parseInt(moduleName.replace('aplus_', '')) - 1;
    target = contract.module_contracts?.aplus?.modules?.[num];
  } else {
    target = (contract.module_contracts as any)?.[moduleName];
  }

  if (!target) {
    skipped.push({ op: 'module_patch', target: path, reason: `module not found: ${moduleName}` });
    return 'skipped';
  }

  // Apply operation on the field
  if (field === 'required_info_units' || field === 'forbidden_info_units') {
    const arr: string[] = target[field] || [];

    if (op === 'replace') {
      target[field] = Array.isArray(patch.value) ? patch.value : [patch.value || ''];
      return 'applied';
    }

    if (op === 'append') {
      const values = Array.isArray(patch.value) ? patch.value : [patch.value || ''];
      for (const v of values) {
        if (!arr.includes(v)) arr.push(v);
      }
      target[field] = arr;
      return 'applied';
    }

    if (op === 'remove') {
      const values = Array.isArray(patch.value) ? patch.value : [patch.value || ''];
      target[field] = arr.filter((v: string) => !values.includes(v));
      return 'applied';
    }
  }

  // String fields (purpose, tone, decision_label_hint, etc.)
  if (op === 'replace' && typeof patch.value === 'string') {
    target[field] = patch.value;
    return 'applied';
  }

  skipped.push({ op: 'module_patch', target: path, reason: `field ${field} not patchable with op ${op}` });
  return 'skipped';
}

// ═══════════════════════════════════════════════════════════════
// Visual Delta
// ═══════════════════════════════════════════════════════════════

// ── Default visual patch config (overridable via rules/config) ──
const DEFAULT_VISUAL_ALLOWED_PATHS = [
  'image_*.visual_composition',
  'image_*.visual_style_hint',
  'image_*.avoid_pattern',
  'image_*.forbidden_elements',
  'image_*.copy_density',
  'image_*.brand_style',
  'image_*.designer_notes',
  'image_*.content_goal',
  'image_*.visual_goal',
  'image_*.proof_needed',
  'image_*.copy_candidate',
  'aplus_*.visual_layout',
  'aplus_*.visual_hierarchy',
  'aplus_*.design_brief',
  'aplus_*.visual_style_hint',
];

/** Modules that Visual Delta must NEVER touch */
const VISUAL_FORBIDDEN_MODULES = new Set([
  'title', 'item_highlights', 'bullet_1', 'bullet_2', 'bullet_3',
  'bullet_4', 'bullet_5', 'backend_search_terms', 'product_description',
]);

/** Path pattern matcher: "image_scripts.*.visual_composition" matches "image_3.visual_composition" */
function matchPathPattern(path: string, pattern: string): boolean {
  const pathParts = path.split('.');
  const patParts = pattern.split('.');
  if (pathParts.length !== patParts.length) return false;
  for (let i = 0; i < patParts.length; i++) {
    const pp = patParts[i]!;
    const pt = pathParts[i]!;
    if (pp === '*') continue; // pure wildcard
    if (pp.includes('*')) {
      // Wildcard prefix/suffix: "image_*" matches "image_1", "image_scripts"
      const regex = new RegExp('^' + pp.replace(/\*/g, '.*') + '$');
      if (!regex.test(pt)) return false;
      continue;
    }
    if (pp !== pt) return false;
  }
  return true;
}

function isAllowedVisualPatch(path: string, allowedPaths: string[]): boolean {
  return allowedPaths.some(function(p) { return matchPathPattern(path, p); });
}

export interface VisualDeltaContract {
  meta: {
    version: string;
    base_listing_pack: string;
    scope: string;
    source: string;
  };
  visual_competitor_map: Array<{
    asin: string;
    main_image_pattern: string;
    secondary_image_patterns: string[];
    aplus_patterns: string[];
    visual_strengths: string[];
    visual_weaknesses: string[];
    confidence: string;
  }>;
  visual_homogeneity_axes: Array<{
    axis: string;
    p0_coverage: string;
    risk: string;
    recommendation: string;
  }>;
  visual_gap_axes: Array<{
    gap: string;
    buyer_value: string;
    related_info_units: string[];
    recommendation: string;
    evidence_status: string;
  }>;
  visual_delta_patches: Array<{
    op: 'modify' | 'append';
    path: string;
    value?: string;
    old_value?: string;
    reason: string;
  }>;
  anchor_card_opportunity_updates: Array<{
    opportunity_type: string;
    content: string;
    suggested_action: string;
    affected_modules: string[];
  }>;
  content_feedback_to_contract: Array<{
    issue: string;
    affected_module: string;
    recommendation: string;
    severity: string;
    requires_stage2_review: boolean;
  }>;
}

export function applyVisualDelta(
  contract: Stage3Contract,
  delta: VisualDeltaContract
): DeltaResult {
  const skipped: DeltaResult['skipped'] = [];
  const errors: string[] = [];
  let appliedCount = 0;
  let blockedCount = 0;

  for (const patch of delta.visual_delta_patches) {
    const { op, path, value, reason } = patch;

    // Path format: "image_2.visual_composition" or "aplus_module_1.visual_layout"
    const [module, field] = path.split('.');
    if (!module || !field) {
      errors.push(`Invalid path: ${path}`);
      continue;
    }

    // ── Scope enforcement ──
    // Block: text-layer modules
    if (VISUAL_FORBIDDEN_MODULES.has(module)) {
      skipped.push({ op: 'visual_blocked', target: path, reason: `Module "${module}" is FORBIDDEN for Visual Delta — text-layer only modules cannot be modified` });
      blockedCount++;
      continue;
    }

    // Block: path not in allowed patterns (config-driven)
    const allowedPaths = (delta as any)._config?.visual_allowed_paths || DEFAULT_VISUAL_ALLOWED_PATHS;
    if (!isAllowedVisualPatch(path, allowedPaths)) {
      skipped.push({
        op: 'visual_blocked', target: path,
        reason: 'Path "' + path + '" not in visual-allowed patterns. Visual Delta may only patch image/A+ visual fields. To allow, add to visual_delta_allowed_paths in config.',
      });
      blockedCount++;
      continue;
    }

    // ── Apply to image scripts ──
    if (module.startsWith('image_')) {
      const imgNum = parseInt(module.replace('image_', '')) - 1;
      const imgScript = contract.module_contracts?.image_scripts?.[imgNum];
      if (!imgScript) {
        skipped.push({ op: 'visual_apply', target: path, reason: `image_script ${module} not found` });
        continue;
      }

      if (op === 'modify') {
        (imgScript as any)[field] = value;
        appliedCount++;
      } else if (op === 'append') {
        const existing = (imgScript as any)[field] || '';
        (imgScript as any)[field] = existing ? `${existing}. ${value}` : value;
        appliedCount++;
      }
      continue;
    }

    // ── Apply to A+ modules ──
    if (module.startsWith('aplus_')) {
      const aplusNum = parseInt(module.replace('aplus_', '')) - 1;
      const aplusMod = contract.module_contracts?.aplus?.modules?.[aplusNum];
      if (!aplusMod) {
        skipped.push({ op: 'visual_apply', target: path, reason: `aplus module ${module} not found` });
        continue;
      }

      if (op === 'modify') {
        (aplusMod as any)[field] = value;
        appliedCount++;
      } else if (op === 'append') {
        const existing = (aplusMod as any)[field] || '';
        (aplusMod as any)[field] = existing ? `${existing}. ${value}` : value;
        appliedCount++;
      }
      continue;
    }

    // ── Apply to top-level aplus contract ──
    if (module === 'aplus') {
      if (op === 'modify') {
        (contract.module_contracts.aplus as any)[field] = value;
        appliedCount++;
      }
      continue;
    }

    skipped.push({ op: 'visual_apply', target: path, reason: `module "${module}" not recognized as image or aplus` });
  }

  // ── Update meta ──
  contract.meta.version = '2.1.0';
  contract.meta.visual_delta_applied = true;
  contract.meta.visual_delta_id = `visual_delta_${new Date().toISOString().replace(/[:.]/g, '-').substring(0, 10)}`;

  // ── Merge affected modules (append to existing) ──
  const existingAffected = contract.meta.affected_modules || [];
  const visualAffected = delta.visual_delta_patches
    .map(p => p.path.split('.')[0]!)
    .filter(m => !existingAffected.includes(m));
  contract.meta.affected_modules = [...existingAffected, ...visualAffected];

  return {
    success: errors.length === 0 && blockedCount === 0,
    contract,
    applied: {
      routing_updates: 0,
      module_patches: appliedCount,
      pool_updates: 0,
      forbidden_updates: 0,
    },
    skipped: [
      ...skipped,
      ...delta.content_feedback_to_contract.map(cf => ({
        op: 'content_feedback',
        target: cf.affected_module,
        reason: `[${cf.severity}] ${cf.issue} — ${cf.recommendation}`,
      })),
    ],
    errors,
  };
}
