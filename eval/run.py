"""Run the frozen questions of eval/dev-set.xlsx through the RAG once and write the grading workbook.

    HF_HUB_OFFLINE=1 python -m eval.run --label baseline
    HF_HUB_OFFLINE=1 python -m eval.run --label baseline --ids 1,4     # a few rows (smoke test)
    HF_HUB_OFFLINE=1 python -m eval.run --label exp-top10 --top-k 10 --num-ctx 12288 \
        --base eval/results/2026-12-15_baseline.xlsx                     # one change against a graded run
                                                                         # (--compare is an alias of --base)

Reused from peru-university-regulations-rag (eval/run.py), reduced to one run per question: no repeats, no comparison
with a previous run. Writes eval/runs/<date>_<label>.jsonl (everything, not versioned) and
eval/results/<date>_<HHMM>_<label>.xlsx (versioned: the evidence of the manual grade). Sheet "results": one row per question
with the answer, the retrieved chunks (citation · route · kind · score · cited), the expected answer and the automatic
checks as a help; "Veredicto" (✅/⚠️/❌) and "Nota" are filled in by hand. Sheet "summary": the exact configuration and
the checks by type. No verdict is computed. With --base (a graded workbook), a column "cambió vs base" says whether the
full answer differs from the base one; where it does not, the base verdict and note are copied, so only the changed
rows need grading. At the end, the console shows the checks by question type and in total.

The run stops when a prompt reaches NUM_CTX_STOP of the LLM context (num_ctx), before the context is ever truncated.
"""

import argparse
from dataclasses import asdict
from datetime import datetime
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import time
import urllib.request

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from eval.compare import check
from src import answer as answer_mod
from src import calc as calc_mod
from src import config as cfg
from src.index import load_chunks

DEV_SET = cfg.ROOT / "eval" / "dev-set.xlsx"
DEMO_SET = cfg.ROOT / "eval" / "demo-set.xlsx"
RUNS_DIR = cfg.ROOT / "eval" / "runs"
RESULTS_DIR = cfg.ROOT / "eval" / "results"                  # versioned: only for the dev set
DEMO_RESULTS_DIR = cfg.ROOT / "eval" / "demo-results"        # versioned: only for the demo set, which is published
PRIVATE_RESULTS_DIR = cfg.ROOT / "eval" / "blind-results"    # in .gitignore: any other set, such as the blind one
FROZEN = "CONGELADO"
VERDICTS = "✅,⚠️,❌"
NUM_CTX_STOP = 0.9          # stop the run when a prompt uses this share of num_ctx
PACKAGES = ("torch", "sentence-transformers", "transformers", "chromadb", "tokenizers")


class ContextTooLong(RuntimeError):
    pass


def load_rows(path=DEV_SET) -> list[dict]:
    """The frozen rows, every cell as text ("" for an empty one)."""
    ws = load_workbook(path, read_only=True).active
    rows = ws.iter_rows(values_only=True)
    head = next(rows)
    out = [{h: "" if v is None else str(v) for h, v in zip(head, r)} for r in rows]
    return [r for r in out if r["verified"] == FROZEN]


def is_dev_set(path: Path) -> bool:
    return path.resolve() == DEV_SET.resolve()


def results_dir(questions: Path) -> Path:
    """Where the workbook of a run goes. It holds the questions and the expected answers, so only those of the dev set
    and the demo set are versioned. Decided by the file and not by an option, so no flag can publish the blind set."""
    if is_dev_set(questions):
        return RESULTS_DIR
    return DEMO_RESULTS_DIR if questions.resolve() == DEMO_SET.resolve() else PRIVATE_RESULTS_DIR


def git_commit() -> str:
    out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=cfg.ROOT, capture_output=True, text=True)
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=cfg.ROOT,
                           capture_output=True, text=True).stdout.strip()
    return out.stdout.strip() + ("+dirty" if dirty else "")


