from openpyxl import Workbook, load_workbook
import pytest

from eval import run as run_mod


def write_set(path, rows):
    wb = Workbook()
    ws = wb.active
    ws.append(["id", "question", "type", "expected_answer", "expected_sources", "evidence", "must_say", "must_not_say",
               "verified"])
    for r in rows:
        ws.append(r)
    wb.save(path)


def test_load_rows_keeps_only_frozen_rows_as_text(tmp_path):
    path = tmp_path / "set.xlsx"
    write_set(path, [[1, "¿UIT?", "guide", "S/ 5 350", "Cartilla 2025 p. 3", None, "5350", None, "CONGELADO"],
                     [2, "¿Otra?", "guide", "x", "", None, "", None, "BORRADOR"]])
    rows = run_mod.load_rows(path)
    assert [r["id"] for r in rows] == ["1"] and rows[0]["evidence"] == "" and rows[0]["must_not_say"] == ""


def record(**kw):
    checks = {"failed": [], "must_say_missing_full": [], "must_say_missing_raw": [], "must_not_say_found_full": [],
              "must_not_say_found_raw": [], "sources_not_retrieved": [], "sources_not_cited": [],
              "retrieval_recall": 1.0, "citation_recall": 1.0, "coverage_ok": True, "coverage_expected": "full"}
    base = {"id": "1", "type": "guide", "question": "¿UIT?", "text": "S/ 5 350 (Cartilla, p. 3).", "raw": "S/ 5 350",
            "coverage": "full", "t_search": 0.5, "t_generate": 3.0, "prompt_tokens": 4000,
            "row": {"expected_answer": "S/ 5 350", "expected_sources": "Cartilla 2025 p. 3", "evidence": "…",
                    "must_say": "5350", "must_not_say": ""},
            "retrieved": [{"label": "A", "chunk_id": "cartilla-2025-0001", "score": 0.914, "kind": "text",
                           "citation": "(Cartilla Renta Tercera Categoría 2025, p. 3)", "cited": True,
                           "route": "Cartilla Renta Tercera Categoría 2025 > 1. GENERALIDADES"}],
            "checks": checks}
    return base | kw


def test_retrieved_lines_give_citation_route_kind_score_and_cited():
    assert run_mod.retrieved_lines(record()) == \
        "[A] (Cartilla Renta Tercera Categoría 2025, p. 3) · 1. GENERALIDADES · text · 0.914 · citado"


def test_workbook_has_the_manual_columns_and_the_configuration(tmp_path):
    path = tmp_path / "r.xlsx"
    run_mod.write_xlsx(path, [record(), record(id="2", type="out_of_scope")], {"label": "baseline", "llm": "gemma"})
    wb = load_workbook(path)
    head = [c.value for c in wb["results"][1]]
    assert head[:4] == ["id", "type", "question", "answer (full)"] and head[-2:] == ["Veredicto", "Nota"]
    assert wb["results"].max_row == 3 and wb["results"].data_validations.dataValidation[0].formula1 == '"✅,⚠️,❌"'
    sm = [[c.value for c in row] for row in wb["summary"].iter_rows()]
    assert ["label", "baseline"] == sm[0][:2] and ["llm", "gemma"] == sm[1][:2]
    assert ["total", 2, 0, 1.0, 1.0, 2] in [row[:6] for row in sm]


def test_a_prompt_close_to_num_ctx_stops_the_run(monkeypatch):
    class A:
        prompt_tokens = 11100
    monkeypatch.setattr(run_mod.answer_mod, "answer", lambda q, k, ranking, num_ctx, **kw: A())
    with pytest.raises(run_mod.ContextTooLong, match="11100 of num_ctx 12288"):
        run_mod.ask({"id": "1", "question": "¿?"}, [])


def test_unchanged_answers_take_the_base_verdict_and_changed_ones_stay_blank(tmp_path):
    base_path = tmp_path / "base.xlsx"
    run_mod.write_xlsx(base_path, [record(), record(id="2")], {"label": "baseline"})
    wb = load_workbook(base_path)
    ws = wb["results"]
    head = [c.value for c in ws[1]]
    ws.cell(2, head.index("Veredicto") + 1, "✅"); ws.cell(2, head.index("Nota") + 1, "bien")
    ws.cell(3, head.index("Veredicto") + 1, "❌")
    wb.save(base_path)

    records = [record(), record(id="2", text="Otra respuesta.")]
    run_mod.mark_changes(records, run_mod.load_base(base_path))
    assert [(r["changed"], r.get("verdict"), r.get("note")) for r in records] == [(False, "✅", "bien"),
                                                                                (True, None, None)]
    path = tmp_path / "exp.xlsx"
    run_mod.write_xlsx(path, records, {"label": "exp"})
    rows = list(load_workbook(path)["results"].iter_rows(values_only=True))
    assert rows[0][-3:] == ("cambió vs base", "Veredicto", "Nota")
    assert rows[1][-3:] == ("no", "✅", "bien") and rows[2][-3:] == ("sí", None, None)


