"""Bounded post-OCR corrections. Off by default (config.OCR_FIX_DEGREE); adopting one needs approval.

Tesseract reads the degree sign of "artículo 85°" as "9" or "%" ("859", "78%"). The fix only touches a number that
follows "artículo(s)" or "art." and ends in 9 or %, at the end of the token. A "0" (read for "°" in "500") is left
alone: it cannot be told apart from a real 0.
"""
import re

_DEGREE_AFTER_ARTICLE = re.compile(
    r"(?P<lead>\b(?:[Aa]rt[íi]culos?|ART[ÍI]CULOS?|[Aa]rt\.)\s+)(?P<num>\d{1,3})[9%](?=[\s,;:)\-]|\.(?!\d)|$)"
)


def fix_degree_after_article(text: str) -> tuple[str, int]:
    """Text with "artículo 859" -> "artículo 85°", and the number of replacements made."""
    return _DEGREE_AFTER_ARTICLE.subn(lambda m: f"{m.group('lead')}{m.group('num')}°", text)
