const catalogs = new WeakMap();

export function nativeSentences(source) {
  if (catalogs.has(source)) return catalogs.get(source);
  const groups = [];
  let serial = 0;
  for (const row of source.rows) {
    const native = row.nativeSentence;
    const known = native && typeof native.id === "string" && native.id.length > 0
      && typeof native.text === "string" && Number.isSafeInteger(native.index)
      && native.index >= 0 && Number.isSafeInteger(native.wordCount) && native.wordCount >= 0;
    const previous = groups.at(-1);
    if (known && previous?.native?.id === native.id && previous.assetId === row.assetId) {
      if (JSON.stringify(previous.native) !== JSON.stringify(native)) previous.invalid = true;
      previous.rows.push(row); previous.last = row.index;
    } else groups.push({ id: known ? `asr_s${++serial}` : undefined, native: known ? native : null,
      assetId: row.assetId, first: row.index, last: row.index, rows: [row] });
  }
  for (const group of groups) {
    group.words = group.rows.flatMap(row => row.words);
    const asset = source.assets.find(asset => asset.assetId === group.assetId);
    group.clipped = !!group.native && (group.native.wordCount > group.words.length
      || (Number.isFinite(group.native.startMs) && Number.isFinite(group.native.endMs)
        && !asset.ranges.some(range => range.startMs <= group.native.startMs && group.native.endMs <= range.endMs)));
  }
  catalogs.set(source, groups);
  return groups;
}
