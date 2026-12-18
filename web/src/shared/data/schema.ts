import { z } from "zod";

import { DECISIONS, LAYERS, QUESTION_TYPES, SETS, VERDICTS } from "./enums";

// Contract of data/*.json, written by scripts/export_web.py (SCHEMA_VERSION). Change both together.

export { DECISIONS, LAYERS, QUESTION_TYPES, SETS, VERDICTS };

const run = z.object({ workbook: z.string(), date: z.string(), commit: z.string() });

export const metaSchema = z.object({
  schema_version: z.literal(1),
  generated_on: z.string(),
  commit: z.string(),
  config: z.object({
    embedding_model: z.string(),
    reranker: z.string(),
    retrieval: z.string(),
    dense_search: z.string(),
    llm: z.string(),
    ollama: z.string(),
    prompt: z.string(),
    chunks: z.string(),
  }),
  runs: z.object({ dev: run, demo: run }),
  excerpt_chars: z.number().int(),
  chunks_total: z.number().int(),
  chunks_published: z.number().int(),
  corpus: z.array(
    z.object({
      num: z.number().int(),
      doc_id: z.string(),
      title: z.string(),
      url: z.url(),
      pages: z.number().int(),
      indexed: z.boolean(),
      scanned: z.boolean(),
      columns: z.boolean(),
      chunks: z.number().int(),
      excerpt_only: z.boolean(),
    }),
  ),
});

export const questionSchema = z.object({
  key: z.string(),
  set: z.enum(SETS),
  id: z.number().int(),
  type: z.enum(QUESTION_TYPES),
  question: z.string(),
  expected_answer: z.string(),
  expected_sources: z.array(z.string()),
  evidence: z.string().nullable(),
  answer: z.string(),
  coverage: z.enum(["none", "partial", "full"]),
  citations: z.array(z.object({ citation: z.string(), chunk_id: z.string(), url: z.url() })),
  retrieved: z.array(
    z.object({
      rank: z.number().int(),
      label: z.string(),
      chunk_id: z.string(),
      score: z.number(),
      cited: z.boolean(),
      extra: z.boolean(),
      /** The passage of a guide centred on the evidence of this question; null when chunks.json already shows it. */
      excerpt: z.string().nullable(),
    }),
  ),
  checks: z.object({
    failed: z.array(z.string()),
    retrieval_recall: z.number().nullable(),
    citation_recall: z.number().nullable(),
    sources_not_retrieved: z.array(z.string()),
    coverage_ok: z.boolean().nullable(),
  }),
  verdict: z.enum(VERDICTS),
  /** null: not graded (dev set). */
  citation_error: z.boolean().nullable(),
  note: z.string().nullable(),
  layer: z.enum(LAYERS).nullable(),
  timings: z.object({ search_s: z.number(), generate_s: z.number() }),
  prompt_tokens: z.number().int(),
});

export const chunkSchema = z.object({
  chunk_id: z.string(),
  doc_id: z.string(),
  citation: z.string(),
  route: z.string(),
  page: z.number().int(),
  page_end: z.number().int(),
  kind: z.enum(["text", "table"]),
  ocr: z.boolean(),
  url: z.url(),
  text: z.string(),
  excerpt: z.boolean(),
});

const tally = z.object({
  questions: z.number().int(),
  ok: z.number().int(),
  partial: z.number().int(),
  fail: z.number().int(),
});
const setResult = tally.extend({
  /** null: not graded (dev set). */
  citation_errors: z.number().int().nullable(),
  caveat: z.string(),
  by_type: z.partialRecord(z.enum(QUESTION_TYPES), tally),
});
const openSet = setResult.extend({ by_layer: z.partialRecord(z.enum(LAYERS), z.number().int()) });

/** Three sets, never added up. strictObject: a total, or anything else of the blind set, fails the build. */
export const evaluationSchema = z.strictObject({
  dev: openSet,
  demo: openSet,
  blind: z.strictObject({ ...setResult.shape, worst_failure: z.string() }),
});

export const experimentSchema = z.object({
  id: z.string(),
  date: z.string(),
  name: z.string(),
  change: z.string(),
  questions: z.string(),
  metric: z.string(),
  before: z.string(),
  after: z.string(),
  decision: z.enum(DECISIONS),
  cause: z.string(),
  log_heading: z.string(),
});

export const hardPdfsSchema = z.object({
  problems: z.array(
    z.object({
      id: z.string(),
      title: z.string(),
      problem: z.string(),
      fix: z.string(),
      metric: z.string(),
      before: z.string(),
      after: z.string(),
      validation: z.string().nullable(),
      source: z.string(),
    }),
  ),
  star_case: z.object({
    title: z.string(),
    doc_id: z.string(),
    problem: z.string(),
    number_recall: z.string(),
    rows: z.array(
      z.object({
        key: z.string(),
        month: z.string(),
        column: z.string(),
        original: z.record(z.string(), z.string()),
        expected: z.string(),
        ocr_chunk_id: z.string(),
        ocr_text: z.string(),
      }),
    ),
  }),
});

export const questionsSchema = z.array(questionSchema);
export const chunksSchema = z.record(z.string(), chunkSchema);
export const experimentsSchema = z.array(experimentSchema);

export type Meta = z.infer<typeof metaSchema>;
export type CorpusDoc = Meta["corpus"][number];
export type Question = z.infer<typeof questionSchema>;
export type QuestionSet = Question["set"];
export type QuestionType = Question["type"];
export type Retrieved = Question["retrieved"][number];
export type Verdict = Question["verdict"];
export type Layer = (typeof LAYERS)[number];
export type Chunk = z.infer<typeof chunkSchema>;
export type Evaluation = z.infer<typeof evaluationSchema>;
export type Tally = z.infer<typeof tally>;
export type Experiment = z.infer<typeof experimentSchema>;
export type Decision = Experiment["decision"];
export type HardPdfs = z.infer<typeof hardPdfsSchema>;
export type Problem = HardPdfs["problems"][number];
export type StarCase = HardPdfs["star_case"];
