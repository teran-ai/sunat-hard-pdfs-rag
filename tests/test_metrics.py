from collections import Counter

import pytest

from src.metrics import cer, normalize_basic, normalize_loose, number_recall, numbers, wer


def test_normalizations():
    assert normalize_basic("  Tasa\n\n10 %\t ") == "Tasa 10 %"
    assert normalize_loose("Régimen MYPE: ¡Tributario!") == "regimen mype tributario"


def test_cer_and_wer():
    assert cer("hola mundo", "hola mundo") == 0.0
    assert cer("abcd", "abce") == pytest.approx(0.25)
    assert wer("uno dos tres cuatro", "uno dos tres cinco") == pytest.approx(0.25)
    assert cer("texto", "") == 1.0 and wer("texto", "") == 1.0
    assert cer("", "algo") is None and wer("", "algo") is None


@pytest.mark.parametrize("text, expected", [
    ("1 000 y 1000", {"1000": 2}),
    ("S/ 9,095,000 o 9.095.000", {"9095000": 2}),
    ("29,50% y 29.50%", {"29.50": 2}),
    ("vence el 15/02 o el 15-02-2026", {"15-02": 1, "15-02-2026": 1}),
    ("11° día hábil, 300 UIT", {"11": 1, "300": 1}),
    ("S/ 1 605 000,25", {"1605000.25": 1}),
])
def test_numbers_are_normalized(text, expected):
    assert numbers(text) == Counter(expected)


def test_number_recall_ignores_order_and_counts_repetitions():
    ref = "Hasta 15 UIT 10%, más de 15 UIT 29,50%; vence 15/02"
    r = number_recall(ref, "29.50 % ... 10 % hasta 15 UIT ... 15-02")
    assert (r.found, r.total) == (4, 5)          # one of the two "15" is missing
    assert r.recall == pytest.approx(0.8)
    assert number_recall("sin cifras", "1 2 3").recall is None


def test_a_decimal_counts_as_such_only_if_the_reference_has_it():
    # the OCR dropped the space of "0, 1": two digits, not the decimal 0.1
    r = number_recall("RUC 0, 1, 2 y 3", "RUC 0,1, 2y 3")
    assert (r.found, r.total) == (4, 4)
    # a real decimal of the reference still has to be read as one
    assert number_recall("tasa 29,50%", "tasa 29.50%").recall == 1
    assert number_recall("tasa 29,50%", "tasa 29 50%").recall == 0
    # without a reference, numbers() keeps the old reading
    assert numbers("0,1") == Counter({"0.1": 1})
    assert numbers("0,1", decimals=set()) == Counter({"0": 1, "1": 1})
