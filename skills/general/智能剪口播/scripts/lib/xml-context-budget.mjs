import { estimateEvidenceTokens } from "./deletion-review-budget.mjs";

const fraction = v => typeof v === "number" && Number.isFinite(v) && v > 0 && v <= 1;

// These are conservative page-sizing targets, not limits sent to SkillModel or its provider.
const pageProfiles = {
  initial: { maxOutputTokens: 12288, maximumInputContextFraction: 0.125, maximumOutputContextFraction: 1 },
  "repetition-initial": { maxOutputTokens: 12288, maximumInputContextFraction: 0.125,
    maximumOutputContextFraction: 1, initialOutputPreferenceTokens: 12288 },
  final: { maxOutputTokens: 12288, maximumInputContextFraction: 0.25, maximumOutputContextFraction: 1 },
  "local-initial": { maxOutputTokens: 12288, maximumInputContextFraction: 0.125, maximumOutputContextFraction: 1 },
};

export function xmlContextBudget(task, promptTokens, profile) {
  if (profile !== undefined) {
    if (!Object.hasOwn(pageProfiles, profile)) throw new Error("XML page profile is invalid.");
    task = pageProfiles[profile];
  }
  const providerOutputLimit = task.maxOutputTokens === null;
  const outputTokens = providerOutputLimit ? 256000 : task.maxOutputTokens;
  const independent = task.maximumInputContextFraction !== undefined || task.maximumOutputContextFraction !== undefined;
  if (!Number.isSafeInteger(outputTokens) || outputTokens < 1 || (!independent && outputTokens > 32768)) throw new Error("XML helper output budget is invalid.");
  if (independent && (task.maximumContextFraction !== undefined || !fraction(task.maximumInputContextFraction)
    || !fraction(task.maximumOutputContextFraction))) throw new Error("XML helper independent budget is invalid.");
  if (providerOutputLimit && (!independent || task.maximumOutputContextFraction !== 1)) throw new Error("XML helper provider output budget is invalid.");
  if (task.initialOutputPreferenceTokens !== undefined && (!Number.isSafeInteger(task.initialOutputPreferenceTokens)
    || task.initialOutputPreferenceTokens < 1)) throw new Error("XML helper initial output preference is invalid.");
  // Conservative supported window; runtime independently checks its real route.
  if (independent) return { basis: "estimated", mode: "independent", contextWindowTokens: 256000,
    ...(providerOutputLimit ? { outputLimitPolicy: "remaining-context", requestedOutputTokens: null } : {}),
    ...(task.initialOutputPreferenceTokens === undefined ? {} : { initialOutputPreferenceTokens: task.initialOutputPreferenceTokens }),
    maximumInputContextFraction: task.maximumInputContextFraction, maximumOutputContextFraction: task.maximumOutputContextFraction,
    maximumInputTokens: Math.floor(256000 * task.maximumInputContextFraction), maximumTotalTokens: 256000,
    maximumReviewOutputTokens: outputTokens, estimatedEvidenceTokens: 0, reservedPromptAndEnvelopeTokens: promptTokens,
    reservedOutputTokens: outputTokens, reservedFormatRepairTokens: 0, formatRepairBudgetPolicy: "recount-current-request",
    estimatedInputTokens: 0, estimatedTotalTokens: 0 };
  // Preserve the legacy input envelope and its two-output reserve byte-for-byte.
  return { basis: "estimated", contextWindowTokens: 256000, maximumContextFraction: 0.25,
    maximumTotalTokens: 64000, maximumReviewOutputTokens: outputTokens,
    estimatedEvidenceTokens: 0, reservedPromptAndEnvelopeTokens: promptTokens,
    reservedOutputTokens: outputTokens, reservedFormatRepairTokens: outputTokens, estimatedTotalTokens: 0 };
}

export function finishXmlContextBudget(input) {
  const b = input.contextBudget;
  b.estimatedEvidenceTokens = estimateEvidenceTokens(input) + 32;
  const inputTokens = b.estimatedEvidenceTokens + b.reservedPromptAndEnvelopeTokens;
  if (b.mode === "independent") {
    b.estimatedInputTokens = inputTokens;
    b.reservedOutputTokens = Math.max(0, Math.min(b.maximumReviewOutputTokens,
      Math.floor(b.contextWindowTokens * b.maximumOutputContextFraction), b.contextWindowTokens - inputTokens));
  }
  b.estimatedTotalTokens = inputTokens + b.reservedOutputTokens + b.reservedFormatRepairTokens;
}
