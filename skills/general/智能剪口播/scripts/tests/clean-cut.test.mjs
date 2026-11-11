import assert from "node:assert/strict";
import test from "node:test";
import { readFileSync, readdirSync, existsSync } from "node:fs";
import { createHash } from "node:crypto";
import { relative } from "node:path";
import { fileURLToPath } from "node:url";
import { analysisResult, finalizeResult } from "../lib/cleanup.mjs";
import { runCleanupProcessor, operations as actualOperations } from "../lib/processor.mjs";
import { processorFixture } from "./processor-fixture.mjs";
import { topicHelpers, topicOperations } from "../lib/topic-protocol.mjs";
import { estimateEvidenceTokens } from "../lib/deletion-review-budget.mjs";

const root = new URL("../../", import.meta.url);
const operations = ["prepare_source", "analyze", "prepare_semantic_units", "prepare_deletion_validation", "prepare_retained_review", "finalize"];
const helpers = ["review_deletions", "organize_semantic_units", "review_repetitions", "review_retained_repetitions", "review_fillers_pauses", "review_retained_fillers_pauses"];
const postprocessHelpers = ["plan_red_reference_layers"];
const source = { schema: "custom-agent.media-index.transcript.v1", assetId: "clean", durationMs: 3000,
  segments: [{ text: "完整表达", startMs: 100, endMs: 1200, words: [{ text: "完整表达", startMs: 100, endMs: 1200 }] }] };

test("registered Clean Cut contains independent organization plus unchanged high recall and four reviews", () => {
  const config = JSON.parse(readFileSync(new URL("../../../../packaged-skills.config.json", import.meta.url)));
  const generated = JSON.parse(readFileSync(new URL("../../../../packaged-skills.json", import.meta.url)));
  const configured = config.packagedSkills.find(s => s.skillId === "studio.edit.speaker_cut");
  const packaged = generated.skills.find(s => s.skillId === configured.skillId);
  const description = readFileSync(new URL("SKILL.md", root), "utf8").split("\n").find(line => line.startsWith("description: ")).slice("description: ".length);
  assert.equal(packaged.description, description);
  const manifest=JSON.parse(readFileSync(new URL("skill-runtime.json",root))),models=JSON.parse(readFileSync(new URL("model-tasks.json",root))),tasks=models.tasks;
  for (const item of [configured, packaged, models]) assert.equal(item.version, manifest.version);
  const hash = createHash("sha256");
  function hashDirectory(prefix = "") {
    const entries = readdirSync(new URL(prefix, root), { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name));
    for (const entry of entries) {
      if (entry.name.startsWith(".")) continue;
      const path = prefix + entry.name;
      if (entry.isDirectory()) hashDirectory(path + "/");
      else if (entry.isFile()) {
        const file = new URL(path, root);
        hash.update(relative(fileURLToPath(root), fileURLToPath(file))).update("\0").update(readFileSync(file)).update("\0");
      }
    }
  }
  hashDirectory();
  const checksum = `sha256:${hash.digest("hex")}`;
  assert.equal(packaged.origin.checksum, checksum);
  assert.equal(packaged.origin.packageChecksum, checksum);
  assert.deepEqual(actualOperations,[...operations, ...topicOperations]);assert.deepEqual(Object.keys(tasks),[...helpers, ...topicHelpers, ...postprocessHelpers]);
  assert.deepEqual(manifest.output_types,["text"]);assert.equal(manifest.entrypoint,"scripts/speaker_cut_cli.mjs");
  assert(!generated.skills.some(s=>s.skillId==="speech-cleanup-script"));
  for(const skill of [configured,packaged]) { assert.equal(skill.executionHelper,undefined);assert.equal(skill.modelHelpers,undefined);assert.equal(skill.invocationPolicy,undefined); }
  for(const [id, helper] of Object.entries(tasks)) {
    assert.equal(helper.thinking, "disabled");
    for (const key of ["maxOutputTokens", "maximumContextFraction", "maximumInputContextFraction",
      "maximumOutputContextFraction", "initialOutputPreferenceTokens"]) assert.equal(helper[key],undefined,`${id}.${key}`);
    assert(existsSync(new URL(helper.prompt,root)));assert(existsSync(new URL(helper.schema,root)));
  }
  assert.equal(models.tokenBudgetPolicy,"provider");
  assert.deepEqual(readdirSync(new URL("model/",root)).sort(),Object.values(tasks).flatMap(h=>[h.prompt.slice(6),h.schema.slice(6)]).sort());
});

for (const operation of ["embedded_speech_index", "embedded_speech_candidates", "validate_embedded_speech_selection"]) {
  test(`removed operation is not a compatibility alias: ${operation}`, async () => {
    const {runtime,store}=processorFixture([source],{operation});
    await assert.rejects(()=>runCleanupProcessor(runtime),/Unsupported speaker-cut helper operation/);
    assert(![...store.keys()].some(k=>k.startsWith("output://")));
  });
}

test("analyze accepts full transcripts but cannot consume a selected plan", () => {
  assert.equal(analysisResult([source]).mode, "full_timeline");
  for (const invalid of [{ schema: "studio.edit.speaker-cut.semantic-plan.v1", units: [] },
    { ...source, schema: "custom-agent.segment-recall.prepared-input.v1" }]) {
    assert.throws(() => analysisResult([source, invalid]), /only transcript refs/);
  }
});

