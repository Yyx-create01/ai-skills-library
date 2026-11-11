import assert from "node:assert/strict";
import test from "node:test";
import { orderXmlEvidence } from "../lib/xml-evidence-order.mjs";

const e = (helperId, pageIndex) => ({ helperId, input: { pageIndex }, result: { opaque: "unchanged" } });
test("transport ordering preserves identities and records every move", () => {
  const high0=e("review_deletions",0), high1=e("review_deletions",1);
  const initial=e("review_repetitions",0), final=e("review_retained_repetitions",0);
  const values=[final, high1, initial, high0], before=JSON.stringify(values);
  const out=orderXmlEvidence(values);
  assert.deepEqual(out.values,[high0,high1,initial,final]);
  assert.equal(out.values[0],high0);
  assert.equal(JSON.stringify(values),before);
  assert.deepEqual(out.reordered.map(r=>[r.from,r.to]),[["r003","r000"],["r000","r003"]]);
});
test("duplicates remain for the existing completeness validator; no missing page is invented", () => {
  const first=e("review_deletions",0), second=e("review_deletions",0);
  assert.deepEqual(orderXmlEvidence([first,second]).values,[first,second]);
  assert.deepEqual(orderXmlEvidence([e("review_fillers_pauses",4)]).values.map(e=>e.input.pageIndex),[4]);
});
test("unknown helper and malformed page are not guessed", () => {
  for(const x of [e("old_helper",0),e("review_deletions",-1),e("review_deletions","0"),{}]) {
    assert.throws(()=>orderXmlEvidence([x]),/helper or page/);
  }
});
