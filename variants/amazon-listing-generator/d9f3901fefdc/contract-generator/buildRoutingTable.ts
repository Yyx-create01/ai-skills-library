/**
 * buildRoutingTable.ts
 *
 * Generates the routing_table from Phase 2 analysis.
 * Each info_unit gets assigned:
 *   - allowed_modules: which frontend modules this info can appear in
 *   - required_module:  if this info MUST appear in exactly one module
 *   - forbidden_modules: which modules this info CANNOT appear in
 *   - priority:         fill order priority (0-10)
 *   - compression_rank: survival priority when trimming for char limits
 *
 * Routing logic derives from:
 *   info_router.json  → 17-tag type system + default placement rules
 *   selling_point_ranking.json → priority scores + module assignments
 *   keyword_layering.json → module assignments for search terms
 *   buyer_decision_path.json → signal → module bindings
 */

import {
  VerifiedInfoUnit,
  PendingInfoUnit,
  ForbiddenEntry,
  SellingPointRanking,
  KeywordLayering,
  InfoRouter,
  BuyerDecisionPath,
  RoutingEntry,
  InfoUnit,
} from './types';

// Default placement by type tag (aligned with SKILL.md 17-tag table)
const TYPE_TAG_DEFAULTS: Record<string, { allowed: string[]; forbidden?: string[]; title_role?: string }> = {
  brand:                { allowed: ['title'], forbidden: ['item_highlights', 'backend_search_terms'], title_role: 'brand' },
  category:             { allowed: ['title'], title_role: 'category' },
  compound_category:    { allowed: ['title'], title_role: 'compound_category' },
  core_differentiator:  { allowed: ['title', 'item_highlights', 'bullet_1', 'image_2', 'aplus'], title_role: 'core_differentiator' },
  critical_spec:        { allowed: ['title', 'item_highlights', 'bullet_1'], title_role: 'critical_spec' },
  variant_spec:         { allowed: ['title', 'item_highlights', 'bullet_4'], title_role: 'variant_spec' },
  material:             { allowed: ['item_highlights', 'bullet_2', 'image_5', 'aplus'] },
  structure:            { allowed: ['item_highlights', 'bullet_2', 'image_5', 'aplus'] },
  benefit_led_feature:  { allowed: ['item_highlights', 'bullet_1', 'image_2', 'image_5', 'aplus'] },
  comparison_relevant_detail: { allowed: ['item_highlights', 'bullet_1', 'bullet_4', 'image_4', 'image_7'] },
  certification:        { allowed: ['item_highlights', 'bullet_1', 'image_2', 'aplus'], forbidden: ['backend_search_terms'] },
  performance_metric:   { allowed: ['title', 'item_highlights', 'bullet_1', 'bullet_2'] },
  compatibility:        { allowed: ['item_highlights', 'bullet_1', 'bullet_3', 'image_4'] },
  scenario:             { allowed: ['bullet_3', 'image_6', 'aplus', 'product_description'] },
  short_scenario:       { allowed: ['item_highlights', 'bullet_3', 'image_6', 'aplus', 'product_description'] },
  audience:             { allowed: ['bullet_3', 'image_6', 'aplus', 'product_description'] },
  package_contents:     { allowed: ['item_highlights', 'bullet_4', 'image_7', 'aplus'] },
  benefit_claim:        { allowed: ['bullet_2', 'bullet_3', 'image_3', 'image_5', 'aplus'], forbidden: ['title'] },
  search_synonym:       { allowed: ['backend_search_terms', 'bullet_3'], forbidden: ['title', 'item_highlights'] },
  risk_claim:           { allowed: [], forbidden: ['title', 'item_highlights', 'bullet_1', 'bullet_2', 'image_1', 'image_2', 'image_3'] },
  promo_or_subjective:  { allowed: [], forbidden: ['title', 'item_highlights', 'bullet_1', 'bullet_2', 'bullet_3', 'bullet_4', 'bullet_5', 'image_1', 'image_2', 'image_3', 'image_4', 'image_5', 'image_6', 'image_7', 'aplus', 'product_description', 'backend_search_terms'] },
};

// Variant scope inference from type tags
const VARIANT_SCOPE_MAP: Record<string, 'shared' | 'variant_specific' | 'variant_label'> = {
  brand: 'shared',
  category: 'shared',
  compound_category: 'shared',
  core_differentiator: 'shared',
  critical_spec: 'shared',
  material: 'shared',
  certification: 'shared',
  performance_metric: 'shared',
  compatibility: 'shared',
  scenario: 'shared',
  audience: 'shared',
  benefit_claim: 'shared',
  risk_claim: 'shared',
  search_synonym: 'shared',
  variant_spec: 'variant_specific',
  package_contents: 'variant_specific',
};

