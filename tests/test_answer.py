import pytest

from src import answer as answer_mod
from src.answer import (DISCLAIMER, NOT_COVERED, build_context, build_prompt, citation, cited_chunks, coverage,
                        finalize, normalize_citations, with_disclaimer)


def chunk(doc="Carpeta tributaria RMT", page_start=3, page_end=3, chunk_id="carpeta-rmt-0005", text="..."):
    return {"doc": doc, "page_start": page_start, "page_end": page_end, "chunk_id": chunk_id, "text": text,
            "doc_id": chunk_id.rsplit("-", 1)[0]}


CARPETA3 = chunk()
CARPETA31 = chunk(page_start=31, page_end=31, chunk_id="carpeta-rmt-0030")
SANCIONES = chunk(page_start=17, page_end=19, chunk_id="carpeta-rmt-0020")
DL = chunk("D. Leg. 1269", 4, 4, "dl1269-0007")


@pytest.mark.parametrize("meta, expected", [
    (CARPETA3, "(Carpeta tributaria RMT, p. 3)"),
    (SANCIONES, "(Carpeta tributaria RMT, pp. 17-19)"),
    (chunk("R.S. 281-2022/SUNAT, Anexo 1", 1, 1, "rs281-a1-0001"), "(R.S. 281-2022/SUNAT, Anexo 1, p. 1)"),
])
def test_citation_is_the_document_and_its_pages(meta, expected):
    assert citation(meta) == expected


# --- coverage: nothing relevant vs partially covered ------------------------------------------------

def test_coverage_none_only_with_the_fixed_phrase_at_the_start():
    assert coverage(NOT_COVERED) == "none"


def test_coverage_partial_answers_a_part_and_names_what_is_missing():
    text = "Debe acogerse al RMT (D. Leg. 1269, p. 4).\nLos documentos no cubren: cuánto invertir."
    assert coverage(text) == "partial"


def test_coverage_full_answer():
    assert coverage("La tasa es 1 % (Carpeta tributaria RMT, p. 3).") == "full"


def test_partial_is_not_confused_with_none_and_vice_versa():
    assert coverage("Los documentos no cubren: el costo.") == "partial"     # colon form = partial
    assert coverage("Texto (Carpeta tributaria RMT, p. 3). " + NOT_COVERED) == "full"   # not at start


# --- context -----------------------------------------------------------------------------------------

def test_context_gives_each_chunk_a_label_its_citation_and_its_text():
    ctx = build_context([dict(CARPETA3, text="Hasta 300 UIT | 1%"), dict(DL, text="Artículo 5")])
    assert ctx.startswith('[A] CITA: (Carpeta tributaria RMT, p. 3)\nTEXTO:\n"""\nHasta 300 UIT | 1%\n"""')
    assert '[B] CITA: (D. Leg. 1269, p. 4)' in ctx
    assert "ÁMBITO" not in ctx and "VIGENCIA" not in ctx and "NOTA" not in ctx


def test_prompt_fills_the_context_and_the_question_and_has_no_rules_of_the_old_corpus():
    p = build_prompt("¿Cuánto pago?", [CARPETA3])
    assert "(Carpeta tributaria RMT, p. 3)" in p and p.rstrip().endswith("¿Cuánto pago?")
    assert "{contexto}" not in p and "UTP" not in p and "DEROGADO" not in p and "NOTA" not in p
    assert [line[:3] for line in p.splitlines() if line[:1].isdigit()] == [f"{n}. " for n in range(1, 9)]


# --- citations written by the LLM --------------------------------------------------------------------

def test_cited_chunks_by_exact_citation_with_dash_variants():
    assert cited_chunks("Cierre (Carpeta tributaria RMT, pp. 17–19).", [SANCIONES, CARPETA3]) == [SANCIONES]


def test_cited_chunks_grouped_citations():
    text = "Tasas (Carpeta tributaria RMT, p. 3; D. Leg. 1269, p. 4)."
    assert cited_chunks(text, [CARPETA3, DL, SANCIONES]) == [CARPETA3, DL]


