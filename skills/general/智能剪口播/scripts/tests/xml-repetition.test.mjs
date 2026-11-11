import { restoreAll, recoveryIds } from "./recovery-fixture.mjs";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import Ajv from "ajv";
import { createXmlSource, renderSourceXml, subtractIntervals } from "./semantic-fixture.mjs";
import { buildXmlPages } from "../lib/xml-review-pages.mjs";
import { compileXmlPlans } from "../lib/xml-edit-plan.mjs";
import { flowContract } from "../lib/xml-flow-contract.mjs";
import { renderRepetitionXml } from "../lib/xml-repetition.mjs";
import { nativeSentences } from "../lib/xml-native-sentences.mjs";
import { semanticUnits, semanticCoverage } from "../lib/xml-semantic-catalog.mjs";

function fixture(texts = [["我","我","觉得","可以"],["我","觉得","可以"],["独有","补充"]], adjust = () => {}) {
  let time = 300, serial = 0;
  const utterances = texts.map((tokens, index) => {
    const startMs = time;
    const words = tokens.map(text => { const startMs = time; time += 180; return {text,unitId:"u"+(++serial),startMs,endMs:time}; });
    const endMs = time; time += 500;
    return { text:tokens.join(""),startMs,endMs,words,
      nativeSentence:{id:"native-"+index,index,text:tokens.join(""),startMs,endMs,wordCount:tokens.length} };
  });
  const analysis={analysisId:"native_repetition_fixture",assets:[{assetId:"a",ranges:[{startMs:0,endMs:time}],utterances}]};
  adjust(analysis);
  const source=createXmlSource(analysis),basis={flow:"repetition",flows:["repetition"],exclusions:[],snapshotId:source.snapshotId};
  const pages=buildXmlPages(source,{basis});
  const compile=cuts=>compileXmlPlans(source,pages,pages.map(p=>evidence(p.input,cuts??[])));
  return {analysis,source,basis,pages,compile};
}
function evidence(input, unitCuts = [], restorations = []) {
  const {flow,stage,analysisId,baseSnapshotId,snapshotId,pageIndex,pageCount}=input;
  const contract=flowContract(flow,stage);
  return {schema:"custom-agent.skill-model-evidence.v3",helperId:contract.helperId,input,result:{
    schema:contract.outputSchema,flow,stage,reviewComplete:true,unitCuts,...(stage==="final"?{restorations}:{})}};
}
const cut=(from,to=from)=>({from,to,kind:"retake"});
const ranges=entries=>entries.map(e=>[e.startMs,e.endMs]);
function initial(f,cuts) {return {evidences:[evidence(f.pages[0].input,cuts)],compiled:f.compile(cuts)};}
const decode=value=>value.replace(/&(amp|lt|gt|quot|#13);/g,(_,name)=>({amp:"&",lt:"<",gt:">",quot:'"',"#13":"\r"})[name]);

test("sentence-only XML preserves original Chinese/English/Unicode without word or pause addresses",()=>{
  const f=fixture([["A&B<","w1/>","\r\n🙂"],["Hi ","there"]]);
  const xml=renderRepetitionXml(f.source,f.pages[0]);
  assert(!/<word\b|<short_fragment\b|<pause[^>]*\bid=/.test(xml));
  assert(xml.includes('<unit id="u1" ')); assert(xml.includes('A&amp;B&lt;w1/&gt;&#13;\n🙂'));
  assert(xml.includes('leading_pause_ms="300"'));
  assert(!xml.includes('<pause '));
  assert.equal(decode(xml.replace(/<\/unit>\n/g,"</unit>").replace(/<[^>]*>/g,"")),"A&B<w1/>\r\n🙂Hi there");
  assert(renderSourceXml(f.source,f.pages[0]).includes('<word id="w1"/>'));
});
test("a model-selected merged unit remains atomic across legacy splits and punctuation",()=>{
  const f=fixture([["第一句。"],["仍是同一个原生句段"]],a=>{
    const rows=a.assets[0].utterances,native={...rows[0].nativeSentence,text:rows.map(r=>r.text).join(""),endMs:rows[1].endMs,wordCount:2};
    for(const row of rows)row.nativeSentence=native;
  });
  assert.equal(nativeSentences(f.source).length,1);
  assert.equal((f.pages[0].input.sourceXml.match(/<unit /g)??[]).length,1);
  assert.deepEqual(ranges(f.compile([cut("u1")]).entries.filter(e=>!e.automaticRule)),[[300,1160]]);
  assert.throws(()=>buildXmlPages(f.source,{basis:f.basis,fits:p=>p.first===p.last}),/dependency group/);
});
test("distinct model-selected units remain distinct without punctuation or long pauses",()=>{
  const f=fixture([["前半句"],["后半句"]]);
  assert.equal(nativeSentences(f.source).length,2);
  assert.deepEqual(f.pages[0].input.editableUnits,["u1","u2"]);
});
test("private word IDs and local XML remain unchanged when native grouping changes",()=>{
  const a=fixture(),b=fixture(undefined,x=>{x.assets[0].utterances[1].nativeSentence=x.assets[0].utterances[0].nativeSentence;});
  assert.deepEqual(a.source.words,b.source.words);
  assert.equal(renderSourceXml(a.source,a.pages[0]),renderSourceXml(b.source,b.pages[0]));
});
for(const stage of ["initial","final"]) {
  test(stage+" envelope and schema contain only native sentence addresses",()=>{
    const f=fixture(),pages=stage==="initial"?f.pages:buildXmlPages(f.source,{basis:f.basis,initial:initial(f,[])});
    const input=pages[0].input,e=evidence(input,[cut("u1")],restoreAll(input));
    assert(!Object.hasOwn(input,"editableWords"));assert(!Object.hasOwn(input,"shortFragmentPolicy"));
    assert(!Object.hasOwn(input.contextBudget,"editableWordAddresses"));
    const schema=JSON.parse(readFileSync(new URL("../../model/"+flowContract("repetition",stage).modelName+".schema.json",import.meta.url),"utf8"));
    const validate=new Ajv({strict:false}).compile(schema);
    assert.equal(validate(e.result),true,JSON.stringify(validate.errors));
    for(const bad of [{...e.result,wordCuts:[]},{...e.result,unitCuts:[cut("w1")]},{...e.result,unitCuts:[cut("s1")]}]) {
      assert.equal(validate(bad),false);
      if (bad.wordCuts) assert.throws(()=>compileXmlPlans(f.source,pages,[{...e,result:bad}]),/fields/);
      else {
        const compiled=compileXmlPlans(f.source,pages,[{...e,result:bad}]);
        assert.equal(compiled.dataFiltering[0]?.reason,"repetition_unit_unknown");
        assert.equal(compiled.dataFiltering[0]?.addedDeletionMs,0);
      }
    }
  });
}
test("whole retake range compiles exact authorized words and internal silence only",()=>{
  const f=fixture(),result=f.compile([cut("u1","u2")]);
  assert.deepEqual(ranges(result.entries.filter(e=>!e.automaticRule)),[[300,2060]]);
  assert.deepEqual(ranges(result.entries.filter(e=>e.automaticRule)),[[0,300]]);
  assert.equal(subtractIntervals(f.source.words.at(-1),result.exclusions).length,1);
});
test("identical text instances remain separate and cannot substitute quote matches",()=>{
  const f=fixture([["完整讲法"],["完整讲法"],["独有"]]);
  assert.deepEqual(ranges(f.compile([cut("u2")]).entries.filter(e=>!e.automaticRule)),[[980,1160]]);
  assert.throws(()=>f.compile([{sentence:"u2",text:"完整讲法",occurrence:1,kind:"retake"}]),/fields/);
});
test("in-sentence restarts cannot be partially deleted in repetition",()=>{
  const f=fixture([["我我觉得","可以"],["独有补充"]]),e=evidence(f.pages[0].input);
  e.result.wordCuts=[cut("w1")];assert.throws(()=>compileXmlPlans(f.source,f.pages,[e]),/fields/);
  assert.deepEqual(f.compile([]).exclusions,[]);
});
test("final explicitly restores a wide deletion before choosing a smaller complete sentence",()=>{
  const f=fixture(),start=initial(f,[cut("u1","u2")]),pages=buildXmlPages(f.source,{basis:f.basis,initial:start});
  const input=pages[0].input;
  assert(Object.keys(input).indexOf("retainedXml")<Object.keys(input).indexOf("recoveryXml"));
  assert(!Object.hasOwn(input,"initialPlan"));assert(input.retainedXml.includes("<splice/>"));
  assert(input.recoveryXml.includes('<deletion id="d1">'));assert(!input.retainedXml.includes('<word '));
  const end=compileXmlPlans(f.source,pages,[evidence(input,[cut("u1")],restoreAll(input))]);
  assert.deepEqual(ranges(end.exclusions),ranges(f.compile([cut("u1")]).exclusions));
  assert.deepEqual(compileXmlPlans(f.source,pages,[evidence(input,[],restoreAll(input))]).exclusions,[]);
});
test("empty final delta reproduces initial preview intervals exactly",()=>{
  const f=fixture(),start=initial(f,[cut("u1")]),pages=buildXmlPages(f.source,{basis:f.basis,initial:start});
  const final=compileXmlPlans(f.source,pages,[evidence(pages[0].input)]);
  assert.deepEqual(ranges(final.exclusions),ranges(start.compiled.exclusions));
  assert.equal(final.finalReviewRestorations.length,0);
});
test("final omission is an error, not implicit restore",()=>{
  const f=fixture(),pages=buildXmlPages(f.source,{basis:f.basis,initial:initial(f,[cut("u1")])});
  const e=evidence(pages[0].input);delete e.result.restorations;
  assert.throws(()=>compileXmlPlans(f.source,pages,[e]),/fields/);
});
test("paging preserves complete initial retakes and native sentence dependencies",()=>{
  const f=fixture([["第一遍"],["第二遍"],["下一句"],["结束"]]),start=initial(f,[cut("u1","u2")]);
  const pages=buildXmlPages(f.source,{basis:f.basis,initial:start,fits:p=>p.last-p.first<3});
  assert.deepEqual(pages.map(p=>[p.first,p.last]),[[0,2],[3,3]]);
  assert.deepEqual(recoveryIds(pages[0].input),["d1"]);
  assert(!pages[1].input.retainedXml.includes("<short_fragment"));
  assert.throws(()=>buildXmlPages(f.source,{basis:f.basis,initial:start,fits:p=>p.last===p.first}),/dependency group/);
});
test("cross-page native ranges are filtered with audit evidence",()=>{
  const f=fixture(),pages=buildXmlPages(f.source,{basis:f.basis,fits:p=>p.last===p.first});
  const es=pages.map(p=>evidence(p.input));es[0].result.unitCuts=[cut("u1","u2")];
  const compiled=compileXmlPlans(f.source,pages,es);
  assert.equal(compiled.dataFiltering[0]?.reason,"repetition_unit_outside_page");
  assert.equal(compiled.dataFiltering[0]?.addedDeletionMs,0);
  assert.equal(compiled.entries.filter(entry=>!entry.automaticRule).length,0);
});
test("unknown reversed and cross-instance ranges are filtered with audit evidence",()=>{
  const f=fixture();
  assert.equal(f.compile([cut("u9")]).dataFiltering[0]?.reason,"repetition_unit_unknown");
  assert.equal(f.compile([cut("u2","u1")]).dataFiltering[0]?.reason,"repetition_unit_reversed");
  const other=fixture(undefined,a=>{const asset=structuredClone(a.assets[0]);asset.assetId="b";for(const r of asset.utterances)for(const w of r.words)w.unitId+="b";a.assets.push(asset);});
  assert.equal(other.compile([cut("u1","u4")]).dataFiltering[0]?.reason,"repetition_unit_cross_asset");
  assert.deepEqual(ranges(other.compile([cut("u4")]).entries.filter(e=>!e.automaticRule)),[[300,1020]]);
});
test("wordless sentence stays read-only and a crossing cut is audited",()=>{
  const f=fixture(undefined,a=>{a.assets[0].utterances[1].words=[];});
  assert(f.pages[0].input.sourceXml.includes("<unaddressable>我觉得可以</unaddressable>"));
  assert.equal(semanticCoverage(f.source).status,"incomplete");
  assert.equal(f.compile([cut("u1","u2")]).dataFiltering[0]?.reason,"repetition_unit_unavailable");
});
test("missing native provenance is disclosed but completed model units are editable",()=>{
  const f=fixture(undefined,a=>{for(const r of a.assets[0].utterances)delete r.nativeSentence;});
  assert.deepEqual(f.pages[0].input.editableUnits,["u1","u3"]);
  assert(!f.pages[0].input.sourceXml.includes("asr_s"));
  assert.equal(semanticCoverage(f.source).status,"available");
  assert.equal(semanticCoverage(f.source).nativeBoundaryEvidenceMissing,3);
  assert.deepEqual(f.compile([]).exclusions,[]);
});
test("mixed ASR provenance does not discard explicit semantic model decisions",()=>{
  const f=fixture(undefined,a=>{delete a.assets[0].utterances[1].nativeSentence;});
  assert.equal(semanticCoverage(f.source).nativeBoundaryEvidenceMissing,1);
  assert.equal(f.compile([cut("u2")]).entries.filter(e=>!e.automaticRule).length,1);
  assert.equal(f.compile([cut("u1")]).entries.filter(e=>!e.automaticRule).length,1);
});
test("conflicting native metadata is not exposed as an authoritative semantic boundary",()=>{
  const f=fixture(undefined,a=>{a.assets[0].utterances[1].nativeSentence={...a.assets[0].utterances[0].nativeSentence,text:"different"};});
  assert(nativeSentences(f.source).some(group=>group.invalid));
  assert.equal(semanticCoverage(f.source).status,"available");
  assert(!f.pages[0].input.sourceXml.includes("asr_s"));
  assert.equal(f.compile([cut("u1")]).entries.filter(e=>!e.automaticRule).length,1);
});
test("window-clipped native sentence is marked without inventing a sentence boundary",()=>{
  const f=fixture(undefined,a=>{a.assets[0].utterances[0].nativeSentence.startMs=0;a.assets[0].utterances[0].nativeSentence.wordCount=5;});
  assert(f.pages[0].input.sourceXml.includes('<unit id="u1" clipped="true"'));
  assert.equal(nativeSentences(f.source)[0].words.length,4);
});
test("overlapping native words still fail exact interval compilation",()=>{
  const f=fixture(undefined,a=>{a.assets[0].utterances[0].words[1].startMs=400;});
  assert.throws(()=>f.compile([cut("u1")]),/overlapping/);
});
for(const schema of ["studio.edit.speaker-cut.repetition-plan.v1","studio.edit.speaker-cut.repetition-plan.v2","studio.edit.speaker-cut.repetition-plan.v3","studio.edit.speaker-cut.repetition-final-plan.v3","studio.edit.speaker-cut.repetition-final-plan.v4"]) {
  test("reject old protocol "+schema,()=>{const f=fixture(),e=evidence(f.pages[0].input);e.result.schema=schema;
    assert.throws(()=>compileXmlPlans(f.source,f.pages,[e]),/schema/);});
}
for(const field of ["unitCuts","reviewComplete"])test("missing "+field+" is not keep-all",()=>{
  const f=fixture(),e=evidence(f.pages[0].input);delete e.result[field];assert.throws(()=>compileXmlPlans(f.source,f.pages,[e]),/fields/);
});
test("duplicate explicit sentence actions preserve union behavior without semantic restoration",()=>{
  const f=fixture(),a=cut("u1");assert.deepEqual(ranges(f.compile([a,a]).exclusions),ranges(f.compile([a]).exclusions));
});
test("sentence-level capacity handles 143 whole retakes without 143 word actions",()=>{
  const f=fixture(Array.from({length:143},()=>["我","我","完成"]));
  const es=f.pages.map(page=>evidence(page.input,semanticUnits(f.source).filter(g=>g.first>=page.first&&g.last<=page.last).map(g=>cut(g.id))));
  const out=compileXmlPlans(f.source,f.pages,es);assert.equal(out.entries.filter(e=>!e.automaticRule).length,143);
  assert(f.pages.every(p=>!Object.hasOwn(p.input.contextBudget,"editableWordAddresses")));
});
