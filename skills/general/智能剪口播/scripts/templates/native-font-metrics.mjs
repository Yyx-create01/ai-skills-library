/** Font-table metrics, not a renderer. No filesystem/host access or third-party dependencies.
 * parseSfntFont(Uint8Array, {fontId}) reads Unicode cmap 4/12 + hmtx and optional
 * glyf bounds/kern format0. measureRichText uses UTF-16 half-open overrides.
 * Explicit pxPerNativeSize is REQUIRED; 6.4 is a portrait hypothesis, not universal.
 * Does not implement GSUB/GPOS, bidi, variable axes, synthetic bold or font fallback.
 */
const fail=m=>{throw Error(m);};
export function parseSfntFont(bytes,{fontId='font'}={}) {
  if(!(bytes instanceof Uint8Array))fail('font_bytes_required');
  const v=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
  const check=(p,n)=>{if(!Number.isSafeInteger(p)||p<0||p+n>v.byteLength)fail('invalid_sfnt_bounds');};
  const u16=p=>(check(p,2),v.getUint16(p)), i16=p=>(check(p,2),v.getInt16(p)), u32=p=>(check(p,4),v.getUint32(p));
  const tag=p=>String.fromCharCode(...bytes.subarray(p,p+4));
  const base=tag(0)==='ttcf'?u32(12):0, tables={};
  for(let i=0;i<u16(base+4);i++){const p=base+12+i*16;check(p,16);const off=u32(p+8),length=u32(p+12);check(off,length);tables[tag(p)]={off,length};}
  for(const t of ['head','hhea','maxp','hmtx','cmap'])if(!tables[t])fail(`missing_font_table:${t}`);
  const unitsPerEm=u16(tables.head.off+18),numGlyphs=u16(tables.maxp.off+4),numMetrics=u16(tables.hhea.off+34);
  if(!unitsPerEm||!numMetrics||numMetrics>numGlyphs)fail('invalid_font_metrics');
  const cm=tables.cmap.off, choices=[];
  for(let i=0;i<u16(cm+2);i++){const p=cm+4+i*8,platform=u16(p),encoding=u16(p+2),off=cm+u32(p+4),format=u16(off);if((platform===0||platform===3&&[1,10].includes(encoding))&&[4,12].includes(format))choices.push({off,format});}
  choices.sort((a,b)=>b.format-a.format);if(!choices.length)fail('unicode_cmap_4_or_12_required');
  function glyphId(cp){
    for(const {off,format} of choices){
      if(format===12){let l=0,r=u32(off+12)-1;while(l<=r){const m=(l+r)>>1,p=off+16+m*12,a=u32(p),b=u32(p+4);if(cp<a)r=m-1;else if(cp>b)l=m+1;else return u32(p+8)+cp-a;}}
      else if(cp<=65535){const n=u16(off+6)/2,end=off+14,start=end+n*2+2,delta=start+n*2,range=delta+n*2;for(let i=0;i<n;i++){if(cp>u16(end+i*2))continue;if(cp<u16(start+i*2))break;const ro=u16(range+i*2);if(!ro)return(cp+i16(delta+i*2))&65535;const g=u16(range+i*2+ro+2*(cp-u16(start+i*2)));return g?(g+i16(delta+i*2))&65535:0;}}
    }return 0;
  }
  const kern=new Map();
  if(tables.kern&&u16(tables.kern.off)===0){let p=tables.kern.off+4;for(let i=0;i<u16(tables.kern.off+2);i++){const len=u16(p+2),cov=u16(p+4);if(len<6)break;if((cov>>8)===0&&(cov&1)&&!(cov&6)){for(let j=0;j<u16(p+6);j++){const q=p+14+j*6,key=u16(q)*65536+u16(q+2),val=i16(q+4);kern.set(key,(cov&8)?val:(kern.get(key)||0)+val);}}p+=len;}}
  function glyph(cp){const gid=glyphId(cp);if(gid>=numGlyphs)fail('glyph_index_out_of_range');const advance=u16(tables.hmtx.off+4*Math.min(gid,numMetrics-1));let bbox=null;
    if(tables.glyf&&tables.loca){const loc=tables.loca.off,short=i16(tables.head.off+50)===0,a=short?u16(loc+gid*2)*2:u32(loc+gid*4),b=short?u16(loc+(gid+1)*2)*2:u32(loc+(gid+1)*4);if(b>a){const p=tables.glyf.off+a;check(p,10);bbox=[i16(p+2),i16(p+4),i16(p+6),i16(p+8)];}}
    return{glyphId:gid,advance,bbox,missing:gid===0};}
  return Object.freeze({fontId,unitsPerEm,numGlyphs,tables:Object.keys(tables),glyph,kern:(a,b)=>kern.get(a*65536+b)||0,hasGpos:Boolean(tables.GPOS),hasGsub:Boolean(tables.GSUB),hasVariableAxes:Boolean(tables.fvar)});
}
const boundary=(s,i)=>i===0||i===s.length||!(s.charCodeAt(i-1)>=0xd800&&s.charCodeAt(i-1)<=0xdbff&&s.charCodeAt(i)>=0xdc00&&s.charCodeAt(i)<=0xdfff);
/** defaultStyle:{font,size,strokePx?:outwardRadius,bold?,letterSpacingPx?};
 * ranges:[{start,end,font?,size?,strokePx?,bold?,style?:{...}}], last override wins.
 * fonts maps style.font to parseSfntFont result. strokePx must come from measured
 * renderer mapping; native outline-width MUST NOT be passed as if it were pixels.
 * advanceWithStrokePaddingPx = advance + 2*maximum supplied stroke radius;
 * it is a layout budget, NOT a guaranteed ink bbox (overhang/bold may exceed it).
 * Missing glyphs fail by default instead of pretending .notdef is native fallback.
 * Multiline returns per-line metrics and maximum line width. No auto wrapping.
 */
