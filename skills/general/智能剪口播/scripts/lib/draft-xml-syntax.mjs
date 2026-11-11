// Validate only the canonical element/attribute subset emitted by the draft snapshot.
// No DTD, processing instructions, comments or external entities; no package dependencies.
export function canonicalDraftSyntax(xml) {
  if (typeof xml !== "string" || /<!|<\?/u.test(xml)) return false;
  const stack = [];
  let cursor = 0, roots = 0;
  const entitySafe = value => !/[<&]/u.test(value.replace(/&(?:amp|lt|gt|quot|apos|#\d+|#x[\da-fA-F]+);/gu, ""));
  const tokens = /<\/?[A-Za-z_][\w.:-]*(?:\s+[A-Za-z_][\w.:-]*\s*=\s*(?:"[^"]*"|'[^']*'))*\s*\/?>/gu;
  for (const token of xml.matchAll(tokens)) {
    const gap = xml.slice(cursor, token.index);
    if (!entitySafe(gap) || (!stack.length && gap.trim())) return false;
    cursor = token.index + token[0].length;
    const text = token[0], name = /^<\/?([\w.:-]+)/u.exec(text)[1];
    if (text.startsWith("</")) {
      if (!/^<\/[\w.:-]+\s*>$/u.test(text) || stack.pop() !== name) return false;
      continue;
    }
    const attributes = new Set();
    for (const attribute of text.matchAll(/\s+([\w.:-]+)\s*=\s*(["'])(.*?)\2/gsu)) {
      if (attributes.has(attribute[1]) || !entitySafe(attribute[3])) return false;
      attributes.add(attribute[1]);
    }
    if (!stack.length && (++roots !== 1 || name !== "draft")) return false;
    if (!text.endsWith("/>")) stack.push(name);
  }
  return roots === 1 && !stack.length && !xml.slice(cursor).trim();
}
