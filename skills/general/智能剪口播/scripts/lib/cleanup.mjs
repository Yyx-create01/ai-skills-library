import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { createXmlSource, subtractIntervals, touches, unionIntervals } from "./xml-source.mjs";
import { resolveXmlFlows } from "./xml-cleanup-flows.mjs";
import { isXmlPlan } from "./xml-flow-contract.mjs";
import { deduplicateHighRecallCandidates } from "./high-recall-candidates.mjs";
import { semanticCoverage } from "./xml-semantic-catalog.mjs";
import { semanticHelper, semanticOutput, buildSemanticPages, compileSemanticUnits } from "./xml-semantic-units.mjs";
import { inspectLongSilences } from "./xml-short-fragments.mjs";
import { estimateEvidenceTokens } from "./deletion-review-budget.mjs";
const maximumAnalysisOutputBytes = 3 * 1024 * 1024;
const maximumFinalizeOutputBytes = 512 * 1024;
const maximumTimelineMs = 2 * 60 * 60 * 1000;
const maximumAnalysisPageMs = 15 * 60 * 1000;
const maximumAnalysisPages = 32;
const maximumAnalysisInputTokens = 32000;
const maximumRetainedRunsPerPage = 24;
const maximumAnalysisUnitsPerPage = 384;
const maximumBoundaryContextUtterancesPerSide = 6;
const maximumBoundaryContextGapMs = 3_000;
const minimumAddressableGapMs = 300;

export function analysisResult(values, requestedPage = 0) {
  const transcripts = splitAnalysisInputs(values);
  const assets = transcripts.map((transcript) => analysisAsset(transcript));
  const totalDurationMs = assets.reduce((sum, asset) => sum + asset.ranges.reduce((assetSum, range) => assetSum + range.endMs - range.startMs, 0), 0);
  if (totalDurationMs > maximumTimelineMs) throw new Error("Speaker-cut supports at most two hours per timeline.");
  const analysisId = stableAnalysisId(assets);
  const requestReserveTokens = analysisRequestReserveTokens();
  const fitsInputCeiling = (pageAssets) => requestReserveTokens + estimateEvidenceTokens(analysisPagePayload({
    assets,
    pageAssets,
    pageIndex: maximumAnalysisPages - 1,
    pageCount: maximumAnalysisPages,
    analysisId,
    totalDurationMs,
    // Use a deliberately wide value while paging so the final exact count cannot
    // grow the serialized envelope beyond the accepted estimate.
    totalDecisionUnitCount: 999999999,
  })) <= maximumAnalysisInputTokens;
  const pages = cleanupAnalysisPages(assets, maximumAnalysisUnitsPerPage, fitsInputCeiling);
  if (pages.length === 0 || pages.length > maximumAnalysisPages) {
    throw new Error(`Speaker-cut cleanup requires 1 to ${maximumAnalysisPages} sentence-safe analysis pages.`);
  }
  if (!Number.isSafeInteger(requestedPage) || requestedPage < 0 || requestedPage >= pages.length) {
    throw new Error(`Speaker-cut analyze page must be between 0 and ${pages.length - 1}.`);
  }
  const pageAssets = pages[requestedPage];
  const result = analysisPagePayload({
    assets,
    pageAssets,
    pageIndex: requestedPage,
    pageCount: pages.length,
    analysisId,
    totalDurationMs,
    totalDecisionUnitCount: pages.reduce((sum, page) => sum + page.reduce((pageSum, asset) => pageSum + asset.wordUnitCount + asset.gapUnitCount, 0), 0),
  });
  if (requestReserveTokens + estimateEvidenceTokens(result) > maximumAnalysisInputTokens) {
    throw new Error(`Speaker-cut high-recall page exceeds the ${maximumAnalysisInputTokens}-token input ceiling.`);
  }
  assertOutputSize(result, maximumAnalysisOutputBytes, "analyze");
  return result;
}

function analysisPagePayload({ assets, pageAssets, pageIndex, pageCount, analysisId, totalDurationMs, totalDecisionUnitCount }) {
  return {
    schema: "studio.edit.speaker-cut.analysis.v14",
    operation: "analyze",
    mode: "full_timeline",
    analysisId,
    pageIndex,
    pageCount,
    assetIds: assets.map((asset) => asset.assetId),
    layouts: {
      utterance: ["utteranceOrdinal", "startMs", "endMs", "speaker", "words"],
      word: ["unitId", "text", "startOffsetMs", "durationMs"],
      gap: ["unitId", "startMs", "durationMs", "beforeUnitId?", "afterUnitId?"],
      boundaryContext: ["side", "text", "speaker"],
      exactRepeat: ["startUtteranceOrdinal", "endUtteranceOrdinal"],
      terminal: ["utteranceOrdinal", "trailingGapId", "trailingGapDurationMs"],
    },
    totalDurationMs,
    totalDecisionUnitCount,
    assets: pageAssets.map((asset, pageAssetIndex) => compactAnalysisAsset(asset, pageIndex, pageAssetIndex)),
    truncated: false,
  };
}

let cachedAnalysisRequestReserveTokens;
function analysisRequestReserveTokens() {
  if (cachedAnalysisRequestReserveTokens !== undefined) return cachedAnalysisRequestReserveTokens;
  const tasks = JSON.parse(readFileSync(new URL("../../model-tasks.json", import.meta.url), "utf8"));
  const task = tasks.tasks?.review_deletions;
  if (!task?.prompt || !task?.schema) throw new Error("Speaker-cut high-recall model contract is missing.");
  cachedAnalysisRequestReserveTokens = [task.prompt, task.schema].reduce((sum, path) => sum + estimateEvidenceTokens(
    readFileSync(new URL(`../../${path}`, import.meta.url), "utf8")), 2048);
  return cachedAnalysisRequestReserveTokens;
}

