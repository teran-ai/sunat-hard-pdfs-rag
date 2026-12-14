"""Text-quality metrics of an extraction (OCR) against a reference text: CER, WER and number recall."""
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

import jiwer


def normalize_basic(text: str) -> str:
    """NFC and collapsed whitespace: measures what a reader would see."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip()


def normalize_loose(text: str) -> str:
    """Also lowercase, without accents and without punctuation: measures the words, not their marks."""
    text = unicodedata.normalize("NFD", text.lower())
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def cer(reference: str, hypothesis: str) -> float | None:
    """Character error rate; None when there is no reference to measure against."""
    if not reference:
        return None
    return float(jiwer.cer(reference, hypothesis)) if hypothesis else 1.0


def wer(reference: str, hypothesis: str) -> float | None:
    if not reference:
        return None
    return float(jiwer.wer(reference, hypothesis)) if hypothesis else 1.0


# A date such as 15/02, 15-02 or 15/02/2026; written as 15-02 / 15-02-2026.
_DATE = r"\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?"
# A number whose thousands are grouped with a space, a non-breaking space, a dot or a comma: 1 000, 9,095,000.
_GROUPED = r"\d{1,3}(?:[   .,]\d{3})+(?![\d])(?:[.,]\d+(?!\d))?"
_PLAIN = r"\d+(?:[.,]\d+)?"
_NUMBER_RX = re.compile(rf"(?<![\d])(?:{_DATE}|{_GROUPED}|{_PLAIN})")


def _normalize_number(token: str) -> str:
    if re.fullmatch(_DATE, token):
        return token.replace("/", "-")
    grouped = re.fullmatch(r"(\d{1,3}(?:[   .,]\d{3})+)(?:([.,])(\d+))?", token)
    if grouped:
        integer = re.sub(r"\D", "", grouped.group(1))
        return f"{integer}.{grouped.group(3)}" if grouped.group(3) else integer
    return token.replace(",", ".")     # 29,50 and 29.50 are the same number


_DECIMAL = re.compile(r"\d+[.,]\d+")


def numbers(text: str, decimals: set[str] | None = None) -> Counter:
    """Numbers and dates of a text, normalized (1 000 = 1000, 29,50 = 29.50, 15/02 = 15-02), with their counts.

    decimals: when given, a decimal such as "0,1" only counts as a decimal if its normalized value is in the set (the
    decimals of the reference text); otherwise it is read as separate integers, "0" and "1". An OCR that drops the
    space of "0, 1" must not turn two digits into a number the reference never had.
    """
    found = Counter()
    for m in _NUMBER_RX.finditer(text):
        token = m.group(0)
        value = _normalize_number(token)
        if decimals is not None and _DECIMAL.fullmatch(token) and value not in decimals:
            found.update(re.findall(r"\d+", token))
        else:
            found[value] += 1
    return found


def decimals_of(counts: Counter) -> set[str]:
    """The decimal values (29.50, 0.5) among normalized numbers; thousands and dates are never decimals here."""
    return {k for k in counts if re.fullmatch(r"\d+\.\d+", k)}


@dataclass(frozen=True)
class NumberRecall:
    found: int
    total: int

    @property
    def recall(self) -> float | None:
        return self.found / self.total if self.total else None


def number_recall(reference: str, hypothesis: str) -> NumberRecall:
    """Share of the reference's numbers (with repetitions) that appear in the hypothesis, in any order.
    A decimal of the hypothesis counts as such only if the reference has it; otherwise its digits count apart."""
    ref = numbers(reference)
    hyp = numbers(hypothesis, decimals=decimals_of(ref))
    return NumberRecall(sum(min(n, hyp[k]) for k, n in ref.items()), sum(ref.values()))
