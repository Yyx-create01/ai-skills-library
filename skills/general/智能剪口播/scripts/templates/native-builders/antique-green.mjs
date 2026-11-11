import {cardContext,fail} from './observed-card-support.mjs';
/** Mint underlined text and black-on-green cards, allowing BOTH upper/lower orders.
 * Local underlines use caller-provided keyword UTF16 ranges; optional underlineStartMs
 * records an explicitly supplied independent onset, not a guessed pre-roll.
 */
export function buildNativeAntiqueGreen(input={}){
 const c=cardContext(input,'kaipai_antique_green'),{profile}=input;
 if((c.content.decorations??[]).length)fail('antique_green_unbound_decoration');
 const groups=c.pairs(),singles=groups.filter(g=>g.length===1&&g[0].p.presentationRole===undefined).flat();
 const singleDefaults=new Map(singles.map(x=>[x.p.id,x.keywords.length?'cn_underlined':'cn_card']));
 if(singles.length>=2&&new Set(singleDefaults.values()).size===1)for(const [i,x] of singles.entries())if(i%2)singleDefaults.set(x.p.id,singleDefaults.get(singles[0].p.id)==='cn_card'?'cn_underlined':'cn_card');
 const pairs=[['cn_card_upper','cn_underlined_lower'],['cn_upper','cn_card_lower']];
 for(const [groupIndex,group] of groups.entries()){
  let defaults;
  if(group.length===2){
   const explicit=group.map(x=>x.p.presentationRole);
   const options=pairs.filter(pair=>explicit.every((role,i)=>role===undefined||role===pair[i]));
   if(!options.length)fail('antique_green_overlap_role_pair_invalid');
   // Earlier keywords favor upper green text; later keywords favor lower green text.
   // Equal keyword status alternates observed pair structures; times are untouched.
   const preferred=pairs[Boolean(group[0].keywords.length)!==Boolean(group[1].keywords.length)?(group[0].keywords.length?1:0):groupIndex%2];
   defaults=options.find(pair=>pair===preferred)??options[0];
  }else defaults=[singleDefaults.get(group[0].p.id)];
  const roles=group.map((x,i)=>x.p.presentationRole??defaults[i]);
  if(group.length===2&&!['cn_card_upper|cn_underlined_lower','cn_upper|cn_card_lower'].includes(roles.join('|')))fail('antique_green_overlap_role_pair_invalid');
  for(const [i,item] of group.entries()){
   const role=roles[i];if(!profile.roles.includes(role)||!c.layout.roles[role])fail('antique_green_role_invalid');
   const card=role.startsWith('cn_card'),style=card?{...profile.cardText,background:{...profile.card}}:profile.base;
   const n=c.makePhrase(item,role,c.layout.roles[role],style);
   n.ranges=n.ranges.map(r=>({...r,style:{...r.style,...style,size:r.style.size}}));
   n.roleProvenance=item.p.presentationRole?'explicit_input_role':'keyword_and_true_overlap_heuristic_pending_visual_evaluation';c.add(n);
   if(item.p.underlineStartMs!==undefined&&(!Number.isSafeInteger(item.p.underlineStartMs)||item.p.underlineStartMs<0||item.p.underlineStartMs>n.startMs||!item.keywords.length))fail('antique_green_explicit_underline_onset_invalid');
   // Exact lexical range; no arbitrary whole-line underline when no key range was supplied.
   for(const [j,r] of item.keywords.entries()){
    const geometry={...c.layout.roles[role],size:n.style.size,x:0};delete geometry.left;delete geometry.right;
    const width=s=>s?c.fitted(s,'cn',n.style,geometry).layoutMetrics.advancePx:0;
    const part=width(n.text.slice(r.start,r.end)),prefix=width(n.text.slice(0,r.start));
    const partial={...n,position:{...n.position,x:n.position.x+2*(-n.layoutMetrics.advancePx/2+prefix+part/2)/c.layout.width},layoutMetrics:{...n.layoutMetrics,advancePx:part,inkWidthPx:null}};
    const line=c.lineFor(partial,{id:n.id+'_underline_'+j,role:'keyword_underline',color:card?profile.cardText.color:profile.base.color,offsetPx:c.layout.underline.offsetPx,scaleY:c.layout.underline.scaleY});
    if(item.p.underlineStartMs!==undefined){line.startMs=item.p.underlineStartMs;line.durationMs=line.endMs-line.startMs;}
    line.sourceRangeUtf16=[r.start,r.end];line.sourcePhraseIdForUnderline=item.p.id;c.add(line);
   }
  }
 }
 (c.content.titles??[]).forEach((t,i)=>c.add(c.title(t,i,i?profile.secondaryTitle:profile.primaryTitle)));
 return{nodes:c.nodes,limitations:c.limitations};
}