function compactAnalysisAsset(asset, pageIndex, pageAssetIndex) {
  const exactRepeatRuns = exactAdjacentRepeatRuns(asset.utterances);
  const compactWordIdBySourceId = new Map();
  let wordOrdinal = 0;
  const utterances = asset.utterances.map((utterance, utteranceOrdinal) => [
    utteranceOrdinal,
    utterance.startMs,
    utterance.endMs,
    utterance.speaker ?? "",
    utterance.words.map((word) => {
      const unitId = `p${pageIndex}a${pageAssetIndex}w${wordOrdinal}`;
      wordOrdinal += 1;
      compactWordIdBySourceId.set(word.unitId, unitId);
      return [unitId, word.text, word.startMs - utterance.startMs, word.endMs - word.startMs];
    }),
  ]);
  const compactGapIdBySourceId = new Map();
  const gaps = asset.gaps.map((gap, gapOrdinal) => {
    const unitId = `p${pageIndex}a${pageAssetIndex}g${gapOrdinal}`;
    compactGapIdBySourceId.set(gap.unitId, unitId);
    return [
      unitId,
      gap.startMs,
      gap.durationMs,
      compactWordIdBySourceId.get(gap.beforeUnitId) ?? "",
      compactWordIdBySourceId.get(gap.afterUnitId) ?? "",
    ];
  });
  const terminal = terminalUtteranceEvidence(asset, compactGapIdBySourceId);
  return {
    assetId: asset.assetId,
    ranges: asset.ranges,
    ...(asset.playback ? { playback: asset.playback } : {}),
    utterances,
    ...(asset.utterances.some(u => !u.words.length) ? { readonlyTexts: asset.utterances.flatMap((u, i) => u.words.length ? [] : [[i, u.text]]) } : {}),
    gaps,
    ...(exactRepeatRuns.length > 0 ? { exactRepeatRuns } : {}),
    ...(terminal ? { terminal } : {}),
    ...(asset.boundaryContext ? { boundaryContext: compactBoundaryContext(asset.boundaryContext) } : {}),
  };
}

function compactBoundaryContext(boundaryContext) {
  return [
    ...boundaryContext.previousUtterances.map((utterance) => ["previous", utterance.text, utterance.speaker ?? ""]),
    ...boundaryContext.nextUtterances.map((utterance) => ["next", utterance.text, utterance.speaker ?? ""]),
  ];
}

function exactAdjacentRepeatRuns(utterances) {
  const result = [];
  let start = 0;
  while (start < utterances.length) {
    const text = normalizedExactRepeatText(utterances[start]?.text);
    let end = start;
    while (text && end + 1 < utterances.length
      && normalizedExactRepeatText(utterances[end + 1]?.text) === text) end += 1;
    if (text && end > start) result.push([start, end]);
    start = end + 1;
  }
  return result;
}

function normalizedExactRepeatText(value) {
  return typeof value === "string" ? value.normalize("NFKC").replace(/\s+/g, "").trim() : "";
}

function terminalUtteranceEvidence(asset, compactGapIdBySourceId) {
  if (asset.utterances.length === 0 || asset.ranges.at(-1)?.endMs !== asset.sourceEndMs) return undefined;
  const trailingGap = [...asset.gaps].reverse().find((gap) => !gap.afterUnitId);
  if (!trailingGap || trailingGap.endMs !== asset.sourceEndMs) return undefined;
  const compactGapId = compactGapIdBySourceId.get(trailingGap.unitId);
  if (!compactGapId) throw new Error("Speaker-cut terminal gap is missing from the compact page.");
  return [asset.utterances.length - 1, compactGapId, trailingGap.durationMs];
}

function expandedAnalysisPage(value) {
  if (!plainObject(value)
    || value.schema !== "studio.edit.speaker-cut.analysis.v14"
    || !plainObject(value.layouts)
    || JSON.stringify(value.layouts.utterance) !== JSON.stringify(["utteranceOrdinal", "startMs", "endMs", "speaker", "words"])
    || JSON.stringify(value.layouts.word) !== JSON.stringify(["unitId", "text", "startOffsetMs", "durationMs"])
    || JSON.stringify(value.layouts.gap) !== JSON.stringify(["unitId", "startMs", "durationMs", "beforeUnitId?", "afterUnitId?"])
    || JSON.stringify(value.layouts.boundaryContext) !== JSON.stringify(["side", "text", "speaker"])
    || JSON.stringify(value.layouts.exactRepeat) !== JSON.stringify(["startUtteranceOrdinal", "endUtteranceOrdinal"])
    || JSON.stringify(value.layouts.terminal) !== JSON.stringify(["utteranceOrdinal", "trailingGapId", "trailingGapDurationMs"])
    || !Array.isArray(value.assets)) {
    throw new Error("Speaker-cut analysis requires the compact analysis.v14 layout.");
  }
  return {
    ...value,
    assets: value.assets.map((asset, assetIndex) => expandedAnalysisAsset(asset, assetIndex, value.pageIndex)),
  };
}

