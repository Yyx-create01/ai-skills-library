export function bindReviewInput(source, page, evidence, contract, index, count) {
  if (evidence?.schema !== "custom-agent.skill-model-evidence.v3" || evidence.helperId !== contract.helperId
    || JSON.stringify(evidence.input) !== JSON.stringify(page.input)) {
    const expected = `${contract.helperId}@page${index}/${count}`;
    const receivedPage = Number.isSafeInteger(evidence?.input?.pageIndex) ? evidence.input.pageIndex : "unknown";
    const receivedCount = Number.isSafeInteger(evidence?.input?.pageCount) ? evidence.input.pageCount : "unknown";
    const received = `${evidence?.helperId ?? "missing"}@page${receivedPage}/${receivedCount}`;
    throw new Error(`Review evidence input or helper lineage mismatch: expected=${expected}; received=${received}.`);
  }
  const input = evidence.input;
  if (input.schema !== contract.inputSchema || input.analysisId !== source.analysisId
    || input.pageIndex !== index || input.pageCount !== count) {
    throw new Error("Review input schema or request identity is invalid.");
  }
  return input;
}

export const boundDecision = evidence => ({ helperId: evidence.helperId, input: evidence.input, result: evidence.result });