def chunking_meta() -> str:
    """The chunking parameters of src/config.py, as one line."""
    return (f"max {cfg.CHUNK_MAX_TOKENS} tokens, overlap {cfg.CHUNK_OVERLAP_TOKENS}, tiny < {cfg.CHUNK_TINY_TOKENS} "
            f"joins a neighbour, guide sections < {cfg.CHUNK_MIN_TOKENS} merged, table context max "
            f"{cfg.TABLE_CONTEXT_MAX_TOKENS} tokens (tokenizer {cfg.EMBEDDING_MODEL} @ {cfg.TOKENIZER_REVISION[:10]})")


def _get_json(path: str) -> dict:
    with urllib.request.urlopen(cfg.OLLAMA_URL + path, timeout=5) as resp:
        return json.loads(resp.read())


def ollama_meta(get=_get_json, model: str = cfg.LLM_MODEL) -> str:
    """Ollama's version and the model's digest: the same weights can answer otherwise under another Ollama
    (0.40.22 → 0.40.23 on 2026-12-17, docs/bitacora.md)."""
    try:
        version = get("/api/version")["version"]
        digest = next((m["digest"] for m in get("/api/tags")["models"] if m.get("name") == model), None)
    except (OSError, KeyError, ValueError) as e:
        return f"unavailable ({type(e).__name__})"
    return f"Ollama {version}, {model} digest {digest[:12] if digest else 'not found'}"


def run_stem(label: str, now: datetime) -> str:
    """File name of a run without extension: <date>_<HHMM>_<label>, so two runs of one day never overwrite."""
    return f"{now:%Y-%m-%d_%H%M}_{label}"


def config_meta(label: str, k: int = cfg.TOP_K, num_ctx: int = cfg.LLM_NUM_CTX, ranking: str = cfg.RANKING,
                now: datetime | None = None, rewrite: bool = cfg.QUERY_REWRITE,
                original_weight: float = cfg.REWRITE_ORIGINAL_WEIGHT, prompt_path=cfg.PROMPT_TEMPLATE,
                dense: str = cfg.DENSE_SEARCH) -> dict:
    """The exact configuration of a run, for the summary sheet and the log."""
    now = now or datetime.now()
    prompt = prompt_path.read_bytes()
    return {
        "date": now.date().isoformat(), "time": f"{now:%H:%M}", "label": label, "commit": git_commit(),
        "embedding_model": f"{cfg.EMBEDDING_MODEL} @ {cfg.EMBEDDING_REVISION[:10]}",
        "reranker": f"{cfg.RERANKER_MODEL} @ {cfg.RERANKER_REVISION[:10]}, max_length {cfg.RERANKER_MAX_LENGTH}",
        "retrieval": f"{cfg.RERANK_CANDIDATES} candidates → rerank → top-{k}, max {cfg.MAX_PER_DOC} per doc, "
                     f"+ up to {cfg.MAX_EXTRA_CHUNKS} extra with a cap of {cfg.EXTRA_CAP}",
        "dense_search": "exact cosine over the stored embeddings" if dense == "exact" else "Chroma HNSW (approximate)",
        "ranking": "reranker order" if ranking == "rerank" else f"RRF of dense and reranker ranks (k={cfg.RRF_K})",
        "multi_query": (f"on: {cfg.REWRITE_VARIANTS} variants ({cfg.REWRITE_PROMPT.relative_to(cfg.ROOT).as_posix()} "
                        f"sha256 {hashlib.sha256(cfg.REWRITE_PROMPT.read_bytes()).hexdigest()[:12]}), RRF k={cfg.RRF_K}, "
                        f"original question weight {original_weight:g}") if rewrite else "off",
        "llm": f"{cfg.LLM_MODEL} (Ollama), temperature {cfg.LLM_TEMPERATURE}, seed {cfg.LLM_SEED}, "
               f"num_ctx {num_ctx}, think {cfg.LLM_THINK}",
        "ollama": ollama_meta(),
        "prompt": f"{prompt_path.resolve().relative_to(cfg.ROOT).as_posix()} sha256 "
                  f"{hashlib.sha256(prompt).hexdigest()[:12]}",
        "chunking": chunking_meta(),
        "chunks": f"{cfg.CHUNKS_PATH.relative_to(cfg.ROOT).as_posix()} sha256 "
                  f"{hashlib.sha256(cfg.CHUNKS_PATH.read_bytes()).hexdigest()[:12]}",
        "packages": ", ".join(f"{p} {importlib.metadata.version(p)}" for p in PACKAGES),
    }


