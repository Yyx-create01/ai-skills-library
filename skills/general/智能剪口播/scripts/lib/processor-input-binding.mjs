import { nativeSentenceRows } from "./cleanup.mjs";
import { digest } from "./xml-source.mjs";
import { topicHelpers } from "./topic-protocol.mjs";

// 原素材在 prepare_source 冻结，草稿在首次 analyze 冻结；分页不得替换输入事实。
export function freezeTranscriptEvidence(ledger, transcripts) {
  const rows = nativeSentenceRows(transcripts), fingerprint = digest(transcripts);
  if (ledger.transcriptFingerprint !== undefined) {
    if (ledger.transcriptFingerprint !== fingerprint || JSON.stringify(ledger.nativeSentenceRows) !== JSON.stringify(rows)) {
      throw new Error("source_transcript_evidence_changed");
    }
    return ledger;
  }
  if (ledger.nativeSentenceRows !== undefined && JSON.stringify(ledger.nativeSentenceRows) !== JSON.stringify(rows)) {
    throw new Error("source_native_sentence_evidence_changed");
  }
  return { ...ledger, nativeSentenceRows: rows, transcriptFingerprint: fingerprint };
}

export function requireTranscriptEvidence(ledger) {
  if (!Array.isArray(ledger.nativeSentenceRows)) {
    throw new Error("source_ledger_not_analyzed: use the frozen source_ledger output before starting review stages; do not switch ledgers for existing results");
  }
}

// 只报告错误槽位，不搬移、丢弃或改写模型证据；完整页及来源校验仍由各流程执行。
export function validateEvidenceSlots(operation, keys, values, topics) {
  if (!["prepare_source", "analyze"].includes(operation)) {
    values.forEach((value, index) => {
      if (topicHelpers.includes(value?.helperId)) {
        throw new Error(`processor_topic_evidence_in_cleanup_slot: ${keys[index]} contains ${value.helperId}; rNNN accepts cleanup results only`);
      }
    });
  }
  for (const [key, value] of topics) {
    const helper = /^t\d{3}$/u.test(key) ? topicHelpers[0] : key === "topic_plan" ? topicHelpers[1] : topicHelpers[2];
    if (value?.helperId !== helper) throw new Error(`processor_topic_slot_helper_mismatch: ${key} requires ${helper}`);
  }
}
