import { restoreAll } from "./recovery-fixture.mjs";
import assert from "node:assert/strict";
import test from "node:test";
import { parseSelectionDslCalls } from "./selection-dsl-fixture.mjs";
import { draftInput, instanceTranscripts, draftSelection } from "../lib/draft-input.mjs";
import { analysisResult, deletionValidationResult, retainedReviewResult, finalizeResult, nativeSentenceRows } from "../lib/cleanup.mjs";
import { createXmlSource, retainedPauses, renderSourceXml } from "./semantic-fixture.mjs";
import { flowContract } from "../lib/xml-flow-contract.mjs";

const clip = (id, start=0, duration=1000, speed=1, extra="") => `<video id="${id}" ref="b"><time material_start="${start}" duration="${duration}" speed="${speed}"></time><transform fit="contain" rotation="12"></transform>${extra}</video>`;
const draft = body => `<draft width="1080" height="1920" fps="30"><main>${body}</main><multi></multi></draft>`;
const baseline = { source_snapshot_ref:"artifact://fixture", current_draft_ref:"draft://fixture", input_hash:"fixture" };
const resources = [{asset_id:"b",metadata:{assetLibraryAssetId:"real"}}];
const load = body => draftInput(draft(body),resources,baseline);
const replacementXml = selection => {
  return parseSelectionDslCalls(selection).filter(call => call.xml).map(call => call.xml).join("");
};
const transcript = {schema:"custom-agent.media-index.transcript.v1",assetId:"real",durationMs:3000,segments:[
  {text:"我完整表达",startMs:100,endMs:950,words:[{text:"我",startMs:100,endMs:200},{text:"完整",startMs:350,endMs:600},{text:"表达",startMs:600,endMs:950}]},
  {text:"新信息",startMs:1200,endMs:1800,words:[{text:"新",startMs:1200,endMs:1500},{text:"信息",startMs:1500,endMs:1800}]}]};

transcript.segments.forEach((s,index)=>{s.nativeSentence={id:"native"+index,index,text:s.text,startMs:s.startMs,endMs:s.endMs,wordCount:s.words.length};});

test("same asset has unique ordered instances and only the selected clip is edited",()=>{
  const ledger=load(clip("one")+clip("two"));
  assert.deepEqual(ledger.assetIds,["real"]); assert.notEqual(ledger.clips[0].instanceId,ledger.clips[1].instanceId);
  const instances=instanceTranscripts(ledger,[transcript]);assert.notEqual(instances[0].assetId,instances[1].assetId);
  const prepared=draftSelection(ledger,{exclusionLedger:[{assetId:instances[1].assetId,startMs:100,endMs:200}]});
  assert(!prepared.selection.includes('[id=\\"one'));assert(prepared.selection.includes('[id=\\"two'));
  assert.equal(prepared.report[0].clip_id,"two");assert.equal(prepared.report[0].assetId,"real");
});

test("playback order is independent of source order",()=>{
  const ledger=load(clip("late",1200,600)+clip("early"));
  assert.deepEqual(instanceTranscripts(ledger,[transcript]).map(t=>t.sourceWindow.startMs),[1200,0]);
});

test("partial boundary words stay readonly and never expand the source window",()=>{
  const ledger=load(clip("part",150.5,550));
  const instances=instanceTranscripts(ledger,[transcript]);
  assert.deepEqual(instances[0].segments.map(s=>s.words.length),[0,1,0]);
  assert.equal(instances[0].segments[0].startMs,150.5);assert.equal(instances[0].segments.at(-1).endMs,700.5);
  const high={schema:"custom-agent.skill-model-evidence.v3",helperId:"review_deletions",input:analysisResult(instances),result:{schema:"studio.edit.speaker-cut.review-deletions.v5",reviewMode:"full_timeline",spokenDeletions:[],pauseDeletions:[]}};
  const page=deletionValidationResult([high],0,{flow:"local",flows:["local"]});
  assert.match(page.sourceXml,/<unaddressable>我<\/unaddressable>/);assert.match(page.sourceXml,/<unaddressable>表达<\/unaddressable>/);
});

test("constant speed changes pause playback duration, not execution source addresses",()=>{
  const analysis={analysisId:"speed",assets:[{assetId:"c",playback:{speed:2,order:0},ranges:[{startMs:0,endMs:2000}],utterances:[
    {text:"话",startMs:800,endMs:1000,words:[{unitId:"v",text:"话",startMs:800,endMs:1000}]}]}]};
  const source=createXmlSource(analysis),pauses=retainedPauses(source,[]);
  assert.equal(pauses[0].parts[0].endMs,800);
  assert.match(renderSourceXml(source,{first:0,last:0},{pauses}),/duration_ms="400"/);
  assert.match(renderSourceXml(source,{first:0,last:0},{pauses}),/duration_ms="500"/);
});

