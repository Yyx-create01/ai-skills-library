import assert from "node:assert/strict";
import test from "node:test";
import { mkdtempSync, mkdirSync, readFileSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";
import { canonicalDraftSyntax } from "../lib/draft-xml-syntax.mjs";

test("real Processor SDK entry emits text ledger and blocked failures without draft output",()=>{
  const root=mkdtempSync(join(tmpdir(),"cleanup-processor-entry-")),input=join(root,"input");mkdirSync(input);
  const save=(name,value)=>writeFileSync(join(input,name),typeof value==="string"?value:JSON.stringify(value));
  try {
    save("draft.xml",'<draft><main><image id="photo" ref="picture"><time duration="500"/></image></main><multi/></draft>');
    save("resources.json",[]);
    save("snapshot.json",{draft:{current_draft_ref:"draft://fixture",input_hash:"fixed",source_snapshot_ref:"artifact://guard",xml_ref:"input://draft.xml",resource_map_ref:"input://resources.json"}});
    const invoke=(operation,input_refs={})=>{
      save("execution.json",{schema:"custom-agent.processor-script-execution.v2",snapshot_ref:"input://snapshot.json",input_refs,arguments:operation});
      const run=spawnSync(process.env.CUSTOM_AGENT_BUN_BIN||"bun",["--no-install",fileURLToPath(new URL("../speaker_cut_cli.mjs",import.meta.url)),join(input,"execution.json")],{cwd:root,encoding:"utf8"});
      assert.equal(run.status,0,run.stderr);return JSON.parse(readFileSync(join(root,"output/result.json"),"utf8"));
    };
    const ready=invoke({operation:"prepare_source",input_type:"draft",draftRef:"draft://fixture"});
    assert.equal(ready.status,"ready");assert.equal(ready.summary.no_effect,true);
    assert.equal(ready.outputs.length,1);assert.equal(ready.outputs[0].type,"text");
    assert.equal(invoke({operation:"legacy"}).status,"blocked");
    assert.equal(invoke({operation:"prepare_source",input_type:"draft",draftRef:"draft://wrong"}).status,"blocked");
    assert.equal(invoke({operation:"prepare_source",input_type:"draft",draftRef:"draft://fixture"},{r00a:"input://missing.json"}).reason,
      "processor_input_ref_key_must_be_decimal_rNNN:r00a");
  } finally {rmSync(root,{recursive:true,force:true});}
});

test("revision-stamped source drafts accept only their declared handoff and bind transcript-backed media exactly",()=>{
  const root=mkdtempSync(join(tmpdir(),"cleanup-processor-revision-entry-")),input=join(root,"input");mkdirSync(input);
  const save=(name,value)=>writeFileSync(join(input,name),typeof value==="string"?value:JSON.stringify(value));
  const sourceRef="local://source-final",currentRef=`${sourceRef}-revision-012345abcdef`;
  const transcript={schema:"custom-agent.media-index.transcript.v1",assetId:"asset-one",durationMs:3000,segments:[
    {text:"测试",startMs:0,endMs:1000,words:[{text:"测试",startMs:0,endMs:1000}]},
  ]};
  try {
    save("draft.xml",'<draft><main><video id="clip" ref="video1"><time material_start="0" duration="3000" speed="1"/></video></main><multi/></draft>');
    save("resources.json",[
      {asset_id:"video1",type:"video",metadata:{duration_us:3000000,width:1080,height:1920}},
      {asset_id:"video2",type:"video",metadata:{assetLibraryAssetId:"asset-one",duration_ms:3000,width:1080,height:1920}},
    ]);
    save("r000.json",transcript);
    save("snapshot.json",{draft:{current_draft_ref:currentRef,input_hash:"fixed",source_snapshot_ref:"artifact://guard",xml_ref:"input://draft.xml",resource_map_ref:"input://resources.json"},
      assets:[{kind:"draft",ref:"asset://draft",metadata:{draftRef:sourceRef}}]});
    const invoke=draftRef=>{
      save("execution.json",{schema:"custom-agent.processor-script-execution.v2",snapshot_ref:"input://snapshot.json",
        input_refs:{r000:"input://r000.json"},arguments:{operation:"prepare_source",input_type:"draft",draftRef,cut_mode:"clean_cut"}});
      const run=spawnSync(process.env.CUSTOM_AGENT_BUN_BIN||"bun",["--no-install",fileURLToPath(new URL("../speaker_cut_cli.mjs",import.meta.url)),join(input,"execution.json")],{cwd:root,encoding:"utf8"});
      assert.equal(run.status,0,run.stderr);return JSON.parse(readFileSync(join(root,"output/result.json"),"utf8"));
    };
    const ready=invoke(sourceRef);
    assert.equal(ready.status,"ready");
    const ledger=JSON.parse(readFileSync(join(root,"output/source_ledger.json"),"utf8"));
    assert.equal(ledger.mode,"draft");assert.deepEqual(ledger.assetIds,["asset-one"]);assert.equal(typeof ledger.transcriptFingerprint,"string");
    assert.equal(invoke("local://unrelated-final").reason,"draft_handoff_ref_mismatch");
  } finally {rmSync(root,{recursive:true,force:true});}
});

test("revision draft media binding rejects ambiguous transcript resources",()=>{
  const root=mkdtempSync(join(tmpdir(),"cleanup-processor-ambiguous-entry-")),input=join(root,"input");mkdirSync(input);
  const save=(name,value)=>writeFileSync(join(input,name),typeof value==="string"?value:JSON.stringify(value));
  try {
    save("draft.xml",'<draft><main><video id="clip" ref="video1"><time duration="3000"/></video></main><multi/></draft>');
    save("resources.json",[
      {asset_id:"video1",type:"video",metadata:{duration_us:3000000,width:1080,height:1920}},
      {asset_id:"video2",type:"video",metadata:{assetLibraryAssetId:"asset-one",duration_ms:3000,width:1080,height:1920}},
      {asset_id:"video3",type:"video",metadata:{assetLibraryAssetId:"asset-one",duration_ms:3000,width:1080,height:1920}},
    ]);
    save("r000.json",{schema:"custom-agent.media-index.transcript.v1",assetId:"asset-one",durationMs:3000,segments:[]});
    save("snapshot.json",{draft:{current_draft_ref:"local://source-final-revision-012345abcdef",input_hash:"fixed",source_snapshot_ref:"artifact://guard",xml_ref:"input://draft.xml",resource_map_ref:"input://resources.json"},
      assets:[{kind:"draft",metadata:{draftRef:"local://source-final"}}]});
    save("execution.json",{schema:"custom-agent.processor-script-execution.v2",snapshot_ref:"input://snapshot.json",input_refs:{r000:"input://r000.json"},
      arguments:{operation:"prepare_source",input_type:"draft",draftRef:"local://source-final"}});
    const run=spawnSync(process.env.CUSTOM_AGENT_BUN_BIN||"bun",["--no-install",fileURLToPath(new URL("../speaker_cut_cli.mjs",import.meta.url)),join(input,"execution.json")],{cwd:root,encoding:"utf8"});
    assert.equal(run.status,0,run.stderr);
    assert.equal(JSON.parse(readFileSync(join(root,"output/result.json"),"utf8")).reason,"draft_asset_mapping_missing_or_ambiguous");
  } finally {rmSync(root,{recursive:true,force:true});}
});

test("canonical draft XML validates nesting, quoted entities and rejects unsupported syntax",()=>{
  assert(canonicalDraftSyntax('<draft><main><video title="a &amp; b &lt; c" id="one"/></main></draft>'));
  for(const xml of ['<draft><main></draft>','<draft/><draft/>','<draft><video id="x" id="y"/></draft>','<draft><video title="&unknown;"/></draft>','<draft><video title="<"/></draft>','<!DOCTYPE draft><draft/>','<draft><video></video id="bad"></draft>']) assert.equal(canonicalDraftSyntax(xml),false,xml);
});
