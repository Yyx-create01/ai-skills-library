import { retainedPauses, subtractIntervals, touches, unionIntervals } from "./xml-source.mjs";

export const shortFragmentPolicy = "wordless-residue-lt-2000ms.v1";
export const shortFragmentThresholdMs = 2000;
export const longSilencePolicy = "wordless-final-silence-gt-2000ms.v1";
export const longSilenceThresholdMs = 2000;

export function inspectShortFragments(source, exclusions) {
  const cuts = unionIntervals(exclusions), automaticEntries = [], wordRanges = [];
  for (const asset of source.assets) {
    const speed = asset.playback?.speed ?? 1;
    if (!Number.isFinite(speed) || speed <= 0) throw new Error("Short-fragment inspection requires positive playback speed.");
    const words = source.words.filter(word => word.assetId === asset.assetId);
    const unknown = source.unknown.filter(row => row.assetId === asset.assetId);
    for (const range of asset.ranges) for (const run of subtractIntervals(range, cuts)) {
      const playbackDurationMs = (run.endMs - run.startMs) / speed;
      if (playbackDurationMs >= shortFragmentThresholdMs || unknown.some(row => touches(row, run))) continue;
      const present = words.filter(word => touches(word, run));
      if (present.length) {
        wordRanges.push({ ...run, playbackDurationMs, from: present[0].id, to: present.at(-1).id,
          first: present[0].row, last: present.at(-1).row });
      } else if (cuts.some(cut => cut.assetId === run.assetId
        && (cut.endMs === run.startMs || cut.startMs === run.endMs))) {
        automaticEntries.push({ assetId: run.assetId, startMs: run.startMs, endMs: run.endMs,
          reason: "pause", evidenceWords: "", automaticRule: shortFragmentPolicy, playbackDurationMs });
      }
    }
  }
  return { automaticEntries, wordRanges };
}

// This runs only after every model review and restoration has been compiled.
// retainedPauses supplies the exact source slices that are contiguous on the
// final playback timeline, including pauses composed by earlier deletions.
export function inspectLongSilences(source, exclusions) {
  const automaticEntries = [];
  for (const pause of retainedPauses(source, exclusions)) {
    const playbackDurationMs = pause.parts.reduce((sum, part) => {
      const asset = source.assets.find(item => item.assetId === part.assetId);
      const speed = asset?.playback?.speed ?? 1;
      if (!Number.isFinite(speed) || speed <= 0) throw new Error("Long-silence inspection requires positive playback speed.");
      return sum + (part.endMs - part.startMs) / speed;
    }, 0);
    if (playbackDurationMs <= longSilenceThresholdMs) continue;
    if (pause.parts.some(part => source.words.some(word => touches(word, part))
      || source.unknown.some(row => touches(row, part)))) continue;
    // A completely speechless draft clip is intentionally outside the source
    // catalog. Keep the guard for malformed or future source representations.
    if (pause.parts.some(part => !source.words.some(word => word.assetId === part.assetId)
      && !source.unknown.some(row => row.assetId === part.assetId))) continue;
    for (const part of pause.parts) automaticEntries.push({
      assetId: part.assetId,
      startMs: part.startMs,
      endMs: part.endMs,
      reason: "pause",
      evidenceWords: "",
      automaticRule: longSilencePolicy,
      pauseId: pause.id,
      playbackDurationMs,
    });
  }
  return { automaticEntries };
}