function expandedAnalysisAsset(asset, assetIndex, pageIndex) {
  if (!plainObject(asset) || !Array.isArray(asset.utterances) || !Array.isArray(asset.gaps)) {
    throw new Error(`Speaker-cut analysis contains an invalid compact asset at ${assetIndex}.`);
  }
  const utterances = asset.utterances.map((utterance, utteranceIndex) => {
    if (!Array.isArray(utterance)
      || utterance.length !== 5
      || utterance[0] !== utteranceIndex
      || !Number.isFinite(utterance[1])
      || !Number.isFinite(utterance[2])
      || utterance[1] < 0
      || utterance[2] <= utterance[1]
      || typeof utterance[3] !== "string"
      || !Array.isArray(utterance[4])) {
      throw new Error(`Speaker-cut analysis contains an invalid compact utterance at ${assetIndex}:${utteranceIndex}.`);
    }
    const startMs = utterance[1];
    const endMs = utterance[2];
    const words = utterance[4].map((word, wordIndex) => {
      if (!Array.isArray(word)
        || word.length !== 4
        || !nonEmptyString(word[0])
        || !nonEmptyString(word[1])
        || !Number.isSafeInteger(word[2])
        || !Number.isSafeInteger(word[3])
        || word[2] < 0
        || word[3] <= 0) {
        throw new Error(`Speaker-cut analysis contains an invalid compact word at ${assetIndex}:${utteranceIndex}:${wordIndex}.`);
      }
      const wordStartMs = startMs + word[2];
      const wordEndMs = wordStartMs + word[3];
      if (wordEndMs > endMs) {
        throw new Error(`Speaker-cut analysis contains an out-of-range compact word at ${assetIndex}:${utteranceIndex}:${wordIndex}.`);
      }
      return { unitId: word[0], text: word[1], startMs: wordStartMs, endMs: wordEndMs };
    });
    return {
      utteranceId: `p${pageIndex}a${assetIndex}u${utteranceIndex}`,
      ...(utterance[3] ? { speaker: utterance[3] } : {}),
      text: words.length ? words.map((word) => word.text).join("") : asset.readonlyTexts?.find(([index]) => index === utteranceIndex)?.[1],
      startMs,
      endMs,
      words,
    };
  });
  const gaps = asset.gaps.map((gap, gapIndex) => {
    if (!Array.isArray(gap)
      || gap.length !== 5
      || !nonEmptyString(gap[0])
      || !Number.isSafeInteger(gap[1])
      || !Number.isSafeInteger(gap[2])
      || gap[1] < 0
      || gap[2] <= 0
      || typeof gap[3] !== "string"
      || typeof gap[4] !== "string") {
      throw new Error(`Speaker-cut analysis contains an invalid compact gap at ${assetIndex}:${gapIndex}.`);
    }
    return {
      unitId: gap[0],
      startMs: gap[1],
      endMs: gap[1] + gap[2],
      durationMs: gap[2],
      ...(gap[3] ? { beforeUnitId: gap[3] } : {}),
      ...(gap[4] ? { afterUnitId: gap[4] } : {}),
    };
  });
  return {
    ...asset,
    utteranceCount: utterances.length,
    wordUnitCount: utterances.reduce((sum, utterance) => sum + utterance.words.length, 0),
    gapUnitCount: gaps.length,
    utterances,
    gaps,
  };
}

function cleanupAnalysisPages(assets, maximumUnitsPerPage, fitsInputCeiling) {
  const sourceAssets = new Map(assets.map((asset) => [asset.assetId, asset]));
  const fitsPage = (page) => fitsInputCeiling(pageWithBoundaryContext(page, sourceAssets));
  const pieces = assets.flatMap((asset) => asset.ranges.flatMap((range) => splitAnalysisRange(asset, range, maximumUnitsPerPage)
    .map((part) => analysisAssetSlice(asset, part.startMs, part.endMs))
    .flatMap((piece) => splitAnalysisPieceByInputBudget(piece, asset, maximumUnitsPerPage, fitsPage))));
  const pages = [];
  for (const piece of pieces) {
    const durationMs = piece.ranges[0].endMs - piece.ranges[0].startMs;
    const unitCount = piece.wordUnitCount + piece.gapUnitCount;
    const page = pages.at(-1);
    const pageDurationMs = page?.reduce((sum, asset) => sum + asset.ranges.reduce((assetSum, range) => assetSum + range.endMs - range.startMs, 0), 0) ?? 0;
    const pageUnitCount = page?.reduce((sum, asset) => sum + asset.wordUnitCount + asset.gapUnitCount, 0) ?? 0;
    if (!page
      || pageDurationMs + durationMs > maximumAnalysisPageMs
      || pageUnitCount + unitCount > maximumUnitsPerPage
      || !fitsPage([...page, piece])) pages.push([piece]);
    else page.push(piece);
  }
  return pages.map((page) => pageWithBoundaryContext(page, sourceAssets));
}

function splitAnalysisPieceByInputBudget(piece, sourceAsset, maximumUnitsPerPage, fitsPage) {
  const fitsPiece = (candidate) => candidate.wordUnitCount + candidate.gapUnitCount <= maximumUnitsPerPage
    && fitsPage([candidate]);
  if (fitsPiece(piece)) return [piece];
  const utterances = piece.utterances;
  if (utterances.length < 2) {
    throw new Error(`Speaker-cut high-recall dependency group exceeds the ${maximumAnalysisInputTokens}-token input ceiling; source was not truncated.`);
  }
  const range = piece.ranges[0];
  const result = [];
  let startMs = range.startMs;
  let firstUtteranceIndex = 0;
  for (let utteranceIndex = 0; utteranceIndex < utterances.length; utteranceIndex += 1) {
    const endMs = utteranceIndex + 1 < utterances.length ? utterances[utteranceIndex + 1].startMs : range.endMs;
    const candidate = analysisAssetSlice(sourceAsset, startMs, endMs);
    if (fitsPiece(candidate)) continue;
    if (utteranceIndex === firstUtteranceIndex) {
      throw new Error(`Speaker-cut high-recall dependency group exceeds the ${maximumAnalysisInputTokens}-token input ceiling; source was not truncated.`);
    }
    const splitAtMs = utterances[utteranceIndex].startMs;
    const accepted = analysisAssetSlice(sourceAsset, startMs, splitAtMs);
    if (!fitsPiece(accepted)) {
      throw new Error(`Speaker-cut high-recall dependency group exceeds the ${maximumAnalysisInputTokens}-token input ceiling; source was not truncated.`);
    }
    result.push(accepted);
    startMs = splitAtMs;
    firstUtteranceIndex = utteranceIndex;
  }
  const tail = analysisAssetSlice(sourceAsset, startMs, range.endMs);
  if (!fitsPiece(tail)) {
    throw new Error(`Speaker-cut high-recall dependency group exceeds the ${maximumAnalysisInputTokens}-token input ceiling; source was not truncated.`);
  }
  result.push(tail);
  return result;
}

