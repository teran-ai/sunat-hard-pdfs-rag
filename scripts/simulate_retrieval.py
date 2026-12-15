"""Retrieval-only simulation of context variants on the frozen dev set: no LLM, the default config untouched.

The dense ranking (bge-m3, top RERANK_CANDIDATES) and the reranker ranking of each question are computed once and
reused by every variant. A variant is a way to pick the chunks given to the LLM from them:

- top-k with a per-document cap (and the baseline's extras: up to MAX_EXTRA_CHUNKS more under a cap of EXTRA_CAP),
- the reranker ranking, the dense ranking, or both fused by RRF (k=60).

For each variant: how many expected sources (and questions: all of their sources) reach the context, which questions
are gained or lost against the base, and an estimate of the longest prompt. The prompt size is estimated without the
LLM: Gemma's tokens are fitted on the baseline run (eval/runs/<date>_baseline.jsonl), where the real prompt_eval_count
of every question is known, as a linear function of the bge-m3 tokens of the same prompt.

    HF_HUB_OFFLINE=1 python -m scripts.simulate_retrieval
"""

from dataclasses import dataclass
import json

from eval.compare import alternatives, find, split_refs
from scripts.diagnose_retrieval import rank
from src import search as search_mod
from src.answer import build_prompt
from src.config import EXTRA_CAP, MAX_EXTRA_CHUNKS, MAX_PER_DOC, RERANK_CANDIDATES, ROOT
from src.index import load_chunks, metadata
from src.tokens import count_tokens

BASELINE_RUN = ROOT / "eval" / "runs" / "2026-12-15_baseline.jsonl"
RRF_K = 60
# The configuration this simulation was run against (the baseline), fixed here so that the figures logged on
# 2026-12-15 stay reproducible after the defaults moved to top-10 and num_ctx 12288.
BASE_K = 8
BASE_NUM_CTX = 8192


@dataclass(frozen=True)
class Variant:
    name: str
    ranking: str          # "rerank" | "dense" | "rrf"
    k: int = BASE_K
    max_per_doc: int | None = MAX_PER_DOC


VARIANTS = (
    Variant("base (top-8, tope 4)", "rerank"),
    Variant("top-10, tope 4", "rerank", k=10),
    Variant("top-12, tope 4", "rerank", k=12),
    Variant("RRF denso+reranker, top-8", "rrf"),
    Variant("RRF denso+reranker, top-10", "rrf", k=10),
    Variant("tope 3, top-8", "rerank", max_per_doc=3),
    Variant("sin reranker (denso), top-8", "dense"),
)


def rrf_ranking(dense: list[dict], reranked: list[dict], k: int = RRF_K) -> list[dict]:
    """The candidates ordered by RRF over their dense rank and their reranker rank."""
    return search_mod.rrf([dense, reranked], k)


def context(v: Variant, dense: list[dict], reranked: list[dict]) -> list[dict]:
    ranked = {"rerank": reranked, "dense": dense, "rrf": rrf_ranking(dense, reranked) if v.ranking == "rrf" else []}
    return search_mod.add_extra(ranked[v.ranking], v.k, v.max_per_doc, EXTRA_CAP, MAX_EXTRA_CHUNKS)


def sources_reached(refs: list[str], chunks: list[dict], given: list[str]) -> list[bool]:
    return [bool({c["chunk_id"] for a in alternatives(r) for c in find(a, chunks)} & set(given)) for r in refs]


def fit_line(xs: list[float], ys: list[float]) -> tuple[float, float]:
    """Least squares y = a + b·x."""
    n, mx, my = len(xs), sum(xs) / len(xs), sum(ys) / len(ys)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return my - b * mx, b


def prompt_size(question: str, given: list[dict]) -> int:
    """bge-m3 tokens of the prompt the LLM would get."""
    return count_tokens(build_prompt(question, given))


def token_model(by_id: dict[str, dict], rows: list[dict]) -> tuple[float, float, float]:
    """(a, b, worst relative error) of Gemma tokens ≈ a + b · bge-m3 tokens, fitted on the baseline run."""
    runs = [json.loads(line) for line in BASELINE_RUN.open(encoding="utf-8")][1:]
    q = {r["id"]: r["question"] for r in rows}
    xs = [prompt_size(q[r["id"]], [by_id[x["chunk_id"]] for x in r["retrieved"]]) for r in runs]
    ys = [r["prompt_tokens"] for r in runs]
    a, b = fit_line(xs, ys)
    return a, b, max(abs(a + b * x - y) / y for x, y in zip(xs, ys))


def simulate(rows: list[dict], chunks: list[dict]) -> tuple[list[dict], dict]:
    by_id = {c["chunk_id"]: {**metadata(c), "chunk_id": c["chunk_id"], "text": c["text"]} for c in chunks}  # as indexed
    a, b, err = token_model(by_id, rows)
    search_mod.warmup()
    ranks = {r["id"]: (search_mod._ranked(r["question"], RERANK_CANDIDATES, rerank=False),
                       search_mod._ranked(r["question"], RERANK_CANDIDATES, rerank=True)) for r in rows}
    out = []
    for v in VARIANTS:
        reached, questions, max_tokens = 0, [], 0
        for r in rows:
            given = context(v, *ranks[r["id"]])
            max_tokens = max(max_tokens, round(a + b * prompt_size(r["question"], given)))
            refs = split_refs([r["expected_sources"]])
            if refs:
                ok = sources_reached(refs, chunks, [h["chunk_id"] for h in given])
                reached += sum(ok)
                if all(ok):
                    questions.append(r["id"])
        out.append({"variant": v.name, "sources": reached, "questions": questions, "max_tokens": max_tokens,
                    "n_sources": sum(len(split_refs([r["expected_sources"]])) for r in rows),
                    "n_questions": sum(bool(r["expected_sources"]) for r in rows)})
    return out, {"a": a, "b": b, "max_error": err}


def table(results: list[dict]) -> str:
    base = set(results[0]["questions"])
    lines = [f"| variante | fuentes | preguntas | ganadas vs base | perdidas vs base | tokens máx. (de {BASE_NUM_CTX}) |",
             "|---|---|---|---|---|---|"]
    for r in results:
        got = set(r["questions"])
        gained = ", ".join(f"Q{q}" for q in sorted(got - base, key=int)) or "—"
        lost = ", ".join(f"Q{q}" for q in sorted(base - got, key=int)) or "—"
        lines.append(f"| {r['variant']} | {r['sources']}/{r['n_sources']} | {len(got)}/{r['n_questions']} | {gained} | "
                     f"{lost} | {r['max_tokens']} ({r['max_tokens'] / BASE_NUM_CTX:.0%}) |")
    return "\n".join(lines)


def main() -> None:
    from eval.run import load_rows
    results, fit = simulate(load_rows(), load_chunks())
    print(table(results))
    print(f"\nprompt tokens ≈ {fit['a']:.0f} + {fit['b']:.3f} · bge-m3 tokens "
          f"(fitted on the baseline run, worst error {fit['max_error']:.1%})")
    for r in results:
        print(f"{r['variant']}: {', '.join('Q' + q for q in r['questions'])}")


if __name__ == "__main__":
    main()
