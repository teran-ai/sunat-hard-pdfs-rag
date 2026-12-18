import { join } from "node:path";

import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { readSiteData } from "@/shared/data/load";

import { mentionedDocs, scheduleCells, starRows } from "../model";
import { HardPdfs } from "./HardPdfs";

const data = readSiteData(join(__dirname, "../../../../data"));
const star = data.hardPdfs.star_case;

describe("star case", () => {
  it("pairs each official column with the date that the OCR read at its place", () => {
    for (const row of starRows(star, data.questions)) {
      for (const c of row.cells) expect(parseInt(c.ocr)).toBe(parseInt(c.original));
      expect(row.cells.filter((c) => c.expected).map((c) => c.original)).toEqual([row.expected]);
    }
  });

  it("marks the date that the system answered, only where it gave one", () => {
    const answered = starRows(star, data.questions).map((r) => r.cells.filter((c) => c.answered).map((c) => c.digit));
    expect(answered).toEqual([[], ["0"]]);
  });

  it("fails instead of pairing the dates wrong", () => {
    expect(() => scheduleCells({ ...star.rows[0], ocr_text: "11* día hábil 12* día hábil" }, "")).toThrow(
      /2 OCR dates/,
    );
  });
});

describe("HardPdfs", () => {
  it("shows both questions of the star case and one card per problem, with its figures", () => {
    render(<HardPdfs data={data} />);
    expect(screen.getAllByRole("table")).toHaveLength(star.rows.length);
    expect(screen.getAllByText("✕ La que respondió")).toHaveLength(1);
    for (const p of data.hardPdfs.problems) {
      const card = screen.getByRole("heading", { name: p.title }).closest("li")!;
      expect(within(card).getByText(p.problem)).toBeInTheDocument();
      if (/\d/.test(p.before)) expect(within(card).getByText(p.before)).toBeInTheDocument();
    }
  });

  it("links the documents that a problem names by number", () => {
    const ocr = data.hardPdfs.problems.find((p) => p.id === "ocr-numbers")!;
    expect(mentionedDocs(ocr, data.meta.corpus).map((d) => d.num)).toEqual([1, 2]);
  });
});
