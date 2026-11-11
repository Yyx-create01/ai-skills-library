import { createHash } from "node:crypto";

export const CUT_DRAFT_STATE_SCHEMA = "speaker-cut-selection-state/v1";
export const CUT_DRAFT_STATE_OUTPUT_ID = "cut_draft_state";

const hash = value => createHash("sha256")
  .update(typeof value === "string" ? value : JSON.stringify(value))
  .digest("hex");
const stable = value => Array.isArray(value) ? value.map(stable)
  : value && typeof value === "object"
    ? Object.fromEntries(Object.keys(value).sort().map(key => [key, stable(value[key])]))
    : value;

export function compileCutDraftState({ selection, currentDraftRef, sourceSnapshotRef, cutMode, finalPlan }) {
  if (typeof selection !== "string" || !selection.length) throw new Error("cut_draft_state_selection_required");
  if (currentDraftRef !== undefined && currentDraftRef !== null
    && (typeof currentDraftRef !== "string" || !currentDraftRef)) throw new Error("cut_draft_state_current_draft_ref_invalid");
  if (typeof sourceSnapshotRef !== "string" || !sourceSnapshotRef.startsWith("artifact://")) {
    throw new Error("cut_draft_state_source_snapshot_ref_required");
  }
  if (!["clean_cut", "topic_cut"].includes(cutMode)) throw new Error("cut_draft_state_cut_mode_invalid");
  const lines = selection.split("\n").filter(Boolean);
  if (lines.at(-1) !== "draft.apply();" || lines.filter(line => line === "draft.apply();").length !== 1) {
    throw new Error("cut_draft_state_final_apply_required");
  }
  const selectionActionCount = lines.length - 1;
  if (selectionActionCount < 1) throw new Error("cut_draft_state_empty_selection");
  const body = {
    schema: CUT_DRAFT_STATE_SCHEMA,
    cutMode,
    currentDraftRef: currentDraftRef ?? null,
    sourceSnapshotRef,
    selectionExpression: selection,
    selectionSha256: hash(selection),
    selectionActionCount,
    selectionTextChars: selection.length,
    selectionLineCount: lines.length,
    finalPlanSha256: hash(stable(finalPlan)),
  };
  return { ...body, stateSha256: hash(stable(body)) };
}