def _checks(c) -> dict:
    return asdict(c) | {"retrieval_recall": c.retrieval_recall, "citation_recall": c.citation_recall,
                        "coverage_ok": c.coverage_ok, "failed": c.failed()}


def ask(row: dict, chunks: list[dict], k: int = cfg.TOP_K, ranking: str = cfg.RANKING,
        num_ctx: int = cfg.LLM_NUM_CTX, rewrite: bool = cfg.QUERY_REWRITE,
        original_weight: float = cfg.REWRITE_ORIGINAL_WEIGHT, prompt_path=cfg.PROMPT_TEMPLATE,
        dense: str = cfg.DENSE_SEARCH) -> dict:
    a = answer_mod.answer(row["question"], k=k, ranking=ranking, num_ctx=num_ctx, rewrite_query=rewrite,
                          original_weight=original_weight, template_path=prompt_path, dense=dense)
    if a.prompt_tokens >= NUM_CTX_STOP * num_ctx:
        raise ContextTooLong(f"row {row['id']}: the prompt used {a.prompt_tokens} of num_ctx {num_ctx} tokens")
    cited = [c for c in a.retrieved if c["cited"]]
    c = check(row, a.text, a.raw, a.retrieved, cited, a.coverage, chunks)
    return {
        "text": a.text, "raw": a.raw, "coverage": a.coverage,
        "retrieved": [{"label": x["label"], "chunk_id": x["chunk_id"], "score": round(float(x["score"]), 4),
                       "citation": x["citation"], "route": x["route"], "kind": x["kind"], "cited": x["cited"]}
                      for x in a.retrieved],
        "checks": _checks(c),
        "t_search": round(a.t_search, 2), "t_generate": round(a.t_generate, 2), "prompt_tokens": a.prompt_tokens,
        "variants": a.variants, "t_rewrite": round(a.t_rewrite, 2), "prompt_sha256": a.prompt_sha256,
        "calc": a.calc, "calc_total": a.calc_total, "pinned": a.pinned,
        "calc_total_in_answer": calc_mod.total_in(a.text, a.calc_total) if a.calc_total else None,
    }


def run(rows: list[dict], k: int = cfg.TOP_K, ranking: str = cfg.RANKING, num_ctx: int = cfg.LLM_NUM_CTX,
        rewrite: bool = cfg.QUERY_REWRITE, original_weight: float = cfg.REWRITE_ORIGINAL_WEIGHT,
        prompt_path=cfg.PROMPT_TEMPLATE, dense: str = cfg.DENSE_SEARCH) -> list[dict]:
    chunks = load_chunks()
    answer_mod.warmup(num_ctx=num_ctx)
    records = []
    for row in rows:
        r = ask(row, chunks, k, ranking, num_ctx, rewrite, original_weight, prompt_path, dense)
        records.append({"id": row["id"], "type": row["type"], "question": row["question"], "row": row, **r})
        f = r["checks"]["failed"]
        print(f"#{row['id']:>2} {row['type']:<24} {r['t_search'] + r['t_generate']:5.1f}s  {r['prompt_tokens']:>5} tok  "
              f"{'ok' if not f else 'FAILED ' + ', '.join(f)}", flush=True)
    return records


# ---------------------------------------------------------------- comparison with a graded base run

def load_base(path) -> dict[str, dict]:
    """id → full answer, verdict and note of a graded workbook (sheet results)."""
    ws = load_workbook(path, read_only=True)["results"]
    rows = ws.iter_rows(values_only=True)
    head = next(rows)
    col = {h: i for i, h in enumerate(head)}
    return {str(r[col["id"]]): {"text": r[col["answer (full)"]], "verdict": r[col["Veredicto"]], "note": r[col["Nota"]]}
            for r in rows}


def mark_changes(records: list[dict], base: dict[str, dict]) -> None:
    """changed = the full answer differs from the base one; an unchanged row takes the base verdict and note."""
    for r in records:
        b = base[r["id"]]
        r["changed"] = r["text"] != b["text"]
        if not r["changed"]:
            r["verdict"], r["note"] = b["verdict"], b["note"]


# ---------------------------------------------------------------- workbook

