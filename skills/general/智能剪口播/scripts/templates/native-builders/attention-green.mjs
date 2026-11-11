import {bilingualCardContext,fail,validText} from './observed-bilingual-support.mjs';
/** Green small bilingual / large white-green pair with optional source-grounded
 * progressive chevron lists. No identity, item wording or list timing is invented.
 */
export function buildNativeAttentionGreen(input={}){
 const c=bilingualCardContext(input,'kaipai_attention_green'),{profile}=input;
 for(const group of c.pairs())for(const [i,item] of group.entries()){
  const hasTranslation=item.p.translation!==undefined;
  if(hasTranslation&&!validText(item.p.translation))fail('green_invalid_translation');
  if(item.p.presentationRole==='bilingual'&&!hasTranslation)fail('green_explicit_bilingual_requires_translation');
  if(hasTranslation&&item.p.presentationRole&&item.p.presentationRole!=='bilingual')fail('green_translated_role_conflict');
  if(group.length===2&&hasTranslation)fail('green_bilingual_overlap_requires_nonoverlapping_input');
  const role=group.length===2?(i?'large_green':'large_white'):(hasTranslation?'bilingual':(item.p.presentationRole??'large_white'));
  if(!['large_white','large_green','bilingual'].includes(role))fail('green_presentation_role_invalid');
  if(item.p.presentationRole&&group.length===2&&item.p.presentationRole!==role)fail('green_pair_roles_conflict');
  const geometry=group.length===2?c.layout.pair[i]:c.layout.roles[role];
  c.add(c.makePhrase(item,'cn_'+role,geometry,{...profile.base,color:role==='large_white'?profile.white:profile.green}));
  if(hasTranslation)c.add(c.makeTranslation(item,c.layout.english,profile.english));
 }
 (c.content.titles??[]).forEach((t,i)=>c.add(c.title(t,i,i===0?profile.primaryTitle:profile.secondaryTitle)));
 const groups=new Map(),listWindows=[];
 for(const event of c.content.decorations??[]){
  if(event.kind!=='semantic_list_item'||!validText(event.text)||!validText(event.semanticRef)||!validText(event.groupId)||!['left','right'].includes(event.side)||![0,1].includes(event.row))fail('green_grounded_list_item_required');
  const time=c.time(event),key=event.groupId;
  if(listWindows.some(e=>e.groupId!==key&&e.side===event.side&&e.row===event.row&&e.startMs<time.endMs&&time.startMs<e.endMs))fail('green_list_slot_overlap');
  listWindows.push(event);
  if(!groups.has(key))groups.set(key,[]);groups.get(key).push(event);
  const geometry=c.layout.list[event.side][event.row];
  const item={id:event.id,role:'semantic_list_text',text:event.text,sourceRef:event.semanticRef,semanticRef:event.semanticRef,...time,...c.fitted(event.text,'cn',profile.listText,geometry)};
  const arrow={id:event.id+'_chevron',role:'semantic_list_chevron',text:profile.chevron.text,sourceRef:event.semanticRef,...time,...c.fitted(profile.chevron.text,'en',profile.chevron.style,{size:geometry.size*1.12,maxWidth:.08,x:0,y:geometry.y})};
  const textWidth=Math.max(item.layoutMetrics.advancePx,item.layoutMetrics.inkWidthPx??0),arrowWidth=Math.max(arrow.layoutMetrics.advancePx,arrow.layoutMetrics.inkWidthPx??0);
  arrow.position.x=item.position.x-(textWidth+arrowWidth+2*c.layout.listGapPx)/c.layout.width;
  if(arrow.position.x-arrowWidth/c.layout.width< -1+2*c.layout.safeMargin)fail('green_list_chevron_outside_canvas');
  c.add(arrow);c.add(item);
 }
 for(const entries of groups.values()){
  if(entries.length>2||new Set(entries.map(e=>e.row)).size!==entries.length||new Set(entries.map(e=>e.side)).size!==1)fail('green_list_group_capacity_or_side');
  const second=entries.find(e=>e.row===1),first=entries.find(e=>e.row===0);
  if(second&&(!first||second.startMs<first.startMs||second.startMs>=first.endMs||second.endMs>first.endMs))fail('green_second_item_requires_real_first_item_hold');
 }
 const limitations=[...c.limitations];if(c.phrases.some(p=>p.p.translation===undefined))limitations.push('Chinese-only large-caption mode selected for phrases lacking source translations; translations are not generated here.');
 return{nodes:c.nodes,limitations};
}
