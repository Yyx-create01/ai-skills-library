import {cardContext,fail} from './observed-card-support.mjs';
/** Keyword-led plain/paper adaptation, not recovered Kaipai trigger logic. */
export function buildNativeElegantChinese(input={}){
 const c=cardContext(input,'kaipai_elegant_chinese'),{profile}=input;
 if((c.content.decorations??[]).length)fail('elegant_chinese_unbound_decoration');
 const groups=c.pairs(),automatic=c.phrases.filter(x=>x.p.presentationRole===undefined);
 const defaults=new Map(automatic.map(x=>[x.p.id,x.keywords.length?'cn_paper':'cn_plain']));
 // Homogeneous multi-cue inputs still show the two observed states. Explicit roles win.
 if(automatic.length>=2&&new Set(defaults.values()).size===1)for(const [i,x] of automatic.entries())if(i%2)defaults.set(x.p.id,defaults.get(automatic[0].p.id)==='cn_paper'?'cn_plain':'cn_paper');
 for(const group of groups){
  if(group.length!==1)fail('elegant_chinese_center_overlap_requires_sequential_input');
  const item=group[0],role=item.p.presentationRole??defaults.get(item.p.id);
  if(!['cn_plain','cn_paper'].includes(role))fail('elegant_chinese_explicit_plain_or_paper_required');
  const style=role==='cn_paper'?{...profile.paperText,background:{...profile.paper}}:profile.base;
  const node=c.makePhrase(item,role,c.layout.roles[role],style);
  // Whole card appears at its supplied cue boundary. No invented fade or reveal timings.
  node.ranges=node.ranges.map(r=>({...r,style:{...r.style,...style,size:r.style.size}}));
  node.roleProvenance=item.p.presentationRole?'explicit_input_role':'keyword_then_uniform_sequence_fallback_heuristic_pending_visual_evaluation';c.add(node);
 }
 (c.content.titles??[]).forEach((t,i)=>c.add(c.title(t,i,i?profile.secondaryTitle:profile.primaryTitle)));
 return{nodes:c.nodes,limitations:c.limitations};
}
