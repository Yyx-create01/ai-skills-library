import assert from "node:assert/strict";
import test from "node:test";
import { xmlContextBudget, finishXmlContextBudget } from "../lib/xml-context-budget.mjs";
import { fitsXmlPage } from "../lib/xml-review-pages.mjs";

const task = { maxOutputTokens: 65536, maximumInputContextFraction: 0.3, maximumOutputContextFraction: 1 };
function input(options = task, text = "word") {
  const input = { sourceXml: text, contextBudget: xmlContextBudget(options, 1000) };
  finishXmlContextBudget(input); return input;
}
test("64K output fits independently of the 30% input ceiling", () => {
  const i = input(), b = i.contextBudget;
  assert.equal(b.maximumInputTokens, 76800); assert.equal(b.maximumTotalTokens, 256000);
  assert.equal(b.reservedOutputTokens, 65536); assert.equal(b.reservedFormatRepairTokens, 0);
  assert.equal(b.estimatedTotalTokens, b.estimatedInputTokens + 65536);
  assert(fitsXmlPage({ input: i }));
});
test("oversized input is not hidden by a small requested output", () => {
  assert(!fitsXmlPage({ input: input({ ...task, maxOutputTokens: 100 }, "中".repeat(60000)) }));
});
test("output 100% is bounded by remaining combined window", () => {
  const i = input({ ...task, maxOutputTokens: 400000 }), b = i.contextBudget;
  assert.equal(b.reservedOutputTokens + b.estimatedInputTokens, 256000);
  assert(fitsXmlPage({ input: i }));
});
test("legacy 25% policy and its repair reserve remain unchanged", () => {
  const i = input({ maxOutputTokens: 16384, maximumContextFraction: 0.25 }), b = i.contextBudget;
  assert.equal(b.maximumTotalTokens, 64000); assert.equal(b.reservedFormatRepairTokens, 16384);
  assert.equal(b.estimatedTotalTokens, b.estimatedEvidenceTokens + 1000 + 32768);
  assert(!Object.hasOwn(b, "mode")); assert(fitsXmlPage({ input: i }));
});
test("invalid and mixed budget policies fail rather than silently changing units", () => {
  for (const bad of [{ ...task, maximumContextFraction: 0.25 }, { maxOutputTokens: 65536, maximumInputContextFraction: 0.3 },
    { ...task, maximumOutputContextFraction: 2 }, { maxOutputTokens: 65536 }]) assert.throws(() => xmlContextBudget(bad, 1000));
});

test("null uses only the remaining planning window and reserves no second output", () => {
  const i = input({ maxOutputTokens: null, maximumInputContextFraction: 0.25, maximumOutputContextFraction: 1 }), b = i.contextBudget;
  assert.equal(b.outputLimitPolicy, "remaining-context"); assert.equal(b.requestedOutputTokens, null);
  assert.equal(b.maximumInputTokens, 64000); assert.equal(b.reservedFormatRepairTokens, 0);
  assert.equal(b.reservedOutputTokens + b.estimatedInputTokens, 256000);
  assert(fitsXmlPage({ input: i }));
});

test("provider output policy does not remove the input boundary", () => {
  const options = { maxOutputTokens: null, maximumInputContextFraction: 0.25, maximumOutputContextFraction: 1 };
  assert(!fitsXmlPage({ input: input(options, "中".repeat(60000)) }));
  for (const bad of [{ maxOutputTokens: null }, { maxOutputTokens: null, maximumContextFraction: 0.25 },
    { ...options, maximumOutputContextFraction: 0.5 }]) assert.throws(() => xmlContextBudget(bad, 1000));
});

test("initial JSON density preference is independent from thinking and answer capacity", () => {
  const i = input({ maxOutputTokens: null, maximumInputContextFraction: 0.25,
    maximumOutputContextFraction: 1, initialOutputPreferenceTokens: 16384 });
  assert.equal(i.contextBudget.initialOutputPreferenceTokens, 16384);
  assert(i.contextBudget.reservedOutputTokens > 16384);
  for (const value of [0, -1, 1.5, null]) assert.throws(() => xmlContextBudget({ ...task, initialOutputPreferenceTokens: value }, 1000));
});

test("SKILL page profiles use explicit initial and final input ceilings without model request token fields", () => {
  for (const [profile, pageBudget] of [
    ["initial", { maxOutputTokens: 12288, maximumInputContextFraction: 0.125, maximumOutputContextFraction: 1 }],
    ["repetition-initial", { maxOutputTokens: 12288, maximumInputContextFraction: 0.125,
      maximumOutputContextFraction: 1, initialOutputPreferenceTokens: 12288 }],
    ["final", { maxOutputTokens: 12288, maximumInputContextFraction: 0.25, maximumOutputContextFraction: 1 }],
    ["local-initial", { maxOutputTokens: 12288, maximumInputContextFraction: 0.125, maximumOutputContextFraction: 1 }],
  ]) assert.deepEqual(xmlContextBudget({}, 1000, profile), xmlContextBudget(pageBudget, 1000));
  assert.throws(() => xmlContextBudget({}, 1000, "unknown"), /page profile/);
});
