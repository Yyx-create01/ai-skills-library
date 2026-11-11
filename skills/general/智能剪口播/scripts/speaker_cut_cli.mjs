#!/usr/bin/env node
import { pathToFileURL } from "node:url";
import { createProcessorScriptRuntime } from "../../_lib/processor-script-sdk.mjs";
import { runCleanupProcessor } from "./lib/processor.mjs";
import { redReferenceOperations, runRedReferenceProcessor } from "./red-reference/processor.mjs";
import { TopicCutBlockedError } from "./lib/topic-cut.mjs";

export async function runSpeakerCutProcessor(runtime, processors = {}) {
  if (redReferenceOperations.includes(runtime.arguments.operation)) {
    return (processors.redReference ?? runRedReferenceProcessor)(runtime);
  }
  return (processors.cleanup ?? runCleanupProcessor)(runtime);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const runtime = createProcessorScriptRuntime();
  try { runtime.finish(await runSpeakerCutProcessor(runtime)); }
  catch (error) { runtime.finish({ status: "blocked", error_code: redReferenceOperations.includes(runtime.arguments.operation) ? "red_reference_precondition_failed" : "cleanup_input_or_plan_failed", reason: error.message, retryable: false,
    ...(error instanceof TopicCutBlockedError ? { summary: error.summary } : {}) }); }
}