test("joined pauses bind exact source slices across instances and images break joins",()=>{
  const make=order=>({analysisId:"join",assets:[0,1].map((n)=>({assetId:`c${n}`,playback:{speed:1,order:n?order:0},ranges:[{startMs:0,endMs:1000}],utterances:[
    {text:"话",startMs:n?200:0,endMs:n?1000:800,words:[{unitId:`u${n}`,text:"话",startMs:n?200:0,endMs:n?1000:800}]}]}))});
  const joined=retainedPauses(createXmlSource(make(1)),[]);assert.equal(joined.length,1);assert.equal(joined[0].parts.length,2);
  assert.equal(retainedPauses(createXmlSource(make(2)),[]).length,0);
});

test("complete authorized clip removal is allowed; images and other clips are unchanged",()=>{
  const ledger=load(clip("remove")+'<image id="photo" ref="image"><time duration="500"></time></image>'+clip("keep"));
  const prepared=draftSelection(ledger,{exclusionLedger:[{assetId:ledger.clips[0].instanceId,startMs:0,endMs:1000}]});
  assert(prepared.selection.endsWith('.remove();\ndraft.apply();'));assert(!prepared.selection.includes("photo"));assert(!prepared.selection.includes("keep"));
});

test("splits preserve attributes, tiny retained spans and remap internal IDs uniquely",()=>{
  const ledger=load(clip("v",0,1000,1,'<mask id="m" bind_to="v" align_start_to="v.left" align_end_to="v.right"></mask>'));
  const output=draftSelection(ledger,{exclusionLedger:[{assetId:ledger.clips[0].instanceId,startMs:1,endMs:999}]});
  const xml = replacementXml(output.selection);
  assert.match(xml,/rotation="12"/);assert.match(xml,/duration="1"/);
  assert.match(xml,/id="v_cut_1"/);assert.match(xml,/bind_to="v_cut_1"/);assert.match(xml,/id="m_cut_1"/);
  assert(xml.includes('align_start_to="v_cut_1.left"'));
  assert(xml.includes('align_end_to="v_cut_1.right"'));
});

test("complex drafts, missing mapping and reversed speed fail explicitly",()=>{
  for (const name of ["curve_speed_name", "curve_speed_resource_id", "speed_points"]) assert.throws(()=>draftInput(draft(clip("v")).replace('speed="1"',`${name}="curve"`),resources,baseline),/mapping_unsupported/);
  assert.equal(load(clip("v",0,1000,1,'<matting reverse="false"/>')).clips.length,1);
  for(const xml of [draft(clip("v",0,1000,-1)),draft(clip("v")).replace('<multi></multi>','<multi><audio id="a"></audio></multi>'),draft(clip("v")+'<transition/>'),draft(clip("v")+clip("v")),draft(clip("v")).replace('speed="1"','speed_curve="yes"')]) assert.throws(()=>draftInput(xml,resources,baseline));
  assert.throws(()=>draftInput(draft(clip("v")),[],baseline),/mapping_missing/);
  assert.throws(()=>draftInput(draft(clip("v")),resources,{}),/snapshot_required/);
});

test("cross-instance or out-of-window execution intervals are rejected",()=>{
  const ledger=load(clip("v"));
  for(const cut of [{assetId:"unknown",startMs:0,endMs:1},{assetId:ledger.clips[0].instanceId,startMs:0,endMs:1001}]) assert.throws(()=>draftSelection(ledger,{exclusionLedger:[cut]}));
});

for (const speed of [0.5, 1, 1.000033, 1.1, 2]) test(`split preserves source coordinates and normalizes retained playback to 1x (${speed}x)`, () => {
  const ledger = load(clip("v", 1000, 2000 / speed, speed, '<filter id="effect" ref="v"/><tracking target_seg_id="v"/>'));
  const prepared = draftSelection(ledger, { exclusionLedger: [{ assetId: ledger.clips[0].instanceId, startMs: 1500, endMs: 2000 }] });
  const xml = replacementXml(prepared.selection);
  assert(xml.includes('material_start="1000" duration="500" speed="1"'));
  assert(xml.includes('material_start="2000" duration="1000" speed="1"'));
  assert(!xml.includes(`speed="${speed}"`) || speed === 1);
  assert(xml.includes('id="v_cut_1"'));
  assert(xml.includes('target_seg_id="v_cut_1"'));
  assert(xml.includes('id="effect_cut_1" ref="v"'));
  assert.equal(prepared.report[0].playbackDurationMs, 500 / speed);
  const ids = [...xml.matchAll(/\bid="([^"]+)"/g)].map(match => match[1]);
  assert.equal(new Set(ids).size, ids.length);
});

test("split adds the 1x default when the source time omits speed", () => {
  const ledger = load(clip("v").replace(' speed="1"', ""));
  const xml = replacementXml(draftSelection(ledger, { exclusionLedger: [{ assetId: ledger.clips[0].instanceId, startMs: 300, endMs: 400 }] }).selection);
  assert.equal((xml.match(/\bspeed="1"/gu) ?? []).length, 2);
  assert.match(xml, /<time\b[^>]*material_start="0"[^>]*duration="300"[^>]*>/u);
  assert.match(xml, /<time\b[^>]*material_start="400"[^>]*duration="600"[^>]*>/u);
});

