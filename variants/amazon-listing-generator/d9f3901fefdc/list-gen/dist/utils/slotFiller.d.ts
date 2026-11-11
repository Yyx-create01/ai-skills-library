/**
 * slotFiller.ts — Info Unit → Module Slot Assembly
 *
 * CRITICAL RULE (Stage 3 Iron Law):
 *   May NOT introduce any new claim, keyword, use case, competitor comparison,
 *   or product attribute that is not present in the routing_table or contract.
 */
import { Stage3Contract, RoutingEntry } from '../types';
/** Get all info_units allowed in a given module, sorted by priority desc */
export declare function getInfoUnitsForModule(contract: Stage3Contract, moduleName: string): RoutingEntry[];
/** Get info_units that MUST appear in a given module */
export declare function getRequiredUnits(contract: Stage3Contract, moduleName: string): RoutingEntry[];
/** Look up an info_unit's content — checks verified_pool first, falls back to routing_table */
export declare function getVerifiedContent(contract: Stage3Contract, infoUnitId: string): string;
/** Check if a term/claim is forbidden in ALL modules */
export declare function isGloballyForbidden(contract: Stage3Contract, text: string): {
    forbidden: boolean;
    match: string;
    reason: string;
};
/** Check if text contains any anti-positioning direction */
export declare function containsAntiPositioning(contract: Stage3Contract, text: string): {
    found: boolean;
    match: string;
};
/**
 * Assemble a comma-separated phrase list from routing entries.
 * Used by highlightsGenerator.
 */
export declare function assembleHighlightsPhrases(entries: RoutingEntry[], contract: Stage3Contract, maxChars: number): string;
/**
 * Find all routing entries with a given type_tag across modules.
 */
export declare function findByTypeTag(contract: Stage3Contract, tag: string): RoutingEntry[];
