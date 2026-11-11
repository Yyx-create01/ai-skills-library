import { ownsRow, touches, unionIntervals } from "./xml-source.mjs";

const address = ({ assetId, startMs, endMs }) => ({ assetId, startMs, endMs });
const actionKey = entry => JSON.stringify([entry.pageIndex, entry.flow, entry.cut ?? entry.pauseId]);

// Group only actual authorized slices. Overlap/adjacency and the slices of one
// explicit action share a recovery block; gaps between slices never become cuts.
export function createRecoveryBlocks(source, compiled) {
  const groups = [];
  for (const entry of compiled.entries.filter(entry => !entry.automaticRule)) {
    const key = actionKey(entry);
    const matches = groups.filter(group => group.keys.has(key) || group.parts.some(part =>
      part.assetId === entry.assetId && part.startMs <= entry.endMs && entry.startMs <= part.endMs));
    const group = { entries: [entry, ...matches.flatMap(item => item.entries)],
      keys: new Set([key, ...matches.flatMap(item => [...item.keys])]) };
    group.parts = unionIntervals(group.entries).map(address);
    for (const match of matches) groups.splice(groups.indexOf(match), 1);
    groups.push(group);
  }
  const order = part => source.assets.findIndex(asset => asset.assetId === part.assetId);
  const compare = (a, b) => order(a) - order(b) || a.startMs - b.startMs || a.endMs - b.endMs;
  for (const group of groups) group.parts.sort(compare);
  return groups.sort((a, b) => compare(a.parts[0], b.parts[0])).map((group, index) => {
    const rows = [...source.words, ...source.gaps].filter(item => group.parts.some(part => touches(item, part))).map(item => item.row);
    if (!rows.length) throw new Error("XML recovery block has no source ownership.");
    return { id: `d${index + 1}`, first: Math.min(...rows), last: Math.max(...rows),
      parts: group.parts, entries: group.entries };
  });
}

export function compileFinalRestorations(page, restorations) {
  const blocks = page.recoveryBlocks ?? [];
  if (!Array.isArray(restorations) || restorations.length > page.input.limits.maxRestorations) {
    throw new Error("XML final review requires an explicit restorations array within its limit.");
  }
  const byId = new Map(blocks.map(block => [block.id, block])), restored = new Set(), audit = [];
  for (const restoration of restorations) {
    if (!restoration || typeof restoration !== "object" || Array.isArray(restoration)
      || Object.keys(restoration).length !== 2 || !Object.hasOwn(restoration, "id") || !Object.hasOwn(restoration, "reason")
      || !["broken_sentence", "missing_information"].includes(restoration.reason)) {
      throw new Error("XML final restoration fields are invalid.");
    }
    const block = byId.get(restoration.id);
    if (!block || restored.has(block.id) || !ownsRow(page, block.first) || !ownsRow(page, block.last)) {
      throw new Error("XML final restoration is unknown, duplicate or foreign.");
    }
    restored.add(block.id);
    audit.push({ flow: page.input.flow, pageIndex: page.input.pageIndex, snapshotId: page.input.snapshotId,
      id: block.id, reason: restoration.reason, parts: block.parts });
  }
  const entries = blocks.filter(block => !restored.has(block.id)).flatMap(block => block.entries.map(entry => ({
    ...entry, originStage: "initial", initialPageIndex: entry.pageIndex,
    pageIndex: page.input.pageIndex, initialDeletionBlock: block.id,
  })));
  return { entries, audit };
}
