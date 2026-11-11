import {readFileSync} from 'node:fs';
import {parseSfntFont,measureRichText} from '../native-font-metrics.mjs';

const fail=(code,id='')=>{throw new Error(`${code}${id?`:${id}`:''}`);};
const validText=x=>typeof x==='string'&&x.trim().length>0&&!/[\u0000-\u0008\u000b\u000c\u000e-\u001f\r]/u.test(x);
const validId=x=>typeof x==='string'&&/^[a-zA-Z0-9_.-]{1,100}$/.test(x);
const int=Number.isSafeInteger;
const round=x=>Math.round(x*1e6)/1e6;
function interval(startMs,endMs,durationMs,id){
  if(!int(startMs)||!int(endMs)||startMs<0||endMs<=startMs||endMs>durationMs)fail('white_gold_invalid_time',id);
  return {startMs,endMs,durationMs:endMs-startMs};
}
function overlap(items){return items.some((p,i)=>i>0&&p.startMs<items[i-1].endMs);}

/** Build only. No Host calls, ID binding, draft writes, or generated text/timing.
 * title source is preserved, display is explicitly pinned to whole cleaned video.
 * Center replacement prefers each supplied speech interval. Fallback display
 * intervals must be nonoverlapping; fail rather than drop or trim a phrase.
 */
