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

export type AnswerBlock = { kind: "paragraph"; text: string } | { kind: "list"; items: string[] };

/** Splits an answer into paragraphs and bullet lists ("* item" lines). Plain text only: no HTML is ever rendered. */
export function answerBlocks(answer: string): AnswerBlock[] {
  const blocks: AnswerBlock[] = [];
  for (const part of answer.split(/\n\s*\n/)) {
    const lines = part
      .split("\n")
      .map((l) => l.trim())
      .filter(Boolean);
    let list: string[] = [];
    const flush = () => {
      if (list.length) blocks.push({ kind: "list", items: list });
      list = [];
    };
    for (const line of lines) {
      const bullet = line.match(/^[*-]\s+(.*)$/);
      if (bullet) {
        list.push(bullet[1]);
      } else {
        flush();
        blocks.push({ kind: "paragraph", text: line });
      }
    }
    flush();
  }
  return blocks;
}

export function percent(part: number, total: number): string {
  return total ? `${Math.round((part / total) * 100)} %` : "—";
}
