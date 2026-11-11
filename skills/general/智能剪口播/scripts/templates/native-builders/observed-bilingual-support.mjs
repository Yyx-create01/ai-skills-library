import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {parseSfntFont,measureRichText} from '../native-font-metrics.mjs';
export const fail=m=>{throw Error(m);};
export const validText=x=>typeof x==='string'&&x.trim().length>0&&!/[\u0000-\u001f]/u.test(x);
const id=x=>typeof x==='string'&&/^[a-zA-Z0-9_.-]{1,100}$/.test(x);
const integer=Number.isSafeInteger;
const round=n=>Math.round(n*1e6)/1e6;
const intersects=(a,b)=>a.startMs<b.endMs&&b.startMs<a.endMs;
function rangesOf(p){
 if(p.keywords!==undefined&&!Array.isArray(p.keywords))fail('card_keywords_array_required');
 const boundary=i=>i===0||i===p.text.length||!(p.text.charCodeAt(i-1)>=0xd800&&p.text.charCodeAt(i-1)<=0xdbff&&p.text.charCodeAt(i)>=0xdc00&&p.text.charCodeAt(i)<=0xdfff);
 const ranges=(p.keywords??[]).map(r=>{const start=r.start??r.range_utf16?.[0],end=r.end??r.range_utf16?.[1];if(!integer(start)||!integer(end)||start<0||end<=start||end>p.text.length||!boundary(start)||!boundary(end))fail('card_keyword_range_invalid');if(r.text!==undefined&&r.text!==p.text.slice(start,end))fail('card_keyword_text_mismatch');return{start,end,text:p.text.slice(start,end)};}).sort((a,b)=>a.start-b.start);
 if(ranges.some((r,i)=>i>0&&r.start<ranges[i-1].end))fail('card_keyword_ranges_overlap');return ranges;
}
/** Isolated support for attention-green/versatile-yellow, not a native executor.
 * Timings and cue bodies are preserved; only observed card layout is assigned.
 */
