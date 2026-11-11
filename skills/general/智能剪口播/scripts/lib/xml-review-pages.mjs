import { readFileSync } from "node:fs";
import { digest, ownsRow, renderSourceXml, retainedPauses, touches, unionIntervals } from "./xml-source.mjs";
import { flowContract } from "./xml-flow-contract.mjs";
import { renderRepetitionXml, repetitionLinks } from "./xml-repetition.mjs";
import { estimateEvidenceTokens } from "./deletion-review-budget.mjs";
import { createRecoveryBlocks } from "./xml-final-review.mjs";
import { initialXmlOutputBudget, fitsInitialXmlOutputPreference } from "./xml-output-budget.mjs";
import { xmlContextBudget, finishXmlContextBudget } from "./xml-context-budget.mjs";
import { inspectShortFragments, shortFragmentPolicy } from "./xml-short-fragments.mjs";
import { semanticUnits, editableSemanticUnit } from "./xml-semantic-catalog.mjs";
import { boundDecision } from "./xml-request-binding.mjs";

function buildPage(source, context, first, last, pageIndex = 0, pageCount = 32) {
  const { basis, initial, basePauses, previewPauses, stage, promptTokens, task, recoveryBlocks, shortFragments } = context;
  const page = { first, last, baseExclusions: basis.exclusions };
  page.shortFragments = shortFragments.filter(item => ownsRow(page, item.first) && ownsRow(page, item.last));
  if (initial) page.recoveryBlocks = recoveryBlocks.filter(item => ownsRow(page, item.first) && ownsRow(page, item.last));
  const words = source.words.filter(w => ownsRow(page, w.row) && !basis.exclusions.some(c => touches(w, c)));
  page.pauses = [...new Map([...basePauses, ...previewPauses].map(p => [p.id, p])).values()]
    .filter(p => p.parts.every(part => ownsRow(page, part.row)));
  const repetition = basis.flow === "repetition";
  const native = repetition ? semanticUnits(source).filter(group => editableSemanticUnit(page, group)) : [];
  const limits = repetition
    ? { maxUnitCuts: Math.min(256, native.length) }
    : { maxCuts: Math.min(256, words.length), maxPauseCuts: Math.min(256, page.pauses.length) };
  const input = { schema: flowContract(basis.flow, stage).inputSchema, flow: basis.flow, flows: basis.flows, stage,
    operation: stage === "initial" ? "prepare_deletion_validation" : "prepare_retained_review",
    analysisId: source.analysisId, baseSnapshotId: basis.snapshotId,
    snapshotId: initial ? digest({ base: basis.snapshotId, plans: initial.evidences.map(boundDecision) }) : basis.snapshotId,
    pageIndex, pageCount, totalDecisionUnitCount: repetition ? semanticUnits(source).filter(group => group.available).length
      : source.words.filter(w => !basis.exclusions.some(c => touches(w, c))).length + basePauses.length,
    ...(repetition ? { editableUnits: native.length ? [native[0].id, native.at(-1).id] : [] }
      : { editableSentences: words.length ? [source.rows[words[0].row].id, source.rows[words.at(-1).row].id] : [] }),
    ...(repetition ? {} : { editableWords: words.length ? [words[0].id, words.at(-1).id] : [], shortFragmentPolicy }), limits };
  if (initial) limits.maxRestorations = page.recoveryBlocks.length;
  if (repetition) {
    if (initial) input.retainedXml = renderRepetitionXml(source, page, {
      exclusions: unionIntervals([...basis.exclusions, ...initial.compiled.exclusions]), pauses: previewPauses, preview: true,
    });
    input[initial ? "recoveryXml" : "sourceXml"] = renderRepetitionXml(source, page, { exclusions: basis.exclusions, pauses: basePauses, preview: true,
      deletionItems: page.recoveryBlocks ?? [] });
  } else {
    if (initial) input.retainedXml = renderSourceXml(source, page, {
      exclusions: unionIntervals([...basis.exclusions, ...initial.compiled.exclusions]), pauses: previewPauses, preview: true, shortFragments: page.shortFragments,
    });
    input[initial ? "recoveryXml" : "sourceXml"] = renderSourceXml(source, page, { exclusions: basis.exclusions, pauses: basePauses, preview: true,
      deletionItems: page.recoveryBlocks ?? [] });
  }
  const pageProfile = initial ? "final" : repetition ? "repetition-initial" : "local-initial";
  input.contextBudget = { ...xmlContextBudget(task, promptTokens, pageProfile),
    ...initialXmlOutputBudget(source, input, words, page.pauses, native) };
  if (initial) input.contextBudget.estimatedRestorationOutputTokens = estimateEvidenceTokens({
    schema: flowContract(basis.flow, stage).outputSchema, flow: basis.flow, stage, reviewComplete: true,
    restorations: page.recoveryBlocks.map(({ id }) => ({ id, reason: "missing_information" })),
    ...(repetition ? { unitCuts: [] } : { cuts: [], pauseCuts: [] }),
  });
  // Include the budget envelope itself with room for its final numeric widths.
  finishXmlContextBudget(input);
  page.input = input;
  return page;
}

