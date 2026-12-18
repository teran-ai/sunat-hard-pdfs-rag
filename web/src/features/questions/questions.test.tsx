import { join } from "node:path";

import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { readSiteData } from "@/shared/data/load";

import { QuestionDetail } from "./components/QuestionDetail";
import { QuestionExplorer } from "./components/QuestionExplorer";
import { EMPTY_FILTERS, filterQuestions, toSummaries } from "./model";

const data = readSiteData(join(__dirname, "../../../data"));
const items = toSummaries(data.questions);

describe("filterQuestions", () => {
  it("combines set, verdict and layer", () => {
    const keys = filterQuestions(items, {
      ...EMPTY_FILTERS,
      set: "demo",
      layer: "extraction",
      verdict: "fail",
    });
    expect(keys.map((q) => q.key)).toEqual(["demo-11"]);
  });
});

describe("QuestionExplorer", () => {
  it("filters as the visitor types and picks, announces the count and clears", async () => {
    render(<QuestionExplorer items={items} />);
    await userEvent.selectOptions(
      screen.getByRole("combobox", { name: "Capa del fallo" }),
      "extraction",
    );
    expect(screen.getByText(/de 40 preguntas/)).toHaveTextContent("2 de 40 preguntas");
    await userEvent.selectOptions(screen.getByRole("combobox", { name: "Set" }), "dev");
    expect(screen.getByRole("link")).toHaveAttribute(
      "href",
      expect.stringMatching(/^\/preguntas\/dev-11\/?$/),
    );
    await userEvent.click(screen.getByRole("button", { name: "Limpiar filtros" }));
    await userEvent.type(screen.getByRole("searchbox", { name: "Buscar" }), "zzz");
    expect(screen.getByText("Ninguna pregunta coincide con los filtros.")).toBeInTheDocument();
  });
});

describe("verdict counts", () => {
  it("are shown for one set, never for the two together", async () => {
    render(<QuestionExplorer items={items} />);
    expect(screen.getByRole("button", { name: "Acierto" })).toBeInTheDocument();
    await userEvent.selectOptions(screen.getByRole("combobox", { name: "Set" }), "demo");
    expect(screen.getByRole("button", { name: /^Acierto/ })).toHaveTextContent(
      `Acierto${data.evaluation.demo.ok}`,
    );
  });
});

describe("QuestionDetail", () => {
  const detail = (key: string) => {
    const question = data.questions.find((q) => q.key === key)!;
    const view = render(
      <QuestionDetail question={question} chunks={data.chunks} corpus={data.meta.corpus} />,
    );
    return { question, ...view };
  };

  it("links each citation to the page of the official PDF and each passage to its document", () => {
    const { question, container } = detail("demo-11");
    const links = screen.getAllByRole("link").map((a) => a.getAttribute("href"));
    for (const c of question.citations) expect(links).toContain(c.url);
    expect(question.citations[0].url).toMatch(/#page=\d+$/);
    for (const r of question.retrieved) {
      const passage = container.querySelector(`#fragmento-${r.chunk_id}`)!;
      expect(passage.querySelector(`a[href="${data.chunks[r.chunk_id].url}"]`)).toHaveTextContent(
        "Ver en el PDF oficial",
      );
    }
  });

  it("shows why a failure failed, and nothing of it in a correct answer", () => {
    const { question, unmount } = detail("dev-16");
    expect(screen.getByText(question.note!)).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Qué falló: recuperación" })).toBeInTheDocument();
    unmount();
    detail("dev-1");
    expect(screen.queryByText(/Qué falló/)).not.toBeInTheDocument();
  });

  it("prefers the excerpt centred on the evidence", () => {
    const { question, container } = detail("demo-13");
    const r = question.retrieved.find((x) => x.excerpt)!;
    const passage = container.querySelector<HTMLElement>(`#fragmento-${r.chunk_id}`)!;
    expect(within(passage).getByText(/\[NOMBRE\]/)).toBeInTheDocument();
  });
});
