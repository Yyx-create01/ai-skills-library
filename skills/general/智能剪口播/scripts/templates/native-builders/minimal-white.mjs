import {cardContext,fail} from './observed-card-support.mjs';
/** Black upper card + later lower-right underlined text. Input display intervals
 * supply the real group hold; no sentence splitting, synthesized hold or deletion.
 * Optional presentationRole cn_box/cn_underlined/cn_plain applies to isolated cues.
 */
export function buildNativeMinimalWhite(input={}){
 const c=cardContext(input,'kaipai_minimal_white'),{profile}=input;
 if((c.content.decorations??[]).length)fail('minimal_white_external_decoration_unsupported');
 for(const group of c.pairs())for(const [i,item] of group.entries()){
  const role=item.p.presentationRole??(i?'cn_underlined':'cn_box');
  if(!['cn_box','cn_underlined','cn_plain'].includes(role))fail('minimal_white_role_invalid');
  if(group.length===2&&role!==(i?'cn_underlined':'cn_box'))fail('minimal_white_pair_requires_box_then_underlined');
  const style={...profile.base,...(role==='cn_box'?{background:{...profile.box}}:{})};
  const n=c.makePhrase(item,role,c.layout.roles[role],style);
  // Linear opacity is an explicit initial estimate; there is no claimed sampled curve.
  n.motion={...profile.motion,entryMs:Math.min(profile.motion.entryMs,Math.floor(n.durationMs/3)),exitMs:Math.min(profile.motion.exitMs,Math.floor(n.durationMs/3))};
  c.add(n);
  if(role==='cn_underlined'){
   const line=c.lineFor(n,{id:n.id+'_underline',role:'caption_underline',color:profile.base.color,offsetPx:c.layout.underline.offsetPx,scaleY:c.layout.underline.scaleY});
   // The scaled line uses static geometry; shared compiler currently selects
   // motion OR static scale. Its exact input window is retained and fade mismatch
   // is explicitly listed in the profile limitations.
   c.add(line);
  }
 }
 (c.content.titles??[]).forEach((t,i)=>c.add(c.title(t,i,i===0?profile.primaryTitle:profile.secondaryTitle)));
 return{nodes:c.nodes,limitations:c.limitations};
}