def test_without_a_base_there_is_no_change_column(tmp_path):
    path = tmp_path / "r.xlsx"
    run_mod.write_xlsx(path, [record()], {"label": "baseline"})
    assert "cambió vs base" not in [c.value for c in load_workbook(path)["results"][1]]


def test_the_stop_follows_the_num_ctx_of_the_run(monkeypatch):
    class A:
        prompt_tokens = 7400
    monkeypatch.setattr(run_mod.answer_mod, "answer", lambda q, k, ranking, num_ctx, **kw: A())
    with pytest.raises(run_mod.ContextTooLong, match="7400 of num_ctx 8192"):     # 90 % of 8192 = 7373
        run_mod.ask({"id": "1", "question": "¿?"}, [], num_ctx=8192)


def test_the_change_column_names_the_base_run(tmp_path):
    path = tmp_path / "exp.xlsx"
    run_mod.write_xlsx(path, [record(changed=False)], {"label": "exp", "base_name": "A"})
    assert "cambió vs A" in [c.value for c in load_workbook(path)["results"][1]]


def test_the_file_name_carries_date_hour_and_label():
    from datetime import datetime
    assert run_mod.run_stem("fix-chunks", datetime(2026, 12, 16, 9, 5)) == "2026-12-16_0905_fix-chunks"


def test_compare_is_an_alias_of_base():
    args = run_mod.parser().parse_args(["--label", "x", "--compare", "eval/results/a.xlsx"])
    assert args.base == "eval/results/a.xlsx"


def test_the_chunking_configuration_names_its_parameters():
    line = run_mod.chunking_meta()
    assert f"max {run_mod.cfg.CHUNK_MAX_TOKENS} tokens" in line and f"overlap {run_mod.cfg.CHUNK_OVERLAP_TOKENS}" in line


def test_the_console_summary_has_one_line_per_type_and_the_total():
    lines = run_mod.console_summary([record(), record(id="2", type="out_of_scope")]).splitlines()
    assert lines[0].split()[0] == "type" and [x.split()[0] for x in lines[1:]] == ["guide", "out_of_scope", "total"]
    assert lines[-1].split() == ["total", "2", "0", "1.0", "1.0", "2"]


def test_rewrite_and_its_weight_are_options_of_one_run():
    args = run_mod.parser().parse_args(["--label", "x", "--rewrite", "--original-weight", "2"])
    assert args.rewrite and args.original_weight == 2
    default = run_mod.parser().parse_args(["--label", "x"])
    assert not default.rewrite and default.original_weight == run_mod.cfg.REWRITE_ORIGINAL_WEIGHT


def test_the_configuration_records_the_ollama_version_and_the_model_digest():
    answers = {"/api/version": {"version": "9.9.9"},
               "/api/tags": {"models": [{"name": "otro:1b", "digest": "f" * 64},
                                        {"name": "modelo:7b", "digest": "abc123def456" + "0" * 52}]}}
    assert run_mod.ollama_meta(answers.__getitem__, "modelo:7b") == "Ollama 9.9.9, modelo:7b digest abc123def456"
    assert run_mod.ollama_meta(answers.__getitem__, "falta:1b") == "Ollama 9.9.9, falta:1b digest not found"

    def down(path):
        raise ConnectionRefusedError
    assert run_mod.ollama_meta(down) == "unavailable (ConnectionRefusedError)"


def test_the_configuration_records_multi_query_and_its_weight(monkeypatch):
    monkeypatch.setattr(run_mod, "git_commit", lambda: "abc")
    monkeypatch.setattr(run_mod.importlib.metadata, "version", lambda p: "1")
    assert run_mod.config_meta("x")["multi_query"] == "off"
    on = run_mod.config_meta("x", rewrite=True, original_weight=2)["multi_query"]
    assert on.startswith("on: 3 variants (prompts/rewrite_es.txt sha256 ") and on.endswith("original question weight 2")