def test_cited_chunks_does_not_confuse_page_numbers():
    assert cited_chunks("Ver (Carpeta tributaria RMT, p. 31).", [CARPETA3, CARPETA31]) == [CARPETA31]


def test_an_added_suffix_is_replaced_by_the_exact_citation():
    assert normalize_citations("1 % (Carpeta tributaria RMT, p. 3, Tabla 1).", [CARPETA3]) == \
        "1 % (Carpeta tributaria RMT, p. 3)."


def test_parentheses_that_are_not_context_citations_are_untouched():
    text = "El IGV (18 %) y la UIT (S/ 5 350) (Carpeta tributaria RMT)."
    assert normalize_citations(text, [CARPETA3, CARPETA31]) == text


def test_finalize_returns_the_cited_chunks_and_appends_the_disclaimer_once():
    text, cited = finalize("1 % (Carpeta tributaria RMT, p. 3).", [CARPETA3, DL])
    assert cited == [CARPETA3] and text.endswith(DISCLAIMER) and text.count(DISCLAIMER) == 1


def test_disclaimer_is_appended_once():
    once = with_disclaimer("Respuesta.")
    assert once.endswith(DISCLAIMER) and once.count(DISCLAIMER) == 1
    assert with_disclaimer(once).count(DISCLAIMER) == 1


def test_answer_keeps_the_raw_llm_text_apart_from_what_the_code_adds(monkeypatch):
    raw = "Pagas 1 % (Carpeta tributaria RMT, p. 3, tabla)."
    monkeypatch.setattr(answer_mod.search_mod, "search",
                        lambda q, k, rerank, max_per_doc, variants, extra_cap, ranking, original_weight, dense: [dict(CARPETA3), dict(DL)])
    monkeypatch.setattr(answer_mod, "call_llm", lambda prompt, num_ctx: (raw, 100))
    a = answer_mod.answer("¿Cuánto pago?")
    assert a.raw == raw and DISCLAIMER not in a.raw
    assert a.text.startswith("Pagas 1 % (Carpeta tributaria RMT, p. 3).") and a.text.endswith(DISCLAIMER)
    assert [(c["label"], c["cited"]) for c in a.retrieved] == [("A", True), ("B", False)]
    assert a.coverage == "full" and a.prompt_tokens == 100


# ---------------------------------------------------------------- multi-query (off by default)

def test_parse_variants_strips_numbering_and_bullets_and_keeps_at_most_n():
    raw = "1. Pagos a cuenta mensuales\n- Tasa del impuesto\n\n• Cuota mensual\n2) Una cuarta"
    assert answer_mod.parse_variants(raw, "¿Cuánto pago?", n=3) == \
        ["Pagos a cuenta mensuales", "Tasa del impuesto", "Cuota mensual"]


def test_parse_variants_drops_repeats_and_a_copy_of_the_question():
    raw = "¿Cuánto pago?\nTasa del impuesto\ntasa del impuesto\nCuota mensual"
    assert answer_mod.parse_variants(raw, "¿Cuánto pago?") == ["Tasa del impuesto", "Cuota mensual"]


def test_answer_with_rewrite_searches_the_question_and_its_variants(monkeypatch, tmp_path):
    prompt = tmp_path / "rewrite_es.txt"
    prompt.write_text("Reescribe: {pregunta}", encoding="utf-8")
    monkeypatch.setattr(answer_mod, "REWRITE_PROMPT", prompt)
    seen = {}

    def fake_search(q, k, rerank, max_per_doc, variants, extra_cap, ranking, original_weight, dense):
        seen.update(q=q, variants=variants)
        return [dict(CARPETA3)]
    replies = iter([("Variante uno\nVariante dos\nVariante tres", 50), ("1 % (Carpeta tributaria RMT, p. 3).", 100)])
    monkeypatch.setattr(answer_mod.search_mod, "search", fake_search)
    monkeypatch.setattr(answer_mod, "call_llm", lambda p, num_ctx=8192: next(replies))
    a = answer_mod.answer("¿Cuánto pago?", rewrite_query=True)
    assert seen == {"q": "¿Cuánto pago?", "variants": ["Variante uno", "Variante dos", "Variante tres"]}
    assert a.variants == seen["variants"] and a.t_rewrite >= 0


