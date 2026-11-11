import assert from "node:assert/strict";
import test from "node:test";
import { readFileSync } from "node:fs";
import { topicFixture, model } from "./topic-fixture.mjs";
import { topicPage, topicHelpers, topicRecallPages, topicRecallResult, topicSchemas } from "../lib/topic-protocol.mjs";
import { estimateEvidenceTokens } from "../lib/deletion-review-budget.mjs";
import { compileSkillModelSequenceBinding, renderSkillModelSequenceBinding } from "../../../_lib/skill-model-sequence-binding.mjs";

const manifest = JSON.parse(readFileSync(new URL("../../model-tasks.json", import.meta.url), "utf8"));
const declaration = { inputArray: "availableUnits", outputArray: "assignments", key: "unitId", mode: "exact_order" };
const bindingKeys = ["bindingVersion", "bindingContractHash", "expectedSequenceHash"];

test("topic recall and red pagination opt in; topic preflight counts exactly the shared compact binding text", () => {
  assert.deepEqual(Object.entries(manifest.tasks).filter(([, task]) => Object.hasOwn(task, "sequenceBinding")).map(([helper]) => helper).sort(), [topicHelpers[0], "plan_red_reference_layers"].sort());
  assert.deepEqual(manifest.tasks[topicHelpers[0]].sequenceBinding, declaration);
  const f = topicFixture(), { catalog, page } = f.prepare("prepare_topic_recall");
  for (const helper of topicHelpers) {
    const input = helper === topicHelpers[0] ? page : topicPage(catalog, helper, f.query, { sourceXml: "<transcript/>" });
    const task = manifest.tasks[helper];
    const base = [task.prompt, task.schema].map(file => readFileSync(new URL("../../" + file, import.meta.url), "utf8"))
      .reduce((sum, text) => sum + estimateEvidenceTokens(text), estimateEvidenceTokens(f.query) + 2048);
    const binding = compileSkillModelSequenceBinding(task.sequenceBinding, input);
    const extra = binding ? estimateEvidenceTokens(renderSkillModelSequenceBinding(binding)) : 0;
    assert.equal(input.contextBudget.reservedPromptAndEnvelopeTokens, base + extra);
    assert.equal(Boolean(binding), helper === topicHelpers[0]);
    assert.equal(Object.hasOwn(input, "sequenceBinding"), false);
  }
});

for (const key of bindingKeys) for (const tamper of ["missing", "changed"]) test(`recall consumer rejects ${tamper} ${key}`, () => {
  const f = topicFixture(); f.recall();
  const contract = f.topics.recalls[0].contract;
  if (tamper === "missing") delete contract[key]; else contract[key] = "tampered";
  assert.throws(() => f.prepare("prepare_topic_manuscript"), /topic_evidence_skill_or_contract_mismatch/);
});

test("recall consumer rejects a valid binding for a different declaration or expected sequence", () => {
  for (const changed of [
    compileSkillModelSequenceBinding({ ...declaration, key: "otherId" }, { availableUnits: ["u1", "u2", "u3", "u4", "u5"] }),
    compileSkillModelSequenceBinding(declaration, { availableUnits: ["u5", "u4", "u3", "u2", "u1"] }),
  ]) {
    const f = topicFixture(); f.recall(); Object.assign(f.topics.recalls[0].contract, changed.contract);
    assert.throws(() => f.prepare("prepare_topic_manuscript"), /topic_evidence_skill_or_contract_mismatch/);
  }
});

for (const helper of topicHelpers.slice(1)) for (const key of bindingKeys) test(`${helper} rejects undeclared ${key}`, () => {
  const f = topicFixture(); f.recall(); f.compose(["u1"]);
  if (helper === topicHelpers[2]) f.review(["u1"]);
  const evidence = helper === topicHelpers[1] ? f.topics.plan : f.topics.review;
  assert(bindingKeys.every(field => !Object.hasOwn(evidence.contract, field)));
  evidence.contract[key] = f.topics.recalls[0].contract[key];
  assert.throws(() => f.prepare(helper === topicHelpers[1] ? "prepare_topic_review" : "finalize"), /topic_evidence_skill_or_contract_mismatch/);
});

test("each recall page has its own expected-sequence hash and cannot borrow another page binding", () => {
  const f = topicFixture(), { catalog } = f.prepare("prepare_topic_recall");
  const pages = topicRecallPages(catalog, f.query, input => input.availableUnits.length <= 2);
  const evidence = pages.map(input => model(input, topicHelpers[0], { schema: topicSchemas[topicHelpers[0]], recallComplete: true,
    assignments: input.availableUnits.map(unitId => ({ unitId, topics: [] })) }, f.query));
  assert.equal(new Set(evidence.map(item => item.contract.expectedSequenceHash)).size, pages.length);
  assert.equal(new Set(evidence.map(item => item.contract.bindingContractHash)).size, 1);
  assert.equal(topicRecallResult(pages, evidence, f.query).assignments.length, 5);
  evidence[1].contract.expectedSequenceHash = evidence[0].contract.expectedSequenceHash;
  assert.throws(() => topicRecallResult(pages, evidence, f.query), /topic_evidence_skill_or_contract_mismatch/);
});

for (const change of [
  assignments => assignments.slice(1),
  assignments => [...assignments].reverse(),
  assignments => [assignments[0], ...assignments.slice(0, -1)],
  assignments => [{ ...assignments[0], unitId: "u999" }, ...assignments.slice(1)],
]) test("binding metadata never replaces the final full coverage guard or fills missing judgments", () => {
  const f = topicFixture(); f.recall();
  f.topics.recalls[0].result.assignments = change(f.topics.recalls[0].result.assignments);
  const before = JSON.stringify(f.topics.recalls[0]);
  assert.throws(() => f.prepare("prepare_topic_manuscript"), /topic_recall_unit_coverage_or_page_ownership_invalid/);
  assert.equal(JSON.stringify(f.topics.recalls[0]), before);
});
