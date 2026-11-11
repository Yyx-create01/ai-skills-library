export function processorFixture(values = [], args = {}, ledger = { schema: "studio.edit.speaker-cut.input-ledger.v1", mode: "assets", nativeSentenceRows: [], targetDraftWasEmpty: true, baseline: { input_hash: "fixture", current_draft_ref: "draft", source_snapshot_ref: "artifact://fixture/snapshot" } }) {
  const store = new Map([["input://ledger", ledger]]), refs = { ledger: "input://ledger", source_snapshot: "input://snapshot" };
  values.forEach((v, i) => { const key = `r${String(i).padStart(3, "0")}`; refs[key] = `input://${key}`; store.set(refs[key], v); });
  const runtime = { arguments: args, execution: { input_refs: refs }, readSnapshot: () => ({ draft: ledger.baseline }),
    readJsonRef: ref => store.get(ref), readTextRef: ref => store.get(ref),
    writeJson: (path, value) => { store.set(`output://${path}`, value); return `output://${path}`; },
    writeText: (path, value) => { store.set(`output://${path}`, value); return `output://${path}`; } };
  return { runtime, store };
}
