// Explicit recovery fixtures exercise address compilation, not semantic judgment.
export function recoveryIds(input) {
  const xml = input.recoveryXml ?? "";
  const ids = [...xml.matchAll(/<deletion id="(d[1-9][0-9]*)">/g)].map(match => match[1]);
  for (const [, value] of xml.matchAll(/\bdeleted_ms="([^"]+)"/g)) {
    ids.push(...value.split(" ").map(part => part.split(":")[0]));
  }
  return [...new Set(ids)].sort((a, b) => Number(a.slice(1)) - Number(b.slice(1)));
}

export const restoreAll = input => recoveryIds(input).map(id => ({ id, reason: "missing_information" }));
