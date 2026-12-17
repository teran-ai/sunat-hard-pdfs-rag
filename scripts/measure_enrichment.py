"""Rank of every expected source with the default index and with the enriched one, against the criterion fixed in
docs/exp-enrichment.md before measuring. No LLM; the calc phases do not take part (the search is called directly).

    HF_HUB_OFFLINE=1 .venv/Scripts/python -m scripts.measure_enrichment [--watch dl1269-0005 rs386-0007]

Prints markdown with ids, ranks and counts, never document text.
"""
import argparse
from collections import Counter

from eval.compare import split_refs
from scripts.diagnose_retrieval import EXTRA, TOP, _cell, _short, diagnose_source
from src import enrich as E
from src import search as search_mod
from src.config import (EXTRA_CAP, MAX_PER_DOC, RERANK_CANDIDATES, RERANKER_MAX_LENGTH, ROOT, TOP_K,
                        utf8_console)
from src.index import load_chunks
from src.tokens import count_tokens

REFERENCE = ROOT / "eval" / "results" / "2026-12-17_0925_calc-phase2a.xlsx"   # verdicts: which questions are ✅ today
TARGETS = ("2", "4", "8", "16")
MIN_TARGETS = 2
REPEATED = 3                # a generated question is "repeated" when this many chunks have it


def measure(rows: list[dict], chunks: list[dict], tokens: dict[str, int], enriched: bool) -> tuple[list[dict], dict]:
    """(one record per expected source, {question id: {"top", "extra"}}) with one of the two indexes."""
    search_mod.use_index(enriched)
    ids = lambda hits: [h["chunk_id"] for h in hits]
    sources, contexts = [], {}
    for row in rows:
        dense = ids(search_mod._ranked(row["question"], RERANK_CANDIDATES, rerank=False))
        reranked = search_mod._ranked(row["question"], RERANK_CANDIDATES, rerank=True)
        given = ids(search_mod.select(reranked, TOP_K, MAX_PER_DOC, EXTRA_CAP))
        top, extra = given[:TOP_K], given[TOP_K:]
        contexts[str(row["id"])] = {"top": top, "extra": extra}
        for ref in split_refs([row["expected_sources"]]):
            sources.append({"id": str(row["id"]),
                            **diagnose_source(ref, chunks, dense, ids(reranked), top, extra, tokens)})
    return sources, contexts


def in_context(record: dict) -> bool:
    return record["stage"] in (TOP, EXTRA)


def criterion(before: list[dict], after: list[dict], verdicts: dict[str, str]) -> dict:
    """The criterion of docs/exp-enrichment.md, step 5. before and after hold the same sources in the same order."""
    def per_question(records):
        out = {}
        for r in records:
            out[r["id"]] = out.get(r["id"], 0) + in_context(r)
        return out
    b, a = per_question(before), per_question(after)
    enters = [q for q in TARGETS if any(not in_context(x) and in_context(y) for x, y in zip(before, after)
                                        if x["id"] == q)]
    veto_a = [q for q in b if verdicts.get(q) == "✅" and b[q] and not a[q]]
    lost = [(x["id"], x["source"]) for x, y in zip(before, after) if in_context(x) and not in_context(y)]
    total = (sum(b.values()), sum(a.values()))
    return {"targets_before": [q for q in TARGETS if b.get(q)], "targets_after": [q for q in TARGETS if a.get(q)],
            "enters": enters, "success": len(enters) >= MIN_TARGETS, "veto_a": veto_a, "total": total,
            "veto_b": total[1] < total[0], "lost": lost,
            "adopt": len(enters) >= MIN_TARGETS and not veto_a and total[1] >= total[0]}


def repeated_questions(records: list[dict], at_least: int = REPEATED) -> dict[str, int]:
    """chunk id → how many of its questions are repeated word for word in at_least chunks or more."""
    n = Counter(q.lower() for r in records for q in {q.lower() for q in r["questions"]})
    out = {r["chunk_id"]: sum(n[q.lower()] >= at_least for q in r["questions"]) for r in records}
    return {cid: k for cid, k in out.items() if k}


