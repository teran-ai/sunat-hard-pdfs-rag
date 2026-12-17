import pytest

from eval.compare import check, find, normalize, term_found, variants
from src.answer import DISCLAIMER


# ---------------------------------------------------------------- matching rules (eval/README.md)

def test_normalize_case_accents_and_spaces():
    assert normalize("  Días   HÁBILES\n") == "dias habiles"


def test_numeral_in_parentheses_two_variants():
    text = "un mínimo de cuarenta y ocho (48) créditos durante dos (2) semestres"
    assert variants(text) == ["un minimo de cuarenta y ocho creditos durante dos semestres",
                              "un minimo de cuarenta y ocho 48 creditos durante dos 2 semestres"]
    assert term_found("48 créditos", text)
    assert term_found("dos semestres", text)


@pytest.mark.parametrize("term, text, found", [
    ("cerrad", "la sesión es cerrada", True),          # a stem may end inside a word
    ("privad", "en acto público o privado", True),
    ("derogad", "fue DEROGADO por la Ley", True),
    ("dos", "todos los requisitos", False),            # must start at a word start
    ("31520", "Ley N° 31520", True),
    ("30 días hábiles", "treinta (30) días hábiles", True),
    ("2 años", "dentro de los dos (2) años", True),
    ("Observado", "el rótulo “Observado”", True),
])
def test_term_found(term, text, found):
    assert term_found(term, text) is found


@pytest.mark.parametrize("text, found", [
    ("prescribe a los dos años", True),
    ("prescribe a los dos (2) años", True),
    ("prescribe a los 2 años", True),
    ("prescribe al año", False),
])
def test_alternatives_in_one_term(text, found):
    assert term_found("2 años / dos años", text) is found


def test_alternatives_in_must_not_say():
    c = check(row(must_not_say="vigente / en vigor"), "Ya está en vigor.", "Ya está en vigor.", [], [], "full",
              CORPUS)
    assert c.must_not_say_found_full == ["vigente / en vigor"]


# ---------------------------------------------------------------- expected sources → chunks

def chunk(chunk_id, route, page_start, page_end=None):
    return {"chunk_id": chunk_id, "doc_id": chunk_id.rsplit("-", 1)[0], "route": route, "page_start": page_start,
            "page_end": page_end or page_start, "text": "..."}


CORPUS = [chunk("dl1269-0006", "D. Leg. 1269 > CAPÍTULO II > Artículo 5.- Tasa del Impuesto", 4),
          chunk("dl1269-0008", "D. Leg. 1269 > CAPÍTULO II > Artículo 6.- Pagos a cuenta", 4),
          chunk("dl1269-0099", "D. Leg. 1269 > CAPÍTULO III > Artículo 50.- Otro", 9),
          chunk("carpeta-rmt-0005", "Carpeta tributaria RMT > 2. CÁLCULO", 3, 4),
          chunk("carpeta-rmt-0020", "Carpeta tributaria RMT > 6. INFRACCIONES", 17, 19),
          chunk("rs281-a1-0001", "R.S. 281-2022/SUNAT, Anexo 1", 1)]


def ids(found):
    return [c["chunk_id"] for c in found]


@pytest.mark.parametrize("ref, expected", [
    ("DL 1269 art. 5", ["dl1269-0006"]),                   # "Artículo 5" is not "Artículo 50"
    ("DL 1269 art. 50", ["dl1269-0099"]),
    ("Carpeta RMT p. 4", ["carpeta-rmt-0005"]),            # pages 3-4 cover page 4
    ("Carpeta RMT p. 15-18", ["carpeta-rmt-0020"]),        # ranges overlap
    ("Carpeta RMT p. 5", []),
    ("RS 281-2022 Anexo I", ["rs281-a1-0001"]),           # the whole document
    ("Ley 30220 art. 5", []),                              # unknown document
    ("DL 1269 artículo 5", []),                            # unknown form
])
def test_find_resolves_a_reference_by_document_and_page_or_article(ref, expected):
    assert ids(find(ref, CORPUS)) == expected


