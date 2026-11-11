import {cardContext,fail} from './observed-card-support.mjs';

/** Grapheme-safe UTF16 fragments. Spaces stay attached to a visible card so the
 * compiler can reconstruct the exact body without creating empty text materials. */
export function segmentNewsCards(text){
 const fragments=[];let pending='';
 for(const {segment,index} of new Intl.Segmenter('zh',{granularity:'grapheme'}).segment(text)){
  if(/^\s+$/u.test(segment)){pending+=segment;continue;}
  const start=index-pending.length;fragments.push({text:pending+segment,sourceTextRange:[start,index+segment.length]});pending='';
 }
 if(pending&&fragments.length){const last=fragments.at(-1);last.text+=pending;last.sourceTextRange[1]=text.length;}
 if(!fragments.length||fragments.map(f=>f.text).join('')!==text)fail('news_blue_empty_or_unpreserved_body');
 return fragments;
}

/** Same-window character cards, not generated word timing. Native compiler must
 * validate sourceTextRange coverage; every phrase's text and full window survive.
 * Optional presentationRole small_lower/headline controls the two observed sizes.
 */
export function buildNativeNewsBlue(input={}){
 const c=cardContext(input,'kaipai_news_blue'),{profile}=input;
 if((c.content.decorations??[]).length)fail('news_blue_external_decoration_unsupported');
 for(let i=1;i<c.phrases.length;i++)if(c.phrases[i].startMs<c.phrases[i-1].endMs)fail('news_blue_nonoverlapping_phrase_windows_required');
 for(const item of c.phrases){
  const cards=segmentNewsCards(item.p.text);
  const role=item.p.presentationRole??(cards.length<=profile.groupPolicy.smallMaxCards?'small_lower':'headline');
  if(!['small_lower','headline'].includes(role))fail('news_blue_role_invalid');
  const geometry=c.layout.roles[role],padding=c.layout.cardPaddingPx,gap=c.layout.cardGapPx;
  const make=(fragment,size)=>{
   const [start,end]=fragment.sourceTextRange;
   const ranges=item.keywords.filter(r=>r.start<end&&r.end>start).map(r=>({start:Math.max(r.start,start)-start,end:Math.min(r.end,end)-start,text:fragment.text.slice(Math.max(r.start,start)-start,Math.min(r.end,end)-start)}));
   return c.fitted(fragment.text,'cn',profile.base,{...geometry,size,x:0,maxWidth:geometry.maxWidth},ranges);
  };
  let fitted=cards.map(f=>make(f,geometry.size));
  const width=n=>Math.max(n.layoutMetrics.advancePx,n.layoutMetrics.inkWidthPx??0);
  const rawWidth=fitted.reduce((sum,n)=>sum+width(n)+2*padding,0)+Math.max(0,cards.length-1)*gap;
  const fit=Math.min(1,c.layout.width*geometry.maxWidth/rawWidth);
  if(!Number.isFinite(fit)||fit<profile.minFitScale)fail('news_blue_phrase_too_wide_rephrase');
  fitted=cards.map(f=>make(f,geometry.size*fit));
  const widths=fitted.map(n=>width(n)+2*padding*fit),total=widths.reduce((a,b)=>a+b,0)+Math.max(0,cards.length-1)*gap*fit;
  let cursor=(c.layout.width-total)/2;
  for(const [index,fragment] of cards.entries()){
   const f=fitted[index],cardWidth=widths[index],center=cursor+cardWidth/2;
   const n={id:`${item.p.id}_cn_card_${index}`,sourcePhraseId:item.p.id,language:'cn',sourceTextRange:fragment.sourceTextRange,role:'cn_character_card_'+role,text:fragment.text,sourceRef:item.sourceRef,...c.time(item),...f,style:{...f.style,fixedWidthPx:Math.ceil(cardWidth),fixedHeightPx:Math.ceil(f.style.size*c.layout.pxPerNativeSize*c.layout.cardHeightFactor+2*padding*fit)},position:{x:2*center/c.layout.width-1,y:geometry.y,estimated:true},layoutMetrics:{...f.layoutMetrics,groupFitScale:fit,groupWidthPx:total,cardWidthPx:cardWidth,cardGapPx:gap*fit,characterTiming:'whole_phrase_window_no_generated_reveal'},timingProvenance:'unchanged_full_phrase_window'};
   c.add(n);cursor+=cardWidth+gap*fit;
  }
 }
 (c.content.titles??[]).forEach((t,i)=>c.add(c.title(t,i,i===0?profile.primaryTitle:profile.secondaryTitle)));
 return{nodes:c.nodes,limitations:c.limitations};
}
