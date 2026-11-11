/**
 * loadRules.ts — Layered rule loading with priority merge
 *
 * Priority: project rules > brand rules > category rules > marketplace rules > DEFAULT
 *
 * If no rules files found, uses DEFAULT_RULES and marks rules_source = "default_fallback".
 */
import { Rules } from './types';
export declare const DEFAULT_RULES: Rules;
export interface RulesLoadResult {
    rules: Rules;
    source: string;
}
export declare function loadRules(projectRulesPath?: string, brandRulesPath?: string, categoryRulesPath?: string, marketplaceRulesPath?: string): RulesLoadResult;
