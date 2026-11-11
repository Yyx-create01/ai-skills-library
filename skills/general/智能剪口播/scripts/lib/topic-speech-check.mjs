// 模型判断语义，脚本只验证最终段落的检查覆盖、已播放承接和放行状态。
export function validateTopicSpeechCheck(check, previousUnits, status) {
  const keys = ["opening", "contextUnitIds", "closure", "meaning"];
  if (!check || typeof check !== "object" || Array.isArray(check)
    || Object.keys(check).length !== keys.length || keys.some(key => !Object.hasOwn(check, key))
    || !["standalone", "contextual", "unresolved"].includes(check.opening)
    || !["complete", "unresolved"].includes(check.closure)
    || !["preserved", "unresolved"].includes(check.meaning)
    || !Array.isArray(check.contextUnitIds)
    || check.contextUnitIds.some(id => typeof id !== "string" || !/^u[1-9][0-9]*$/u.test(id))
    || new Set(check.contextUnitIds).size !== check.contextUnitIds.length) {
    throw new Error("topic_speech_check_missing_or_invalid");
  }
  if ((check.opening === "contextual") !== (check.contextUnitIds.length > 0)) {
    throw new Error("topic_speech_context_declaration_mismatch");
  }
  if (check.contextUnitIds.some(id => !previousUnits.has(id))) {
    throw new Error("topic_speech_context_not_previously_played");
  }
  if (status !== "blocked" && [check.opening, check.closure, check.meaning].includes("unresolved")) {
    throw new Error("topic_unresolved_speech_cannot_be_delivered");
  }
}