def test_the_run_passes_rewrite_and_weight_to_the_answer(monkeypatch):
    seen = {}
    class A:
        text = raw = "Los documentos no cubren esta pregunta."; coverage = "none"; retrieved = []; variants = ["v"]
        t_search = t_generate = t_rewrite = 0.1; prompt_tokens = 10; prompt_sha256 = "ab"; calc = calc_total = ""; pinned = []
    def fake(q, **kw):
        seen.update(kw)
        return A()
    monkeypatch.setattr(run_mod.answer_mod, "answer", fake)
    row = {"id": "1", "question": "q", "expected_sources": "", "must_say": "", "must_not_say": "",
           "type": "out_of_scope", "expected_answer": "", "evidence": ""}
    r = run_mod.ask(row, [], rewrite=True, original_weight=2)
    assert seen["rewrite_query"] is True and seen["original_weight"] == 2 and r["variants"] == ["v"]


def test_the_prompt_is_an_option_of_one_run_and_is_recorded(monkeypatch):
    from pathlib import Path
    assert run_mod.parser().parse_args(["--label", "x"]).prompt == run_mod.cfg.PROMPT_TEMPLATE
    assert run_mod.parser().parse_args(["--label", "x", "--prompt", "prompts/answer_es_exp.txt"]).prompt == \
        Path("prompts/answer_es_exp.txt")
    monkeypatch.setattr(run_mod, "git_commit", lambda: "abc")
    monkeypatch.setattr(run_mod.importlib.metadata, "version", lambda p: "1")
    exp = run_mod.cfg.ROOT / "prompts" / "answer_es_exp.txt"
    assert run_mod.config_meta("x", prompt_path=exp)["prompt"].startswith("prompts/answer_es_exp.txt sha256 ")
    assert run_mod.config_meta("x")["prompt"].startswith("prompts/answer_es.txt sha256 ")


def test_the_run_passes_the_prompt_to_the_answer(monkeypatch):
    seen = {}
    class A:
        text = raw = "Los documentos no cubren esta pregunta."; coverage = "none"; retrieved = []; variants = []
        t_search = t_generate = t_rewrite = 0.1; prompt_tokens = 10; prompt_sha256 = "ab"; calc = calc_total = ""; pinned = []
    def fake(q, **kw):
        seen.update(kw)
        return A()
    monkeypatch.setattr(run_mod.answer_mod, "answer", fake)
    row = {"id": "1", "question": "q", "expected_sources": "", "must_say": "", "must_not_say": "",
           "type": "out_of_scope", "expected_answer": "", "evidence": ""}
    run_mod.ask(row, [], prompt_path="P")
    assert seen["template_path"] == "P"


def test_the_dense_search_is_an_option_of_one_run_recorded_and_passed_on(monkeypatch):
    assert run_mod.parser().parse_args(["--label", "x"]).dense == "exact"
    assert run_mod.parser().parse_args(["--label", "x", "--dense", "exact"]).dense == "exact"
    monkeypatch.setattr(run_mod, "git_commit", lambda: "abc")
    monkeypatch.setattr(run_mod.importlib.metadata, "version", lambda p: "1")
    assert run_mod.config_meta("x", dense="hnsw")["dense_search"] == "Chroma HNSW (approximate)"
    assert run_mod.config_meta("x", dense="exact")["dense_search"].startswith("exact cosine")
    seen = {}
    class A:
        text = raw = "Los documentos no cubren esta pregunta."; coverage = "none"; retrieved = []; variants = []
        t_search = t_generate = t_rewrite = 0.1; prompt_tokens = 10; prompt_sha256 = "ab"; calc = calc_total = ""; pinned = []
    def fake(q, **kw):
        seen.update(kw)
        return A()
    monkeypatch.setattr(run_mod.answer_mod, "answer", fake)
    row = {"id": "1", "question": "q", "expected_sources": "", "must_say": "", "must_not_say": "",
           "type": "out_of_scope", "expected_answer": "", "evidence": ""}
    run_mod.ask(row, [], dense="exact")
    assert seen["dense"] == "exact"


# ---------------------------------------------------------------- sets other than the dev set (invented questions)

def test_only_the_dev_set_writes_to_the_versioned_folder(tmp_path):
    assert run_mod.results_dir(run_mod.DEV_SET) == run_mod.RESULTS_DIR
    assert run_mod.results_dir(run_mod.cfg.ROOT / "eval" / ".." / "eval" / "dev-set.xlsx") == run_mod.RESULTS_DIR
    assert run_mod.results_dir(tmp_path / "dev-set.xlsx") == run_mod.PRIVATE_RESULTS_DIR     # same name, another file


