"""Lists of definitions set in two columns ("term : definition"): when the term wraps, its second line shares the height
of a line of the definition, and reading the page line by line drops it in the middle of the definition."""
import re

from src.superscripts import glyphs

COLON = " : "             # these lists set the colon apart from the term; a colon in running text follows its word
ITEM = re.compile(r"^(?:\w{1,3}[.)]|\d+[.)])\s")
ALIGN = 3.0               # points: how far the start of a line may be from the start of the definition column


def _split(text: str, chars: list[dict], letters: int) -> int | None:
    """The index in chars of the glyph that comes after the first `letters` letters of the text (None if the characters
    do not match the text)."""
    if "".join(c["text"] for c in chars) != "".join(text.split()):
        return None
    n = 0
    for k, c in enumerate(chars):
        if n == letters:
            return k
        n += len(c["text"])
    return None


def _definition_x0(line: dict) -> float | None:
    """Where the definition starts in the first line of an entry."""
    head, sep, _ = line["text"].partition(COLON)
    if not sep or not head.strip():
        return None
    chars = glyphs(line["chars"])
    k = _split(line["text"], chars, len("".join(head.split())) + 1)
    return None if k is None else chars[k]["x0"]


def _term_part(line: dict, entry_x0: float, definition_x0: float) -> tuple[str, dict] | None:
    """A line with a piece of the term and a piece of the definition, as (term, definition); None for any other line.
    The definition starts at its column after a gap wider than a letter, and what comes before is not another item."""
    chars = glyphs(line["chars"])
    k = next((i for i, c in enumerate(chars) if abs(c["x0"] - definition_x0) <= ALIGN), None)
    if not k or chars[0]["x0"] < entry_x0 - ALIGN or chars[k]["x0"] - chars[k - 1]["x1"] < chars[k]["size"]:
        return None
    letters = sum(len(c["text"]) for c in chars[:k])
    if _split(line["text"], chars, letters) != k:
        return None
    cut = [i for i, ch in enumerate(line["text"]) if not ch.isspace()][letters]
    term, definition = line["text"][:cut].strip(), line["text"][cut:].strip()
    if ":" in term or ITEM.match(term + " "):
        return None
    return term, {**line, "text": definition, "chars": chars[k:], "x0": chars[k]["x0"],
                  "top": min(c["top"] for c in chars[k:]), "bottom": max(c["bottom"] for c in chars[k:])}


def join_terms(lines: list[dict]) -> list[tuple[dict, str]]:
    """The lines of a region (pdfplumber's, with their chars), each with the rest of its term: the pieces of the term
    read in the lines below, which lose them. "" for every other line."""
    out, entry, entry_x0, definition_x0 = [], None, 0.0, None
    for line in lines:
        start = _definition_x0(line)
        if start is not None:
            entry, entry_x0, definition_x0 = len(out), line["x0"], start
        elif entry is not None:
            parts = _term_part(line, entry_x0, definition_x0)
            if parts is None:
                entry = None                   # the term ends at the first line without a piece of it
            else:
                term, line = parts
                out[entry] = (out[entry][0], f"{out[entry][1]} {term}".strip())
        out.append((line, ""))
    return out


def with_term(text: str, rest: str) -> str:
    """"d. Ley del Impuesto : Al Texto…" + "a la Renta" -> "d. Ley del Impuesto a la Renta : Al Texto…"."""
    return text.replace(COLON, f" {rest}{COLON}", 1) if rest else text