function pageWithBoundaryContext(page, sourceAssets) {
  const ownedUtteranceIds = new Set(page.flatMap((asset) => asset.utterances.map((utterance) => utterance.utteranceId)));
  const emittedContextIds = new Set();
  return page.map((asset) => {
    const source = sourceAssets.get(asset.assetId);
    if (!source) throw new Error(`Speaker-cut cleanup page references unknown asset ${asset.assetId}.`);
    const startMs = asset.ranges[0].startMs;
    const endMs = asset.ranges[0].endMs;
    const previousUtterances = source.utterances.filter((utterance) => (
      utterance.endMs <= startMs
      && startMs - utterance.endMs <= maximumBoundaryContextGapMs
      && !ownedUtteranceIds.has(utterance.utteranceId)
      && !emittedContextIds.has(utterance.utteranceId)
    )).slice(-maximumBoundaryContextUtterancesPerSide);
    const nextUtterances = source.utterances.filter((utterance) => (
      utterance.startMs >= endMs
      && utterance.startMs - endMs <= maximumBoundaryContextGapMs
      && !ownedUtteranceIds.has(utterance.utteranceId)
      && !emittedContextIds.has(utterance.utteranceId)
    )).slice(0, maximumBoundaryContextUtterancesPerSide);
    previousUtterances.forEach((utterance) => emittedContextIds.add(utterance.utteranceId));
    nextUtterances.forEach((utterance) => emittedContextIds.add(utterance.utteranceId));
    if (previousUtterances.length === 0 && nextUtterances.length === 0) return { ...asset, sourceEndMs: source.sourceEndMs };
    return {
      ...asset,
      sourceEndMs: source.sourceEndMs,
      boundaryContext: {
        previousUtterances: previousUtterances.map(readOnlyBoundaryUtterance),
        nextUtterances: nextUtterances.map(readOnlyBoundaryUtterance),
      },
    };
  });
}

function readOnlyBoundaryUtterance(utterance) {
  return {
    startMs: utterance.startMs,
    endMs: utterance.endMs,
    text: utterance.text,
    ...(utterance.speaker ? { speaker: utterance.speaker } : {}),
  };
}

function splitAnalysisRange(asset, range, maximumUnitsPerPage) {
  return splitAnalysisRangeByDuration(asset, range).flatMap((part) => (
    splitAnalysisRangeByUnitCount(asset, part, maximumUnitsPerPage)
  ));
}

function splitAnalysisRangeByDuration(asset, range) {
  const result = [];
  let startMs = range.startMs;
  while (range.endMs - startMs > maximumAnalysisPageMs) {
    const targetEndMs = startMs + maximumAnalysisPageMs;
    const crossing = asset.utterances.find((utterance) => utterance.startMs < targetEndMs && utterance.endMs > targetEndMs);
    const endMs = crossing ? crossing.startMs : targetEndMs;
    if (endMs <= startMs) {
      throw new Error("Speaker-cut cannot create a sentence-safe cleanup page because one ASR utterance exceeds fifteen minutes.");
    }
    result.push({ startMs, endMs });
    startMs = endMs;
  }
  result.push({ startMs, endMs: range.endMs });
  return result;
}

function splitAnalysisRangeByUnitCount(asset, range, maximumUnitsPerPage) {
  const whole = analysisAssetSlice(asset, range.startMs, range.endMs);
  if (whole.wordUnitCount + whole.gapUnitCount <= maximumUnitsPerPage) return [range];
  const utterances = asset.utterances.filter((utterance) => (
    range.startMs <= utterance.startMs && utterance.endMs <= range.endMs
  ));
  if (utterances.length < 2) return [range];

  const result = [];
  let startMs = range.startMs;
  let firstUtteranceIndex = 0;
  for (let utteranceIndex = 0; utteranceIndex < utterances.length; utteranceIndex += 1) {
    const endMs = utteranceIndex + 1 < utterances.length
      ? utterances[utteranceIndex + 1].startMs
      : range.endMs;
    const slice = analysisAssetSlice(asset, startMs, endMs);
    const unitCount = slice.wordUnitCount + slice.gapUnitCount;
    if (unitCount <= maximumUnitsPerPage || utteranceIndex === firstUtteranceIndex) continue;
    const splitAtMs = utterances[utteranceIndex].startMs;
    if (splitAtMs <= startMs) throw new Error("Speaker-cut cannot create a sentence-safe unit-bounded cleanup page.");
    result.push({ startMs, endMs: splitAtMs });
    startMs = splitAtMs;
    firstUtteranceIndex = utteranceIndex;
  }
  result.push({ startMs, endMs: range.endMs });
  return result;
}

function analysisAssetSlice(asset, startMs, endMs) {
  const utterances = asset.utterances.filter((utterance) => startMs <= utterance.startMs && utterance.endMs <= endMs);
  if (asset.utterances.some((utterance) => utterance.startMs < endMs && startMs < utterance.endMs
    && !(startMs <= utterance.startMs && utterance.endMs <= endMs))) {
    throw new Error("Speaker-cut cleanup page split an ASR utterance.");
  }
  const words = utterances.flatMap((utterance) => utterance.words);
  const gaps = addressableGaps(words, utterances.filter((utterance) => utterance.words.length === 0), startMs, endMs, asset.assetId);
  return {
    assetId: asset.assetId,
    ranges: [{ startMs, endMs }],
    ...(asset.playback ? { playback: asset.playback } : {}),
    utteranceCount: utterances.length,
    wordUnitCount: words.length,
    gapUnitCount: gaps.length,
    utterances,
    gaps,
  };
}

function stableAnalysisId(assets) {
  const identity = {
    mode: "full_timeline",
    assets: assets.map((asset) => ({
      assetId: asset.assetId,
      ranges: asset.ranges,
      utterances: asset.utterances.map((utterance) => [utterance.utteranceId, utterance.startMs, utterance.endMs]),
    })),
  };
  return `analysis_${createHash("sha256").update(JSON.stringify(identity)).digest("hex").slice(0, 20)}`;
}

