"""Chunk enrichment (src/enrich.py). Invented chunks and LLM outputs."""
import json

import pytest

from src import enrich as E

TEMPLATE = "Fragmento:\n{fragmento}\n"
CHUNK = {"chunk_id": "doc-0001", "text": "Guía > Tasas\n| Hasta 15 UIT | 10% |\n| Más de 15 UIT | 29,50% |"}


@pytest.mark.parametrize("raw, questions, keywords", [
    ("PREGUNTAS:\n¿Cuánto pago?\n¿Qué tasa tengo?\n¿Y si gano más?\nCLAVES: tasa | cuánto pago | ganancias",
     ["¿Cuánto pago?", "¿Qué tasa tengo?", "¿Y si gano más?"], ["tasa", "cuánto pago", "ganancias"]),
    ("PREGUNTAS: ¿A? | ¿B? | ¿C?\nCLAVES: a | b", ["¿A?", "¿B?", "¿C?"], ["a", "b"]),
    ("**PREGUNTAS:**\n1. ¿A?\n- ¿B?\n2) ¿C?\n3. ¿D?\n**CLAVES:** a | a | b", ["¿A?", "¿B?", "¿C?"], ["a", "b"]),
    ("CLAVES: " + " | ".join(f"k{i}" for i in range(10)), [], [f"k{i}" for i in range(8)]),
    ("No sé.", [], []),
])
def test_parse(raw, questions, keywords):
    assert E.parse(raw) == (questions, keywords)


@pytest.mark.parametrize("item, dropped", [
    ("¿Pago 10% si gano poco?", False),
    ("¿Pago el 29,5 % del exceso?", False),        # 29,50 in the chunk
    ("¿Cuánto es 15 UIT?", False),
    ("¿Pago 1,5% al mes?", True),                  # not in the chunk
    ("tasa del 18%", True),
    ("¿Cuánto pago?", False),                      # no figure
])
def test_an_item_with_a_figure_absent_from_the_chunk_is_dropped(item, dropped):
    assert E.unsupported(item, CHUNK["text"]) is dropped


def test_thousands_with_spaces_or_dots_match():
    assert not E.unsupported("¿Hasta S/ 1700?", "Ingresos hasta 1 700 UIT")
    assert not E.unsupported("¿Hasta 1 700?", "Ingresos hasta 1.700 UIT")
    assert not E.unsupported("¿S/ 5 350,00?", "UIT: S/ 5 350")
    assert E.unsupported("¿1,5 %?", "Hasta 15 UIT")                 # a decimal is not the integer with its digits


def test_check_moves_unsupported_items_to_dropped():
    assert E.check(["¿10%?", "¿18%?"], ["tasa", "IGV 18%"], CHUNK["text"]) == (["¿10%?"], ["tasa"], ["¿18%?", "IGV 18%"])


def test_the_cache_is_reused_and_redone_only_when_text_prompt_or_model_change(tmp_path):
    prompt = tmp_path / "p.txt"
    prompt.write_text(TEMPLATE, encoding="utf-8")
    path, calls = tmp_path / "enrichment.jsonl", []
    llm = lambda p: calls.append(p) or "PREGUNTAS: ¿Cuánto pago? | ¿Qué tasa? | ¿18%?\nCLAVES: tasa | 10%"

    first = E.enrich([CHUNK], llm, path, prompt, "m1")
    assert len(calls) == 1 and calls[0] == "Fragmento:\n" + CHUNK["text"] + "\n"
    assert first[0]["questions"] == ["¿Cuánto pago?", "¿Qué tasa?"] and first[0]["dropped"] == ["¿18%?"]
    assert json.loads(path.read_text(encoding="utf-8").splitlines()[0])["keywords"] == ["tasa", "10%"]

    E.enrich([CHUNK], llm, path, prompt, "m1")
    assert len(calls) == 1                                         # from the cache
    E.enrich([{**CHUNK, "text": CHUNK["text"] + " x"}], llm, path, prompt, "m1")
    assert len(calls) == 2                                         # the text changed
    E.enrich([{**CHUNK, "text": CHUNK["text"] + " x"}], llm, path, prompt, "m2")
    assert len(calls) == 3                                         # the model changed
    prompt.write_text(TEMPLATE + " ", encoding="utf-8")
    E.enrich([{**CHUNK, "text": CHUNK["text"] + " x"}], llm, path, prompt, "m2")
    assert len(calls) == 4                                         # the prompt changed


def test_the_cache_keeps_only_the_current_chunks(tmp_path):
    prompt = tmp_path / "p.txt"
    prompt.write_text(TEMPLATE, encoding="utf-8")
    path, llm = tmp_path / "e.jsonl", lambda p: "PREGUNTAS: ¿A?\nCLAVES: a"
    E.enrich([CHUNK, {**CHUNK, "chunk_id": "doc-0002"}], llm, path, prompt, "m")
    E.enrich([CHUNK], llm, path, prompt, "m")
    assert list(E.load_cache(path)) == ["doc-0001"]


def test_the_indexed_text_puts_the_enrichment_under_the_route():
    record = {"questions": ["¿A?", "¿B?"], "keywords": ["a", "b"]}
    assert E.indexed_text(CHUNK, record) == ("Guía > Tasas\nPreguntas: ¿A? | ¿B? · Claves: a | b\n"
                                             "| Hasta 15 UIT | 10% |\n| Más de 15 UIT | 29,50% |")


def test_the_prompt_template_has_one_slot_and_no_dev_set_question():
    from openpyxl import load_workbook
    template = E.ENRICH_PROMPT.read_text(encoding="utf-8")
    assert template.count("{fragmento}") == 1
    ws = load_workbook(E.PROMPTS_DIR.parent / "eval" / "dev-set.xlsx", read_only=True).active
    rows = list(ws.iter_rows(values_only=True))
    q = rows[0].index("question")
    assert not any(r[q] and r[q].strip() in template for r in rows[1:])


def test_the_review_sample_has_5_per_group_and_no_chunk_twice():
    from scripts.enrich import sample
    docs = ["cartilla-2025"] * 30 + ["dl1269"] * 10 + ["carpeta-rmt"] * 10
    chunks = [{"chunk_id": f"c{i}", "doc_id": d, "kind": "table" if i % 4 == 0 else "text"} for i, d in enumerate(docs)]
    got = sample(chunks)
    assert [g for g, _ in got] == ["tabla"] * 5 + ["cartilla"] * 5 + ["norma"] * 5 + ["al azar"] * 5
    assert len({c["chunk_id"] for _, c in got}) == 20 and got == sample(chunks)
    assert all(c["kind"] == "table" for g, c in got if g == "tabla")
    assert all(c["doc_id"] == "dl1269" for g, c in got if g == "norma")
