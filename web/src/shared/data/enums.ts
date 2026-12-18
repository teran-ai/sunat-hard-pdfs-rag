// Closed value lists of the data contract. Apart from schema.ts so client components can use them without bundling zod.

export const SETS = ["dev", "demo"] as const;
export const QUESTION_TYPES = [
  "norm",
  "guide",
  "table",
  "table_ocr_expected_fail",
  "calc",
  "cross_doc",
  "partial",
  "false_premise",
  "out_of_scope",
] as const;
export const VERDICTS = ["ok", "partial", "fail"] as const;
/** In the order of the pipeline: where an answer can be lost. */
export const LAYERS = ["extraction", "chunking", "retrieval", "generation"] as const;
export const DECISIONS = ["adopted", "rejected"] as const;
