import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import {parseSfntFont, measureRichText} from './native-font-metrics.mjs';
import {buildNativeClassicBlue} from './native-builders/classic-blue.mjs';
import {buildNativeWhiteGold} from './native-builders/basic-white-gold.mjs';
import {buildNativeWarmOrange} from './native-builders/warm-orange.mjs';
import {buildNativeMinimalWhite} from './native-builders/minimal-white.mjs';
import {buildNativeAttentionGreen} from './native-builders/attention-green.mjs';
import {buildNativeVersatileYellow} from './native-builders/versatile-yellow.mjs';
import {buildNativeElegantChinese} from './native-builders/elegant-chinese.mjs';
import {buildNativeAntiqueGreen} from './native-builders/antique-green.mjs';
import {buildNativeNewsBlue} from './native-builders/news-blue.mjs';

const BUILDERS={kaipai_classic_blue:buildNativeClassicBlue,kaipai_basic_white_gold:buildNativeWhiteGold,kaipai_warm_orange:buildNativeWarmOrange,kaipai_minimal_white:buildNativeMinimalWhite,kaipai_attention_green:buildNativeAttentionGreen,kaipai_versatile_yellow:buildNativeVersatileYellow,kaipai_elegant_chinese:buildNativeElegantChinese,kaipai_antique_green:buildNativeAntiqueGreen,kaipai_news_blue:buildNativeNewsBlue};
const PROFILE_IDS = new Set(['kaipai_advanced_red',...Object.keys(BUILDERS)]);
export function listNativeTemplates() {
  return [...PROFILE_IDS].map(id=>{
    const profile=JSON.parse(readFileSync(new URL(`./native-profiles/${id}.json`,import.meta.url),'utf8'));
    return {id,name:profile.name,version:profile.version,ratios:Object.keys(profile.ratios),nativeImplementation:true,evaluation:profile.reference.evaluation};
  });
}
const fail = message => { throw new Error(message); };
const hash = value => createHash('sha256').update(JSON.stringify(value)).digest('hex');
const text = value => typeof value === 'string' && value.trim().length > 0 && !/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/u.test(value);
const integer = value => Number.isSafeInteger(value);
const id = value => typeof value === 'string' && /^[a-zA-Z0-9_.-]{1,100}$/.test(value);
const quote = value => `'${String(value).replaceAll("'", "'\\''")}'`;
// Leave room for the host executable path, but validate again with real UUIDs.
export function nativeCommandLength(argv) { return 256 + argv.map(quote).join(' ').length; }
function command(argv) { if (nativeCommandLength(argv) > 2000) fail('native_command_exceeds_2000_chars'); return argv; }
function utf16Boundary(value, at) {
  return at === 0 || at === value.length || !(value.charCodeAt(at - 1) >= 0xd800 && value.charCodeAt(at - 1) <= 0xdbff && value.charCodeAt(at) >= 0xdc00 && value.charCodeAt(at) <= 0xdfff);
}
function validateRange(value, range) {
  const start = range.start ?? range.range_utf16?.[0], end = range.end ?? range.range_utf16?.[1];
  if (!integer(start) || !integer(end) || start < 0 || end <= start || end > value.length || !utf16Boundary(value,start) || !utf16Boundary(value,end)) fail('keyword_utf16_range_invalid');
  if (range.text !== undefined && value.slice(start,end) !== range.text) fail('keyword_text_mismatch');
  return {start,end,text:value.slice(start,end)};
}
function timing(item, durationMs) {
  if (!integer(item.startMs) || !integer(item.endMs) || item.startMs < 0 || item.endMs <= item.startMs || item.endMs > durationMs) fail('display_time_invalid');
  return {startMs:item.startMs,endMs:item.endMs,durationMs:item.endMs-item.startMs};
}
function round(value) { return Math.round(value * 1e6) / 1e6; }

/** Compile only. content has current cleaned draft facts; no transcript/model calls or draft writes.
 * phrases: {id,text,translation?,startMs,endMs,side,keywords:[{start,end,text?}],sourceRef?}
 * titles: {id,text,startMs,endMs,sourceRef,derivedFrom}; decorations: {id,kind:'cross',startMs,endMs,semanticRef}
 * Optional sourceCues [{id,text,phraseIds}] verifies exact phrase concatenation for each cue.
 */