def test_rewrite_without_its_prompt_fails_instead_of_running_silently(monkeypatch, tmp_path):
    monkeypatch.setattr(answer_mod, "REWRITE_PROMPT", tmp_path / "missing.txt")
    with pytest.raises(FileNotFoundError):
        answer_mod.rewrite("¿Cuánto pago?")


def test_answer_without_rewrite_does_not_call_the_llm_for_variants(monkeypatch):
    calls = []
    monkeypatch.setattr(answer_mod.search_mod, "search",
                        lambda q, k, rerank, max_per_doc, variants, extra_cap, ranking, original_weight, dense: [dict(CARPETA3)])
    monkeypatch.setattr(answer_mod, "call_llm",
                        lambda p, num_ctx: calls.append(p) or ("1 % (Carpeta tributaria RMT, p. 3).", 9))
    a = answer_mod.answer("¿Cuánto pago?", rewrite_query=False)
    assert len(calls) == 1 and a.variants == []


def test_answer_passes_ranking_to_the_search_and_num_ctx_to_the_llm(monkeypatch):
    seen = {}
    monkeypatch.setattr(answer_mod.search_mod, "search",
                        lambda q, k, rerank, max_per_doc, variants, extra_cap, ranking, original_weight, dense:
                        seen.update(k=k, ranking=ranking) or [dict(CARPETA3)])
    monkeypatch.setattr(answer_mod, "call_llm", lambda p, num_ctx: seen.update(num_ctx=num_ctx) or ("x", 9))
    answer_mod.answer("¿?", k=10, ranking="rrf", num_ctx=12288)
    assert seen == {"k": 10, "ranking": "rrf", "num_ctx": 12288}
    answer_mod.answer("¿?")
    assert seen == {"k": 10, "ranking": "rerank", "num_ctx": 12288}    # defaults adopted after run A


def test_the_answer_records_the_sha256_of_the_exact_prompt(monkeypatch):
    import hashlib
    seen = {}
    monkeypatch.setattr(answer_mod.search_mod, "search",
                        lambda q, k, rerank, max_per_doc, variants, extra_cap, ranking, original_weight, dense: [dict(CARPETA3)])
    monkeypatch.setattr(answer_mod, "call_llm", lambda prompt, num_ctx: seen.update(p=prompt) or ("x", 9))
    a = answer_mod.answer("¿Cuánto pago?")
    assert a.prompt_sha256 == hashlib.sha256(seen["p"].encode("utf-8")).hexdigest()


def _uit_chunk():
    return {"chunk_id": "cartilla-2025-0001", "text": "UIT: S/ 5 350", "score": 0.0, "doc": "Cartilla",
            "page_start": 3, "page_end": 3, "route": "Cartilla > 1. GENERALIDADES", "kind": "text",
            "doc_id": "cartilla-2025"}


def _scale_chunk():
    return {**dict(DL), "chunk_id": "dl1269-0007", "route": "D. Leg. 1269 > Artículo 5.- Tasa",
            "text": "| Hasta 15 UIT | 10% |\n| Más de 15 UIT | 29,50% |"}