def test_git_ignores_the_workbooks_and_the_records_of_another_set():
    import subprocess
    for folder in (run_mod.PRIVATE_RESULTS_DIR, run_mod.RUNS_DIR):
        path = (folder / "2026-01-01_0000_x.xlsx").relative_to(run_mod.cfg.ROOT).as_posix()
        assert subprocess.run(["git", "check-ignore", "-q", path], cwd=run_mod.cfg.ROOT).returncode == 0


def test_the_demo_set_has_its_own_versioned_folder(tmp_path):
    import subprocess
    assert run_mod.results_dir(run_mod.DEMO_SET) == run_mod.DEMO_RESULTS_DIR
    assert run_mod.results_dir(tmp_path / "demo-set.xlsx") == run_mod.PRIVATE_RESULTS_DIR    # same name, another file
    assert run_mod.results_dir(run_mod.cfg.ROOT / "eval" / "blind-set.xlsx") == run_mod.PRIVATE_RESULTS_DIR
    path = (run_mod.DEMO_RESULTS_DIR / "2026-01-01_0000_x.xlsx").relative_to(run_mod.cfg.ROOT).as_posix()
    assert subprocess.run(["git", "check-ignore", "-q", path], cwd=run_mod.cfg.ROOT).returncode == 1


def run_main(monkeypatch, tmp_path, questions):
    monkeypatch.setattr(run_mod, "RESULTS_DIR", tmp_path / "results")
    monkeypatch.setattr(run_mod, "DEMO_RESULTS_DIR", tmp_path / "demo")
    monkeypatch.setattr(run_mod, "PRIVATE_RESULTS_DIR", tmp_path / "private")
    monkeypatch.setattr(run_mod, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(run_mod, "config_meta", lambda *a, **k: {"label": "x"})
    monkeypatch.setattr(run_mod, "run", lambda rows, *a, **k: [record(id=r["id"], type=r["type"]) for r in rows])
    monkeypatch.setattr("sys.argv", ["run", "--label", "x", "--questions", str(questions)])
    run_mod.main()


def test_a_run_of_another_set_leaves_nothing_in_the_versioned_folder(monkeypatch, tmp_path):
    path = tmp_path / "other.xlsx"
    write_set(path, [[1, "¿Inventada?", "guide", "x", "", None, "", None, "CONGELADO"]])
    run_main(monkeypatch, tmp_path, path)
    assert not (tmp_path / "results").exists()
    [out] = (tmp_path / "private").glob("*_x.xlsx")
    wb = load_workbook(out)
    assert [c.value for c in wb["results"][1]][-3:] == ["Veredicto", "Nota", "Error de cita"]
    meta = {row[0].value: row[1].value for row in wb["summary"].iter_rows()}
    assert meta["question_set"].startswith("other.xlsx sha256 ")


def test_a_run_of_the_demo_set_writes_only_to_its_folder_with_the_citation_column(monkeypatch, tmp_path):
    path = tmp_path / "demo-set.xlsx"
    monkeypatch.setattr(run_mod, "DEMO_SET", path)
    write_set(path, [[1, "¿Inventada?", "guide", "x", "", None, "", None, "CONGELADO"]])
    run_main(monkeypatch, tmp_path, path)
    assert not (tmp_path / "results").exists() and not (tmp_path / "private").exists()
    [out] = (tmp_path / "demo").glob("*_x.xlsx")
    assert load_workbook(out)["results"][1][-1].value == "Error de cita"


def test_a_set_without_frozen_rows_does_not_run(monkeypatch, tmp_path):
    path = tmp_path / "other.xlsx"
    write_set(path, [[1, "¿Inventada?", "guide", "x", "", None, "", None, "OK"]])
    with pytest.raises(SystemExit, match="CONGELADO"):
        run_main(monkeypatch, tmp_path, path)
    assert not (tmp_path / "private").exists()


def test_the_counts_to_publish_show_n_by_type_and_the_citation_errors_apart():
    rows = run_mod.grade_table([record(), record(id="2"), record(id="3", type="calc")], "B", "AB", "AD")
    assert rows[0] == ["Para publicar", "n", "✅", "⚠️", "❌", "Error de cita", "sin calificar"]
    assert [r[:2] for r in rows[1:]] == [["calc", 1], ["guide", 2], ["total", 3]]
    assert rows[2][2] == '=COUNTIFS(results!B2:B4,"guide",results!AB2:AB4,"✅")'
    assert rows[2][5] == '=COUNTIFS(results!B2:B4,"guide",results!AD2:AD4,"sí")'
    assert rows[3][2] == '=COUNTIFS(results!AB2:AB4,"✅")'