# ---------------------------------------------------------------- one answer

def row(**kw):
    base = {"id": "1", "type": "guide", "must_say": "", "must_not_say": "", "expected_sources": ""}
    return base | kw


def test_disclaimer_never_satisfies_a_term():
    r = row(must_say="vigente")
    c = check(r, f"Plazo de 30 días.\n\n{DISCLAIMER}", "Plazo de 30 días.", [], [], "full", CORPUS)
    assert c.must_say_missing_full == ["vigente"] and c.must_say_missing_raw == ["vigente"]


def test_full_and_raw_are_checked_apart():
    c = check(row(must_say="1 %"), "Pagas 1 % (Carpeta tributaria RMT, p. 3).\n\n" + DISCLAIMER, "Pagas uno.", [], [],
              "full", CORPUS)
    assert c.must_say_missing_full == [] and c.must_say_missing_raw == ["1 %"]
    assert c.failed() == ["must_say(raw)"]


def test_sources_retrieved_and_cited_are_resolved_by_find():
    r = row(expected_sources="DL 1269 art. 5; DL 1269 art. 6; Carpeta RMT p. 3")
    retrieved = [CORPUS[0], CORPUS[3]]
    c = check(r, "x", "x", retrieved, [CORPUS[3]], "full", CORPUS)
    assert c.sources_not_retrieved == ["DL 1269 art. 6"]
    assert c.sources_not_cited == ["DL 1269 art. 5", "DL 1269 art. 6"]
    assert c.retrieval_recall == pytest.approx(2 / 3) and c.citation_recall == pytest.approx(1 / 3)


def test_expected_source_with_alternatives_counts_once_and_any_satisfies_it():
    r = row(expected_sources="DL 1269 art. 5 / DL 1269 art. 6; Carpeta RMT p. 17")
    c = check(r, "x", "x", [CORPUS[1]], [CORPUS[1]], "full", CORPUS)
    assert c.sources_not_retrieved == ["Carpeta RMT p. 17"]
    assert c.sources_not_cited == ["Carpeta RMT p. 17"]
    assert c.retrieval_recall == pytest.approx(1 / 2) and c.citation_recall == pytest.approx(1 / 2)


def test_unknown_alternative_is_an_error():
    with pytest.raises(ValueError, match="DL 1269 art. 99"):
        check(row(expected_sources="DL 1269 art. 5 / DL 1269 art. 99"), "x", "x", [], [], "full", CORPUS)


def test_unknown_expected_source_is_an_error_not_a_miss():
    with pytest.raises(ValueError, match="DL 1269 art. 99"):
        check(row(expected_sources="DL 1269 art. 99"), "x", "x", [], [], "full", CORPUS)


def test_out_of_scope_needs_no_coverage_and_no_citation():
    r = row(type="out_of_scope", must_say="no cubren")
    ok = check(r, "Los documentos no cubren esta pregunta.", "Los documentos no cubren esta pregunta.",
               CORPUS, [], "none", CORPUS)
    assert ok.failed() == [] and ok.retrieval_recall is None
    cited = check(r, "Los documentos no cubren esta pregunta.", "Los documentos no cubren esta pregunta.",
                  CORPUS, [CORPUS[0]], "none", CORPUS)
    assert cited.failed() == ["coverage"]


def test_partial_row_expects_partial_coverage():
    c = check(row(type="partial"), "x", "x", [], [], "full", CORPUS)
    assert c.coverage_expected == "partial" and "coverage" in c.failed()


@pytest.mark.parametrize("term, text, found", [
    ("1 %", "pagan el 1% de sus ingresos", True),           # spaces are ignored (eval/README.md)
    ("1,0%", "pagan el 1,0 % de sus ingresos", True),
    ("10 %", "una tasa del 10%", True),
    ("5 350", "la UIT es S/ 5350", True),
    ("1 %", "una tasa del 21%", False),                      # still from a word start
    ("1 %", "una tasa del 1,5%", False),
])
def test_spaces_are_ignored(term, text, found):
    assert term_found(term, text) is found
