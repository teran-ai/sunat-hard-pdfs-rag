"""Bounded post-OCR corrections. Off by default (config.OCR_FIX_DEGREE); adopting one needs approval.

Tesseract reads the degree sign of "artículo 85°" as "9" or "%" ("859", "78%"). Three general rules, on OCR output only:
- a number that follows "artículo(s)" or "art." and ends in 9 or %, at the end of the token. A "0" (read for "°" in
  "500") is left alone there: it cannot be told apart from a real 0;
- the second number of "artículos 78° y 849": when the first has its ° (or a % read for it), the second ends in °, so a final 9, 0 or % is it, if what is left is above the first (a list goes up:
  "78° y 79" stays);
- "N9" before a space and a number is "N°" ("N9 1269").
Rule for every rule: on the text of the digital originals it must change nothing.
"""
import re
from collections import Counter

_END = r"(?=[\s,;:)\-]|\.(?!\d)|$)"
_DEGREE_AFTER_ARTICLE = re.compile(
    r"(?P<lead>\b(?:[Aa]rt[íi]culos?|ART[ÍI]CULOS?|[Aa]rt\.)\s+)(?P<num>\d{1,3})[9%]" + _END
)
_SECOND_OF_PLURAL = re.compile(
    r"(?P<lead>\b(?:[Aa]rt[íi]culos|ART[ÍI]CULOS)\s+(?P<first>\d{1,3})[°º%]\s+y\s+)(?P<num>\d{1,3})[90%]" + _END
)
_NUMBER_SIGN = re.compile(r"(?P<lead>)\bN(?P<num>)9(?=\s+\d)")
_RULES = ((_DEGREE_AFTER_ARTICLE, "{num}°"), (_SECOND_OF_PLURAL, "{num}°"), (_NUMBER_SIGN, "N°"))


def _passes(text: str) -> tuple[str, list[tuple[str, str]]]:
    """The rules applied one after the other, each on the output of the one before (the plural rule needs the degree
    of the first article, which the first rule may have restored: "789 y 840" -> "78° y 840" -> "78° y 84°").
    Returns the fixed text and every replacement as (as read, fixed)."""
    done: list[tuple[str, str]] = []
    for rx, fmt in _RULES:
        out, pos = [], 0
        for m in rx.finditer(text):
            if rx is _SECOND_OF_PLURAL and int(m.group("num")) <= int(m.group("first")):
                continue
            start, fixed = m.start() + len(m.group("lead")), fmt.format(num=m.group("num"))
            out += [text[pos:start], fixed]
            done.append((text[start:m.end()], fixed))
            pos = m.end()
        text = "".join(out) + text[pos:]
    return text, done


def fix_degree_after_article(text: str) -> tuple[str, int]:
    """Text with "artículo 859" -> "artículo 85°" (and the other rules), and the number of replacements made."""
    fixed, done = _passes(text)
    return fixed, len(done)


def degree_fix_replacements(text: str) -> list[tuple[str, str]]:
    """What fix_degree_after_article would replace, as (as read, fixed): ("859", "85°"), ("N9", "N°"), rule by rule.
    Read-only: used to check each replacement against a reference text."""
    return _passes(text)[1]


_ARTICLE_RX = re.compile(r"\b(?:[Aa]rt[íi]culos?|ART[ÍI]CULOS?|[Aa]rt\.)\s+(\d{1,4})([°º])?")
_PLURAL_RX = re.compile(r"\b(?:[Aa]rt[íi]culos|ART[ÍI]CULOS)\s+\d{1,3}[°º]\s+y\s+(\d{1,4})([°º])?")
_NUMBER_SIGN_RX = re.compile(r"\bN([°º9])\s+\d")


def classify_degree_fixes(replacements: list[tuple[str, str]], reference: str) -> Counter:
    """Each replacement checked against the digital original of the same document:
    correctas (the original has "artículo 85°" / "N° 1"), falsas (it has a real "artículo 119" without °),
    indeterminadas."""
    articles = Counter((n, bool(deg)) for rx in (_ARTICLE_RX, _PLURAL_RX) for n, deg in rx.findall(reference))
    signs = Counter("9" if s == "9" else "°" for s in _NUMBER_SIGN_RX.findall(reference))
    out = Counter()
    for read, fixed in replacements:
        if fixed == "N°":
            out["correctas" if signs["°"] else "falsas" if signs["9"] else "indeterminadas"] += 1
        elif articles[(fixed[:-1], True)]:
            out["correctas"] += 1
        elif read[-1] in "90" and articles[(read, False)]:
            out["falsas"] += 1
        else:
            out["indeterminadas"] += 1
    return out
