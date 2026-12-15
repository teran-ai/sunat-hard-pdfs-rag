"""Where the expected chunk of each dev-set question is lost on its way to the LLM, with the baseline configuration.

For every expected source of the frozen rows (out_of_scope rows have none): its best position among the
RERANK_CANDIDATES chunks of the dense search (bge-m3), its position after the reranker, its size in tokens (the
reranker truncates at RERANKER_MAX_LENGTH), whether it reaches the chunks given to the LLM (capped top-k, then the
extras) and, if not, the stage where it is lost. Also the documents of the top-k. Nothing is generated (no Ollama)
and the configuration is not changed.

    HF_HUB_OFFLINE=1 python -m scripts.diagnose_retrieval
"""

from collections import Counter

from eval.compare import alternatives, find, split_refs
from src import search as search_mod
from src.config import EXTRA_CAP, MAX_PER_DOC, RERANK_CANDIDATES, RERANKER_MAX_LENGTH, TOP_K
from src.index import load_chunks
from src.tokens import count_tokens

# stages, in pipeline order
DENSE, RERANK, CAP = "dense (not in top-50)", f"reranker (rank > {TOP_K})", "cap per document"
TOP, EXTRA = f"reaches the LLM (top-{TOP_K})", "reaches the LLM (extra)"


def rank(ids: set[str], ranked: list[str]) -> int | None:
    """1-based position of the first of ids in ranked, None if absent."""
    return next((i for i, cid in enumerate(ranked, 1) if cid in ids), None)


def stage(ids: set[str], reranked: list[str], top: list[str], extra: list[str]) -> str:
    """Where the expected chunks (ids) stop: in the top-k or the extras given to the LLM; else lost by the cap
    (the reranker put one in the top-k but the per-document cap pushed it out), by the reranker (it is among the
    candidates but below rank k) or by the dense search (not among the candidates)."""
    if ids & set(top):
        return TOP
    if ids & set(extra):
        return EXTRA
    r = rank(ids, reranked)
    if r is None:
        return DENSE
    return CAP if r <= TOP_K else RERANK


def diagnose_source(ref: str, chunks: list[dict], dense: list[str], reranked: list[str], top: list[str],
                    extra: list[str], tokens: dict[str, int]) -> dict:
    """One expected source (any of its " / " alternatives counts)."""
    ids = {c["chunk_id"] for a in alternatives(ref) for c in find(a, chunks)}
    best = next((cid for cid in reranked if cid in ids), None)       # the expected chunk the reranker liked most
    return {"source": ref, "dense_rank": rank(ids, dense), "rerank_rank": rank(ids, reranked), "chunk": best,
            "tokens": tokens.get(best), "over_max": best is not None and tokens[best] > RERANKER_MAX_LENGTH,
            "stage": stage(ids, reranked, top, extra)}


def docs_count(hits: list[dict]) -> str:
    return ", ".join(f"{d} {n}" for d, n in Counter(h["doc_id"] for h in hits).most_common())


def diagnose(rows: list[dict], chunks: list[dict]) -> list[dict]:
    tokens = {c["chunk_id"]: count_tokens(c["text"]) for c in chunks}
    search_mod.warmup()
    out = []
    for row in rows:
        refs = split_refs([row["expected_sources"]])
        if not refs:
            continue
        dense = search_mod._ranked(row["question"], RERANK_CANDIDATES, rerank=False)
        reranked = search_mod._ranked(row["question"], RERANK_CANDIDATES, rerank=True)
        given = search_mod.select(reranked, TOP_K, MAX_PER_DOC, EXTRA_CAP)
        top, extra = given[:TOP_K], given[TOP_K:]
        ids = lambda hs: [h["chunk_id"] for h in hs]
        for ref in refs:
            out.append({"id": row["id"], "type": row["type"], "top_docs": docs_count(top),
                        **diagnose_source(ref, chunks, ids(dense), ids(reranked), ids(top), ids(extra), tokens)})
    return out


def _cell(x) -> str:
    return "no entra" if x is None else str(x)


def table(results: list[dict]) -> str:
    lines = ["| Q | source | dense rank | rerank rank | chunk (tokens) | >512 | stage | top-8 by doc |",
             "|---|---|---|---|---|---|---|---|"]
    for r in results:
        chunk = f"{r['chunk']} ({r['tokens']})" if r["chunk"] else "—"
        lines.append(f"| {r['id']} | {r['source']} | {_cell(r['dense_rank'])} | {_cell(r['rerank_rank'])} | {chunk} | "
                     f"{'sí' if r['over_max'] else 'no' if r['chunk'] else '—'} | {r['stage']} | {r['top_docs']} |")
    return "\n".join(lines)


def summary(results: list[dict]) -> str:
    """Sources lost per stage, and questions by their worst source (a question reaches the LLM only if all do)."""
    order = [DENSE, RERANK, CAP, EXTRA, TOP]
    by_source = Counter(r["stage"] for r in results)
    worst = {}
    for r in results:
        if r["id"] not in worst or order.index(r["stage"]) < order.index(worst[r["id"]]):
            worst[r["id"]] = r["stage"]
    by_question = Counter(worst.values())
    lines = [f"{'stage':<28} sources  questions"]
    for s in order:
        lines.append(f"{s:<28} {by_source[s]:>7}  {by_question[s]:>9}")
    lines.append(f"{'total':<28} {len(results):>7}  {len(worst):>9}")
    return "\n".join(lines)


def main() -> None:
    from eval.run import load_rows
    results = diagnose(load_rows(), load_chunks())
    print(table(results))
    print()
    print(summary(results))


if __name__ == "__main__":
    main()