export function compileNativeTemplate({templateId,ratio,content,bindings={}}) {
  if (!PROFILE_IDS.has(templateId)) fail('native_template_not_registered');
  const profile = JSON.parse(readFileSync(new URL(`./native-profiles/${templateId}.json`,import.meta.url),'utf8'));
  if(BUILDERS[templateId])return compileNativeNodePlan({templateId,profile,ratio,content,bindings,...BUILDERS[templateId]({profile,ratio,content,bindings})});
  const layout = profile.ratios[ratio]; if (!layout) fail('unsupported_ratio');
  if (!content || !text(content.sourceRef) || !integer(content.durationMs) || content.durationMs <= 0 || !Array.isArray(content.phrases) || !content.phrases.length) fail('cleaned_content_required');
  const draftRef = bindings.draftRef ?? content.draftRef;
  if (!text(draftRef) || (content.draftRef && content.draftRef !== draftRef)) fail('draft_ref_mismatch_or_missing');
  const fonts = {...profile.fonts,...bindings.fonts};
  if (!Object.values(fonts).every(v=>typeof v==='string' && /^vimo:\/\/[0-9]+$/.test(v))) fail('native_font_binding_invalid');
  if (bindings.tracks?.text !== undefined && (!integer(bindings.tracks.text) || bindings.tracks.text < 0)) fail('invalid_text_track');
  const metricFonts = {};
  for (const [lang,path] of Object.entries(bindings.fontFiles??{})) {
    if (!fonts[lang] || typeof path !== 'string') fail('invalid_font_file_binding');
    metricFonts[fonts[lang]] = parseSfntFont(readFileSync(path), {fontId:fonts[lang]});
  }
  const measured = (value,font,size,ranges=[]) => Object.keys(metricFonts).length
    ? measureRichText(value,{fonts:metricFonts,defaultStyle:{font,size},ranges:ranges.map(r=>({...r,...r.style})),pxPerNativeSize:layout.pxPerNativeSize}) : null;
  const nodes=[], seen=new Set();
  const add = node => { if(!id(node.id)||seen.has(node.id)) fail('duplicate_or_invalid_logical_id');seen.add(node.id);nodes.push(node); };
  const phraseIds = new Set();
  for (const p of content.phrases) {
    if (!id(p.id) || phraseIds.has(p.id) || !text(p.text)) fail('invalid_or_duplicate_phrase');phraseIds.add(p.id);
    if (p.translation !== undefined && !text(p.translation)) fail('translation_must_be_complete_text');
    const t=timing(p,content.durationMs), side=p.side??(profile.defaultSideStrategy==='alternate_left_right'?(phraseIds.size%2?'left':'right'):'center'), group=layout.groups[side];if(!group)fail('invalid_phrase_side');
    if(p.keywords!==undefined&&!Array.isArray(p.keywords))fail('invalid_keywords');
    const ranges=(p.keywords??[]).map(r=>validateRange(p.text,r)).sort((a,b)=>a.start-b.start);
    if(ranges.some((r,i)=>i&&r.start<ranges[i-1].end))fail('overlapping_keyword_ranges');
    for (const lang of p.translation===undefined?['cn']:['cn','en']) {
      const value=lang==='cn'?p.text:p.translation, size=lang==='cn'?layout.cnSize:layout.enSize;
      let baseSize=size;
      let styledRanges=lang==='cn'?ranges.map(r=>({...r,style:{...profile.keyword,size:layout.keywordSize}})):[];
      let metrics=measured(value,fonts[lang],baseSize,styledRanges);
      const estimate=()=>[...value].reduce((n,c)=>n+(c.codePointAt(0)>127?1:0.55),0)*baseSize*layout.pxPerNativeSize;
      let widthPx=metrics?.advancePx??estimate();
      const budget=group.maxWidth*layout.width;
      const fit=Math.min(1,budget/widthPx);
      if(fit<0.65)fail(`phrase_too_wide_rephrase:${p.id}:${lang}`);
      if(fit<1){baseSize=round(baseSize*fit);styledRanges=styledRanges.map(r=>({...r,style:{...r.style,size:round(r.style.size*fit)}}));metrics=measured(value,fonts[lang],baseSize,styledRanges);widthPx=metrics?.advancePx??estimate();}
      const width=widthPx/layout.width;
      const cx=side==='left'?group.edge+width/2:side==='right'?group.edge-width/2:0.5;
      const height=(lang==='cn'?layout.cnHeightPx:layout.enHeightPx)/layout.height;
      add({id:`${p.id}_${lang}`,role:`${lang}_${side}`,text:value,sourceRef:p.sourceRef??content.sourceRef,...t,font:fonts[lang],style:{...profile.base,size:baseSize},position:{x:round(2*cx-1),y:round(1-2*(group[lang+'Top']+height/2)),estimated:true},layoutMetrics:{method:metrics?'sfnt_advance':'unmeasured_fallback',advancePx:widthPx,fitScale:fit,pixelFactor:layout.pxPerNativeSize,renderVerified:false},ranges:styledRanges,motion:{...profile.motion,entryMs:p.entryMs??profile.motion.entryMs,exitMs:p.exitMs??profile.motion.exitMs}});
    }
  }
  const covered=new Set();
  for(const cue of content.sourceCues??[]) {
    if(!text(cue.text)||!Array.isArray(cue.phraseIds)||!cue.phraseIds.length)fail('source_cue_invalid');
    const parts=cue.phraseIds.map(key=>{if(covered.has(key))fail('phrase_used_by_multiple_source_cues');covered.add(key);const p=content.phrases.find(p=>p.id===key);if(!p)fail('source_cue_phrase_missing');return p.text;});
    if(parts.join('')!==cue.text)fail('source_content_not_preserved');
  }
  if(content.sourceCues && covered.size!==phraseIds.size)fail('uncovered_source_phrases');
  if(!Array.isArray(content.titles??[])||(content.titles??[]).length>2)fail('advanced_red_supports_two_title_lines');
  (content.titles??[]).forEach((p,i)=>{
    if(!text(p.text)||!text(p.sourceRef)||!text(p.derivedFrom))fail('derived_title_source_required');
    const line=layout.titleLines[i];
    let titleSize=layout.titleSizes[i], titleMetric=measured(p.text,fonts.cn,titleSize);
    const titleBudget=layout.width*(layout.maxTitleWidth??0.8);
    const titleFit=titleMetric?Math.min(1,titleBudget/titleMetric.advancePx):1;
    if(titleFit<0.65)fail(`title_too_wide_shorten:${p.id}`);
    titleSize=round(titleSize*titleFit);titleMetric=measured(p.text,fonts.cn,titleSize);
    const lineMetric=measured(profile.titleLine.text,fonts[profile.titleLine.font],profile.titleLine.size);
    const targetLineWidth=titleMetric?Math.min(titleBudget,titleMetric.advancePx*(profile.titleLine.widthRatio??1.075)):null;
    const lineScaleX=targetLineWidth?targetLineWidth/(lineMetric.inkWidthPx||lineMetric.advancePx):line.scaleX;
    add({id:`${p.id}_rear_line`,role:`title_line_${i+1}`,text:profile.titleLine.text,sourceRef:p.sourceRef,derivedFrom:p.derivedFrom,...timing(p,content.durationMs),font:fonts[profile.titleLine.font],style:{...profile.titleLine},position:{x:layout.titles[i].x,y:line.y},ranges:[],staticScaleX:round(lineScaleX),staticScaleY:line.scaleY,layerIntent:{behindLogicalId:p.id,method:'create_before_title',requiresNativeReadback:true}});
    add({id:p.id,role:`title_${i+1}`,text:p.text,sourceRef:p.sourceRef,derivedFrom:p.derivedFrom,...timing(p,content.durationMs),font:fonts.cn,style:{...profile.title,size:titleSize,bold:true},position:layout.titles[i],ranges:[],staticScaleY:layout.titleScaleY[i]});
  });
  for(const p of content.decorations??[]) {
    if(p.kind!=='cross'||!text(p.semanticRef))fail('unsupported_or_unanchored_decoration');
    add({id:p.id,role:'cross',text:'×',sourceRef:p.semanticRef,...timing(p,content.durationMs),font:fonts[layout.cross.font],style:{...profile.title,size:layout.cross.size,bold:true,outlineWidth:0.025},position:{x:layout.cross.x,y:layout.cross.y},ranges:[]});
  }
  return compileNativeNodePlan({templateId,profile,ratio,content,bindings,nodes});
}

