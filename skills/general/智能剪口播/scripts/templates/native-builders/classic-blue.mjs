import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {parseSfntFont,measureRichText} from '../native-font-metrics.mjs';
const fail=m=>{throw Error(m);},integer=Number.isSafeInteger;
const validText=s=>typeof s==='string'&&s.trim().length>0&&!/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/u.test(s);
const validId=s=>typeof s==='string'&&/^[A-Za-z0-9_.-]{1,100}$/.test(s);
const round=n=>Math.round(n*1e6)/1e6;
function windowOf(start,end,duration){if(!integer(start)||!integer(end)||start<0||end<=start||end>duration)fail('classic_blue_time_window_invalid');return{startMs:start,endMs:end,durationMs:end-start};}
function utf16Boundary(s,n){return n===0||n===s.length||!(s.charCodeAt(n-1)>=0xd800&&s.charCodeAt(n-1)<=0xdbff&&s.charCodeAt(n)>=0xdc00&&s.charCodeAt(n)<=0xdfff);}
function keywords(p){if(p.keywords!==undefined&&!Array.isArray(p.keywords))fail('classic_blue_keywords_invalid');const list=(p.keywords??[]).map(r=>{const start=r.start??r.range_utf16?.[0],end=r.end??r.range_utf16?.[1];if(!integer(start)||!integer(end)||start<0||end<=start||end>p.text.length||!utf16Boundary(p.text,start)||!utf16Boundary(p.text,end))fail('classic_blue_keyword_utf16_invalid');if(r.text!==undefined&&p.text.slice(start,end)!==r.text)fail('classic_blue_keyword_text_mismatch');return{start,end,text:p.text.slice(start,end)};}).sort((a,b)=>a.start-b.start);if(list.some((r,i)=>i&&r.start<list[i-1].end))fail('classic_blue_keyword_overlap');return list;}
/** Build nodes only. Uses explicit speechStartMs/speechEndMs when present; otherwise the input window.
 * Existing center phrases may use startMs/endMs only when the resulting windows do not overlap.
 * Both languages are required; this builder never translates, drops sentences, or edits drafts.
 */
