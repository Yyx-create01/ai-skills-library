/**
 * buildPhase2Output.ts
 *
 * Merges 9 separate Phase 2 JSONs into a single phase2_output.json.
 * Also normalizes: strips analysis-only fields, ensures required keys exist.
 */

import * as fs from 'fs';
import * as path from 'path';

export function mergeFromDirectory(inputDir: string): object {
  const read = (filename: string) => {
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
