import pytest

from src import enrich
from src.index import METADATA_KEYS, doc_name, enriched_texts, metadata


def chunk(**kw):
    base = {"chunk_id": "carpeta-rmt-0005", "doc_id": "carpeta-rmt", "num": 6, "title": "Carpeta", "kind": "table",
            "route": "Carpeta tributaria RMT > 2. CÁLCULO", "unit": "2. CÁLCULO", "page_start": 3, "page_end": 4,
            "part": 1, "parts": 2, "n_tokens": 120, "scanned": False, "source": "pdfplumber", "text": "…",
            "tables": [], "context": "…"}
    return {**base, **kw}


def test_the_document_name_is_the_head_of_the_route():
    assert doc_name("Carpeta tributaria RMT > 2. CÁLCULO > 2.1 TASAS") == "Carpeta tributaria RMT"
    assert doc_name("R.S. 281-2022/SUNAT, Anexo 1") == "R.S. 281-2022/SUNAT, Anexo 1"


def test_metadata_keeps_scalar_fields_only_and_adds_the_document_name():
    meta = metadata(chunk())
    assert set(meta) == set(METADATA_KEYS) | {"doc"}
    assert meta["doc"] == "Carpeta tributaria RMT" and meta["kind"] == "table" and meta["page_end"] == 4
    assert all(isinstance(v, (str, int, float, bool)) for v in meta.values())   # what Chroma accepts


def test_enriched_texts_need_a_fresh_enrichment_of_every_chunk():
    template, c = "T {fragmento}", {"chunk_id": "a", "text": "Ruta\ncuerpo"}
    record = enrich.enrich_one(c, template, lambda p: "PREGUNTAS: ¿A?\nCLAVES: a")
    assert enriched_texts([c], {"a": record}, template) == ["Ruta\nPreguntas: ¿A? · Claves: a\ncuerpo"]
    for records, chunk_ in (({}, c), ({"a": record}, {**c, "text": "Ruta\notro"})):
        with pytest.raises(ValueError):
            enriched_texts([chunk_], records, template)