export function buildNativeClassicBlue({profile,ratio,content,bindings={}}={}){
  if(profile?.id!=='kaipai_classic_blue'||JSON.stringify(profile.languages)!=='["cn","en"]')fail('classic_blue_profile_invalid');
  const layout=profile.ratios?.[ratio];if(!layout)fail('classic_blue_ratio_unsupported');
  if(!content||!validText(content.sourceRef)||!integer(content.durationMs)||content.durationMs<=0||!Array.isArray(content.phrases)||!content.phrases.length)fail('classic_blue_cleaned_content_required');
  if(content.decorations!==undefined&&(!Array.isArray(content.decorations)||content.decorations.length))fail('classic_blue_no_red_decorations_supported');
  const fonts={...profile.fonts,...bindings.fonts},metricFonts={};
  for(const lang of profile.languages){const uri=fonts[lang],path=bindings.fontFiles?.[lang],e=profile.fontEvidence?.[uri];if(!/^vimo:\/\/\d+$/.test(uri??'')||typeof path!=='string'||!e?.sha256)fail(`classic_blue_verified_font_file_required:${lang}`);const bytes=readFileSync(path);if(createHash('sha256').update(bytes).digest('hex')!==e.sha256)fail(`classic_blue_font_file_hash_mismatch:${lang}`);metricFonts[uri]=parseSfntFont(bytes,{fontId:uri});}
  const seen=new Set(),nodes=[],limitations=[
    'visual_evaluation_pending_0_of_10; builder tests are not native or rendered acceptance',
    'source preview is3:4; both9:16 and16:9 are independently authored layouts pending render',
    'borrowed verified Chinese font is not verified against reference bold sans; font similarity pending',
    'pxPerNativeSize6.4 portrait/3.6 landscape are explicit calibration hypotheses, not proven ratio-independent conversion',
    'SFNT advance is not final visible stroke/shadow width; centered safe budget needs native frame verification',
    'title background is native text-bound square; full-width translucent reference banner geometry not yet verified',
    'linear opacity entry/exit are proposed parameters; exact source animation curve and exit timing not inferred',
    'reference main-shot zoom changes are intentionally outside this text-only builder; main video is untouched'
  ];
  const add=n=>{if(!validId(n.id)||seen.has(n.id))fail('classic_blue_duplicate_node_id');seen.add(n.id);nodes.push(n);};
  const measure=(text,font,size,ranges)=>measureRichText(text,{fonts:metricFonts,defaultStyle:{font,size},ranges:ranges.map(r=>({...r,...r.style})),pxPerNativeSize:layout.pxPerNativeSize});
  function fitted(text,font,size,ranges,budget,id){let result=measure(text,font,size,ranges),fit=Math.min(1,budget/result.advancePx);if(!Number.isFinite(fit)||fit<profile.minFitScale)fail(`classic_blue_text_too_wide:${id}`);const finalSize=round(size*fit),finalRanges=ranges.map(r=>({...r,style:{...r.style,size:round(r.style.size*fit)}}));result=measure(text,font,finalSize,finalRanges);if(result.warnings.includes('complex_shaping_required'))fail(`classic_blue_complex_shaping_unverified:${id}`);return{size:finalSize,ranges:finalRanges,layoutMetrics:{method:'sfnt_advance',advancePx:result.advancePx,fitScale:fit,pixelFactor:layout.pxPerNativeSize,fontTableWarnings:result.warnings,renderVerified:false}};}
  const phraseIds=new Set(),windows=[];
  for(const p of content.phrases){if(!validId(p.id)||phraseIds.has(p.id)||!validText(p.text)||!validText(p.translation))fail('classic_blue_complete_bilingual_phrase_required');phraseIds.add(p.id);
    if(p.side!==undefined&&!['left','right','center'].includes(p.side))fail('classic_blue_phrase_side_invalid');
    const hasSpeech=p.speechStartMs!==undefined||p.speechEndMs!==undefined;
    const time=hasSpeech?windowOf(p.speechStartMs,p.speechEndMs,content.durationMs):windowOf(p.startMs,p.endMs,content.durationMs);
    windows.push({id:p.id,...time});const ks=keywords(p);
    for(const lang of profile.languages){const value=lang==='cn'?p.text:p.translation,ranges=lang==='cn'?ks.map(r=>({...r,style:{...profile.keyword,size:layout.keywordSize}})):[];
      const fit=fitted(value,fonts[lang],layout[lang+'Size'],ranges,layout.width*layout.maxCaptionWidth,`${p.id}_${lang}`),height=layout[lang+'HeightPx'];
      const nominalMotion=profile.motion,shrink=Math.min(1,time.durationMs/(nominalMotion.entryMs+nominalMotion.exitMs||1));
      add({id:`${p.id}_${lang}`,sourcePhraseId:p.id,language:lang,role:`${lang}_center`,text:value,sourceRef:p.sourceRef??content.sourceRef,...time,font:fonts[lang],style:{...profile.base,size:fit.size},position:{x:0,y:round(1-2*(layout[lang+'Top']+height/(2*layout.height))),estimated:true},ranges:fit.ranges,layoutMetrics:fit.layoutMetrics,motion:{...nominalMotion,entryMs:Math.floor(nominalMotion.entryMs*shrink),exitMs:Math.floor(nominalMotion.exitMs*shrink)},timingSource:hasSpeech?'explicit_speech_window':'nonoverlapping_center_window'});
    }
  }
  windows.sort((a,b)=>a.startMs-b.startMs);for(let i=1;i<windows.length;i++)if(windows[i].startMs<windows[i-1].endMs)fail(`classic_blue_center_speech_overlap:${windows[i-1].id}:${windows[i].id}`);
  if(content.sourceCues!==undefined){if(!Array.isArray(content.sourceCues))fail('classic_blue_source_cues_invalid');const covered=new Set();for(const cue of content.sourceCues){if(!validText(cue.text)||!Array.isArray(cue.phraseIds)||!cue.phraseIds.length)fail('classic_blue_source_cue_invalid');const joined=cue.phraseIds.map(id=>{if(covered.has(id))fail('classic_blue_phrase_multiply_used');covered.add(id);const p=content.phrases.find(p=>p.id===id);if(!p)fail('classic_blue_source_phrase_missing');return p.text;}).join('');if(joined!==cue.text)fail('classic_blue_source_content_not_preserved');}if(covered.size!==phraseIds.size)fail('classic_blue_uncovered_source_phrase');}
  if(!Array.isArray(content.titles??[])||(content.titles??[]).length>2)fail('classic_blue_at_most_two_opening_titles');
  (content.titles??[]).forEach((t,i)=>{if(!validId(t.id)||!validText(t.text)||!validText(t.sourceRef)||!validText(t.derivedFrom))fail('classic_blue_derived_title_source_required');const time=windowOf(t.startMs,t.endMs,content.durationMs);const fit=fitted(t.text,fonts.cn,layout.titleSizes[i],[],layout.width*layout.maxTitleWidth,t.id),cx=layout.titleLeft+fit.layoutMetrics.advancePx/(2*layout.width);const base=i===0?profile.primaryTitle:profile.secondaryTitle;add({id:t.id,role:i===0?'title_primary':'title_secondary',text:t.text,sourceRef:t.sourceRef,derivedFrom:t.derivedFrom,...time,font:fonts.cn,style:{...base,size:fit.size,alignment:1,fixedWidthPx:-1,fixedHeightPx:-1,background:{...profile.banner}},position:{x:round(2*cx-1),y:round(1-2*(layout.titleTops[i]+layout.titleHeightsPx[i]/(2*layout.height))),estimated:true},ranges:[],layoutMetrics:fit.layoutMetrics,motion:{...profile.titleMotion,exitMs:Math.min(profile.titleMotion.exitMs,time.durationMs)}});});
  return{nodes,limitations};
}
