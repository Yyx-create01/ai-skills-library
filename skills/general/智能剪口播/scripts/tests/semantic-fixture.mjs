import { createXmlSource as createSource } from "../lib/xml-source.mjs";
import { buildSemanticPages, compileSemanticUnits, semanticHelper, semanticOutput } from "../lib/xml-semantic-units.mjs";
import { semanticUnitsResult } from "../lib/cleanup.mjs";
export * from "../lib/xml-source.mjs";

// Test-only model decisions. Production never manufactures a partition from
// ASR boundaries; these fixtures exercise transport/compiler behavior only.
export function semanticEvidence(input, units) {
  if (!units) units = [...input.sourceXml.matchAll(/<(?:asr_sentence|source_block)\b[^>]*>([\s\S]*?)<\/(?:asr_sentence|source_block)>/g)]
    .flatMap(match => match[1].split(/<unaddressable>[\s\S]*?<\/unaddressable>/g).flatMap(text => {
      const ids = [...text.matchAll(/<word id="(w\d+)">/g)].map(m => m[1]);
      return ids.length ? [{ from: ids[0], to: ids.at(-1) }] : [];
    }));
  const { analysisId, snapshotId, pageIndex, pageCount } = input;
  return { schema: "custom-agent.skill-model-evidence.v3", helperId: semanticHelper, input,
    result: { schema: semanticOutput, organizationComplete: true, unitEnds: units.map(unit => typeof unit === "string" ? unit : unit.to) } };
}

export function createXmlSource(analysis) {
  const source = createSource(analysis), pages = buildSemanticPages(source, ["repetition"]);
  compileSemanticUnits(source, pages, pages.map(page => semanticEvidence(page.input)));
  return source;
}

export function testSemanticEvidence(highs, options) {
  const first = semanticUnitsResult(highs, 0, options);
  return Array.from({ length: first.pageCount }, (_, i) => semanticEvidence(i ? semanticUnitsResult(highs, i, options) : first));
}
