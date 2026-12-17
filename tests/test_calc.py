"""Calculation by code (src/calc.py). Invented amounts and questions; parameters as in the corpus (UIT 2025 = 5 350)."""
from decimal import Decimal as D

import pytest

from src.calc import (PARAMS, RATE_SOURCES, Param, Source, asks_rates, block, detect, impuesto_anual_rmt, money,
                      param_ids, param_problems, parse_amount, pinned_ids, resolve, source_problems,
                      total_in, uit_a_soles)

CITE = {"cartilla-2025-0001": "(Cartilla, p. 3)", "dl1269-0007": "(D. Leg. 1269, p. 4)"}
IDS = {"uit_2025": "cartilla-2025-0001", "tramo_uit": "dl1269-0007", "tasa_tramo": "dl1269-0007",
       "tasa_exceso": "dl1269-0007"}


# ---------- the scale: 10 % up to 15 UIT (S/ 80 250), 29,5 % of the excess ----------

def test_within_the_first_bracket_only_10_percent():
    t = impuesto_anual_rmt(D("42000"))
    assert (t.impuesto_1, t.base_2, t.impuesto_2, t.total) == (D("4200.00"), D("0"), D("0.00"), D("4200.00"))


def test_exactly_at_15_uit_nothing_goes_to_the_second_bracket():
    t = impuesto_anual_rmt(D("80250"))
    assert t.tramo == D("80250.00") and t.base_2 == D("0") and t.total == D("8025.00")


def test_above_15_uit_the_excess_pays_29_5_percent():
    t = impuesto_anual_rmt(D("120000"))                  # 8 025 + 29,5 % of 39 750 = 8 025 + 11 726,25
    assert (t.base_2, t.impuesto_2, t.total) == (D("39750.00"), D("11726.25"), D("19751.25"))


def test_cents_are_rounded_half_up_and_zero_income_pays_zero():
    assert impuesto_anual_rmt(D("80250.03")).impuesto_2 == D("0.01")       # 0,03 × 29,5 % = 0,00885
    assert impuesto_anual_rmt(D("0")).total == D("0.00")


def test_uit_to_soles():
    assert uit_a_soles(D("300")) == D("1605000.00")


# ---------- amounts in Peruvian format ----------

@pytest.mark.parametrize("text, value", [
    ("S/ 95,400.50", D("95400.50")), ("S/ 1,234,567.89", D("1234567.89")), ("S/ 87 300", D("87300")),
    ("87,300", D("87300")), ("87.300,75", D("87300.75")), ("S/100000", D("100000")), ("S/. 2 500,5", D("2500.5")),
])
def test_peruvian_amounts_are_parsed(text, value):
    assert parse_amount(text) == value


def test_money_writes_spaces_for_thousands_and_a_decimal_comma():
    assert money(D("19751.25")) == "S/ 19 751,25" and money(D("4200")) == "S/ 4 200,00"


# ---------- detector (invented paraphrases, written before any run) ----------

@pytest.mark.parametrize("question, value", [
    ("Mi renta neta del 2025 fue S/ 95,400.50 en el RMT, ¿cuál es mi impuesto anual?", D("95400.50")),
    ("¿Cuánto pago de impuesto si mi renta neta es de S/ 87 300?", D("87300")),
    ("Con una renta neta de 60,000 soles, ¿cuánto es la renta anual a pagar?", D("60000")),
])
def test_the_detector_fires_on_a_net_income_with_one_amount(question, value):
    assert detect(question) == value


@pytest.mark.parametrize("question", [
    "Vendí S/ 300 000 en 2025 en el RMT, ¿cuánto pago de impuesto anual?",          # sales, not net income
    "Mis ingresos fueron S/ 250,000, ¿cuál es mi impuesto anual?",                   # income, not net income
    "¿Cuánto pago de impuesto anual en el RMT sobre mi renta neta?",                 # no amount
    "Mi renta neta fue S/ 50 000 y la de mi socio S/ 70 000, ¿cuánto impuesto anual pagamos?",   # two amounts
    "Tuve S/ 90 000 de renta neta en 2024, ¿cuánto pago de impuesto anual?",         # another year
    "En el Régimen General, con renta neta de S/ 90 000, ¿cuál es el impuesto anual?",   # another regime
    "¿Hasta cuándo declaro la Renta Anual 2025 si mi RUC termina en 3?",              # not a calculation
])
def test_the_detector_does_not_fire(question):
    assert detect(question) is None


