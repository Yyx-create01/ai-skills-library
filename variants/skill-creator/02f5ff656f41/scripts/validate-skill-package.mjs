#!/usr/bin/env node

import { posix, resolve } from "node:path";
import { validatePackageReferences } from "./validate-package-references.mjs";

const root = resolve(process.argv[2] ?? process.cwd());
const issues = [];
const references = validatePackageReferences(root);
const moduleCategories = new Set(["structure", "shots", "processor", "editing"]);
const skillCategories = new Set([...moduleCategories, "workflow"]);
const processorSubCategories = new Set(["text", "image", "video", "audio"]);

if (!references.files.has("SKILL.md")) {
  issues.push(issue("missing_entrypoint", "SKILL.md is required."));
} else {
  const content = references.files.get("SKILL.md");
  const frontmatter = parseFrontmatter(content);
  for (const key of ["name", "description"]) {
    if (!frontmatter[key]) {
      issues.push(issue("missing_frontmatter_field", `${key} is required in SKILL.md frontmatter.`));
    }
  }
  if (!frontmatter.metadata) {
    issues.push(issue("missing_metadata", "metadata is required in SKILL.md frontmatter."));
  } else if (frontmatter.metadata !== true) {
    issues.push(issue("invalid_metadata", "metadata must be a YAML mapping, not a scalar value."));
  }
  if (!frontmatter["metadata.category"]) {
    issues.push(issue("missing_category", "metadata.category is required."));
  } else if (!skillCategories.has(frontmatter["metadata.category"])) {
    issues.push(issue(
      "invalid_category",
      `metadata.category must be one of: ${Array.from(skillCategories).join(", ")}.`,
    ));
  }
  if (frontmatter["metadata.sub_category"] !== undefined && (
    frontmatter["metadata.category"] !== "processor"
    || !processorSubCategories.has(frontmatter["metadata.sub_category"])
  )) {
    issues.push(issue(
      "invalid_processor_sub_category",
      "metadata.sub_category is only allowed for processor Skills and must be a single text, image, video, or audio value; otherwise omit the field.",
    ));
  }
  if (frontmatter["metadata.domain"] !== undefined) {
    issues.push(issue(
      "deprecated_metadata_domain",
      "metadata.domain is not part of the current generated Skill contract; describe the applicable domain in description and content instead.",
    ));
  }
  if (frontmatter["metadata.category"] === "workflow") {
    const modules = workflowModules(content);
    if (modules.length === 0) {
      issues.push(issue(
        "workflow_modules_missing",
        "workflow Skills must contain at least one capability module.",
      ));
    } else if (new Set(modules.map((module) => module.category).filter(Boolean)).size < 2) {
      issues.push(issue(
        "workflow_category_diversity_missing",
        "workflow Skills must orchestrate modules from at least two distinct capability categories.",
      ));
    }
    const seenModuleIds = new Set();
    const moduleIdByReferencePath = new Map();
    const promptModules = [];
    for (const module of modules) {
      if (seenModuleIds.has(module.id)) {
        issues.push(issue("duplicate_workflow_module_id", `workflow module id ${module.id} is duplicated.`));
      }
      seenModuleIds.add(module.id);
      if (!moduleCategories.has(module.category)) {
        issues.push(issue(
          "invalid_workflow_module_category",
          `workflow module ${module.id} must use a structure, shots, processor, or editing category.`,
        ));
      }
      if (!/^- 目标: \S+/mu.test(module.content)) {
        issues.push(issue(
          "workflow_module_objective_missing",
          `workflow module ${module.id} must declare an objective.`,
        ));
      }
      if (!module.referencePath) {
        issues.push(issue(
          "workflow_module_reference_missing",
          `workflow module ${module.id} must link its detailed category content from references/.`,
        ));
        continue;
      }
      if (!isSafeReferencePath(module.referencePath)) {
        issues.push(issue(
          "invalid_reference_path",
          `workflow module ${module.id} uses an invalid package reference path: ${module.referencePath}.`,
        ));
        continue;
      }
      const referencePath = posix.normalize(module.referencePath);
      const existingModuleId = moduleIdByReferencePath.get(referencePath);
      if (existingModuleId) {
        issues.push(issue(
          "workflow_module_reference_reused",
          `${module.referencePath} is shared by workflow modules ${existingModuleId} and ${module.id}; each module must use its own detail reference.`,
        ));
      } else {
        moduleIdByReferencePath.set(referencePath, module.id);
      }
      if (/^#### (?:输入|规则|输出|AIGC 提示词合同|AIGC 生成规范)\s*$/mu.test(module.content)) {
        issues.push(issue(
          "workflow_module_details_in_entrypoint",
          `workflow module ${module.id} must keep detailed category content in ${module.referencePath}, not SKILL.md.`,
        ));
      }
      if (!references.files.has(referencePath)) {
        issues.push(issue(
          "workflow_module_detail_missing",
          `workflow module ${module.id} requires a real detail file in the final package: ${module.referencePath}.`,
        ));
        continue;
      }
      const detail = workflowModuleDetail(references.files.get(referencePath), module.id);
      if (!detail) {
        issues.push(issue(
          "workflow_module_detail_missing",
          `${module.referencePath} does not contain the detailed contract for workflow module ${module.id}.`,
        ));
        continue;
      }
      if (detail.category !== module.category) {
        issues.push(issue(
          "workflow_module_reference_category_mismatch",
          `workflow module ${module.id} is ${module.category}, but its detailed contract declares ${detail.category || "no category"}.`,
        ));
      }
      if (!/^- 目标: \S+/mu.test(detail.content)) {
        issues.push(issue(
          "workflow_module_objective_missing",
          `workflow module ${module.id} must declare an objective in ${module.referencePath}.`,
        ));
      }
      const detailHeading = "#".repeat(detail.headingLevel + 1);
      if (!["输入", "规则", "输出"].every((label) => detail.content.includes(`${detailHeading} ${label}`))) {
        issues.push(issue(
          "workflow_module_contract_incomplete",
          `workflow module ${module.id} must declare inputs, rules, and outputs in ${module.referencePath}.`,
        ));
      }
      const promptContract = promptContractSection(detail.content, detail.headingLevel + 1);
      if (promptContract !== undefined) {
        promptModules.push({ ...module, promptContract: promptContract.content });
        if (module.category !== "processor") {
          issues.push(issue(
            "aigc_prompt_contract_wrong_category",
            `workflow module ${module.id} must use category processor when it declares an AIGC prompt contract.`,
          ));
        }
        validatePromptContract(promptContract, detail.headingLevel + 2, `workflow module ${module.id}`, issues);
      }
    }
    if (promptModules.length > 1) {
      for (const module of promptModules) {
        if (!/^- 拆分依据: \S+/mu.test(module.promptContract)) {
          issues.push(issue(
            "aigc_prompt_split_justification_missing",
            `workflow module ${module.id} must explain why its AIGC prompt contract cannot be merged with the other prompt groups.`,
          ));
        }
      }
    }
  }
  const rootPromptContract = promptContractSection(content, 2);
  if (rootPromptContract !== undefined) {
    if (frontmatter["metadata.category"] !== "processor") {
      issues.push(issue(
        "aigc_prompt_contract_wrong_category",
        "Only a processor Skill may declare a root-level AIGC prompt contract.",
      ));
    } else {
      validatePromptContract(rootPromptContract, 3, "processor Skill", issues);
    }
  }
}

