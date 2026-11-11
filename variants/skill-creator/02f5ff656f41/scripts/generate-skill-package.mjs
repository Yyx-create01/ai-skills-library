#!/usr/bin/env node

import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";

const moduleCategories = new Set(["structure", "shots", "processor", "editing"]);
const skillCategories = new Set([...moduleCategories, "workflow"]);
const processorSubCategories = new Set(["text", "image", "video", "audio"]);

const inputPath = process.argv[2];
const outputRoot = resolve(process.argv[3] ?? process.cwd());
const rawInput = inputPath ? readFileSync(inputPath, "utf8") : readFileSync(0, "utf8");
const input = JSON.parse(rawInput);
const batchMode = Array.isArray(input.skills);
const packageInputs = batchMode ? input.skills : [input];
if (packageInputs.length === 0) {
  throw new Error("At least one Skill package is required.");
}

const seenSkillNames = new Set();
const generatedSkills = packageInputs.map((packageInput) => {
  const skillName = normalizeSkillName(packageInput?.name);
  if (!skillName) {
    throw new Error("Skill name is required.");
  }
  if (seenSkillNames.has(skillName)) {
    throw new Error(`Duplicate Skill name: ${skillName}`);
  }
  seenSkillNames.add(skillName);

  const skillRoot = join(outputRoot, skillName);
  const packageFiles = skillPackageFiles(packageInput, skillName);
  for (const file of packageFiles) {
    const relativePath = safeRelativePath(file.path);
    const fullPath = join(skillRoot, relativePath);
    mkdirSync(dirname(fullPath), { recursive: true });
    writeFileSync(fullPath, file.content, "utf8");
  }
  return {
    skillName,
    root: skillRoot,
    files: packageFiles.map((file) => file.path),
  };
});

console.log(JSON.stringify(batchMode
  ? { ok: true, skills: generatedSkills }
  : { ok: true, ...generatedSkills[0] }, null, 2));

function skillPackageFiles(input, skillName) {
  const displayName = cleanString(input.displayName).replace(/\s+/g, " ");
  if (input.displayName !== undefined && !displayName) {
    throw new Error("Skill displayName must be a non-empty string.");
  }
  const metadata = typeof input.metadata === "object" && input.metadata ? input.metadata : {};
  const category = requireCategory(metadata.category);
  const subCategory = category === "processor" && processorSubCategories.has(metadata.sub_category)
    ? metadata.sub_category
    : undefined;
  const allowedTools = cleanString(metadata["allowed-tools"] ?? metadata.allowedTools);
  const description = cleanString(input.description);
  if (!description) {
    throw new Error("Skill description is required.");
  }

  const references = fileEntries(input.references, "references");
  const scripts = fileEntries(input.scripts, "scripts");
  const assets = fileEntries(input.assets, "assets");
  const modules = workflowModuleEntries(input.modules, category);
  const moduleReferences = workflowModuleReferenceEntries(modules);
  assertUniquePaths([...moduleReferences, ...references]);
  const clarificationReference = references.find((entry) => entry.path === "references/clarification.md")?.path;
  const readingOrder = [
    ...(clarificationReference ? [clarificationReference] : []),
    ...[...moduleReferences, ...references].map((entry) => entry.path).filter((path) => path !== clarificationReference),
  ];
  const promptContract = promptContractEntry(input.promptContract, category, skillName);

  return [
    {
      path: "SKILL.md",
      content: skillMarkdown({
        skillName,
        displayName,
        description,
        category,
        subCategory,
        allowedTools,
        overview: cleanString(input.overview),
        inputs: stringArray(input.inputs),
        outputs: stringArray(input.outputs),
        workflow: stringArray(input.workflow),
        readingOrder,
        clarificationReference,
        modules,
        promptContract,
        shotTable: shotTableEntry(input.shotTable, category, skillName),
      }),
    },
    ...moduleReferences,
    ...references,
    ...scripts,
    ...assets,
  ];
}