def _pct(x: float | None) -> str | float:
    return "—" if x is None else round(x, 3)


def _joined(items: list[str]) -> str:
    return " | ".join(items)


def _route_tail(route: str) -> str:
    """The route without the document name, which the citation already gives."""
    return route.split(" > ", 1)[1] if " > " in route else ""


def retrieved_lines(r: dict) -> str:
    return "\n".join(f"[{x['label']}] {x['citation']} · {_route_tail(x['route']) or '—'} · {x['kind']} · "
                     f"{x['score']:.3f}{' · citado' if x['cited'] else ''}" for x in r["retrieved"])


RESULT_COLUMNS = [  # (header, width, value)
    ("id", 5, lambda r: int(r["id"])),
    ("type", 14, lambda r: r["type"]),
    ("question", 40, lambda r: r["question"]),
    ("answer (full)", 70, lambda r: r["text"]),
    ("answer (LLM only)", 50, lambda r: r["raw"]),
    ("retrieved (citation · route · kind · score · cited)", 70, retrieved_lines),
    ("query variants", 45, lambda r: "\n".join(r.get("variants") or []) or "—"),
    ("expected_answer", 45, lambda r: r["row"]["expected_answer"]),
    ("expected_sources", 28, lambda r: r["row"]["expected_sources"]),
    ("evidence", 50, lambda r: r["row"]["evidence"]),
    ("checks_failed", 22, lambda r: _joined(r["checks"]["failed"])),
    ("must_say", 22, lambda r: r["row"]["must_say"]),
    ("must_say missing (full)", 18, lambda r: _joined(r["checks"]["must_say_missing_full"])),
    ("must_say missing (LLM)", 18, lambda r: _joined(r["checks"]["must_say_missing_raw"])),
    ("must_not_say", 16, lambda r: r["row"]["must_not_say"]),
    ("must_not_say found (full)", 16, lambda r: _joined(r["checks"]["must_not_say_found_full"])),
    ("must_not_say found (LLM)", 16, lambda r: _joined(r["checks"]["must_not_say_found_raw"])),
    ("retrieval_recall", 10, lambda r: _pct(r["checks"]["retrieval_recall"])),
    ("not retrieved", 22, lambda r: _joined(r["checks"]["sources_not_retrieved"])),
    ("citation_recall", 10, lambda r: _pct(r["checks"]["citation_recall"])),
    ("not cited", 22, lambda r: _joined(r["checks"]["sources_not_cited"])),
    ("coverage", 9, lambda r: r["coverage"]),
    ("coverage expected", 9, lambda r: r["checks"]["coverage_expected"]),
    ("t_search (s)", 8, lambda r: r["t_search"]),
    ("t_generate (s)", 8, lambda r: r["t_generate"]),
    ("prompt_tokens", 8, lambda r: r["prompt_tokens"]),
    ("calc (total in the answer)", 12, lambda r: None if not r.get("calc_total") else
     f"{r['calc_total']} · {'sí' if r['calc_total_in_answer'] else 'no'}"),
    ("cambió vs base", 9, lambda r: None if "changed" not in r else "sí" if r["changed"] else "no"),
    ("Veredicto", 10, lambda r: r.get("verdict")),
    ("Nota", 40, lambda r: r.get("note")),
]
CITATION_ERROR = "Error de cita"     # graded apart from the verdict, in the runs of a set other than the dev set
MANUAL = ("Veredicto", "Nota", CITATION_ERROR)

HEAD = Font(bold=True)
HEAD_FILL = PatternFill("solid", fgColor="DDE4EE")
MANUAL_FILL = PatternFill("solid", fgColor="FFF5CC")
WRAP = Alignment(wrap_text=True, vertical="top")


def _mean(xs: list) -> float | None:
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def summary_rows(records: list[dict]) -> list[list]:
    """Per type, then all: questions, rows with a failed check, mean retrieval and citation recall, coverage as
    expected."""
    out = [["type", "n", "checks failed", "retrieval_recall", "citation_recall", "coverage ok"]]
    groups = sorted({r["type"] for r in records})
    for name, rs in [*[(t, [r for r in records if r["type"] == t]) for t in groups], ("total", records)]:
        out.append([name, len(rs), sum(bool(r["checks"]["failed"]) for r in rs),
                    _pct(_mean([r["checks"]["retrieval_recall"] for r in rs])),
                    _pct(_mean([r["checks"]["citation_recall"] for r in rs])),
                    sum(r["checks"]["coverage_ok"] for r in rs)])
    return out


