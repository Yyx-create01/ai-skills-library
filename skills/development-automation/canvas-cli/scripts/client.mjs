import { request } from "node:http";
import protocol from "./protocol.json" with { type: "json" };

export class CanvasCliRequestError extends Error {
  constructor(code, message, retryable = false, requestId, issues) {
    super(message);
    this.code = code;
    this.retryable = retryable;
    this.requestId = requestId;
    this.issues = issues;
  }
}

export const requestHelp = (env = process.env) => requestCommand("help", {}, env);

export async function requestCommand(command, input, env = process.env, stepIndex) {
  if (!env.CUSTOM_AGENT_CANVAS_CLI_ORIGIN || !env.CUSTOM_AGENT_CANVAS_CLI_TOKEN) {
    throw new CanvasCliRequestError("canvas_cli_context_unavailable", "Canvas CLI requires the product Runtime execution context.");
  }
  const origin = new URL(env.CUSTOM_AGENT_CANVAS_CLI_ORIGIN);
  if (origin.protocol !== "http:" || origin.hostname !== "127.0.0.1"
    || origin.username || origin.password || origin.pathname !== "/" || origin.search || origin.hash) {
    throw new Error("Invalid Canvas CLI endpoint.");
  }
  let response;
  try {
    response = await requestJson(new URL(`${protocol.apiPrefix}/commands`, origin), env.CUSTOM_AGENT_CANVAS_CLI_TOKEN,
      JSON.stringify({ protocolVersion: protocol.protocolVersion, command, input, ...(stepIndex === undefined ? {} : { stepIndex }) }));
  } catch (error) {
    const write = protocol.commands.find(entry => entry.name === command)?.kind === "write";
    throw new CanvasCliRequestError(write ? "canvas_cli_result_unknown" : "canvas_cli_request_failed",
      error instanceof Error ? error.message : String(error), false, write ? input.requestId : undefined);
  }
  const result = response.body;
  if (!response.ok && result?.ok === false && typeof result.error?.code === "string"
    && typeof result.error.message === "string" && typeof result.error.retryable === "boolean") {
    const unknown = result.error.code === "canvas_cli_internal_error"
      && protocol.commands.find(entry => entry.name === command)?.kind === "write";
    throw new CanvasCliRequestError(unknown ? "canvas_cli_result_unknown" : result.error.code,
      result.error.message, unknown ? false : result.error.retryable, input.requestId, result.error.issues);
  }
  if (!response.ok || result?.ok !== true || typeof result.requestId !== "string"
    || !Object.hasOwn(result, "data")) {
    const write = protocol.commands.find(entry => entry.name === command)?.kind === "write";
    throw new CanvasCliRequestError(write ? "canvas_cli_result_unknown" : "canvas_cli_request_failed",
      "Invalid Canvas CLI response.", false, write ? input.requestId : undefined);
  }
  return result;
}

export function errorOutput(error, fallback = "canvas_cli_request_failed", requestId) {
  const code = error instanceof CanvasCliRequestError ? error.code : fallback;
  const id = requestId ?? (error instanceof CanvasCliRequestError ? error.requestId : undefined);
  const unknown = code === "canvas_cli_result_unknown";
  const type = unknown ? "query-operation" : code === "operation_not_found" ? "verify-scope"
    : ["state_conflict", "constraints_changed", "request_id_conflict"].includes(code) ? "reread-and-replan"
    : /unauthorized|forbidden|unavailable/.test(code) ? "restore-context" : "correct-request";
  return { schemaVersion: 1, ok: false, ...(id ? { requestId: id } : {}), ...(unknown ? { status: "pending" } : {}),
    error: { code, message: error instanceof Error ? error.message : String(error), retryable: false,
      ...(error instanceof CanvasCliRequestError && error.issues ? { issues: error.issues } : {}) },
    nextAction: { type, ...(unknown && id ? { requestId: id } : {}) } };
}

function requestJson(url, token, body) {
  // node:http connects directly to the validated loopback address and never follows redirects.
  return new Promise((resolve, reject) => {
    const req = request(url, {
      method: "POST",
      headers: { authorization: `Bearer ${token}`, "content-type": "application/json", "content-length": Buffer.byteLength(body) },
      signal: AbortSignal.timeout(30_000),
      agent: false,
    }, (res) => {
      const chunks = [];
      let size = 0;
      res.on("data", (chunk) => {
        size += chunk.length;
        if (size > 256 * 1024) {
          res.destroy(new Error("Canvas CLI response exceeds the output budget."));
          return;
        }
        chunks.push(chunk);
      });
      res.on("error", reject);
      res.on("end", () => {
        try {
          resolve({ ok: res.statusCode >= 200 && res.statusCode < 300,
            body: JSON.parse(Buffer.concat(chunks).toString("utf8")) });
        } catch {
          reject(new Error("Invalid Canvas CLI JSON response."));
        }
      });
    });
    req.on("error", reject);
    req.end(body);
  });
}
