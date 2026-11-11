import { lstatSync, readFileSync, readdirSync } from "node:fs";
import { dirname, isAbsolute, join, relative, resolve, sep } from "node:path";

// Read the final files, not just the entrypoint's module index. Never execute them.
export function validatePackageReferences(root) {
  const files = new Map();
  const directories = new Map();
  const issues = [];
  const warnings = [];
  try {
    const stat = lstatSync(root);
    if (stat.isSymbolicLink() || !stat.isDirectory()) {
      issues.push({ code: "invalid_package_root", message: "Package root must be a real directory." });
    } else {
      visit("");
    }
  } catch (error) {
    issues.push({ code: "package_read_failed", message: error.message });
  }

  for (const [file, content] of files) {
    if (!file.endsWith(".md")) continue;
    const prose = withoutFencedCode(content);
    const seen = new Set();
    const references = [
      ...markdownDestinations(prose.replace(/(`+)[^\n]*?\1/g, "")).map((value) => ({ value, base: dirname(file), uri: true })),
      ...Array.from(prose.matchAll(/`((?:references|scripts|assets)\/[^`\r\n]+)`/g),
        (match) => ({ value: match[1], base: "", uri: false })),
    ];
    for (const { value, base, uri } of references) {
      if (/^file:/i.test(value) || /^[a-z]:[\\/]/i.test(value)) {
        add("invalid_reference_path", "Reference points outside the package", value);
        continue;
      }
      if (/^[a-z][a-z\d+.-]*:/i.test(value) || value.startsWith("//")) continue;
      let path;
      try {
        path = uri ? decodeURIComponent(value.split(/[?#]/, 1)[0]) : value;
      } catch {
        add("invalid_reference_path", "Invalid URI encoding", value);
        continue;
      }
      if (!path || /[{}*<>]/.test(path)) continue; // Runtime variables and glob patterns.
      const absolute = resolve(root, base, path);
      const local = relative(root, absolute).split(sep).join("/");
      if (isAbsolute(path) || path.includes("\\") || local === ".." || local.startsWith("../") || isAbsolute(local)) {
        add("invalid_reference_path", "Reference points outside the package", value);
      } else if (!files.has(local) && !directories.has(local)) {
        if (uri) add("missing_reference", "Referenced file or directory does not exist", value);
        else add("unverified_literal_reference", "Literal path is absent; review whether it is a required input, runtime output, or example", value, warnings);
      }
    }

    function add(code, message, target, entries = issues) {
      const key = `${code}:${target}`;
      if (seen.has(key)) return;
      seen.add(key);
      entries.push({ code, file, target, message: `${file}: ${message}: ${target}` });
    }
  }
  return { files, directories, issues, warnings };

  function visit(directory) {
    const entries = readdirSync(join(root, directory), { withFileTypes: true });
    directories.set(directory, entries.map((entry) => entry.name).filter((name) => !name.startsWith(".")).sort());
    for (const entry of entries) {
      const path = directory ? `${directory}/${entry.name}` : entry.name;
      if (entry.isSymbolicLink()) {
        issues.push({ code: "unsupported_symlink", file: path, message: `${path}: Package symlinks are not supported.` });
      } else if (entry.isDirectory()) {
        visit(path);
      } else if (entry.isFile()) {
        files.set(path, path.endsWith(".md") ? readFileSync(join(root, path), "utf8") : "");
      } else {
        issues.push({ code: "unsupported_file", file: path, message: `${path}: Expected a regular file.` });
      }
    }
  }
}

function withoutFencedCode(content) {
  let fence;
  return content.split(/\r?\n/).map((line) => {
    if (fence) {
      const close = line.match(/^ {0,3}(`{3,}|~{3,})[ \t]*$/)?.[1];
      if (close && close[0] === fence[0] && close.length >= fence.length) fence = undefined;
      return "";
    }
    fence = line.match(/^ {0,3}(`{3,}|~{3,})/)?.[1];
    return fence ? "" : line;
  }).join("\n");
}

// Read inline/image links and reference definitions. A destination may contain
// balanced parentheses, escaped punctuation, or spaces inside angle brackets.
function markdownDestinations(content) {
  const starts = [
    ...content.matchAll(/!?\[[^\]\n]*\]\(\s*/g),
    ...content.matchAll(/^ {0,3}\[[^\]\n]+\]:[ \t]*/gm),
  ];
  return starts.map((match) => {
    let index = match.index + match[0].length;
    const angled = content[index] === "<";
    if (angled) index++;
    let destination = "", depth = 0;
    for (; index < content.length; index++) {
      const char = content[index];
      if (char === "\\" && /[!"#$%&'()*+,\-./:;<=>?@[\]\\^_`{|}~]/.test(content[index + 1] ?? "")) {
        destination += content[++index];
        continue;
      }
      if (angled) {
        if (char === ">" || char === "\n") break;
      } else {
        if (/\s/.test(char) || (char === ")" && depth === 0)) break;
        if (char === "(") depth++;
        if (char === ")") depth--;
      }
      destination += char;
    }
    return destination;
  });
}
