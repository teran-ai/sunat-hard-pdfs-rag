import json

from eval import run as run_mod
from eval import show_changed as sc


def rec(i, text, verdict=None, changed=None, chunks=("c1",)):
    r = {"id": i, "type": "guide", "question": f"q{i}", "text": text, "raw": text, "coverage": "full",
         "t_search": 0.1, "t_generate": 1.0, "prompt_tokens": 100, "variants": [],
         "row": {"expected_answer": f"e{i}", "expected_sources": "", "evidence": "", "must_say": "", "must_not_say": ""},
         "retrieved": [{"label": "A", "chunk_id": c, "score": 0.5, "kind": "text", "citation": "(X, p. 1)",
                        "cited": False, "route": "X > 1"} for c in chunks],
         "checks": {"failed": [], "must_say_missing_full": [], "must_say_missing_raw": [], "must_not_say_found_full": [],
                    "must_not_say_found_raw": [], "sources_not_retrieved": [], "sources_not_cited": [],
                    "retrieval_recall": None, "citation_recall": None, "coverage_ok": True,
                    "coverage_expected": "full"}}
    if verdict:
        r["verdict"], r["note"] = verdict, "nota base"
    if changed is not None:
        r["changed"] = changed
    return r


def write_run(tmp, stem, records, meta):
    run_mod.write_xlsx(tmp / "results" / f"{stem}.xlsx", records, meta)
    runs = tmp / "runs"
    runs.mkdir(exist_ok=True)
    (runs / f"{stem}.jsonl").write_text("\n".join(json.dumps(x) for x in [{"meta": meta}, *records]), encoding="utf-8")
    return tmp / "results" / f"{stem}.xlsx"


def test_find_run_takes_the_latest_workbook_of_exactly_that_label(tmp_path):
    for name in ("2026-12-15_answer.xlsx", "2026-12-16_0849_answer.xlsx", "2026-12-16_0900_answer-prompt.xlsx"):
        (tmp_path / name).write_bytes(b"")
    assert sc.find_run("answer", tmp_path).name == "2026-12-16_0849_answer.xlsx"
    assert sc.find_run("answer-prompt", tmp_path).name == "2026-12-16_0900_answer-prompt.xlsx"


def test_report_shows_changed_rows_and_always_rows_with_both_answers_and_the_context(tmp_path):
    base = write_run(tmp_path, "2026-12-15_base", [rec("1", "old 1", "✅"), rec("2", "same", "❌"), rec("3", "x", "✅")],
                     {"label": "base"})
    run = write_run(tmp_path, "2026-12-16_0800_exp",
                    [rec("1", "new 1", changed=True, chunks=("c2",)), rec("2", "same", "❌", changed=False),
                     rec("3", "x", "✅", changed=False)],
                    {"label": "exp", "base": str(base), "base_name": "base"})
    assert sc.read_meta(run)["base_name"] == "base"
    out = sc.report(run, base, "base", {"3"}, tmp_path / "runs")
    assert "changed: 1 of 3: 1" in out and "context different from the base: 1" in out
    assert "Q1 [guide] changed: sí · base: ✅ · nota base · same context: no" in out
    assert "new 1" in out and "old 1" in out
    assert "Q3 [guide] changed: no" in out and "Q2 [guide]" not in out


def test_without_the_jsonl_the_context_is_unknown(tmp_path):
    base = write_run(tmp_path, "2026-12-15_base", [rec("1", "a", "✅")], {"label": "base"})
    run = write_run(tmp_path, "2026-12-16_0800_exp", [rec("1", "b", changed=True)], {"label": "exp"})
    (tmp_path / "runs" / "2026-12-15_base.jsonl").unlink()
    assert "same context: unknown (jsonl missing)" in sc.report(run, base, "base", set(), tmp_path / "runs")
