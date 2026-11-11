import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { digest } from "./xml-source.mjs";
import { estimateEvidenceTokens } from "./deletion-review-budget.mjs";
import { xmlContextBudget, finishXmlContextBudget } from "./xml-context-budget.mjs";
import { topicXml } from "./topic-catalog.mjs";
import { validateTopicSpeechCheck } from "./topic-speech-check.mjs";
import { compileSkillModelSequenceBinding, renderSkillModelSequenceBinding } from "../../../_lib/skill-model-sequence-binding.mjs";

export const topicHelpers = ["recall_topic_units", "compose_topic_manuscript", "review_topic_manuscript"];
export const topicOperations = ["prepare_topic_recall", "prepare_topic_manuscript", "prepare_topic_review"];
export const topicSchemas = {
  recall_topic_units: "studio.edit.speaker-cut.topic-recall.v2",
  compose_topic_manuscript: "studio.edit.speaker-cut.topic-composition.v2",
  review_topic_manuscript: "studio.edit.speaker-cut.topic-review.v3",
};

function topicTask(helperId) {
  const manifest = JSON.parse(readFileSync(new URL("../../model-tasks.json", import.meta.url), "utf8"));
  if (!topicHelpers.includes(helperId)) throw new Error("topic_helper_invalid");
  const task = manifest.tasks[helperId];
  const read = path => readFileSync(new URL("../../" + path, import.meta.url), "utf8");
  return { manifest, task, prompt: read(task.prompt), schemaText: read(task.schema) };
}

export function exactTopicKeys(value, keys) {
  if (!value || typeof value !== "object" || Array.isArray(value) || Object.keys(value).length !== keys.length
    || keys.some(key => !Object.hasOwn(value, key))) throw new Error("topic_missing_or_unsupported_fields");
}
export function topicStrings(values, { nonempty = false, unique = true } = {}) {
  if (!Array.isArray(values) || (nonempty && !values.length)
    || values.some(value => typeof value !== "string" || !value.trim())
    || (unique && new Set(values).size !== values.length)) throw new Error("topic_invalid_string_list");
}

export function topicPage(catalog, helperId, query, fields, pageIndex = 0, pageCount = 1) {
  const { task, prompt, schemaText } = topicTask(helperId);
  const binding = compileSkillModelSequenceBinding(task.sequenceBinding, fields);
  const promptTokens = [prompt, schemaText, ...(binding ? [renderSkillModelSequenceBinding(binding)] : [])]
    .reduce((sum, text) => sum + estimateEvidenceTokens(text), estimateEvidenceTokens(query) + 2048);
  const input = { schema: topicSchemas[helperId].replace(/\.v(\d+)$/u, "-input.v$1"), cutMode: "topic_cut",
    sourceSpeechPolicy: "verbatim",
    operation: topicOperations[topicHelpers.indexOf(helperId)], analysisId: catalog.analysisId,
    snapshotId: catalog.snapshotId, pageIndex, pageCount, ...fields,
    contextBudget: xmlContextBudget(task, promptTokens, helperId === "review_topic_manuscript" ? "final" : "initial") };
  finishXmlContextBudget(input);
  return input;
}

export function topicPageFits(input) {
  const budget = input.contextBudget;
  return budget.estimatedInputTokens <= budget.maximumInputTokens && budget.estimatedTotalTokens <= budget.maximumTotalTokens
    && Buffer.byteLength(JSON.stringify(input), "utf8") <= 1024 * 1024;
}
export function requireTopicBudget(input) {
  if (!topicPageFits(input)) throw new Error("topic_context_budget_exceeded_without_truncation");
  return input;
}

export function topicRecallPages(catalog, query, fits = topicPageFits) {
  const make = (entries, index = 0, count = 32) => topicPage(catalog, topicHelpers[0], query, {
    availableUnits: entries.filter(entry => entry.available).map(entry => entry.id), sourceXml: topicXml(entries),
  }, index, count);
  const whole = make(catalog.entries, 0, 1);
  if (fits(whole)) return [whole];
  const groups = [];
  let start = 0;
  while (start < catalog.entries.length) {
    let low = start + 1, high = catalog.entries.length, end = start;
    while (low <= high) {
      const middle = Math.floor((low + high) / 2);
      if (fits(make(catalog.entries.slice(start, middle)))) { end = middle; low = middle + 1; }
      else high = middle - 1;
    }
    if (end === start) throw new Error("topic_unit_exceeds_budget_without_splitting");
    groups.push(catalog.entries.slice(start, end)); start = end;
    if (groups.length > 32) throw new Error("topic_recall_exceeds_32_pages");
  }
  return groups.map((entries, index) => requireTopicBudget(make(entries, index, groups.length)));
}

