// Keep XML attribute quotes visible when the agent forwards the Selection text.
export function selectionXmlLiteral(fragments) {
  const parts = Array.isArray(fragments) ? fragments : [fragments];
  if (!parts.length || parts.some(part => typeof part !== "string")) throw new Error("selection_xml_fragments_required");
  const xml = parts.join("\n");
  if (xml.includes("\u0000")) throw new Error("selection_xml_nul_invalid");
  if (!/\r|[ \t]+\n|\n{4,}/u.test(xml)) return "`" + xml.replaceAll("\\", "\\\\").replaceAll("`", "\\`") + "`";
  const escapes = { "\\": "\\\\", '"': '\\"', "\r": "\\r", "\n": "\\n", "\t": "\\t" };
  let encoded = "";
  for (const [index, part] of parts.entries()) {
    if (index) encoded += /[ \t\n]$/u.test(encoded) ? "\\n" : "\n";
    encoded += part.replace(/[\\"\r\n\t]/gu, character => escapes[character]);
  }
  return '"' + encoded + '"';
}
