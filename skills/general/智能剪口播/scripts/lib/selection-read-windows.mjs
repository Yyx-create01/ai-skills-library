export const selectionReadWindowMaxChars = 12000;
export const selectionReadHardMaxChars = 20000;

export function selectionReadMetadata(selection) {
  if (typeof selection !== "string" || !selection.length) throw new Error("selection_read_text_required");
  const normalized = selection.replace(/\u0000/gu, "").replace(/\r\n?/gu, "\n")
    .replace(/[ \t]+\n/gu, "\n").replace(/\n{4,}/gu, "\n\n\n").trim();
  if (normalized !== selection) throw new Error("selection_read_normalization_would_change_text");
  const lines = selection.split("\n"), windows = [];
  let offset = 1, limit = 0, expectedChars = 0;
  for (const [index, line] of lines.entries()) {
    if (line.length > selectionReadHardMaxChars) {
      throw new Error(`selection_read_line_too_long: line=${index + 1}, chars=${line.length}, maximum=${selectionReadHardMaxChars}`);
    }
    const addedChars = line.length + (limit ? 1 : 0);
    if (limit && expectedChars + addedChars > selectionReadWindowMaxChars) {
      windows.push({ offset, limit, expectedChars });
      offset += limit;
      limit = 0;
      expectedChars = 0;
    }
    expectedChars += line.length + (limit ? 1 : 0);
    limit += 1;
  }
  windows.push({ offset, limit, expectedChars });
  for (let index = 0; index < windows.length; index += 1) {
    const window = windows[index];
    if (window.expectedChars) continue;
    const previous = windows[index - 1], next = windows[index + 1];
    const adjacent = previous && previous.expectedChars + 1 <= selectionReadHardMaxChars ? previous
      : next && next.expectedChars + 1 <= selectionReadHardMaxChars ? next : undefined;
    if (!adjacent) continue;
    adjacent.offset = Math.min(adjacent.offset, window.offset);
    adjacent.limit += window.limit;
    adjacent.expectedChars += 1;
    windows.splice(index--, 1);
  }
  return { selectionReadWindows: windows, selectionTextChars: selection.length, selectionLineCount: lines.length };
}
