import { repetitionInput, repetitionOutput } from "./xml-repetition.mjs";

export const xmlReviewInput = "studio.edit.speaker-cut.xml-review.v3";
export const xmlPlanOutput = "studio.edit.speaker-cut.xml-edit-plan.v3";
export const flowContracts = {
  repetition: {
    initial: "review_repetitions", final: "review_retained_repetitions",
    kinds: ["repeat", "retake", "abandoned"],
  },
  local: {
    initial: "review_fillers_pauses", final: "review_retained_fillers_pauses",
    kinds: ["filler", "misspeak"],
  },
};

export function flowContract(flow, stage) {
  const contract = flowContracts[flow];
  if (!contract || !["initial", "final"].includes(stage)) throw new Error("Unknown XML flow or stage.");
  return { helperId: contract[stage], modelName: contract[stage].replaceAll("_", "-"), kinds: contract.kinds,
    inputSchema: stage === "final" ? `studio.edit.speaker-cut.${flow === "repetition" ? "repetition-final-review.v7" : "xml-final-review.v5"}`
      : flow === "repetition" ? repetitionInput : xmlReviewInput,
    outputSchema: stage === "final" ? `studio.edit.speaker-cut.${flow === "repetition" ? "repetition-final-plan.v7" : "xml-final-plan.v5"}`
      : flow === "repetition" ? repetitionOutput : xmlPlanOutput };
}

export function isXmlPlan(result) {
  return !!flowContracts[result?.flow] && ["initial", "final"].includes(result?.stage)
    && result.schema === flowContract(result.flow, result.stage).outputSchema;
}

export function requireFlows(flows) {
  if (![ '["repetition"]', '["local"]', '["repetition","local"]' ].includes(JSON.stringify(flows))) {
    throw new Error("XML flows must be an explicit ordered repetition/local route.");
  }
  return flows;
}