function skillMarkdown(input) {
  const metadataLines = [
    "metadata:",
    `  category: ${yamlScalar(input.category)}`,
    ...(input.subCategory ? [`  sub_category: ${yamlScalar(input.subCategory)}`] : []),
    ...(input.allowedTools ? [`  allowed-tools: ${yamlScalar(input.allowedTools)}`] : []),
  ];
  return [
    "---",
    `skillId: ${yamlScalar(input.skillName)}`,
    `name: ${yamlScalar(input.displayName || input.skillName)}`,
    `description: ${yamlScalar(input.description)}`,
    ...metadataLines,
    "---",
    "",
    `# ${input.displayName || titleFromSkillName(input.skillName)}`,
    "",
    input.overview || "说明本 Skill 的稳定能力、适用场景和交付目标。",
    "",
    "## 输入",
    "",
    bulletList(input.inputs),
    "",
    "## 输出",
    "",
    bulletList(input.outputs),
    "",
    ...(input.clarificationReference ? [
      "## 使用前确认",
      "",
      `创作前读取 \`${input.clarificationReference}\`，对照本次输入、已确认要求和授权默认，只合并询问尚未解决的适用项；无需询问时直接继续。后续出现新缺口时按同一指引补齐，再从当前步骤继续。`,
      "",
    ] : []),
    ...(input.modules.length > 0 ? [
      "## 能力模块",
      "",
      ...input.modules.flatMap(moduleSummaryMarkdown),
    ] : []),
    ...(input.promptContract ? promptContractMarkdown(input.promptContract, 2) : []),
    ...(input.shotTable ? ["## 分镜表", "", input.shotTable, ""] : []),
    "## Workflow",
    "",
    numberedList(input.workflow),
    "",
    ...(input.readingOrder.length > 0 ? [
      "## Reading Order",
      "",
      numberedList(input.readingOrder.map((path) => `\`${path}\``)),
      "",
    ] : []),
  ].join("\n");
}

function requireCategory(value) {
  const category = cleanString(value);
  if (!skillCategories.has(category)) {
    throw new Error(`metadata.category must be one of: ${Array.from(skillCategories).join(", ")}.`);
  }
  return category;
}

function workflowModuleEntries(value, category) {
  if (category !== "workflow") {
    if (Array.isArray(value) && value.length > 0) {
      throw new Error("Only workflow Skills may declare internal modules.");
    }
    return [];
  }
  if (!Array.isArray(value) || value.length === 0) {
    throw new Error("Workflow Skills must declare at least one module.");
  }
  const modules = value.map((entry) => ({
    id: normalizeSkillName(entry?.id),
    category: cleanString(entry?.category),
    objective: cleanString(entry?.objective),
    inputs: stringArray(entry?.inputs),
    rules: stringArray(entry?.rules),
    outputs: stringArray(entry?.outputs),
    shotTable: shotTableEntry(entry?.shotTable, cleanString(entry?.category), cleanString(entry?.id) || "workflow module"),
    promptContract: promptContractEntry(entry?.promptContract, cleanString(entry?.category), cleanString(entry?.id) || "workflow module"),
  }));
  for (const module of modules) {
    if (!module.id || !moduleCategories.has(module.category)) {
      throw new Error("Workflow modules require a unique id and a structure, shots, processor, or editing category.");
    }
    if (!module.objective || module.inputs.length === 0 || module.rules.length === 0 || module.outputs.length === 0) {
      throw new Error(`Workflow module ${module.id} requires an objective plus non-empty inputs, rules, and outputs.`);
    }
  }
  if (new Set(modules.map((module) => module.category)).size < 2) {
    throw new Error("Workflow Skills must declare at least two distinct module categories.");
  }
  if (new Set(modules.map((module) => module.id)).size !== modules.length) {
    throw new Error("Workflow module ids must be unique.");
  }
  const moduleById = new Map(modules.map((module) => [module.id, module]));
  for (const module of modules) {
    for (const structureId of module.promptContract?.consumedStructureIds ?? []) {
      if (moduleById.get(structureId)?.category !== "structure") {
        throw new Error(`AIGC prompt contract ${module.id} references a missing or non-structure module: ${structureId}`);
      }
    }
    for (const shotId of module.promptContract?.consumedShotIds ?? []) {
      if (moduleById.get(shotId)?.category !== "shots") {
        throw new Error(`AIGC prompt contract ${module.id} references a missing or non-shots module: ${shotId}`);
      }
    }
  }
  const promptModules = modules.filter((module) => module.promptContract);
  if (promptModules.length > 1) {
    const unjustified = promptModules.filter((module) => !module.promptContract.splitJustification);
    if (unjustified.length > 0) {
      throw new Error(`Multiple AIGC prompt groups require splitJustification: ${unjustified.map((module) => module.id).join(", ")}`);
    }
  }
  return modules;
}

