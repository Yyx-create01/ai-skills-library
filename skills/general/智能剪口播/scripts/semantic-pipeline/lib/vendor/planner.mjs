import { createHash } from 'node:crypto';
import { parseCanonicalXml, descendants } from './xml-read.mjs';

export const SCHEMA = 'hub-caption-template/v1';
const ID = /^[A-Za-z_][A-Za-z0-9_-]{0,95}$/;
const COLOR = /^#[0-9a-fA-F]{6}$/;
const STYLE = ['size','color','font','font_ref','text_curve_angle','text_bold','text_italic','text_underline','text_alpha','letter_spacing','line_spacing','text_alignment','text_typesetting','text_outline_width','text_outline_color','text_shadow','text_shadow_color','text_shadow_alpha','text_shadow_smoothing','text_shadow_distance','text_shadow_angle'];
const TRANSFORM = ['justify-self','align-self','padding-top','padding-right','padding-bottom','padding-left','offset_x','offset_y','max_width','max_height','overflow','rotation','layout','x','y','scale'];
const KF = ['time','x','y','scale','rotation','alpha'];
const types = ['in','out','loop','group','caption'];
function fail(code, at) { throw new Error(`${code}${at ? ': ' + at : ''}`); }
function object(v, at) { if (!v || typeof v !== 'object' || Array.isArray(v)) fail('expected_object', at); }
function keys(v, allow, at) { object(v, at); for (const k of Object.keys(v)) if (!allow.includes(k)) fail('unsupported_field', `${at}.${k}`); }
function nonempty(v, at) { if (typeof v !== 'string' || !v.trim()) fail('missing_value', at); }
function id(v, at) { if (typeof v !== 'string' || !ID.test(v)) fail('invalid_identifier', at); }
function number(v, at, min = -Infinity, max = Infinity) { if (typeof v !== 'number' || !Number.isFinite(v) || v < min || v > max) fail('invalid_number', at); }
function integer(v, at, min = 0) { number(v, at, min); if (!Number.isSafeInteger(v)) fail('invalid_integer', at); }
function one(v, options, at) { if (!options.includes(v)) fail('invalid_enum', at); }
function percent(v, at, negative = false) { if (typeof v !== 'string' || !(negative ? /^-?\d+(\.\d+)?%$/ : /^\d+(\.\d+)?%$/).test(v) || Math.abs(parseFloat(v)) > 100) fail('invalid_percentage', at); }
const attr = o => Object.entries(o).map(([k,v]) => ` ${k}="${escapeXml(String(v))}"`).join('');
export const escapeXml = s => s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&apos;');
const element = (tag, attrs, body = '') => `<${tag}${attr(attrs)}>${body}</${tag}>`;
export const sha256 = s => createHash('sha256').update(s).digest('hex');
const keyframeState = k => JSON.stringify(Object.fromEntries(Object.entries(k).filter(([field]) => field !== 'time').sort(([a],[b]) => a.localeCompare(b))));

