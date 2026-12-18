from openpyxl import Workbook, load_workbook
import pytest

from scripts import check_evidence as ce

# invented texts and quotes
PAGES = {1: ce.squash("El gato duerme."), 2: ce.squash("La ballena canta\nde día. Come kril."), 3: ce.squash("Fin.")}
CHUNKS = [{"doc_id": "dl1269", "page_start": 2, "page_end": 2, "route": "D. Leg. > Artículo 5.- Ballenas"},
          {"doc_id": "dl1269", "page_start": 1, "page_end": 1, "route": "D. Leg. > Artículo 1.- Gatos"}]


def state(evidence, sources="DL 1269 p. 2"):
    return ce.check_row(evidence, sources, CHUNKS, read=lambda num: PAGES)


def test_a_quote_on_the_cited_page_ignores_case_accents_and_spaces():
    assert state("#1 p. 2: «LA BALLENA cantá de dia»") == "OK"


def test_the_parts_of_a_quote_are_searched_one_by_one():
    assert state("#1 p. 2: «La ballena … come kril»") == "OK"
    assert state("#1 p. 2: «La ballena … come atún»") == "NO_ENCONTRADA"


def test_another_page_and_a_missing_quote():
    assert state("#1 p. 2: «El gato duerme»") == "OTRA_PAGINA:1"
    assert state("#1 p. 2: «El perro ladra»") == "NO_ENCONTRADA"


def test_an_article_stands_for_the_pages_of_its_chunks():
    assert state("#1 art. 5: «Come kril»", "DL 1269 art. 5") == "OK"
    assert state("#1 art. 1: «Come kril»", "DL 1269 art. 1") == "OTRA_PAGINA:2"


def test_several_quotes_give_one_state_each_unless_they_agree():
    assert state("#1 p. 2: «Come kril»; #1 p. 2: «La ballena»") == "OK"
    assert state("#1 p. 2: «Come kril»; #1 p. 1: «El gato»") == "OK; OTRA_PAGINA:1"


def test_a_column_name_in_the_label_is_not_the_quote():
    assert ce.quotes("#5 p. 1 (tabla, columna «8 y 9»): «Come kril»") == [(5, ["comekril"])]


def test_several_quotes_after_one_label_are_parts_without_their_marks():
    assert ce.quotes("#1 p. 2: «La ballena … | canta» · «Come kril»") == [(1, ["laballena", "canta", "comekril"])]


def test_evidence_without_a_readable_quote_is_not_ok_and_no_evidence_stays_empty():
    assert state("página 2, ver la tabla") == "NO_ENCONTRADA"
    assert state(None) == ""


@pytest.mark.parametrize("num", [2, 5])
def test_the_scanned_documents_are_read_from_the_digital_original(monkeypatch, num):
    opened = []

    def fake_open(path):
        opened.append(path)
        raise RuntimeError

    monkeypatch.setattr(ce.pdfplumber, "open", fake_open)
    with pytest.raises(RuntimeError):
        ce.document_pages(num)
    assert opened == [ce.by_num(num).raw_path]


def test_the_workbook_gets_the_column_once_and_keeps_the_rest(tmp_path, capsys):
    path = tmp_path / "set.xlsx"
    wb = Workbook()
    wb.active.append(["id", "expected_sources", "evidence", "verified"])
    wb.active.append([1, "DL 1269 p. 2", "#1 p. 2: «Come kril»", "CONGELADO"])
    wb.active.append([2, None, None, None])
    wb.save(path)
    for _ in range(2):
        assert ce.check_workbook(path, CHUNKS, read=lambda num: PAGES) == [("1", "OK"), ("2", "")]
    rows = list(load_workbook(path).active.iter_rows(values_only=True))
    assert rows[0] == ("id", "expected_sources", "evidence", "verified", "evidence_check")
    assert rows[1][3:] == ("CONGELADO", "OK") and rows[2][4] is None
    assert capsys.readouterr().out == ""
