import { join } from "node:path";

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { readSiteData } from "@/shared/data/load";
import { passageBlocks } from "@/shared/lib/passages";

import { AnswerText, Inline, PassageText } from "./RichText";

const data = readSiteData(join(__dirname, "../../../data"));

describe("passageBlocks", () => {
  it("reads a whole table and moves the footnote definitions to the end", () => {
    expect(passageBlocks("Intro\n[^3.1]: La nota\n| A | B |\n|---|---|\n| 1 | 2 |")).toEqual([
      { kind: "paragraph", text: "Intro" },
      { kind: "table", head: ["A", "B"], rows: [["1", "2"]] },
      { kind: "note", mark: "3.1", text: "La nota" },
    ]);
  });

  it("shows a table cut by the excerpt as lines, without its pipes", () => {
    expect(passageBlocks("| A | B |\n|---|---|\n| 1 | dos …")).toEqual([
      { kind: "paragraph", text: "A · B" },
      { kind: "paragraph", text: "1 · dos …" },
    ]);
  });
});

describe("rendered passages", () => {
  it("turns a footnote mark into a superscript", () => {
    const { container } = render(<Inline text="Multa[^30.18] del **50 %**" />);
    expect(container.querySelector("sup")).toHaveTextContent("30.18");
    expect(container.querySelector("strong")).toHaveTextContent("50 %");
    expect(container.textContent).not.toContain("[^");
  });

  it("gives a table its headers and keyboard scrolling", () => {
    render(<PassageText text={"| Renta | Tasa |\n|---|---|\n| Hasta 15 UIT | 10% |"} />);
    expect(screen.getByRole("columnheader", { name: "Tasa" })).toBeInTheDocument();
    expect(screen.getByRole("region")).toHaveAttribute("tabindex", "0");
  });

  it("leaves no raw mark, separator or bold in any published text", () => {
    const passages = [
      ...Object.values(data.chunks).flatMap((c) => [c.text, c.route]),
      ...data.questions.flatMap((q) => q.retrieved.flatMap((r) => r.excerpt ?? [])),
    ];
    for (const text of passages) {
      const { container, unmount } = render(<PassageText text={text} />);
      expect(container.textContent).not.toMatch(/\[\^|\|\s*-{3,}|\*\*/);
      unmount();
    }
  });

  it("links every citation of every answer and leaves no raw markup", () => {
    for (const q of data.questions) {
      const { container, unmount } = render(
        <AnswerText text={q.answer} refs={q.citations} href={(id) => `#${id}`} />,
      );
      expect(container.textContent, q.key).not.toMatch(/\*\*|\[\^/);
      const linked = new Set([...container.querySelectorAll("a")].map((a) => `(${a.textContent})`));
      expect(linked, q.key).toEqual(new Set(q.citations.map((c) => c.citation)));
      unmount();
    }
  });
});