function moduleSummaryMarkdown(module) {
  const referencePath = workflowModuleReferencePath(module);
  return [
    `### ${module.id}`,
    "",
    `- 分类: \`${module.category}\``,
    `- 目标: ${module.objective}`,
    `- 详细规则: \`${referencePath}\``,
    "",
  ];
}

function workflowModuleReferenceEntries(modules) {
  return modules.map((module) => ({
    path: workflowModuleReferencePath(module),
    content: moduleReferenceMarkdown(module),
  }));
}

function workflowModuleReferencePath(module) {
  return `references/modules/${module.category}/${module.id}.md`;
}

function moduleReferenceMarkdown(module) {
  return [
    `# ${module.id}`,
    "",
    `- 分类: \`${module.category}\``,
    `- 目标: ${module.objective}`,
    "",
    "## 输入",
    "",
    bulletList(module.inputs),
    "",
    "## 规则",
    "",
    bulletList(module.rules),
    "",
    ...(module.promptContract ? promptContractMarkdown(module.promptContract, 2) : []),
    ...(module.shotTable ? ["## 分镜表", "", module.shotTable, ""] : []),
    "## 输出",
    "",
    bulletList(module.outputs),
    "",
  ].join("\n");
}

function shotTableEntry(value, category, owner) {
  if (value === undefined) return undefined;
  if (category !== "shots") {
    throw new Error(`Only shots ${owner} may declare shotTable.`);
  }
  const markdown = cleanString(value);
  if (!markdown) {
    throw new Error(`Shots ${owner} shotTable must be a non-empty Markdown string.`);
  }
  return markdown;
}

function assertUniquePaths(entries) {
  const seenPaths = new Set();
  for (const entry of entries) {
    if (seenPaths.has(entry.path)) {
      throw new Error(`Duplicate package path: ${entry.path}`);
    }
    seenPaths.add(entry.path);
  }
}

function promptContractEntry(value, category, owner) {
  if (value === undefined) return undefined;
  if (category !== "processor") {
    throw new Error(`Only processor ${owner} may declare promptContract.`);
  }
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new Error(`AIGC prompt contract ${owner} must be an object.`);
  }
  const arrayFields = [
    "consumedStructureIds",
    "consumedShotIds",
    "negativeConstraints",
    "temporalAndMotion",
    "continuityAndTransformation",
    "visualPackaging",
    "audioPlan",
    "referenceAssets",
    "capabilityConstraints",
    "acceptanceCriteria",
  ];
  for (const field of arrayFields) {
    if (value[field] === undefined && !["capabilityConstraints", "acceptanceCriteria"].includes(field)) continue;
    if (!Array.isArray(value[field])) {
      throw new Error(`AIGC prompt contract ${owner}.${field} must be an array.`);
    }
  }
  const contract = {
    targetOutput: cleanString(value.targetOutput),
    consumedStructureIds: stringArray(value.consumedStructureIds).map(normalizeSkillName),
    consumedShotIds: stringArray(value.consumedShotIds).map(normalizeSkillName),
    positivePrompt: cleanString(value.positivePrompt),
    negativeConstraints: stringArray(value.negativeConstraints),
    temporalAndMotion: stringArray(value.temporalAndMotion),
    continuityAndTransformation: stringArray(value.continuityAndTransformation),
    visualPackaging: stringArray(value.visualPackaging),
    audioPlan: stringArray(value.audioPlan),
    referenceAssets: stringArray(value.referenceAssets),
    capabilityConstraints: stringArray(value.capabilityConstraints),
    acceptanceCriteria: stringArray(value.acceptanceCriteria),
    splitJustification: cleanString(value.splitJustification),
  };
  if (!contract.targetOutput || !contract.positivePrompt) {
    throw new Error(`AIGC prompt contract ${owner} requires targetOutput and positivePrompt.`);
  }
  if (contract.capabilityConstraints.length === 0 || contract.acceptanceCriteria.length === 0) {
    throw new Error(`AIGC prompt contract ${owner} requires capabilityConstraints and acceptanceCriteria.`);
  }
  return contract;
}

