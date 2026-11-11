export function repetitionPauseAttributes(source, events) {
  const words = events.filter(event => event.type === "word");
  if (!words.length) return "";
  const internal = [];
  let leading = 0, trailing = 0;
  for (const pause of events.filter(event => event.type === "pause")) {
    const parts = pause.parts ?? [pause];
    const duration = parts.reduce((sum, part) => sum + (part.endMs - part.startMs)
      / (source.assets.find(asset => asset.assetId === part.assetId)?.playback?.speed ?? 1), 0);
    const first = parts[0], last = parts.at(-1);
    const before = words.some(word => word.assetId === first.assetId && word.endMs <= first.startMs);
    const after = words.some(word => word.assetId === last.assetId && word.startMs >= last.endMs);
    if (before && after) internal.push(duration);
    else if (after) leading += duration;
    else trailing += duration;
  }
  return (internal.length ? ' internal_pause_count="' + internal.length + '" internal_pause_total_ms="'
    + Math.round(internal.reduce((sum, duration) => sum + duration, 0)) + '" internal_pause_max_ms="'
    + Math.round(Math.max(0, ...internal)) + '"' : "")
    + (leading ? ' leading_pause_ms="' + Math.round(leading) + '"' : "")
    + (trailing ? ' trailing_pause_ms="' + Math.round(trailing) + '"' : "");
}