# ---------- block and checks ----------

def test_the_block_carries_every_step_with_its_citation_and_ends_in_a_blank_line():
    text, sources, total = block("¿Cuánto pago de impuesto anual con renta neta de S/ 120,000?", CITE, IDS)
    assert total == "S/ 19 751,25" and sources == ["cartilla-2025-0001", "dl1269-0007"]
    assert text.startswith("# CÁLCULO HECHO POR CÓDIGO\n") and text.endswith("\n\n")
    for piece in ("S/ 5 350,00 (Cartilla, p. 3)", "S/ 80 250,00 (D. Leg. 1269, p. 4)", "10 % de S/ 80 250,00",
                  "29,5 % del exceso, S/ 39 750,00 = S/ 11 726,25", "Impuesto anual: S/ 19 751,25"):
        assert piece in text
    assert block("¿Qué regímenes hay?", CITE, IDS) == ("", [], "")


def test_the_total_is_found_in_the_answer_whatever_the_separators():
    assert total_in("Pagas S/ 19,751.25 (D. Leg. 1269, p. 4).", "S/ 19 751,25")
    assert total_in("Pagas S/ 19751", "S/ 19 751,25") and not total_in("Pagas S/ 8 025", "S/ 19 751,25")


def test_each_parameter_resolves_by_reference_to_the_one_chunk_that_carries_its_value():
    uit = _chunk("cart-a", "cartilla-2025", 3, "Cartilla > 1. GENERALIDADES", "Unidad Impositiva Tributaria: S/ 5 350.")
    other = _chunk("cart-b", "cartilla-2025", 3, "Cartilla > 1. GENERALIDADES", "La UIT sirve de referencia.")
    scale = _chunk("dl-x", "dl1269", 4, "D. Leg. > Artículo 5.- Tasa", "| Hasta 15 UIT | 10% |\n| Más de 15 UIT | 29,50% |")
    corpus = [uit, other, scale]
    assert set(PARAMS) == {"uit_2025", "tramo_uit", "tasa_tramo", "tasa_exceso"}
    assert param_problems(corpus) == []
    assert param_ids(corpus) == {"uit_2025": "cart-a", "tramo_uit": "dl-x", "tasa_tramo": "dl-x", "tasa_exceso": "dl-x"}
    moved = [{**uit, "chunk_id": "cart-z"}, other, scale]                      # the chunking changes: it follows
    assert param_ids(moved)["uit_2025"] == "cart-z"


def test_a_parameter_whose_value_is_gone_or_twice_is_reported():
    uit = _chunk("cart-a", "cartilla-2025", 3, "Cartilla > 1", "UIT: S/ 5 350.")
    scale = _chunk("dl-x", "dl1269", 4, "D. Leg. > Artículo 5.- Tasa", "| Hasta 15 UIT | 10% |\n| Más de 15 UIT | 29,50% |")
    gone = [{**uit, "text": "UIT: S/ 5 150."}, scale]
    twice = [uit, {**uit, "chunk_id": "cart-b"}, scale]
    other_page = [{**uit, "page_start": 4, "page_end": 4}, scale]
    assert [p.split(" (")[1] for p in param_problems(gone)] == ["0 chunks)"]
    assert [p.split(" (")[1] for p in param_problems(twice)] == ["2 chunks)"]
    assert [p.split(":")[0] for p in param_problems(other_page)] == ["uit_2025"]
    with pytest.raises(ValueError):
        param_ids([scale])
    one = {"uit": Param(D("5350"), Source("Cartilla 2025 p. 3", r"S/\s*5\s?350\b"))}
    assert param_problems([uit], one) == []


# ---------- phase 2a: pinned sources of the rates ----------

def _chunk(cid, doc_id, page, route, text):
    return {"chunk_id": cid, "doc_id": doc_id, "page_start": page, "page_end": page, "route": route, "text": text}


