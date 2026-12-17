"""Footnote calls: small raised digits that the extraction glues to the word or number before them. Used for the lines
of the text (src/page_text.py) and for the cells of the tables (src/tables.py)."""
import re
import statistics

SUPERSCRIPT_SHRINK = 0.8   # a superscript is at most this share of the median size of its line...
SUPERSCRIPT_RISE = 0.2     # ...and its bottom is this share of that size or more above the line's baseline


def glyphs(chars: list[dict]) -> list[dict]:
    """The visible characters of a line, a glyph drawn twice taken once."""
    key = [(c["text"], c["x0"], c["top"]) for c in chars]
    return [c for k, c in enumerate(chars) if c["text"].strip() and not (k and key[k] == key[k - 1])]


def mark_superscripts(text: str, chars: list[dict], page: int) -> str:
    """Footnote calls glued to a word or a number ("General1", "Nº 284243") as "[^page.n]" (notes are numbered by
    page): the digits much smaller than their line and raised above its baseline. The text is left as it is if its
    characters cannot be matched."""
    chars = glyphs(chars)
    if not chars:
        return text
    size = statistics.median(c["size"] for c in chars)
    normal = [c["bottom"] for c in chars if c["size"] > SUPERSCRIPT_SHRINK * size]
    if not normal:
        return text
    base = statistics.median(normal)
    raised = [c["size"] <= SUPERSCRIPT_SHRINK * size and base - c["bottom"] >= SUPERSCRIPT_RISE * size for c in chars]
    if any(r and c["text"].isalpha() for r, c in zip(raised, chars)):
        return text                            # small raised letters: another text on the same line, not calls
    sup = [r and c["text"].isdigit() for r, c in zip(raised, chars)]
    if not any(sup):
        return text
    flags, i, j = [], 0, 0
    while i < len(text):                       # a character may stand for several letters (the ligature "fi")
        if text[i].isspace():
            flags.append(False)
            i += 1
            continue
        glyph = chars[j]["text"] if j < len(chars) else ""
        if not glyph or text[i:i + len(glyph)] != glyph:
            return text
        flags += [sup[j]] * len(glyph)
        i, j = i + len(glyph), j + 1
    out, i = "", 0
    while i < len(text):
        if not flags[i]:
            out += text[i]
            i += 1
            continue
        k = i
        while k < len(text) and flags[k]:
            k += 1
        out = out.rstrip() + f"[^{page}.{text[i:k]}]"     # a call goes right after its word
        i = k
    return re.sub(r"(\[\^[\d.]+\])\s+(?=\[\^)", r"\1", out)      # "RER[^4.3] [^4.4]" -> "RER[^4.3][^4.4]"
