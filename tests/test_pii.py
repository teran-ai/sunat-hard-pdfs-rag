"""Masking of personal data (src/pii.py). Invented names and numbers only, never the real ones."""
from src.pii import NAMES, leftovers, mask, mask_table, name_column, name_key, table_names
from src.tables import to_markdown

FAKE = {("doc", 3): [(3, name_key(["Ana", "Pérez", "Quispe"]))]}


def test_a_labelled_dni_is_masked_and_keeps_its_label():
    assert mask("identificado con DNI N° 12345678.", "doc", [1]) == "identificado con DNI N° [DNI]."
    assert mask("DNI: 87654321", "doc", [1]) == "DNI: [DNI]"
    assert mask("con DNI N°\n11223344.", "doc", [1]) == "con DNI N°\n[DNI]."


def test_a_bare_eight_digit_number_is_not_touched():
    assert mask("Ingresos S/ 12345678 en total", "doc", [1]) == "Ingresos S/ 12345678 en total"


def test_a_ruc_10_is_masked_and_a_ruc_20_is_not():
    assert mask("con RUC N° 10123456789, vive", "doc", [1]) == "con RUC N° [RUC 10], vive"
    assert mask("con RUC N° 20123456789", "doc", [1]) == "con RUC N° 20123456789"


def test_a_listed_name_is_masked_only_on_its_page():
    text = "El señor Ana Pérez Quispe, con RUC"
    assert mask(text, "doc", [3], FAKE) == "El señor [NOMBRE], con RUC"
    assert mask(text, "doc", [2, 4], FAKE) == text
    assert mask(text, "other", [3], FAKE) == text


def test_a_name_split_across_lines_and_in_other_case_is_masked():
    assert mask("señor ANA Pérez\nQuispe identificado", "doc", [2, 3], FAKE) == "señor [NOMBRE] identificado"


def test_part_of_a_name_is_not_masked():
    assert mask("la señora Pérez Quispe", "doc", [3], FAKE) == "la señora Pérez Quispe"


def test_text_without_personal_data_is_unchanged_and_leftovers_count_it():
    text = "Artículo 5.- Tasa del impuesto: 10 % hasta 15 UIT."
    assert mask(text, "doc", [3], FAKE) == text and leftovers(text, "doc", [3], FAKE) == 0
    assert leftovers("DNI 12345678", "doc", [1]) == 1
    assert mask("", "doc", [1]) == "" and mask(None, "doc", [1]) is None


def test_the_list_holds_hashes_not_names():
    for targets in NAMES.values():
        for n, digest in targets:
            assert n >= 2 and len(digest) == 64 and all(ch in "0123456789abcdef" for ch in digest)


def test_the_chunk_report_lists_chunks_with_personal_data_left():
    from scripts.report_chunks import personal_data_left
    base = {"route": "R", "doc_id": "doc", "page_start": 1, "page_end": 1}
    chunks = [dict(base, chunk_id="a", text="DNI N° [DNI]"), dict(base, chunk_id="b", text="RUC 10123456789"),
              dict(base, chunk_id="c", text="x", context="DNI 12345678"),
              dict(base, chunk_id="d", text="x", table_rows=[["RUC", "10987654321"]])]
    assert personal_data_left(chunks) == ["b", "c", "d"]


SCHEDULE = [["Fecha", "Nombres y apellidos del trabajador", "Importe S/"],
            ["02.01.2025", "Rosa Lima", "40.00"], ["03.01.2025", "Tito Arce Vega Pino", "25.00"],
            ["04.01.2025", "Rosa Lima", "40.00"], ["", "TOTALES", "105.00"]]


def _chunk_text(rows, head="Ejemplo: la empresa Rosa Lima Servicios SAC registró gastos."):
    return "\n".join([head, ""] + to_markdown(rows))


def test_every_cell_below_a_names_header_is_masked_in_rows_and_text_but_not_the_totals():
    text, rows = mask_table(_chunk_text(SCHEDULE), SCHEDULE)
    assert [r[1] for r in rows] == ["Nombres y apellidos del trabajador", "[NOMBRE]", "[NOMBRE]", "[NOMBRE]", "TOTALES"]
    assert "| [NOMBRE] |" in text and "| TOTALES |" in text
    assert "Tito Arce" not in text and "| Rosa Lima |" not in text
    # the same words outside the table cells are not touched
    assert text.startswith("Ejemplo: la empresa Rosa Lima Servicios SAC")
    assert table_names(rows) == [] and table_names(SCHEDULE) == ["Rosa Lima", "Tito Arce Vega Pino", "Rosa Lima"]


def test_apellidos_y_nombres_in_singular_or_capitals_is_also_a_names_column():
    for head in ("Apellidos y nombres", "APELLIDO Y NOMBRE"):
        rows = [["N°", head, "Monto"], ["1", "Luis Soto", "10"], ["2", "Eva Ruiz", "20"]]
        assert name_column(rows) == 1 and [r[1] for r in mask_table(_chunk_text(rows), rows)[1][1:]] == ["[NOMBRE]"] * 2


def test_a_table_split_in_parts_masks_the_names_each_part_shows():
    md = to_markdown(SCHEDULE)
    part2 = "\n".join(["(parte 2)", ""] + md[:2] + md[4:])      # header repeated, only the last rows
    text, rows = mask_table(part2, SCHEDULE)
    assert "Rosa Lima" not in text and "| [NOMBRE] |" in text and "| TOTALES |" in text
    assert [r[1] for r in rows[1:4]] == ["[NOMBRE]"] * 3


def test_razon_social_and_a_label_value_form_are_not_touched():
    companies = [["RUC", "Denominación o razón social", "Importe"], ["20123456789", "Comercial Andina SAC", "10"]]
    form = [["Apellidos y nombres", "Rosa Lima"], ["DNI", "[DNI]"], ["Dirección", "Av. Sol 123"]]
    form_lower = [["Concepto", "Dato"], ["Apellidos y nombres", "Rosa Lima"], ["Cargo", "Gerente"]]
    for rows in (companies, form, form_lower):
        text = _chunk_text(rows)
        assert name_column(rows) is None and mask_table(text, rows) == (text, rows)


def test_a_table_without_a_names_column_is_unchanged():
    rows = [["Fecha", "Concepto", "Importe S/"], ["02.01.2025", "Pasajes", "40.00"]]
    text = _chunk_text(rows)
    assert mask_table(text, rows) == (text, rows)
