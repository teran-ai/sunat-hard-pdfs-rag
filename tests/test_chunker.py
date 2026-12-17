from dataclasses import replace

import pytest

from src import config
from src.chunker import chunk_document, merge_short, paragraph_texts, parse_units, split_paragraphs
from src.corpus import DOCS, DocSpec
from src.doc_rules import NORM_HEADINGS, RULES, DocRules
from src.lines import Line
from tests.pdfs import grid, make_pages, make_pdf

needs_tokenizer = pytest.mark.skipif(not config.TOKENIZER_PATH.exists(), reason="run scripts.download_tokenizer")
NORM = DocRules("D. Leg. 1", "norm", first_part="Decreto",
                headings=((0, r"REGLAMENTO DEL DECRETO N° 1\b.*", "none", "Reglamento"), *NORM_HEADINGS))
GUIDE = DocRules("Guía", "guide", headings=((1, r"\d+\.\s+[A-Z].*", "larger"), (2, r"\d+\.\d+\s+\S.*", "caps")))


def ln(text, top=None, size=None, bold=False, page=1):
    return Line(page, text, top, None if top is None else top + (size or 10), 40, 400, size, bold)


def routes(units):
    return [" > ".join(u.route) for u in units if u.paragraphs]


def test_every_indexable_document_has_a_card():
    assert {d.num for d in DOCS if d.indexed_path} == set(RULES)


def test_norm_routes_parts_chapters_articles_and_dispositions():
    lines = [ln("DECRETO SUPREMO N° 1"), ln("Considerando."), ln("Artículo 1.- Objeto"), ln("Aprobar el reglamento."),
             ln("REGLAMENTO DEL DECRETO N° 1 QUE CREA"), ln("EL RÉGIMEN"), ln("CAPÍTULO I"),
             ln("DISPOSICIONES GENERALES"), ln("Artículo 1.- Definiciones"), ln("Se entiende por:"),
             ln("DISPOSICIONES COMPLEMENTARIAS FINALES"), ln("Primera. Vigencia"), ln("Rige desde enero.")]
    assert routes(parse_units(lines, NORM)) == [
        "D. Leg. 1 > Decreto > Introducción", "D. Leg. 1 > Decreto > Artículo 1.- Objeto",
        "D. Leg. 1 > Reglamento > CAPÍTULO I DISPOSICIONES GENERALES > Artículo 1.- Definiciones",
        "D. Leg. 1 > Reglamento > DISPOSICIONES COMPLEMENTARIAS FINALES > Primera. Vigencia"]


def test_a_reference_to_an_article_inside_a_sentence_is_not_a_heading():
    units = parse_units([ln("Artículo 1.- Objeto"), ln("según el artículo 5.- de la Ley"),
                         ln("“Artículo 65°.- Texto modificado”")], NORM)
    assert routes(units) == ["D. Leg. 1 > Decreto > Artículo 1.- Objeto"]


def test_guide_headings_need_their_style_and_caps_headings_do_not_swallow_the_body():
    lines = [ln("1. CONDICIONES", 50, 16), ln("Texto de la sección.", 80, 11),
             ln("1.1 QUIÉNES", 100, 11), ln("Las personas que cumplan.", 112, 11),
             ln("2. Esto es una lista y no un título", 140, 11)]
    units = parse_units(lines, GUIDE)
    assert routes(units) == ["Guía > 1. CONDICIONES", "Guía > 1. CONDICIONES > 1.1 QUIÉNES"]
    assert units[-1].lines()[0].text == "Las personas que cumplan."


