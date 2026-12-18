import type { Layer, Question, QuestionSet, QuestionType, Verdict } from "@/shared/data/schema";
import { matchesQuery } from "@/shared/lib/text";

/** What the explorer list needs: serializable and light (no answers, no passages). */
export type QuestionSummary = {
  key: string;
  set: QuestionSet;
  id: number;
  question: string;
  type: QuestionType;
  verdict: Verdict;
  layer: Layer | null;
};

export type Filters = {
  query: string;
  set: QuestionSet | "";
  type: QuestionType | "";
  verdict: Verdict | "";
  layer: Layer | "";
};

export const EMPTY_FILTERS: Filters = { query: "", set: "", type: "", verdict: "", layer: "" };

export function toSummaries(questions: Question[]): QuestionSummary[] {
  return questions.map(({ key, set, id, question, type, verdict, layer }) => ({
    key,
    set,
    id,
    question,
    type,
    verdict,
    layer,
  }));
}

export function filterQuestions(items: QuestionSummary[], f: Filters): QuestionSummary[] {
  return items.filter(
    (q) =>
      (!f.query || matchesQuery(`Q${q.id} ${q.question}`, f.query)) &&
      (!f.set || q.set === f.set) &&
      (!f.type || q.type === f.type) &&
      (!f.verdict || q.verdict === f.verdict) &&
      (!f.layer || q.layer === f.layer),
  );
}
