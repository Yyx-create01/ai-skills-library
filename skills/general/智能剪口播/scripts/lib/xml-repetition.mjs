import { escapeXml, touches, subtractIntervals } from "./xml-source.mjs";
import { semanticUnits, editableSemanticUnit, ownsSemanticUnit } from "./xml-semantic-catalog.mjs";
import { repetitionPauseAttributes } from "./xml-repetition-fluency.mjs";

export const repetitionInput = "studio.edit.speaker-cut.repetition-review.v5";
export const repetitionOutput = "studio.edit.speaker-cut.repetition-plan.v5";

export function renderRepetitionXml(source, page, { exclusions = [], pauses = source.pauses, preview = false, deletionItems = [] } = {}) {
  const groups = semanticUnits(source), owned = groups.filter(group => ownsSemanticUnit(page, group));
  const first = groups.indexOf(owned[0]), last = groups.indexOf(owned.at(-1));
  const visible = groups.slice(Math.max(0, first - 6), last + 7);
  // A semantic boundary can be inside one ASR row. Assign each real pause to
  // one visible surviving unit by time, not to every unit sharing that row.
  const pauseOwners = new Map(pauses.map(pause => {
    const candidates = groups.filter(group => group.assetId === pause.assetId
      && group.words.some(word => !exclusions.some(cut => touches(word, cut))));
    const owner = candidates.find(group => group.words.some(word => !exclusions.some(cut => touches(word, cut)) && word.endMs > pause.startMs))
      ?? candidates.at(-1) ?? groups.find(group => group.assetId === pause.assetId);
    return [pause, owner];
  }));
  let xml = "<transcript>", assetId, previousWord;
  for (const group of visible) {
    const events = [...group.words.filter(word => !exclusions.some(cut => touches(word, cut))).map(word => ({ ...word, type: "word" })),
      ...group.rows.filter(row => !row.words.length).map(row => ({ ...row, type: "unknown" })),
      ...pauses.filter(pause => pauseOwners.get(pause) === group).map(pause => ({ ...pause, type: "pause" }))]
      .sort((a, b) => a.startMs - b.startMs || (a.type === "pause" ? -1 : 1));
    if (!events.length) continue;
    if (assetId !== group.assetId) {
      if (assetId !== undefined) xml += "</asset>";
      const asset = source.assets.find(asset => asset.assetId === group.assetId);
      xml += (asset.playback?.joined ? "<splice/>" : "") + '<asset id="' + asset.id + '">';
      assetId = group.assetId; previousWord = undefined;
    }
    const readonly = !editableSemanticUnit(page, group);
    if (readonly) xml += "<readonly>";
    const speaker = group.rows.find(row => row.speaker)?.speaker;
    xml += "<unit" + (readonly ? "" : ' id="' + group.id + '"') + (group.clipped ? ' clipped="true"' : "")
      + (speaker ? ' speaker="' + escapeXml(speaker).replaceAll('"', "&quot;") + '"' : "")
      + repetitionPauseAttributes(source, events) + ">";
    let marked;
    for (const event of events) {
      if (event.type === "pause") continue;
      const removed = readonly ? undefined : deletionItems.find(item =>
        (event.parts ?? [event]).every(part => !subtractIntervals(part, item.parts).length))?.id;
      if (marked !== removed) {
        if (marked) xml += "</deletion>";
        if (removed) xml += '<deletion id="' + removed + '">';
        marked = removed;
      }
      if (event.type === "unknown") xml += "<unaddressable>" + escapeXml(event.text) + "</unaddressable>";
      else {
        if (preview && (previousWord ? exclusions.some(cut => cut.assetId === group.assetId
          && cut.startMs < event.startMs && cut.endMs > previousWord.endMs)
          : exclusions.some(cut => cut.assetId === group.assetId && cut.endMs <= event.startMs))) xml += "<splice/>";
        xml += escapeXml(event.text); previousWord = event;
      }
    }
    if (marked) xml += "</deletion>";
    xml += "</unit>" + (readonly ? "</readonly>" : "") + "\n";
  }
  return xml + (assetId === undefined ? "" : "</asset>") + "</transcript>";
}

function sentence(source, id) {
  const group = semanticUnits(source).find(group => group.id === id && id !== undefined);
  if (!group) throw new Error("Repetition cut has an unknown semantic unit ID.");
  return group;
}

export function repetitionWordCuts(source, page, result) {
  if (!Array.isArray(result.unitCuts) || result.unitCuts.length > page.input.limits.maxUnitCuts) {
    throw new Error("Repetition edit array or output limits are invalid.");
  }
  const all = semanticUnits(source), byId = new Map(all.map(group => [group.id, group]));
  const cuts = [], filtered = [];
  for (const [itemIndex, cut] of result.unitCuts.entries()) {
    if (!cut || typeof cut !== "object" || Array.isArray(cut) || Object.keys(cut).length !== 3
      || ["from", "to", "kind"].some(key => !Object.hasOwn(cut, key))) throw new Error("Repetition cut fields are invalid.");
    const first = byId.get(cut.from), last = byId.get(cut.to);
    const from = first ? all.indexOf(first) : -1, to = last ? all.indexOf(last) : -1;
    const groups = from >= 0 && to >= from && first.assetId === last?.assetId ? all.slice(from, to + 1) : [];
    const reason = !first || !last ? "repetition_unit_unknown"
      : first.assetId !== last.assetId ? "repetition_unit_cross_asset"
      : from > to ? "repetition_unit_reversed"
      : groups.some(group => !ownsSemanticUnit(page, group)) ? "repetition_unit_outside_page"
      : groups.some(group => !group.available) ? "repetition_unit_unavailable"
      : groups.some(group => !editableSemanticUnit(page, group)) ? "repetition_unit_readonly" : undefined;
    if (reason) { filtered.push({ itemIndex, cut, reason }); continue; }
    cuts.push({ from: first.words[0].id, to: last.words.at(-1).id, kind: cut.kind });
  }
  return { cuts, filtered };
}

export function repetitionLinks(source, result) {
  return result.unitCuts.map(cut => [sentence(source, cut.from).first, sentence(source, cut.to).last]);
}
