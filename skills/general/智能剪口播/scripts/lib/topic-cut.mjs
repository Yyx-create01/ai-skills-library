import { compiledCleanup, pagedRetainedRuns } from "./cleanup.mjs";
import { digest, subtractIntervals } from "./xml-source.mjs";
import { topicCatalog, topicXml, compileTopicManuscript, manuscriptXml } from "./topic-catalog.mjs";
import { topicHelpers, topicOperations, topicPage, topicRecallPages, requireTopicBudget,
  topicRecallResult, bindTopicEvidence, validateTopicManuscript } from "./topic-protocol.mjs";

export class TopicCutBlockedError extends Error {
  constructor(stage, manuscript) {
    super(`topic_${stage}_blocked: ${manuscript.issues.join("; ")}`);
    this.summary = { cutMode: "topic_cut", blockedStage: stage, topicStatus: "blocked",
      missingTopics: [...manuscript.missingTopics], topicIssues: [...manuscript.issues],
      unavailableSourceCount: manuscript.unavailable.length, actualDraftApplied: false };
  }
}

export function prepareTopicCut(ledger, evidence, topicEvidence, operation, requestedPage = 0) {
  if (ledger.cutMode !== "topic_cut" || ledger.mode !== "assets") throw new Error("topic_cut_requires_raw_assets");
  const query = evidence[0]?.query;
  if (typeof query !== "string" || !query.trim() || evidence.some(item => item.query !== query)) throw new Error("topic_original_query_required");
  const cleanup = compiledCleanup(evidence, { nativeSentenceRows: ledger.nativeSentenceRows });
  // Topic Cut never reinterprets a local-only or unfinished cleanup as a full
  // cleaned manuscript. The six original helpers keep their existing schemas.
  const flows = evidence.filter(item => item.input?.stage === "final").map(item => item.input.flow);
  if (!flows.includes("repetition") || !flows.includes("local")) throw new Error("topic_requires_both_completed_cleanup_flows");
  const catalog = topicCatalog(ledger, cleanup, query);
  const pages = topicRecallPages(catalog, query);
  if (operation === topicOperations[0]) {
    if (topicEvidence.recalls.length || topicEvidence.plan || topicEvidence.review) throw new Error("topic_recall_rejects_downstream_evidence");
    if (!Number.isSafeInteger(requestedPage) || !pages[requestedPage]) throw new Error("topic_page_out_of_range");
    return { page: pages[requestedPage], catalog, cleanup: cleanup.plan };
  }
  if (requestedPage !== 0) throw new Error("topic_global_stage_has_one_page");
  const recall = topicRecallResult(pages, topicEvidence.recalls, query);
  const candidateIds = new Set(recall.assignments.filter(item => item.topics.length).map(item => item.unitId));
  const candidates = catalog.entries.filter(entry => candidateIds.has(entry.id));
  const fields = { recallFingerprint: recall.fingerprint,
    assignments: recall.assignments.filter(item => item.topics.length),
    sourceXml: topicXml(candidates), unavailableSourceCount: catalog.unavailable.length };
  const compositionInput = requireTopicBudget(topicPage(catalog, topicHelpers[1], query, fields));
  if (operation === topicOperations[1]) {
    if (topicEvidence.plan || topicEvidence.review) throw new Error("topic_composition_rejects_downstream_evidence");
    return { page: compositionInput, catalog, cleanup: cleanup.plan };
  }
  const plan = validateTopicManuscript(bindTopicEvidence(topicEvidence.plan, compositionInput, topicHelpers[1], query), topicHelpers[1]);
  // Ordering is a global decision made with the full candidate manuscript and
  // original Query, never a per-recall-page guess about verbatim speech.
  const manuscript = compileTopicManuscript(catalog, plan, candidateIds);
  if (manuscript.status === "blocked") throw new TopicCutBlockedError("composition", manuscript);
  const reviewInput = requireTopicBudget(topicPage(catalog, topicHelpers[2], query, {
    orderIntent: plan.orderIntent, compositionFingerprint: digest(topicEvidence.plan), manuscriptXml: manuscriptXml(manuscript),
    ...fields,
    // These are the composer's claims, not additional requirements or speech.
    // Keep them separate from the actual listening view and original Query.
    compositionProposal: { status: manuscript.status, sections: plan.sections,
      missingTopics: manuscript.missingTopics, issues: manuscript.issues },
  }));
  if (operation === topicOperations[2]) {
    if (topicEvidence.review) throw new Error("topic_review_rejects_completed_review");
    return { page: reviewInput, catalog, cleanup: cleanup.plan, manuscript };
  }
  if (operation !== "finalize") throw new Error("topic_operation_invalid");
  const reviewed = validateTopicManuscript(bindTopicEvidence(topicEvidence.review, reviewInput, topicHelpers[2], query), topicHelpers[2]);
  const final = compileTopicManuscript(catalog, reviewed, candidateIds, plan.orderIntent);
  if (final.status === "blocked" || !final.runs.length) throw new TopicCutBlockedError("review", final);
  // Defensive subset check uses the same time-union implementation as Clean
  // Cut. It never adjusts an invalid range or bridges a deletion.
  const retained = cleanup.plan.retainedRunPages.flatMap(page => page.runs);
  if (final.runs.some(run => subtractIntervals(run, retained).length)) throw new Error("topic_selection_restores_deleted_content");
  const topicOmissions = retained.flatMap(run => subtractIntervals(run, final.runs))
    .map(run => ({ ...run, durationMs: run.endMs - run.startMs, reason: "topic_selection" }));
  return { catalog, cleanup: cleanup.plan, manuscript: final,
    plan: { ...cleanup.plan, schema: "studio.edit.speaker-cut.topic-final-plan.v2", cutMode: "topic_cut",
      topicSnapshotId: catalog.snapshotId, topicStatus: final.status, topicOmissions,
      topicDecisions: reviewed, topicUnavailable: final.unavailable,
      outputDurationMs: final.durationMs, nextTimelineOffsetMs: final.durationMs,
      retainedRunCount: final.runs.length,
      retainedRunPages: pagedRetainedRuns(final.runs) } };
}
