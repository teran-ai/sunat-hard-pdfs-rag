"""Generate the chunk enrichment (docs/exp-enrichment.md) with its cache, report it and write the review sample.

    .venv/Scripts/python -m scripts.enrich --limit 10      # timing test on 10 chunks (fixed seed)
    HF_HUB_OFFLINE=1 .venv/Scripts/python -m scripts.enrich --sample   # all 297 + report + review xlsx

The report carries counts and timings, never chunk text. The review xlsx lives in data/ (not versioned).
"""
import argparse
from pathlib import Path
import random
import statistics
import time

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

from src import answer as answer_mod
from src import enrich as E
from src.config import DATA_DIR, utf8_console
from src.index import load_chunks
from src.tokens import count_tokens

SEED = 20261217
SAMPLE_PATH = DATA_DIR / "processed" / "chunks" / "revision-enrichment.xlsx"
NORMS = {"dl1269", "ds403", "rs386"}
RERANK_LIMIT = 512


def sample(chunks: list[dict], seed: int = SEED) -> list[tuple[str, dict]]:
    """20 chunks for the manual review: 5 tables, 5 of the Cartilla (#7), 5 of the norms and 5 at random, with no
    chunk twice."""
    rng, chosen, out = random.Random(seed), set(), []
    groups = [("tabla", lambda c: c["kind"] == "table"), ("cartilla", lambda c: c["doc_id"] == "cartilla-2025"),
              ("norma", lambda c: c["doc_id"] in NORMS), ("al azar", lambda c: True)]
    for name, keep in groups:
        pool = [c for c in chunks if keep(c) and c["chunk_id"] not in chosen]
        for c in rng.sample(pool, 5):
            chosen.add(c["chunk_id"])
            out.append((name, c))
    return out


def write_sample(rows: list[tuple[str, dict]], records: dict[str, dict], path: Path = SAMPLE_PATH) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "muestra"
    head = ["grupo", "chunk_id", "kind", "ruta", "texto", "preguntas", "claves", "descartados", "Veredicto", "Nota"]
    ws.append(head)
    for name, c in rows:
        r = records[c["chunk_id"]]
        ws.append([name, c["chunk_id"], c["kind"], c["route"], c["text"].partition("\n")[2],
                   "\n".join(r["questions"]), " | ".join(r["keywords"]), "\n".join(r["dropped"]), None, None])
    widths = [9, 18, 7, 40, 80, 50, 40, 25, 10, 40]
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = w
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    for cell in ws[1]:
        cell.font = Font(bold=True)
    dv = DataValidation(type="list", formula1='"✅,⚠️,❌"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"I2:I{len(rows) + 1}")
    ws.freeze_panes = "A2"
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def similarity_alert(records: list[dict], top: int = 5) -> list[tuple[float, str, str]]:
    """The highest cosine similarities (bge-m3) between generated questions and dev-set questions: an alert of leakage,
    not a filter. Returns (score, dev id, chunk id); no text."""
    from eval.run import load_rows
    from src import search as search_mod
    dev = [(str(r["id"]), r["question"]) for r in load_rows()]
    gen = [(r["chunk_id"], q) for r in records for q in r["questions"]]
    model = search_mod._embedder()
    a = model.encode([q for _, q in dev], normalize_embeddings=True)
    b = model.encode([q for _, q in gen], normalize_embeddings=True)
    sims = a @ b.T
    best = []
    for i, (did, _) in enumerate(dev):
        j = int(sims[i].argmax())
        best.append((float(sims[i, j]), did, gen[j][0]))
    return sorted(best, reverse=True)[:top]


def main() -> None:
    utf8_console()
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--limit", type=int, help="only N chunks drawn with a fixed seed (timing test)")
    p.add_argument("--sample", action="store_true", help="write the 20-chunk review xlsx")
    p.add_argument("--no-similarity", action="store_true", help="skip the leakage alert (needs bge-m3)")
    args = p.parse_args()

    chunks = load_chunks()
    todo = random.Random(SEED).sample(chunks, args.limit) if args.limit else chunks
    seconds, t_last = [], [time.perf_counter()]

    def on_done(record: dict, cached: bool) -> None:
        now = time.perf_counter()
        if not cached:
            seconds.append(now - t_last[0])
        t_last[0] = now
        n = len(seconds)
        if not cached and (n <= 3 or n % 25 == 0):
            print(f"  {n} generated · last {seconds[-1]:.1f}s · median {statistics.median(seconds):.1f}s", flush=True)

    call = lambda prompt: answer_mod.call_llm(prompt)[0]
    records = E.enrich(todo, call, on_done=on_done) if not args.limit else _enrich_subset(todo, call, on_done)

    by_id = {r["chunk_id"]: r for r in records}
    print(f"\n{len(records)} chunks · generated {len(seconds)} · from cache {len(records) - len(seconds)}")
    if seconds:
        med = statistics.median(seconds)
        print(f"time: total {sum(seconds):.0f}s · median {med:.1f}s · max {max(seconds):.1f}s · "
              f"projection for {len(chunks)}: {med * len(chunks) / 60:.0f} min")
    dropped = sum(len(r["dropped"]) for r in records)
    short_q = sum(len(r["questions"]) < E.N_QUESTIONS for r in records)
    no_kw = sum(not r["keywords"] for r in records)
    print(f"items dropped (figure not in the chunk): {dropped} in {sum(bool(r['dropped']) for r in records)} chunks · "
          f"chunks with < {E.N_QUESTIONS} questions: {short_q} · with no keywords: {no_kw}")
    chosen = [c for c in todo if c["chunk_id"] in by_id]
    before = sum(count_tokens(c["text"]) > RERANK_LIMIT for c in chosen)
    after = sum(count_tokens(E.indexed_text(c, by_id[c["chunk_id"]])) > RERANK_LIMIT for c in chosen)
    added = [count_tokens(E.indexed_text(c, by_id[c["chunk_id"]])) - count_tokens(c["text"]) for c in chosen]
    print(f"chunks over {RERANK_LIMIT} tokens: {before} → {after} · tokens added: median "
          f"{statistics.median(added):.0f}, max {max(added)}")
    if not args.limit and not args.no_similarity:
        print("leakage alert, highest similarity of a generated question to a dev-set question (bge-m3):")
        for score, did, cid in similarity_alert(records):
            print(f"  {score:.3f}  Q{did} ~ {cid}")
    if args.sample:
        if args.limit:
            raise SystemExit("--sample needs all the chunks (no --limit)")
        write_sample(sample(chunks), by_id)
        print(f"review sample (20 chunks) → {SAMPLE_PATH}")


def _enrich_subset(todo: list[dict], call, on_done) -> list[dict]:
    """A timing test on some chunks: records go to the same cache, which keeps the other chunks it already had."""
    full = load_chunks()
    keep = {c["chunk_id"] for c in todo} | set(E.load_cache())
    out = E.enrich([c for c in full if c["chunk_id"] in keep], call, on_done=on_done)
    wanted = {c["chunk_id"] for c in todo}
    return [r for r in out if r["chunk_id"] in wanted]


if __name__ == "__main__":
    main()
