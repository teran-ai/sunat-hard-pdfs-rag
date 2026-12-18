// Plain-text structure of the passages: footnote marks, footnote definitions and Markdown tables, as the extraction
// writes them. No HTML is ever produced here or rendered from the data.

export type InlinePart = { kind: "text" | "strong" | "note"; text: string };

export type PassageBlock =
  | { kind: "paragraph"; text: string }
  | { kind: "table"; head: string[]; rows: string[][] }
  | { kind: "note"; mark: string; text: string };

const INLINE = /\[\^([\d.]+)\]|\*\*([^*\n]+)\*\*/g;
const NOTE_LINE = /^\[\^([\d.]+)\]:\s*(.*)$/;
const SEPARATOR = /^\|(?:\s*:?-{3,}:?\s*\|)+$/;

/** Splits a line into text, **bold** and footnote marks ("[^30.18]" → note "30.18"). */
export function inlineParts(text: string): InlinePart[] {
  const parts: InlinePart[] = [];
  let at = 0;
  for (const m of text.matchAll(INLINE)) {
    if (m.index > at) parts.push({ kind: "text", text: text.slice(at, m.index) });
    parts.push(m[1] ? { kind: "note", text: m[1] } : { kind: "strong", text: m[2] });
    at = m.index + m[0].length;
  }
  if (at < text.length) parts.push({ kind: "text", text: text.slice(at) });
  return parts;
}

const cells = (row: string) =>
  row
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split("|")
    .map((c) => c.trim());

/** A run of "|" lines as a table, or as plain lines when the excerpt cut it and the grid is no longer complete. */
function tableBlocks(lines: string[]): PassageBlock[] {
  const [head, separator, ...body] = lines;
  const width = cells(head).length;
  const whole =
    separator !== undefined &&
    SEPARATOR.test(separator) &&
    body.length > 0 &&
    [head, ...body].every((l) => l.startsWith("|") && l.endsWith("|") && cells(l).length === width);
  if (whole) return [{ kind: "table", head: cells(head), rows: body.map(cells) }];
  return lines
    .filter((l) => !/^[|\s:…-]+$/.test(l))
    .map((l) => ({ kind: "paragraph", text: cells(l).filter(Boolean).join(" · ") }));
}

/** Splits a passage into paragraphs (one per line), tables and, at the end, its footnote definitions. */
export function passageBlocks(text: string): PassageBlock[] {
  const blocks: PassageBlock[] = [];
  const notes: PassageBlock[] = [];
  let table: string[] = [];
  const flush = () => {
    if (table.length) blocks.push(...tableBlocks(table));
    table = [];
  };
  for (const line of text.split("\n").map((l) => l.trim())) {
    if (line.startsWith("|")) {
      table.push(line);
      continue;
    }
    flush();
    const note = line.match(NOTE_LINE);
    if (note) notes.push({ kind: "note", mark: note[1], text: note[2] });
    else if (line) blocks.push({ kind: "paragraph", text: line });
  }
  flush();
  return [...blocks, ...notes];
}