function pagedTranscript(utteranceCount, textForIndex) {
  return {
    schema: "custom-agent.media-index.transcript.v1",
    assetId: `paged-${utteranceCount}`,
    durationMs: utteranceCount * 1000,
    segments: Array.from({ length: utteranceCount }, (_, index) => ({
      text: textForIndex(index),
      startMs: index * 1000,
      endMs: index * 1000 + 500,
      words: [{ text: textForIndex(index), startMs: index * 1000, endMs: index * 1000 + 500 }],
    })),
  };
}

function highRecallRequestReserveTokens() {
  const tasks = JSON.parse(readFileSync(new URL("model-tasks.json", root), "utf8"));
  const task = tasks.tasks.review_deletions;
  return [task.prompt, task.schema].reduce((sum, path) => sum + estimateEvidenceTokens(
    readFileSync(new URL(path, root), "utf8")), 2048);
}

test("high recall pages stay within 384 units and the 32K serialized input ceiling", () => {
  const transcript = pagedTranscript(700, index => `第${index}句`);
  const first = analysisResult([transcript]);
  assert(first.pageCount > 1);
  const reserve = highRecallRequestReserveTokens();
  const pages = Array.from({ length: first.pageCount }, (_, page) => analysisResult([transcript], page));
  for (const page of pages) {
    const units = page.assets.reduce((sum, asset) => sum
      + asset.utterances.reduce((wordSum, utterance) => wordSum + utterance[4].length, 0)
      + asset.gaps.length, 0);
    assert(units <= 384);
    assert(reserve + estimateEvidenceTokens(page) <= 32000);
  }
  assert.equal(pages.flatMap(page => page.assets).flatMap(asset => asset.utterances).length, 700);
});

test("high recall token ceiling paginates long text below the unit ceiling", () => {
  const transcript = pagedTranscript(100, index => `第${index}句${"长文本".repeat(80)}`);
  const first = analysisResult([transcript]);
  assert(first.pageCount > 1);
  const reserve = highRecallRequestReserveTokens();
  for (let page = 0; page < first.pageCount; page += 1) {
    assert(reserve + estimateEvidenceTokens(analysisResult([transcript], page)) <= 32000);
  }
});

test("high recall rejects one indivisible ASR utterance beyond the 32K ceiling", () => {
  const transcript = pagedTranscript(1, () => "超长".repeat(12000));
  assert.throws(() => analysisResult([transcript]), /32000-token input ceiling/);
});

test("finalize cannot fall back to semantic or selected-plan output", () => {
  for (const invalid of [{ schema: "custom-agent.segment-recall.prepared-input.v1", units: [] },
    { schema: "custom-agent.skill-model-evidence.v3", helperId: "review_selected_plan_deletions",
      input: { ...analysisResult([source]), mode: "selected_plan" },
      result: { schema: "studio.edit.speaker-cut.review-deletions.v4", reviewMode: "selected_plan", deletions: [] } }]) {
    assert.throws(() => finalizeResult([invalid]), /old schemas|out-of-order/);
  }
});

test("every executable relative import and main-document link resolves", () => {
  const scripts = new URL("../", import.meta.url);
  const files = [new URL("speaker_cut_cli.mjs", scripts), ...readdirSync(new URL("lib/", scripts)).filter(f => f.endsWith(".mjs")).map(f => new URL("lib/" + f, scripts))];
  for (const file of files) {
    const text = readFileSync(file, "utf8");
    for (const match of text.matchAll(/from\s+["'](\.[^"']+)["']/g)) assert(existsSync(new URL(match[1], file)), `${file}: ${match[1]}`);
  }
  for (const path of ["SKILL.md", "references/clean-cut.md", "references/topic-cut.md"]) {
    const file = new URL(path, root), md = readFileSync(file, "utf8");
    for (const match of md.matchAll(/\]\(([^)]+)\)/g)) assert(existsSync(new URL(match[1], file)), `${path}: ${match[1]}`);
  }
});

test("every production module is reachable from the sole Processor entrypoint", () => {
  const entrypoint = new URL("scripts/speaker_cut_cli.mjs", root), visited = new Set();
  function visit(file) {
    if (visited.has(file.href) || !file.href.startsWith(root.href)) return;
    visited.add(file.href);
    const source = readFileSync(file, "utf8");
    for (const match of source.matchAll(/from\s+["'](\.[^"']+)["']/g)) visit(new URL(match[1], file));
  }
  visit(entrypoint);
  for (const file of readdirSync(new URL("scripts/lib/", root)).filter(name => name.endsWith(".mjs"))) {
    assert(visited.has(new URL("scripts/lib/" + file, root).href), `Unreachable production module: ${file}`);
  }
  assert(!existsSync(new URL("../speech-cleanup-script/SKILL.md", root)));
  assert(!existsSync(new URL("../speech-cleanup-script/skill-runtime.json", root)));
  assert(!existsSync(new URL("../speech-cleanup-script/scripts/main.mjs", root)));
});
