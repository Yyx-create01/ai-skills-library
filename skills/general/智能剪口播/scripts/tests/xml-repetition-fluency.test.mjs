import assert from "node:assert/strict";
import test from "node:test";
import { createXmlSource, retainedPauses } from "./semantic-fixture.mjs";
import { renderRepetitionXml } from "../lib/xml-repetition.mjs";

function fixture(speed = 1) {
  const words = ["我", "我", "完成"].map((text, i) => ({ text, unitId: "raw" + i, startMs: 300 + i * 800, endMs: 500 + i * 800 }));
  return createXmlSource({ analysisId: "fluency_fixture", assets: [{ assetId: "a", ranges: [{ startMs: 0, endMs: 2400 }],
    playback: { speed, order: 0 }, utterances: [{ text: "我我完成", startMs: 300, endMs: 2100, words,
      nativeSentence: { id: "native", index: 0, text: "我我完成", startMs: 300, endMs: 2100, wordCount: 3 } }] }] });
}
const attributes = xml => Object.fromEntries([...xml.matchAll(/(\w*pause\w*)="(\d+)"/g)].map(m => [m[1], Number(m[2])]));

test("continuous repetition text keeps stutters and separates internal pauses from boundary waiting", () => {
  const source = fixture(), xml = renderRepetitionXml(source, { first: 0, last: 0 });
  assert(xml.includes('>我我完成</unit>'));
  assert(!/<pause\b|<word\b|<short_fragment\b/.test(xml));
  assert.deepEqual(attributes(xml), { internal_pause_count: 2, internal_pause_total_ms: 1200, internal_pause_max_ms: 600,
    leading_pause_ms: 300, trailing_pause_ms: 300 });
});

test("preview merges only actual surviving silence and never includes deleted speech duration", () => {
  const source = fixture(), exclusions = [{ assetId: "a", startMs: 1100, endMs: 1300 }];
  const xml = renderRepetitionXml(source, { first: 0, last: 0 }, { exclusions, preview: true, pauses: retainedPauses(source, exclusions) });
  assert(xml.includes('>我<splice/>完成</unit>'));
  assert.deepEqual(attributes(xml), { internal_pause_count: 1, internal_pause_total_ms: 1200, internal_pause_max_ms: 1200,
    leading_pause_ms: 300, trailing_pause_ms: 300 });
});

test("speed affects playback statistics, not continuous words or source deletion addresses", () => {
  const source = fixture(2), xml = renderRepetitionXml(source, { first: 0, last: 0 }, { pauses: retainedPauses(source, []) });
  assert.deepEqual(attributes(xml), { internal_pause_count: 2, internal_pause_total_ms: 600, internal_pause_max_ms: 300 });
  assert(xml.includes('>我我完成</unit>'));
  assert.equal(source.words[1].startMs, 1100);
});
