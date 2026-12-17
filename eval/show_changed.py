"""Show the rows of a run that changed against its graded base, with the full answers, to grade only those.

    python -m eval.show_changed --label answer-prompt
    python -m eval.show_changed --label query-rewrite-w2 --always 12        # also rows that did not change

The run is the latest eval/results/<date>_<HHMM>_<label>.xlsx (or <date>_<label>.xlsx). Its base is the workbook
given to eval.run --base / --compare, read from the sheet "summary" (or --base). For each row: the base verdict and
note, whether the context (retrieved chunk ids, from eval/runs/*.jsonl) is the same as the base's, the question, the
expected answer, the new full answer and the base one. Reads only; grading is done in the workbook.
"""

import argparse
import json
from pathlib import Path
import re

from openpyxl import load_workbook

from src import config as cfg

RESULTS_DIR = cfg.ROOT / "eval" / "results"
RUNS_DIR = cfg.ROOT / "eval" / "runs"


def find_run(label: str, results_dir: Path = RESULTS_DIR) -> Path:
    """The latest results workbook of a label (names sort by date and time)."""
    name = re.compile(rf"\d{{4}}-\d{{2}}-\d{{2}}(_\d{{4}})?_{re.escape(label)}")
    found = sorted(p for p in results_dir.glob("*.xlsx") if name.fullmatch(p.stem))
    if not found:
        raise FileNotFoundError(f"no eval/results/<date>[_<HHMM>]_{label}.xlsx")
    return found[-1]


def read_meta(path: Path) -> dict[str, str]:
    """The key/value rows at the top of the sheet "summary", up to the first empty row."""
    meta = {}
    for key, value, *_ in load_workbook(path, read_only=True)["summary"].iter_rows(values_only=True):
        if key is None:
            break
        meta[str(key)] = "" if value is None else str(value)
    return meta


def read_results(path: Path) -> tuple[list[str], dict[str, dict]]:
    ws = load_workbook(path, read_only=True)["results"]
    rows = ws.iter_rows(values_only=True)
    head = [str(h) for h in next(rows)]
    return head, {str(r[0]): dict(zip(head, r)) for r in rows}


def contexts(results_path: Path, runs_dir: Path = RUNS_DIR) -> dict[str, list[str]] | None:
    """Row id → retrieved chunk ids, from the run's jsonl; None if it is not there (runs are not versioned)."""
    path = runs_dir / f"{results_path.stem}.jsonl"
    if not path.exists():
        return None
    lines = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    return {r["id"]: [x["chunk_id"] for x in r["retrieved"]] for r in lines[1:]}


def same_context(i: str, new: dict | None, old: dict | None) -> str:
    if new is None or old is None:
        return "unknown (jsonl missing)"
    return "sí" if new.get(i) == old.get(i) else "no"


def report(run_path: Path, base_path: Path, base_name: str, always: set[str], runs_dir: Path = RUNS_DIR) -> str:
    head, new = read_results(run_path)
    _, old = read_results(base_path)
    col = next(h for h in head if h.startswith("cambió vs "))
    ctx_new, ctx_old = contexts(run_path, runs_dir), contexts(base_path, runs_dir)
    changed = [i for i, r in new.items() if r[col] == "sí"]
    lines = [f"run: {run_path.name} · base ({base_name}): {base_path.name}",
             f"changed: {len(changed)} of {len(new)}: {', '.join(changed) or '—'}"]
    if ctx_new is not None and ctx_old is not None:
        diff = [i for i in new if ctx_new.get(i) != ctx_old.get(i)]
        lines.append(f"context different from the base: {', '.join(diff) or 'none'}")
    for i, r in new.items():
        if i not in changed and i not in always:
            continue
        b = old[i]
        lines += ["=" * 90,
                  f"Q{i} [{r['type']}] changed: {r[col]} · {base_name}: {b['Veredicto'] or '—'}"
                  f"{' · ' + str(b['Nota']) if b['Nota'] else ''} · same context: {same_context(i, ctx_new, ctx_old)}",
                  f"QUESTION: {r['question']}",
                  f"EXPECTED: {r['expected_answer']}",
                  "--- ANSWER (full):", str(r["answer (full)"]),
                  f"--- ANSWER {base_name}:", str(b["answer (full)"])]
    return "\n".join(lines)


def main() -> None:
    cfg.utf8_console()
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--label", required=True)
    p.add_argument("--base", type=Path, help="graded base workbook (default: the one in the run's summary)")
    p.add_argument("--always", default="", help="comma-separated row ids to show even if they did not change")
    args = p.parse_args()
    run_path = find_run(args.label)
    meta = read_meta(run_path)
    base = args.base or (Path(meta["base"]) if meta.get("base") else None)
    if base is None:
        raise SystemExit(f"{run_path.name} has no base in its summary: pass --base")
    base = base if base.is_absolute() else cfg.ROOT / base
    always = {x.strip() for x in args.always.split(",") if x.strip()}
    print(report(run_path, base, meta.get("base_name", "base"), always))


if __name__ == "__main__":
    main()
