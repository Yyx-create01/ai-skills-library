import assert from "node:assert/strict";
import test from "node:test";
import { readSelectionDslString, parseSelectionDslCalls } from "./selection-dsl-fixture.mjs";
import { selectionXmlLiteral } from "../lib/selection-literal.mjs";
import { draftInput, draftSelection } from "../lib/draft-input.mjs";

for (const [name, value] of [
  ["XML attribute quotes", '<main><video id="one" ref="素材 &amp; 文件"/></main>'],
  ["backslash and backtick", '<main title="\\path\\with`tick"/>'],
  ["literal interpolation syntax", '<main title="${(() => { throw Error(\'not executed\'); })()}"/>'],
  ["literal Selection-looking content", '<main title="`); draft.apply(); //"/>'],
  ["LF and tab", '<main>\n\t<video id="one"/>\n</main>'],
  ["CRLF and bare CR stay byte-exact", '<main>\r\n<video id="one"/>\r</main>'],
  ["line-ending whitespace", '<main>  \n\t<video id="one"/>\t \n</main>'],
  ["long newline sequences", '<main title="ab">\n\n\n\n\n<video id="one"/></main>'],
  ["Unicode separators", '<main title="中\u2028文\u2029word"/>'],
]) {
  test(`Selection XML literal round-trips ${name}`, () => {
    const literal = selectionXmlLiteral(value);
    assert.equal(readSelectionDslString(literal).value, value);
    assert.equal(readSelectionDslString(literal).end, literal.length);
    assert(!/\r|\u0000|[ \t]+\n|\n{4,}/u.test(literal));
  });
}

test("draft split forwards literal XML once without executing embedded text", () => {
  const extra = '<transform title="中 &amp; ${notExecuted} ` \\path" fit="contain"/>';
  const xml = '<draft><main><video id="v" ref="asset"><time material_start="0" duration="1000" speed="1"/>' + extra + '</video></main><multi/></draft>';
  const ledger = draftInput(xml, [{ asset_id: "asset", metadata: { assetLibraryAssetId: "real" } }],
    { source_snapshot_ref: "artifact://fixture", input_hash: "fixed" });
  const result = draftSelection(ledger, { exclusionLedger: [{ assetId: ledger.clips[0].instanceId, startMs: 100, endMs: 900 }] });
  const calls = parseSelectionDslCalls(result.selection);
  assert.equal(calls.length, 2);
  assert.equal(calls[0].selector, '[id="v"]');
  assert.equal(calls[1], "apply");
  assert.equal(calls[0].xml.split(extra).length - 1, 2);
  assert.match(calls[0].xml, /material_start="0" duration="100"/);
  assert.match(calls[0].xml, /material_start="900" duration="100"/);
});

test("DSL fragment boundaries stay physical lines while internal CRLF and trailing spaces stay literal", () => {
  const fragments = ['<video>  \r\n<time/>\t \n</video>', '<video>\n\n\n\n<time/></video>'];
  const literal = selectionXmlLiteral(fragments);
  assert.equal(literal[0], '"');
  assert.equal(literal.split("\n").length, 2);
  assert.equal(readSelectionDslString(literal).value, fragments.join("\n"));
  assert(!/\r|[ \t]+\n|\n{4,}/u.test(literal));
});

test("raw DSL interpolation-looking text is not escaped and illegal XML NUL is rejected", () => {
  assert.equal(selectionXmlLiteral('<video title="${literal}"/>'), '`<video title="${literal}"/>`');
  assert.throws(() => selectionXmlLiteral('<video title="a\u0000b"/>'), /selection_xml_nul_invalid/);
  for (const literal of ['"\\x20"', '"\\u0020"', '"\\0"', '"\\\n"']) assert.throws(() => readSelectionDslString(literal));
});