export function validateTemplate(t, { allowSynthetic = false } = {}) {
  keys(t, ['schema','id','name','reference','subtitle','ratios','resources','animations','keyframes','keywordStyle','limitations'], 'template');
  if (t.limitations !== undefined && (!Array.isArray(t.limitations) || t.limitations.some(s => typeof s !== 'string'))) fail('invalid_limitations');
  if (t.schema !== SCHEMA) fail('invalid_schema'); id(t.id, 'id'); nonempty(t.name, 'name');
  if (!t.reference) fail('missing_reference');
  keys(t.reference, ['kind','product','templateId','templateName','evidence','observedBehaviors'], 'reference');
  if (t.reference.kind === 'synthetic') { if (!allowSynthetic) fail('synthetic_not_a_real_template'); }
  else if (t.reference.kind !== 'observed' || t.reference.product !== '开拍') fail('missing_reference');
  if (!t.reference.templateId && !t.reference.templateName) fail('missing_reference');
  if (!Array.isArray(t.reference.evidence) || !t.reference.evidence.length) fail('missing_reference');
  for (const e of t.reference.evidence) { keys(e,['ref','time_ms','description'],'reference.evidence'); nonempty(e.ref,'reference.evidence.ref'); nonempty(e.description,'reference.evidence.description'); if (e.time_ms !== undefined) integer(e.time_ms,'reference.evidence.time_ms'); }
  if (!Array.isArray(t.reference.observedBehaviors) || !t.reference.observedBehaviors.length) fail('missing_behavior_analysis');
  t.reference.observedBehaviors.forEach((v,i) => nonempty(v, `observedBehaviors[${i}]`));
  keys(t.subtitle,['mode','templateSlot'],'subtitle'); one(t.subtitle.mode,['plain','template'],'subtitle.mode');
  if (t.subtitle.mode === 'template') nonempty(t.subtitle.templateSlot,'subtitle.templateSlot');
  else if (t.subtitle.templateSlot !== undefined) fail('template_slot_on_plain');
  object(t.resources, 'resources');
  for (const [slot, r] of Object.entries(t.resources)) { id(slot,'resource_slot'); keys(r,['asset_type','purpose','animation_type'],'resource'); one(r.asset_type,['font','subtitle_template','anim_text'],'resource.asset_type'); nonempty(r.purpose,'resource.purpose'); if (r.asset_type === 'anim_text') one(r.animation_type,types,'resource.animation_type'); else if (r.animation_type !== undefined) fail('animation_type_on_non_animation'); }
  const requireSlot = (slot, type) => { if (!t.resources[slot] || t.resources[slot].asset_type !== type) fail('invalid_resource_slot',slot); };
  if (t.subtitle.mode === 'template') requireSlot(t.subtitle.templateSlot,'subtitle_template');
  keys(t.ratios,['9:16','16:9','3:4'],'ratios');
  for (const ratio of ['9:16','16:9',...(t.ratios['3:4']?['3:4']:[])]) {
    const r = t.ratios[ratio]; keys(r,['width','height','style','transform'],'ratios.' + ratio);
    integer(r.width,'width',1); integer(r.height,'height',1);
    const [w,h] = ratio.split(':').map(Number); if (r.width*h !== r.height*w) fail('aspect_ratio_mismatch',ratio);
    keys(r.style,STYLE,'style');
    if (t.subtitle.mode === 'plain') number(r.style.size,'style.size',0.01);
    // Template local overrides and host layout styles follow the same native split.
    for (const [k,v] of Object.entries(r.style)) {
      if (k === 'font' || k === 'font_ref') requireSlot(v,'font');
      else if (k.endsWith('color') || k === 'color') { if (!COLOR.test(v)) fail('invalid_color',k); }
      else if (['text_bold','text_italic','text_underline','text_shadow'].includes(k)) one(v,[0,1],k);
      else if (k === 'text_alignment') one(v,['left','center','right','top','bottom'],k);
      else if (k === 'text_typesetting') one(v,['horizontal','vertical'],k);
      else number(v,k, ['size','text_outline_width'].includes(k) ? 0.01 : k === 'text_alpha' ? 0 : -Infinity, k === 'text_alpha' ? 1 : Infinity);
    }
    if (r.style.font !== undefined && r.style.font_ref !== undefined) fail('conflicting_font_fields');
    nativeStyle(r.style, Object.fromEntries(Object.keys(t.resources).map(k=>[k,k])));
    if (r.style.text_alignment !== undefined && r.style.text_typesetting !== undefined) one(r.style.text_alignment,r.style.text_typesetting === 'horizontal' ? ['left','center','right'] : ['top','center','bottom'],'text_alignment_for_typesetting');
    validateTransform(r.transform,t.subtitle.mode);
  }
  if (t.keywordStyle !== undefined) { keys(t.keywordStyle,['color','bold'],'keywordStyle'); if (!COLOR.test(t.keywordStyle.color) || typeof t.keywordStyle.bold !== 'boolean') fail('invalid_keyword_style'); }
  if (t.animations !== undefined && !Array.isArray(t.animations)) fail('invalid_animations');
  const seen = new Set();
  for (const a of t.animations ?? []) {
    keys(a,['slot','animation_type','duration_ms'],'animation'); requireSlot(a.slot,'anim_text'); one(a.animation_type,types,'animation_type');
    if (t.resources[a.slot].animation_type !== a.animation_type || seen.has(a.animation_type)) fail('animation_binding_conflict'); seen.add(a.animation_type); integer(a.duration_ms,'animation.duration_ms',1);
  }
  if (t.keyframes !== undefined) fail('native_keyframes_not_supported');
  return { status:'valid_configuration_only', template_id:t.id, reference_kind:t.reference.kind, live_verified:false, evaluation:'incomplete' };
}

