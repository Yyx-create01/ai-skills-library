import assert from "node:assert/strict";
import test from "node:test";
import { parseSelectionDslCalls } from "./selection-dsl-fixture.mjs";
import { selectionReadMetadata, selectionReadHardMaxChars } from "../lib/selection-read-windows.mjs";
import { subtractIntervals } from "../lib/xml-source.mjs";
import { rawSelectionFixture, draftSelectionFixture } from "./selection-read-fixture.mjs";

function reassemble(selection, summary) {
  const lines = selection.split("\n"), windows = summary.selectionReadWindows;
  let nextOffset = 1;
  const pieces = windows.map(({ offset, limit, expectedChars }) => {
    assert.equal(offset, nextOffset);
    assert(limit > 0);
    nextOffset += limit;
    const text = lines.slice(offset - 1, offset - 1 + limit).join("\n");
    assert.equal(text.length, expectedChars);
    assert(expectedChars <= selectionReadHardMaxChars);
    return text;
  });
  assert.equal(nextOffset, lines.length + 1);
  assert.equal(summary.selectionLineCount, lines.length);
  assert.equal(summary.selectionTextChars, selection.length);
  assert.equal(pieces.join("\n"), selection);
  return pieces.join("\n");
}

test("173 raw retained clips use complete line windows and the exact compiled time ranges", async () => {
  const { selection, summary, plan } = await rawSelectionFixture();
  assert(selection.length > 20000);
  assert(summary.selectionReadWindows.length > 1);
  const calls = parseSelectionDslCalls(reassemble(selection, summary));
  assert.equal(calls.length, 2);
  assert.equal(calls[0].selector, "draft");
  assert.equal(calls[1], "apply");
  const videos = calls[0].xml.split("\n").filter(line => line.startsWith("<video "));
  assert.equal(videos.length, 173);
  const runs = plan.retainedRunPages.flatMap(page => page.runs);
  assert.equal(runs.length, 173);
  assert.deepEqual(videos.map(xml => [...xml.matchAll(/material_start="([\d.]+)" duration="([\d.]+)"/gu)]
    .map(match => [Number(match[1]), Number(match[2])])[0]), runs.map(run => [run.startMs, run.durationMs]));
  assert.equal(calls[0].xml.replaceAll("\n", ""), `<main>${videos.join("")}</main><multi></multi>`);
  assert(videos.every(xml => xml.includes("${notExecuted}_`_\\")));
  assert.equal(summary.actualDraftApplied, false);
});

test("draft replacement fragments normalize to 1x and retain IDs, attributes and untouched clips across windows", () => {
  const { selection, summary, ledger, extra, count, report } = draftSelectionFixture();
  assert(selection.length > 20000);
  const calls = parseSelectionDslCalls(reassemble(selection, summary));
  assert.equal(calls.length, 3);
  assert.equal(calls[0].selector, '[id="long"]');
  assert.deepEqual(calls[1], { selector: '[id="remove"]', remove: true });
  assert.equal(calls[2], "apply");
  assert(!selection.includes("untouched") && !selection.includes("photo"));
  const videos = calls[0].xml.split("\n");
  assert.equal(videos.length, count);
  const clip = ledger.clips[0];
  const cuts = report.filter(row => row.clip_id === clip.id);
  const parts = subtractIntervals({ assetId: clip.realAssetId, startMs: clip.startMs, endMs: clip.endMs }, cuts);
  const expected = parts.map((part, index) => `<video id="${index ? `long_cut_${index}` : "long"}" ref="asset"><time material_start="${part.startMs}" duration="${part.endMs - part.startMs}" speed="1"/>${extra}</video>`);
  assert.deepEqual(videos, expected);
  assert.equal(calls[0].xml.replaceAll("\n", ""), expected.join(""));
});

test("window boundaries use UTF-16 characters, include intra-window newlines and retain every line", () => {
  for (const selection of ["a", "a".repeat(12000), "a".repeat(11998) + "\nb", "a".repeat(11999) + "\nb",
    "😀".repeat(6000) + "\n汉字", "a\n\n\nb", "α\nβ\nγ", "a".repeat(12000) + "\nb".repeat(10000),
    "a".repeat(13000), "a".repeat(20000), "😀".repeat(10000), "a".repeat(12000) + "\n\n" + "b".repeat(12000),
    "a".repeat(20000) + "\n\n" + "end", "a".repeat(20000) + "\n\n" + "b".repeat(20000)]) {
    reassemble(selection, selectionReadMetadata(selection));
  }
  assert.equal(selectionReadMetadata("a".repeat(11998) + "\nb").selectionReadWindows.length, 1);
  assert.equal(selectionReadMetadata("a".repeat(11999) + "\nb").selectionReadWindows.length, 2);
});

test("unsafe long lines and Read normalization changes fail instead of publishing partial instructions", () => {
  for (const selection of ["a".repeat(20001), "😀".repeat(10001), "short\n" + "x".repeat(20001)]) {
    assert.throws(() => selectionReadMetadata(selection), /selection_read_line_too_long/);
  }
  for (const selection of [" trailing\n", "a\r\nb", "a\rb", "a\u0000b", "a \nb", "a\t\nb", "a\n\n\n\nb"]) {
    assert.throws(() => selectionReadMetadata(selection), /selection_read_normalization_would_change_text/);
  }
  for (const selection of [undefined, null, 123, ""]) assert.throws(() => selectionReadMetadata(selection), /selection_read_text_required/);
});
