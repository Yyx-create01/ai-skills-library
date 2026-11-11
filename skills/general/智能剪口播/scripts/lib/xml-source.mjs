import { createHash } from "node:crypto";

export const digest = value => createHash("sha256").update(JSON.stringify(value)).digest("hex");
export const touches = (a, b) => a.assetId === b.assetId && a.startMs < b.endMs && b.startMs < a.endMs;

export function escapeXml(value) {
  if (typeof value !== "string" || /[^\u0009\u000a\u000d\u0020-\ud7ff\ue000-\ufffd\u{10000}-\u{10ffff}]/u.test(value)) {
    throw new Error("XML transcript contains unsupported characters; source was not rewritten.");
  }
  return value.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;")
    .replaceAll("\r", "&#13;");
}

export function unionIntervals(intervals) {
  const result = [];
  for (const item of [...intervals].sort((a, b) => a.assetId.localeCompare(b.assetId) || a.startMs - b.startMs || a.endMs - b.endMs)) {
    const last = result.at(-1);
    if (last && last.assetId === item.assetId && item.startMs <= last.endMs) last.endMs = Math.max(last.endMs, item.endMs);
    else result.push({ ...item });
  }
  return result;
}

export function subtractIntervals(range, exclusions) {
  const result = [];
  let cursor = range.startMs;
  for (const cut of unionIntervals(exclusions).filter(item => touches(item, range))) {
    if (cut.startMs > cursor) result.push({ ...range, startMs: cursor, endMs: Math.min(cut.startMs, range.endMs) });
    cursor = Math.max(cursor, cut.endMs);
  }
  if (cursor < range.endMs) result.push({ ...range, startMs: cursor });
  return result;
}

// Address catalog is private to the Processor. Never serialize it into a model input.
export function createXmlSource(analysis) {
  const source = { analysisId: analysis.analysisId, assets: [], rows: [], words: [], pauses: [], gaps: [], unknown: [] };
  const unitIds = new Set();
  for (const asset of analysis.assets) {
    const a = { id: `a${source.assets.length + 1}`, assetId: asset.assetId,
      ...(asset.playback ? { playback: asset.playback } : {}),
      ranges: unionIntervals(asset.ranges.map(range => ({ ...range, assetId: asset.assetId }))), rows: [] };
    source.assets.push(a);
    for (const utterance of asset.utterances) {
      const row = { id: `s${source.rows.length + 1}`, index: source.rows.length, assetId: a.assetId,
        nativeSentence: utterance.nativeSentence ?? null,
        startMs: utterance.startMs, endMs: utterance.endMs, text: utterance.text, speaker: utterance.speaker, words: [] };
      source.rows.push(row); a.rows.push(row);
      for (const word of utterance.words) {
        if (unitIds.has(word.unitId)) throw new Error("XML source has duplicate source word identities.");
        unitIds.add(word.unitId);
        escapeXml(word.text);
        const w = { ...word, id: `w${source.words.length + 1}`, index: source.words.length, assetId: a.assetId, row: row.index };
        if (![w.startMs, w.endMs].every(Number.isSafeInteger) || w.startMs >= w.endMs
          || !a.ranges.some(r => r.startMs <= w.startMs && w.endMs <= r.endMs)) throw new Error("Invalid XML source word time.");
        row.words.push(w); source.words.push(w);
      }
      if (!row.words.length) {
        if (typeof row.text !== "string" || !row.text.trim()) throw new Error("XML source lacks the original wordless speech text; cannot present a complete transcript.");
        escapeXml(row.text);
        source.unknown.push({ ...row });
      }
    }
    const occupied = unionIntervals([...source.words, ...source.unknown].filter(item => item.assetId === a.assetId));
    for (const range of a.ranges) {
      for (const gap of subtractIntervals(range, occupied)) {
        const next = a.rows.find(row => row.endMs > gap.endMs) ?? a.rows.at(-1);
        if (!next) throw new Error("XML source has no sentence ownership for a silent asset.");
        const item = { assetId: a.assetId, startMs: gap.startMs, endMs: gap.endMs, row: next.index };
        source.gaps.push(item);
        if ((gap.endMs - gap.startMs) / (a.playback?.speed ?? 1) >= 300) source.pauses.push({ ...item, id: `p${source.pauses.length + 1}`, parts: [item] });
      }
    }
  }
  if (!source.rows.length) throw new Error("XML source is empty.");
  for (const asset of source.assets) {
    const rows = asset.rows;
    if (rows.some((row, i) => i > 0 && row.startMs < rows[i - 1].startMs)) throw new Error("XML source sentences are not in source order.");
  }
  source.snapshotId = digest({ analysisId: source.analysisId, assets: source.assets, gaps: source.gaps });
  source.wordById = new Map(source.words.map(word => [word.id, word]));
  return source;
}

