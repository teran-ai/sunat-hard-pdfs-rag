"""Run the frozen questions of eval/dev-set.xlsx through the RAG once and write the grading workbook.

    HF_HUB_OFFLINE=1 python -m eval.run --label baseline
    HF_HUB_OFFLINE=1 python -m eval.run --label baseline --ids 1,4     # a few rows (smoke test)

Reused from peru-university-regulations-rag (eval/run.py), reduced to one run per question: no repeats, no comparison
with a previous run. Writes eval/runs/<date>_<label>.jsonl (everything, not versioned) and
eval/results/<date>_<label>.xlsx (versioned: the evidence of the manual grade). Sheet "results": one row per question
with the answer, the retrieved chunks (citation · route · kind · score · cited), the expected answer and the automatic
checks as a help; "Veredicto" (✅/⚠️/❌) and "Nota" are filled in by hand. Sheet "summary": the exact configuration and
the checks by type. No verdict is computed.

The run stops when a prompt reaches NUM_CTX_STOP of the LLM context (num_ctx), before the context is ever truncated.
"""

import argparse
from dataclasses import asdict
from datetime import date
import hashlib
import importlib.metadata
import json
import subprocess
import time

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from eval.compare import check
from src import answer as answer_mod
from src import config as cfg
from src.index import load_chunks

DEV_SET = cfg.ROOT / "eval" / "dev-set.xlsx"
RUNS_DIR = cfg.ROOT / "eval" / "runs"
RESULTS_DIR = cfg.ROOT / "eval" / "results"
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


def git_commit() -> str:
    out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=cfg.ROOT, capture_output=True, text=True)
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=cfg.ROOT,
                           capture_output=True, text=True).stdout.strip()
    return out.stdout.strip() + ("+dirty" if dirty else "")


def config_meta(label: str) -> dict:
    """The exact configuration of a run, for the summary sheet and the log."""
    prompt = cfg.PROMPT_TEMPLATE.read_bytes()
    return {
        "date": date.today().isoformat(), "label": label, "commit": git_commit(),
        "embedding_model": f"{cfg.EMBEDDING_MODEL} @ {cfg.EMBEDDING_REVISION[:10]}",
        "reranker": f"{cfg.RERANKER_MODEL} @ {cfg.RERANKER_REVISION[:10]}, max_length {cfg.RERANKER_MAX_LENGTH}",
        "retrieval": f"{cfg.RERANK_CANDIDATES} candidates → rerank → top-{cfg.TOP_K}, max {cfg.MAX_PER_DOC} per doc, "
                     f"+ up to {cfg.MAX_EXTRA_CHUNKS} extra with a cap of {cfg.EXTRA_CAP}",
        "multi_query": "on" if cfg.QUERY_REWRITE else "off",
        "llm": f"{cfg.LLM_MODEL} (Ollama), temperature {cfg.LLM_TEMPERATURE}, seed {cfg.LLM_SEED}, "
               f"num_ctx {cfg.LLM_NUM_CTX}, think {cfg.LLM_THINK}",
        "prompt": f"{cfg.PROMPT_TEMPLATE.relative_to(cfg.ROOT).as_posix()} sha256 "
                  f"{hashlib.sha256(prompt).hexdigest()[:12]}",
        "chunks": f"{cfg.CHUNKS_PATH.relative_to(cfg.ROOT).as_posix()} sha256 "
                  f"{hashlib.sha256(cfg.CHUNKS_PATH.read_bytes()).hexdigest()[:12]}",
        "packages": ", ".join(f"{p} {importlib.metadata.version(p)}" for p in PACKAGES),
    }


def _checks(c) -> dict:
    return asdict(c) | {"retrieval_recall": c.retrieval_recall, "citation_recall": c.citation_recall,
                        "coverage_ok": c.coverage_ok, "failed": c.failed()}


