import assert from "node:assert/strict";
import test from "node:test";
import { freezeTranscriptEvidence, requireTranscriptEvidence } from "../lib/processor-input-binding.mjs";
import { runCleanupProcessor } from "../lib/processor.mjs";
import { processorFixture } from "./processor-fixture.mjs";
import { topicFixture } from "./topic-fixture.mjs";

test("draft or legacy ledger acquires evidence once; missing ASR origins stay explicit null rows", () => {
  const f = topicFixture();
  const ledger = { schema: "studio.edit.speaker-cut.input-ledger.v1", mode: "draft" };
  const transcripts = structuredClone(f.transcripts);
  for (const t of transcripts) for (const s of t.segments) delete s.nativeSentence;
  const frozen = freezeTranscriptEvidence(ledger, transcripts);
  assert.equal(freezeTranscriptEvidence(frozen, transcripts), frozen);
  assert(frozen.nativeSentenceRows.length > 0);
  assert(frozen.nativeSentenceRows.every(row => row.nativeSentence === null));
  assert.throws(() => requireTranscriptEvidence(ledger), /source_ledger_not_analyzed/);
  requireTranscriptEvidence(frozen);
  assert(!Object.hasOwn(ledger, "nativeSentenceRows"));
  const changed = structuredClone(transcripts); changed[0].segments[0].words[0].endMs -= 1;
  assert.throws(() => freezeTranscriptEvidence(frozen, changed), /source_transcript_evidence_changed/);
});

test("old unhydrated ledger cannot start semantic review even when high recall inputs are valid", async () => {
  const f = topicFixture(); const ledger = { ...f.ledger }; delete ledger.nativeSentenceRows;
  const p = processorFixture([f.evidence[0]], { operation: "prepare_semantic_units", flows: ["repetition", "local"], page: 0 }, ledger);
  await assert.rejects(() => runCleanupProcessor(p.runtime), /source_ledger_not_analyzed/);
  assert(![...p.store.keys()].some(key => key.startsWith("output://")));
});

test("topic recall in rNNN names the invalid slot without silently removing it or writing artifacts", async () => {
  const f = topicFixture(); f.recall();
  const p = processorFixture([...f.evidence, f.topics.recalls[0]], { operation: "prepare_topic_manuscript", page: 0 }, f.ledger);
  const key = `r${String(f.evidence.length).padStart(3, "0")}`;
  await assert.rejects(() => runCleanupProcessor(p.runtime), error => error.message.includes(key)
    && error.message.includes("processor_topic_evidence_in_cleanup_slot"));
  assert.equal(p.store.get(p.runtime.execution.input_refs[key]), f.topics.recalls[0]);
  assert(![...p.store.keys()].some(ref => ref.startsWith("output://")));
});

for (const key of ["t000", "topic_plan", "topic_review"]) test(`wrong helper in ${key} is rejected before page reconstruction`, async () => {
  const f = topicFixture(); const p = processorFixture(f.evidence, { operation: "finalize" }, f.ledger);
  p.runtime.execution.input_refs[key] = "input://wrong";
  p.store.set("input://wrong", f.evidence[0]);
  await assert.rejects(() => runCleanupProcessor(p.runtime), error => error.message.includes(`processor_topic_slot_helper_mismatch: ${key}`));
  assert(![...p.store.keys()].some(ref => ref.startsWith("output://")));
});