function inferVariantScope(typeTags: string[]): 'shared' | 'variant_specific' | 'variant_label' {
  for (const tag of typeTags) {
    if (VARIANT_SCOPE_MAP[tag]) return VARIANT_SCOPE_MAP[tag]!;
  }
  return 'shared';
}

const ALL_MODULES = [
  'title', 'item_highlights',
  'bullet_1', 'bullet_2', 'bullet_3', 'bullet_4', 'bullet_5',
  'image_1', 'image_2', 'image_3', 'image_4', 'image_5', 'image_6', 'image_7',
  'aplus', 'aplus_1', 'aplus_2', 'aplus_3',
  'product_description', 'backend_search_terms',
];

const SIGNAL_STOP_WORDS = new Set([
  'the', 'and', 'for', 'with', 'that', 'this', 'from', 'into', 'buyers', 'buyer',
  'product', 'feature', 'helps', 'make', 'makes', 'use', 'using', 'value', 'want',
]);

function signalTokens(value: string): Set<string> {
  return new Set(value.toLowerCase().replace(/[^a-z0-9]+/g, ' ').split(/\s+/)
    .filter(token => token.length >= 3 && !SIGNAL_STOP_WORDS.has(token)));
}

function signalMatchScore(signal: string, entry: RoutingEntry): number {
  const signalSet = signalTokens(signal);
  const entrySet = signalTokens(entry.content);
  if (signalSet.size === 0 || entrySet.size === 0) return 0;
  const overlap = [...signalSet].filter(token => entrySet.has(token)).length;
  if (overlap === 0) return 0;
  return overlap / Math.min(signalSet.size, entrySet.size);
}

function classifyDecisionEvidence(signal: BuyerDecisionPath['purchase_triggers'][number]): RoutingEntry['decision_evidence_tier'] {
  const source = (signal.evidence_source || '').toLowerCase();
  const reviewCount = signal.review_evidence?.independent_review_count || 0;
  if (reviewCount >= 3 && signal.evidence_confidence !== 'low') return 'review_sufficient';
  if (reviewCount > 0 || /review|voc|评论/.test(source)) return 'review_limited';
  if (/q&a|question|answer|问答/.test(source)) return 'q_and_a';
  if (/competitor|market consensus|竞品|市场共识/.test(source)) return 'competitor_consensus';
  if (/listing|detail page|bullet|title|页面文案/.test(source)) return 'listing_only';
  if (/spec|certificate|image|user|product fact|规格|证书|图片|产品事实/.test(source)) return 'product_fact';
  return 'unknown';
}

function classifyUnitSources(sources: string[]): RoutingEntry['decision_evidence_tier'] {
  const source = sources.join(' ').toLowerCase();
  if (/review_deep|review|voc|评论/.test(source)) return 'review_limited';
  if (/q&a|question|answer|问答/.test(source)) return 'q_and_a';
  if (/competitor|market consensus|竞品|市场共识/.test(source)) return 'competitor_consensus';
  if (/listing|detail page|bullet|title|页面文案/.test(source)) return 'listing_only';
  if (/spec|certificate|image|user|product fact|规格|证书|图片|产品事实/.test(source)) return 'product_fact';
  return 'unknown';
}