test("clones avoid IDs in untouched clips and do not rewrite non-reference values", () => {
  const ledger = load(clip("contain", 0, 1000, 1, '<filter id="effect" ref="contain"/><tracking target_seg_id="other"/>')
    + clip("contain_cut_1") + clip("other"));
  const final = { exclusionLedger: [{ assetId: ledger.clips[0].instanceId, startMs: 200, endMs: 400 }] };
  const first = draftSelection(ledger, final), second = draftSelection(ledger, final), xml = replacementXml(first.selection);
  assert.equal(first.selection, second.selection);
  assert(xml.includes('id="contain_cut_1_1"'));
  assert(xml.includes('fit="contain"'));
  assert(xml.includes('ref="contain"'));
  assert(xml.includes('target_seg_id="other"'));
  assert(!first.selection.includes('[id=\\"other'));
});

test("leading cut retains original descendant IDs and no-effect emits no Selection", () => {
  const ledger = load(clip("v", 0, 1000, 1, '<filter id="effect" ref="fx"/>'));
  const xml = replacementXml(draftSelection(ledger, { exclusionLedger: [{ assetId: ledger.clips[0].instanceId, startMs: 0, endMs: 300 }] }).selection);
  assert(xml.includes('id="v"')); assert(xml.includes('id="effect"'));
  assert(xml.includes('material_start="300" duration="700"'));
  assert(!xml.includes('_cut_'));
  assert.equal(draftSelection(ledger, { exclusionLedger: [] }).selection, undefined);
});

test("v2 evidence cannot enter the new Artifact lineage",()=>{
  assert.throws(()=>deletionValidationResult([{schema:"custom-agent.skill-model-evidence.v2",helperId:"review_deletions",input:analysisResult([transcript]),result:{schema:"studio.edit.speaker-cut.review-deletions.v5",reviewMode:"full_timeline"}}],0,{flow:"local",flows:["local"]}),/completed SkillModel/);
});

test("silent windows are preserved and do not join pauses through invisible clips",()=>{
  const ledger=load(clip("spoken")+clip("silent",2000,500)+clip("again"));
  const instances=instanceTranscripts(ledger,[transcript]);
  assert.deepEqual(instances.map(i=>i.playback.order),[0,2]);
  assert.equal(draftSelection(ledger,{exclusionLedger:[]}).selection,undefined);
  assert.deepEqual(instanceTranscripts(load(clip("silent",2000,500)),[transcript]),[]);
});

test("draft dual XML recovery compiles exact instance cuts without restoring the prior flow",async()=>{
  const ledger=load(clip("first")+clip("second"));
  const options={nativeSentenceRows:nativeSentenceRows(instanceTranscripts(ledger,[transcript]))};
  const refs=[{schema:"custom-agent.skill-model-evidence.v3",helperId:"review_deletions",input:analysisResult(instanceTranscripts(ledger,[transcript])),
    result:{schema:"studio.edit.speaker-cut.review-deletions.v5",reviewMode:"full_timeline",spokenDeletions:[],pauseDeletions:[]}}];
  const { testSemanticEvidence } = await import("./semantic-fixture.mjs");
  refs.push(...testSemanticEvidence(refs, { ...options, flows: ["repetition", "local"] }));
  for(const flow of ["repetition","local"]) for(const stage of ["initial","final"]) {
    const input=(stage==="initial"?deletionValidationResult:retainedReviewResult)(refs,0,{...options,flow,flows:["repetition","local"]});
    const contract=flowContract(flow,stage);
    if(flow==="local") { assert(!(input.sourceXml ?? input.recoveryXml).includes("<word id=\"w1\"/>")); assert((input.sourceXml ?? input.recoveryXml).includes("<word id=\"w4\"/>")); }
    refs.push({schema:"custom-agent.skill-model-evidence.v3",helperId:contract.helperId,input,
      result:{schema:contract.outputSchema,flow,stage,reviewComplete:true,
        ...(stage==="final"?{restorations:restoreAll(input)}:{}),
        ...(flow==="repetition"?{unitCuts:[{from:"u1",to:"u1",kind:"repeat"}]}:{cuts:stage==="initial"?[{from:"w4",to:"w4",kind:"misspeak"}]:[],pauseCuts:[]})}});
  }
  const final=finalizeResult(refs,options),prepared=draftSelection(ledger,final);
  assert.deepEqual(final.exclusionLedger.map(c=>[c.assetId,c.startMs,c.endMs]),[[ledger.clips[0].instanceId,0,1000]]);
  assert.deepEqual(final.automaticCleanup.map(c=>[c.startMs,c.endMs]),[[0,100],[950,1000]]);
  assert.equal(prepared.report.length,1);assert.equal(prepared.report[0].clip_id,"first");
  assert.equal(prepared.report[0].status,"model_and_cleanup_rule_authorized");
  assert(!prepared.selection.includes('[id=\\"second'));assert(prepared.selection.includes('.remove()'));
});
