// Conservative serialization estimator; validate against real provider usage.
export function estimateEvidenceTokens(value) {
  const text = JSON.stringify(value);
  let asciiCharacters = 0;
  let nonAsciiBytes = 0;
  for (const character of text) {
    if (character.codePointAt(0) < 128) asciiCharacters += 1;
    else nonAsciiBytes += Buffer.byteLength(character, "utf8");
  }
  // JSON identifiers need more tokens than ordinary English. Chinese is
  // budgeted at 1.5 tokens/character; provider usage must confirm this margin.
  return Math.ceil(asciiCharacters / 3 + nonAsciiBytes / 2);
}
