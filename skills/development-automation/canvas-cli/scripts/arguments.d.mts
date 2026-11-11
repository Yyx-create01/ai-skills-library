export interface CanvasHelp {
  schema: string;
  name: string;
  protocolVersion: number;
  level: "catalog" | "group" | "command";
  usage: string;
  catalogScope: "static";
  commands?: Array<{ name: string; description: string; help: string }>;
  command?: { name: string; operation: string; description: string; kind: string; inputSchema?: unknown; inputModes: string[]; flags: unknown[]; requiredEvidence: unknown[]; examples: unknown[]; outputSchema?: unknown; guidance?: string };
  input?: { maxBytes: number; stdin: string; writes?: string; dynamicOptions?: string };
}
export function createHelp(topic?: string, detailed?: boolean): CanvasHelp;
export function resolveInvocation(args: string[]): { command: string; consumed: number; helpTopic?: string; detailed?: boolean };
export function parseArguments(args: string[]): { command: string; input?: Record<string, unknown>; inputPath?: string };
export function readInput(path?: string): Promise<Record<string, unknown>>;
