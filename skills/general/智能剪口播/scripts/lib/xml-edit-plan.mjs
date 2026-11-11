import { ownsRow, touches, unionIntervals, subtractIntervals } from "./xml-source.mjs";
import { flowContract } from "./xml-flow-contract.mjs";
import { repetitionWordCuts } from "./xml-repetition.mjs";
import { compileFinalRestorations } from "./xml-final-review.mjs";
import { inspectShortFragments } from "./xml-short-fragments.mjs";
import { bindReviewInput } from "./xml-request-binding.mjs";
const cutReasons = { filler: "filler", misspeak: "verbal_mistake", abandoned: "failed_retake",
  repeat: "adjacent_repeat", retake: "failed_retake" };
const allWordFillerEnumerationMinimum = 8;

class FilterableDeletionAddressError extends Error {
  constructor(reason, message) { super(message); this.reason = reason; }
}

function exactKeys(value, required, optional = []) {
  if (!value || typeof value !== "object" || Array.isArray(value)
    || required.some(key => !Object.hasOwn(value, key))
    || Object.keys(value).some(key => !required.includes(key) && !optional.includes(key))) {
    throw new Error("XML edit plan has missing or unsupported fields.");
  }
}

export function resolveWordRange(source, page, from, to) {
  const first = source.wordById.get(from), last = source.wordById.get(to);
  if (!first || !last) throw new FilterableDeletionAddressError("local_word_unknown",
    `XML edit has an unknown word ID: from=${from}, to=${to}.`);
  if (first.assetId !== last.assetId) throw new FilterableDeletionAddressError("local_word_cross_asset",
    `XML edit has cross-asset word IDs: from=${from}, to=${to}.`);
  if (last.index < first.index) throw new FilterableDeletionAddressError("local_word_reversed",
    `XML edit has reversed word IDs: from=${from} comes after to=${to}.`);
  const base = page.baseExclusions ?? [];
  const active = word => !base.some(cut => touches(word, cut));
  const interval = { assetId: first.assetId, startMs: first.startMs, endMs: last.endMs };
  if (!active(first) || !active(last)) {
    const addressed = source.words.slice(first.index, last.index + 1);
    if (addressed.some(word => !ownsRow(page, word.row))) throw new FilterableDeletionAddressError(
      "local_word_outside_page", "XML edit references a foreign or read-only word.");
    // A deletion entirely covered by the frozen prior flow is an idempotent
    // no-op. Never trim a partly surviving range or invent a replacement ID.
    if (!subtractIntervals(interval, base).length) return { words: [], intervals: [],
      noEffectReason: subtractIntervals(interval, page.priorFlowExclusions ?? base).length
        ? "already_deleted_by_initial_review" : "already_deleted_by_previous_flow" };
  }
  if (!active(first) || !active(last)) throw new FilterableDeletionAddressError(
    "local_word_unavailable", "XML edit references a word absent from this flow's base.");
  const words = source.words.slice(first.index, last.index + 1).filter(active);
  if (words.some(word => !ownsRow(page, word.row) || word.assetId !== first.assetId)) {
    throw new FilterableDeletionAddressError("local_word_outside_page", "XML edit references a foreign or read-only word.");
  }
  const asset = source.assets.find(a => a.assetId === first.assetId);
  if (!asset.ranges.some(range => range.startMs <= interval.startMs && interval.endMs <= range.endMs)
    || words.some((word, i) => i > 0 && word.startMs < words[i - 1].endMs)
    || source.unknown.some(row => touches(row, interval))) throw new Error("XML edit crosses unavailable or overlapping speech.");
  const selected = new Set(words.map(word => word.id));
  const intervals = subtractIntervals(interval, base);
  if (source.words.some(word => active(word) && !selected.has(word.id) && intervals.some(part => touches(word, part)))) throw new Error("XML edit would cut an unselected word.");
  return { words, intervals };
}

