export function deduplicateHighRecallCandidates(pauses, spoken) {
  const deletions = [], duplicates = [];
  for (const [array, items] of [["pauseDeletions", pauses], ["spokenDeletions", spoken]]) {
    const seen = new Map();
    for (const [index, candidate] of items.entries()) {
      const key = JSON.stringify([candidate.startUnitId, candidate.endUnitId, candidate.reasonCode]);
      if (seen.has(key)) {
        duplicates.push({ array, index, retainedIndex: seen.get(key), candidate: { ...candidate } });
      } else {
        seen.set(key, index);
        deletions.push(candidate);
      }
    }
  }
  return { deletions, duplicates };
}
