import type { Chunk, CorpusDoc, Problem, Question, StarCase } from "@/shared/data/schema";

export type ScheduleCell = {
  /** Last digit of the RUC: the header of the official table, which the OCR lost. */
  digit: string;
  original: string;
  /** What the OCR read at the same place of the row. */
  ocr: string;
  expected: boolean;
  /** The date that the system gave in its answer, if it gave one. */
  answered: boolean;
};

/** "11* día hábil de enero 12* día…" → one text per date. */
export function splitOcrDates(text: string): string[] {
  return text.split(/\s+(?=\d+\S? día)/).filter(Boolean);
}

/**
 * The columns of one month, official and as read by the OCR, matched by position. Throws when the two do not have the
 * same number of dates: the page would pair them wrong.
 */
export function scheduleCells(row: StarCase["rows"][number], answer: string): ScheduleCell[] {
  const dates = splitOcrDates(row.ocr_text);
  const columns = Object.entries(row.original);
  if (dates.length !== columns.length) {
    throw new Error(
      `star case ${row.key}: ${dates.length} OCR dates for ${columns.length} columns`,
    );
  }
  // "0" and "1" are integer-like keys, so JavaScript lists them first, which is also their order in the document.
  return columns.map(([digit, original], i) => ({
    digit,
    original,
    ocr: dates[i],
    expected: digit === row.column,
    answered: answer.includes(dates[i]),
  }));
}

/** Documents that the texts of a problem name by number ("#2"), in corpus order. */
export function mentionedDocs(problem: Problem, corpus: CorpusDoc[]): CorpusDoc[] {
  const text = [problem.problem, problem.metric, problem.validation].join(" ");
  const nums = new Set([...text.matchAll(/#(\d+)/g)].map((m) => Number(m[1])));
  return corpus.filter((d) => nums.has(d.num));
}

export type StarRow = StarCase["rows"][number] & { question: Question; cells: ScheduleCell[] };

export function starRows(star: StarCase, questions: Question[]): StarRow[] {
  return star.rows.map((row) => {
    const question = questions.find((q) => q.key === row.key);
    if (!question) throw new Error(`star case: question ${row.key} does not exist`);
    return { ...row, question, cells: scheduleCells(row, question.answer) };
  });
}

export type OcrSchedule = {
  /** What survived of the header, line by line, before the title of the table ("RUC OBLIGACIÓN", "4y5"). */
  header: string[];
  /** The dates of each month row, in the order of the document, exactly as the OCR read them ("15% día hábil de junio"). */
  rows: string[][];
};

const OCR_DATE = /\d+\S?\s+día hábil de [a-záéíóúñ]+/giu;

/**
 * The schedule (#5) as the OCR read it, from its indexed chunks: the first chunk holds the header, the rest the dates.
 * The OCR keeps the order of the dates (even where it moves a month label after them), so they are grouped by row.
 * Throws when the count is not `months` × `columns`: the grid would be filled wrong.
 */
export function ocrSchedule(
  chunks: Record<string, Chunk>,
  docId: string,
  months: number,
  columns: number,
): OcrSchedule {
  const doc = Object.values(chunks)
    .filter((c) => c.doc_id === docId)
    .sort((a, b) => a.chunk_id.localeCompare(b.chunk_id));
  const [first, ...rest] = doc;
  if (!first) throw new Error(`ocr schedule: no chunks for ${docId}`);
  const lines = first.text.split("\n");
  const title = lines.findIndex((l) => l.startsWith("CRONOGRAMA"));
  const header = lines
    .slice(0, title < 0 ? 0 : title)
    .map((l) => l.trim())
    .filter(Boolean);
  const dates = rest.flatMap((c) => c.text.match(OCR_DATE) ?? []);
  if (dates.length !== months * columns) {
    throw new Error(
      `ocr schedule ${docId}: ${dates.length} dates for ${months} × ${columns} cells`,
    );
  }
  return {
    header,
    rows: Array.from({ length: months }, (_, r) => dates.slice(r * columns, (r + 1) * columns)),
  };
}
