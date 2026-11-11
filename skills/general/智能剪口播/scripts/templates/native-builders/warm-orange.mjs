import {cardContext,fail,validText} from './observed-card-support.mjs';
/** Real warm-orange card grammar. Optional phrase.presentationRole: cn_center,
 * cn_punch, cn_upper, cn_reply. Absent role: isolated short phrase -> punch;
 * long phrase -> lower subtitle; a real overlapping pair -> upper/reply.
 * This is a declared adaptation policy, not the recovered Kaipai trigger algorithm.
 */
export function buildNativeWarmOrange(input={}){
 const c=cardContext(input,'kaipai_warm_orange'),{profile}=input;
 for(const group of c.pairs())for(const [i,item] of group.entries()){
  const defaultRole=group.length===2?(i?'cn_reply':'cn_upper'):([...item.p.text].length<=profile.groupPolicy.shortPhraseCharacters?'cn_punch':'cn_center');
  const role=item.p.presentationRole??defaultRole;
  if(!['cn_center','cn_punch','cn_upper','cn_reply'].includes(role))fail('warm_orange_role_invalid');
  if(group.length===2&&role!==(i?'cn_reply':'cn_upper'))fail('warm_orange_overlap_requires_upper_reply');
  const style={...profile.base,...(role==='cn_reply'?profile.reply:{})};
  const n=c.makePhrase(item,role,c.layout.roles[role],style);
  n.roleProvenance=item.p.presentationRole?'explicit_input_role':'declared_length_and_overlap_layout_policy';
  c.add(n);
 }
 (c.content.titles??[]).forEach((t,i)=>{
  const n=c.title(t,i,i===0?profile.primaryTitle:profile.secondaryTitle);
  c.add(c.lineFor(n,{id:n.id+'_orange_stripe',role:'orange_title_stripe',color:profile.orange,widthRatio:1.06,offsetPx:c.layout.titleStripe.offsetPx,scaleY:c.layout.titleStripe.scaleY}));c.add(n);
 });
 for(const d of c.content.decorations??[]){
  if(d.kind!=='orange_side_label'||!validText(d.text)||!validText(d.semanticRef))fail('warm_orange_grounded_label_required');
  const n={id:d.id,role:'orange_side_label',text:d.text,sourceRef:d.semanticRef,semanticRef:d.semanticRef,...c.time(d),...c.fitted(d.text,'cn',profile.label,c.layout.label)};
  c.add(c.lineFor(n,{id:n.id+'_orange_stripe',role:'orange_label_stripe',color:profile.orange,widthRatio:1.07,offsetPx:c.layout.labelStripe.offsetPx,scaleY:c.layout.labelStripe.scaleY}));c.add(n);
 }
 return{nodes:c.nodes,limitations:c.limitations};
}
