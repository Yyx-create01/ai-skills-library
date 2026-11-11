import { readFileSync } from "node:fs";
import { digest, escapeXml, ownsRow, touches } from "./xml-source.mjs";
import { nativeSentences } from "./xml-native-sentences.mjs";
import { estimateEvidenceTokens } from "./deletion-review-budget.mjs";
import { xmlContextBudget, finishXmlContextBudget } from "./xml-context-budget.mjs";
import { requireFlows } from "./xml-flow-contract.mjs";
import { bindReviewInput, boundDecision } from "./xml-request-binding.mjs";
import { semanticBoundaryPolicy, semanticPartitionEnds } from "./semantic-boundary-filter.mjs";

export const semanticHelper = "organize_semantic_units";
export const semanticInput = "studio.edit.speaker-cut.semantic-unit-input.v6";
export const semanticOutput = "studio.edit.speaker-cut.semantic-unit-plan.v6";
const preferredInputTokens = 8000;

// These ranges express addressability only, never ASR or semantic boundaries.
// Keeping them explicit avoids asking the model to infer instance/window edges.
function partitionRanges(source, words) {
  const ranges = [];
  for (const word of words) {
    const previous = ranges.at(-1), asset = source.assets.find(asset => asset.assetId === word.assetId);
    const window = asset.ranges.find(range => range.startMs <= word.startMs && word.endMs <= range.endMs);
    const interval = { assetId: word.assetId, startMs: previous?.last.endMs ?? word.startMs, endMs: word.startMs };
    if (previous && previous.last.assetId === word.assetId && previous.window === window
      && !source.unknown.some(row => touches(row, interval))) previous.last = word;
    else ranges.push({ first: word, last: word, window });
  }
  return ranges.map(range => ({ from: range.first.id, to: range.last.id }));
}

function render(source, page) {
  const groups = nativeSentences(source), visible = groups.filter(group => group.last >= page.first && group.first <= page.last);
  const first = groups.indexOf(visible[0]), last = groups.indexOf(visible.at(-1));
  let xml = "<transcript>", assetId, section;
  for (const group of groups.slice(Math.max(0, first - 6), last + 7)) {
    if (group.assetId !== assetId) {
      if (section) { xml += "</" + section + ">"; section = undefined; }
      if (assetId !== undefined) xml += "</asset>";
      const asset = source.assets.find(asset => asset.assetId === group.assetId);
      xml += (asset.playback?.joined ? "<splice/>" : "") + '<asset id="' + asset.id + '">';
      assetId = group.assetId;
    }
    const editable = ownsRow(page, group.first) && ownsRow(page, group.last);
    const nextSection = editable ? "editable" : "readonly";
    if (nextSection !== section) {
      if (section) xml += "</" + section + ">";
      xml += "<" + nextSection + ">"; section = nextSection;
    }
    const tag = group.native && !group.invalid ? "asr_sentence" : "source_block";
    const speaker = group.rows.find(row => row.speaker)?.speaker;
    xml += "<" + tag + (tag === "asr_sentence" ? ' id="' + group.id + '"' : ' boundary_evidence="missing"')
      + (group.clipped ? ' clipped="true"' : "")
      + (speaker ? ' speaker="' + escapeXml(speaker).replaceAll('"', "&quot;") + '"' : "") + ">";
    const events = [...group.words.map(word => ({ ...word, type: "word" })),
      ...group.rows.filter(row => !row.words.length).map(row => ({ ...row, type: "unknown" })),
      ...source.pauses.filter(pause => pause.row >= group.first && pause.row <= group.last).map(pause => ({ ...pause, type: "pause" }))]
      .sort((a, b) => a.startMs - b.startMs || (a.type === "pause" ? -1 : 1));
    for (const event of events) {
      if (event.type === "pause") {
        const asset = source.assets.find(asset => asset.assetId === event.assetId);
        xml += '<pause duration_ms="' + Math.round((event.endMs - event.startMs) / (asset.playback?.speed ?? 1)) + '"/>';
      } else if (event.type === "unknown") xml += "<unaddressable>" + escapeXml(event.text) + "</unaddressable>";
      else xml += editable ? '<word id="' + event.id + '">' + escapeXml(event.text) + "</word>" : escapeXml(event.text);
    }
    xml += "</" + tag + ">\n";
  }
  return xml + (section ? "</" + section + ">" : "") + (assetId === undefined ? "" : "</asset>") + "</transcript>";
}

