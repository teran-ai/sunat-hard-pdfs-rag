import { join } from "node:path";

import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { readSiteData } from "@/shared/data/load";

import { Overview } from "./components/Overview";
import { lossesByLayer } from "./model";

const data = readSiteData(join(__dirname, "../../../data"));

describe("lossesByLayer", () => {
  it("matches the figures of each set", () => {
    for (const { layer, sets } of lossesByLayer(data.questions)) {
      expect(sets.dev).toHaveLength(data.evaluation.dev.by_layer[layer] ?? 0);
      expect(sets.demo).toHaveLength(data.evaluation.demo.by_layer[layer] ?? 0);
    }
  });
});

describe("Overview", () => {
  it("shows each set with its own figures and caveat, and no total", () => {
    const { container } = render(<Overview data={data} />);
    for (const [name, set] of [
      ["Set ciego", data.evaluation.blind],
      ["Set de desarrollo", data.evaluation.dev],
      ["Set de demo", data.evaluation.demo],
    ] as const) {
      const card = screen.getByRole("heading", { name }).closest("li")!;
      expect(within(card).getByText(`de ${set.questions}`)).toBeInTheDocument();
      expect(within(card).getByText(set.caveat)).toBeInTheDocument();
    }
    const { dev, demo, blind } = data.evaluation;
    const all = dev.questions + demo.questions + blind.questions;
    expect(container.textContent).not.toMatch(new RegExp(`\\b${all}\\b`));
    expect(container.textContent).not.toMatch(new RegExp(`\\b${dev.ok + demo.ok}\\b`));
  });

  it("tells the star case with the figures of the data", () => {
    render(<Overview data={data} />);
    expect(screen.getByText(/El sistema respondió el día 11; era el 16\./)).toBeInTheDocument();
  });
});
