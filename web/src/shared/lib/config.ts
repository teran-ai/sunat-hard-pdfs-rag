import type { Meta } from "@/shared/data/schema";

function match(text: string, pattern: RegExp, name: string): string[] {
  const m = text.match(pattern);
  if (!m) throw new Error(`meta.json: config.${name} has an unexpected form: ${text}`);
  return m.slice(1);
}

/** The figures of the run, taken from the descriptions that meta.json carries. Fails the build if their form changes. */
export function runConfig(config: Meta["config"]) {
  const [candidates, topK, maxPerDoc, maxExtra] = match(
    config.retrieval,
    /^(\d+) candidates → rerank → top-(\d+), max (\d+) per doc, \+ up to (\d+) extra/,
    "retrieval",
  );
  const [llm, temperature, seed, numCtx] = match(
    config.llm,
    /^(\S+) \(Ollama\), temperature ([\d.]+), seed (\d+), num_ctx (\d+)/,
    "llm",
  );
  const [embedding] = match(config.embedding_model, /^(\S+) @ /, "embedding_model");
  const [reranker] = match(config.reranker, /^(\S+) @ /, "reranker");
  return { candidates, topK, maxPerDoc, maxExtra, llm, temperature, seed, numCtx, embedding, reranker };
}