@needs_tokenizer
def test_short_guide_sections_merge_into_the_next_but_articles_never_do():
    lines = [ln("1. UNO", 50, 16), ln("1.1 A", 60, 11), ln("Breve.", 80, 11), ln("1.2 B", 100, 11),
             ln("Otra breve.", 130, 11)]
    units = parse_units(lines, GUIDE)
    merged = merge_short(units, [paragraph_texts(u, frozenset()) for u in units], GUIDE)
    assert len(merged) == 1 and merged[0][0].route == ["Guía", "1. UNO"] and "1.2 B" in merged[0][1]   # parent
    arts = parse_units([ln("Artículo 1.- A"), ln("Breve."), ln("Artículo 2.- B"), ln("Breve.")], NORM)
    assert len(merge_short(arts, [paragraph_texts(u, frozenset()) for u in arts], NORM)) == 2


@needs_tokenizer
def test_split_keeps_paragraphs_whole_with_overlap_and_loses_nothing():
    paras = [f"Párrafo {i}: " + "palabra " * 40 for i in range(12)]
    groups = split_paragraphs(paras, budget=200, overlap=80)
    assert len(groups) > 1
    assert all(p in paras for g in groups for p in g)                  # no paragraph cut
    for prev, nxt in zip(groups, groups[1:]):
        assert nxt[0] == prev[-1]                                       # overlap: the last paragraph is repeated
    assert [p for p in paras if not any(p in g for g in groups)] == []


@needs_tokenizer
def test_a_paragraph_over_budget_alone_is_cut_between_sentences():
    para = " ".join(f"Oración número {i} con varias palabras de relleno." for i in range(60))
    groups = split_paragraphs([para], budget=120, overlap=0)
    assert len(groups) > 1 and all(g[-1].endswith(".") for g in groups)


@needs_tokenizer
def test_end_to_end_the_table_is_its_own_chunk_and_not_in_the_text(tmp_path):
    texts = [(40, 60, "Articulo 5.- Plazos"),
             (40, 80, "Los sujetos presentan la declaracion jurada anual de acuerdo con el"),
             (40, 92, "siguiente cronograma:"),
             (43, 119, "Digito"), (103, 119, "Fecha"), (43, 137, "0"), (103, 137, "27 de mayo de 2026"),
             (43, 155, "1"), (103, 155, "28 de mayo de 2026"),
             (40, 200, "Articulo 6.- Vigencia"), (40, 220, "La presente resolucion rige desde su publicacion.")]
    pdf = make_pdf(tmp_path / "rs.pdf", texts, grid(40, 115, (60, 120), 18, 3))
    spec = DocSpec(99, "rs-test", "Resolución de prueba", "indexable", "", "rs.pdf", 1, "")
    rules = DocRules("R.S. 1", "norm", headings=NORM_HEADINGS)
    chunks = chunk_document(spec, pdf, rules)
    text = [c for c in chunks if c["kind"] == "text"]
    [table] = [c for c in chunks if c["kind"] == "table"]
    assert [c["route"] for c in text] == ["R.S. 1 > Articulo 5.- Plazos", "R.S. 1 > Articulo 6.- Vigencia"]
    assert table["route"] == "R.S. 1 > Articulo 5.- Plazos" and table["context_source"] == "above"
    assert table["text"].splitlines()[:3] == [
        "R.S. 1 > Articulo 5.- Plazos", "R.S. 1 (#99) · p. 1 · Tabla 1",
        "Contexto: Los sujetos presentan la declaracion jurada anual de acuerdo con el siguiente cronograma:"]
    assert "27 de mayo" not in text[0]["text"] and text[0]["tables"] == [table["chunk_id"]]
    assert all(c["text"].startswith(c["route"]) for c in chunks)


@needs_tokenizer
def test_short_sections_do_not_merge_across_top_level_sections_and_tables_keep_their_own_route():
    from src.chunker import TableItem
    from src.tables import Table
    table = TableItem(Table(1, 1, (0, 0, 1, 1), [["a", "b"], ["1", "2"]]), None, "none", [["a", "b"], ["1", "2"]])
    lines = [ln("1. UNO", 50, 16), ln("Breve.", 80, 11), ln("2. DOS", 100, 16), ln("Otra breve.", 130, 11), table]
    units = parse_units(lines, GUIDE)
    merged = merge_short(units, [paragraph_texts(u, frozenset()) for u in units], GUIDE)
    assert [m[0].route for m in merged] == [["Guía", "1. UNO"], ["Guía", "2. DOS"]]
    assert table.route == ["Guía", "2. DOS"]