export const ownsRow = (page, row) => row >= page.first && row <= page.last;

export function renderSourceXml(source, page, { exclusions = [], pauses = source.pauses, preview = false, deletionItems = [], shortFragments = [] } = {}) {
  const visible = source.rows.filter(row => row.index >= Math.max(0, page.first - 6) && row.index <= page.last + 6);
  const keep = word => !exclusions.some(cut => touches(word, cut));
  let xml = "<transcript>", assetId, previousWord;
  for (const row of visible) {
    const events = [...row.words.filter(keep).map(word => ({ ...word, type: "word" })),
      ...pauses.filter(p => p.row === row.index).map(p => ({ ...p, type: "pause" }))]
      .sort((a, b) => a.startMs - b.startMs || (a.type === "pause" ? -1 : 1));
    if (row.words.length && !events.length) continue;
    if (assetId !== row.assetId) {
      if (assetId !== undefined) xml += "</asset>";
      const a = source.assets.find(a => a.assetId === row.assetId);
      xml += `${a.playback?.joined ? "<splice/>" : ""}<asset id="${a.id}">`; assetId = row.assetId; previousWord = undefined;
    }
    const readonly = !ownsRow(page, row.index);
    if (readonly) xml += "<readonly>";
    const rowId = !readonly && row.words.length && events.length ? ` id="${row.id}"` : "";
    xml += `<sentence${rowId}${row.speaker ? ` speaker="${escapeXml(row.speaker).replaceAll('"', "&quot;")}"` : ""}>`;
    if (!row.words.length) xml += `<unaddressable>${escapeXml(row.text)}</unaddressable>`;
    let marked;
    for (const event of events) {
      const removed = readonly ? undefined : deletionItems.find(item =>
        (event.parts ?? [event]).every(part => !subtractIntervals(part, item.parts).length))?.id;
      if (marked !== removed) {
        if (marked) xml += "</deletion>";
        if (removed) xml += `<deletion id="${removed}">`;
        marked = removed;
      }
      if (event.type === "pause") {
        const partial = readonly || removed ? [] : deletionItems.flatMap(item => {
          const duration = event.parts.reduce((sum, part) => sum + item.parts.filter(cut => touches(part, cut)).reduce((ms, cut) =>
            ms + (Math.min(part.endMs, cut.endMs) - Math.max(part.startMs, cut.startMs)) / (source.assets.find(a => a.assetId === part.assetId)?.playback?.speed ?? 1), 0), 0);
          return duration > 0 ? [`${item.id}:${Math.round(duration)}`] : [];
        });
        xml += `<pause${readonly ? "" : ` id="${event.id}"`} duration_ms="${Math.round(event.parts.reduce((sum, part) => sum + (part.endMs - part.startMs) / (source.assets.find(a => a.assetId === part.assetId)?.playback?.speed ?? 1), 0))}"${partial.length ? ` deleted_ms="${partial.join(" ")}"` : ""}/>`;
      } else {
        if (preview && (previousWord ? exclusions.some(cut => cut.assetId === row.assetId
          && cut.startMs < event.startMs && cut.endMs > previousWord.endMs)
          : exclusions.some(cut => cut.assetId === row.assetId && cut.endMs <= event.startMs))) xml += "<splice/>";
        const fragment = readonly ? undefined : shortFragments.find(item => item.from === event.id && ownsRow(page, item.last));
        if (fragment) xml += `<short_fragment duration_ms="${Math.round(fragment.playbackDurationMs)}" from="${fragment.from}" to="${fragment.to}"/>`;
        xml += `${readonly ? "" : `<word id="${event.id}"/>`}${escapeXml(event.text)}`;
        previousWord = event;
      }
    }
    if (marked) xml += "</deletion>";
    xml += "</sentence>";
    if (readonly) xml += "</readonly>";
  }
  if (assetId !== undefined) xml += "</asset>";
  return `${xml}</transcript>`;
}