CORPUS = [
    _chunk("carpeta-a", "carpeta-rmt", 3, "Carpeta > 2.1 TASAS", "| Hasta 300 UIT | 1% |"),
    _chunk("carpeta-b", "carpeta-rmt", 3, "Carpeta > 2.1 TASAS", "| Hasta 15 UIT | 10% |\n| Más de 15 UIT | 29,50% |"),
    _chunk("carpeta-c", "carpeta-rmt", 3, "Carpeta > 2.1 TASAS", "Las tasas del impuesto son las siguientes."),
    _chunk("carpeta-d", "carpeta-rmt", 4, "Carpeta > 2.2", "| Hasta 15 UIT | 10% |"),          # another page
    _chunk("dl-a", "dl1269", 4, "D. Leg. > Artículo 5.- Tasa", "La tasa del impuesto es:"),
    _chunk("dl-b", "dl1269", 4, "D. Leg. > Artículo 5.- Tasa", "| Hasta 15 UIT | 10% |"),
    _chunk("dl-c", "dl1269", 4, "D. Leg. > Artículo 15.- Otro", "| Hasta 15 UIT | 10% |"),     # art. 15, not art. 5
]


def test_each_source_resolves_by_reference_to_the_one_chunk_that_carries_its_figure():
    assert [[c["chunk_id"] for c in resolve(s, CORPUS)] for s in RATE_SOURCES] == [["carpeta-b"], ["dl-b"], ["carpeta-a"]]
    assert source_problems(CORPUS) == [] and pinned_ids(CORPUS) == ["carpeta-b", "dl-b", "carpeta-a"]


def test_a_source_that_follows_its_figure_to_another_chunk_still_resolves():
    moved = [c for c in CORPUS if c["chunk_id"] != "carpeta-b"] + [
        _chunk("carpeta-z", "carpeta-rmt", 3, "Carpeta > 2.1 TASAS", "| Hasta 15 UIT | 10% |")]
    assert pinned_ids(moved) == ["carpeta-z", "dl-b", "carpeta-a"]


def test_a_source_with_no_chunk_or_two_chunks_with_its_figure_fails():
    gone = [c for c in CORPUS if c["chunk_id"] != "carpeta-a"]
    twice = CORPUS + [_chunk("dl-d", "dl1269", 4, "D. Leg. > Artículo 5.- Tasa", "| Hasta 15 UIT | 10% |")]
    assert source_problems(gone) == ["Carpeta RMT p. 3 (0 chunks)"]
    assert source_problems(twice) == ["DL 1269 art. 5 (2 chunks)"]
    with pytest.raises(ValueError):
        pinned_ids(twice)
    assert source_problems([], (Source("Revista X p. 1", r"."),)) == ["Revista X p. 1 (0 chunks)"]


@pytest.mark.parametrize("question", [
    "Abrí mi negocio en el RMT, ¿cuánto pago de impuesto a la SUNAT?",
    "¿Qué porcentaje de mi utilidad le pago a la SUNAT?",
    "¿Qué tasa de impuesto a la renta tiene el RMT?",
    "¿Cuánto se paga de renta cada mes en el Régimen MYPE?",
])
def test_phase_2a_fires_on_the_rates_with_no_amount(question):
    assert asks_rates(question) and detect(question) is None


@pytest.mark.parametrize("question", [
    "Tuve S/ 90 000 de renta neta en 2025 en el RMT, ¿cuánto pago de impuesto anual?",   # an amount: phase 1
    "Vendí S/ 300 000 en el RMT, ¿cuánto pago a la SUNAT?",                              # an amount of sales
    "Este año pasaré las 300 UIT, ¿cambia lo que pago cada mes?",                       # no rate asked
    "¿Hasta cuándo pago la renta anual si mi RUC termina en 3?",                         # a deadline
    "¿Puedo suspender mis pagos a cuenta? ¿Cuánto pago entonces a la SUNAT?",            # suspension
    "¿Qué porcentaje de las compras de laptops puedo depreciar?",                        # depreciation
    "En el Régimen General, ¿qué tasa de impuesto pago?",                                # another regime
    "¿Cuánto vale la UIT en 2025?",                                                      # not a rate
])
def test_phase_2a_does_not_fire(question):
    assert not asks_rates(question)