function analysisAsset(transcript) {
  const assetId = nonEmptyString(transcript?.assetId);
  if (!assetId) throw new Error("Speaker-cut transcript requires one assetId.");
  const utterances = normalizedUtterances(transcript, assetId);
  if (utterances.length === 0) throw new Error("Speaker-cut transcript requires at least one utterance.");
  const transcriptStartMs = transcript.sourceWindow?.startMs ?? (Number.isFinite(Number(transcript.durationMs)) ? 0 : utterances[0].startMs);
  const transcriptEndMs = transcript.sourceWindow?.endMs ?? transcriptDurationMs(transcript, utterances);
  if (transcriptEndMs <= transcriptStartMs) throw new Error("Speaker-cut transcript must have positive duration.");
  const ranges = [{ startMs: transcriptStartMs, endMs: transcriptEndMs }];
  const scopedUtterances = utterances.flatMap((utterance) => projectUtteranceToRanges(utterance, ranges));
  const gaps = ranges.flatMap((range) => {
    const rangeUtterances = scopedUtterances.filter((utterance) => range.startMs <= utterance.startMs && utterance.endMs <= range.endMs);
    const words = rangeUtterances.flatMap((utterance) => utterance.words);
    return addressableGaps(words, rangeUtterances.filter((utterance) => utterance.words.length === 0), range.startMs, range.endMs, assetId);
  });
  const result = {
    assetId,
    ...(transcript.playback ? { playback: transcript.playback } : {}),
    sourceEndMs: transcriptEndMs,
    ranges,
    utteranceCount: scopedUtterances.length,
    wordUnitCount: scopedUtterances.reduce((sum, utterance) => sum + utterance.words.length, 0),
    gapUnitCount: gaps.length,
    utterances: scopedUtterances,
    gaps,
  };
  return result;
}

export function finalizeResult(values, options = {}) {
  return finalizeXmlCleanup(values, options);
}

export function nativeSentenceRows(transcripts) {
  return transcripts.flatMap(transcript => {
    const asset = analysisAsset(transcript);
    return asset.utterances.map(row => ({ assetId: asset.assetId, startMs: row.startMs, endMs: row.endMs,
      nativeSentence: row.nativeSentence ?? null }));
  });
}

function xmlCleanupContext(values, options = {}) {
  const highs = values.filter(value => value?.result?.schema === "studio.edit.speaker-cut.review-deletions.v5");
  const rest = values.slice(highs.length);
  const organizations = rest.filter(value => value?.helperId === semanticHelper);
  const reviews = rest.slice(organizations.length);
  if (!highs.length || highs.some(e => e.helperId !== "review_deletions")
    || highs.some((value, i) => value !== values[i])
    || organizations.some((value, i) => value !== rest[i] || value.result?.schema !== semanticOutput)
    || reviews.some(e => !isXmlPlan(e?.result))) throw new Error("XML cleanup rejects old schemas or out-of-order evidence.");
  if (typeof highs[0].query === "string" && values.some(value => value.query !== highs[0].query)) throw new Error("XML cleanup requires the unchanged original Query across all evidence.");
  const highPages = normalizedReviewPages(highs);
  const analysis = structuredClone(mergedAnalysis(highPages.map(p => p.analysis)));
  const nativeRows = new Map((options.nativeSentenceRows ?? []).map(row => [JSON.stringify([row.assetId, row.startMs, row.endMs]), row.nativeSentence]));
  for (const asset of analysis.assets) for (const row of asset.utterances) {
    row.nativeSentence = nativeRows.get(JSON.stringify([asset.assetId, row.startMs, row.endMs])) ?? null;
  }
  if (analysis.mode !== "full_timeline") throw new Error("XML cleanup requires full_timeline analysis.");
  // prepare_source already froze executable resource windows. Reuse them
  // unchanged for review, preview and final Selection compilation.
  const source = createXmlSource(analysis);
  const byUnit = new Map(source.words.map(w => [w.unitId, w]));
  const associations = highPages.flatMap(page => page.review.deletions.flatMap(cut => {
    const a = byUnit.get(cut.startUnitId), b = byUnit.get(cut.endUnitId);
    return a && b && a.assetId === b.assetId ? [[Math.min(a.row, b.row), Math.max(a.row, b.row)]] : [];
  }));
  const highRecallDataFiltering = highPages.flatMap(page => page.duplicateCandidates.map(item => ({
    analysisId: page.analysis.analysisId, pageIndex: page.analysis.pageIndex,
    reason: "duplicate_high_recall_candidate", ...item,
  })));
  if (organizations.length) {
    const flows = options.flows ?? organizations[0].input?.flows;
    if (reviews.length && JSON.stringify(reviews[0].input?.flows) !== JSON.stringify(flows)) throw new Error("Semantic organization route lineage mismatch.");
    compileSemanticUnits(source, buildSemanticPages(source, flows, associations), organizations);
  }
  return { analysis, source, associations, reviews, organizations, highRecallDataFiltering };
}

export function semanticUnitsResult(values, requestedPage = 0, options = {}) {
  const context = xmlCleanupContext(values, options);
  if (context.organizations.length || context.reviews.length) throw new Error("Semantic preparation accepts only complete high-recall evidence.");
  return xmlDataPage(buildSemanticPages(context.source, options.flows, context.associations), requestedPage);
}

export function deletionValidationResult(values, requestedPage = 0, options = {}) {
  const context = xmlCleanupContext(values, options);
  const result = resolveXmlFlows(context.source, context.reviews, { ...options, stage: "initial" }, context.associations);
  return xmlDataPage(result.pages, requestedPage);
}

export function retainedReviewResult(values, requestedPage = 0, options = {}) {
  const context = xmlCleanupContext(values, options);
  const result = resolveXmlFlows(context.source, context.reviews, { ...options, stage: "final" }, context.associations);
  return xmlDataPage(result.pages, requestedPage);
}

function xmlDataPage(pages, page) {
  if (!Number.isSafeInteger(page) || page < 0 || page >= pages.length) throw new Error("XML review page is outside the complete page range.");
  return pages[page].input;
}

function finalizeXmlCleanup(values, options) {
  return compiledCleanup(values, options).plan;
}