const structurePassed = issues.length === 0;
issues.push(...references.issues);
const directories = ["references", "scripts", "assets"].map((directory) => ({
  directory,
  present: references.directories.has(directory),
  files: references.directories.get(directory) ?? [],
}));

const result = {
  ok: issues.length === 0,
  root,
  issues,
  warnings: references.warnings,
  directories,
  checks: {
    structure: structurePassed ? "passed" : "failed",
    references: references.issues.length === 0 ? "passed" : "failed",
    literal_paths: references.warnings.length ? "needs_review" : "passed",
    semantic: "not_run",
    scripts: "not_run",
    media_execution: "not_run",
  },
};

console.log(JSON.stringify(result, null, 2));
process.exit(result.ok ? 0 : 1);

function parseFrontmatter(content) {
  const match = content.match(/^---\r?\n([\s\S]*?)\r?\n---/);
  const frontmatter = {};
  if (!match) return frontmatter;
  const lines = match[1].split(/\r?\n/);
  let section = "";
  for (let index = 0; index < lines.length; index += 1) {
    const line = lines[index];
    const topLevel = line.match(/^([A-Za-z0-9_.-]+):\s*(.*)$/);
    if (topLevel) {
      section = topLevel[1];
      const rawValue = topLevel[2].trim();
      if (/^[|>](?:[1-9][+-]?|[+-][1-9]?)?(?:\s+#.*)?$/.test(rawValue)) {
        // This validator checks presence; the runtime manifest reader decodes block text.
        const block = [];
        while (index + 1 < lines.length && (!lines[index + 1].trim() || /^\s/.test(lines[index + 1]))) {
          block.push(lines[++index]);
        }
        frontmatter[section] = block.join("\n").trim();
        section = "";
      } else {
        frontmatter[section] = rawValue ? stripQuotes(rawValue) : true;
      }
      continue;
    }
    const nested = line.match(/^\s+([A-Za-z0-9_.-]+):\s*(.*)$/);
    if (nested && section) {
      frontmatter[`${section}.${nested[1]}`] = stripQuotes(nested[2]);
    }
  }
  return frontmatter;
}

function workflowModules(content) {
  const section = content.match(/(?:^|\n)## 能力模块\s*\n([\s\S]*?)(?=\n## |$)/u)?.[1] ?? "";
  return Array.from(section.matchAll(/^### ([a-z0-9][a-z0-9-]*)\s*\n([\s\S]*?)(?=^### |(?![\s\S]))/gmu))
    .map((match) => ({
      id: match[1],
      category: match[2].match(/^- 分类: `(structure|shots|processor|editing)`$/mu)?.[1] ?? "",
      referencePath: match[2].match(/^- 详细规则: `(references\/[^`]+\.md)`$/mu)?.[1] ?? "",
      content: match[2],
    }));
}

function workflowModuleDetail(content, moduleId) {
  const markerMatch = new RegExp(`^(#{1,5}) ${escapeRegExp(moduleId)}\\s*$`, "mu").exec(content);
  if (!markerMatch) return undefined;
  const headingLevel = markerMatch[1].length;
  const afterMarker = content.slice(markerMatch.index + markerMatch[0].length);
  const nextPeerOrParent = afterMarker.search(new RegExp(`\\n#{1,${headingLevel}} `, "u"));
  const moduleContent = nextPeerOrParent >= 0 ? afterMarker.slice(0, nextPeerOrParent) : afterMarker;
  return {
    headingLevel,
    category: moduleContent.match(/^- 分类: `(structure|shots|processor|editing)`$/mu)?.[1] ?? "",
    content: moduleContent,
  };
}

function promptContractSection(content, headingLevel) {
  const markerMatch = new RegExp(`^${"#".repeat(headingLevel)} AIGC (生成规范|提示词合同)\\s*$`, "mu").exec(content);
  if (!markerMatch) return undefined;
  const afterMarker = content.slice(markerMatch.index + markerMatch[0].length);
  const nextPeerOrParent = afterMarker.search(new RegExp(`\\n#{1,${headingLevel}} `, "u"));
  return {
    content: nextPeerOrParent >= 0 ? afterMarker.slice(0, nextPeerOrParent) : afterMarker,
    legacy: markerMatch[1] === "提示词合同",
  };
}

function validatePromptContract({ content, legacy }, detailHeadingLevel, owner, targetIssues) {
  const promptLabel = legacy ? "正向提示词" : "完整提示词模板";
  const requiredLines = legacy ? ["目标输出", "消费的 structure", "消费的 shots"] : ["目标输出"];
  const requiredSections = legacy
    ? [promptLabel, "负向约束", "时序与运镜", "连续性与变形链", "视觉包装", "声音计划", "参考资源", "能力边界", "验收标准"]
    : ["生成目标", promptLabel, "能力边界", "验收标准"];
  const missingLines = requiredLines.filter((label) => !new RegExp(`^- ${escapeRegExp(label)}: \\S+`, "mu").test(content));
  const missingSections = requiredSections.filter((label) => !content.includes(`${"#".repeat(detailHeadingLevel)} ${label}`));
  const emptyRequiredSections = [promptLabel, "能力边界", "验收标准"]
    .filter((label) => !hasMeaningfulSectionValue(markdownSectionBody(content, detailHeadingLevel, label)));
  if (missingLines.length > 0 || missingSections.length > 0 || emptyRequiredSections.length > 0) {
    targetIssues.push(issue(
      "aigc_prompt_contract_incomplete",
      `${owner} has an incomplete AIGC prompt contract; missing or empty: ${[...new Set([...missingLines, ...missingSections, ...emptyRequiredSections])].join(", ")}.`,
    ));
  }
}

function markdownSectionBody(content, headingLevel, label) {
  const marker = `${"#".repeat(headingLevel)} ${label}`;
  const markerIndex = content.indexOf(marker);
  if (markerIndex < 0) return undefined;
  const afterMarker = content.slice(markerIndex + marker.length);
  const nextPeerOrParent = afterMarker.search(new RegExp(`\\n#{1,${headingLevel}} `, "u"));
  return (nextPeerOrParent >= 0 ? afterMarker.slice(0, nextPeerOrParent) : afterMarker).trim();
}

function hasMeaningfulSectionValue(value) {
  if (!value) return false;
  return value
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean)
    .some((line) => !/^-?\s*(?:无|待用户确认)[。.]?$/u.test(line));
}

function escapeRegExp(value) {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function isSafeReferencePath(value) {
  return value.startsWith("references/")
    && !value.includes("\\")
    && !value.includes("//")
    && !value.split("/").includes("..");
}

function stripQuotes(value) {
  const trimmed = value.trim();
  try {
    return JSON.parse(trimmed);
  } catch {
    return trimmed;
  }
}

function issue(code, message) {
  return { code, message };
}
