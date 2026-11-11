import { ownsRow } from "./xml-source.mjs";

export const semanticBoundaryPolicy = "leading-zero-coverage-boundary.v1";

// Ignore at most one empty leading boundary. No source word belongs to it.
// This is not a repair of an unknown ID, semantic endpoint or deletion range.
export function semanticPartitionEnds(source, pages, pageIndex, unitEnds) {
  const page = pages[pageIndex], first = page.words[0], previous = pages[pageIndex - 1];
  const predecessor = first && source.words[first.index - 1];
  const emptyLeading = predecessor && previous && predecessor.assetId === first.assetId
    && previous.words.at(-1)?.id === predecessor.id && ownsRow(previous, predecessor.row)
    && !ownsRow(page, predecessor.row) && unitEnds[0] === predecessor.id;
  if (!emptyLeading) return { unitEnds, filtering: [] };
  return { unitEnds: unitEnds.slice(1), filtering: [{
    policy: semanticBoundaryPolicy, pageIndex, itemIndex: 0,
    endpoint: predecessor.id, firstOwnedWord: first.id,
    affectedWordCount: 0, reason: "zero_coverage_leading_boundary",
  }] };
}