function promptContractMarkdown(contract, headingLevel) {
  const heading = "#".repeat(headingLevel);
  const detailHeading = "#".repeat(headingLevel + 1);
  const inputReferences = [
    ...(contract.consumedStructureIds.length ? [`- 消费的 structure: ${moduleReferenceList(contract.consumedStructureIds)}`] : []),
    ...(contract.consumedShotIds.length ? [`- 消费的 shots: ${moduleReferenceList(contract.consumedShotIds)}`] : []),
    ...contract.referenceAssets.map((value) => `- ${value}`),
  ];
  return [
    `${heading} AIGC 生成规范`,
    "",
    `${detailHeading} 生成目标`,
    "",
    `- 目标输出: ${contract.targetOutput}`,
    ...(contract.splitJustification ? [`- 拆分依据: ${contract.splitJustification}`] : []),
    "",
    ...(inputReferences.length ? [`${detailHeading} 输入与参考`, "", ...inputReferences, ""] : []),
    `${detailHeading} 完整提示词模板`,
    "",
    executablePositivePrompt(contract),
    "",
    `${detailHeading} 能力边界`,
    "",
    bulletList(contract.capabilityConstraints),
    "",
    `${detailHeading} 验收标准`,
    "",
    bulletList(contract.acceptanceCriteria),
    "",
  ];
}

function executablePositivePrompt(contract) {
  const constraints = [
    ["参考素材的用途与边界", contract.referenceAssets],
    ["画面与风格", contract.visualPackaging],
    ["动作与镜头", contract.temporalAndMotion],
    ["连续性与变化", contract.continuityAndTransformation],
    ["声音", contract.audioPlan],
    ["避免事项", contract.negativeConstraints],
  ];
  return [
    contract.positivePrompt,
    ...constraints.filter(([, values]) => values.length > 0)
      .map(([label, values]) => `${label}：${values.join("；")}`),
  ].join("\n\n");
}

function moduleReferenceList(values) {
  return values.length > 0 ? values.map((value) => `\`${value}\``).join(", ") : "无";
}

function fileEntries(value, directory) {
  if (!Array.isArray(value)) return [];
  return value.map((entry, index) => {
    const path = safeRelativePath(cleanString(entry?.path) || `${directory}/README.md`);
    if (!path.startsWith(`${directory}/`)) {
      throw new Error(`${directory} entry path must stay under ${directory}/: ${path}`);
    }
    return {
      path,
      content: cleanString(entry?.content) || `# ${cleanString(entry?.title) || `${directory} ${index + 1}`}\n`,
    };
  });
}

function safeRelativePath(value) {
  const path = cleanString(value).replaceAll("\\", "/");
  if (!path || path.startsWith("/") || path.includes("..") || path.includes("//")) {
    throw new Error(`Invalid relative path: ${value}`);
  }
  return path;
}

function cleanString(value) {
  return typeof value === "string" ? value.trim() : "";
}

function stringArray(value) {
  return Array.isArray(value) ? value.map(cleanString).filter(Boolean) : [];
}

function normalizeSkillName(value) {
  return cleanString(value)
    .toLowerCase()
    .replace(/[^a-z0-9_-]+/g, "-")
    .replace(/^[-_]+|[-_]+$/g, "");
}

function titleFromSkillName(value) {
  return value.split(/[-_]+/).filter(Boolean).map((part) => part[0]?.toUpperCase() + part.slice(1)).join(" ");
}

function yamlScalar(value) {
  return JSON.stringify(String(value));
}

function bulletList(values) {
  return values.length > 0 ? values.map((value) => `- ${value}`).join("\n") : "- 待用户确认。";
}

function numberedList(values) {
  return values.length > 0 ? values.map((value, index) => `${index + 1}. ${value}`).join("\n") : "1. 待用户确认。";
}
