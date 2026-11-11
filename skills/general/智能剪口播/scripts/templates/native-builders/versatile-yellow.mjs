import {bilingualCardContext,fail,validText} from './observed-bilingual-support.mjs';
/** Optional translation is source data, never synthesized: without it the observed
 * large Chinese mode is selected, with it the Chinese/English hierarchy is built.
 * presentationRole: yellow/white/punch. Identity is an explicit grounded event.
 */
export function buildNativeVersatileYellow(input={}){
 const c=bilingualCardContext(input,'kaipai_versatile_yellow'),{profile}=input;
 for(const group of c.pairs())for(const [index,item] of group.entries()){
  const hasTranslation=item.p.translation!==undefined;
  if(hasTranslation&&!validText(item.p.translation))fail('yellow_invalid_translation');
  if(group.length>1&&hasTranslation)fail('yellow_bilingual_overlap_requires_nonoverlapping_input');
  const role=item.p.presentationRole??(group.length===2?(index?'yellow':'white'):(hasTranslation?'yellow':'punch'));
  if(!['yellow','white','punch'].includes(role))fail('yellow_presentation_role_invalid');
  if(group.length===2&&role!==(index?'yellow':'white'))fail('yellow_pair_role_conflict');
  const geometry=group.length===2?c.layout.pair[index]:c.layout.roles[role];
  const style={...profile.base,color:role==='white'?profile.white:profile.yellow};
  c.add(c.makePhrase(item,'cn_'+role,geometry,style));
  if(hasTranslation)c.add(c.makeTranslation(item,c.layout.english,profile.english));
 }
 (c.content.titles??[]).forEach((t,i)=>c.add(c.title(t,i,i===0?profile.primaryTitle:profile.secondaryTitle)));
 const identityWindows=[];
 for(const event of c.content.decorations??[]){
  if(event.kind!=='identity_card'||!validText(event.name)||!validText(event.details)||!validText(event.sourceRef)||event.userProvided!==true)fail('yellow_identity_requires_user_provided_source');
  const time=c.time(event);
  if(identityWindows.some(e=>e.startMs<time.endMs&&time.startMs<e.endMs))fail('yellow_identity_slot_overlap');
  identityWindows.push(time);
  const name={id:event.id,role:'identity_name',text:event.name,sourceRef:event.sourceRef,...time,...c.fitted(event.name,'cn',profile.identityName,c.layout.identityName)};
  const detail={id:event.id+'_details',role:'identity_details',text:event.details,sourceRef:event.sourceRef,...time,...c.fitted(event.details,'cn',profile.identityDetails,c.layout.identityDetails)};
  c.add(detail);c.add(name);
 }
 const limitations=[...c.limitations];if(c.phrases.some(p=>p.p.translation===undefined))limitations.push('Some phrases use source-observed Chinese-only large mode; absent translations were not invented. Full bilingual coverage requires supplied translations.');
 return{nodes:c.nodes,limitations};
}