def ask(row: dict, chunks: list[dict]) -> dict:
    a = answer_mod.answer(row["question"])
    if a.prompt_tokens >= NUM_CTX_STOP * cfg.LLM_NUM_CTX:
        raise ContextTooLong(f"row {row['id']}: the prompt used {a.prompt_tokens} of num_ctx {cfg.LLM_NUM_CTX} tokens")
    cited = [c for c in a.retrieved if c["cited"]]
    c = check(row, a.text, a.raw, a.retrieved, cited, a.coverage, chunks)
    return {
        "text": a.text, "raw": a.raw, "coverage": a.coverage,
        "retrieved": [{"label": x["label"], "chunk_id": x["chunk_id"], "score": round(float(x["score"]), 4),
                       "citation": x["citation"], "route": x["route"], "kind": x["kind"], "cited": x["cited"]}
                      for x in a.retrieved],
        "checks": _checks(c),
        "t_search": round(a.t_search, 2), "t_generate": round(a.t_generate, 2), "prompt_tokens": a.prompt_tokens,
    }


def run(rows: list[dict]) -> list[dict]:
    chunks = load_chunks()
    answer_mod.warmup()
    records = []
    for row in rows:
        r = ask(row, chunks)
        records.append({"id": row["id"], "type": row["type"], "question": row["question"], "row": row, **r})
        f = r["checks"]["failed"]
        print(f"#{row['id']:>2} {row['type']:<24} {r['t_search'] + r['t_generate']:5.1f}s  {r['prompt_tokens']:>5} tok  "
              f"{'ok' if not f else 'FAILED ' + ', '.join(f)}", flush=True)
    return records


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
    ("Veredicto", 10, lambda r: None),
    ("Nota", 40, lambda r: None),
]
MANUAL = ("Veredicto", "Nota")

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


def write_xlsx(path, records: list[dict], meta: dict) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "results"
    ws.append([h for h, _, _ in RESULT_COLUMNS])
    for r in records:
        ws.append([f(r) for _, _, f in RESULT_COLUMNS])
    for i, (h, width, _) in enumerate(RESULT_COLUMNS, start=1):
        col = get_column_letter(i)
        ws.column_dimensions[col].width = width
        ws[f"{col}1"].font, ws[f"{col}1"].fill = HEAD, (MANUAL_FILL if h in MANUAL else HEAD_FILL)
        for cell in ws[col][1:]:
            cell.alignment = WRAP
            if h in MANUAL:
                cell.fill = MANUAL_FILL
    ws.freeze_panes = "D2"
    ws.auto_filter.ref = ws.dimensions
    verdict_col = get_column_letter([h for h, _, _ in RESULT_COLUMNS].index("Veredicto") + 1)
    dv = DataValidation(type="list", formula1=f'"{VERDICTS}"', allow_blank=True)
    dv.add(f"{verdict_col}2:{verdict_col}{len(records) + 1}")
    ws.add_data_validation(dv)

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
    sm.column_dimensions["A"].width = 30
    sm.column_dimensions["B"].width = 100
    for col in "CDEF":
        sm.column_dimensions[col].width = 16
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--label", required=True)
    p.add_argument("--ids", help="comma-separated row ids, e.g. 1,4 (default: every frozen row)")
    args = p.parse_args()
    rows = load_rows()
    if args.ids:
        wanted = {x.strip() for x in args.ids.split(",")}
        rows = [r for r in rows if r["id"] in wanted]
    meta = config_meta(args.label)
    t0 = time.perf_counter()
    records = run(rows)
    meta["questions"] = len(records)
    meta["run_time_s"] = round(time.perf_counter() - t0, 1)
    meta["max_prompt_tokens"] = max(r["prompt_tokens"] for r in records)
    stem = f"{meta['date']}_{args.label}"
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    with open(RUNS_DIR / f"{stem}.jsonl", "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"meta": meta}, ensure_ascii=False) + "\n")
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    write_xlsx(RESULTS_DIR / f"{stem}.xlsx", records, meta)
    print(f"{len(records)} questions · {meta['run_time_s']}s · max prompt {meta['max_prompt_tokens']} tokens → "
          f"{RESULTS_DIR / (stem + '.xlsx')}")


if __name__ == "__main__":
    main()
