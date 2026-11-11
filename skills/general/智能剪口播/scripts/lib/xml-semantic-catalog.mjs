import { ownsRow, touches } from "./xml-source.mjs";

// Installed only by the completed organization evidence compiler. No fallback
// from ASR rows to semantic units: absence is a missing stage, not keep-all.
export function semanticUnits(source) {
  if (!Array.isArray(source.semanticUnits)) throw new Error("Completed semantic organization evidence is required before repetition review.");
  return source.semanticUnits;
}

export const ownsSemanticUnit = (page, unit) => ownsRow(page, unit.first) && ownsRow(page, unit.last);
export const editableSemanticUnit = (page, unit) => unit.available && ownsSemanticUnit(page, unit)
  && !unit.words.some(word => (page.baseExclusions ?? []).some(cut => touches(word, cut)));

export function semanticCoverage(source) {
  const units = semanticUnits(source), unavailable = units.filter(unit => !unit.available);
  return { status: unavailable.length ? "incomplete" : "available", semanticUnitCount: units.filter(unit => unit.available).length,
    nativeBoundaryEvidenceMissing: source.rows.filter(row => !row.nativeSentence).length,
    unreviewableRanges: unavailable.map(unit => ({ assetId: unit.assetId,
      startMs: unit.rows[0].startMs, endMs: unit.rows.at(-1).endMs, reason: "source_word_boundaries_missing" })) };
}