def console_summary(records: list[dict]) -> str:
    """summary_rows as an aligned text table, for the end of a run."""
    rows = [[str(x) for x in r] for r in summary_rows(records)]
    widths = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
    return "\n".join("  ".join(x.ljust(w) if i == 0 else x.rjust(w) for i, (x, w) in enumerate(zip(r, widths)))
                     for r in rows)


def grade_table(records: list[dict], type_col: str, verdict_col: str, citation_col: str) -> list[list]:
    """The counts to publish, by type and in total, as formulas over the manual columns of the sheet results."""
    last = len(records) + 1

    def rng(col: str) -> str:
        return f"results!{col}2:{col}{last}"

    out = [["Para publicar", "n", *VERDICTS.split(","), CITATION_ERROR, "sin calificar"]]
    types = sorted({r["type"] for r in records})
    for name in [*types, "total"]:
        only = f'{rng(type_col)},"{name}",' if name != "total" else ""
        n = sum(r["type"] == name for r in records) if only else len(records)
        out.append([name, n, *[f'=COUNTIFS({only}{rng(verdict_col)},"{v}")' for v in VERDICTS.split(",")],
                    f'=COUNTIFS({only}{rng(citation_col)},"sí")', f'=COUNTIFS({only}{rng(verdict_col)},"")'])
    return out


def write_xlsx(path, records: list[dict], meta: dict, citation_errors: bool = False) -> None:
    """citation_errors: add the manual column "Error de cita" and the table of counts to publish."""
    columns = [c for c in RESULT_COLUMNS if c[0] != "cambió vs base" or any("changed" in r for r in records)]
    name = meta.get("base_name", "base")
    columns = [(f"cambió vs {name}" if h == "cambió vs base" else h, w, f) for h, w, f in columns]
    if citation_errors:
        columns.append((CITATION_ERROR, 10, lambda r: None))
    wb = Workbook()
    ws = wb.active
    ws.title = "results"
    ws.append([h for h, _, _ in columns])
    for r in records:
        ws.append([f(r) for _, _, f in columns])
    for i, (h, width, _) in enumerate(columns, start=1):
        col = get_column_letter(i)
        ws.column_dimensions[col].width = width
        ws[f"{col}1"].font, ws[f"{col}1"].fill = HEAD, (MANUAL_FILL if h in MANUAL else HEAD_FILL)
        for cell in ws[col][1:]:
            cell.alignment = WRAP
            if h in MANUAL:
                cell.fill = MANUAL_FILL
    ws.freeze_panes = "D2"
    ws.auto_filter.ref = ws.dimensions
    verdict_col = get_column_letter([h for h, _, _ in columns].index("Veredicto") + 1)
    dv = DataValidation(type="list", formula1=f'"{VERDICTS}"', allow_blank=True)
    dv.add(f"{verdict_col}2:{verdict_col}{len(records) + 1}")
    ws.add_data_validation(dv)
    if citation_errors:
        citation_col = get_column_letter(len(columns))
        yes_no = DataValidation(type="list", formula1='"sí,no"', allow_blank=True)
        yes_no.add(f"{citation_col}2:{citation_col}{len(records) + 1}")
        ws.add_data_validation(yes_no)

    sm = wb.create_sheet("summary")
    for k, v in meta.items():
        sm.append([k, v])
    sm.append([])
    first = sm.max_row + 1
    for row in summary_rows(records):
        sm.append(row)
    for cell in sm[first]:
        cell.font, cell.fill = HEAD, HEAD_FILL
    sm.append([])
    sm.append(["Veredicto (from sheet results)", "count"])
    for cell in sm[sm.max_row]:
        cell.font, cell.fill = HEAD, MANUAL_FILL
    rng = f"results!{verdict_col}2:{verdict_col}{len(records) + 1}"
    for v in VERDICTS.split(","):
        sm.append([v, f'=COUNTIF({rng},"{v}")'])
    sm.append(["not graded", f"=COUNTBLANK({rng})"])
    if citation_errors:
        sm.append([])
        first = sm.max_row + 1
        for row in grade_table(records, "B", verdict_col, citation_col):
            sm.append(row)
        for cell in sm[first]:
            cell.font, cell.fill = HEAD, MANUAL_FILL
    sm.column_dimensions["A"].width = 30
    sm.column_dimensions["B"].width = 100
    for col in "CDEF":
        sm.column_dimensions[col].width = 16
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--label", required=True)
    p.add_argument("--questions", type=Path, default=DEV_SET,
                   help="workbook of questions (default: the dev set); the results of eval/demo-set.xlsx go to "
                        "eval/demo-results/ and those of any other to eval/blind-results/, which git ignores")
    p.add_argument("--ids", help="comma-separated row ids, e.g. 1,4 (default: every frozen row)")
    p.add_argument("--top-k", type=int, default=cfg.TOP_K)
    p.add_argument("--num-ctx", type=int, default=cfg.LLM_NUM_CTX)
    p.add_argument("--ranking", choices=cfg.RANKINGS, default=cfg.RANKING)
    p.add_argument("--dense", choices=cfg.DENSE_SEARCHES, default=cfg.DENSE_SEARCH,
                   help="dense candidates from Chroma's HNSW or an exact cosine search, for this run")
    p.add_argument("--rewrite", action="store_true", help="multi-query on for this run (default: config QUERY_REWRITE)")
    p.add_argument("--original-weight", type=float, default=cfg.REWRITE_ORIGINAL_WEIGHT,
                   help="weight of the original question in the multi-query fusion, for this run")
    p.add_argument("--prompt", type=Path, default=cfg.PROMPT_TEMPLATE,
                   help="answer prompt template for this run (default: config PROMPT_TEMPLATE)")
    p.add_argument("--base", "--compare", dest="base", help="graded workbook to compare with: marks changed answers, copies the other verdicts")
    p.add_argument("--base-name", default="base", help='name of the base run in the column "cambió vs <name>"')
    return p


