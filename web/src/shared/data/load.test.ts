// @vitest-environment node
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import { integrityProblems, readSiteData } from "./load";
import { evaluationSchema } from "./schema";

const data = readSiteData(join(__dirname, "../../../data"));

describe("data contract", () => {
  it("parses every file of data/ and finds no cross-file problem", () => {
    expect(data.questions).toHaveLength(data.evaluation.dev.questions + data.evaluation.demo.questions);
    expect(integrityProblems(data)).toEqual([]);
  });

  it("reports a retrieved chunk that is missing from chunks.json", () => {
    const first = data.questions[0];
    const id = first.retrieved[0].chunk_id;
    const chunks = { ...data.chunks };
    delete chunks[id];
    expect(integrityProblems({ ...data, chunks })).toContain(`${first.key}: chunk ${id} missing in chunks.json`);
  });

  it("reports figures that do not match the questions", () => {
    const questions = data.questions.map((q) => (q.key === "dev-1" ? { ...q, verdict: "fail" as const } : q));
    const problems = integrityProblems({ ...data, questions });
    expect(problems).toContain('dev: "ok" does not add up');
    expect(problems).toContain("dev-1: a failure needs its layer and a correct answer has none");
  });

  it("rejects a total of the sets and anything else of the blind set", () => {
    const { evaluation } = data;
    expect(evaluationSchema.safeParse({ ...evaluation, total: 55 }).success).toBe(false);
    const blind = { ...evaluation.blind, questions_text: ["…"] };
    expect(evaluationSchema.safeParse({ ...evaluation, blind }).success).toBe(false);
  });
});
