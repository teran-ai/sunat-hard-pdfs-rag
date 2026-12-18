import { describe, expect, it } from "vitest";

import { answerBlocks, matchesQuery, normalize, percent, splitCitations } from "./text";

describe("normalize and matchesQuery", () => {
  it("ignores accents, case and extra spaces", () => {
    expect(normalize("  Declaración   JURADA ")).toBe("declaracion jurada");
  });

  it("matches when every word appears, in any order", () => {
    expect(matchesQuery("¿Cuándo vence la declaración del RMT?", "rmt declaracion")).toBe(true);
    expect(matchesQuery("¿Cuándo vence la declaración del RMT?", "rmt planilla")).toBe(false);
    expect(matchesQuery("cualquier texto", "  ")).toBe(true);
  });
});

describe("answerBlocks", () => {
  it("splits paragraphs and joins bullets, numbers and nested items into one list", () => {
    expect(answerBlocks("Intro:\n* uno (A)\n\n- dos (B)\n    1. tres\n\nAviso final.")).toEqual([
      { kind: "paragraph", text: "Intro:" },
      {
        kind: "list",
        items: [
          { text: "uno (A)", depth: 0 },
          { text: "dos (B)", depth: 0 },
          { text: "tres", depth: 1, num: "1" },
        ],
      },
      { kind: "paragraph", text: "Aviso final." },
    ]);
  });
});

describe("percent", () => {
  it("rounds and guards a zero total", () => {
    expect(percent(34, 45)).toBe("76 %");
    expect(percent(1, 0)).toBe("—");
  });
});

describe("splitCitations", () => {
  const refs = [
    { citation: "(D. Leg. 1269, p. 4)", chunk_id: "dl-5" },
    { citation: "(D. Leg. 1269, p. 4)", chunk_id: "dl-6" },
    { citation: "(Carpeta tributaria RMT, p. 3)", chunk_id: "carpeta-4" },
  ];

  it("links a citation, without its parentheses, to its best ranked fragment", () => {
    expect(splitCitations("Es 10 % (D. Leg. 1269, p. 4).", refs)).toEqual([
      { text: "Es 10 % " },
      { text: "D. Leg. 1269, p. 4", chunkId: "dl-5" },
      { text: "." },
    ]);
  });

  it("links every known part of a group", () => {
    expect(splitCitations("Sí (Carpeta tributaria RMT, p. 3; Otra, p. 1)", refs)).toEqual([
      { text: "Sí (" },
      { text: "Carpeta tributaria RMT, p. 3", chunkId: "carpeta-4" },
      { text: "; Otra, p. 1)" },
    ]);
  });

  it("leaves other parentheses untouched", () => {
    const text = "Unidad (UIT) de S/ 5 350 (Ley 99999, p. 1).";
    expect(splitCitations(text, refs)).toEqual([{ text }]);
  });
});
