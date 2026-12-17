"""Two-column lists of definitions, with invented text."""
import pdfplumber

from src.page_text import page_lines
from tests.pdfs import make_pdf


def read(tmp_path, texts):
    with pdfplumber.open(make_pdf(tmp_path / "d.pdf", texts)) as pdf:
        return [ln.text for ln in page_lines(pdf.pages[0])]


def entry(top, letter, term, definition):
    return [(40, top, letter), (60, top, term), (190, top, ":"), (200, top, definition)]


def test_the_second_line_of_a_term_goes_back_to_its_term(tmp_path):
    lines = read(tmp_path, [*entry(100, "a.", "Registro de", "Al padron aprobado mediante la Resolucion"),
                            (60, 112, "Empresas"), (200, 112, "N 12-2001 y sus normas"), (200, 124, "modificatorias."),
                            *entry(140, "b.", "Codigo", "Al texto vigente.")])
    assert lines == ["a. Registro de Empresas : Al padron aprobado mediante la Resolucion", "N 12-2001 y sus normas",
                     "modificatorias.", "b. Codigo : Al texto vigente."]


def test_a_term_of_three_lines(tmp_path):
    lines = read(tmp_path, [*entry(100, "a.", "Registro", "Al padron"), (60, 112, "de Empresas"), (200, 112, "aprobado"),
                            (60, 124, "Nuevas"), (200, 124, "por ley.")])
    assert lines == ["a. Registro de Empresas Nuevas : Al padron", "aprobado", "por ley."]


def test_the_number_of_the_source_is_not_corrected(tmp_path):
    lines = read(tmp_path, [*entry(100, "a.", "Ley", "Al Decreto N 1232001-XX"), (200, 112, "y normas.")])
    assert lines == ["a. Ley : Al Decreto N 1232001-XX", "y normas."]


def test_other_lines_are_left_alone(tmp_path):
    below = [*entry(100, "a.", "Codigo", "Al texto vigente."), (40, 130, "Articulo 3.- Un parrafo que cruza las dos columnas."),
             (60, 142, "Importe"), (200, 142, "Tasa")]                       # no longer next to an entry
    assert read(tmp_path, below) == ["a. Codigo : Al texto vigente.", "Articulo 3.- Un parrafo que cruza las dos columnas.",
                                     "Importe Tasa"]
    prose = [(40, 100, "Ejemplo: el pago es mensual"), (40, 112, "Importe"), (81, 112, "Tasa")]   # a colon in prose
    assert read(tmp_path, prose) == ["Ejemplo: el pago es mensual", "Importe Tasa"]
    items = [*entry(100, "a.", "Codigo", "Al texto vigente."), (40, 112, "b."), (60, 112, "Ley"), (200, 112, "A la ley.")]
    assert read(tmp_path, items)[1] == "b. Ley A la ley."                    # the next item is not part of the term
