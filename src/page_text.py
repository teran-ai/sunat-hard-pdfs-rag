"""The lines of a page in reading order, with the data tables taken out of the text flow (decision of 2026-12-14:
tables are extracted apart with find_tables and removed from the text so they are neither duplicated nor broken).
"""
import re
import statistics
from dataclasses import replace

import pdfplumber

from src.columns import Region, regions
from src.lines import Line
from src.tables import Table

BOLD_FONT = re.compile(r"Bold|Black|Heavy|Medium|Semibold|Demi", re.IGNORECASE)
SUPERSCRIPT_SHRINK = 0.8   # a superscript is at most this share of the median size of its line...
SUPERSCRIPT_RISE = 0.2     # ...and its bottom is this share of that size or more above the line's baseline
NOTE_START = re.compile(r"^(?:\[\^(?:\d+\.)?(\d{1,2})\]\s*|(\d{1,2})\.?\s+)(?=\S)")
FOLIO = re.compile(r"\d{1,3}")


def _center_in(obj: dict, bbox: tuple[float, float, float, float]) -> bool:
    cx, cy = (obj["x0"] + obj["x1"]) / 2, (obj["top"] + obj["bottom"]) / 2
    return bbox[0] <= cx <= bbox[2] and bbox[1] <= cy <= bbox[3]


def without_tables(page: pdfplumber.page.Page, tables: list[Table]) -> pdfplumber.page.Page:
    """The page without the characters whose center falls inside a table."""
    if not tables:
        return page
    boxes = [t.bbox for t in tables]
    return page.filter(lambda o: o.get("object_type") != "char" or not any(_center_in(o, b) for b in boxes))


def page_regions(page: pdfplumber.page.Page, layout: str) -> list[Region]:
    if layout == "columns":
        return regions(page)
    return [Region("page", (0.0, 0.0, float(page.width), float(page.height)))]


def table_region(table: Table, regs: list[Region]) -> int | None:
    x0, top, x1, bottom = table.bbox
    center = {"x0": x0, "x1": x1, "top": top, "bottom": bottom}
    return next((i for i, r in enumerate(regs) if _center_in(center, r.bbox)), None)


def glyphs(chars: list[dict]) -> list[dict]:
    """The visible characters of a line, a glyph drawn twice taken once."""
    key = [(c["text"], c["x0"], c["top"]) for c in chars]
    return [c for k, c in enumerate(chars) if c["text"].strip() and not (k and key[k] == key[k - 1])]


def title_bold(text: str, chars: list[dict]) -> bool:
    """Bold up to the first "(" of the line (the whole line without one): guides set a title in bold and its legal
    reference, in parentheses, in regular type ("21. Arrendamiento Financiero (artículo 18º …)")."""
    letters = len("".join(text.split("(")[0].split()))
    head, n = [], 0
    for c in glyphs(chars):
        if n >= letters:
            break
        head.append(c)
        n += len(c["text"])
    return bool(head) and sum(bool(BOLD_FONT.search(c["fontname"])) for c in head) / len(head) > 0.8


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


def footnote_lines(lines: list[Line], body: float | None) -> list[Line]:
    """Mark the footnotes of a page. They are at its bottom, in lines smaller than the document's body text (a bare
    folio after them is skipped), and each starts with a raised number ("[^page.n]") or with a number called on the page
    ("n ", "n."), higher than the note above; any other line goes on the note above. Each note starts
    "[^page.n]: "."""
    if body is None:
        return lines
    end = len(lines)
    if end and FOLIO.fullmatch(lines[-1].text):
        end -= 1
    start = end
    while start > 0 and lines[start - 1].size is not None and lines[start - 1].size < body - 0.5:
        start -= 1
    calls = {m for ln in lines[:start] for m in re.findall(rf"\[\^{ln.page}\.(\d+)\]", ln.text)}

    def note_number(text: str) -> str | None:
        m = NOTE_START.match(text)
        if m is None:
            return None
        return m.group(1) or (m.group(2) if m.group(2) in calls else None)   # a raised number needs no call

    first = next((k for k in range(start, end) if note_number(lines[k].text)), None)
    if first is None:
        return lines
    out, last = list(lines[:first]), 0
    for ln in lines[first:end]:
        n, text = note_number(ln.text), ln.text
        if n and int(n) > last:                # notes go up: "1. …" inside note 1 is a list of that note
            text, last = f"[^{ln.page}.{n}]: {ln.text[NOTE_START.match(ln.text).end():].lstrip()}", int(n)
        out.append(replace(ln, text=text, note=True))
    return out + list(lines[end:])


def page_lines(page: pdfplumber.page.Page, layout: str = "single", tables: list[Table] = (),
               skip_boxes: bool = False) -> list[Line]:
    """Lines in reading order (region by region, top to bottom), without the characters of the tables.
    skip_boxes: leave out full-width framed boxes (publisher notices)."""
    regs = page_regions(page, layout)
    clean = without_tables(page, list(tables))
    out = []
    for i, r in enumerate(regs):
        if r.kind == "box" and skip_boxes:
            continue
        area = clean if r.kind == "page" else clean.crop(r.bbox)
        for tl in area.extract_text_lines(return_chars=True):
            chars = [c for c in tl["chars"] if c["text"].strip()]
            if not chars or not tl["text"].strip():
                continue
            bold = sum(bool(BOLD_FONT.search(c["fontname"])) for c in chars) / len(chars) > 0.8
            text = mark_superscripts(tl["text"].strip(), tl["chars"], page.page_number)
            out.append(Line(page.page_number, text, tl["top"], tl["bottom"], tl["x0"], tl["x1"],
                            round(statistics.median(c["size"] for c in chars), 1), bold, i,
                            title_bold=title_bold(tl["text"].strip(), tl["chars"])))
    return out


def ocr_lines(text: str, page: int) -> list[Line]:
    """OCR text as lines without positions. A blank line is kept (text "") as a paragraph break."""
    return [Line(page, ln.strip(), source="ocr") for ln in text.splitlines()]
