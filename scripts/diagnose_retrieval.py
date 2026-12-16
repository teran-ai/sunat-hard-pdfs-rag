"""Where the expected chunk of each dev-set question is lost on its way to the LLM, with the baseline configuration.

For every expected source of the frozen rows (out_of_scope rows have none): its best position among the
RERANK_CANDIDATES chunks of the dense search (bge-m3), its position after the reranker, its size in tokens (the
reranker truncates at RERANKER_MAX_LENGTH), whether it reaches the chunks given to the LLM (capped top-k, then the
extras) and, if not, the stage where it is lost. Also the documents of the top-k. Nothing is generated (no Ollama)
and the configuration is not changed.

    HF_HUB_OFFLINE=1 python -m scripts.diagnose_retrieval
    HF_HUB_OFFLINE=1 python -m scripts.diagnose_retrieval --rewrite eval/results/2026-12-15_above-far.xlsx

--rewrite (exp/query-rewrite): each question is measured twice, alone (before) and with the variants of
answer.rewrite (after). With variants, the dense rank is the best over the queries, and the reranker rank is the
position in the RRF fusion of the reranked lists, which is what select() takes the chunks for the LLM from. The
graded workbook given gives the verdict of each row, to see that the rows graded correct do not get worse.
--original-weight W (exp/query-rewrite-weighted) adds a column where the original question weighs W in the fusion;
the column of weight 1 is always shown. The variants are written once and used for every column.
"""
import argparse

from collections import Counter

from eval.compare import alternatives, find, split_refs
from src import answer as answer_mod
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


def best_rank(ids: set[str], ranked_lists: list[list[str]]) -> int | None:
    """Best 1-based position of any of ids over several rankings, None if in none."""
    ranks = [r for r in (rank(ids, ranked) for ranked in ranked_lists) if r is not None]
    return min(ranks) if ranks else None


def diagnose(rows: list[dict], chunks: list[dict], variants: dict[str, list[str]] | None = None,
             original_weight: float = 1) -> list[dict]:
    """variants: row id → rewritten questions, searched with the question and fused as search() does, the original
    weighing original_weight."""
    tokens = {c["chunk_id"]: count_tokens(c["text"]) for c in chunks}
    search_mod.warmup()
    ids = lambda hs: [h["chunk_id"] for h in hs]
    out = []
    for row in rows:
        refs = split_refs([row["expected_sources"]])
        if not refs:
            continue
        queries = [row["question"], *(variants or {}).get(row["id"], [])]
        dense = [ids(search_mod._ranked(q, RERANK_CANDIDATES, rerank=False)) for q in queries]
        reranked_lists = [search_mod._ranked(q, RERANK_CANDIDATES, rerank=True) for q in queries]
        weights = [original_weight] + [1] * (len(queries) - 1)
        reranked = reranked_lists[0] if len(queries) == 1 else search_mod.rrf(reranked_lists, weights=weights)
        given = search_mod.select(reranked, TOP_K, MAX_PER_DOC, EXTRA_CAP)
        top, extra = given[:TOP_K], given[TOP_K:]
        for ref in refs:
            d = diagnose_source(ref, chunks, dense[0], ids(reranked), ids(top), ids(extra), tokens)
            src_ids = {c["chunk_id"] for a in alternatives(ref) for c in find(a, chunks)}
            out.append({"id": row["id"], "type": row["type"], "top_docs": docs_count(top),
                        **d, "dense_rank": best_rank(src_ids, dense)})
    return out


def _short(stage_name: str) -> str:
    return {TOP: "top", EXTRA: "extra", RERANK: "lost (rerank)", CAP: "lost (cap)", DENSE: "lost (dense)"}[stage_name]


def compare_table(before: list[dict], afters: list[tuple[str, list[dict]]], verdicts: dict[str, str]) -> str:
    """Before and after (one column per variant run) of every expected source: dense → reranker (or fused) rank →
    reaches the LLM? ↑ / ↓: the source enters / leaves the context against before."""
    inside = (TOP, EXTRA)
    cell = lambda r: f"{_cell(r['dense_rank'])} → {_cell(r['rerank_rank'])} → {_short(r['stage'])}"
    mark = lambda b, a: " **↑**" if b["stage"] not in inside and a["stage"] in inside else \
        " **↓**" if b["stage"] in inside and a["stage"] not in inside else ""
    lines = ["| Q | type | verdict | source | before: dense → rerank → context | "
             + " | ".join(f"{name}: dense → fused → context" for name, _ in afters) + " |",
             "|---|---|---|---|---|" + "---|" * len(afters)]
    for i, b in enumerate(before):
        lines.append(f"| {b['id']} | {b['type']} | {verdicts.get(b['id']) or '—'} | {b['source']} | {cell(b)} | "
                     + " | ".join(f"{cell(res[i])}{mark(b, res[i])}" for _, res in afters) + " |")
    return "\n".join(lines)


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
    from eval.run import load_base, load_rows
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--rewrite", metavar="GRADED_XLSX",
                   help="measure without and with the query variants; the workbook gives each row's verdict")
    p.add_argument("--original-weight", type=float,
                   help="with --rewrite: also measure the fusion where the original question weighs this")
    args = p.parse_args()
    rows, chunks = load_rows(), load_chunks()
    if not args.rewrite:
        results = diagnose(rows, chunks)
        print(table(results))
        print()
        print(summary(results))
        return
    variants = {r["id"]: answer_mod.rewrite(r["question"]) for r in rows if split_refs([r["expected_sources"]])}
    for r in rows:
        for v in variants.get(r["id"], []):
            print(f"Q{r['id']} · {v}")
    before = diagnose(rows, chunks)
    afters = [("variants, weight 1", diagnose(rows, chunks, variants))]
    if args.original_weight and args.original_weight != 1:
        w = args.original_weight
        afters.append((f"variants, weight {w:g}", diagnose(rows, chunks, variants, original_weight=w)))
    verdicts = {k: v["verdict"] for k, v in load_base(args.rewrite).items()}
    print()
    print(compare_table(before, afters, verdicts))
    for name, res in [("before", before), *afters]:
        print(f"\n{name}\n{summary(res)}")


if __name__ == "__main__":
    main()
