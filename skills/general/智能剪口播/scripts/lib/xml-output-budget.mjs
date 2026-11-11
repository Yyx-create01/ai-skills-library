import { estimateEvidenceTokens } from "./deletion-review-budget.mjs";
import { flowContract } from "./xml-flow-contract.mjs";

// Plan for the observed one-action-per-visible-word response shape, including
// pretty JSON whitespace. This is a paging preference, not a semantic gate or
// a guarantee that the model will obey the schema/action-count limits.
export function initialXmlOutputBudget(source, input, words, pauses, native = []) {
  if (input.stage !== "initial") return {};
  const repetition = input.flow === "repetition";
  const wordCuts = repetition ? [] : words.map(word => ({ from: word.id, to: word.id, kind: "misspeak" }));
  const sentenceIds = native.map(group => group.id);
  const envelope = {
    schema: flowContract(input.flow, input.stage).outputSchema, flow: input.flow, stage: input.stage,
    reviewComplete: true,
    ...(repetition ? { unitCuts: sentenceIds.map(id => ({ from: id, to: id, kind: "abandoned" })) }
      : { cuts: wordCuts, pauseCuts: pauses.map(pause => pause.id) }),
  };
  return { ...(repetition ? { editableUnitAddresses: native.length } : { editableWordAddresses: words.length }),
    estimatedEnumeratedOutputTokens: estimateEvidenceTokens(JSON.stringify(envelope, null, 2)) };
}

export function fitsInitialXmlOutputPreference(page) {
  const { input } = page;
  if (input.stage !== "initial") return true;
  const budget = input.contextBudget;
  return (input.flow === "repetition" || budget.editableWordAddresses <= input.limits.maxCuts)
    && budget.estimatedEnumeratedOutputTokens <= Math.min(budget.initialOutputPreferenceTokens ?? budget.reservedOutputTokens, budget.reservedOutputTokens);
}
