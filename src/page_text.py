"""The lines of a page in reading order, with the data tables taken out of the text flow (decision of 2026-12-14:
tables are extracted apart with find_tables and removed from the text so they are neither duplicated nor broken).
"""
import re
import statistics

import pdfplumber

from src.columns import Region, regions
from src.lines import Line
from src.tables import Table

BOLD_FONT = re.compile(r"Bold|Black|Heavy|Medium|Semibold|Demi", re.IGNORECASE)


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
            out.append(Line(page.page_number, tl["text"].strip(), tl["top"], tl["bottom"], tl["x0"], tl["x1"],
                            round(statistics.median(c["size"] for c in chars), 1), bold, i))
    return out


def ocr_lines(text: str, page: int) -> list[Line]:
    """OCR text as lines without positions. A blank line is kept (text "") as a paragraph break."""
    return [Line(page, ln.strip(), source="ocr") for ln in text.splitlines()]
