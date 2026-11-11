import assert from "node:assert/strict";
import test from "node:test";
import { readFileSync } from "node:fs";
import Ajv from "ajv";
import { bindReviewInput, boundDecision } from "../lib/xml-request-binding.mjs";
import { digest } from "../lib/xml-source.mjs";

test("request binding verifies the complete page and keeps identical decisions distinct across snapshots", () => {
  const source = { analysisId: "analysis_fixture" }, contract = { helperId: "helper", inputSchema: "input" };
  const page = { input: { schema: "input", analysisId: source.analysisId, snapshotId: "a".repeat(64), pageIndex: 0, pageCount: 1, sourceXml: "正文" } };
  const evidence = { schema: "custom-agent.skill-model-evidence.v3", helperId: "helper", input: structuredClone(page.input), result: { cuts: [] } };
  assert.deepEqual(bindReviewInput(source, page, evidence, contract, 0, 1), page.input);
  assert.throws(() => bindReviewInput(source, page, { ...evidence, helperId: "final-helper" }, contract, 0, 1),
    /expected=helper@page0\/1; received=final-helper@page0\/1/);
  for (const patch of [{ snapshotId: "b".repeat(64) }, { pageIndex: 1 }, { pageCount: 2 }, { sourceXml: "另一个正文" }]) {
    assert.throws(() => bindReviewInput(source, page, { ...evidence, input: { ...evidence.input, ...patch } }, contract, 0, 1), /lineage/);
  }
  assert.notEqual(digest(boundDecision(evidence)), digest(boundDecision({ ...evidence, input: { ...evidence.input, snapshotId: "b".repeat(64) } })));
});

for (const [name, previous] of [
  ["organize-semantic-units", "semantic-unit-plan.v3"], ["review-repetitions", "repetition-plan.v4"],
  ["review-retained-repetitions", "repetition-final-plan.v6"], ["review-fillers-pauses", "xml-edit-plan.v2"],
  ["review-retained-fillers-pauses", "xml-final-plan.v4"],
]) test(name + " rejects old protocol and model-copied identity while accepting decision-only output", () => {
  const schema = JSON.parse(readFileSync(new URL("../../model/" + name + ".schema.json", import.meta.url)));
  const validate = new Ajv({ strict: false }).compile(schema), result = {};
  for (const field of schema.required) result[field] = schema.properties[field].const ?? [];
  assert(validate(result));
  assert(!validate({ ...result, schema: "studio.edit.speaker-cut." + previous }));
  for (const key of ["analysisId", "baseSnapshotId", "snapshotId", "pageIndex", "pageCount"]) {
    assert(!Object.hasOwn(result, key));
    assert(!validate({ ...result, [key]: "model-copied-value" }));
  }
});