function validateTransform(tr, mode) {
  keys(tr,TRANSFORM,'transform');
  const absolute = tr.layout === 'absolute';
  if (tr.layout !== undefined && !absolute) fail('invalid_layout');
  if (absolute) {
    if ('x' in tr) number(tr.x,'transform.x',-1,1); if ('y' in tr) number(tr.y,'transform.y',-1,1);
    if (Object.keys(tr).some(k => !['layout','x','y','rotation','scale'].includes(k))) fail('mixed_layout');
  } else {
    if ('x' in tr || 'y' in tr) fail('absolute_layout_required');
    one(tr['justify-self'],['start','center','end'],'justify-self'); one(tr['align-self'],['start','center','end'],'align-self');
    for (const [axis, start, end, offset, max] of [['justify-self','padding-left','padding-right','offset_x','max_width'],['align-self','padding-top','padding-bottom','offset_y','max_height']]) {
      for (const f of [start,end,max]) if (f in tr) { percent(tr[f],f); if (f === max && parseFloat(tr[f]) <= 0) fail('positive_maximum_required'); }
      if (offset in tr) percent(tr[offset],offset,true);
      if ((start in tr && tr[axis] !== 'start') || (end in tr && tr[axis] !== 'end')) fail('padding_anchor_conflict');
      if (max in tr && start in tr && end in tr) fail('maximum_padding_conflict');
    }
    if ('overflow' in tr) { one(tr.overflow,['wrap','scale-down'],'overflow'); if (tr.overflow === 'wrap' && !('max_width' in tr && 'max_height' in tr)) fail('wrap_requires_both_maxima_in_prototype'); }
  }
  if ('rotation' in tr) number(tr.rotation,'rotation');
  if ('scale' in tr) { if (mode === 'plain') fail('plain_subtitle_scaling_not_supported'); number(tr.scale,'scale',0.001); }
}

// `font` remains a legacy configuration slot alias; it is never emitted as XML.
export function nativeStyle(style, refs, currentHost = {}) {
  const host = {}, sub = {};
  const hostFields = new Set(['letter_spacing','line_spacing','text_alignment','text_typesetting','text_curve_angle','text_shadow','text_shadow_color','text_shadow_alpha','text_shadow_smoothing','text_shadow_distance','text_shadow_angle']);
  for (const [key,value] of Object.entries(style)) {
    if (key === 'font' || key === 'font_ref') {
      if (host.font_ref !== undefined || !refs[value]) fail('missing_or_conflicting_font_binding');
      host.font_ref = refs[value];
    } else (hostFields.has(key) ? host : sub)[key] = value;
  }
  const typesetting = host.text_typesetting ?? currentHost.text_typesetting ?? 'horizontal';
  const alignment = host.text_alignment ?? currentHost.text_alignment;
  if (alignment !== undefined) one(alignment, typesetting === 'vertical' ? ['top','center','bottom'] : ['left','center','right'], 'native_text_alignment_for_typesetting');
  if (sub.text_underline === 1 && Number(host.text_curve_angle ?? currentHost.text_curve_angle ?? 0) !== 0) fail('underline_curve_conflict');
  if (host.text_shadow === 1 || host.text_shadow_distance !== undefined || host.text_shadow_angle !== undefined) {
    host.text_shadow_distance ??= Number(currentHost.text_shadow_distance ?? 8);
    host.text_shadow_angle ??= Number(currentHost.text_shadow_angle ?? -45);
  }
  return {host,sub};
}