export const fitsXmlPage = page => page.input.contextBudget.estimatedTotalTokens <= page.input.contextBudget.maximumTotalTokens
  && (page.input.contextBudget.mode !== "independent" || page.input.contextBudget.estimatedInputTokens <= page.input.contextBudget.maximumInputTokens)
  && page.input.contextBudget.reservedOutputTokens > 0
  && page.input.contextBudget.reservedOutputTokens <= page.input.contextBudget.maximumReviewOutputTokens
  && (page.input.contextBudget.estimatedRestorationOutputTokens ?? 0) <= page.input.contextBudget.reservedOutputTokens
  && Buffer.byteLength(JSON.stringify(page.input), "utf8") <= 1024 * 1024;

export function buildXmlPages(source, { basis, initial, associations = [], fits = fitsXmlPage }) {
  const stage = initial ? "final" : "initial";
  const contract = flowContract(basis.flow, stage);
  const tasks = JSON.parse(readFileSync(new URL("../../model-tasks.json", import.meta.url), "utf8"));
  const task = tasks.tasks[contract.helperId];
  const promptTokens = ["md", "schema.json"].reduce((sum, ext) => sum + estimateEvidenceTokens(
    readFileSync(new URL("../../model/" + contract.modelName + "." + ext, import.meta.url), "utf8")), 2048);
  const basePauses = retainedPauses(source, basis.exclusions);
  const previewPauses = initial ? retainedPauses(source, unionIntervals([...basis.exclusions, ...initial.compiled.exclusions]), basePauses) : [];
  const recoveryBlocks = initial ? createRecoveryBlocks(source, initial.compiled) : [];
  const shortFragments = initial && basis.flow !== "repetition" ? inspectShortFragments(source, [...basis.exclusions, ...initial.compiled.exclusions]).wordRanges : [];
  const context = { basis, initial, basePauses, previewPauses, stage, promptTokens, task, recoveryBlocks, shortFragments };
  const make = (first, last, index, count) => buildPage(source, context, first, last, index, count);
  const whole = make(0, source.rows.length - 1, 0, 1);
  const preferred = page => fits(page) && fitsInitialXmlOutputPreference(page);
  if (preferred(whole)) return [whole];
  const links = [...associations, ...recoveryBlocks.map(item => [item.first, item.last]), ...shortFragments.map(item => [item.first, item.last]),
    ...(basis.flow === "repetition" ? semanticUnits(source).map(group => [group.first, group.last]) : [])];
  const filteredCuts = new Set((initial?.compiled.dataFiltering ?? [])
    .filter(item => item.stage === "initial" && Number.isSafeInteger(item.itemIndex)
      && (item.itemType === "cut" || item.flow === "repetition"))
    .map(item => `${item.pageIndex}:${item.itemIndex}`));
  for (const [pageIndex, e] of (initial?.evidences ?? []).entries()) {
    if (basis.flow === "repetition") links.push(...repetitionLinks(source, {
      unitCuts: e.result.unitCuts.filter((_, itemIndex) => !filteredCuts.has(`${pageIndex}:${itemIndex}`)),
    }));
    else for (const [itemIndex, c] of e.result.cuts.entries()) {
      if (filteredCuts.has(`${pageIndex}:${itemIndex}`)) continue;
      links.push([source.wordById.get(c.from).row, source.wordById.get(c.to).row]);
    }
  }
  // A composite pause is an atomic address, including at a flow transition.
  for (const p of [...basePauses, ...previewPauses]) {
    const rows = p.parts.map(part => part.row); links.push([Math.min(...rows), Math.max(...rows)]);
  }
  const blocks = [];
  for (let first = 0; first < source.rows.length;) {
    let last = first, expanded;
    do {
      expanded = last;
      for (const [a, b] of links) if (a <= last && b >= first) last = Math.max(last, b);
    } while (expanded !== last);
    if (!fits(make(first, last))) throw new Error("XML review dependency group exceeds budget; source was not truncated.");
    blocks.push([first, last]); first = last + 1;
  }
  const pack = accepts => {
    const chunks = [];
    for (const block of blocks) {
      const previous = chunks.at(-1);
      if (previous && accepts(make(previous[0], block[1]))) previous[1] = block[1];
      else chunks.push([...block]);
    }
    return chunks;
  };
  // Never split a required dependency or create extra stages merely to meet
  // the output-density preference. The existing hard budget still applies.
  let chunks = pack(preferred);
  if (chunks.length > 32) chunks = pack(fits);
  if (chunks.length > 32) throw new Error("XML review exceeds 32 pages.");
  return chunks.map(([first, last], i) => make(first, last, i, chunks.length));
}
