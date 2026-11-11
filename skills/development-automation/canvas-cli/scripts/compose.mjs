#!/usr/bin/env bun
import { readInput } from "./arguments.mjs";
import { errorOutput, requestCommand } from "./client.mjs";
import protocol from "./protocol.json" with { type: "json" };

let plan;
try {
  const args = process.argv.slice(2);
  if (args.length !== 2 || args[0] !== "--input") throw new Error('Usage: bun "<skill-root>/scripts/compose.mjs" --input <json-file|->');
  plan = await readInput(args[1]);
  if (Object.keys(plan).some((key) => key !== "steps") || !Array.isArray(plan.steps)
    || plan.steps.length < 1 || plan.steps.length > protocol.composition.maxSteps
    || plan.steps.some((step) => !step || typeof step !== "object"
      || Object.keys(step).some((key) => !["command", "input"].includes(key))
      || !protocol.composition.allowedCommands.includes(step.command)
      || !step.input || typeof step.input !== "object" || Array.isArray(step.input))) {
    throw new Error("Composition requires bounded steps with registered commands and JSON object inputs.");
  }
} catch (error) {
  process.stdout.write(`${JSON.stringify(errorOutput(error, "canvas_cli_invalid_arguments"))}\n`);
  process.exitCode = 2;
  plan = undefined;
}
if (plan) {
  const results = [];
  try {
    for (const [index, step] of plan.steps.entries()) {
      results.push(await requestCommand(step.command, step.input, process.env, index));
    }
    process.stdout.write(`${JSON.stringify({ ok: true, data: { schema: "canvas.cli.composition.v1", results } })}\n`);
  } catch (error) {
    const output = { ...errorOutput(error), completed: results };
    process.stdout.write(`${JSON.stringify(output)}\n`);
    process.exitCode = output.status === "pending" ? 3 : output.error.code === "canvas_cli_invalid_arguments" ? 2 : 1;
  }
}