export function buildSemanticPages(source, flows, associations = [], fits) {
  requireFlows(flows);
  if (!flows.includes("repetition")) throw new Error("Semantic organization is only part of the repetition route.");
  const task = JSON.parse(readFileSync(new URL("../../model-tasks.json", import.meta.url), "utf8")).tasks[semanticHelper];
  const promptTokens = [task.prompt, task.schema].reduce((sum, path) => sum + estimateEvidenceTokens(
    readFileSync(new URL("../../" + path, import.meta.url), "utf8")), 2048);
  const make = (first, last, pageIndex = 0, pageCount = 32) => {
    const page = { first, last }, words = source.words.filter(word => ownsRow(page, word.row));
    const input = { schema: semanticInput, operation: "prepare_semantic_units", flows,
      analysisId: source.analysisId, snapshotId: source.snapshotId, pageIndex, pageCount,
      partitionRanges: partitionRanges(source, words), wordCount: words.length, boundaryPolicy: semanticBoundaryPolicy,
      limits: { maxUnits: words.length }, sourceXml: render(source, page),
      contextBudget: { ...xmlContextBudget(task, promptTokens, "initial"), preferredInputTokens } };
    // A complete partition may need one unit per source word. Reserve/check the
    // maximum legal serialized shape, without a fixed words-per-page preference.
    const predecessor = words[0] && source.words[words[0].index - 1];
    input.contextBudget.maximumPartitionOutputTokens = estimateEvidenceTokens(JSON.stringify({ schema: semanticOutput,
      organizationComplete: true,
      unitEnds: [...(predecessor && predecessor.assetId === words[0].assetId ? [predecessor.id] : []), ...words.map(word => word.id)] }, null, 2));
    finishXmlContextBudget(input);
    return { ...page, words, input };
  };
  const accepts = fits ?? (page => {
    const b = page.input.contextBudget;
    return b.estimatedInputTokens <= b.maximumInputTokens && b.estimatedTotalTokens <= b.maximumTotalTokens
      && b.maximumPartitionOutputTokens <= b.reservedOutputTokens
      && Buffer.byteLength(JSON.stringify(page.input), "utf8") <= 1024 * 1024;
  });
  const preferred = page => accepts(page) && (fits || page.input.contextBudget.estimatedInputTokens <= preferredInputTokens);
  const whole = make(0, source.rows.length - 1, 0, 1);
  if (preferred(whole)) return [whole];
  // ASR boundaries are page-safe evidence, not semantic decisions. Known
  // high-recall links keep related speech together but never appear as labels.
  const links = [...nativeSentences(source).map(group => [group.first, group.last]), ...associations];
  const blocks = [];
  for (let first = 0; first < source.rows.length;) {
    let last = first, prior;
    do { prior = last; for (const [a, b] of links) if (a <= last && b >= first) last = Math.max(last, b); } while (prior !== last);
    if (!accepts(make(first, last))) throw new Error("Semantic organization dependency group exceeds budget; source was not truncated.");
    const previous = blocks.at(-1);
    if (previous && preferred(make(previous[0], last))) previous[1] = last;
    else blocks.push([first, last]);
    first = last + 1;
  }
  let chunks = blocks;
  if (chunks.length > 32) {
    chunks = [];
    for (const block of blocks) {
      const previous = chunks.at(-1);
      if (previous && accepts(make(previous[0], block[1]))) previous[1] = block[1];
      else chunks.push([...block]);
    }
  }
  if (chunks.length > 32) throw new Error("Semantic organization exceeds 32 pages.");
  return chunks.map(([first, last], index) => make(first, last, index, chunks.length));
}

