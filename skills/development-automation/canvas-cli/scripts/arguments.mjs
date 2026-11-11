import { createReadStream } from "node:fs";
import protocol from "./protocol.json" with { type: "json" };
import { independentItemsHelp } from "./independent-items.mjs";

// Legacy protocol reads remain executable for existing clients; editing evidence
// is discovered through command options and material history in the public help.
const helpCommands = protocol.commands.filter(entry => !["document.getNode", "document.getNodes"].includes(entry.name));

/** Shared by the managed launcher and the CLI: public syntax resolves to protocol names. */
export function resolveInvocation(args) {
  const helpFlags = new Set(["--help", "-h"]);
  const wantsHelp = args.length === 0 || args[0] === "help" || args.some(arg => helpFlags.has(arg));
  if (wantsHelp) {
    const words = args.filter(arg => !helpFlags.has(arg) && arg !== "--json");
    if (words[0] === "help") words.shift();
    // Preserve the structured help transport entry for compose/API clients.
    if (words[0] === "--file" || words[0] === "--input") {
      return { command: "help", consumed: 1 };
    }
    if (words.some(word => word.startsWith("--"))) throw new Error("Help accepts only an action/type and optional --json.");
    const topic = words.join(" ");
    createHelp(topic); // Reject unknown help topics before granting a managed process.
    return { command: "help", consumed: args.length, helpTopic: topic, detailed: args.includes("--json") };
  }
  const command = protocol.commands.find(entry => entry.cli.split(" ").every((word, index) => args[index] === word));
  if (!command) throw unknownCommandError(args.filter(word => !word.startsWith("--")).slice(0, 2).join(" "));
  return { command: command.name, consumed: command.cli.split(" ").length };
}

export function createHelp(topic = "", detailed = false) {
  const base = { schema: "canvas.cli.help.v1", name: "canvas", protocolVersion: protocol.protocolVersion, catalogScope: "static" };
  const exact = helpCommands.find(entry => entry.cli === topic || entry.name === topic);
  if (exact && exact.name !== "help") {
    return { ...base, level: "command", usage: `canvas ${exact.cli} ${exact.inputModes.includes("flags") ? "[flags | --file request.json]" : "--file request.json"}`,
      command: { name: exact.cli, operation: exact.name, description: exact.description, kind: exact.kind,
        inputModes: exact.inputModes, flags: exact.flags, requiredEvidence: exact.requiredEvidence,
        ...independentItemsHelp(exact, detailed),
        examples: exact.examples, inputExample: exact.inputExample, ...(exact.pagination ? { pagination: exact.pagination } : {}),
        ...(exact.stepReferences ? { stepReferences: exact.stepReferences } : {}),
        ...(exact.resultFields ? { resultFields: exact.resultFields } : {}),
        ...(detailed ? { inputSchema: exact.inputSchema, outputSchema: exact.outputSchema, errorSchema: protocol.errorSchema } : {}),
        ...(exact.guidance ? { guidance: exact.guidance } : {}),
        ...(["generation.resubmit", "generation.get"].includes(exact.name) ? { guidance:
          `${exact.name === "generation.resubmit" ? `${exact.guidance} ` : ""}starting 仅表示 Host 已记录请求，产品内 Runtime 自动等待生成结果；手动 CLI 可使用 generation get 查询原 requestId。running 表示已有远端任务，succeeded 表示生成成功且已写回画布。starting/running 退出码为 0，unknown 为 3，失败为非零；退出码 0 不表示生成完成。查询恢复原任务及画布回执，目标变化时拒绝写回，缺少证据时保持 unknown。` } : {}) },
      input: { maxBytes: protocol.maxInputBytes, stdin: "--file - (only when the current foreground Shell supports stdin; otherwise use a file)",
        ...(exact.kind === "write" || exact.name === "check" ? {
          writes: exact.name === "check"
            ? "输入为待写入的完整 envelope；check 只预检当前快照，不提交或预留状态。"
            : "写入文件使用完整 envelope；恢复保持原 ID 和内容，修改内容或证据分配新 ID。",
        } : {}),
        ...(exact.name === "command.options" || exact.name === "audio.setTtsVoice"
          || exact.requiredEvidence.some(evidence => evidence.kind === "rules") ? {
            dynamicOptions: "command options 必须指定 operation。无节点的媒体模型查询读取模型规范；带节点查询读取画布规则。节点编辑和生成提交需要 nodeId，候选模型可用 --model。",
          } : {}) },
      details: `canvas ${exact.cli} --help --json` };
  }
  if (topic && topic !== "help") {
    const entries = helpCommands.filter(entry => entry.cli.startsWith(`${topic} `));
    if (!entries.length) throw unknownCommandError(topic);
    return { ...base, level: "group", usage: `canvas ${topic} <type-or-action> --help`, commands: entries.map(entry => ({
      name: entry.cli, description: entry.description, help: `canvas ${entry.cli} --help`,
    })) };
  }
  const groups = new Map();
  for (const entry of helpCommands) {
    if (entry.name === "help") continue;
    const group = entry.cli.split(" ")[0];
    if (!groups.has(group)) groups.set(group, { name: group,
      description: protocol.helpGroups[group] ?? entry.description, help: `canvas ${group} --help` });
  }
  return { ...base, level: "catalog", usage: "canvas <action> [type] --help", commands: [...groups.values()] };
}