class FakePage:
    def __init__(self, text, image_share):
        self.text, self.images = text, [{"x0": 0, "x1": 600, "top": 0, "bottom": 800}] * (image_share > 0.5)

    def extract_text(self):
        return self.text


def test_ocr_only_for_scans_and_pages_without_a_text_layer_never_for_screenshots():
    from src.chunker import needs_ocr
    text = "Texto exacto de la capa digital de la página, más de cincuenta caracteres."
    assert not needs_ocr(FakePage(text, image_share=0.9), scanned=False)    # screenshots: keep the layer
    assert needs_ocr(FakePage("", image_share=0.0), scanned=False)
    assert needs_ocr(FakePage(text, image_share=0.0), scanned=True)


def test_an_article_title_continues_while_its_line_ends_on_a_word_that_cannot_close_a_title():
    lines = [ln("Artículo 2.- Aplicación supletoria del reglamento de la Ley del Impuesto a la"), ln("Renta"), ln(""),
             ln("En lo no previsto se aplica el reglamento."),
             ln("PRIMERA.- Pagos a cuenta de tercera categoría del"), ln("ejercicio 2017 y de los meses de enero y"),
             ln("febrero de 2017"), ln("Los sujetos del RMT que superen 300 UIT."),
             ln("Artículo 3.- Del acogimiento"), ln("Para efectos de lo dispuesto en el artículo 7.")]
    units = [u for u in parse_units(lines, NORM) if u.paragraphs]
    assert [u.heading for u in units] == [
        "Artículo 2.- Aplicación supletoria del reglamento de la Ley del Impuesto a la Renta",
        "PRIMERA.- Pagos a cuenta de tercera categoría del ejercicio 2017 y de los meses de enero y febrero de 2017",
        "Artículo 3.- Del acogimiento"]
    assert units[1].lines()[0].text == "Los sujetos del RMT que superen 300 UIT."
    assert [u.heading for u in parse_units([ln("Artículo 9.- Tasa A"), ln("Texto.")], NORM) if u.heading] == [
        "Artículo 9.- Tasa A"]                                   # a capital letter is not a preposition


ITEMS = DocRules("Guía", "guide", headings=((1, r"\d+\.\d+\s+\S.*", "caps"), (2, r"\d+\.\s+[A-Z].*", "bold")))


def test_a_guide_title_goes_on_in_another_style_up_to_two_lines():
    lines = [ln("2.6 COMPENSACIÓN DE PÉRDIDAS (artículo 50° de la Ley y artículo 29° del", 100, 11),
             ln("Reglamento)", 112, 11), ln("La Ley establece el sistema.", 124, 11),
             ln("2. Las primas de seguro del inmueble destinado por la persona", 140, 11, bold=True),
             ln("natural para vivienda (inciso c) del artículo 37° de la Ley", 152, 11),
             ln("e inciso b) del artículo 21° del Reglamento).", 164, 11),
             ln("sigue el cuerpo, que ya no es título.", 176, 11)]
    units = [u for u in parse_units(lines, ITEMS) if u.paragraphs]
    assert [u.heading for u in units] == [
        "2.6 COMPENSACIÓN DE PÉRDIDAS (artículo 50° de la Ley y artículo 29° del Reglamento)",
        "2. Las primas de seguro del inmueble destinado por la persona natural para vivienda (inciso c) del artículo"
        " 37° de la Ley e inciso b) del artículo 21° del Reglamento)."]
    assert units[1].lines()[0].text == "sigue el cuerpo, que ya no es título."


def _headings(lines, rules=ITEMS):
    return [u.heading for u in parse_units(lines, rules) if u.paragraphs]