function exact(value, keys) {
  if (!value || typeof value !== "object" || Array.isArray(value) || Object.keys(value).length !== keys.length
    || keys.some(key => !Object.hasOwn(value, key))) throw new Error("Semantic organization has missing or unsupported fields.");
}

export function compileSemanticUnits(source, pages, evidences) {
  if (!pages.length || pages.length !== evidences.length) throw new Error("Semantic organization requires every ordered page.");
  const units = [], boundaryFiltering = [];
  for (let index = 0; index < pages.length; index++) {
    const page = pages[index], evidence = evidences[index], result = evidence?.result;
    const input = bindReviewInput(source, page, evidence, { helperId: semanticHelper, inputSchema: semanticInput }, index, pages.length);
    exact(result, ["schema", "organizationComplete", "unitEnds"]);
    if (result.schema !== semanticOutput || input.snapshotId !== source.snapshotId || result.organizationComplete !== true
      || !Array.isArray(result.unitEnds)) throw new Error("Semantic organization schema, snapshot or completion is invalid.");
    const normalized = semanticPartitionEnds(source, pages, index, result.unitEnds);
    if (normalized.unitEnds.length > page.input.limits.maxUnits) throw new Error("Semantic organization unit limit is invalid.");
    boundaryFiltering.push(...normalized.filtering);
    let cursor = 0;
    for (const endId of normalized.unitEnds) {
      // Each endpoint is an explicit model boundary. The start is the next
      // unassigned source word, never a model-generated duplicate address.
      const a = page.words[cursor], b = source.wordById.get(endId);
      if (!b || !ownsRow(page, b.row)) {
        throw new Error(`Semantic page ${index}: foreign or unknown unit end ${JSON.stringify(endId)}; owned ranges ${JSON.stringify(page.input.partitionRanges)}. Invalid address was not repaired.`);
      }
      if (!a || !b || b.index < a.index || a.assetId !== b.assetId) {
        throw new Error("Semantic units must cover each owned word exactly once, in order, without unknown or cross-instance addresses.");
      }
      const words = source.words.slice(a.index, b.index + 1), interval = { assetId: a.assetId, startMs: a.startMs, endMs: b.endMs };
      const asset = source.assets.find(asset => asset.assetId === a.assetId);
      if (words.some(word => !ownsRow(page, word.row)) || source.unknown.some(row => touches(row, interval))
        || !asset.ranges.some(range => range.startMs <= interval.startMs && interval.endMs <= range.endMs)) {
        throw new Error("Semantic unit crosses foreign, read-only or unavailable source.");
      }
      const rows = source.rows.slice(a.row, b.row + 1);
      units.push({ id: "u" + (units.length + 1), assetId: a.assetId, first: a.row, last: b.row, words, rows, available: true,
        clipped: nativeSentences(source).some(group => group.clipped && group.assetId === a.assetId && group.first <= b.row && group.last >= a.row),
        organizationPage: index });
      cursor += words.length;
    }
    if (cursor !== page.words.length) throw new Error("Semantic organization omitted source words; missing content cannot mean deletion.");
  }
  // Wordless source remains visible and non-editable between model units.
  const readonly = source.unknown.map(row => ({ assetId: row.assetId, first: row.index, last: row.index, words: [], rows: [row], available: false }));
  source.semanticUnits = [...units, ...readonly].sort((a, b) => a.first - b.first || (a.words[0]?.index ?? -1) - (b.words[0]?.index ?? -1));
  source.semanticBoundaryFiltering = boundaryFiltering;
  source.snapshotId = digest({ source: source.snapshotId, semanticUnits: evidences.map(boundDecision) });
  return source.semanticUnits;
}