export function bilingualCardContext({profile,ratio,content,bindings={}},expectedId){
 if(profile?.id!==expectedId||profile.languagePolicy?.mode!=='source_optional_translation')fail('card_profile_invalid');
 const layout=profile.ratios?.[ratio];if(!layout)fail('card_ratio_unsupported');
 if(!content||!validText(content.sourceRef)||!integer(content.durationMs)||content.durationMs<=0||!Array.isArray(content.phrases)||!content.phrases.length)fail('card_cleaned_content_required');
 if(!Array.isArray(content.titles??[])||(content.titles??[]).length>2)fail('card_at_most_two_titles');
 if(!Array.isArray(content.decorations??[]))fail('card_decorations_array_required');
 const time=p=>{if(!integer(p.startMs)||!integer(p.endMs)||p.startMs<0||p.endMs<=p.startMs||p.endMs>content.durationMs)fail('card_time_invalid');return{startMs:p.startMs,endMs:p.endMs,durationMs:p.endMs-p.startMs};};
 const fonts={...profile.fonts,...bindings.fonts},tables={};
 function font(slot){const uri=fonts[slot],path=bindings.fontFiles?.[slot],e=profile.fontEvidence?.[uri];if(!/^vimo:\/\/\d+$/.test(uri??'')||!e?.sha256||typeof path!=='string')fail('card_verified_font_file_required:'+slot);if(!tables[uri]){const bytes=readFileSync(path);if(createHash('sha256').update(bytes).digest('hex')!==e.sha256)fail('card_font_hash_mismatch:'+slot);tables[uri]=parseSfntFont(bytes,{fontId:uri});}return uri;}
 const seen=new Set(),phraseIds=new Set(),nodes=[];
 const phrases=content.phrases.map(p=>{if(!id(p.id)||phraseIds.has(p.id)||!validText(p.text))fail('card_invalid_or_duplicate_phrase');phraseIds.add(p.id);const sourceRef=p.sourceRef??content.sourceRef;if(!validText(sourceRef))fail('card_phrase_source_required');return{p,sourceRef,...time(p),keywords:rangesOf(p)};}).sort((a,b)=>a.startMs-b.startMs||a.endMs-b.endMs);
 if(content.sourceCues!==undefined){if(!Array.isArray(content.sourceCues))fail('card_source_cues_invalid');const covered=new Set();for(const c of content.sourceCues){if(!validText(c.text)||!Array.isArray(c.phraseIds)||!c.phraseIds.length)fail('card_source_cue_invalid');const text=c.phraseIds.map(pid=>{if(covered.has(pid))fail('card_source_phrase_reused');covered.add(pid);const q=phrases.find(x=>x.p.id===pid);if(!q)fail('card_source_phrase_missing');return q.p.text;}).join('');if(text!==c.text)fail('card_source_text_not_preserved');}if(covered.size!==phrases.length)fail('card_uncovered_phrase');}
 const add=n=>{if(!id(n.id)||seen.has(n.id)||!validText(n.sourceRef)||!validText(n.text))fail('card_node_identity_or_source_invalid');seen.add(n.id);nodes.push(n);};
 function fitted(value,slot,style,geometry,keywords=[]){
  const uri=font(slot),measure=(text,size,rs=[])=>measureRichText(text,{fonts:tables,defaultStyle:{font:uri,...style,size},ranges:rs.map(r=>({...r,...r.style})),pxPerNativeSize:layout.pxPerNativeSize,strictMissingGlyph:true});
  const budget=layout.width*geometry.maxWidth;
  let size=geometry.size,rs=keywords.map(r=>({...r,style:{...style,...profile.keyword,size:size*(profile.keyword.sizeRatio??1)}}));
  let m=measure(value,size,rs),fit=Math.min(1,budget/Math.max(m.advancePx,m.inkWidthPx??0,1)),wrapped=null;
  if(geometry.wrapLines){
   if(keywords.length)fail('bilingual_wrapped_range_not_supported');
   const wrap=sz=>{const lines=[];let current='';for(const token of (slot==='cn'?[...value]:value.match(/\S+\s*/gu)??[])){const next=current+token;if(current&&measure(next.trimEnd(),sz).advancePx>budget){lines.push(current.trimEnd());current=token;}else current=next;}if(current)lines.push(current.trimEnd());return lines;};
   fit=1;wrapped=wrap(size);
   while((wrapped.length>geometry.wrapLines||wrapped.some(line=>measure(line,size*fit).advancePx>budget))&&fit>profile.minFitScale){fit=Math.max(profile.minFitScale,fit-.025);wrapped=wrap(size*fit);}
   if(wrapped.length>geometry.wrapLines||wrapped.some(line=>measure(line,size*fit).advancePx>budget+.01))fail('bilingual_translation_too_wide_rephrase');
  }
  if(!Number.isFinite(fit)||fit<profile.minFitScale)fail('card_text_too_wide_rephrase');
  size=round(size*fit);rs=rs.map(r=>({...r,style:{...r.style,size:round(r.style.size*fit)}}));m=measure(value,size,rs);
  if(m.warnings.includes('complex_shaping_required'))fail('card_complex_shaping_unverified');
  const width=wrapped?Math.max(...wrapped.map(line=>measure(line,size).advancePx)):Math.max(m.advancePx,m.inkWidthPx??0);let x=geometry.x??0;
  if(geometry.left!==undefined)x=2*(geometry.left+width/(2*layout.width))-1;
  if(geometry.right!==undefined)x=2*(1-geometry.right-width/(2*layout.width))-1;
  const boxWidth=wrapped?budget:width;
  if(Math.abs(x)+boxWidth/layout.width>1-(layout.safeMargin??.025)*2)fail('card_text_outside_safe_canvas');
  return{font:uri,style:{...style,size,...(wrapped?{fixedWidthPx:Math.round(budget),fixedHeightPx:Math.ceil(geometry.wrapLines*size*layout.pxPerNativeSize*1.5)}:{})},position:{x:round(x),y:geometry.y,estimated:true},ranges:rs,layoutMetrics:{method:'sfnt_advance',advancePx:width,unwrappedAdvancePx:m.advancePx,inkWidthPx:wrapped?null:m.inkWidthPx,estimatedWrappedLines:wrapped,fitScale:fit,pixelFactor:layout.pxPerNativeSize,warnings:m.warnings,renderVerified:false}};
 }
 function makeTranslation(item,geometry,style){if(!validText(item.p.translation))fail('bilingual_translation_required');return{id:item.p.id+'_en',sourcePhraseId:item.p.id,language:'en',role:'en_'+(item.p.presentationRole??'caption'),text:item.p.translation,sourceRef:item.p.translationSourceRef??item.sourceRef,...time(item),...fitted(item.p.translation,'en',style,geometry),timingProvenance:'same_input_window_explicit_translation'};}

 function makePhrase(item,role,geometry,style){return{id:item.p.id+'_cn',sourcePhraseId:item.p.id,language:'cn',role,text:item.p.text,sourceRef:item.sourceRef,...time(item),...fitted(item.p.text,'cn',style,geometry,item.keywords),timingProvenance:'unchanged_input_display_window'};}
 function title(t,i,style){if(!id(t.id)||!validText(t.text)||!validText(t.sourceRef)||!validText(t.derivedFrom))fail('card_title_provenance_required');return{id:t.id,role:'title_'+(i+1),text:t.text,sourceRef:t.sourceRef,derivedFrom:t.derivedFrom,...time(t),...fitted(t.text,'cn',style,layout.titles[i])};}
 function lineFor(node,{id:lineId,role,color,widthRatio=1,offsetPx,scaleY}){
  const text=profile.line.text,uri=font('en'),size=profile.line.size;
  const m=measureRichText(text,{fonts:tables,defaultStyle:{font:uri,size},pxPerNativeSize:layout.pxPerNativeSize,strictMissingGlyph:true});
  const target=Math.max(node.layoutMetrics.advancePx,node.layoutMetrics.inkWidthPx??0)*widthRatio;
  return{id:lineId,role,text,sourceRef:node.sourceRef,derivedFrom:node.derivedFrom,startMs:node.startMs,endMs:node.endMs,durationMs:node.durationMs,font:uri,style:{size,color,outlineColor:color,outlineWidth:0,bold:false,shadow:false,shadowAlpha:0},position:{x:node.position.x,y:round(node.position.y-2*offsetPx/layout.height),estimated:true},ranges:[],staticScaleX:round(target/(m.inkWidthPx||m.advancePx)),staticScaleY:scaleY,layoutMetrics:{method:'sfnt_advance',advancePx:m.advancePx,targetWidthPx:target,pixelFactor:layout.pxPerNativeSize,renderVerified:false},layerIntent:{linkedLogicalId:node.id,requiresNativeReadback:true}};
 }
 // Connected overlap components are limited to two phrases, not trimmed or recolored away.
 function pairs(){const groups=[];for(const item of phrases){const current=groups.at(-1);if(current&&current.some(x=>intersects(x,item)))current.push(item);else groups.push([item]);}for(const g of groups){if(g.length>2)fail('card_more_than_two_overlapping_phrases');if(g.length===2&&(g[0].p.groupId!==undefined||g[1].p.groupId!==undefined)&&g[0].p.groupId!==g[1].p.groupId)fail('card_overlapping_group_ids_disagree');}return groups;}
 return{layout,content,phrases,nodes,add,time,fitted,makePhrase,makeTranslation,title,lineFor,pairs,limitations:[...profile.limitations]};
}