// Private source/compiled intervals are shared with topic projection, never
// serialized into a SkillModel input or used to invent another cleanup pass.
export function compiledCleanup(values, options = {}) {
  const context = xmlCleanupContext(values, options);
  const { source, analysis } = context;
  const reviewed = resolveXmlFlows(source, context.reviews, { stage: "complete" }, context.associations);
  const finalAutomatic = options.longSilencePolicy === "auto_remove_over_2000"
    ? inspectLongSilences(source, reviewed.exclusions).automaticEntries : [];
  const compiled = finalAutomatic.length ? {
    ...reviewed,
    entries: [...reviewed.entries, ...finalAutomatic],
    exclusions: unionIntervals([...reviewed.exclusions, ...finalAutomatic]),
  } : reviewed;
  const runs = source.assets.flatMap(asset => asset.ranges.flatMap(range => subtractIntervals(range, compiled.exclusions)))
    .map(run => ({ assetId: run.assetId, startMs: run.startMs, endMs: run.endMs }))
    .filter(run => run.endMs > run.startMs).map(run => ({ ...run, durationMs: run.endMs - run.startMs }));
  const outputDurationMs = runs.reduce((sum, run) => sum + run.durationMs, 0);
  const result = { schema: "studio.edit.speaker-cut.analysis.v14", operation: "finalize", mode: analysis.mode,
    analysisId: analysis.analysisId, assetIds: analysis.assetIds, redundantAnalysisInputCount: 0,
    appliedDeletionCount: compiled.actionCount,
    automaticCleanup: compiled.entries.filter(entry => entry.automaticRule),
    dataFiltering: compiled.dataFiltering,
    highRecallDataFiltering: context.highRecallDataFiltering,
    semanticBoundaryFiltering: source.semanticBoundaryFiltering ?? [],
    finalReviewRestorations: compiled.finalReviewRestorations,
    repetitionCoverage: context.reviews.some(e => e.result.flow === "repetition") ? semanticCoverage(source) : { status: "not_requested" },
    semanticOrganization: context.organizations.map(e => ({ pageIndex: e.input.pageIndex, snapshotId: e.input.snapshotId, unitEnds: e.result.unitEnds })),
    decisions: compiled.entries,
    rejectedDeletionCount: 0, retainedRunCount: runs.length, retainedRunPages: pagedRetainedRuns(runs),
    outputDurationMs, nextTimelineOffsetMs: outputDurationMs,
    exclusionLedger: compiled.exclusions.map(interval => ({ assetId: interval.assetId, startMs: interval.startMs, endMs: interval.endMs,
      reason: compiled.entries.filter(entry => touches(entry, interval)).map(entry => entry.reason)
        .sort((a, b) => exclusionReasonPriority(b) - exclusionReasonPriority(a))[0],
      automaticCleanup: compiled.entries.filter(entry => entry.automaticRule && touches(entry, interval)),
      evidenceWords: source.words.filter(word => touches(word, interval)).map(word => word.text).join("") })) };
  assertOutputSize(result, maximumFinalizeOutputBytes, "finalize");
  return { source, compiled, plan: result };
}

export function pagedRetainedRuns(runs) {
  const pageCount = Math.max(1, Math.ceil(runs.length / maximumRetainedRunsPerPage));
  return Array.from({ length: pageCount }, (_, pageIndex) => ({
    pageIndex,
    pageCount,
    runs: runs.slice(pageIndex * maximumRetainedRunsPerPage, (pageIndex + 1) * maximumRetainedRunsPerPage),
  }));
}

function normalizedReviewPages(values) {
  if (!Array.isArray(values) || values.length === 0 || values.length > maximumAnalysisPages) {
    throw new Error(`Speaker-cut finalize requires 1 to ${maximumAnalysisPages} ordered SkillModel evidence refs.`);
  }
  const pages = values.map((modelEvidence) => {
    if (!plainObject(modelEvidence) || modelEvidence.schema !== "custom-agent.skill-model-evidence.v3") {
      throw new Error("Speaker-cut finalize requires completed SkillModel evidence refs.");
    }
    const analysisInput = modelEvidence.input;
    const review = modelEvidence.result;
    if (!plainObject(analysisInput)
      || analysisInput.schema !== "studio.edit.speaker-cut.analysis.v14"
      || analysisInput.operation !== "analyze"
      || analysisInput.truncated !== false
      || !nonEmptyString(analysisInput.analysisId)
      || !Number.isSafeInteger(analysisInput.pageIndex)
      || !Number.isSafeInteger(analysisInput.pageCount)
      || !Array.isArray(analysisInput.assets)) {
      throw new Error("Speaker-cut finalize requires complete paged analysis.v14 inputs.");
    }
    const analysis = expandedAnalysisPage(analysisInput);
    const validFullTimelineReview = analysis.mode === "full_timeline"
      && review?.schema === "studio.edit.speaker-cut.review-deletions.v5"
      && review?.reviewMode === "full_timeline";
    if (!plainObject(review) || !validFullTimelineReview) {
      throw new Error(`Speaker-cut finalize requires the current review output contract for ${analysis.mode}.`);
    }
    const { groundedDeletions, ungroundedDeletions, duplicateCandidates } = partitionReviewDeletionsByPageOwnership(analysis, review);
    return {
      analysis,
      review: { ...review, deletions: groundedDeletions },
      ungroundedDeletions,
      duplicateCandidates,
    };
  });
  const first = pages[0].analysis;
  if (first.pageCount !== pages.length || pages.some((page, index) => page.analysis.analysisId !== first.analysisId
    || page.analysis.pageCount !== first.pageCount
    || page.analysis.pageIndex !== index
    || page.analysis.mode !== first.mode
    || JSON.stringify(page.analysis.assetIds) !== JSON.stringify(first.assetIds))) {
    throw new Error("Speaker-cut finalize requires one complete, ordered, gap-free analysis lineage.");
  }
  return pages;
}