function unknownCommandError(topic) {
  const group = topic.split(" ")[0];
  const commands = helpCommands.filter(entry => entry.cli.startsWith(`${group} `));
  const help = commands.length ? `canvas ${group} --help` : "canvas --help";
  const available = commands.length ? ` Available commands: ${commands.slice(0, 12).map(entry => entry.cli).join(", ")}.` : "";
  const evidence = group === "document" ? " For editing state evidence, use canvas command options --operation nodes.rename --node-id <actual-node-id>." : "";
  return new Error(`Unknown canvas command or help topic: ${topic.slice(0, 120)}. Run ${help}.${available}${evidence}`);
}

export function parseArguments(args) {
  const resolved = resolveInvocation(args);
  if (resolved.helpTopic !== undefined) return { command: "help", input: { command: resolved.helpTopic || undefined, detailed: resolved.detailed } };
  const command = protocol.commands.find(entry => entry.name === resolved.command);
  const rest = args.slice(resolved.consumed);
  if (rest[0] === "--file" || rest[0] === "--input") {
    if (rest.length !== 2 || !rest[1]) throw new Error("--file cannot be combined with business or request flags.");
    return { command: command.name, inputPath: rest[1] };
  }
  if (!command.inputModes.includes("flags")) throw new Error(`canvas ${command.cli} requires --file <request.json|->.`);
  const output = command.kind === "write" ? { schemaVersion: 1, operation: command.name, input: {}, preconditions: {} } : {};
  const seen = new Set(); const move = {};
  for (let i = 0; i < rest.length;) {
    const name = rest[i++];
    const flag = command.flags.find(f => f.name === name || f.aliases?.includes(name));
    if (!flag) throw new Error(`Unsupported flag: ${name}. Run canvas ${command.cli} --help.`);
    if (seen.has(flag.name) && !flag.repeatable) throw new Error(`Duplicate flag: ${name}.`);
    seen.add(flag.name);
    const values = rest.slice(i, i + flag.arity); i += flag.arity;
    if (values.length !== flag.arity) throw new Error(`${name} requires ${flag.arity} value(s).`);
    let value = flag.arity === 0 ? structuredClone(flag.value) : values[0];
    if (["number", "integer"].includes(flag.type)) {
      if (!value.trim() || !Number.isFinite(Number(value)) || flag.type === "integer" && !Number.isInteger(Number(value))) throw new Error(`Expected ${flag.type} for ${name}.`);
      value = Number(value);
    }
    if (flag.type === "boolean" && flag.arity !== 0) {
      if (!["true", "false"].includes(value)) throw new Error(`Expected true or false for ${name}.`);
      value = value === "true";
    }
    if (flag.enum && !flag.enum.includes(value)) throw new Error(`Invalid value for ${name}; allowed: ${flag.enum.join(", ")}.`);
    const parts = flag.path.split(".");
    let target = parts[0] === "move" ? move : output;
    if (parts[0] === "move") parts.shift();
    const key = parts.pop();
    for (const part of parts) target = target[part] ??= {};
    if (flag.arity === 2) {
      const map = target[key] ??= {};
      if (Object.hasOwn(map, value)) throw new Error("Duplicate node state.");
      Object.defineProperty(map, value, { value: values[1], enumerable: true });
    } else if (flag.repeatable) (target[key] ??= []).push(value);
    else target[key] = value;
  }
  for (const flag of command.flags) if (flag.required && !seen.has(flag.name)) throw new Error(`Missing required flag: ${flag.name}.`);
  if (command.name === "document.getMediaHistory") {
    if (seen.has("--queries")) {
      if (seen.size !== 1) throw new Error("--queries cannot be combined with other flags; bind each node and its pagination inside its query.");
      output.queries = JSON.parse(output.queries);
      if (!Array.isArray(output.queries) || !output.queries.length || output.queries.length > 50) throw new Error("--queries requires 1–50 query objects.");
    } else {
      const nodeIds = output.nodeId ?? [];
      if (!nodeIds.length) throw new Error("Missing required flag: --node-id.");
      if (nodeIds.length > 50) throw new Error("Provide at most 50 queries.");
      if (nodeIds.length > 1 && output.cursor) throw new Error("Multiple nodes with cursors require --queries to bind each cursor to its node.");
      output.nodeId = nodeIds[0];
      if (nodeIds.length > 1) return { command: command.name, input: { queries: nodeIds.map(nodeId => ({ ...output, nodeId })) } };
    }
  }
  if (command.name === "command.options") {
    if (seen.has("--queries")) {
      if (seen.size !== 1) throw new Error("--queries cannot be combined with other flags; bind all parameters inside each query.");
      output.queries = JSON.parse(output.queries);
      if (!Array.isArray(output.queries) || !output.queries.length || output.queries.length > 50) throw new Error("--queries requires 1–50 query objects.");
    } else {
      const operations = output.operation ?? [];
      const models = output.model ?? [];
      if (!operations.length) throw new Error("Missing required flag: --operation.");
      if (operations.length > 1 && (models.length || Object.keys(output).some(key => key !== "operation"))) {
        throw new Error("Multiple operations with query parameters require --queries to bind each operation explicitly.");
      }
      if (operations.length > 50 || models.length > 50) throw new Error("Provide at most 50 queries.");
      output.operation = operations[0];
      if (models.length) output.model = models[0];
      if (operations.length > 1 || models.length > 1) {
        const queries = operations.length > 1 ? operations.map(operation => ({ operation }))
          : models.map(model => ({ ...output, model }));
        return { command: command.name, input: { queries } };
      }
    }
  }
  if (command.name === "nodes.move") {
    output.input.items = [{ nodeId: move.nodeId, position: { x: move.x, y: move.y } }];
    if (output.preconditions.targetStateToken) {
      if (Object.hasOwn(output.preconditions.nodeStateTokens ?? {}, move.nodeId)) throw new Error("Provide one state token per target.");
      output.preconditions.nodeStateTokens ??= {};
      Object.defineProperty(output.preconditions.nodeStateTokens, move.nodeId, { value: output.preconditions.targetStateToken, enumerable: true });
      delete output.preconditions.targetStateToken;
    }
  }
  if (command.name === "operation.get" && Number(Object.hasOwn(output, "requestId")) + Number(Object.hasOwn(output, "operationId")) !== 1) throw new Error("Provide exactly one of --request-id and --operation-id.");
  if (command.name === "document.getNodes" && output.parentId && output.organizerId) throw new Error("Provide one of --parent-id and --organizer-id.");
  if (command.requiredEvidence.some(e => e.kind === "target" && e.required)) {
    const input = output.input;
    const ids = [input.nodeId, input.groupId, input.organizerId, input.characterSetId, input.storyboardId, ...(input.nodeIds ?? []), ...(input.memberIds ?? []), ...(input.items ?? []).map(item => item.nodeId)].filter(Boolean);
    if (ids.some(id => !output.preconditions.nodeStateTokens?.[id] && !(ids.length === 1 && output.preconditions.targetStateToken))) throw new Error("Provide query state tokens for every target using --target-state-token or --node-state <nodeId> <token>.");
  }
  if (command.name === "generation.resubmit" && Object.keys(output.preconditions).length === 0) delete output.preconditions;
  return { command: command.name, input: output };
}

export async function readInput(path) {
  if (path === undefined) return {};
  const chunks = [];
  let length = 0;
  const source = path === "-" ? process.stdin : createReadStream(path, { start: 0, end: protocol.maxInputBytes });
  for await (const chunk of source) {
    length += chunk.length;
    if (length > protocol.maxInputBytes) throw new Error("Canvas CLI input exceeds the input budget.");
    chunks.push(chunk);
  }
  const input = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(Buffer.concat(chunks)));
  if (!input || typeof input !== "object" || Array.isArray(input)) throw new Error("Canvas CLI input must be a JSON object.");
  return input;
}