/** Shared compiler for observed native style builders. Does not register or execute templates. */
export function compileNativeNodePlan({templateId,profile,ratio,content,bindings={},nodes,limitations=[]}) {
  const layout=profile?.ratios?.[ratio];if(!layout||!integer(layout.width)||!integer(layout.height)||layout.width<=0||layout.height<=0)fail('unsupported_ratio');
  if(!id(templateId)||profile.id!==templateId||!text(profile.version))fail('native_profile_identity_invalid');
  if(!content||!text(content.sourceRef)||!integer(content.durationMs)||content.durationMs<=0||!Array.isArray(content.phrases)||!content.phrases.length)fail('cleaned_content_required');
  const draftRef=bindings.draftRef??content.draftRef;
  if(!text(draftRef)||(content.draftRef&&content.draftRef!==draftRef))fail('draft_ref_mismatch_or_missing');
  if(bindings.tracks?.text!==undefined&&(!integer(bindings.tracks.text)||bindings.tracks.text<0))fail('invalid_text_track');
  if(!Array.isArray(nodes)||!nodes.length)fail('nonempty_native_nodes_required');
  const hex=v=>typeof v==='string'&&/^#[0-9A-Fa-f]{6}$/.test(v);
  const bounded=(v,a,b)=>typeof v==='number'&&Number.isFinite(v)&&v>=a&&v<=b;
  const styleFields={alpha:[0,1],outlineWidth:[0,100],shadowAlpha:[0,1],shadowDistance:[0,100],shadowDiffuse:[0,0.16666667163372],letterSpacing:[-.5,5]};
  const validateStyle=style=>{
    if(!style||!bounded(style.size,0.000001,1000000)||!hex(style.color)||!hex(style.outlineColor)||!bounded(style.outlineWidth,0,100))fail('native_node_style_invalid');
    for(const [key,[lo,hi]] of Object.entries(styleFields))if(style[key]!==undefined&&!bounded(style[key],lo,hi))fail('native_style_number_invalid:'+key);
    for(const key of ['bold','italic','shadow'])if(style[key]!==undefined&&typeof style[key]!=='boolean')fail('native_style_boolean_invalid:'+key);
    if(style.alignment!==undefined&&(!integer(style.alignment)||style.alignment<0))fail('native_alignment_invalid');
    for(const key of ['fixedWidthPx','fixedHeightPx'])if(style[key]!==undefined&&(!integer(style[key])||style[key]<-1||style[key]>1000000))fail('native_fixed_size_invalid');
    if(style.shadowColor!==undefined&&!hex(style.shadowColor))fail('native_shadow_color_invalid');
    const bg=style.background;
    if(bg!==undefined&&bg!==false){
      if(!bg||typeof bg!=='object'||Array.isArray(bg)||Object.keys(bg).some(k=>!['enabled','color','alpha','radius','style','width','height','xOffset','yOffset'].includes(k)))fail('native_background_invalid');
      if(bg.enabled!==undefined&&typeof bg.enabled!=='boolean')fail('native_background_enabled_invalid');
      if(bg.color!==undefined&&!hex(bg.color))fail('native_background_color_invalid');
      if(bg.style!==undefined&&!['square','wrap',1,2,'1','2'].includes(bg.style))fail('native_background_style_invalid');
      for(const key of ['alpha','radius','width','height','xOffset','yOffset'])if(bg[key]!==undefined&&!bounded(bg[key],key.endsWith('Offset')?-1:0,1))fail('native_background_value_invalid:'+key);
    }
  };
  const seen=new Set();
  for(const node of nodes) {
    if(!id(node.id)||seen.has(node.id))fail('duplicate_or_invalid_logical_id');seen.add(node.id);
    if(!text(node.text)||!text(node.sourceRef)||!/^vimo:\/\/[0-9]+$/.test(node.font??''))fail('native_node_text_source_font_invalid');
    const window=timing({...node,endMs:node.endMs??node.startMs+node.durationMs},content.durationMs);
    if(!integer(node.durationMs)||node.durationMs!==window.durationMs)fail('native_node_duration_mismatch');
    if(!node.position||!bounded(node.position.x,-2,2)||!bounded(node.position.y,-2,2))fail('native_node_position_invalid');
    validateStyle(node.style);
    if(!Array.isArray(node.ranges))fail('native_node_ranges_required');
    const ranges=node.ranges.map(r=>{const checked=validateRange(node.text,r);validateStyle(r.style);return checked;}).sort((a,b)=>a.start-b.start);
    if(ranges.some((r,i)=>i&&r.start<ranges[i-1].end))fail('overlapping_keyword_ranges');
  }
  const phrases=new Map();
  const policy={phrases:'input',titles:'input',...profile.timingPolicy};
  if(!['input','speech'].includes(policy.phrases)||!['input','full_draft'].includes(policy.titles))fail('native_timing_policy_invalid');
  const languages=profile.languages;
  if(languages!==undefined&&(!Array.isArray(languages)||!languages.length||new Set(languages).size!==languages.length||languages.some(v=>!['cn','en'].includes(v))))fail('native_profile_languages_invalid');
  for(const phrase of content.phrases) {
    if(!id(phrase.id)||phrases.has(phrase.id)||!text(phrase.text))fail('invalid_or_duplicate_phrase');phrases.set(phrase.id,phrase);timing(phrase,content.durationMs);
    if(phrase.translation!==undefined&&!text(phrase.translation))fail('translation_must_be_complete_text');
    let displayStart=phrase.startMs,displayEnd=phrase.endMs;
    if(policy.phrases==='speech'&&(phrase.speechStartMs!==undefined||phrase.speechEndMs!==undefined)) {
      const speech=timing({startMs:phrase.speechStartMs,endMs:phrase.speechEndMs},content.durationMs);displayStart=speech.startMs;displayEnd=speech.endMs;
    }
    for(const lang of languages??(phrase.translation===undefined?['cn']:['cn','en'])) {
      const expected=lang==='cn'?phrase.text:phrase.translation;if(!text(expected))fail('required_translation_missing');
      const matching=nodes.filter(n=>n.id===`${phrase.id}_${lang}`||(n.sourcePhraseId===phrase.id&&(n.language??n.lang)===lang));
      if(matching.some(n=>n.sourceTextRange!==undefined)) {
        const fragments=matching.map(n=>{
          if(!Array.isArray(n.sourceTextRange)||n.sourceTextRange.length!==2)fail('fragment_source_range_required');
          const [start,end]=n.sourceTextRange;
          validateRange(expected,{start,end,text:n.text});
          if(n.startMs!==displayStart||n.startMs+n.durationMs!==displayEnd)fail('fragment_display_window_changed');
          return{start,end};
        }).sort((a,b)=>a.start-b.start);
        let cursor=0;for(const fragment of fragments){if(fragment.start!==cursor)fail('fragment_source_gap_or_overlap');cursor=fragment.end;}
        if(cursor!==expected.length)fail('fragment_source_incomplete');
        continue;
      }
      if(!matching.length||matching.some(n=>n.text!==expected))fail('builder_missing_or_changed_phrase:'+phrase.id+':'+lang);
      const intervals=matching.map(n=>[n.startMs,n.startMs+n.durationMs]).sort((a,b)=>a[0]-b[0]);let cursor=displayStart;
      for(const [start,end] of intervals){if(start!==cursor)fail('builder_phrase_time_gap_or_overlap');cursor=end;}
      if(cursor!==displayEnd)fail('builder_phrase_display_not_preserved');
    }
  }
  const covered=new Set();
  for(const cue of content.sourceCues??[]) {
    if(!text(cue.text)||!Array.isArray(cue.phraseIds)||!cue.phraseIds.length)fail('source_cue_invalid');
    const joined=cue.phraseIds.map(key=>{if(covered.has(key))fail('phrase_used_by_multiple_source_cues');covered.add(key);if(!phrases.has(key))fail('source_cue_phrase_missing');return phrases.get(key).text;}).join('');
    if(joined!==cue.text)fail('source_content_not_preserved');
  }
  if(content.sourceCues&&covered.size!==phrases.size)fail('uncovered_source_phrases');
  for(const title of content.titles??[]){const node=nodes.find(n=>n.id===title.id);if(!text(title.sourceRef)||!text(title.derivedFrom)||!node||node.text!==title.text||node.startMs!==(policy.titles==='full_draft'?0:title.startMs)||node.startMs+node.durationMs!==(policy.titles==='full_draft'?content.durationMs:title.endMs))fail('builder_missing_or_changed_title');}
  for(const event of content.decorations??[])if(!nodes.some(n=>n.id===event.id||n.sourceEventId===event.id))fail('builder_missing_decoration');
  const ownedNativeIds=content.ownedNativeIds??bindings.ownedNativeIds??[];
  const expectedOriginalTexts=content.expectedOriginalTexts??bindings.expectedOriginalTexts??{};
  if(!Array.isArray(ownedNativeIds)||new Set(ownedNativeIds).size!==ownedNativeIds.length||ownedNativeIds.some(uid=>!id(uid)||!text(expectedOriginalTexts[uid])))fail('explicit_owned_ids_and_expected_text_required');
  const steps=[];
  for(const uid of ownedNativeIds)steps.push({id:`owned:${uid}:preflight`,kind:'verify-owned',ownedId:uid,expectedText:expectedOriginalTexts[uid],argv:command(['draft','extract','--scope','full','--ref',draftRef,'--seg-id',uid])});
  const step=(node,kind,argv,extra={})=>steps.push({id:`${node.id}:${kind}`,nodeId:node.id,kind,argv:command(argv),...extra});
  const common=node=>['--ref',draftRef,'--seg-id',`@native:${node.id}`];
  for(const node of nodes) {
    const args=['draft','text','add','--ref',draftRef,'--content',node.text,'--start',`${node.startMs}ms`,'--duration',`${node.durationMs}ms`,'--text-type','text'];
    if(bindings.tracks?.text!==undefined)args.push('--track',String(bindings.tracks.text));
    step(node,'add',args);
    step(node,'verify-content',['draft','extract','--scope','full',...common(node)]);
    const s=node.style;
    const background=s.background;
    const backgroundFlags=!background||background.enabled===false?['--no-background']:['--background',...Object.entries({color:'color',alpha:'alpha',radius:'radius',style:'style',width:'width',height:'height',xOffset:'x-offset',yOffset:'y-offset'}).flatMap(([key,flag])=>background[key]===undefined?[]:[`--background-${flag}`,String(background[key])])];
    const optionalStyleFlags=[...s.italic===undefined?[]:['--italic',String(s.italic)],...s.alpha===undefined?[]:['--alpha',String(s.alpha)],...s.letterSpacing===undefined?[]:['--letter-spacing',String(s.letterSpacing)],...s.fixedWidthPx===undefined?[]:['--fixed-width',`${s.fixedWidthPx}px`],...s.fixedHeightPx===undefined?[]:['--fixed-height',`${s.fixedHeightPx}px`]];
    step(node,'base-style',['draft','text','style',...common(node),'--font',node.font,'--size',String(s.size),'--color',s.color,'--outline-color',s.outlineColor,'--outline-width',String(s.outlineWidth),'--bold',String(s.bold??false),'--shadow',String(s.shadow??true),'--shadow-color',s.shadowColor??'#000000','--shadow-alpha',String(s.shadowAlpha??0.65),'--shadow-distance',String(s.shadowDistance??1),'--shadow-diffuse',String(s.shadowDiffuse??0.008),...backgroundFlags,'--alignment',String(s.alignment??1),...optionalStyleFlags]);
    step(node,'position',['draft','text','translate',...common(node),'--x',String(node.position.x),'--y',String(node.position.y)]);
    node.ranges.forEach((r,i)=>step(node,`range-${i}`,['draft','text','style',...common(node),'--range',`${r.start},${r.end}`,'--size',String(r.style.size),'--color',r.style.color,'--bold',String(r.style.bold??true),...(r.style.italic===undefined?[]:['--italic',String(r.style.italic)]),'--outline-color',r.style.outlineColor,'--outline-width',String(r.style.outlineWidth)]));
    if(node.motion) {
      if(!integer(node.motion.entryMs)||!integer(node.motion.exitMs)||node.motion.entryMs<0||node.motion.exitMs<0)fail('motion_duration_invalid');
      const properties=node.motion.properties??['opacity','scale-x','scale-y'];
      if(!Array.isArray(properties)||new Set(properties).size!==properties.length||properties.some(p=>!['opacity','scale-x','scale-y'].includes(p)))fail('unsupported_motion_properties');
      if(properties.some(p=>p.startsWith('scale'))&&(!Number.isFinite(node.motion.entryScale)||node.motion.entryScale<=0))fail('invalid_motion_scale');
      for(const property of properties)step(node,`keyframe-${property}`,['draft','keyframe','add',...common(node),'--animated-property',property,'--points','@motion','--curve',node.motion.curve],{property,motion:node.motion});
    } else {
      if(node.staticOpacity!==undefined){if(!Number.isFinite(node.staticOpacity)||node.staticOpacity<0||node.staticOpacity>1)fail('invalid_static_opacity');step(node,'keyframe-opacity',['draft','keyframe','add',...common(node),'--animated-property','opacity','--points',`0ms:${round(node.staticOpacity*100)}%`]);}
      for(const [axis,value] of [['x',node.staticScaleX],['y',node.staticScaleY]])if(value!==undefined) {
        if(!Number.isFinite(value)||value<=0)fail('invalid_static_scale');
        step(node,`keyframe-scale-${axis}`,['draft','keyframe','add',...common(node),'--animated-property',`scale-${axis}`,'--points',`0ms:${value}x`]);
      }
    }
    step(node,'extract',['draft','extract','--scope','full',...common(node)]);
  }
  for(const uid of ownedNativeIds) {
    steps.push({id:`owned:${uid}:verify-before-remove`,kind:'verify-owned',ownedId:uid,expectedText:expectedOriginalTexts[uid],argv:command(['draft','extract','--scope','full','--ref',draftRef,'--seg-id',uid])});
  }
  for(const uid of ownedNativeIds)steps.push({id:`owned:${uid}:remove`,kind:'remove-owned',ownedId:uid,argv:command(['draft','segment','remove','--ref',draftRef,'--seg-id',uid])});
  const plan={schema:'hub-native-template-plan/v1',templateId,profileVersion:profile.version,ratio,draftRef,ownedNativeIds,expectedOriginalTexts,canvas:{width:layout.width,height:layout.height,requiredExistingRatio:ratio},contentHash:hash(content),nodes,steps,reference:profile.reference,evaluation:layout.evaluation,limitations:['Glyph advance uses supplied font tables; synthetic bold, native baseline and pixel factor still require render calibration.','Existing draft must already use the requested ratio; no main-track or canvas mutation.','Each title rear-line is created before its title; actual layer order and visible overlap still require native readback/render.','Input phrases must already have true timing and translations; no ASR or semantic generation.',...limitations],executed:false};
  return {...plan,planHash:hash(plan)};
}
function normalizeResponse(raw) {
  if(raw?.exitCode!==undefined&&(raw.exitCode!==0||raw.timedOut))fail('native_host_command_failed');
  const value=typeof raw?.stdout==='string'?JSON.parse(raw.stdout):raw;
  if(value?.err_code!==0)fail(`native_command_rejected:${value?.err_msg??'missing_success_result'}`);
  return value;
}
function motionPoints(step,durationMs) {
  const entry=Math.min(step.motion.entryMs,Math.floor(durationMs/3)),exit=Math.min(step.motion.exitMs,Math.floor(durationMs/3));
  const isAlpha=step.property==='opacity',full=isAlpha?'100%':'1x',initial=isAlpha?'0%':`${step.motion.entryScale}x`;
  const points=new Map([[0,entry?initial:full]]);
  if(entry)points.set(entry,full);
  if(exit&&isAlpha){points.set(Math.max(entry,durationMs-exit),full);points.set(durationMs,'0%');}
  return [...points].sort(([a],[b])=>a-b).map(([t,v])=>`${t.toFixed(3)}ms:${v}`).join(',');
}
/** Inject executeLyra(argv,{step,planHash}); never launches a process itself.
 * readback({plan,nativeIds,nativeTiming,extracts}) must inspect native and rendered state.
 * checkpoint: {load():state|null, save(state)} or async function(state) for save only.
 * In-flight states cannot auto-resume (uncertain add success must not duplicate layers).
 */
