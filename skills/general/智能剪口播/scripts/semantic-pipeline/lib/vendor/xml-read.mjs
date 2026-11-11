// A deliberately small, strict reader for canonical XML, not a serializer/editor.
// Reject unsupported syntax instead of deriving subtitle state from partial XML.
export function parseCanonicalXml(xml) {
  if (typeof xml !== 'string' || Buffer.byteLength(xml) > 16 * 1024 * 1024) throw Error('invalid_xml_size');
  if (/<!\s*(DOCTYPE|ENTITY)|<!\[CDATA\[/i.test(xml)) throw Error('unsupported_xml_directive');
  if (/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/.test(xml)) throw Error('invalid_xml_character');
  const root = { tag: '#document', attrs: {}, children: [] }, stack = [root];
  let i = 0, count = 0;
  while (i < xml.length) {
    if (xml.startsWith('<!--', i)) { const end = xml.indexOf('-->', i + 4); if (end < 0) throw Error('invalid_xml_comment'); i = end + 3; continue; }
    if (xml.startsWith('<?xml', i)) { if (i !== 0) throw Error('invalid_xml_declaration'); const end = xml.indexOf('?>', i); if (end < 0) throw Error('invalid_xml_declaration'); i = end + 2; continue; }
    if (xml[i] !== '<') { const end = xml.indexOf('<', i), j = end < 0 ? xml.length : end; if (xml.slice(i, j).trim()) throw Error('unsupported_xml_text_node'); i = j; continue; }
    let j = i + 1, quote = null;
    for (; j < xml.length; j++) { const c = xml[j]; if (quote) { if (c === quote) quote = null; } else if (c === '"' || c === "'") quote = c; else if (c === '>') break; }
    if (j === xml.length) throw Error('unterminated_xml_tag');
    const body = xml.slice(i + 1, j); i = j + 1;
    if (body.startsWith('/')) { const name = body.slice(1).trim(); if (stack.length < 2 || stack.pop().tag !== name) throw Error('mismatched_xml_tag'); continue; }
    const selfClosing = /\/\s*$/.test(body), input = selfClosing ? body.replace(/\/\s*$/, '') : body;
    const match = /^([A-Za-z_][\w.:-]*)([\s\S]*)$/.exec(input); if (!match) throw Error('invalid_xml_tag');
    const attrs = Object.create(null); let rest = match[2];
    while (rest.trim()) {
      const a = /^\s+([A-Za-z_][\w.:-]*)\s*=\s*("[^"]*"|'[^']*')/.exec(rest); if (!a || Object.hasOwn(attrs, a[1])) throw Error('invalid_xml_attribute');
      attrs[a[1]] = decode(a[2].slice(1, -1)); rest = rest.slice(a[0].length);
    }
    const node = { tag: match[1], attrs, children: [] }; stack.at(-1).children.push(node);
    if (++count > 100000 || stack.length > 256) throw Error('xml_limit_exceeded');
    if (!selfClosing) stack.push(node);
  }
  if (stack.length !== 1 || root.children.length !== 1 || root.children[0].tag !== 'draft') throw Error('invalid_canonical_draft');
  return root.children[0];
}
function decode(s) {
  if (s.includes('<')) throw Error('invalid_xml_attribute');
  if (/&(?!amp;|lt;|gt;|quot;|apos;|#\d+;|#x[\da-fA-F]+;)/.test(s)) throw Error('unsupported_xml_entity');
  return s.replace(/&(amp|lt|gt|quot|apos|#\d+|#x[\da-fA-F]+);/g, (_, v) => {
    const predefined = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" };
    if (predefined[v]) return predefined[v];
    const n = v.startsWith('#x') ? parseInt(v.slice(2), 16) : Number(v.slice(1));
    if (!(n === 9 || n === 10 || n === 13 || (n >= 32 && n <= 0x10ffff && !(n >= 0xd800 && n <= 0xdfff)))) throw Error('invalid_xml_character');
    return String.fromCodePoint(n);
  });
}
export function descendants(node, tag) { return node.children.flatMap(child => [...(child.tag === tag ? [child] : []), ...descendants(child, tag)]); }