export function bindTopicEvidence(evidence, input, helperId, query) {
  if (evidence?.schema !== "custom-agent.skill-model-evidence.v3" || evidence.helperId !== helperId
    || evidence.query !== query || JSON.stringify(evidence.input) !== JSON.stringify(input)) {
    throw new Error("topic_evidence_query_helper_or_snapshot_mismatch");
  }
  // Artifact ownership is enforced by Runtime. Also bind same-task evidence to
  // this Skill's current contract, not just a lookalike helper/input payload.
  const { manifest, task, prompt, schemaText } = topicTask(helperId);
  const binding = compileSkillModelSequenceBinding(task.sequenceBinding, input);
  const expectedContract = { version: manifest.version,
    promptHash: createHash("sha256").update(prompt).digest("hex"), schemaHash: digest(JSON.parse(schemaText)),
    queryPolicy: manifest.queryPolicy, querySource: manifest.querySource, ...binding?.contract };
  if (evidence.skillId !== "studio.edit.speaker_cut"
    || (!binding && ["bindingVersion", "bindingContractHash", "expectedSequenceHash"].some(key => Object.hasOwn(evidence.contract ?? {}, key)))
    || Object.entries(expectedContract).some(([key, value]) => evidence.contract?.[key] !== value)) {
    throw new Error("topic_evidence_skill_or_contract_mismatch");
  }
  return evidence.result;
}

export function topicRecallResult(pages, evidences, query) {
  if (evidences.length !== pages.length) throw new Error("topic_recall_requires_every_page");
  const assignments = [];
  pages.forEach((page, index) => {
    const result = bindTopicEvidence(evidences[index], page, topicHelpers[0], query);
    exactTopicKeys(result, ["schema", "recallComplete", "assignments"]);
    if (result.schema !== topicSchemas[topicHelpers[0]] || result.recallComplete !== true
      || !Array.isArray(result.assignments)) throw new Error("topic_recall_invalid_protocol");
    for (const assignment of result.assignments) {
      exactTopicKeys(assignment, ["unitId", "topics"]);
      topicStrings(assignment.topics);
    }
    if (JSON.stringify(result.assignments.map(assignment => assignment.unitId)) !== JSON.stringify(page.availableUnits)) {
      throw new Error("topic_recall_unit_coverage_or_page_ownership_invalid");
    }
    assignments.push(...result.assignments);
  });
  return { assignments, fingerprint: digest(evidences) };
}

export function validateTopicManuscript(result, helperId) {
  const isReview = helperId === topicHelpers[2];
  const complete = helperId === topicHelpers[1] ? "planComplete" : "reviewComplete";
  exactTopicKeys(result, ["schema", complete, "status", "orderIntent", "sections", "missingTopics", "issues"]);
  if (result.schema !== topicSchemas[helperId] || result[complete] !== true
    || !["ready", "incomplete", "blocked"].includes(result.status)
    || !["preserve_source", "follow_requested_structure", "organize_by_topic"].includes(result.orderIntent)
    || !Array.isArray(result.sections)) throw new Error("topic_manuscript_invalid_protocol");
  topicStrings(result.missingTopics); topicStrings(result.issues);
  if (result.status === "ready" && result.missingTopics.length) throw new Error("topic_missing_topics_cannot_be_ready");
  if (result.status === "blocked" && !result.issues.length) throw new Error("topic_blocked_requires_reason");
  const previousUnits = new Set();
  for (const section of result.sections) {
    exactTopicKeys(section, ["title", "paragraphs"]);
    if (typeof section.title !== "string" || !section.title.trim() || !Array.isArray(section.paragraphs) || !section.paragraphs.length) {
      throw new Error("topic_empty_section");
    }
    for (const paragraph of section.paragraphs) {
      exactTopicKeys(paragraph, isReview ? ["unitIds", "speechCheck"] : ["unitIds"]);
      topicStrings(paragraph.unitIds, { nonempty: true });
      if (isReview) validateTopicSpeechCheck(paragraph.speechCheck, previousUnits, result.status);
      for (const id of paragraph.unitIds) previousUnits.add(id);
    }
  }
  if (!result.sections.length && result.status !== "blocked") throw new Error("topic_empty_manuscript");
  return result;
}
