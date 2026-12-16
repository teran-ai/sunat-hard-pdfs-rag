"""Masking of personal data (src/pii.py). Invented names and numbers only, never the real ones."""
from src.pii import NAMES, leftovers, mask, name_key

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
