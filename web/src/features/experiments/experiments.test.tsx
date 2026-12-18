import { join } from "node:path";

import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { readSiteData } from "@/shared/data/load";

import { Experiments } from "./components/Experiments";

const { experiments } = readSiteData(join(__dirname, "../../../data"));

describe("Experiments", () => {
  it("shows every experiment once, with its cause, and no verdict as a bare icon", () => {
    const { container } = render(<Experiments experiments={experiments} />);
    for (const e of experiments) {
      const card = screen.getByRole("heading", { name: e.name }).closest("li")!;
      expect(within(card).getByText(`${e.cause}.`, { exact: false })).toBeInTheDocument();
    }
    expect(screen.getAllByText("Adoptado")).toHaveLength(
      experiments.filter((e) => e.decision === "adopted").length,
    );
    expect(container.textContent).not.toMatch(/✅|⚠️|❌/);
  });
});