def test_a_calc_question_gets_the_block_and_the_missing_source_chunks(monkeypatch):
    seen = {}
    monkeypatch.setattr(answer_mod.search_mod, "search",
                        lambda q, k, rerank, max_per_doc, variants, extra_cap, ranking, original_weight, dense: [_scale_chunk()])
    monkeypatch.setattr(answer_mod.search_mod, "stored_chunks", lambda: [_uit_chunk(), _scale_chunk()])
    monkeypatch.setattr(answer_mod.search_mod, "by_ids", lambda ids: seen.update(ids=ids) or [_uit_chunk()])
    monkeypatch.setattr(answer_mod, "call_llm", lambda prompt, num_ctx: seen.update(p=prompt) or ("Pagas S/ 19 751,25.", 9))
    a = answer_mod.answer("¿Cuánto pago de impuesto anual con una renta neta de S/ 120,000?")
    assert seen["ids"] == ["cartilla-2025-0001"]                       # the scale chunk was already retrieved
    assert [c["chunk_id"] for c in a.retrieved] == ["dl1269-0007", "cartilla-2025-0001"]
    assert seen["p"].index("# CÁLCULO HECHO POR CÓDIGO") < seen["p"].index("# CONTEXTO")
    assert "Impuesto anual: S/ 19 751,25 " not in seen["p"] and "Impuesto anual: S/ 19 751,25" in seen["p"]
    assert a.calc_total == "S/ 19 751,25" and a.calc.startswith("# CÁLCULO")


def test_without_a_calculation_the_prompt_is_the_one_of_the_template_without_the_slot(monkeypatch, tmp_path):
    from src.config import PROMPT_TEMPLATE
    old = tmp_path / "old.txt"
    old.write_text(PROMPT_TEMPLATE.read_text(encoding="utf-8").replace("{calculo}", ""), encoding="utf-8")
    seen = {}
    monkeypatch.setattr(answer_mod.search_mod, "search",
                        lambda q, k, rerank, max_per_doc, variants, extra_cap, ranking, original_weight, dense: [dict(CARPETA3)])
    monkeypatch.setattr(answer_mod.search_mod, "by_ids", lambda ids: pytest.fail("no source chunks without a calculation"))
    monkeypatch.setattr(answer_mod, "call_llm", lambda prompt, num_ctx: seen.update(p=prompt) or ("x", 9))
    a = answer_mod.answer("¿Cuánto pago?")
    assert "{calculo}" in PROMPT_TEMPLATE.read_text(encoding="utf-8")
    assert seen["p"] == answer_mod.build_prompt("¿Cuánto pago?", [dict(CARPETA3)], old)
    assert a.calc == "" and a.calc_total == ""


def test_a_rates_question_with_no_amount_gets_the_pinned_sources_and_no_block(monkeypatch):
    stored = [{"chunk_id": "carpeta-rmt-0006", "doc_id": "carpeta-rmt", "page_start": 3, "page_end": 3, "doc": "Carpeta",
               "route": "Carpeta > 2.1", "kind": "table", "score": 0.0, "text": "| Hasta 15 UIT | 10% |"},
              {"chunk_id": "carpeta-rmt-0005", "doc_id": "carpeta-rmt", "page_start": 3, "page_end": 3, "doc": "Carpeta",
               "route": "Carpeta > 2.1", "kind": "table", "score": 0.0, "text": "| Hasta 300 UIT | 1% |"},
              {**_scale_chunk(), "doc_id": "dl1269", "route": "D. Leg. 1269 > Artículo 5.- Tasa"}]
    seen = {}
    monkeypatch.setattr(answer_mod.search_mod, "search",
                        lambda q, k, rerank, max_per_doc, variants, extra_cap, ranking, original_weight, dense: [dict(stored[2])])
    monkeypatch.setattr(answer_mod.search_mod, "stored_chunks", lambda: stored)
    monkeypatch.setattr(answer_mod, "call_llm", lambda prompt, num_ctx: seen.update(p=prompt) or ("x", 9))
    a = answer_mod.answer("¿Qué % de mis ganancias se va a la SUNAT?")
    assert a.pinned == ["carpeta-rmt-0006", "carpeta-rmt-0005"]              # the article was already retrieved
    assert [c["chunk_id"] for c in a.retrieved] == ["dl1269-0007", "carpeta-rmt-0006", "carpeta-rmt-0005"]
    assert "# CÁLCULO" not in seen["p"] and a.calc == ""