def main() -> None:
    cfg.utf8_console()
    args = parser().parse_args()
    questions = args.questions if args.questions.is_absolute() else cfg.ROOT / args.questions
    rows = load_rows(questions)
    if not rows:
        raise SystemExit(f"{questions.name}: no row with verified = {FROZEN}")
    if args.ids:
        wanted = {x.strip() for x in args.ids.split(",")}
        rows = [r for r in rows if r["id"] in wanted]
    now = datetime.now()
    rewrite = args.rewrite or cfg.QUERY_REWRITE
    prompt_path = args.prompt if args.prompt.is_absolute() else cfg.ROOT / args.prompt
    meta = config_meta(args.label, args.top_k, args.num_ctx, args.ranking, now, rewrite, args.original_weight,
                       prompt_path, args.dense)
    meta["question_set"] = f"{questions.name} sha256 {hashlib.sha256(questions.read_bytes()).hexdigest()[:12]}"
    t0 = time.perf_counter()
    records = run(rows, args.top_k, args.ranking, args.num_ctx, rewrite, args.original_weight, prompt_path,
                  args.dense)
    meta["questions"] = len(records)
    meta["run_time_s"] = round(time.perf_counter() - t0, 1)
    meta["max_prompt_tokens"] = max(r["prompt_tokens"] for r in records)
    if args.base:
        mark_changes(records, load_base(args.base))
        meta["base"] = args.base
        meta["base_name"] = args.base_name
        meta["changed_vs_base"] = sum(r["changed"] for r in records)
    stem = run_stem(args.label, now)
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    with open(RUNS_DIR / f"{stem}.jsonl", "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"meta": meta}, ensure_ascii=False) + "\n")
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    out = results_dir(questions) / f"{stem}.xlsx"
    write_xlsx(out, records, meta, citation_errors=not is_dev_set(questions))
    print("\n" + console_summary(records) + "\n")
    print(f"{len(records)} questions · {meta['run_time_s']}s · max prompt {meta['max_prompt_tokens']} tokens → "
          f"{out}")


if __name__ == "__main__":
    main()
