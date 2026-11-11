#!/usr/bin/env bun
import { errorOutput, requestCommand } from "./client.mjs";
import { createHelp, parseArguments, readInput } from "./arguments.mjs";
import { executeIndependentItems, planIndependentItems } from "./independent-items.mjs";
import { validateBatchEvidence } from "./batch-evidence.mjs";

let invocation;
let independentItems;
try {
  invocation = parseArguments(process.argv.slice(2));
  invocation.input ??= await readInput(invocation.inputPath);
  validateBatchEvidence(invocation.command, invocation.input);
  independentItems = planIndependentItems(invocation.command, invocation.input);
} catch (error) {
  process.stdout.write(`${JSON.stringify(errorOutput(error, "canvas_cli_invalid_arguments"))}\n`);
  process.exitCode = 2;
  invocation = undefined;
}
if (invocation?.input) {
  try {
    if (invocation.command === "help") {
      process.stdout.write(`${JSON.stringify(createHelp(invocation.input.command, invocation.input.detailed))}\n`);
    } else {
      const response = independentItems
        ? { data: await executeIndependentItems(invocation.command, invocation.input, independentItems) }
        : await requestCommand(invocation.command, invocation.input);
      process.stdout.write(`${JSON.stringify(response.data)}\n`);
      if (response.data.status === "pending" || response.data.status === "accepted") {
        const generationAccepted = response.data.ok === true && typeof response.data.generationId === "string"
          && response.data.terminal === false
          && (response.data.state === "starting" || response.data.state === "running");
        process.exitCode = generationAccepted ? 0 : 3;
      } else if (response.data.valid === false) {
        process.exitCode = 2;
      } else if (["rejected", "conflict", "partial", "failed"].includes(response.data.status)) {
        process.exitCode = 1;
      }
    }
  } catch (error) {
    const output = errorOutput(error, "canvas_cli_request_failed", invocation.input.requestId);
    process.stdout.write(`${JSON.stringify(output)}\n`);
    process.exitCode = output.status === "pending" ? 3 : output.error.code === "canvas_cli_invalid_arguments" ? 2 : 1;
  }
}
