import assert from "node:assert/strict";

// Literal subset from Lyra SelectionParser::ParseString, not a JavaScript evaluator.
export function readSelectionDslString(source, start = 0) {
  const quote = source[start];
  assert(['"', "'", "`"].includes(quote), "expected a DSL string");
  let value = "";
  const cooked = { "\\": "\\", '"': '"', "'": "'", n: "\n", r: "\r", t: "\t" };
  for (let index = start + 1; index < source.length; index += 1) {
    const character = source[index];
    if (character === quote) return { value, end: index + 1 };
    if (character !== "\\") { value += character; continue; }
    if (quote === "`") {
      value += ["\\", "`"].includes(source[index + 1]) ? source[++index] : character;
      continue;
    }
    const escaped = source[++index];
    assert(Object.hasOwn(cooked, escaped), `unsupported DSL escape: ${escaped}`);
    value += cooked[escaped];
  }
  throw new Error("unterminated DSL string");
}

export function parseSelectionDslCalls(source) {
  const calls = [];
  let offset = 0;
  const consume = expected => {
    while (/\s/u.test(source[offset] ?? "") && offset < source.length) offset += 1;
    assert(source.startsWith(expected, offset), `expected ${expected} at ${offset}`);
    offset += expected.length;
  };
  while (offset < source.length) {
    consume("draft.");
    if (source.startsWith("apply();", offset)) {
      consume("apply();");
      assert.equal(source.slice(offset).trim(), "");
      calls.push("apply");
      return calls;
    }
    consume("select(");
    const selector = readSelectionDslString(source, offset);
    offset = selector.end;
    consume(").");
    const method = /^(replaceChildrenXml|replaceWithXml|remove)\(/u.exec(source.slice(offset));
    assert(method, "unexpected generated mutation");
    offset += method[0].length;
    if (method[1] === "remove") calls.push({ selector: selector.value, remove: true });
    else {
      const xml = readSelectionDslString(source, offset);
      offset = xml.end;
      calls.push({ selector: selector.value, xml: xml.value });
    }
    consume(");");
  }
  throw new Error("missing final draft.apply()");
}
