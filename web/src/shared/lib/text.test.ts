import { describe, expect, it } from "vitest";

import { answerBlocks, matchesQuery, normalize, percent } from "./text";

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
  it("splits paragraphs and turns '* ' lines into one list", () => {
    const blocks = answerBlocks("Intro:\n* uno (A)\n* dos (B)\n\nAviso final.");
    expect(blocks).toEqual([
      { kind: "paragraph", text: "Intro:" },
      { kind: "list", items: ["uno (A)", "dos (B)"] },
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
