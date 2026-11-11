import { digest, unionIntervals } from "./xml-source.mjs";
import { requireFlows } from "./xml-flow-contract.mjs";
import { buildXmlPages } from "./xml-review-pages.mjs";
import { compileXmlPlans } from "./xml-edit-plan.mjs";
import { boundDecision } from "./xml-request-binding.mjs";

// Replay immutable evidence in route order. No model decision is inferred here.
export function resolveXmlFlows(source, evidences, { flow, flows, stage }, associations = []) {
  const route = requireFlows(flows ?? evidences[0]?.input?.flows);
  if (stage !== "complete" && (!route.includes(flow) || !["initial", "final"].includes(stage))) {
    throw new Error("XML preparation requires an enabled flow and stage.");
  }
  let cursor = 0;
  const completed = [], entries = [], dataFiltering = [], finalReviewRestorations = [];
  let actionCount = 0;
  const take = pages => {
    const group = evidences.slice(cursor, cursor + pages.length);
    cursor += pages.length;
    const compiled = compileXmlPlans(source, pages, group);
    dataFiltering.push(...compiled.dataFiltering);
    return { evidences: group, compiled };
  };
  const outputPages = pages => {
    if (cursor !== evidences.length) throw new Error("XML preparation has extra or out-of-order evidence.");
    return { pages };
  };
  for (const current of route) {
    const basis = { flow: current, flows: route, exclusions: unionIntervals(entries),
      snapshotId: digest({ source: source.snapshotId, flow: current, flows: route, completed: completed.map(boundDecision) }) };
    const initialPages = buildXmlPages(source, { basis, associations });
    if (current === flow && stage === "initial") return outputPages(initialPages);
    const initial = take(initialPages);
    const finalPages = buildXmlPages(source, { basis, initial, associations });
    if (current === flow && stage === "final") return outputPages(finalPages);
    const final = take(finalPages);
    entries.push(...final.compiled.entries);
    finalReviewRestorations.push(...final.compiled.finalReviewRestorations);
    actionCount += final.compiled.actionCount;
    completed.push(...final.evidences);
  }
  if (stage !== "complete" || cursor !== evidences.length) throw new Error("XML cleanup has extra or out-of-order evidence.");
  return { entries, exclusions: unionIntervals(entries), dataFiltering, finalReviewRestorations, actionCount };
}
