// Freeze the executable media window before any model decisions. Container/ASR
// duration can include an audio tail outside the native video resource.
export function rawAsset(transcript, resourceMap) {
  const resource = resourceMap.find(r => r.metadata?.assetLibraryAssetId === transcript.assetId
    || r.metadata?.projectArtifactRef === transcript.assetId);
  if (!resource?.asset_id) throw new Error("raw_input_blueprint_missing");
  const durationUs = resource.metadata?.duration_us;
  if (typeof durationUs !== "number" || !Number.isFinite(durationUs) || durationUs <= 0) {
    throw new Error("raw_input_resource_duration_missing");
  }
  const transcriptEnd = transcript.durationMs;
  if (typeof transcriptEnd !== "number" || !Number.isFinite(transcriptEnd) || transcriptEnd <= 0) {
    throw new Error("raw_input_transcript_duration_invalid");
  }
  const endMs = Math.min(durationUs / 1000, transcriptEnd);
  const units = transcript.segments.flatMap(s => s.words?.length ? s.words : [s]);
  if (units.some(w => !Number.isFinite(w.startMs) || !Number.isFinite(w.endMs)
    || w.endMs <= w.startMs || w.endMs <= 0 || w.startMs >= endMs)) throw new Error("raw_input_speech_outside_resource");
  return { assetId: transcript.assetId, blueprintRef: resource.asset_id,
    sourceWindow: { startMs: 0, endMs }, transcriptDurationMs: transcriptEnd, resourceDurationMs: durationUs / 1000,
    readonlyBoundaryUnitCount: units.filter(w => w.startMs < 0 || w.endMs > endMs).length };
}

export function rawTranscripts(ledger, transcripts) {
  if (JSON.stringify(transcripts.map(t => t.assetId)) !== JSON.stringify(ledger.assetIds)) throw new Error("raw_asset_order_changed");
  return transcripts.map((t, i) => {
    const asset = ledger.assets[i];
    if (!asset.sourceWindow || t.durationMs !== asset.transcriptDurationMs) throw new Error("raw_input_window_missing_or_changed");
    const segments = t.segments.flatMap(segment => {
      const result = [], end = asset.sourceWindow.endMs;
      if (!segment.words?.length) return [{ ...segment, startMs: Math.max(0, segment.startMs), endMs: Math.min(end, segment.endMs), words: [] }];
      let group = [];
      const flush = () => {
        if (group.length) result.push({ ...segment, text: group.map(w => w.text).join(""),
          startMs: group[0].startMs, endMs: group.at(-1).endMs, words: group });
        group = [];
      };
      for (const word of segment.words) {
        if (word.startMs < 0 || word.endMs > end) {
          flush(); result.push({ ...(segment.nativeSentence !== undefined ? { nativeSentence: segment.nativeSentence } : {}), text: word.text,
            startMs: Math.max(0, word.startMs), endMs: Math.min(end, word.endMs), words: [] });
        } else group.push(word);
      }
      flush(); return result;
    });
    return { ...t, segments, sourceWindow: asset.sourceWindow };
  });
}
