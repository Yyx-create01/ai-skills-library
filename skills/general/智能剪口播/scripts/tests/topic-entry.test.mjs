import assert from "node:assert/strict";
import test from "node:test";
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, readdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";
import { topicFixture } from "./topic-fixture.mjs";

function cliFixture(f) {
  const root = mkdtempSync(join(tmpdir(), "topic-processor-entry-")), input = join(root, "input"); mkdirSync(input);
  const save = (name, value) => { writeFileSync(join(input, name), JSON.stringify(value)); return `input://${name}`; };
  const refs = { ledger: save("ledger.json", f.ledger), source_snapshot: "input://snapshot.json" };
  f.evidence.forEach((value, i) => { const key = `r${String(i).padStart(3, "0")}`; refs[key] = save(`${key}.json`, value); });
  f.topics.recalls.forEach((value, i) => { const key = `t${String(i).padStart(3, "0")}`; refs[key] = save(`${key}.json`, value); });
  if (f.topics.plan) refs.topic_plan = save("composition.json", f.topics.plan);
  if (f.topics.review) refs.topic_review = save("review.json", f.topics.review);
  const snapshot = save("snapshot.json", { draft: f.ledger.baseline });
  return { refs, cleanup: () => rmSync(root, { recursive: true, force: true }),
    read: name => readFileSync(join(root, "output", name), "utf8"),
    files: () => readdirSync(join(root, "output")),
    invoke(operation = "finalize") {
      save("execution.json", { schema: "custom-agent.processor-script-execution.v2", snapshot_ref: snapshot,
        input_refs: refs, arguments: { operation } });
      const process = spawnSync(globalThis.process.env.CUSTOM_AGENT_BUN_BIN || "bun", ["--no-install",
        fileURLToPath(new URL("../speaker_cut_cli.mjs", import.meta.url)), join(input, "execution.json")], { cwd: root, encoding: "utf8" });
      assert.equal(process.status, 0, process.stderr);
      return JSON.parse(readFileSync(join(root, "output/result.json"), "utf8"));
    } };
}

test("real Processor SDK serializes topic artifacts and one Selection; incomplete evidence stays blocked", () => {
  const f = topicFixture(); f.recall(); f.compose(["u4", "u1", "u2"]); f.review(["u4", "u1", "u2"]);
  const cli = cliFixture(f);
  try {
    const result = cli.invoke(); assert.equal(result.status, "ready");
    assert(result.outputs.every(output => output.type === "text"));
    assert.deepEqual(result.outputs.map(output => output.output_id), ["final_plan", "deletion_report", "cut_draft_state", "manuscript", "manuscript_text", "source_map"]);
    const selection = JSON.parse(cli.read("cut_draft_state.json")).selectionExpression;
    assert.equal((selection.match(/draft\.apply\(\)/g) ?? []).length, 1);
    const manuscript = JSON.parse(cli.read("manuscript.json"));
    assert.deepEqual(manuscript.sourceMap.map(entry => entry.unitId), ["u4", "u1", "u2"]);
    delete cli.refs.topic_review;
    const failure = cli.invoke(); assert.equal(failure.status, "blocked");
    assert.equal(failure.retryable, false); assert(!failure.outputs?.length);
    assert.equal(failure.summary, undefined);
  } finally { cli.cleanup(); }
});

for (const stage of ["composition", "review"]) for (const unitIds of [[], ["u1"]]) test(`real CLI preserves ${stage} blocked summary with ${unitIds.length} selected units and no artifacts`, () => {
  const f = topicFixture({ readonly: true }); f.recall();
  const blocked = { status: "blocked", missingTopics: ["完整操作步骤"], issues: ["必要前提缺失，现有原声无法连贯拼接"] };
  if (stage === "composition") f.compose(unitIds, "organize_by_topic", blocked);
  else { f.compose(["u1"]); f.review(unitIds, "organize_by_topic", blocked); }
  const cli = cliFixture(f);
  try {
    const failure = cli.invoke(stage === "composition" ? "prepare_topic_review" : "finalize");
    assert.equal(failure.status, "blocked"); assert.equal(failure.retryable, false);
    assert.match(failure.reason, new RegExp(`^topic_${stage}_blocked:`));
    assert.deepEqual(failure.summary, { cutMode: "topic_cut", blockedStage: stage, topicStatus: "blocked",
      missingTopics: blocked.missingTopics, topicIssues: blocked.issues, unavailableSourceCount: 1, actualDraftApplied: false });
    assert.equal(failure.outputs, undefined);
    assert.deepEqual(cli.files(), ["result.json"]);
  } finally { cli.cleanup(); }
});

test("real CLI does not turn a schema error into a semantic blocked summary", () => {
  const f = topicFixture({ readonly: true }); f.recall(); f.compose(["u1"]);
  f.topics.plan.result.schema = "invalid-topic-schema";
  const cli = cliFixture(f);
  try {
    const failure = cli.invoke("prepare_topic_review");
    assert.equal(failure.status, "blocked"); assert.equal(failure.retryable, false);
    assert.match(failure.reason, /topic_manuscript_invalid_protocol/);
    assert.equal(failure.summary, undefined); assert.equal(failure.outputs, undefined);
    assert.deepEqual(cli.files(), ["result.json"]);
  } finally { cli.cleanup(); }
});
