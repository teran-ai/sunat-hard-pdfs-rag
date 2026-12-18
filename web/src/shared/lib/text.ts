/** Lowercase, without accents and with collapsed spaces: "Sustentación" and "sustentacion" match. */
export function normalize(text: string): string {
  return text
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase()
    .replace(/\s+/g, " ")
    .trim();
}

/** True when every word of the query appears in the text (accent and case insensitive). */
export function matchesQuery(text: string, query: string): boolean {
  const words = normalize(query).split(" ").filter(Boolean);
  const haystack = normalize(text);
  return words.every((w) => haystack.includes(w));
}

export type AnswerItem = {
  text: string;
  /** 1 for an item inside another one. */
  depth: 0 | 1;
  /** "2" for "2. item"; absent for a bullet. */
  num?: string;
};
export type AnswerBlock = { kind: "paragraph"; text: string } | { kind: "list"; items: AnswerItem[] };

/** Splits an answer into paragraphs and lists ("* item", "1. item"). Plain text only: no HTML is ever rendered. */
export function answerBlocks(answer: string): AnswerBlock[] {
  const blocks: AnswerBlock[] = [];
  for (const line of answer.split("\n")) {
    if (!line.trim()) continue;
    const item = line.match(/^(\s*)(?:[*-]|(\d+)\.)\s+(.*)$/);
    if (!item) {
      blocks.push({ kind: "paragraph", text: line.trim() });
      continue;
    }
    const entry: AnswerItem = {
      text: item[3].trim(),
      depth: item[1].length >= 2 ? 1 : 0,
      ...(item[2] && { num: item[2] }),
    };
    const last = blocks.at(-1);
    if (last?.kind === "list") last.items.push(entry);
    else blocks.push({ kind: "list", items: [entry] });
  }
  return blocks;
}

export function percent(part: number, total: number): string {
  return total ? `${Math.round((part / total) * 100)} %` : "—";
}

export type CitedSpan = { text: string; chunkId?: string };

/**
 * Splits an answer line around its citations so each one can link to its fragment. `refs` are the cited fragments in
 * rank order: when two fragments share a citation (same document and page), the best ranked wins. Handles one citation
 * "(D. Leg. 1269, p. 4)", returned without its parentheses, and a group "(A; B)". Any other parentheses stay as text.
 */
export function splitCitations(line: string, refs: { citation: string; chunk_id: string }[]): CitedSpan[] {
  const byCitation = new Map<string, string>();
  for (const ref of refs) {
    const key = ref.citation.slice(1, -1);
    if (!byCitation.has(key)) byCitation.set(key, ref.chunk_id);
  }
  const spans: CitedSpan[] = [];
  const plain = (text: string) => {
    const last = spans.at(-1);
    if (last && !last.chunkId) last.text += text;
    else if (text) spans.push({ text });
  };
  for (const piece of line.split(/(\([^()]+\))/)) {
    const parts = piece.startsWith("(") ? piece.slice(1, -1).split("; ") : [];
    if (!parts.some((p) => byCitation.has(p))) {
      plain(piece);
      continue;
    }
    if (parts.length > 1) plain("(");
    parts.forEach((text, i) => {
      if (i) plain("; ");
      const chunkId = byCitation.get(text);
      if (chunkId) spans.push({ text, chunkId });
      else plain(text);
    });
    if (parts.length > 1) plain(")");
  }
  return spans;
}
