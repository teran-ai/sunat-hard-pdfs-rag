import pytest

from src import config
from src.lines import Line
from src.tables import Table, context_above, far_paragraph, is_data_table, split_title_row, table_chunks, table_context, to_markdown

needs_tokenizer = pytest.mark.skipif(not config.TOKENIZER_PATH.exists(), reason="run scripts.download_tokenizer")

SCHEDULE = [["ÚLTIMO DÍGITO\nDEL RUC Y OTROS", "FECHA DE\nVENCIMIENTO"], ["0", "27 de mayo de 2026"],
            ["1", "28 de mayo de 2026"]]


def line(text, top, page=1, region=0):
    return Line(page, text, top=top, bottom=top + 10, x0=40, x1=240, size=8, region=region)


def test_markdown_joins_two_line_header_cells_and_escapes_pipes():
    md = to_markdown([*SCHEDULE, ["a|b", None]])
    assert md[0] == "| ÚLTIMO DÍGITO DEL RUC Y OTROS | FECHA DE VENCIMIENTO |"
    assert md[1] == "|---|---|"
    assert md[-1] == "| a\\|b |  |"          # None -> empty cell


def test_a_first_row_with_only_its_first_cell_is_the_title_not_data():
    title, rows = split_title_row([["Pagos a Cuenta Mensuales", None], ["Ingresos", "Tasa"], ["Hasta 300 UIT", "1%"]])
    assert title == "Pagos a Cuenta Mensuales" and rows[0] == ["Ingresos", "Tasa"]
    assert split_title_row(SCHEDULE)[0] is None


def test_one_row_or_one_column_boxes_are_not_data_tables():
    assert is_data_table(SCHEDULE)
    assert not is_data_table([["Recuadro de texto", "más texto"]])
    assert not is_data_table([["a"], ["b"], ["c"]])


@needs_tokenizer
def test_context_is_the_paragraph_right_above_in_the_same_column():
    before = [line("Artículo 5.- Plazos", 100), line("Texto de otro párrafo.", 112),
              line("Los sujetos del RMT presentan la declaración de", 140),
              line("acuerdo con el siguiente cronograma:", 151)]
    assert context_above(before, 166) == ("Los sujetos del RMT presentan la declaración de acuerdo con el siguiente "
                                          "cronograma:")
    assert context_above(before, 300) is None            # too far: not the table's intro


@needs_tokenizer
def test_two_tables_with_the_same_header_get_different_contexts():
    t1, t2 = Table(3, 1, (36, 166, 239, 300), SCHEDULE), Table(3, 2, (36, 420, 239, 560), SCHEDULE)
    c1 = table_context(t1, [line("Para los principales contribuyentes:", 150)])
    c2 = table_context(t2, [line("Para los demás contribuyentes:", 404)])
    assert c1[1] == c2[1] == "above" and c1[0] != c2[0]


@needs_tokenizer
def test_no_context_is_flagged_and_the_route_is_always_in_the_header():
    context, source, rows = table_context(Table(3, 1, (36, 166, 239, 300), SCHEDULE), [])
    assert (context, source) == (None, "none")
    [text] = table_chunks("RS 386-2025 > Artículo 5", "RS 386-2025 (#4)", Table(3, 1, (0, 0, 1, 1), SCHEDULE),
                          context, rows)
    assert text.splitlines()[:2] == ["RS 386-2025 > Artículo 5", "RS 386-2025 (#4) · p. 3 · Tabla 1"]
    assert "Contexto:" not in text


@needs_tokenizer
def test_a_long_table_is_split_by_rows_repeating_header_and_context():
    rows = [["Dígito", "Fecha"]] + [[str(i), f"{i} de junio de 2026 " + "x " * 30] for i in range(40)]
    parts = table_chunks("R > Artículo 5", "R (#4)", Table(3, 1, (0, 0, 1, 1), rows), "Intro:", rows, max_tokens=200)
    assert len(parts) > 1
    for p in parts:
        assert "(parte " in p and "Contexto: Intro:" in p and "| Dígito | Fecha |" in p
    data = [ln for p in parts for ln in p.splitlines() if ln.startswith("| ") and "Dígito" not in ln]
    assert len(data) == 40                                 # no row lost, none cut


def test_the_far_paragraph_is_only_a_fallback_and_never_across_another_table():
    intro = [line("Los sujetos presentan la declaración de acuerdo con el siguiente cronograma:", 100)]   # bottom 110
    near, far = Table(3, 1, (36, 120, 239, 200), SCHEDULE), Table(3, 2, (36, 150, 239, 230), SCHEDULE)
    assert far_paragraph(intro, near, [near]) == []                       # within the limit: that is "above"
    assert far_paragraph(intro, far, [far]) == intro                      # 40 pt away: fallback
    between = Table(3, 1, (36, 115, 239, 140), SCHEDULE)
    assert far_paragraph(intro, far, [between, far]) == []                # another table between: no fallback


def _cells(tmp_path, texts):
    """The cells of an invented 2 x 3 table on page 1."""
    import pdfplumber
    from tests.pdfs import grid, make_pdf
    from src.tables import data_tables
    with pdfplumber.open(make_pdf(tmp_path / "t.pdf", texts, grid(40, 100, [200, 200], 30, 3))) as pdf:
        [table] = data_tables(pdf.pages[0])
    return table.rows


def test_footnote_calls_are_marked_inside_the_cells_of_a_table(tmp_path):
    rows = _cells(tmp_path, [
        (50, 110, "Concepto"), (91, 110, "2", 5.8),                        # a header with its call
        (250, 110, "Ley N 12345"), (305, 110, "1", 5.8),                   # a law number followed by a call
        (50, 140, "Multa de 3"), (250, 140, "50% de 2 UIT"),               # full-size digits
        (50, 170, "Entidades sin lucro"), (138, 170, "4", 5.8), (250, 170, "10"),      # a call in a body row
    ])
    assert rows == [["Concepto[^1.2]", "Ley N 12345[^1.1]"], ["Multa de 3", "50% de 2 UIT"],
                    ["Entidades sin lucro[^1.4]", "10"]]


def test_a_table_without_calls_is_left_as_extracted(tmp_path):
    rows = _cells(tmp_path, [(50, 110, "Ingresos"), (250, 110, "Tasa"), (50, 135, "Hasta 300"), (50, 146, "UIT 2025"),
                             (250, 140, "1%"), (50, 170, "Nota 2", 5.8), (250, 170, "2", 5.8)])
    assert rows == [["Ingresos", "Tasa"], ["Hasta 300\nUIT 2025", "1%"], ["Nota 2", "2"]]   # small, but not raised
