import { join } from "node:path";

import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { readSiteData } from "@/shared/data/load";
import { runConfig } from "@/shared/lib/config";

import { Pipeline } from "./components/Pipeline";

const { meta } = readSiteData(join(__dirname, "../../../data"));

describe("runConfig", () => {
  it("reads the models and figures of the run", () => {
    expect(runConfig(meta.config)).toMatchObject({
      candidates: "50",
      topK: "10",
      llm: "gemma4:26b",
      seed: "42",
    });
  });

  it("fails if the export changes their form", () => {
    expect(() => runConfig({ ...meta.config, retrieval: "top-10" })).toThrow(/config\.retrieval/);
  });
});

describe("Pipeline", () => {
  it("links every document to its official PDF and marks the synthetic scans", () => {
    render(<Pipeline meta={meta} />);
    for (const d of meta.corpus) {
      const item = within(screen.getByText(d.title).closest("li")!);
      expect(item.getByRole("link")).toHaveAttribute("href", d.url);
      expect(item.queryByText("Escaneado de prueba") !== null).toBe(d.scanned);
    }
  });
});
