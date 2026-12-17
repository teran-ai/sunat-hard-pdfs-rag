from scripts.report_chunks import norm, sizes, unit_key


def test_norm_makes_both_percent_formats_equal_for_the_coverage_check():
    assert norm("29,50 %") == norm("29.5%") == "29.5%"
    assert norm("10%") == "10%" and norm("Más de 15 UIT") == "mas de 15 uit"


def test_units_are_compared_by_identifier_not_by_title_text():
    digital = "D.S. 403 > Reglamento > CAPÍTULO III DEL ACOGIMIENTO > Artículo 2.- Aplicación supletoria del reglamento"
    scan = "D.S. 403 > Reglamento > CAPÍTULO III DEL ACOGIMIENTO > Artículo 2.- Aplicación supletoria"
    assert unit_key(digital) == unit_key(scan)
    assert unit_key("X > ÚNICA.- Modificación de los artículos 78º y 84º") == unit_key("X > ÚNICA.- Modificación 849")
    assert unit_key("X > Artículo 2.- A") != unit_key("X > Artículo 3.- A")


def test_sizes_counts_chunks_over_the_reranker_limit():
    [line] = sizes([{"kind": "text", "n_tokens": 100}, {"kind": "text", "n_tokens": 590}])
    assert "2 chunks" in line and "> 512: 1" in line


def test_a_names_column_not_masked_is_personal_data_left():
    from scripts.report_chunks import personal_data_left
    base = {"doc_id": "doc", "page_start": 1, "page_end": 1, "route": "Guía", "text": "| [NOMBRE] |"}
    masked = {**base, "chunk_id": "doc-0001", "table_rows": [["Fecha", "Nombres y apellidos"], ["1", "[NOMBRE]"]]}
    left = {**base, "chunk_id": "doc-0002", "table_rows": [["Fecha", "Nombres y apellidos"], ["1", "Rosa Lima"]]}
    assert personal_data_left([masked, left]) == ["doc-0002"]