export function buildRoutingTable(
  verifiedPool: VerifiedInfoUnit[],
  pendingPool: PendingInfoUnit[],
  sellingPoints: SellingPointRanking,
  keywords: KeywordLayering,
  infoRouter: InfoRouter,
  buyerDecision: BuyerDecisionPath
): RoutingEntry[] {
  const table: RoutingEntry[] = [];
  let idCounter = 0;

  // Build lookup from infoRouter
  const routerMap = new Map<string, InfoUnit>();
  for (const unit of infoRouter.info_units) {
    routerMap.set(unit.info_unit_id, unit);
    // Also match by content
    routerMap.set(unit.content.toLowerCase(), unit);
  }

  // Build selling point module assignments
  const spModuleMap = new Map<string, string[]>();
  for (const sp of sellingPoints.ranked_points) {
    spModuleMap.set(sp.name.toLowerCase(), sp.assigned_modules);
  }

  // ── 1. Route verified pool items ──
  for (const vi of verifiedPool) {
    const routerOverride = routerMap.get(vi.info_unit_id) || routerMap.get(vi.content.toLowerCase());
    const spModules = spModuleMap.get(vi.content.toLowerCase());

    const entry = routeUnit(
      vi.info_unit_id,
      vi.content,
      vi.type,
      vi.type_tags,
      vi.evidence_score,
      vi.buyer_importance,
      routerOverride,
      spModules,
      null
    );
    entry.decision_evidence_tier = classifyUnitSources(vi.source || []);
    entry.decision_evidence_confidence = vi.evidence_score >= 8 ? 'high' : vi.evidence_score >= 6 ? 'medium' : 'low';
    table.push(entry);
  }

  // ── 2. Route pending pool items (frontend = false, but record routing intent) ──
  for (const pi of pendingPool) {
    const routerOverride = routerMap.get(pi.info_unit_id);

    const allowedModules = routerOverride
      ? routerOverride.default_allowed_modules
      : pi.affected_modules;

    table.push({
      info_unit_id: pi.info_unit_id,
      content: pi.content,
      type: pi.type,
      type_tags: [],
      title_role: null,
      allowed_modules: allowedModules,
      required_module: null,
      forbidden_modules: ['title', 'item_highlights', 'bullet_1', 'bullet_2', 'image_1', 'image_2', 'image_3', 'aplus'],
      priority: 0, // not for active use
      compression_rank: 'delete_early',
      evidence_score: 0,
      buyer_decision_binding: null,
    });
  }

  // ── 3. Route keyword layers (backend + bullet keywords) ──
  for (const kw of keywords.backend_keywords) {
    table.push({
      info_unit_id: `kw_backend_${sanitizeId(kw.keyword)}`,
      content: kw.keyword,
      type: 'search_synonym',
      type_tags: ['search_synonym'],
      title_role: null,
      allowed_modules: ['backend_search_terms'],
      required_module: null,
      forbidden_modules: ['title', 'item_highlights', 'bullet_1', 'bullet_2', 'image_1', 'image_2', 'image_3', 'image_4', 'image_5', 'image_6', 'image_7', 'aplus', 'aplus_1', 'aplus_2', 'aplus_3', 'product_description'],
      priority: 3,
      compression_rank: 'delete_early',
      evidence_score: 6,
      buyer_decision_binding: null,
    });
  }

  for (const kw of keywords.bullet_keywords) {
    table.push({
      info_unit_id: `kw_bullet_${sanitizeId(kw.keyword)}`,
      content: kw.keyword,
      type: 'search_synonym',
      type_tags: ['search_synonym', 'scenario'],
      title_role: null,
      allowed_modules: [kw.assigned_module || 'bullet_3'],
      required_module: null,
      forbidden_modules: ['title', 'image_1', 'backend_search_terms'],
      priority: 4,
      compression_rank: 'delete_early',
      evidence_score: 6,
      buyer_decision_binding: null,
    });
  }

  // ── 4. Bind buyer decision signals to routing entries ──
  const allSignals = [
    ...(buyerDecision.purchase_triggers || []),
    ...(buyerDecision.purchase_blockers || []),
    ...(buyerDecision.trust_signals || []),
    ...(buyerDecision.misuse_risks || []),
  ];

  for (const signal of allSignals) {
    const binding: RoutingEntry['buyer_decision_binding'] =
      buyerDecision.purchase_triggers.includes(signal) ? 'purchase_trigger' :
      buyerDecision.purchase_blockers.includes(signal) ? 'purchase_blocker' :
      buyerDecision.trust_signals.includes(signal) ? 'trust_signal' :
      buyerDecision.misuse_risks.includes(signal) ? 'misuse_risk' : null;

    if (!binding) continue;

    const explicitlyBound = (signal.related_info_unit_ids || [])
      .map(id => table.find(entry => entry.info_unit_id === id))
      .filter((entry): entry is RoutingEntry => Boolean(entry));
    const fallbackMatch = [...table]
      .filter(entry => entry.type !== 'search_synonym' && entry.evidence_score >= 6)
      .map(entry => ({ entry, score: signalMatchScore(signal.signal, entry) }))
      .filter(candidate => candidate.score >= 0.5)
      .sort((a, b) => b.score - a.score)[0]?.entry;
    const matchedEntries = explicitlyBound.length > 0
      ? explicitlyBound
      : (fallbackMatch ? [fallbackMatch] : []);

    for (const existingEntry of matchedEntries) {
      existingEntry.buyer_decision_binding = binding;
      const signalTier = classifyDecisionEvidence(signal);
      if (signalTier !== 'unknown' || !existingEntry.decision_evidence_tier) {
        existingEntry.decision_evidence_tier = signalTier;
      }
      existingEntry.decision_evidence_confidence = signal.evidence_confidence;
      existingEntry.review_support_count = signal.review_evidence?.independent_review_count || 0;
      existingEntry.review_weighted_count = signal.review_evidence?.weighted_count;
      existingEntry.review_recent_12m_count = signal.review_evidence?.recent_12m_count;
      const importanceFloor = signal.importance === 'high' ? 9 : signal.importance === 'medium' ? 6 : 3;
      existingEntry.priority = Math.max(existingEntry.priority, importanceFloor);
      // Add signal-bound modules if not already present
      for (const mod of signal.bound_modules) {
        if (!existingEntry.allowed_modules.includes(mod)) {
          existingEntry.allowed_modules.push(mod);
        }
      }
    }
  }

  return table;
}

