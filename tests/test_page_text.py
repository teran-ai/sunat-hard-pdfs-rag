import pdfplumber
import pytest

from src import config
from src.columns import regions
from src.page_text import ocr_lines, page_lines, table_region
from src.tables import data_tables, table_context
from tests.pdfs import grid, make_pdf

needs_tokenizer = pytest.mark.skipif(not config.TOKENIZER_PATH.exists(), reason="run scripts.download_tokenizer")
CELLS = [("Digito", "Fecha"), ("0", "27 de mayo de 2026"), ("1", "28 de mayo de 2026")]


def table_texts(x0, top, widths=(60, 120), h=18):
    out = []
    for r, row in enumerate(CELLS):
        x = x0
        for w, text in zip(widths, row):
            out.append((x + 3, top + r * h + 4, text))
            x += w
    return out


@pytest.fixture
def single(tmp_path):
    texts = [(40, 100, "Parrafo anterior que no es la intro."),
             (40, 140, "Los sujetos presentan la declaracion de acuerdo"),
             (40, 152, "con el siguiente cronograma:"),
             *table_texts(40, 175),
             (40, 260, "Texto despues de la tabla.")]
    return make_pdf(tmp_path / "single.pdf", texts, grid(40, 175, (60, 120), 18, 3))


@pytest.fixture
def columns(tmp_path):
    """Two columns, a table in the left one, and a full-width framed notice at the bottom."""
    texts = [(40, 40, "NORMAS LEGALES cabecera"),
             (40, 100, "Izquierda: el texto llega hasta el canal, cronograma:"),
             *table_texts(40, 120, (50, 120)),
             (40, 200, "Izquierda despues, una linea que llena la columna."),
             (330, 100, "Derecha linea uno."), (330, 200, "Derecha linea dos."),
             (60, 640, "Aviso del diario a todo el ancho de la pagina, que cruza el canal central"),
             (60, 660, "y no es parte de la norma.")]
    rects = grid(40, 120, (50, 120), 18, 3) + [(40, 620, 572, 700)]
    return make_pdf(tmp_path / "cols.pdf", texts, rects)


def cell_lines(lines):
    return [ln.text for ln in lines if "de mayo de 2026" in ln.text or ln.text.startswith("Digito")]


def test_the_table_is_taken_out_of_the_text_and_the_paragraphs_stay(single):
    with pdfplumber.open(single) as pdf:
        page = pdf.pages[0]
        tables = data_tables(page)
        assert len(tables) == 1 and tables[0].rows[1] == ["0", "27 de mayo de 2026"]
        with_table = page_lines(page)
        lines = page_lines(page, tables=tables)
    assert cell_lines(with_table) and not cell_lines(lines)
    assert [ln.text for ln in lines] == ["Parrafo anterior que no es la intro.",
                                         "Los sujetos presentan la declaracion de acuerdo",
                                         "con el siguiente cronograma:", "Texto despues de la tabla."]


@needs_tokenizer
def test_the_intro_of_the_table_is_found_above_it(single):
    with pdfplumber.open(single) as pdf:
        page = pdf.pages[0]
        [table] = data_tables(page)
        lines = page_lines(page, tables=[table])
    before = [ln for ln in lines if ln.bottom <= table.bbox[1]]
    context, source, _ = table_context(table, before)
    assert source == "above"
    assert context == "Los sujetos presentan la declaracion de acuerdo con el siguiente cronograma:"


def test_with_columns_the_table_leaves_its_column_and_the_other_column_is_intact(columns):
    with pdfplumber.open(columns) as pdf:
        page = pdf.pages[0]
        tables = data_tables(page)
        regs = regions(page)
        lines = page_lines(page, "columns", tables, skip_boxes=True)
    kinds = [r.kind for r in regs]
    assert kinds == ["header", "column", "column", "box"]    # the box does not hide the gutter
    assert regs[table_region(tables[0], regs)].bbox[0] == 0.0  # left column
    assert not cell_lines(lines)
    assert [ln.text for ln in lines] == ["NORMAS LEGALES cabecera",
                                         "Izquierda: el texto llega hasta el canal, cronograma:",
                                         "Izquierda despues, una linea que llena la columna.", "Derecha linea uno.", "Derecha linea dos."]


def test_the_box_is_read_after_the_columns_when_kept(columns):
    with pdfplumber.open(columns) as pdf:
        lines = page_lines(pdf.pages[0], "columns")
    assert lines[-2].text.startswith("Aviso del diario") and lines[-2].region == 3


def test_ocr_text_keeps_blank_lines_as_paragraph_breaks():
    assert [ln.text for ln in ocr_lines("Artículo 1.- Objeto\n\nTexto", 2)] == ["Artículo 1.- Objeto", "", "Texto"]