export function measureRichText(text,{fonts,defaultStyle,ranges=[],pxPerNativeSize,kerning=true,strictMissingGlyph=true}={}){
  if(typeof text!=='string'||!fonts||!defaultStyle||!(pxPerNativeSize>0)||!Number.isFinite(pxPerNativeSize))fail('explicit_fonts_style_and_pixel_factor_required');
  const rs=ranges.map(r=>{const start=r.start??r.range_utf16?.[0],end=r.end??r.range_utf16?.[1];if(!Number.isInteger(start)||!Number.isInteger(end)||start<0||end<=start||end>text.length||!boundary(text,start)||!boundary(text,end))fail('invalid_utf16_range');return{...r,start,end};});
  const lines=[],glyphs=[],warnings=new Set(['font_table_estimate_not_native_render','gsub_gpos_bidi_not_applied']);let pen=0,inkLeft=Infinity,inkRight=-Infinity,previous=null,lineStart=0,lineNumber=0,maxStroke=0,inkComplete=true;
  const finish=end=>{lines.push({startUtf16:lineStart,endUtf16:end,advancePx:pen,advanceWithStrokePaddingPx:pen+2*maxStroke,inkComplete,inkLeftPx:inkComplete?(Number.isFinite(inkLeft)?inkLeft:0):null,inkRightPx:inkComplete?(Number.isFinite(inkRight)?inkRight:0):null,inkWidthPx:inkComplete?(Number.isFinite(inkLeft)?inkRight-inkLeft:0):null});pen=0;inkLeft=Infinity;inkRight=-Infinity;previous=null;maxStroke=0;inkComplete=true;lineStart=end+1;lineNumber++;};
  for(let i=0;i<text.length;){const cp=text.codePointAt(i),char=String.fromCodePoint(cp),end=i+char.length;if(char==='\n'){finish(i);i=end;continue;}if(char==='\r')fail('normalize_crlf_before_measuring');
    let s={...defaultStyle};for(const r of rs)if(i>=r.start&&end<=r.end)s={...s,...r,...r.style};const font=fonts[s.font];if(!font)fail(`missing_font_binding:${s.font}`);if(!(s.size>0)||!Number.isFinite(s.size))fail('invalid_native_font_size');
    const scale=s.size*pxPerNativeSize/font.unitsPerEm,stroke=s.strokePx??0,spacing=s.letterSpacingPx??0;if(!Number.isFinite(stroke)||stroke<0||!Number.isFinite(spacing))fail('invalid_stroke_or_spacing');
    maxStroke=Math.max(maxStroke,stroke);const g=font.glyph(cp);if(g.missing&&strictMissingGlyph)fail(`missing_glyph:${s.font}:U+${cp.toString(16)}`);if(g.missing)warnings.add(`missing_glyph:${s.font}:U+${cp.toString(16)}`);if(s.bold)warnings.add('synthetic_bold_extent_not_measured');if(font.hasVariableAxes)warnings.add('variable_font_default_axes_only');if(/\p{Mark}/u.test(char)||cp>=0x590&&cp<=0x8ff)warnings.add('complex_shaping_required');
    const same=previous&&previous.font===font&&previous.size===s.size;const kernPx=kerning&&same?font.kern(previous.glyphId,g.glyphId)*scale:0;if(previous)pen+=spacing;pen+=kernPx;
    if(g.bbox){inkLeft=Math.min(inkLeft,pen+g.bbox[0]*scale-stroke);inkRight=Math.max(inkRight,pen+g.bbox[2]*scale+stroke);}else if(!/\s/u.test(char)){inkComplete=false;warnings.add(`glyph_ink_bbox_unavailable:${s.font}`);}
    glyphs.push({text:char,startUtf16:i,endUtf16:end,line:lineNumber,font:s.font,size:s.size,glyphId:g.glyphId,xPx:pen,advancePx:g.advance*scale,kernPx,strokePx:stroke});pen+=g.advance*scale;previous={font,size:s.size,glyphId:g.glyphId};i=end;
  }finish(text.length);
  return{advancePx:Math.max(0,...lines.map(l=>l.advancePx)),advanceWithStrokePaddingPx:Math.max(0,...lines.map(l=>l.advanceWithStrokePaddingPx)),inkWidthPx:lines.every(l=>l.inkComplete)?Math.max(0,...lines.map(l=>l.inkWidthPx)):null,lines,glyphs,pxPerNativeSize,warnings:[...warnings],renderVerified:false};
}
