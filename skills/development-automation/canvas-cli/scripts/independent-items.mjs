import { createHash } from "node:crypto";
import { errorOutput, requestCommand } from "./client.mjs";

const operations = new Set(["text.add", "link.add", "image.add", "video.add", "audio.add", "characterGroup.add"]);
const edits = new Set(["nodes.rename", "text.setContent", "node.replaceMaterial", "node.setGenerationInput",
  "image.setAssetType", "audio.setSubType", "audio.setTtsVoice", "audio.setSpeechRate"]);
const isObject = value => value !== null && typeof value === "object" && !Array.isArray(value);
const isId = value => typeof value === "string" && value.length > 0 && value.length <= 512;
export const maxIndependentItems = 32;

/** CLI input sugar: each item remains an ordinary Host request with its own durable identity. */
export function planIndependentItems(command, envelope) {
  if (command === "operation.get" && isObject(envelope) && Object.hasOwn(envelope, "requestIds")) {
    const ids = envelope.requestIds;
    if (Object.keys(envelope).length !== 1 || !Array.isArray(ids) || !ids.length || ids.length > maxIndependentItems
      || ids.some(id => !isId(id)) || new Set(ids).size !== ids.length) {
      throw new Error("operation get requires 1–32 unique requestIds.");
    }
    return ids.map(requestId => ({ itemId: requestId, request: { requestId } }));
  }
  const operation = command === "check" ? envelope?.operation : command;
  if (!(operations.has(operation) || edits.has(operation)) || !isObject(envelope?.input) || !Object.hasOwn(envelope.input, "items")) return undefined;
  if (envelope.schemaVersion !== 1 || envelope.operation !== operation || !isId(envelope.requestId)
    || Object.keys(envelope).some(key => !["schemaVersion", "requestId", "operation", "input"].includes(key))
    || Object.keys(envelope.input).some(key => key !== "items")
    || !Array.isArray(envelope.input.items) || !envelope.input.items.length || envelope.input.items.length > maxIndependentItems) {
    throw new Error("Independent writes require schemaVersion, requestId, operation and input.items (1–32 items); put preconditions on each item.");
  }
  const ids = new Set();
  const targets = new Set();
  // Validate identities before any write. Business input is validated independently by the Host.
  return envelope.input.items.map(item => {
    if (!isObject(item) || !isId(item.itemId) || ids.has(item.itemId)
      || !Object.hasOwn(item, "input")
      || Object.keys(item).some(key => !["itemId", "input", "preconditions"].includes(key))) {
      throw new Error("Each item requires a unique itemId and input, with optional preconditions.");
    }
    ids.add(item.itemId);
    if (edits.has(operation)) {
      const nodeId = item.input?.nodeId;
      if (!isId(nodeId) || targets.has(nodeId)) throw new Error("Independent edits require distinct nodeId targets before any write.");
      targets.add(nodeId);
    }
    // Keep existing add identities stable across CLI upgrades.
    const prefix = operations.has(operation) ? "add-item" : "edit-item";
    const requestId = `${prefix}:${createHash("sha256").update(JSON.stringify([envelope.requestId, operation, item.itemId])).digest("hex")}`;
    return { itemId: item.itemId, request: { schemaVersion: 1, requestId, operation, input: item.input,
      ...(Object.hasOwn(item, "preconditions") ? { preconditions: item.preconditions } : {}) } };
  });
}

export async function executeIndependentItems(command, envelope, plan, send = requestCommand) {
  const items = [];
  for (const item of plan) {
    let output;
    try { output = (await send(command, item.request)).data; }
    catch (error) { output = errorOutput(error, "canvas_cli_request_failed", item.request.requestId); }
    const status = output.status === "pending" || output.status === "accepted" ? "pending"
      : command === "check" && output.valid === true ? "checked"
      : ["applied", "noop"].includes(output.status) ? output.status : "failed";
    items.push({ ...output, itemId: item.itemId, requestId: item.request.requestId, status });
  }
  const succeeded = items.filter(item => ["applied", "noop", "checked"].includes(item.status)).length;
  const pending = items.filter(item => item.status === "pending").length;
  const failed = items.length - succeeded - pending;
  return { schemaVersion: 1, ok: true, ...(envelope.requestId ? { requestId: envelope.requestId } : {}), operation: envelope.operation ?? command,
    status: pending ? "pending" : failed ? succeeded ? "partial" : "failed" : ["check", "operation.get"].includes(command) ? "ok" : "applied",
    ...(command === "check" ? { valid: !failed && !pending } : {}),
    summary: { total: items.length, succeeded, failed, pending }, items,
    nextAction: { type: pending ? "query-items" : failed ? "inspect-items" : "done" } };
}

export function independentItemsHelp(descriptor, detailed) {
  if (descriptor.name === "operation.get") return { bulk: { execution: "independent", maxItems: maxIndependentItems,
    description: "--file 接收 {requestIds:[逐项请求 ID]}，分别查询恢复，结果按输入顺序返回；一个请求失败不阻止其他查询。",
    inputExample: { requestIds: ["request-1", "request-2"] },
    ...(detailed ? { inputSchema: { type: "object", additionalProperties: false, required: ["requestIds"], properties: {
      requestIds: { type: "array", minItems: 1, maxItems: maxIndependentItems, uniqueItems: true,
        items: { type: "string", minLength: 1, maxLength: 512 } } } } } : {}) } };
  if (!(operations.has(descriptor.name) || edits.has(descriptor.name))) return {};
  const itemSchema = { ...descriptor.inputSchema,
    properties: { itemId: { type: "string", minLength: 1, maxLength: 512 },
      input: descriptor.inputSchema.properties.input, preconditions: descriptor.inputSchema.properties.preconditions },
    required: ["itemId", "input", ...(descriptor.inputSchema.required.includes("preconditions") ? ["preconditions"] : [])] };
  return { bulk: { execution: "independent", maxItems: maxIndependentItems,
    description: "input.items 接收 {itemId,input,preconditions?}。各项独立事务，失败后继续；编辑目标不得重复，每项携带所需证据。requestId 与 itemId 保持稳定，恢复使用逐项 requestId。",
    inputExample: { schemaVersion: 1, requestId: "create-items-1", operation: descriptor.name,
      input: { items: [{ itemId: "first", input: descriptor.inputExample.input,
        ...(descriptor.inputExample.preconditions ? { preconditions: descriptor.inputExample.preconditions } : {}) }] } },
    ...(detailed ? { inputSchema: { type: "object", additionalProperties: false,
      required: ["schemaVersion", "requestId", "operation", "input"],
      properties: { schemaVersion: { const: 1 }, requestId: { type: "string", minLength: 1, maxLength: 512 },
        operation: { const: descriptor.name }, input: { type: "object", additionalProperties: false, required: ["items"],
          properties: { items: { type: "array", minItems: 1, maxItems: maxIndependentItems, items: itemSchema } } } } },
      resultStatuses: ["applied", "partial", "failed", "pending"],
      resultFields: ["summary", "items[].itemId", "items[].requestId", "items[].status", "items[].result", "items[].error"] } : {}) } };
}
