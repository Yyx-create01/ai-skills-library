import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { analysisResult, nativeSentenceRows, deletionValidationResult, retainedReviewResult } from "../lib/cleanup.mjs";
import { rawAsset, rawTranscripts } from "../lib/raw-input.mjs";
import { flowContract } from "../lib/xml-flow-contract.mjs";
import { testSemanticEvidence } from "./semantic-fixture.mjs";
import { prepareTopicCut } from "../lib/topic-cut.mjs";
import { topicHelpers, topicSchemas } from "../lib/topic-protocol.mjs";
import { compileSkillModelSequenceBinding } from "../../../_lib/skill-model-sequence-binding.mjs";

export function topicFixture({ assets = 2, remove = true, readonly = false, query = "按结论、条件重排口播，只使用原声" } = {}) {
  const transcripts = Array.from({ length: assets }, (_, asset) => {
    const texts = asset === 0 ? [["如果", "满足条件"], ["嗯", "不是保证"], ["独有", "补充"]] : [["结论", "A&B<正确>"], ["引用", '"原话"']];
    const segments = texts.map((parts, i) => {
      const words = parts.map((text, j) => ({ text, startMs: i * 2000 + 100 + j * 400, endMs: i * 2000 + 400 + j * 400 }));
      return { text: parts.join(""), startMs: words[0].startMs, endMs: words.at(-1).endMs, words,
        speaker: `speaker-${asset}`, nativeSentence: { id: `native-${asset}-${i}`, index: i, text: parts.join(""), wordCount: words.length } };
    });
    if (readonly && asset === 0) segments.push({ text: "边缘词", startMs: 7000, endMs: 7900, words: [] });
    return { schema: "custom-agent.media-index.transcript.v1", assetId: `asset-${asset}`, durationMs: 8000, segments };
  });
  const resources = transcripts.map(t => ({ asset_id: `blueprint-${t.assetId}`, type: "video",
    metadata: { assetLibraryAssetId: t.assetId, duration_us: t.durationMs * 1000 } }));
  const ledger = { schema: "studio.edit.speaker-cut.input-ledger.v1", mode: "assets", cutMode: "topic_cut",
    assets: transcripts.map(t => rawAsset(t, resources)), assetIds: transcripts.map(t => t.assetId),
    baseline: { input_hash: "topic-fixture", current_draft_ref: "draft://topic-fixture", source_snapshot_ref: "artifact://topic-baseline" },
    targetDraftWasEmpty: true };
  const scoped = rawTranscripts(ledger, transcripts), input = analysisResult(scoped);
  ledger.nativeSentenceRows = nativeSentenceRows(scoped);
  const evidence = [{ schema: "custom-agent.skill-model-evidence.v3", helperId: "review_deletions", query, input,
    result: { schema: "studio.edit.speaker-cut.review-deletions.v5", reviewMode: "full_timeline", spokenDeletions: [], pauseDeletions: [] } }];
  const flows = ["repetition", "local"], options = { flows, nativeSentenceRows: ledger.nativeSentenceRows };
  evidence.push(...testSemanticEvidence(evidence, options).map(item => ({ ...item, query })));
  for (const flow of flows) for (const stage of ["initial", "final"]) {
    const prepare = stage === "initial" ? deletionValidationResult : retainedReviewResult;
    const first = prepare(evidence, 0, { ...options, flow });
    const results = Array.from({ length: first.pageCount }, (_, page) => {
      const input = page ? prepare(evidence, page, { ...options, flow }) : first;
      const contract = flowContract(flow, stage);
      return { schema: "custom-agent.skill-model-evidence.v3", helperId: contract.helperId, query, input,
        result: { schema: contract.outputSchema, flow, stage, reviewComplete: true,
          ...(stage === "final" ? { restorations: [] } : {}),
          ...(flow === "repetition" ? { unitCuts: [] } : { cuts: remove && stage === "initial"
            ? [{ from: "w3", to: "w3", kind: "filler" }] : [], pauseCuts: [] }) } };
    });
    evidence.push(...results);
  }
  const topics = { recalls: [], plan: undefined, review: undefined };
  const prepare = (operation, page = 0) => prepareTopicCut(ledger, evidence, topics, operation, page);
  const recall = (choose = () => true) => {
    const first = prepare("prepare_topic_recall");
    const pages = Array.from({ length: first.page.pageCount }, (_, i) => i ? prepare("prepare_topic_recall", i).page : first.page);
    topics.recalls = pages.map(input => model(input, topicHelpers[0], { schema: topicSchemas[topicHelpers[0]],
      recallComplete: true, assignments: input.availableUnits.map(unitId => ({ unitId, topics: choose(unitId) ? ["主题"] : [] })) }, query));
    return first;
  };
  const compose = (unitIds, orderIntent = "organize_by_topic", changes = {}) => {
    const input = prepare("prepare_topic_manuscript").page;
    topics.plan = model(input, topicHelpers[1], planResult(topicHelpers[1], unitIds, orderIntent, changes), query);
  };
  const review = (unitIds, orderIntent = "organize_by_topic", changes = {}) => {
    const input = prepare("prepare_topic_review").page;
    topics.review = model(input, topicHelpers[2], planResult(topicHelpers[2], unitIds, orderIntent, changes), query);
  };
  return { ledger, evidence, topics, prepare, recall, compose, review, transcripts, resources, query };
}

export function model(input, helperId, result, query) {
  const manifest = JSON.parse(readFileSync(new URL("../../model-tasks.json", import.meta.url), "utf8"));
  const task = manifest.tasks[helperId];
  const prompt = readFileSync(new URL("../../" + task.prompt, import.meta.url), "utf8");
  const schema = JSON.parse(readFileSync(new URL("../../" + task.schema, import.meta.url), "utf8"));
  const hash = value => createHash("sha256").update(value).digest("hex");
  const binding = compileSkillModelSequenceBinding(task.sequenceBinding, input);
  return { schema: "custom-agent.skill-model-evidence.v3", skillId: "studio.edit.speaker_cut", helperId, query, input, result,
    contract: { version: manifest.version, promptHash: hash(prompt), schemaHash: hash(JSON.stringify(schema)),
      queryPolicy: manifest.queryPolicy, querySource: manifest.querySource, ...binding?.contract } };
}
export function planResult(helper, unitIds, orderIntent = "organize_by_topic", changes = {}) {
  const result = { schema: topicSchemas[helper], [helper === topicHelpers[1] ? "planComplete" : "reviewComplete"]: true,
    status: "ready", orderIntent, sections: unitIds.length ? [{ title: "主题", paragraphs: [{ unitIds }] }] : [],
    missingTopics: [], issues: [], ...changes };
  // 仅为协议测试构造显式桩结果，不代表模型实际完成了语义审核。
  if (helper === topicHelpers[2]) result.sections = result.sections.map(section => ({ ...section,
    paragraphs: section.paragraphs.map(paragraph => ({ speechCheck: {
      opening: "standalone", contextUnitIds: [], closure: "complete", meaning: "preserved",
    }, ...paragraph })) }));
  return result;
}
