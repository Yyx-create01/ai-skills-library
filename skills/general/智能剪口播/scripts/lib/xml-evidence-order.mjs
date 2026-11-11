import { flowContracts } from "./xml-flow-contract.mjs";

const helpers = ["review_deletions", "organize_semantic_units", ...Object.values(flowContracts).flatMap(flow => [flow.initial, flow.final])];

// Only order transport references. Every unchanged object still goes through
// the existing schema, lineage, completeness and address checks.
export function orderXmlEvidence(values) {
  const tagged = values.map((value, from) => {
    const rank = helpers.indexOf(value?.helperId), pageIndex = value?.input?.pageIndex;
    if (rank < 0 || !Number.isSafeInteger(pageIndex) || pageIndex < 0) {
      throw new Error("XML evidence helper or page is not addressable.");
    }
    return { value, from, rank, pageIndex };
  });
  tagged.sort((a, b) => a.rank - b.rank || a.pageIndex - b.pageIndex || a.from - b.from);
  return { values: tagged.map(item => item.value),
    reordered: tagged.flatMap((item, to) => item.from === to ? [] : [{
      from: `r${String(item.from).padStart(3, "0")}`, to: `r${String(to).padStart(3, "0")}`,
      helperId: item.value.helperId, pageIndex: item.pageIndex,
    }]) };
}