function partitionReviewDeletionsByPageOwnership(analysis, review) {
  const ownedUnitAsset = new Map();
  for (const asset of analysis.assets) {
    const assetId = nonEmptyString(asset?.assetId);
    if (!assetId || !Array.isArray(asset?.utterances) || !Array.isArray(asset?.gaps)) {
      throw new Error("Speaker-cut analysis contains an invalid page asset.");
    }
    const unitIds = [
      ...asset.utterances.flatMap((utterance) => Array.isArray(utterance?.words) ? utterance.words.map((word) => word?.unitId) : []),
      ...asset.gaps.map((gap) => gap?.unitId),
    ];
    for (const unitId of unitIds) {
      if (!nonEmptyString(unitId) || ownedUnitAsset.has(unitId)) {
        throw new Error("Speaker-cut analysis page contains invalid or duplicate decision unit ids.");
      }
      ownedUnitAsset.set(unitId, assetId);
    }
  }
  const groundedDeletions = [];
  const ungroundedDeletions = [];
  const { deletions, duplicates } = normalizedReviewDeletions(review);
  for (const deletion of deletions) {
    const startAssetId = ownedUnitAsset.get(deletion.startUnitId);
    const endAssetId = ownedUnitAsset.get(deletion.endUnitId);
    if (!startAssetId || startAssetId !== endAssetId) {
      ungroundedDeletions.push(deletion);
      continue;
    }
    groundedDeletions.push(deletion);
  }
  return { groundedDeletions, ungroundedDeletions, duplicateCandidates: duplicates };
}

function mergedAnalysis(pages) {
  const first = pages[0];
  const assetsById = new Map(first.assetIds.map((assetId) => [assetId, {
    assetId,
    ranges: [],
    utterances: [],
    gaps: [],
    utteranceCount: 0,
    wordUnitCount: 0,
    gapUnitCount: 0,
  }]));
  for (const page of pages) {
    for (const asset of page.assets) {
      const merged = assetsById.get(asset.assetId);
      if (!merged) throw new Error(`Speaker-cut analysis page contains unknown asset ${asset.assetId}.`);
      merged.ranges.push(...asset.ranges);
      if (asset.playback) merged.playback = asset.playback;
      merged.utterances.push(...asset.utterances);
      merged.gaps.push(...asset.gaps);
      merged.utteranceCount += asset.utteranceCount;
      merged.wordUnitCount += asset.wordUnitCount;
      merged.gapUnitCount += asset.gapUnitCount;
    }
  }
  return {
    schema: first.schema,
    operation: first.operation,
    mode: first.mode,
    analysisId: first.analysisId,
    pageCount: first.pageCount,
    assetIds: first.assetIds,
    totalDurationMs: first.totalDurationMs,
    assets: [...assetsById.values()].filter((asset) => asset.ranges.length > 0),
    truncated: false,
  };
}

function splitAnalysisInputs(values) {
  if (!Array.isArray(values) || values.length === 0) throw new Error("Speaker-cut analyze requires one or more ordered transcript refs.");
  const transcripts = values;
  if (transcripts.some(value => value?.schema !== "custom-agent.media-index.transcript.v1")) {
    throw new Error("Clean Cut analyze accepts only transcript refs.");
  }
  const assetIds = transcripts.map((value) => nonEmptyString(value?.assetId));
  if (assetIds.some((value) => !value) || new Set(assetIds).size !== assetIds.length) {
    throw new Error("Speaker-cut analyze requires unique transcript assetIds in input order.");
  }
  return transcripts;
}

function projectUtteranceToRanges(utterance, ranges) {
  return ranges.flatMap((range) => {
    const words = utterance.words.filter((word) => range.startMs <= word.startMs && word.endMs <= range.endMs);
    if (words.length > 0) {
      return [{ ...utterance, startMs: words[0].startMs, endMs: words.at(-1).endMs, text: words.map((word) => word.text).join(""), words }];
    }
    if (utterance.words.length === 0 && range.startMs <= utterance.startMs && utterance.endMs <= range.endMs) return [utterance];
    return [];
  });
}

function assertOutputSize(value, maximumBytes, operation) {
  if (Buffer.byteLength(JSON.stringify(value), "utf8") > maximumBytes) {
    throw new Error(`Speaker-cut ${operation} output exceeds ${maximumBytes} bytes.`);
  }
}

function normalizedUtterances(value, assetId) {
  if (!plainObject(value) || !Array.isArray(value.segments)) {
    throw new Error("Expected custom-agent.media-index.transcript.v1 with segments[].");
  }
  return value.segments.map((segment, utteranceIndex) => {
    const rawWords = Array.isArray(segment?.words) ? segment.words : [];
    const words = rawWords.map((word, wordIndex) => {
      const normalized = normalizedWord(word, assetId, utteranceIndex, wordIndex);
      if (!normalized) throw new Error(`Invalid transcript word at ${utteranceIndex}:${wordIndex}.`);
      return normalized;
    });
    const startMs = finiteNumber(words[0]?.startMs, segment?.startMs);
    const endMs = finiteNumber(words.at(-1)?.endMs, segment?.endMs);
    const text = typeof segment?.text === "string" && segment.text.trim() ? segment.text : words.map((word) => word.text).join("");
    if (!Number.isFinite(startMs) || !Number.isFinite(endMs) || startMs < 0 || endMs <= startMs || !text) {
      throw new Error(`Invalid transcript segment at index ${utteranceIndex}.`);
    }
    if (words.some((word, wordIndex) => wordIndex > 0 && word.startMs < words[wordIndex - 1].endMs)) {
      throw new Error(`Transcript words must be ordered and non-overlapping in segment ${utteranceIndex}.`);
    }
    const speaker = nonEmptyString(segment?.speaker) ?? nonEmptyString(segment?.speakerId) ?? nonEmptyString(segment?.speaker_id);
    return {
      utteranceId: stableId("utterance", assetId, utteranceIndex, startMs, endMs),
      ...(segment.nativeSentence !== undefined ? { nativeSentence: segment.nativeSentence } : {}),
      ...(speaker ? { speaker } : {}),
      startMs,
      endMs,
      text,
      words,
    };
  }).sort((left, right) => left.startMs - right.startMs || left.endMs - right.endMs);
}

