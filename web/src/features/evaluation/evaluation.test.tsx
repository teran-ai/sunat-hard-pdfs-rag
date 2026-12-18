import { join } from "node:path";

import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { readSiteData } from "@/shared/data/load";

import { Evaluation } from "./components/Evaluation";

const data = readSiteData(join(__dirname, "../../../data"));

describe("Evaluation", () => {
  it("gives each set its caveat and its table by type, and the layers only to the published sets", () => {
    render(<Evaluation data={data} />);
    for (const [name, set] of [
      ["Set ciego", data.evaluation.blind],
      ["Set de desarrollo", data.evaluation.dev],
      ["Set de demo", data.evaluation.demo],
    ] as const) {
      const block = within(screen.getByRole("region", { name }));
      expect(block.getByText(set.caveat)).toBeInTheDocument();
      const rows = within(block.getByRole("table", { name: /Por tipo/ })).getAllByRole("row");
      expect(rows).toHaveLength(Object.keys(set.by_type).length + 1);
      expect(block.queryByRole("table", { name: /Por capa/ }) === null).toBe(name === "Set ciego");
    }
  });

  it("links nothing from the blind set", () => {
    render(<Evaluation data={data} />);
    expect(
      within(screen.getByRole("region", { name: "Set ciego" })).queryByRole("link"),
    ).toBeNull();
  });
});
