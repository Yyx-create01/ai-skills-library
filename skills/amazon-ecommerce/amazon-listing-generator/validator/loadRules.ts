/**
 * loadRules.ts — Layered rule loading with priority merge
 *
 * Priority: project rules > brand rules > category rules > marketplace rules > DEFAULT
 *
 * If no rules files found, uses DEFAULT_RULES and marks rules_source = "default_fallback".
 */

import * as fs from 'fs';
import * as path from 'path';
import { Rules } from './types';

// ─── Default fallback (always available) ──────────────────────────

export const DEFAULT_RULES: Rules = {
  marketplace: 'amazon.com',
  rule_baseline_date: '2026-07-27',
  char_limits: { title: 75, item_highlights: 125, bullet_min: 10, bullet_max: 255, search_terms_bytes: 250 },
  banned_content: ['best', 'guaranteed', '100%', 'professional grade', 'medical grade', 'military grade',
    'eco-friendly', 'sustainable', 'antimicrobial', 'bamboo', 'odor-free', 'chemical-free', 'waterproof',
    'lifetime', 'forever', 'never', 'perfect', 'ultimate', 'superior'],
  category_specific_bans: [],
  required_disclaimers: [],
};

// ─── Loader ────────────────────────────────────────────────────────

export interface RulesLoadResult {
  rules: Rules;
  source: string;  // e.g. "project > brand.ExampleBrand > amazon-us.default" or "default_fallback"
}

export function loadRules(
  projectRulesPath?: string,
  brandRulesPath?: string,
  categoryRulesPath?: string,
  marketplaceRulesPath?: string
): RulesLoadResult {
  const layers: Array<{ source: string; rules: Partial<Rules> }> = [];
  const sources: string[] = [];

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
    return { rules: DEFAULT_RULES, source: 'default_fallback' };
  }

  // Merge: later layers override earlier ones
  const merged: Rules = { ...DEFAULT_RULES };
  for (const layer of layers) {
    const r = layer.rules;
    if (r.marketplace) merged.marketplace = r.marketplace;
    if (r.rule_baseline_date) merged.rule_baseline_date = r.rule_baseline_date;
    if (r.char_limits) merged.char_limits = { ...merged.char_limits, ...r.char_limits };
    if ((r as any).banned_terms) {
      // Flatten banned_terms categories into banned_content
      const bt = (r as any).banned_terms;
      const flattened: string[] = [];
      for (const key of Object.keys(bt)) {
        if (Array.isArray(bt[key])) flattened.push(...bt[key]);
      }
      merged.banned_content = [...new Set([...merged.banned_content, ...flattened])];
    }
    if (r.banned_content) {
      merged.banned_content = [...new Set([...merged.banned_content, ...r.banned_content])];
    }
    if (r.category_specific_bans) {
      merged.category_specific_bans = [...new Set([...merged.category_specific_bans, ...r.category_specific_bans])];
    }
    if ((r as any).brand_rules?.banned_terms) {
      merged.banned_content = [...new Set([...merged.banned_content, ...(r as any).brand_rules.banned_terms])];
    }
    if ((r as any).limits) {
      const l = (r as any).limits;
      if (l.title_max_chars) merged.char_limits.title = l.title_max_chars;
      if (l.item_highlights_max_chars) merged.char_limits.item_highlights = l.item_highlights_max_chars;
      if (l.bullet_max_chars) merged.char_limits.bullet_max = l.bullet_max_chars;
      if (l.bullet_min_chars) merged.char_limits.bullet_min = l.bullet_min_chars;
      if (l.backend_search_terms_max_bytes) merged.char_limits.search_terms_bytes = l.backend_search_terms_max_bytes;
    }
  }

  return { rules: merged, source: sources.join(' > ') };
}

// ─── Helpers ───────────────────────────────────────────────────────

function defaultRulesPath(filename: string): string {
  return path.join(__dirname, '..', '..', 'rules', filename);
}

function readJsonFile(filePath: string): Partial<Rules> {
  try {
    return JSON.parse(fs.readFileSync(filePath, 'utf-8'));
  } catch (e) {
    return {};
  }
}