function normalizedWord(word, assetId, utteranceIndex, wordIndex) {
  const startMs = typeof word?.startMs === "number" ? word.startMs : Number.NaN;
  const endMs = typeof word?.endMs === "number" ? word.endMs : Number.NaN;
  const text = typeof word?.text === "string" && word.text.length ? word.text : undefined;
  if (!Number.isSafeInteger(startMs) || !Number.isSafeInteger(endMs) || startMs < 0 || endMs <= startMs || !text) return undefined;
  return {
    unitId: stableId("word", assetId, utteranceIndex, wordIndex, startMs, endMs),
    startMs,
    endMs,
    text,
  };
}

function addressableGaps(words, unaddressableUtterances, startMs, endMs, assetId) {
  const occupied = [
    ...words.map((word) => ({ startMs: word.startMs, endMs: word.endMs, firstUnitId: word.unitId, lastUnitId: word.unitId })),
    ...unaddressableUtterances.map((utterance) => ({ startMs: utterance.startMs, endMs: utterance.endMs })),
  ].sort((left, right) => left.startMs - right.startMs || left.endMs - right.endMs);
  const sorted = [];
  for (const range of occupied) {
    const previous = sorted.at(-1);
    if (!previous || range.startMs > previous.endMs) {
      sorted.push({ ...range });
      continue;
    }
    if (range.startMs === previous.startMs && range.firstUnitId !== previous.firstUnitId) previous.firstUnitId = undefined;
    if (range.endMs > previous.endMs) {
      previous.endMs = range.endMs;
      previous.lastUnitId = range.lastUnitId;
    } else if (range.endMs === previous.endMs && range.lastUnitId !== previous.lastUnitId) {
      previous.lastUnitId = undefined;
    }
  }
  const boundaries = [
    { startMs, endMs: sorted[0]?.startMs, beforeUnitId: undefined, afterUnitId: sorted[0]?.firstUnitId },
    ...sorted.slice(1).map((word, index) => ({
      startMs: sorted[index].endMs,
      endMs: word.startMs,
      beforeUnitId: sorted[index].lastUnitId,
      afterUnitId: word.firstUnitId,
    })),
    { startMs: sorted.at(-1)?.endMs, endMs, beforeUnitId: sorted.at(-1)?.lastUnitId, afterUnitId: undefined },
  ];
  return boundaries.flatMap((gap, index) => {
    if (!Number.isSafeInteger(gap.startMs) || !Number.isSafeInteger(gap.endMs)
      || gap.endMs - gap.startMs < minimumAddressableGapMs) return [];
    return [{
      unitId: stableId("gap", assetId, index, gap.startMs, gap.endMs),
      startMs: gap.startMs,
      endMs: gap.endMs,
      durationMs: gap.endMs - gap.startMs,
      ...(gap.beforeUnitId ? { beforeUnitId: gap.beforeUnitId } : {}),
      ...(gap.afterUnitId ? { afterUnitId: gap.afterUnitId } : {}),
    }];
  });
}

function normalizedDeletions(value) {
  if (!Array.isArray(value)) throw new Error("Speaker-cut review deletions must be an array.");
  const reasons = new Set(["meaningless_hesitation", "redundant_failed_take", "removable_pause", "adjacent_repeat", "verbal_mistake", "query_excluded_content"]);
  return value.map((item) => {
    if (!plainObject(item)
      || !nonEmptyString(item.startUnitId)
      || !nonEmptyString(item.endUnitId)
      || !reasons.has(item.reasonCode)) {
      throw new Error("Speaker-cut review contains an invalid deletion range.");
    }
    return { startUnitId: item.startUnitId, endUnitId: item.endUnitId, reasonCode: item.reasonCode };
  });
}

function normalizedReviewDeletions(review) {
  if (!plainObject(review)) throw new Error("Speaker-cut review output must be an object.");
  if (review.schema !== "studio.edit.speaker-cut.review-deletions.v5"
    || !Array.isArray(review.pauseDeletions)
    || !Array.isArray(review.spokenDeletions)
    || review.pauseDeletions.length > 2048
    || review.spokenDeletions.length > 2048) {
    throw new Error("Speaker-cut review output does not match review-deletions.v5.");
  }
  const pauses = review.pauseDeletions.map((item) => {
    if (!plainObject(item) || !nonEmptyString(item.gapUnitId)) {
      throw new Error("Speaker-cut review contains an invalid pause deletion.");
    }
    return {
      startUnitId: item.gapUnitId,
      endUnitId: item.gapUnitId,
      reasonCode: "removable_pause",
    };
  });
  const spoken = normalizedDeletions(review.spokenDeletions);
  if (spoken.some((item) => item.reasonCode === "removable_pause")) {
    throw new Error("Speaker-cut spoken review cannot use removable_pause.");
  }
  return deduplicateHighRecallCandidates(pauses, spoken);
}

function exclusionReasonPriority(reason) {
  return ({ pause: 1, filler: 2, verbal_mistake: 3, adjacent_repeat: 4, failed_retake: 5, query_excluded_content: 6 })[reason] ?? 0;
}

function stableId(kind, ...parts) {
  return `${kind[0]}_${createHash("sha256").update(parts.join(":"), "utf8").digest("hex").slice(0, 15)}`;
}

function transcriptDurationMs(value, utterances) {
  const candidates = [value?.durationMs, value?.media?.durationMs, utterances.at(-1)?.endMs].map(Number).filter(Number.isFinite);
  return Math.max(utterances[0]?.startMs ?? 0, ...candidates.map(Math.round));
}

function finiteNumber(primary, fallback) {
  const first = typeof primary === "number" ? primary : Number.NaN;
  if (Number.isFinite(first)) return first;
  const second = typeof fallback === "number" ? fallback : Number.NaN;
  return Number.isFinite(second) ? second : Number.NaN;
}

function nonEmptyString(value) {
  return typeof value === "string" && value.trim() ? value.trim() : undefined;
}

function plainObject(value) {
  return Boolean(value && typeof value === "object" && !Array.isArray(value));
}
