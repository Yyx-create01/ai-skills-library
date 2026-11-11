import { digest, escapeXml, subtractIntervals, touches } from "./xml-source.mjs";
import { semanticUnits } from "./xml-semantic-catalog.mjs";

const attribute = value => escapeXml(String(value)).replaceAll('"', "&quot;");

// Source windows are partitioned at the already frozen semantic boundaries.
// Inter-unit retained silence belongs to the preceding unit; no new silence
// threshold or sentence splitter is introduced by topic selection.
export function topicCatalog(ledger, cleanup, query) {
  if (ledger.mode !== "assets" || ledger.cutMode !== "topic_cut") throw new Error("topic_cut_requires_raw_assets");
  const { source, compiled, plan } = cleanup;
  if (ledger.assets.length !== source.assets.length || source.assets.some((asset, i) => asset.assetId !== ledger.assets[i].assetId)) {
    throw new Error("topic_source_asset_lineage_mismatch");
  }
  if (source.assets.some((asset, i) => asset.ranges.length !== 1
    || asset.ranges[0].startMs !== ledger.assets[i].sourceWindow?.startMs
    || asset.ranges[0].endMs !== ledger.assets[i].sourceWindow?.endMs)) throw new Error("topic_source_window_lineage_mismatch");
  const entries = [];
  for (const asset of source.assets) for (const window of asset.ranges) {
    const units = semanticUnits(source).filter(unit => unit.assetId === asset.assetId
      && touches(window, { assetId: unit.assetId, startMs: unit.words[0]?.startMs ?? unit.rows[0].startMs,
        endMs: unit.words.at(-1)?.endMs ?? unit.rows.at(-1).endMs }))
      .filter(unit => !unit.available || unit.words.some(word => !compiled.exclusions.some(cut => touches(cut, word))));
    if (!units.length && subtractIntervals(window, compiled.exclusions).length) throw new Error("topic_retained_content_without_unit");
    for (let i = 0; i < units.length; i++) {
      const unit = units[i], next = units[i + 1];
      const first = unit.words[0]?.startMs ?? unit.rows[0].startMs;
      const last = unit.words.at(-1)?.endMs ?? unit.rows.at(-1).endMs;
      const startMs = i === 0 ? window.startMs : first;
      const endMs = next ? (next.words[0]?.startMs ?? next.rows[0].startMs) : window.endMs;
      if (first < window.startMs || last > endMs || endMs > window.endMs || startMs >= endMs) {
        throw new Error("topic_unit_window_or_overlap_invalid");
      }
      const pieces = subtractIntervals({ assetId: asset.assetId, startMs, endMs }, compiled.exclusions);
      const words = unit.words.filter(word => !compiled.exclusions.some(cut => touches(cut, word)));
      if (!pieces.length) continue;
      if (source.words.some(word => pieces.some(piece => touches(piece, word)) && !words.includes(word))) {
        throw new Error("topic_unit_intersects_foreign_or_partial_word");
      }
      const speakers = [...new Set(unit.rows.map(row => row.speaker).filter(Boolean))];
      entries.push({ id: unit.available ? unit.id : `readonly_${entries.length + 1}`, available: unit.available,
        assetId: asset.assetId, assetAlias: asset.id, order: entries.length, speakers,
        text: unit.available ? words.map(word => word.text).join("") : unit.rows.map(row => row.text).join(""),
        durationMs: pieces.reduce((sum, part) => sum + part.endMs - part.startMs, 0), pieces,
        fragments: pieces.map(piece => ({ text: words.filter(word => touches(piece, word)).map(word => word.text).join("") })) });
    }
  }
  if (!entries.some(entry => entry.available)) throw new Error("topic_no_addressable_retained_speech");
  const snapshotId = digest({ ledger, query, source: source.snapshotId, cleanup: plan, entries });
  return { schema: "studio.edit.speaker-cut.topic-catalog.v1", analysisId: source.analysisId, snapshotId, entries,
    unavailable: entries.filter(entry => !entry.available).map(entry => ({ id: entry.id, assetId: entry.assetId,
      pieces: entry.pieces, reason: "source_word_boundaries_missing" })) };
}