def entries(contexts: dict, chunk_id: str) -> tuple[list[str], list[str]]:
    """(questions with the chunk in the top-k, questions with it as an extra)."""
    return ([q for q, c in contexts.items() if chunk_id in c["top"]],
            [q for q, c in contexts.items() if chunk_id in c["extra"]])


def sources_table(before: list[dict], after: list[dict], verdicts: dict[str, str]) -> str:
    lines = ["| Q | hoy | fuente esperada | denso | rerank | contexto | cambio |", "|---|---|---|---|---|---|---|"]
    for b, a in zip(before, after):
        change = "**entra**" if in_context(a) and not in_context(b) else "**sale**" if in_context(b) and \
            not in_context(a) else ""
        lines.append(f"| Q{b['id']} | {verdicts.get(b['id'], '')} | {b['source']} | {_cell(b['dense_rank'])} → "
                     f"{_cell(a['dense_rank'])} | {_cell(b['rerank_rank'])} → {_cell(a['rerank_rank'])} | "
                     f"{_short(b['stage'])} → {_short(a['stage'])} | {change} |")
    return "\n".join(lines)


def chunk_table(chunk_ids: list[str], before: dict, after: dict, note) -> str:
    show = lambda e: f"{len(e[0])}" + (f" +{len(e[1])} extra" if e[1] else "") + \
        (f" ({', '.join('Q' + q for q in e[0] + e[1])})" if e[0] or e[1] else "")
    lines = ["| fragmento | dato | top-10 antes | top-10 después |", "|---|---|---|---|"]
    for cid in chunk_ids:
        lines.append(f"| `{cid}` | {note(cid)} | {show(entries(before, cid))} | {show(entries(after, cid))} |")
    return "\n".join(lines)


def main() -> None:
    from eval.run import load_base, load_rows
    utf8_console()
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--watch", nargs="*", default=[], help="chunk ids to follow")
    args = p.parse_args()

    rows, chunks, records = load_rows(), load_chunks(), E.load_cache()
    verdicts = {str(k): v["verdict"] for k, v in load_base(REFERENCE).items()}
    tok_before = {c["chunk_id"]: count_tokens(c["text"]) for c in chunks}
    tok_after = {c["chunk_id"]: count_tokens(E.indexed_text(c, records[c["chunk_id"]])) for c in chunks}
    search_mod.use_index(False)
    search_mod.warmup()
    before, ctx_before = measure(rows, chunks, tok_before, enriched=False)
    after, ctx_after = measure(rows, chunks, tok_after, enriched=True)
    search_mod.use_index(False)

    print(sources_table(before, after, verdicts))
    print("\ncriterion:", criterion(before, after, verdicts))
    same = sum(ctx_before[q] == ctx_after[q] for q in ctx_before)
    print(f"questions with the same context: {same} of {len(ctx_before)}")

    used = lambda cid: any(entries(ctx_before, cid)) or any(entries(ctx_after, cid))
    over = [c for c in tok_before if tok_before[c] <= RERANKER_MAX_LENGTH < tok_after[c]]
    expected = {r["chunk"] for r in before + after}
    print(f"\nchunks over {RERANKER_MAX_LENGTH} tokens because of the enrichment: {len(over)} · expected sources among "
          f"them: {sorted(set(over) & expected) or 'none'} · never in a top-10: {sum(not used(c) for c in over)}")
    print(chunk_table([c for c in over if used(c)], ctx_before, ctx_after,
                      lambda c: f"{tok_before[c]} → {tok_after[c]} tokens"))
    rep = repeated_questions(list(records.values()))
    slots = lambda ctx: sum(cid in rep for c in ctx.values() for cid in c["top"])
    print(f"\nchunks with a question repeated in {REPEATED} or more: {len(rep)} · top-10 places they take: "
          f"{slots(ctx_before)} → {slots(ctx_after)} of {sum(len(c['top']) for c in ctx_after.values())} · "
          f"never in a top-10: {sum(not used(c) for c in rep)}")
    print(chunk_table([c for c in rep if used(c)], ctx_before, ctx_after, lambda c: f"{rep[c]} of 3 repeated"))
    if args.watch:
        print("\nwatched")
        print(chunk_table(args.watch, ctx_before, ctx_after, lambda c: f"{rep.get(c, 0)} of 3 repeated"))


if __name__ == "__main__":
    main()