// Concatenate only retained silence slices that are adjacent on the actual
// output timeline. Deleted speech contributes no duration to a pause.
export function retainedPauses(source, exclusions, catalog = source.pauses) {
  if (source.assets.some(a => a.playback)) return draftRetainedPauses(source, exclusions, catalog);
  const pauses = [];
  const reserved = [...source.pauses, ...catalog];
  let nextId = Math.max(0, ...reserved.map(p => Number(p.id.slice(1)))) + 1;
  for (const asset of source.assets) {
    let offset = 0;
    const slices = [];
    for (const range of asset.ranges) {
      for (const run of subtractIntervals(range, exclusions)) {
        for (const gap of source.gaps.filter(g => touches(g, run))) {
          const part = { ...gap, startMs: Math.max(gap.startMs, run.startMs), endMs: Math.min(gap.endMs, run.endMs) };
          slices.push({ part, start: offset + part.startMs - run.startMs, end: offset + part.endMs - run.startMs });
        }
        offset += run.endMs - run.startMs;
      }
    }
    const groups = [];
    for (const slice of slices.sort((a, b) => a.start - b.start)) {
      const last = groups.at(-1);
      if (last && last.end === slice.start) { last.end = slice.end; last.parts.push(slice.part); }
      else groups.push({ start: slice.start, end: slice.end, parts: [slice.part] });
    }
    for (const group of groups.filter(g => g.end - g.start >= 300)) {
      const same = reserved.find(p => p.parts.length === group.parts.length && p.parts.every((part, i) =>
        part.startMs === group.parts[i].startMs && part.endMs === group.parts[i].endMs && part.assetId === asset.assetId));
      pauses.push({ id: same?.id ?? `p${nextId++}`, assetId: asset.assetId,
        startMs: group.parts[0].startMs, endMs: group.parts.at(-1).endMs,
        row: group.parts.at(-1).row, parts: group.parts });
    }
  }
  return pauses;
}

function draftRetainedPauses(source, exclusions, catalog) {
  const groups = [], reserved = [...source.pauses, ...catalog];
  let offset = 0, previousOrder = -1, block = 0;
  for (const asset of source.assets) {
    if (asset.playback.order !== previousOrder + 1) block++;
    previousOrder = asset.playback.order;
    const speed = asset.playback.speed;
    for (const range of asset.ranges) for (const run of subtractIntervals(range, exclusions)) {
      for (const gap of source.gaps.filter(g => touches(g, run))) {
        const part = { ...gap, startMs: Math.max(gap.startMs, run.startMs), endMs: Math.min(gap.endMs, run.endMs) };
        const start = offset + (part.startMs - run.startMs) / speed, end = offset + (part.endMs - run.startMs) / speed;
        const last = groups.at(-1);
        if (last && last.block === block && Math.abs(last.end - start) < 1e-7) { last.end = end; last.parts.push(part); }
        else groups.push({ start, end, block, parts: [part] });
      }
      offset += (run.endMs - run.startMs) / speed;
    }
  }
  let nextId = Math.max(0, ...reserved.map(p => Number(p.id.slice(1)))) + 1;
  return groups.filter(g => g.end - g.start >= 300).map(g => {
    const same = reserved.find(p => JSON.stringify(p.parts) === JSON.stringify(g.parts));
    const last = g.parts.at(-1);
    return { id: same?.id ?? `p${nextId++}`, assetId: last.assetId, startMs: last.startMs, endMs: last.endMs, row: last.row, parts: g.parts };
  });
}