def test_a_subsection_reference_inside_an_open_parenthesis_does_not_close_it():
    # (a) "c)" inside "(segundo párrafo …" is a reference; the next line starts with a number
    lines = [ln("4. Las cuotas del local usado por la persona", 100, 11, bold=True),
             ln("natural como oficina (segundo párrafo del inciso c) del artículo", 112, 11),
             ln("12º de la Ley e inciso d) del artículo 8º del Reglamento).(RTF N° 100-2-01)", 124, 11),
             ln("Esta deducción solo procede en parte.", 140, 11)]
    assert _headings(lines) == [
        "4. Las cuotas del local usado por la persona natural como oficina (segundo párrafo del inciso c) del"
        " artículo 12º de la Ley e inciso d) del artículo 8º del Reglamento).(RTF N° 100-2-01)"]
    # (f) "(c)" is a pair: the parenthesis closes and a line starting with a number is body
    lines = [ln("4. Las cuotas del local (c) del artículo", 100, 11, bold=True),
             ln("12º de la Ley rige desde enero.", 112, 11)]
    assert _headings(lines) == ["4. Las cuotas del local (c) del artículo"]


def test_the_last_line_of_a_guide_title_may_be_1_pt_smaller_only_inside_an_open_parenthesis():
    title = [ln("5. Las mermas de inventario,", 100, 11, bold=True),
             ln("siempre que se acrediten (inciso k) del artículo 12° de la Ley", 112, 11)]
    # (b) 1 pt smaller, parenthesis open: joins
    assert _headings(title + [ln("e inciso m) del artículo 8° del Reglamento).", 124, 10),
                              ln("Cuerpo de la sección.", 140, 11)]) == [
        "5. Las mermas de inventario, siempre que se acrediten (inciso k) del artículo 12° de la Ley"
        " e inciso m) del artículo 8° del Reglamento)."]
    # (d) 2 pt smaller: does not join
    assert _headings(title + [ln("e inciso m) del artículo 8° del Reglamento).", 124, 9)]) == [
        "5. Las mermas de inventario, siempre que se acrediten (inciso k) del artículo 12° de la Ley"]
    # (c) 1 pt smaller with no open parenthesis: does not join
    lines = [ln("5. Las mermas de inventario de la", 100, 11, bold=True),
             ln("empresa en el ejercicio", 112, 10), ln("Cuerpo.", 124, 11)]
    assert _headings(lines) == ["5. Las mermas de inventario de la"]


def test_a_guide_title_ending_in_a_comma_goes_on_even_in_capitals():
    # (e) the next line is in capitals; then its open parenthesis takes one more line
    lines = [ln("3.4 ZONAS FRANCAS DEL NORTE (ZFN) antes PARQUES DE ACOPIO, EMBALAJE,", 100, 11, bold=True),
             ln("DISTRIBUCIÓN Y SERVICIOS – PADES (Ley N° 10000, Decreto Supremo Nº 10-", 112, 11),
             ln("90-EF)", 124, 11), ln("Los PADES son organismos públicos.", 140, 11)]
    assert _headings(lines) == [
        "3.4 ZONAS FRANCAS DEL NORTE (ZFN) antes PARQUES DE ACOPIO, EMBALAJE, DISTRIBUCIÓN Y SERVICIOS – PADES"
        " (Ley N° 10000, Decreto Supremo Nº 10- 90-EF)"]


def test_a_list_item_below_a_guide_title_is_not_part_of_it():
    for item in ("a) Formulario Virtual N° 710.", "b. Formulario Virtual N° 710."):
        lines = [ln("1.4 MEDIOS Y PLAZOS PARA DECLARAR", 100, 11), ln(item, 112, 11)]
        units = [u for u in parse_units(lines, ITEMS) if u.paragraphs]
        assert [u.heading for u in units] == ["1.4 MEDIOS Y PLAZOS PARA DECLARAR"]
        assert units[0].lines()[0].text == item


