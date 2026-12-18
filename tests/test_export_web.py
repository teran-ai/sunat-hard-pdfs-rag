import json

from openpyxl import Workbook
import pytest

from scripts import export_web as ew

# invented texts, names and quotes
GUIDE = {"chunk_id": "carpeta-rmt-0001", "doc_id": "carpeta-rmt", "num": 6, "route": "Guía > Gatos", "kind": "text",
         "source": "pdfplumber", "page_start": 3, "page_end": 3,
         "text": "Guía > Gatos (parte 1)\n" + "relleno inicial " * 40 + "el gato duerme de día. " + "relleno final " * 40}
NORM = GUIDE | {"chunk_id": "dl1269-0001", "doc_id": "dl1269", "num": 1}


def graded(**kw):
    return {"id": 1, "type": "guide", "question": "¿Duerme?", "expected_answer": "Sí", "expected_sources": "A; B",
            "evidence": "#6 p. 3: «El gato … duerme de día»", "Veredicto": "✅", "Nota": "apunte interno"} | kw


def record(*chunk_ids):
    return {"text": "Sí, de día.", "coverage": "full", "t_search": 0.1, "t_generate": 0.2, "prompt_tokens": 9,
            "checks": dict.fromkeys(("failed", "retrieval_recall", "citation_recall", "sources_not_retrieved",
                                     "coverage_ok")),
            "retrieved": [{"label": "A", "chunk_id": i, "score": 0.5, "cited": True, "citation": "(Guía, p. 3)"}
                          for i in chunk_ids]}


def question(g=None, notes=None, *, ids=("carpeta-rmt-0001", "dl1269-0001")):
    return ew.question_record("demo", g or graded(), record(*ids), notes or {},
                              {c["chunk_id"]: c for c in (GUIDE, NORM)})


# ---------------------------------------------------------------- passages

def test_a_guide_gives_an_excerpt_and_a_norm_its_whole_text():
    guide, norm = ew.chunk_entry(GUIDE, "(Guía, p. 3)"), ew.chunk_entry(NORM, "(Norma, p. 3)")
    assert len(guide["text"]) <= ew.EXCERPT_CHARS and guide["excerpt"] and guide["text"].startswith("relleno inicial")
    assert norm["text"] == ew.body(NORM).strip() and not norm["excerpt"]
    assert guide["url"] == ew.by_num(6).url + "#page=3"


def test_the_excerpt_is_centred_on_the_evidence_of_the_row():
    guide, norm = question()["retrieved"]
    assert "el gato duerme de día" in guide["excerpt"] and len(guide["excerpt"]) <= ew.EXCERPT_CHARS
    assert guide["excerpt"].startswith("… ") and guide["excerpt"].endswith(" …")
    assert norm["excerpt"] is None                                                       # already whole


def test_without_evidence_in_the_passage_there_is_no_centred_excerpt():
    assert question(graded(evidence="#6 p. 3: «El perro ladra de noche»"))["retrieved"][0]["excerpt"] is None
    assert question(graded(evidence=None))["retrieved"][0]["excerpt"] is None


@pytest.mark.parametrize("text", ["abc " * 200, "x" * 900, "corto"])
@pytest.mark.parametrize("span", [None, (0, 3), (2, 5), (3, 4)])
def test_an_excerpt_never_passes_the_limit(text, span):
    assert 0 < len(ew.excerpt(text, span)) <= ew.EXCERPT_CHARS


def test_the_evidence_is_found_across_cells_note_calls_and_by_its_beginning():
    assert ew.evidence_span("| Gatos[^3.1] | 8% |", "#6 p. 3: «Gatos 8%»") is None               # too short to centre on
    text = "| Gatos domésticos[^3.1] | 8% |"
    assert text[slice(*ew.evidence_span(text, "#6 p. 3: «Gatos domésticos 8%»"))].startswith("Gatos")
    text = "| Perros Gatos domésticos Aves | 10% 8% 5% |"
    assert text[slice(*ew.evidence_span(text, "#6 p. 3: «Gatos domésticos 8%»"))] == "Gatos domésticos"


def test_a_name_after_a_title_is_masked_and_detected():
    chunk = GUIDE | {"text": "Guía > Gatos\nEjemplo: la señora Ana Inventada Prueba, dueña. El señor contribuyente."}
    assert ew.body(chunk) == "Ejemplo: la señora [NOMBRE], dueña. El señor contribuyente."
    assert ew.find_personal_data({"a.json": [chunk["text"]]}, set()) == ["a.json [0]: a name after a title"]


# ---------------------------------------------------------------- questions and notes

def test_the_internal_note_is_never_exported():
    q = question()
    assert q["note"] is None and "apunte interno" not in json.dumps(q, ensure_ascii=False)
    assert question(notes={"demo-1": {"note": "pública", "layer": None}})["note"] == "pública"


def test_a_failure_needs_its_layer_and_a_correct_row_has_none():
    with pytest.raises(ValueError, match="layer"):
        question(graded(Veredicto="❌"))
    with pytest.raises(ValueError, match="layer"):
        question(notes={"demo-1": {"note": None, "layer": "generation"}})
    assert question(graded(Veredicto="⚠️"), {"demo-1": {"note": "x", "layer": "retrieval"}})["layer"] == "retrieval"


