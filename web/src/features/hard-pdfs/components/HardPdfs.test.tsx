import { join } from "node:path";

import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { readSiteData } from "@/shared/data/load";

import { monthRow, SCAN_MONTHS } from "@/shared/scan/geometry";

import { mentionedDocs, ocrSchedule, scheduleCells, starRows } from "../model";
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
    const answered = starRows(star, data.questions).map((r) =>
      r.cells.filter((c) => c.answered).map((c) => c.digit),
    );
    expect(answered).toEqual([[], ["0"]]);
  });

  it("fails instead of pairing the dates wrong", () => {
    expect(() =>
      scheduleCells({ ...star.rows[0], ocr_text: "11* día hábil 12* día hábil" }, ""),
    ).toThrow(/2 OCR dates/);
  });
});

describe("ocr schedule", () => {
  const ocr = () => ocrSchedule(data.chunks, star.doc_id, SCAN_MONTHS.length, 7);

  it("reads seven dates per month, and the star rows where the star case says", () => {
    const { rows } = ocr();
    expect(rows.map((r) => r.length)).toEqual(SCAN_MONTHS.map(() => 7));
    for (const row of starRows(star, data.questions)) {
      expect(rows[monthRow(row.month)].map((d) => parseInt(d))).toEqual(
        row.cells.map((c) => parseInt(c.ocr)),
      );
    }
  });

  it("keeps what survived of the header apart from the dates", () => {
    const { header } = ocr();
    expect(header.length).toBeGreaterThan(0);
    expect(header.join(" ")).not.toMatch(/día hábil/);
  });

  it("fails instead of filling the grid wrong", () => {
    expect(() => ocrSchedule(data.chunks, star.doc_id, SCAN_MONTHS.length + 1, 7)).toThrow(
      /84 dates/,
    );
  });
});

describe("HardPdfs", () => {
  it("lets the visitor compare the scan with what the OCR read", () => {
    render(<HardPdfs data={data} />);
    expect(screen.getByRole("slider", { name: /Comparar el escaneado/ })).toHaveAttribute(
      "aria-valuenow",
      "50",
    );
    expect(screen.getAllByText(/^✓ \d/)).toHaveLength(star.rows.length);
    expect(screen.getAllByText(/^✕ \d/)).toHaveLength(1);
  });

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