def test_norm_titles_do_not_take_the_guide_rule():
    lines = [ln("Artículo 5.- Tasa del Impuesto (ver", 100, 11, bold=True), ln("anexo) y su aplicación", 112, 11),
             ln("Los contribuyentes aplican la tasa.", 124, 11)]
    units = [u for u in parse_units(lines, NORM) if u.paragraphs]
    assert [u.heading for u in units] == ["Artículo 5.- Tasa del Impuesto (ver"]
    guide = DocRules("Guía", "guide", headings=((2, r"Art[íi]culo\s+\d+\.-.*", "bold"),))
    assert [u.heading for u in parse_units(lines, guide) if u.paragraphs] == [
        "Artículo 5.- Tasa del Impuesto (ver anexo) y su aplicación"]


def test_footnotes_wait_for_the_paragraph_that_goes_on_in_the_next_page():
    from src.chunker import note_block, notes_position
    end = [ln("b) El Régimen Especial - RER[^4.3]", 700, 11, page=4)]
    nxt = [ln("Sin embargo, si estos contribuyentes", 35, 11, page=5), ln("hubiesen ingresado al RMT.", 49, 11, page=5),
           ln("1.4 MEDIOS Y PLAZOS", 103, 11, page=5)]
    assert notes_position(end, nxt) == 2                         # after the paragraph that goes on
    closed = [ln("y el 31 de diciembre de 2025.", 700, 11, page=4)]
    assert notes_position(closed, nxt) == 0                      # the page ended a sentence: right at the start
    notes = [replace(ln("[^4.3]: Regulado en el Capítulo XV", 760, 8, page=4), note=True)]
    assert [x.text for x in note_block(notes)] == ["", "[^4.3]: Regulado en el Capítulo XV", ""]


def chunk_dict(cid, route, text, kind="text", page=1, at=None, bbox=None):
    from src.tokens import count_tokens
    c = {"chunk_id": cid, "doc_id": "d", "kind": kind, "route": route, "text": f"{route}\n{text}",
         "n_tokens": count_tokens(f"{route}\n{text}"), "page_start": page, "page_end": page, "tables": []}
    if at:
        c["_at"] = at
    if bbox:
        c.update(table={"page": page, "bbox": bbox}, text=f"{route}\nTabla 1\n\n| a | b |\n| 1 | 2 |")
    return c


@needs_tokenizer
def test_a_tiny_chunk_joins_the_next_of_its_section_or_the_previous_if_last():
    from src.chunker import merge_tiny
    long = "Texto del cuerpo con varias palabras. " * 10
    out = merge_tiny([chunk_dict("d-0001", "G > A", "Nota breve."), chunk_dict("d-0002", "G > A", long),
                      chunk_dict("d-0003", "G > B", long), chunk_dict("d-0004", "G > B", "Cierre breve.")])
    assert [c["chunk_id"] for c in out] == ["d-0001", "d-0002"]
    assert out[0]["text"] == f"G > A\nNota breve.\n{long}"
    assert out[1]["text"].endswith(f"{long}\nCierre breve.")
    alone = merge_tiny([chunk_dict("d-0001", "G > Introducción", "Portada.")])
    assert len(alone) == 1                                       # nothing of its section to join


@needs_tokenizer
def test_a_tiny_text_below_a_table_goes_after_its_rows():
    from src.chunker import merge_tiny
    note = chunk_dict("d-0001", "G > A", "* Tasa referencial 29.5%", at=(15, 545.0))
    table = chunk_dict("d-0002", "G > A", "", kind="table", page=15, bbox=[36.7, 319.3, 444.2, 508.0])
    out = merge_tiny([note, table])
    assert [c["chunk_id"] for c in out] == ["d-0001"]
    assert out[0]["text"].endswith("| 1 | 2 |\n* Tasa referencial 29.5%") and "_at" not in out[0]


