"""Bounded post-OCR corrections. Off by default (config.OCR_FIX_DEGREE); adopting one needs approval.

Tesseract reads the degree sign of "artículo 85°" as "9" or "%" ("859", "78%"). The fix only touches a number that
follows "artículo(s)" or "art." and ends in 9 or %, at the end of the token. A "0" (read for "°" in "500") is left
alone: it cannot be told apart from a real 0.
"""
import re
from collections import Counter

_DEGREE_AFTER_ARTICLE = re.compile(
    r"(?P<lead>\b(?:[Aa]rt[íi]culos?|ART[ÍI]CULOS?|[Aa]rt\.)\s+)(?P<num>\d{1,3})[9%](?=[\s,;:)\-]|\.(?!\d)|$)"
)


def fix_degree_after_article(text: str) -> tuple[str, int]:
    """Text with "artículo 859" -> "artículo 85°", and the number of replacements made."""
    return _DEGREE_AFTER_ARTICLE.subn(lambda m: f"{m.group('lead')}{m.group('num')}°", text)


def degree_fix_replacements(text: str) -> list[tuple[str, str]]:
    """What fix_degree_after_article would replace, as (number as read, number fixed): ("859", "85°").
    Read-only: used to check each replacement against a reference text."""
    return [(m.group(0)[len(m.group("lead")):], f"{m.group('num')}°") for m in _DEGREE_AFTER_ARTICLE.finditer(text)]


_ARTICLE_RX = re.compile(r"\b(?:[Aa]rt[íi]culos?|ART[ÍI]CULOS?|[Aa]rt\.)\s+(\d{1,4})(°)?")


def classify_degree_fixes(replacements: list[tuple[str, str]], reference: str) -> Counter:
    """Each replacement checked against the digital original of the same document:
    correctas (the original has "artículo 85°"), falsas (it has a real "artículo 119" without °), indeterminadas."""
    articles = Counter((n, bool(deg)) for n, deg in _ARTICLE_RX.findall(reference))
    out = Counter()
    for read, fixed in replacements:
        if articles[(fixed[:-1], True)]:
            out["correctas"] += 1
        elif read[-1] == "9" and articles[(read, False)]:
            out["falsas"] += 1
        else:
            out["indeterminadas"] += 1
    return out
