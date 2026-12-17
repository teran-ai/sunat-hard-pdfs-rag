"""Calculation by code (src/calc.py). Invented amounts and questions; parameters as in the corpus (UIT 2025 = 5 350)."""
from decimal import Decimal as D

import pytest

from src.calc import (PARAMS, Param, block, detect, impuesto_anual_rmt, money, param_problems, parse_amount,
                      total_in, uit_a_soles)

CITE = {"cartilla-2025-0001": "(Cartilla, p. 3)", "dl1269-0007": "(D. Leg. 1269, p. 4)"}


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
    text, sources, total = block("¿Cuánto pago de impuesto anual con renta neta de S/ 120,000?", CITE)
    assert total == "S/ 19 751,25" and sources == ["cartilla-2025-0001", "dl1269-0007"]
    assert text.startswith("# CÁLCULO HECHO POR CÓDIGO\n") and text.endswith("\n\n")
    for piece in ("S/ 5 350,00 (Cartilla, p. 3)", "S/ 80 250,00 (D. Leg. 1269, p. 4)", "10 % de S/ 80 250,00",
                  "29,5 % del exceso, S/ 39 750,00 = S/ 11 726,25", "Impuesto anual: S/ 19 751,25"):
        assert piece in text
    assert block("¿Qué regímenes hay?", CITE) == ("", [], "")


def test_the_total_is_found_in_the_answer_whatever_the_separators():
    assert total_in("Pagas S/ 19,751.25 (D. Leg. 1269, p. 4).", "S/ 19 751,25")
    assert total_in("Pagas S/ 19751", "S/ 19 751,25") and not total_in("Pagas S/ 8 025", "S/ 19 751,25")


def test_a_parameter_missing_from_its_source_chunk_is_reported():
    texts = {"cartilla-2025-0001": "Unidad Impositiva Tributaria (UIT): S/ 5 350.",
             "dl1269-0007": "| Hasta 15 UIT | 10% |\n| Más de 15 UIT | 29,50% |"}
    assert param_problems(texts) == []
    assert param_problems({**texts, "cartilla-2025-0001": "UIT: S/ 5 150"}) == ["uit_2025"]
    assert param_problems({"dl1269-0007": texts["dl1269-0007"]}) == ["uit_2025"]
    assert set(PARAMS) == {"uit_2025", "tramo_uit", "tasa_tramo", "tasa_exceso"}
    assert param_problems({"x": "S/ 5 350"}, {"uit": Param(D("5350"), "x", r"S/\s*5\s?350\b")}) == []