export async function applyNativeTemplate(plan,{executeLyra,readback,checkpoint,batched=false}={}) {
  if(typeof executeLyra!=='function'||typeof readback!=='function')fail('authorized_executor_and_readback_required');
  if(typeof batched!=='boolean')fail('batched_must_be_boolean');
  const {planHash,...body}=plan;if(plan.schema!=='hub-native-template-plan/v1'||hash(body)!==planHash)fail('native_plan_hash_mismatch');
  const loaded=typeof checkpoint?.load==='function'?await checkpoint.load():null;
  const state=loaded??{schema:'hub-native-template-checkpoint/v1',planHash,completedStepIds:[],nativeIds:{},nativeTiming:{},extracts:{},executedSteps:[],inFlight:null};
  if(state.planHash!==planHash)fail('checkpoint_plan_mismatch');
  if(state.inFlight)fail('uncertain_native_operation_requires_readback_reconciliation');
  const save=async()=>{const copy=structuredClone(state);if(typeof checkpoint==='function')await checkpoint(copy);else if(checkpoint?.save)await checkpoint.save(copy);};
  const textEdit=step=>step.kind==='base-style'||step.kind==='position'||/^range-\d+$/.test(step.kind);
  const keyframe=step=>step.kind.startsWith('keyframe-');
  const phase=step=>{
    if(step.kind==='verify-owned'&&step.id.endsWith(':preflight'))return 0;
    if(step.kind==='add')return 1;
    if(step.kind==='verify-content')return 1.5;
    if(textEdit(step))return 2;
    if(keyframe(step))return 3;
    if(step.kind==='extract')return 4;
    if(step.kind==='verify-owned')return 5;
    if(step.kind==='remove-owned')return 6;
    fail('unsupported_batched_step_kind');
  };
  // Stable phase ordering preserves line-before-title adds and style-before-range dependencies.
  const pending=plan.steps.filter(step=>!state.completedStepIds.includes(step.id));
  if(batched)pending.sort((a,b)=>phase(a)-phase(b));
  const resolveArgs=step=>{
    let args=step.argv.map(v=>v.startsWith('@native:')?state.nativeIds[v.slice(8)]??fail('native_uuid_not_bound'):v);
    if(step.motion)args=args.map(v=>v==='@motion'?motionPoints(step,state.nativeTiming[step.nodeId]?.durationMs??fail('native_duration_not_bound')):v);
    return command(args);
  };
  const withoutFlag=(args,flag)=>args.filter((_,i)=>args[i]!==flag&&args[i-1]!==flag);
  const textActions=args=>['--action',args[2],...withoutFlag(args.slice(3),'--ref')];
  const keySignature=(step,args)=>JSON.stringify({argv:withoutFlag(args,'--seg-id')});
  const target=args=>args[args.indexOf('--seg-id')+1];
  while(pending.length) {
    const first=pending[0],members=[first];let args=resolveArgs(first);
    if(batched&&textEdit(first)) {
      // Only proven text style/translate commands are folded; keyframes never enter action chains.
      if(args[0]!=='draft'||args[1]!=='text'||!['style','translate'].includes(args[2]))fail('invalid_batch_text_command');
      args=command(['draft','text','--ref',plan.draftRef,...textActions(args)]);
      for(let i=1;i<pending.length&&textEdit(pending[i]);i++) {
        const item=resolveArgs(pending[i]);
        if(item[0]!=='draft'||item[1]!=='text'||!['style','translate'].includes(item[2]))break;
        const candidate=[...args,...textActions(item)];if(nativeCommandLength(candidate)>2000)break;
        args=candidate;members.push(pending[i]);
      }
    } else if(batched&&keyframe(first)) {
      const signature=keySignature(first,args),ids=[target(args)];
      for(let i=1;i<pending.length&&phase(pending[i])===3;i++) {
        const item=resolveArgs(pending[i]);
        if(keySignature(pending[i],item)!==signature||ids.includes(target(item)))continue;
        const candidate=[...args];candidate[candidate.indexOf('--seg-id')+1]=[...ids,target(item)].join(',');
        if(nativeCommandLength(candidate)>2000)continue;
        ids.push(target(item));args=candidate;members.push(pending[i]);
      }
    } else if(batched&&first.kind==='remove-owned') {
      for(let i=1;i<pending.length&&pending[i].kind==='remove-owned';i++) {
        const item=resolveArgs(pending[i]);
        const candidate=[...args,'--seg-id',target(item)];if(nativeCommandLength(candidate)>2000)break;
        args=candidate;members.push(pending[i]);
      }
    } else if(batched&&['extract','verify-content','verify-owned'].includes(first.kind)) {
      for(let i=1;i<pending.length&&members.length<20;i++) {
        if(pending[i].kind!==first.kind||phase(pending[i])!==phase(first))break;
        const item=resolveArgs(pending[i]);
        if(JSON.stringify(withoutFlag(item,'--seg-id'))!==JSON.stringify(withoutFlag(resolveArgs(first),'--seg-id')))break;
        const candidate=[...args,'--seg-id',target(item)];if(nativeCommandLength(candidate)>2000)break;
        args=candidate;members.push(pending[i]);
      }
    }
    command(args);
    const batchId=members.map(step=>step.id).join('|');
    state.inFlight=batched?{batchId,stepIds:members.map(step=>step.id),argv:args}:first.id;
    await save();
    const result=normalizeResponse(await executeLyra(args,{step:first,steps:members,planHash,batchId}));
    // Validate every requested row before marking any member of a batch complete.
    for(const step of members) {
      if(step.kind==='add') {
        const added=result.result?.affected_segments?.filter(s=>s.operator==='add')??[];
        const ids=result.result?.segment_ids??added.map(s=>s.segment_id);
        if(ids.length!==1||typeof ids[0]!=='string'||!id(ids[0]))fail('native_add_id_ambiguous');
        const timing=added.find(s=>s.segment_id===ids[0])?.target_time_range;
        if(!timing||!Number.isFinite(timing.duration)||timing.duration<=0||!Number.isFinite(timing.start))fail('native_add_timing_missing');
        state.nativeIds[step.nodeId]=ids[0];state.nativeTiming[step.nodeId]={startMs:timing.start/1000,durationMs:Math.round(timing.duration)/1000};
      }
      if(step.kind==='verify-owned') {
        const rows=JSON.parse(result.result?.json_result??'null');
        const matches=Array.isArray(rows)?rows.filter(r=>r.id===step.ownedId):[];
        const found=matches[0];
        if(matches.length!==1||found.type!=='text'||JSON.parse(found.attributes?.content??'{}').text!==step.expectedText)fail('owned_text_readback_mismatch');
      }
      if(step.kind==='extract'||step.kind==='verify-content') {
        const rows=JSON.parse(result.result?.json_result??'null'),node=plan.nodes.find(n=>n.id===step.nodeId);
        const matches=Array.isArray(rows)?rows.filter(r=>r.id===state.nativeIds[step.nodeId]):[];
        let found=matches[0];
        if(matches.length!==1||found.type!=='text')fail('native_text_readback_mismatch');
        if(step.kind==='verify-content'&&JSON.parse(found.attributes?.content??'{}').text!==node.text) {
          // Native add can acknowledge success while silently keeping its default text.
          // Repair only the UUID just created by this plan, before any style/range commands.
          const repairArgs=command(['draft','text','content','--ref',plan.draftRef,'--seg-id',state.nativeIds[step.nodeId],'--content',node.text]);
          const extractArgs=command(['draft','extract','--scope','full','--ref',plan.draftRef,'--seg-id',state.nativeIds[step.nodeId]]);
          for(const [kind,argv] of [['repair-content',repairArgs],['verify-repaired-content',extractArgs]]) {
            state.inFlight={operation:kind,stepIds:[step.id],argv};await save();
            const auxiliary=normalizeResponse(await executeLyra(argv,{step,steps:[step],planHash,kind}));
            state.auxiliaryExecutions??=[];
            state.auxiliaryExecutions.push({id:`${step.id}:${kind}`,kind,argv,result:auxiliary});await save();
            if(kind==='verify-repaired-content') {
              const repairedRows=JSON.parse(auxiliary.result?.json_result??'null');
              const repaired=Array.isArray(repairedRows)?repairedRows.filter(r=>r.id===state.nativeIds[step.nodeId]):[];
              if(repaired.length!==1||repaired[0].type!=='text')fail('native_content_repair_readback_mismatch');
              found=repaired[0];
            }
          }
          if(JSON.parse(found.attributes?.content??'{}').text!==node.text)fail('native_content_repair_readback_mismatch');
          state.inFlight=batched?{batchId,stepIds:members.map(s=>s.id),argv:args}:first.id;await save();
        }
        if(JSON.parse(found.attributes?.content??'{}').text!==node.text)fail('native_text_readback_mismatch');
        if(step.kind==='extract')state.extracts[step.nodeId]=found;
      }
    }
    for(const step of members) {
      state.executedSteps??=[];state.executedSteps.push({id:step.id,kind:step.kind,argv:args,result,...(batched?{batchId,batchStepIds:members.map(s=>s.id)}:{})});
      state.completedStepIds.push(step.id);
      pending.splice(pending.indexOf(step),1);
    }
    state.inFlight=null;await save();
  }
  const verification=await readback({plan,nativeIds:structuredClone(state.nativeIds),nativeTiming:structuredClone(state.nativeTiming),extracts:structuredClone(state.extracts)});
  const readbackFailed=verification?.ok===false||verification?.passed===false||['failed','rejected','blocked'].includes(verification?.status)||verification?.structure_status==='failed'||(Array.isArray(verification?.checks)&&verification.checks.some(c=>c.status==='failed'||c.passed===false));
  state.verification=verification;state.readbackFailed=readbackFailed;await save();
  return {schema:'hub-native-template-apply-result/v1',status:readbackFailed?'failed':'applied',...(readbackFailed?{reason:'native_readback_failed'}:{}),executed:true,planHash,nativeIds:state.nativeIds,bindings:{nativeIds:state.nativeIds,nativeTiming:state.nativeTiming},executedSteps:state.executedSteps,auxiliaryExecutions:state.auxiliaryExecutions??[],readbackEvidence:{extracts:state.extracts,verification},render:'pending',completedSteps:state.completedStepIds.length,verification,evaluation:'pending',liveVerified:false};
}
