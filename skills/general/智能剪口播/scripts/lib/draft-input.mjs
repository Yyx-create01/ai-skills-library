import { canonicalDraftSyntax } from "./draft-xml-syntax.mjs";
import { digest, escapeXml, subtractIntervals } from "./xml-source.mjs";
import { selectionXmlLiteral } from "./selection-literal.mjs";

const decode = text => text.replace(/&(?:amp|lt|gt|quot|apos|#\d+|#x[\da-f]+);/gi, entity => {
  const named = { "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"', "&apos;": "'" };
  return named[entity] ?? String.fromCodePoint(entity.startsWith("&#x") ? parseInt(entity.slice(3, -1), 16) : Number(entity.slice(2, -1)));
});
const attr = (text, name) => decode(new RegExp(`(?:^|\\s)${name}\\s*=\\s*(["'])(.*?)\\1`, "s").exec(text)?.[2] ?? "");
const quoted = text => escapeXml(String(text)).replaceAll('"', "&quot;");
const selector = id => `draft.select(${JSON.stringify(`[id="${id.replaceAll('"', '\\"')}"]`)})`;

export function draftInput(xml, resourceMap, snapshot) {
  if (!canonicalDraftSyntax(xml) || /<(?:transition|speed_curve|curve_speed|speed_points|time_remap|reverse)\b/iu.test(xml)) throw new Error("draft_structure_unsupported");
  if (!snapshot?.source_snapshot_ref) throw new Error("draft_runtime_snapshot_required");
  const main = /<main\b[^>]*>([\s\S]*?)<\/main>/u.exec(xml);
  const multi = /<multi\b[^>]*>([\s\S]*?)<\/multi>/u.exec(xml);
  if (!main || multi?.[1].trim() || (xml.match(/<main\b/gu) ?? []).length !== 1) throw new Error("draft_requires_pure_main_track");
  const remaining = xml.replace(main[0], "").replace(/<multi\b[^>]*(?:\/>|>\s*<\/multi>)/u, "")
    .replace(/^\s*<draft\b[^>]*>/u, "").replace(/<\/draft>\s*$/u, "");
  if (remaining.trim()) throw new Error("draft_root_child_unsupported");
  const clips = [], used = new Set();
  let cursor = 0;
  for (const match of main[1].matchAll(/<(video|image)\b([^>]*)>([\s\S]*?)<\/\1\s*>/gu)) {
    if (main[1].slice(cursor, match.index).trim()) throw new Error("draft_main_child_unsupported");
    cursor = match.index + match[0].length;
    const id = attr(match[2], "id"), ref = attr(match[2], "ref");
    if (!id || used.has(id)) throw new Error("draft_clip_id_invalid");
    used.add(id);
    const time = /<time\b([^>]*)(?:\/>|>(\s*)<\/time>)/u.exec(match[3]);
    if (!time || (match[3].match(/<time\b/gu) ?? []).length !== 1
      || /\b(?:speed_curve|curve_speed|curve_speed_name|curve_speed_resource_id|speed_points|time_remap|reverse)\s*=/u.test(match[2] + time[1])) throw new Error("draft_time_mapping_unsupported");
    const startMs = Number(attr(time[1], "material_start") || 0), duration = Number(attr(time[1], "duration")), speed = Number(attr(time[1], "speed") || 1);
    if (![startMs, duration, speed].every(Number.isFinite) || startMs < 0 || duration <= 0 || speed <= 0) throw new Error("draft_time_mapping_invalid");
    const resource = resourceMap.find(r => r.asset_id === ref || r.ref === ref);
    const realAssetId = resource?.metadata?.assetLibraryAssetId;
    if (match[1] === "video" && !realAssetId) throw new Error("draft_asset_mapping_missing");
    clips.push({ id, instanceId: `clip_${digest({ snapshot: snapshot.input_hash, id }).slice(0, 24)}`, realAssetId, ref, tag: match[1],
      order: clips.length, startMs, endMs: startMs + duration * speed, speed, xml: match[0], timeXml: time[0] });
  }
  if (main[1].slice(cursor).trim() || !clips.length) throw new Error("draft_main_child_unsupported");
  const ids = [...xml.matchAll(/\bid\s*=\s*(["'])(.*?)\1/gu)].map(m => decode(m[2]));
  if (new Set(ids).size !== ids.length) throw new Error("draft_duplicate_ids");
  return { schema: "studio.edit.speaker-cut.input-ledger.v1", mode: "draft", baseline: snapshot, clips, ids,
    assetIds: [...new Set(clips.filter(c => c.tag === "video").map(c => c.realAssetId))] };
}

export function instanceTranscripts(ledger, transcripts) {
  return ledger.clips.filter(c => c.tag === "video").map(clip => {
    const transcript = transcripts.find(t => t.assetId === clip.realAssetId);
    if (!transcript || clip.endMs > transcript.durationMs + 0.001) throw new Error("draft_full_transcript_missing_or_window_invalid");
    const segments = [];
    for (const segment of transcript.segments) {
      const words = segment.words ?? [];
      if (!words.length) {
        if (segment.endMs > clip.startMs && segment.startMs < clip.endMs) segments.push({ ...segment,
          startMs: Math.max(segment.startMs, clip.startMs), endMs: Math.min(segment.endMs, clip.endMs), words: [] });
        continue;
      }
      let group = [];
      const flush = () => { if (group.length) segments.push({ ...segment, text: group.map(w => w.text).join(""),
        startMs: group[0].startMs, endMs: group.at(-1).endMs, words: group }); group = []; };
      for (const word of words) {
        if (word.endMs <= clip.startMs || word.startMs >= clip.endMs) continue;
        if (word.startMs < clip.startMs || word.endMs > clip.endMs) {
          flush(); segments.push({ ...(segment.nativeSentence !== undefined ? { nativeSentence: segment.nativeSentence } : {}), text: word.text,
            startMs: Math.max(word.startMs, clip.startMs), endMs: Math.min(word.endMs, clip.endMs), words: [] });
        } else group.push(word);
      }
      flush();
    }
    // A verified silent source window has no semantic edits; preserve its clip unchanged.
    if (!segments.length) return undefined;
    return { ...transcript, assetId: clip.instanceId, segments, sourceWindow: { startMs: clip.startMs, endMs: clip.endMs },
      playback: { speed: clip.speed, order: clip.order, joined: clip.order > 0 } };
  }).filter(Boolean);
}

function normalizedCutTimeXml(clip, part) {
  let timeXml = clip.timeXml.replace(/\b(material_start|duration)\s*=\s*(["'])(.*?)\2/gu,
    (_, key) => `${key}="${key === "material_start" ? part.startMs : part.endMs - part.startMs}"`);
  if (!/\bmaterial_start\s*=/u.test(timeXml)) timeXml = timeXml.replace(/<time\b/u, `<time material_start="${part.startMs}"`);
  if (/\bspeed\s*=/u.test(timeXml)) timeXml = timeXml.replace(/\bspeed\s*=\s*(["'])(.*?)\1/u, 'speed="1"');
  else timeXml = timeXml.replace(/<time\b/u, '<time speed="1"');
  return timeXml;
}

function splitXml(clip, part, suffix, usedIds) {
  let xml = clip.xml.replace(clip.timeXml, normalizedCutTimeXml(clip, part));
  if (suffix === 0) return xml;
  const map = new Map([...xml.matchAll(/\bid\s*=\s*(["'])(.*?)\1/gu)].map(m => {
    const id = decode(m[2]); let next = `${id}_cut_${suffix}`, n = 1;
    while (usedIds.has(next)) next = `${id}_cut_${suffix}_${n++}`;
    usedIds.add(next); return [id, next];
  }));
  xml = xml.replace(/\b(id|bind_to|target_seg_id|align_start_to|align_end_to)\s*=\s*(["'])(.*?)\2/gu,
    (full, key, _quote, value) => {
      const decoded = decode(value);
      if (map.has(decoded)) return `${key}="${quoted(map.get(decoded))}"`;
      if (key === "align_start_to" || key === "align_end_to") {
        const anchor = /^(.*)(\.(?:left|right))$/u.exec(decoded);
        if (anchor && map.has(anchor[1])) return `${key}="${quoted(map.get(anchor[1]) + anchor[2])}"`;
      }
      return full;
    });
  return xml;
}

export function draftSelection(ledger, final) {
  const actions = [], usedIds = new Set(ledger.ids);
  for (const clip of ledger.clips) {
    const cuts = final.exclusionLedger.filter(c => c.assetId === clip.instanceId);
    if (!cuts.length) continue;
    if (clip.tag !== "video" || cuts.some(c => c.startMs < clip.startMs || c.endMs > clip.endMs)) throw new Error("draft_cut_outside_instance");
    const parts = subtractIntervals({ assetId: clip.instanceId, startMs: clip.startMs, endMs: clip.endMs }, cuts);
    actions.push(parts.length ? `${selector(clip.id)}.replaceWithXml(${selectionXmlLiteral(parts.map((p, i) => splitXml(clip, p, i, usedIds)))});`
      : `${selector(clip.id)}.remove();`);
  }
  return { selection: actions.length ? `${actions.join("\n")}\ndraft.apply();` : undefined,
    source_snapshot_ref: ledger.baseline.source_snapshot_ref,
    report: final.exclusionLedger.map(cut => {
      const clip = ledger.clips.find(c => c.instanceId === cut.assetId);
      if (!clip) throw new Error("draft_cut_unknown_instance");
      return { ...cut, clip_id: clip.id, assetId: clip.realAssetId, playbackDurationMs: (cut.endMs - cut.startMs) / clip.speed,
        status: cut.automaticCleanup?.length ? "model_and_cleanup_rule_authorized" : "model_authorized",
        decisions: final.decisions?.filter(d => d.assetId === cut.assetId && d.startMs < cut.endMs && d.endMs > cut.startMs) };
    }) };
}