@needs_tokenizer
def test_a_chunk_over_two_pages_keeps_apart_the_notes_with_the_same_number(tmp_path):
    body = 11
    page1 = [(40, 60, "1. REGIMEN ESPECIAL", 16), (40, 100, "El regimen especial RER", body), (163, 100, "1", 6.4),
             (40, 114, "sigue vigente para los contribuyentes que", body),
             (40, 700, "1 Regulado en el Capitulo XV de la Ley.", 8)]
    page2 = [(40, 60, "lo eligieron durante el ejercicio.", body),
             (40, 90, "Tambien se aplica la Ley General", body), (217, 90, "1", 6.4),
             (40, 104, "a los demas contribuyentes del pais.", body),
             (40, 700, "1 Articulo 4 del Decreto Legislativo 1269.", 8)]
    pdf = make_pages(tmp_path / "guia.pdf", [page1, page2])
    spec = DocSpec(98, "guia-test", "Guía de prueba", "indexable", "", "guia.pdf", 2, "")
    rules = DocRules("Guía", "guide", headings=((1, r"\d+\.\s+[A-Z].*", "larger"),))
    [chunk] = chunk_document(spec, pdf, rules)
    assert (chunk["page_start"], chunk["page_end"]) == (1, 2)
    assert chunk["text"].splitlines()[1:] == [
        "El regimen especial RER[^1.1] sigue vigente para los contribuyentes que lo eligieron durante el ejercicio.",
        "[^1.1]: Regulado en el Capitulo XV de la Ley.",
        "Tambien se aplica la Ley General[^2.1] a los demas contribuyentes del pais.",
        "[^2.1]: Articulo 4 del Decreto Legislativo 1269."]


def test_each_part_has_the_pages_of_its_own_text():
    from src.chunker import group_pages
    texts = ["Primer párrafo en la página 3.", "Segundo párrafo de la 3 a la 4.", "Tercero en la 7.", "Cuarto en la 9."]
    pages_of = [[3, 3], [3, 4], [7], [9, 9]]
    pages, last = group_pages(texts[:2], texts, pages_of)
    assert (pages, last) == ([3, 4], 1)
    pages, last = group_pages([texts[1], "Tercero"], texts, pages_of, last)   # overlap + a piece of a paragraph
    assert (pages, last) == ([3, 4, 7], 2)
    assert group_pages([texts[3]], texts, pages_of, last)[0] == [9]
    assert group_pages(["Un título tomado por la fusión"], texts, pages_of) == ([], 0)


def test_a_bold_title_with_its_reference_in_regular_type_is_a_heading_and_list_items_never_are():
    rules = DocRules("Guía", "guide", headings=(
        (1, r"\d+\.\d+\.?\s+\S.*", "caps"), (2, r"\d+\.\d+\.\d+\.?\s+\S.*", "caps"),
        (3, r"\d+\.\s+[A-ZÁÉÍÓÚÑ].*", "bold"), (3, r"[a-z]\)\s+\S.*", "bold")))
    lines = [ln("2.3 RENTA NETA", 100, 11), ln("Texto de la renta neta.", 112, 11),
             replace(ln("2.3.2 GASTOS NO PERMITIDOS (artículo 44º de la Ley)", 140, 11), title_bold=True),
             ln("No son deducibles los gastos personales.", 152, 11),
             replace(ln("21. Arrendamiento Financiero (artículo 18º del Decreto Legislativo Nº 299)", 180, 11),
                     title_bold=True),
             ln("Los bienes se deprecian en el plazo del contrato.", 192, 11),
             ln("a) Un ítem de lista en negrita.", 220, 11, bold=True), ln("Sigue el texto.", 232, 11)]
    units = [u for u in parse_units(lines, rules) if u.paragraphs]
    assert [(u.level, u.heading) for u in units] == [
        (1, "2.3 RENTA NETA"), (2, "2.3.2 GASTOS NO PERMITIDOS (artículo 44º de la Ley)"),
        (3, "21. Arrendamiento Financiero (artículo 18º del Decreto Legislativo Nº 299)")]
    assert routes(units)[1] == "Guía > 2.3 RENTA NETA > 2.3.2 GASTOS NO PERMITIDOS (artículo 44º de la Ley)"
    assert units[-1].lines()[-2].text == "a) Un ítem de lista en negrita."            # stays in the body


