import { readFileSync } from "node:fs";
import { join } from "node:path";
import { z } from "zod";

import {
  chunksSchema,
  evaluationSchema,
  experimentsSchema,
  hardPdfsSchema,
  LAYERS,
  metaSchema,
  questionsSchema,
  SETS,
  VERDICTS,
  type Chunk,
  type Evaluation,
  type Experiment,
  type HardPdfs,
  type Meta,
  type Question,
} from "./schema";

export type SiteData = {
  meta: Meta;
  questions: Question[];
  chunks: Record<string, Chunk>;
  evaluation: Evaluation;
  experiments: Experiment[];
  hardPdfs: HardPdfs;
};

function parseFile<T>(dir: string, name: string, schema: z.ZodType<T>): T {
  const raw: unknown = JSON.parse(readFileSync(join(dir, name), "utf8"));
  const result = schema.safeParse(raw);
  if (!result.success) {
    throw new Error(`data/${name} does not match the contract:\n${z.prettifyError(result.error)}`);
  }
  return result.data;
}

/** Cross-file checks that a schema alone cannot express. Returns the problems found. */
export function integrityProblems(data: SiteData): string[] {
  const problems: string[] = [];
  const docs = new Set(data.meta.corpus.map((d) => d.doc_id));
  const byKey = new Map(data.questions.map((q) => [q.key, q]));

  for (const q of data.questions) {
    for (const r of q.retrieved) {
      if (!data.chunks[r.chunk_id]) problems.push(`${q.key}: chunk ${r.chunk_id} missing in chunks.json`);
    }
    for (const c of q.citations) {
      if (!q.retrieved.some((r) => r.chunk_id === c.chunk_id)) {
        problems.push(`${q.key}: cited chunk ${c.chunk_id} was not retrieved`);
      }
    }
    if ((q.verdict === "ok") !== (q.layer === null)) {
      problems.push(`${q.key}: a failure needs its layer and a correct answer has none`);
    }
  }
  if (byKey.size !== data.questions.length) problems.push("duplicate question keys");

  for (const c of Object.values(data.chunks)) {
    if (!docs.has(c.doc_id)) problems.push(`chunk ${c.chunk_id}: document ${c.doc_id} not in meta.corpus`);
  }

  for (const set of SETS) {
    const rows = data.questions.filter((q) => q.set === set);
    const result = data.evaluation[set];
    if (rows.length !== result.questions) problems.push(`${set}: ${rows.length} questions, not ${result.questions}`);
    for (const v of VERDICTS) {
      if (rows.filter((q) => q.verdict === v).length !== result[v]) problems.push(`${set}: "${v}" does not add up`);
    }
    for (const l of LAYERS) {
      if (rows.filter((q) => q.layer === l).length !== (result.by_layer[l] ?? 0)) {
        problems.push(`${set}: layer "${l}" does not add up`);
      }
    }
  }

  const { star_case: star } = data.hardPdfs;
  if (!docs.has(star.doc_id)) problems.push(`star case: document ${star.doc_id} not in meta.corpus`);
  for (const row of star.rows) {
    if (!byKey.has(row.key)) problems.push(`star case: question ${row.key} does not exist`);
    if (row.original[row.column] !== row.expected) problems.push(`star case ${row.key}: expected cell not in its row`);
    if (!data.chunks[row.ocr_chunk_id]?.text.includes(row.ocr_text)) {
      problems.push(`star case ${row.key}: the OCR row is not in ${row.ocr_chunk_id}`);
    }
  }
  return problems;
}

/** Reads and validates data/*.json. Runs at build time only (Server Components, tests). */
export function readSiteData(dir: string): SiteData {
  const data: SiteData = {
    meta: parseFile(dir, "meta.json", metaSchema),
    questions: parseFile(dir, "questions.json", questionsSchema),
    chunks: parseFile(dir, "chunks.json", chunksSchema),
    evaluation: parseFile(dir, "evaluation.json", evaluationSchema),
    experiments: parseFile(dir, "experiments.json", experimentsSchema),
    hardPdfs: parseFile(dir, "hard-pdfs.json", hardPdfsSchema),
  };
  const problems = integrityProblems(data);
  if (problems.length) throw new Error(`data/ is inconsistent:\n${problems.join("\n")}`);
  return data;
}