export function buildNativeWhiteGold({profile,ratio,content,bindings={}}={}){
  if(profile?.id!=='kaipai_basic_white_gold')fail('white_gold_profile_required');
  const layout=profile.ratios?.[ratio];if(!layout)fail('white_gold_unsupported_ratio');
  if(!content||!int(content.durationMs)||content.durationMs<=0||!validText(content.sourceRef)||!Array.isArray(content.phrases)||!content.phrases.length)fail('white_gold_cleaned_content_required');
  if(!Array.isArray(content.titles)||content.titles.length!==1)fail('white_gold_exactly_one_title_required');
  if(content.decorations!==undefined&&!Array.isArray(content.decorations))fail('white_gold_decorations_array_required');
  if(!(layout.width>0&&layout.height>0&&layout.pxPerNativeSize>0))fail('white_gold_invalid_layout');
  const limitations=[...profile.limitations];
  const phraseIds=new Set();
  let phrases=content.phrases.map(p=>{
    if(!validId(p.id)||phraseIds.has(p.id)||!validText(p.text)||p.text.includes('\n'))fail('white_gold_invalid_or_duplicate_phrase',p.id);
    phraseIds.add(p.id);
    const display=interval(p.startMs,p.endMs,content.durationMs,p.id);
    const anySpeech=p.speechStartMs!==undefined||p.speechEndMs!==undefined;
    const speech=anySpeech?interval(p.speechStartMs,p.speechEndMs,content.durationMs,p.id):null;
    const sourceRef=p.sourceRef??content.sourceRef;if(!validText(sourceRef))fail('white_gold_phrase_source_required',p.id);
    return {p,sourceRef,...(speech??display),speech};
  }).sort((a,b)=>a.startMs-b.startMs||a.endMs-b.endMs);
  const speechNormalized=phrases.some(p=>p.speech);
  if(overlap(phrases)){
    if(phrases.some(p=>!p.speech))fail('white_gold_center_overlap_requires_speech_times');
    fail('white_gold_speech_intervals_overlap');
  }
  if(speechNormalized)limitations.push('Explicit speechStartMs/speechEndMs are preferred per phrase; fallback display intervals must remain nonoverlapping. Every phrase is preserved.');
  if(content.sourceCues!==undefined){
    if(!Array.isArray(content.sourceCues))fail('white_gold_invalid_source_cues');
    const covered=new Set();
    for(const cue of content.sourceCues){
      if(!validText(cue.text)||!Array.isArray(cue.phraseIds)||!cue.phraseIds.length)fail('white_gold_invalid_source_cue');
      const body=cue.phraseIds.map(id=>{if(covered.has(id))fail('white_gold_source_phrase_reused',id);covered.add(id);const item=phrases.find(x=>x.p.id===id);if(!item)fail('white_gold_source_phrase_missing',id);return item.p.text;}).join('');
      if(body!==cue.text)fail('white_gold_source_text_not_preserved');
    }
    if(covered.size!==phrases.length)fail('white_gold_uncovered_source_phrase');
  }
  const fonts={...profile.fonts,...bindings.fonts},parsed={};
  function fontFor(slot){
    const font=fonts[slot];if(typeof font!=='string'||!/^vimo:\/\/[0-9]+$/.test(font))fail('white_gold_native_font_binding_invalid',slot);
    if(!parsed[font]){
      const file=bindings.fontFiles?.[slot]??Object.entries(fonts).map(([key,value])=>value===font?bindings.fontFiles?.[key]:null).find(Boolean);
      if(typeof file!=='string'||!file)fail('white_gold_font_file_required',slot);
      parsed[font]=parseSfntFont(readFileSync(file),{fontId:font});
    }
    return font;
  }
  function fitted(value,slot,style,geometry,id){
    const font=fontFor(slot);let size=geometry.size;
    if(!(Number.isFinite(size)&&size>0&&geometry.maxWidth>0&&geometry.maxWidth<=1))fail('white_gold_invalid_role_geometry',id);
    const measure=()=>measureRichText(value,{fonts:parsed,defaultStyle:{font,size,bold:style.bold},pxPerNativeSize:layout.pxPerNativeSize});
    let m=measure();const budget=layout.width*geometry.maxWidth;
    // Advance budget is conservative only for the given font; stroke/synthetic-bold
    // extents remain a renderer check, and outline units are never treated as pixels.
    const fitScale=Math.min(1,budget/Math.max(m.advancePx,m.inkWidthPx??0,1));
    if(fitScale<(geometry.minimumFitScale??.7))fail('white_gold_text_too_wide_rephrase',id);
    size=round(size*fitScale);m=measure();
    const x=geometry.x??0,y=geometry.y;
    if(!Number.isFinite(x)||!Number.isFinite(y)||Math.abs(x)>1||Math.abs(y)>1)fail('white_gold_invalid_position',id);
    return {font,style:{...style,size},position:{x,y,estimated:true},layoutMetrics:{method:'sfnt_advance',advancePx:m.advancePx,inkWidthPx:m.inkWidthPx,fitScale,pixelFactor:layout.pxPerNativeSize,warnings:m.warnings,renderVerified:false}};
  }
  const nodes=[],seen=new Set();
  const add=node=>{if(!validId(node.id)||seen.has(node.id))fail('white_gold_duplicate_node_id',node.id);seen.add(node.id);nodes.push(node);};
  for(const item of phrases){
    const {p,sourceRef,startMs,endMs,durationMs}=item;
    add({id:`${p.id}_cn`,sourcePhraseId:p.id,language:'cn',role:'cn_center',text:p.text,sourceRef,startMs,endMs,durationMs,...fitted(p.text,'cn',profile.base,layout.caption,p.id),ranges:[],timingProvenance:{mode:item.speech?'supplied_speech_interval':'supplied_display_interval',sourceRef:p.speechSourceRef??sourceRef,originalDisplay:{startMs:p.startMs,endMs:p.endMs}}});
  }
  const title=content.titles[0];
  if(!validId(title.id)||!validText(title.text)||title.text.includes('\n')||!validText(title.sourceRef)||!validText(title.derivedFrom))fail('white_gold_title_source_required');
  add({id:title.id,role:'title',text:title.text,sourceRef:title.sourceRef,derivedFrom:title.derivedFrom,startMs:0,endMs:content.durationMs,durationMs:content.durationMs,...fitted(title.text,'cn',profile.title,layout.title,title.id),ranges:[],timingProvenance:{mode:'profile_full_video_title_policy',contentSourceRef:title.sourceRef}});
  for(const decoration of content.decorations??[]){
    if(!validId(decoration.id)||decoration.kind!=='cross'||!validText(decoration.semanticRef))fail('white_gold_unanchored_or_unsupported_decoration',decoration.id);
    const t=interval(decoration.startMs,decoration.endMs,content.durationMs,decoration.id);
    const measure=fitted(profile.cross.text,'en',profile.cross.style,layout.cross,decoration.id);
    const captions=nodes.filter(n=>n.sourcePhraseId&&n.startMs<t.endMs&&n.endMs>t.startMs);
    if(captions.length){
      const right=Math.max(...captions.map(n=>layout.width/2+Math.max(n.layoutMetrics.advancePx,n.layoutMetrics.inkWidthPx??0)/2));
      const glyphWidth=Math.max(measure.layoutMetrics.advancePx,measure.layoutMetrics.inkWidthPx??0);
      const centerX=right+(layout.cross.gapPx??12)+glyphWidth/2;
      if(centerX+glyphWidth/2>layout.width*(1-(layout.cross.rightMargin??.06)))fail('white_gold_caption_cross_too_wide',decoration.id);
      measure.position.x=round(2*centerX/layout.width-1);
      measure.layoutMetrics.anchorMethod='right_of_overlapping_caption_font_metrics';
    }
    add({id:decoration.id,role:'cross',text:profile.cross.text,sourceRef:decoration.semanticRef,semanticRef:decoration.semanticRef,...t,...measure,ranges:[],visualMatch:'pending_glyph_approximation'});
  }
  return {nodes,limitations};
}