def test_joined_sisters_take_their_common_parent_and_a_parent_keeps_its_route():
    from src.chunker import INTRO, merged_route
    two = ["Guía", "2. CÁLCULO"]
    assert merged_route(two + ["2.1 TASAS"], two + ["2.2 PAGOS A CUENTA"]) == two
    assert merged_route(two + ["2.3 RENTA", "2.3.2 GASTOS"], two + ["2.3 RENTA", "2.3.3 EXONERACIONES"]) == \
        two + ["2.3 RENTA"]
    assert merged_route(["Guía", "ANEXO 3"], ["Guía", "ANEXO 3", "A) BASE"]) == ["Guía", "ANEXO 3"]   # parent
    assert merged_route(two + ["2.1 TASAS"], two) == two                                            # child first
    assert merged_route(["Guía", INTRO], ["Guía", INTRO, "1. CONDICIONES"]) == ["Guía", INTRO, "1. CONDICIONES"]


def _schedule(top, first_date):
    return [(43, top + 4, "Digito"), (103, top + 4, "Fecha"), (43, top + 22, "0"), (103, top + 22, first_date),
            (43, top + 40, "1"), (103, top + 40, "otra fecha")]


@needs_tokenizer
def test_two_tables_with_the_same_header_take_their_own_far_paragraph_and_a_title_blocks_it(tmp_path):
    # Each intro ends ~38 pt above its table: beyond the 2.5-line limit of "above", so it is the above_far fallback.
    texts = [(40, 60, "Articulo 5.- Plazos"),
             (40, 80, "Los demas sujetos presentan la declaracion de acuerdo con el"),
             (40, 92, "siguiente cronograma:"),
             *_schedule(140, "26 de marzo de 2026"),
             (40, 230, "Asimismo, los sujetos de la Ley 31940 presentan la declaracion de"),
             (40, 242, "acuerdo con el siguiente cronograma:"),
             *_schedule(290, "27 de mayo de 2026"),
             (40, 400, "Articulo 6.- Otros plazos"),
             *_schedule(450, "1 de junio de 2026")]
    rects = grid(40, 140, (60, 120), 18, 3) + grid(40, 290, (60, 120), 18, 3) + grid(40, 450, (60, 120), 18, 3)
    pdf = make_pdf(tmp_path / "rs.pdf", texts, rects)
    spec = DocSpec(99, "rs-test", "Resolución de prueba", "indexable", "", "rs.pdf", 1, "")
    rules = DocRules("R.S. 1", "norm", headings=NORM_HEADINGS)
    t1, t2, t3 = sorted((c for c in chunk_document(spec, pdf, rules) if c["kind"] == "table"),
                        key=lambda c: c["table"]["index"])
    assert t1["text"].splitlines()[3] == t2["text"].splitlines()[3]            # the same header row
    assert (t1["context_source"], t2["context_source"]) == ("above_far", "above_far")
    assert t1["context"] == "Los demas sujetos presentan la declaracion de acuerdo con el siguiente cronograma:"
    assert t2["context"] == ("Asimismo, los sujetos de la Ley 31940 presentan la declaracion de acuerdo con el "
                             "siguiente cronograma:")
    assert t1["text"].splitlines()[2] == f"Contexto: {t1['context']}"
    # Table 3: the line right above it is a title (a new section): no fallback.
    assert t3["route"] == "R.S. 1 > Articulo 6.- Otros plazos" and (t3["context_source"], t3["context"]) == ("none", None)
