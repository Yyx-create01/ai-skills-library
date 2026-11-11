import protocol from "./protocol.json" with { type: "json" };
import { CanvasCliRequestError } from "./client.mjs";

const commands = new Map(protocol.commands.map(command => [command.name, command]));
const batch = commands.get("batch");
const nodeResultFields = new Set(batch.stepReferences.fields);
const createsNodes = new Set(["text.add", "link.add", "image.add", "video.add", "audio.add",
  "characterGroup.add", "characterSet.create", "storyboard.create", "group.create", "assetOrganizer.create"]);
const isObject = value => value !== null && typeof value === "object" && !Array.isArray(value);
const isToken = value => typeof value === "string" && value.length > 0 && value.length <= 512;
const pointerKey = value => value.replace(/~/g, "~0").replace(/\//g, "~1");

/** Check evidence presence before transport; the Host verifies tokens against its transaction baseline. */
export function validateBatchEvidence(command, request) {
  if (command !== "batch" && !(command === "check" && request?.operation === "batch")) return;
  const fail = (path, message, step) => {
    throw new CanvasCliRequestError("canvas_cli_invalid_arguments", message, false,
      typeof request?.requestId === "string" ? request.requestId : undefined,
      [{ path, message, operation: step?.operation ?? "batch", ...(step?.stepId ? { stepId: step.stepId } : {}) }]);
  };
  if (!isObject(request) || request.operation !== "batch") fail("/operation", "batch 需要 operation=batch 的完整请求。");
  const steps = request.input?.steps;
  if (!Array.isArray(steps) || !steps.length || steps.length > batch.inputSchema.properties.input.properties.steps.maxItems) {
    fail("/input/steps", "batch 需要 1–32 个步骤。");
  }
  const readConditions = (value, path, step) => {
    if (value === undefined) return {};
    if (!isObject(value)) fail(path, "preconditions 必须是对象。", step);
    if (Object.hasOwn(value, "nodeStateTokens") && !isObject(value.nodeStateTokens)) {
      fail(`${path}/nodeStateTokens`, "nodeStateTokens 必须是按节点 ID 索引的对象。", step);
    }
    return value;
  };
  const top = readConditions(request.preconditions, "/preconditions");
  const results = new Map();
  for (const [index, step] of steps.entries()) {
    const path = `/input/steps/${index}`;
    if (!isObject(step) || !isToken(step.stepId) || results.has(step.stepId)) {
      fail(`${path}/stepId`, "每个步骤需要唯一的 stepId。", step);
    }
    const descriptor = commands.get(step.operation);
    if (!descriptor || descriptor.kind !== "write" || ["batch", "generation.resubmit"].includes(step.operation)) {
      fail(`${path}/operation`, "步骤必须是独立画布编辑操作。", step);
    }
    if (!isObject(step.input)) fail(`${path}/input`, "步骤 input 必须是对象。", step);
    const own = readConditions(step.preconditions, `${path}/preconditions`, step);
    const allowed = descriptor.inputSchema.properties.preconditions.properties;
    for (const key of Object.keys(own)) {
      if (!Object.hasOwn(allowed, key)) fail(`${path}/preconditions/${pointerKey(key)}`, "该条件不适用于此操作。", step);
    }
    const preconditions = { ...top, ...own, nodeStateTokens: { ...top.nodeStateTokens, ...own.nodeStateTokens } };
    const resolveTarget = (value, targetPath) => {
      if (isToken(value)) return { nodeId: value };
      const ref = isObject(value) ? value.stepResult : undefined;
      if (!isObject(ref) || Object.keys(value).length !== 1
        || Object.keys(ref).some(key => !["stepId", "field"].includes(key))
        || !nodeResultFields.has(ref.field) || !results.get(ref.stepId)?.has(ref.field)) {
        fail(targetPath, "节点 ID 必须是真实 ID 或前序步骤公开的节点结果引用。", step);
      }
      return results.get(ref.stepId).get(ref.field);
    };
    const targets = [];
    const collectTarget = (value, targetPath) => targets.push(resolveTarget(value, targetPath));
    for (const key of ["nodeId", "groupId", "organizerId", "characterSetId", "storyboardId"]) {
      if (Object.hasOwn(step.input, key)) collectTarget(step.input[key], `${path}/input/${key}`);
    }
    for (const key of ["nodeIds", "memberIds", "items"]) {
      if (!Object.hasOwn(step.input, key)) continue;
      if (!Array.isArray(step.input[key])) fail(`${path}/input/${key}`, `${key} 必须是数组。`, step);
      step.input[key].forEach((value, itemIndex) => {
        const itemPath = `${path}/input/${key}/${itemIndex}`;
        collectTarget(key === "items" ? value?.nodeId : value, key === "items" ? `${itemPath}/nodeId` : itemPath);
      });
    }
    for (const target of targets) {
      if (target.created) continue;
      const mapToken = Object.hasOwn(allowed, "nodeStateTokens") && Object.hasOwn(preconditions.nodeStateTokens, target.nodeId)
        ? preconditions.nodeStateTokens[target.nodeId] : undefined;
      const singleTarget = targets.length === 1 && Object.hasOwn(allowed, "targetStateToken");
      const token = mapToken ?? (singleTarget ? preconditions.targetStateToken : undefined);
      if (!isToken(token)) {
        const field = singleTarget && mapToken === undefined ? "targetStateToken" : `nodeStateTokens/${pointerKey(target.nodeId)}`;
        fail(`${path}/preconditions/${field}`, `缺少目标 ${target.nodeId} 的状态凭证；可在顶层或当前步骤提供。`, step);
      }
    }
    const needsRules = descriptor.requiredEvidence.some(evidence => evidence.kind === "rules"
      && (evidence.required || Object.hasOwn(step.input, "generationInput")));
    if (needsRules && !isToken(preconditions.constraintsToken)) {
      fail(`${path}/preconditions/constraintsToken`, "生成输入需要 command options 返回的 constraintsToken；新建节点同样需要。", step);
    }
    const output = new Map();
    if (createsNodes.has(step.operation)) {
      for (const field of descriptor.resultFields ?? []) {
        if (nodeResultFields.has(field)) output.set(field, { created: true });
      }
    } else if (step.operation === "group.addMembers") {
      output.set("nodeId", resolveTarget(step.input.groupId, `${path}/input/groupId`));
    } else if (step.operation === "storyboard.addMembers") {
      output.set("nodeId", resolveTarget(step.input.storyboardId, `${path}/input/storyboardId`));
    } else if (step.operation === "assetOrganizer.addMembers") {
      // addMembers returns the input organizer, which may itself come from an earlier step.
      output.set("nodeId", resolveTarget(step.input.organizerId, `${path}/input/organizerId`));
    }
    results.set(step.stepId, output);
  }
}