def test_the_citation_error_is_null_when_it_was_not_graded():
    assert question()["citation_error"] is None
    assert question(graded(**{"Error de cita": "no"}))["citation_error"] is False


def test_notes_reject_unknown_layers_and_repeated_rows(tmp_path):
    path = tmp_path / "n.csv"
    for rows in ("demo;1;x;otra\n", "demo;1;x;\ndemo;1;y;\n"):
        path.write_text("set;id;note;layer\n" + rows, encoding="utf-8")
        with pytest.raises(ValueError):
            ew.load_notes(path)


def test_the_workbook_and_the_record_must_hold_the_same_answer(tmp_path):
    book, rec = tmp_path / "r.xlsx", tmp_path / "r.jsonl"
    wb = Workbook()
    wb.active.title = "results"
    wb.active.append(["id", "answer (full)", "Veredicto"])
    wb.active.append([1, "Sí", "✅"])
    wb.save(book)
    for text, ok in (("Sí", True), ("No", False)):
        rec.write_text("\n".join(map(json.dumps, ({"meta": {"a": 1}}, {"id": "1", "text": text}))), encoding="utf-8")
        if ok:
            assert len(ew.load_run(book, rec)[1]) == 1
        else:
            with pytest.raises(ValueError, match="row 1"):
                ew.load_run(book, rec)


# ---------------------------------------------------------------- evaluation

def test_the_sets_are_never_added_up_and_the_blind_one_has_only_figures():
    ev = ew.evaluation([question()])
    assert set(ev) == {"dev", "demo", "blind"}
    assert (ev["blind"]["questions"], ev["blind"]["ok"], ev["blind"]["partial"], ev["blind"]["fail"],
            ev["blind"]["citation_errors"]) == (15, 9, 4, 2, 1)
    assert set(ev["blind"]) == {"questions", "ok", "partial", "fail", "citation_errors", "caveat", "by_type",
                                "worst_failure"}


def test_the_sentence_on_b3_is_the_one_of_the_readme():
    readme = " ".join((ew.ROOT / "README.es.md").read_text(encoding="utf-8").split())
    assert ew.blind_sentence() in readme and ew.blind_sentence().endswith("derogación.")


def test_every_experiment_points_to_a_log_entry_and_has_a_cause():
    rows = ew.load_experiments()
    assert {r["decision"] for r in rows} == {"adopted", "rejected"} and all(r["cause"] for r in rows)


def test_the_figures_of_the_hard_pdfs_page_are_in_their_sources():
    for p in ew.PROBLEMS:
        text = (ew.ROOT / p["source"]).read_text(encoding="utf-8")
        assert all(a in text for a in p["anchors"]), p["id"]


# ---------------------------------------------------------------- leaks and personal data

def test_a_private_text_is_found_whatever_its_case_and_spaces_and_never_shown():
    private = [("3 question", ew._flat("¿Cuánto pesa el elefante inventado?"))]
    files = {"q.json": [{"note": "dice: ¿CUANTO pesa\n el elefante  inventado? sí"}], "e.json": {"a": "nada"}}
    assert ew.find_leaks(files, private) == ["q.json: blind 3 question"]


def test_only_answer_lines_are_allowed_in_the_official_text():
    files = {"chunks.json": {"x": "texto de la norma"}, "questions.json": ["texto de la norma"]}
    text = ew._flat("texto de la norma")
    assert ew.find_leaks(files, [("3 answer (full)", text)]) == ["questions.json: blind 3 answer (full)"]
    assert len(ew.find_leaks(files, [("3 question", text)])) == 2


def test_the_leak_check_does_not_pass_without_the_blind_set(tmp_path):
    with pytest.raises(FileNotFoundError):
        ew.private_texts(tmp_path / "no.xlsx", tmp_path)


def test_personal_data_is_found_in_any_string_of_any_file():
    files = {"q.json": [{"answer": "con DNI N° 12345678"}], "m.json": {"k": ["RUC 10123456789"]},
             "c.json": {"t": "firma ANA  inventada"}, "ok.json": ["RUC 20123456789"]}
    found = ew.find_personal_data(files, {ew._flat("Ana Inventada")})
    assert [f.split()[0] for f in found] == ["q.json", "m.json", "c.json"]
    assert not any("12345678" in f or "nventada" in f for f in found)


def test_a_long_excerpt_of_a_guide_is_reported():
    files = {"chunks.json": {"g": {"doc_id": "carpeta-rmt", "text": "x" * 301}, "n": {"doc_id": "dl1269", "text": "x" * 999}},
             "questions.json": [{"key": "demo-1", "retrieved": [{"chunk_id": "g", "excerpt": "x" * 301}]}]}
    assert ew.find_long_excerpts(files) == ["g", "demo-1 g"]


def test_a_changed_file_fails_the_check_before_anything_else():
    good = {"meta.json": {"commit": "a", "generated_on": "hoy", "x": 1}, "questions.json": []}
    bad = {"meta.json": {"commit": "b", "generated_on": "ayer", "x": 1}, "questions.json": ["editado"]}
    assert ew.check(bad, good) == {"same as the graded runs and their sources": ["questions.json"]}