export function compileXmlPlans(source, pages, evidences) {
  if (pages.length !== evidences.length) throw new Error("XML edit requires every ordered review page.");
  const entries = [], dataFiltering = [], finalReviewRestorations = [];
  for (let i = 0; i < pages.length; i++) {
    const page = pages[i], evidence = evidences[i], result = evidence?.result;
    const contract = flowContract(page.input.flow, page.input.stage);
    bindReviewInput(source, page, evidence, contract, i, pages.length);
    const repetition = page.input.flow === "repetition";
    exactKeys(result, ["schema", "flow", "stage", "reviewComplete",
      ...(page.input.stage === "final" ? ["restorations"] : []),
      ...(repetition ? ["unitCuts"] : ["cuts", "pauseCuts"])]);
    if (result.schema !== contract.outputSchema || page.input.schema !== contract.inputSchema
      || result.flow !== page.input.flow || result.stage !== page.input.stage) {
      throw new Error(`XML edit schema or snapshot binding is invalid: pageIndex=${i}.`);
    }
    if (result.reviewComplete !== true) throw new Error(`XML edit completion is invalid: pageIndex=${i}.`);
    if (!repetition && (!Array.isArray(result.cuts) || !Array.isArray(result.pauseCuts))) {
      throw new Error(`XML edit output arrays are invalid: pageIndex=${i}.`);
    }
    if (!repetition) {
      const editableWords = source.words.filter(word => ownsRow(page, word.row)
        && !(page.baseExclusions ?? []).some(cut => touches(word, cut)));
      const singletonFillers = new Set(result.cuts.filter(cut => cut?.kind === "filler" && cut.from === cut.to).map(cut => cut.from));
      if (editableWords.length >= allWordFillerEnumerationMinimum && editableWords.every(word => singletonFillers.has(word.id))) {
        throw new Error(`local_review_enumerates_every_word_as_filler:pageIndex=${i}:editableWords=${editableWords.length}:fillerSingletons=${singletonFillers.size}`);
      }
      if (result.cuts.length > page.input.limits.maxCuts) {
        throw new Error(`XML edit cut output limit exceeded: pageIndex=${i}:actualCuts=${result.cuts.length}:maxCuts=${page.input.limits.maxCuts}.`);
      }
      if (result.pauseCuts.length > page.input.limits.maxPauseCuts) {
        throw new Error(`XML edit pause output limit exceeded: pageIndex=${i}:actualPauseCuts=${result.pauseCuts.length}:maxPauseCuts=${page.input.limits.maxPauseCuts}.`);
      }
    }
    let actionPage = page;
    if (page.input.stage === "final") {
      const reviewed = compileFinalRestorations(page, result.restorations);
      entries.push(...reviewed.entries);
      finalReviewRestorations.push(...reviewed.audit);
      actionPage = { ...page, baseExclusions: unionIntervals([...(page.baseExclusions ?? []), ...reviewed.entries]),
        priorFlowExclusions: page.baseExclusions ?? [] };
    }
    let cuts = result.cuts;
    if (repetition) {
      for (const cut of result.unitCuts ?? []) {
        exactKeys(cut, ["from", "to", "kind"]);
        if (!contract.kinds.includes(cut.kind)) throw new Error("XML edit has an unsupported flow deletion type.");
      }
      const projected = repetitionWordCuts(source, page, result);
      dataFiltering.push(...projected.filtered.map(item => ({ flow: result.flow, stage: result.stage,
        pageIndex: i, ...item, addedDeletionMs: 0 })));
      cuts = projected.cuts;
    }
    for (const [itemIndex, cut] of cuts.entries()) {
      exactKeys(cut, ["from", "to", "kind"]);
      if (!contract.kinds.includes(cut.kind)) throw new Error("XML edit has an unsupported flow deletion type.");
      let resolved;
      try { resolved = resolveWordRange(source, actionPage, cut.from, cut.to); }
      catch (error) {
        if (!(error instanceof FilterableDeletionAddressError)) throw error;
        dataFiltering.push({ flow: result.flow, stage: result.stage, pageIndex: i, itemType: repetition ? "unitCut" : "cut",
          itemIndex, cut, reason: error.reason, addedDeletionMs: 0 });
        continue;
      }
      const { words, intervals, noEffectReason } = resolved;
      if (noEffectReason) dataFiltering.push({ flow: result.flow, stage: result.stage, pageIndex: i, cut, reason: noEffectReason, addedDeletionMs: 0 });
      for (const interval of intervals) entries.push({ ...interval, reason: cutReasons[cut.kind],
        evidenceWords: words.filter(w => touches(w, interval)).map(w => w.text).join(""), pageIndex: i, flow: result.flow, originStage: result.stage, cut });
    }
    for (const [itemIndex, id] of (repetition ? [] : result.pauseCuts).entries()) {
      if (typeof id !== "string") throw new Error("XML pause deletion ID is invalid.");
      const pause = page.pauses.find(p => p.id === id);
      if (!pause || pause.parts.some(part => !ownsRow(page, part.row))) {
        dataFiltering.push({ flow: result.flow, stage: result.stage, pageIndex: i, itemType: "pauseCut",
          itemIndex, pauseId: id, reason: "local_pause_outside_page_or_unknown", addedDeletionMs: 0 });
        continue;
      }
      for (const part of pause.parts) {
        if (source.words.some(w => touches(w, part)) || source.unknown.some(u => touches(u, part))) throw new Error("XML pause intersects speech.");
        for (const remaining of subtractIntervals(part, actionPage.baseExclusions ?? [])) {
          entries.push({ ...remaining, reason: "pause", evidenceWords: "", pageIndex: i, flow: result.flow, originStage: result.stage, pauseId: id });
        }
      }
    }
  }
  const automatic = inspectShortFragments(source, [...(pages[0]?.baseExclusions ?? []), ...entries]);
  entries.push(...automatic.automaticEntries.map(entry => ({ ...entry, flow: pages[0].input.flow, stage: pages[0].input.stage })));
  const exclusions = unionIntervals(entries);
  const actionCount = new Set(entries.filter(entry => !entry.automaticRule).map(entry =>
    JSON.stringify([entry.flow, entry.originStage, entry.initialPageIndex ?? entry.pageIndex, entry.cut ?? entry.pauseId]))).size;
  return { entries, exclusions, dataFiltering, finalReviewRestorations, actionCount };
}