// ─── Routing Logic ─────────────────────────────────────────────────

function routeUnit(
  id: string,
  content: string,
  type: string,
  typeTags: string[],
  evidenceScore: number,
  buyerImportance: string,
  routerOverride: InfoUnit | undefined,
  spModules: string[] | undefined,
  titleRoleOverride: string | null
): RoutingEntry {
  // Determine allowed modules: spModules > routerOverride > type_tag_defaults
  let allowedModules: string[] = [];
  let forbiddenModules: string[] = [];
  let titleRole: string | null = titleRoleOverride;

  if (routerOverride) {
    allowedModules = routerOverride.default_allowed_modules;
    forbiddenModules = routerOverride.default_forbidden_modules || [];
    titleRole = titleRole || routerOverride.title_role || null;
  } else {
    // Aggregate from type_tags
    for (const tag of typeTags) {
      const defaults = TYPE_TAG_DEFAULTS[tag];
      if (defaults) {
        allowedModules.push(...defaults.allowed);
        if (defaults.forbidden) forbiddenModules.push(...defaults.forbidden);
        if (!titleRole && defaults.title_role) titleRole = defaults.title_role;
      }
    }
    // Deduplicate
    allowedModules = [...new Set(allowedModules)];
    forbiddenModules = [...new Set(forbiddenModules)];
  }

  // Override from selling point module assignments
  if (spModules && spModules.length > 0) {
    allowedModules = spModules;
  }

  // Title role constraint: if assigned, title must be allowed
  if (titleRole && !allowedModules.includes('title')) {
    allowedModules.unshift('title');
  }

  // Evidence gate: below threshold → restrict to spec areas
  if (evidenceScore < 6) {
    allowedModules = allowedModules.filter(m =>
      ['product_description', 'image_4', 'image_7', 'bullet_5', 'backend_search_terms'].includes(m)
    );
  }
  if (evidenceScore < 4) {
    allowedModules = ['backend_search_terms'];
  }

  // Forbidden pool items must have zero frontend modules
  if (type === 'promo_or_subjective' || type === 'risk_claim') {
    allowedModules = [];
    forbiddenModules = ALL_MODULES;
  }

  // Remove any modules that appear in both lists
  allowedModules = allowedModules.filter(m => !forbiddenModules.includes(m));

  // Determine compression rank
  const compressionRank = determineCompressionRank(
    typeTags, evidenceScore, buyerImportance, titleRole
  );

  // Determine required module
  const requiredModule = (titleRole === 'brand' || titleRole === 'category' || titleRole === 'compound_category')
    ? 'title' : null;

  return {
    info_unit_id: id,
    content,
    type,
    type_tags: typeTags,
    title_role: titleRole,
    allowed_modules: allowedModules,
    required_module: requiredModule,
    forbidden_modules: forbiddenModules,
    priority: routerOverride?.default_priority || (buyerImportance === 'high' ? 9 : buyerImportance === 'medium' ? 6 : 3),
    compression_rank: compressionRank,
    evidence_score: evidenceScore,
    buyer_decision_binding: null,
    variant_scope: inferVariantScope(typeTags),
  };
}

function determineCompressionRank(
  typeTags: string[],
  evidenceScore: number,
  buyerImportance: string,
  titleRole: string | null
): RoutingEntry['compression_rank'] {
  if (titleRole === 'brand' || titleRole === 'category' || titleRole === 'compound_category') return 'cannot_delete';
  if (titleRole === 'critical_spec' || titleRole === 'variant_spec' || titleRole === 'core_differentiator') return 'conditional';
  if (buyerImportance === 'high' && evidenceScore >= 8) return 'delete_last';
  if (evidenceScore < 6 || buyerImportance === 'low') return 'delete_early';
  return 'delete_last';
}

function sanitizeId(name: string): string {
  return name.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '').substring(0, 50);
}