// Normalized slot evidence must come from the actual resource metadata/Materials
// artifact. This prototype emits one nonempty slot and rejects every multi-slot
// resource instead of accidentally retaining any unprovided default captions.
export function requireSingleTemplateSlot(resource, text) {
  const count = resource?.metadata?.text_template_slot_count;
  const evidence = resource?.template_slot_evidence;
  if (!Number.isSafeInteger(count) || count < 1 || !evidence || evidence.addressing !== 'index'
      || evidence.resource_ref !== resource.blueprint_ref || typeof evidence.source_ref !== 'string' || !evidence.source_ref.trim()
      || !Array.isArray(evidence.defaults) || evidence.defaults.length !== count || evidence.defaults.some(v=>typeof v !== 'string')) fail('template_slot_metadata_and_defaults_required');
  if (count !== 1) fail('template_slot_coverage_unsupported');
  if (typeof text !== 'string' || !text.trim()) fail('template_default_fallback_forbidden');
  return {count,source_ref:evidence.source_ref,defaults:evidence.defaults};
}

// Input is a frozen, cleaned draft XML plus exact cue assertions. No ASR is invented here.
export function plan(t, input, canonicalXml, bindings, options = {}) {
  const validation = validateTemplate(t,options);
  keys(input,['schema','canonical_draft_ref','canonical_xml_sha256','cleanup_result_ref','ratio','cues'],'input');
  if (input.schema !== 'hub-cleaned-caption-input/v1') fail('invalid_input_schema');
  nonempty(input.canonical_draft_ref,'canonical_draft_ref'); nonempty(input.cleanup_result_ref,'cleanup_result_ref');
  if (input.canonical_xml_sha256 !== sha256(canonicalXml)) fail('stale_or_wrong_snapshot');
  one(input.ratio,['9:16','16:9','3:4'],'ratio');
  if (!Array.isArray(input.cues) || !input.cues.length) fail('missing_real_subtitles');
  const root = parseCanonicalXml(canonicalXml), nodes = descendants(root,'subtitle'), byId = new Map();
  // Duplicate IDs anywhere make precise Selection unsafe.
  const allIds = new Set();
  const inspect = n => { if (n.attrs.id) { if (allIds.has(n.attrs.id)) fail('duplicate_draft_id',n.attrs.id); allIds.add(n.attrs.id); } n.children.forEach(inspect); }; inspect(root);
  for (const n of nodes) byId.set(n.attrs.id,n);
  keys(bindings,['schema','source_ref','resolved_resources','slots'],'bindings');
  if (bindings.schema !== 'hub-template-resource-bindings/v1') fail('invalid_bindings_schema'); nonempty(bindings.source_ref,'bindings.source_ref');
  object(bindings.slots,'bindings.slots'); if (!Array.isArray(bindings.resolved_resources)) fail('missing_resource_resolution');
  const resolved = new Map(); for (const r of bindings.resolved_resources) { nonempty(r.blueprint_ref,'blueprint_ref'); if (resolved.has(r.blueprint_ref)) fail('duplicate_resource_ref'); resolved.set(r.blueprint_ref,r); }
  for (const [slot, spec] of Object.entries(t.resources)) {
    const ref = bindings.slots[slot], r = resolved.get(ref); if (!r || r.asset_type !== spec.asset_type) fail('missing_bound_resource',slot);
    id(ref,'blueprint_ref');
    if (spec.asset_type === 'anim_text' && r.animation_type !== spec.animation_type) fail('unverified_animation_type',slot);
  }
  const refs = bindings.slots, ratio = t.ratios[input.ratio], statements = [], targeted = new Set(), actions = [];
  const select = selector => `draft.select(${JSON.stringify(selector)})`;
  const replaceChild = (node, tag, xml) => {
    const found = node.children.filter(n => n.tag === tag);
    if (found.length > 1) fail('ambiguous_subtitle_child',`${node.attrs.id}.${tag}`);
    statements.push(found.length ? `${select(`#${node.attrs.id} > ${tag}`)}.replaceWithXml(${JSON.stringify(xml)});` : `${select(`#${node.attrs.id}`)}.appendXml(${JSON.stringify(xml)});`);
  };
  if (root.attrs.width !== String(ratio.width) || root.attrs.height !== String(ratio.height)) statements.push(`${select('draft')}.attr("width", "${ratio.width}").attr("height", "${ratio.height}");`);
  for (const cue of input.cues) {
    keys(cue,['id','text','duration_ms','keywords'],'cue'); id(cue.id,'cue.id'); nonempty(cue.text,'cue.text'); integer(cue.duration_ms,'cue.duration_ms',1);
    if (targeted.has(cue.id)) fail('duplicate_cue_id'); targeted.add(cue.id);
    const node = byId.get(cue.id); if (!node) fail('subtitle_not_in_snapshot',cue.id);
    const contents = node.children.filter(n => n.tag === 'content');
    if (contents.length !== 1 || contents[0].children.some(n => n.tag !== 'sub') || !contents[0].children.length) fail('unsupported_subtitle_content',cue.id);
    const subs = contents[0].children;
    // First implementation preserves one real input slot; multiline requires runtime layout-probe integration.
    if (subs.length !== 1) fail('multiline_probe_required',cue.id);
    if (subs.map(s => s.attrs.text ?? '').join('') !== cue.text) fail('subtitle_text_mismatch',cue.id);
    const times = node.children.filter(n => n.tag === 'time');
    if (times.length !== 1 || Number(times[0].attrs.duration) !== cue.duration_ms) fail('canonical_duration_required',cue.id);
    const currentTemplates = node.children.filter(n => n.tag === 'template');
    if (currentTemplates.length > 1) fail('ambiguous_template');
    if (t.subtitle.mode === 'plain' && currentTemplates.length) fail('template_removal_not_supported');
    const {host:hostStyle,sub:subStyle}=nativeStyle(ratio.style,refs,node.attrs);
    if (['text_bold','text_italic','text_underline'].some(k => k in subStyle) && ('range_start' in subs[0].attrs || 'range_end' in subs[0].attrs)) fail('existing_rich_text_range_requires_explicit_plan',cue.id);
    if (t.subtitle.mode === 'template') {
      requireSingleTemplateSlot(resolved.get(refs[t.subtitle.templateSlot]),cue.text);
      replaceChild(node,'template',element('template',{ref:refs[t.subtitle.templateSlot]}));
    }
    if(Object.keys(hostStyle).length) statements.push(`${select(`#${cue.id}`)}${Object.entries(hostStyle).map(([k,v])=>`.attr(${JSON.stringify(k)}, ${JSON.stringify(String(v))})`).join('')};`);
    if(Object.keys(subStyle).length) statements.push(`${select(`#${cue.id} > content > sub`)}${Object.entries(subStyle).map(([k,v])=>`.attr(${JSON.stringify(k)}, ${JSON.stringify(String(v))})`).join('')};`);
    const priorTransforms=node.children.filter(n=>n.tag==='transform');
    if(priorTransforms.length>1) fail('ambiguous_subtitle_child',`${cue.id}.transform`);
    const targetTransform={...ratio.transform};
    for(const property of ['rotation',...(t.subtitle.mode==='template'?['scale']:[])]) {
      if(!(property in targetTransform)&&priorTransforms[0]?.attrs[property]!==undefined) {
        const value=Number(priorTransforms[0].attrs[property]);number(value,'existing_transform.'+property,property==='scale'?0.001:-Infinity);targetTransform[property]=value;
      }
    }
    replaceChild(node,'transform',element('transform',targetTransform));
    if (t.animations !== undefined) {
      if (node.children.some(n => n.tag === 'animation')) statements.push(`draft.selectAll(${JSON.stringify(`#${cue.id} > animation`)}).remove();`);
      let inOut = 0;
      const aRefs = new Set();
      for (const a of t.animations) {
        if (a.duration_ms > cue.duration_ms) fail('animation_exceeds_subtitle',cue.id);
        if (a.animation_type === 'in' || a.animation_type === 'out') inOut += a.duration_ms;
        const ref = refs[a.slot]; if (aRefs.has(ref)) fail('animation_resource_reused_for_multiple_types'); aRefs.add(ref);
        statements.push(`${select(`#${cue.id}`)}.appendXml(${JSON.stringify(element('animation',{ref,animation_type:a.animation_type,duration:a.duration_ms}))});`);
      }
      if (inOut > cue.duration_ms) fail('in_out_animation_overlap',cue.id);
      if (t.animations.length && node.children.some(n => n.tag === 'keyframes')) fail('existing_keyframes_conflict',cue.id);
    }
    if (cue.keywords !== undefined) {
      if (!t.keywordStyle || !Array.isArray(cue.keywords)) fail('keyword_style_or_list_missing');
      const currentKeywords = node.children.filter(n => n.tag === 'keyword');
      if (currentKeywords.length) fail('existing_keywords_require_explicit_reset',cue.id);
      const ranges = [];
      for (const kw of cue.keywords) {
        keys(kw,['text','occurrence'],'keyword'); nonempty(kw.text,'keyword.text'); integer(kw.occurrence,'keyword.occurrence',1);
        let at = -1, search = 0;
        for (let n = 0; n < kw.occurrence; n++) { at = cue.text.indexOf(kw.text, search); if (at < 0) fail('keyword_not_in_final_text',cue.id); search = at + kw.text.length; }
        const end = at + kw.text.length; if (ranges.some(([a,b]) => at < b && end > a)) fail('overlapping_keywords'); ranges.push([at,end]);
        statements.push(`${select(`#${cue.id}`)}.appendXml(${JSON.stringify(element('keyword',{...kw,...t.keywordStyle}))});`);
      }
    }
    actions.push({subtitle_id:cue.id, text:cue.text, duration_ms:cue.duration_ms, preserves_text_and_time:true});
  }
  const expression = statements.join('\n');
  if (statements.length > 1000 || Buffer.byteLength(expression) > 1048576) fail('selection_limit_exceeded');
  const synthetic = t.reference.kind === 'synthetic';
  return {
    schema:'hub-caption-template-plan/v1', status:synthetic ? 'synthetic_static_plan_only' : 'ready_for_host_validation', template_id:t.id,
    evaluation:'incomplete', live_verified:false, source_validation:validation,
    preconditions:{canonical_draft_ref:input.canonical_draft_ref,canonical_xml_sha256:input.canonical_xml_sha256,cleanup_result_ref:input.cleanup_result_ref,resource_resolution_ref:bindings.source_ref,refresh_snapshot_before_apply:true},
    canvas_request:{ratio:input.ratio,width:ratio.width,height:ratio.height},
    selection_expression:expression, actions,
    execution:{allowed_entry:'Hub DraftEditing({selection_expression})', executed:false, ...(synthetic ? {do_not_apply:true} : {})},
    limitations:[...(t.limitations ?? []),'Only one-slot existing subtitles supported in this prototype; no ASR, resegmentation, translation, multiline probe or title insertion.','No direct CLI execution, generated_edit_ref fabrication, draft JSON writes, rendering, or host capability verification.','Static checks cannot prove material provenance, layout visibility, rendering equivalence or official host acceptance.'],
    required_followup:['Official Hub validates current draft and bound resources','DraftEditing plan/apply and canonical readback','Render both ratios and compare reference motion','Hub editing-review with actual artifact refs'],
  };
}