export function topicXml(entries, tag = "transcript") {
  let xml = `<${tag}>`, asset, previous;
  for (const entry of entries) {
    if (asset !== entry.assetAlias) {
      if (asset !== undefined) xml += "</asset><splice/>";
      xml += `<asset id="${attribute(entry.assetAlias)}">`;
      asset = entry.assetAlias;
    } else if (previous && previous.pieces.at(-1)?.endMs !== entry.pieces[0]?.startMs) {
      xml += "<splice/>";
    }
    const speaker = entry.speakers.length ? ` speaker="${attribute(entry.speakers.join(" / "))}"` : "";
    xml += entry.available
      ? `<unit id="${entry.id}" duration_ms="${entry.durationMs}"${speaker}>${entry.fragments.map(fragment => escapeXml(fragment.text)).join("<splice/>")}</unit>\n`
      : `<readonly${speaker}>${escapeXml(entry.text)}</readonly>\n`;
    previous = entry;
  }
  return xml + (asset !== undefined ? "</asset>" : "") + `</${tag}>`;
}

export function compileTopicManuscript(catalog, result, candidateIds, expectedIntent = result.orderIntent) {
  if (result.orderIntent !== expectedIntent) throw new Error("topic_order_intent_changed");
  if (!["preserve_source", "follow_requested_structure", "organize_by_topic"].includes(expectedIntent)) {
    throw new Error("topic_order_intent_invalid");
  }
  const orderPolicy = expectedIntent === "preserve_source" ? "source" : "topic";
  const available = new Map(catalog.entries.filter(entry => entry.available).map(entry => [entry.id, entry]));
  const used = new Set(), sourceMap = [], runs = [], sections = [];
  let offset = 0, previousOrder = -1;
  for (const section of result.sections) {
    const paragraphs = [];
    for (const paragraph of section.paragraphs) {
      let text = "";
      const paragraphStart = offset;
      for (const id of paragraph.unitIds) {
        const unit = available.get(id);
        if (!unit || !candidateIds.has(id)) throw new Error("topic_unknown_unavailable_or_unrecalled_unit");
        if (used.has(id)) throw new Error("topic_duplicate_playback_unit");
        if (orderPolicy === "source" && unit.order <= previousOrder) throw new Error("topic_source_order_changed");
        previousOrder = unit.order; used.add(id); text += unit.text;
        const startMs = offset;
        for (const piece of unit.pieces) {
          const durationMs = piece.endMs - piece.startMs;
          runs.push({ ...piece, durationMs });
          offset += durationMs;
        }
        sourceMap.push({ unitId: id, sectionIndex: sections.length, paragraphIndex: paragraphs.length,
          timelineStartMs: startMs, timelineEndMs: offset, assetId: unit.assetId, sourcePieces: unit.pieces, text: unit.text });
      }
      paragraphs.push({ ...paragraph, text, startMs: paragraphStart, endMs: offset });
    }
    sections.push({ title: section.title, paragraphs });
  }
  const omissions = catalog.entries.filter(entry => entry.available && !used.has(entry.id))
    .map(entry => ({ unitId: entry.id, assetId: entry.assetId, sourcePieces: entry.pieces, text: entry.text, reason: "topic_selection" }));
  const status = result.status === "blocked" ? "blocked"
    : result.missingTopics.length || catalog.unavailable.length || result.status === "incomplete" ? "incomplete" : "ready";
  return { schema: "studio.edit.speaker-cut.topic-manuscript.v2", snapshotId: catalog.snapshotId, status,
    orderIntent: expectedIntent, orderPolicy, sections, missingTopics: result.missingTopics, issues: result.issues,
    durationMs: offset, sourceMap, runs, omissions, unavailable: catalog.unavailable };
}

export function manuscriptXml(manuscript) {
  // Review the speech in playback order without letting a silent chapter title
  // supply a missing antecedent or explanation. The plan is supplied separately.
  return "<manuscript>" + manuscript.sections.flatMap(section => section.paragraphs)
    .map(paragraph => `<paragraph units="${attribute(paragraph.unitIds.join(" "))}">${escapeXml(paragraph.text)}</paragraph>`)
    .join("\n") + "</manuscript>";
}

export function manuscriptText(manuscript) {
  return manuscript.sections.map(section => `${section.title}\n${section.paragraphs.map(paragraph => paragraph.text).join("\n\n")}`).join("\n\n");
}
