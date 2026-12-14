"""Reading order on multi-column pages: crop each column by its bbox instead of reading lines across the page.

Used for the documents with layout="columns" in src/corpus.py (#3, #4); never detected.
A full-width framed box (a rect at least FULL_WIDTH of the page wide, like the publisher's notice at the bottom of
#4 p. 1) fills the gutter: its words are left out when looking for gutters and it is read as a region of its own.
"""
from dataclasses import dataclass

import pdfplumber

HEADER_BAND_PT = 15   # words within this distance of the top line are the running header (full width)
FULL_WIDTH = 0.8      # share of the page width of a box read across the page
MIN_BOX_HEIGHT = 20   # thinner full-width rects are rules, not boxes

BBox = tuple[float, float, float, float]   # x0, top, x1, bottom


@dataclass(frozen=True)
class Region:
    kind: str     # "page" (one region: nothing to split) | "header" | "column" | "box"
    bbox: BBox


def find_gutters(words: list[dict], width: float, min_gap: float = 8.0) -> list[float]:
    """x positions (middle of each gutter) where no word of the body crosses, ignoring the outer margins."""
    if not words:
        return []
    covered = [False] * (int(width) + 2)
    for w in words:
        for x in range(max(0, int(w["x0"])), min(len(covered), int(w["x1"]) + 1)):
            covered[x] = True
    first, last = covered.index(True), len(covered) - 1 - covered[::-1].index(True)
    gutters, start = [], None
    for x in range(first, last + 1):
        if not covered[x] and start is None:
            start = x
        elif covered[x] and start is not None:
            if x - start >= min_gap:
                gutters.append((start + x) / 2)
            start = None
    return gutters


def full_width_boxes(page: pdfplumber.page.Page) -> list[BBox]:
    """Full-width framed boxes, overlapping ones merged, top to bottom."""
    boxes: list[list[float]] = []
    for r in sorted(page.rects, key=lambda r: r["top"]):
        if r["width"] < FULL_WIDTH * float(page.width) or r["height"] < MIN_BOX_HEIGHT:
            continue
        b = [max(0.0, r["x0"]), max(0.0, r["top"]), min(float(page.width), r["x1"]), min(float(page.height), r["bottom"])]
        if boxes and b[1] <= boxes[-1][3]:
            last = boxes[-1]
            boxes[-1] = [min(last[0], b[0]), last[1], max(last[2], b[2]), max(last[3], b[3])]
        else:
            boxes.append(b)
    return [tuple(b) for b in boxes]


def _inside(word: dict, box: BBox) -> bool:
    return box[0] <= word["x0"] and word["x1"] <= box[2] and box[1] <= word["top"] and word["bottom"] <= box[3]


def layout(page: pdfplumber.page.Page, min_gap: float = 8.0) -> tuple[float, list[float]]:
    """(bottom of the running-header band, gutter positions of the body). No words: (0, [])."""
    words = page.extract_words()
    if not words:
        return 0.0, []
    header_bottom = min(w["top"] for w in words) + HEADER_BAND_PT
    boxes = full_width_boxes(page)
    body = [w for w in words if w["top"] > header_bottom and not any(_inside(w, b) for b in boxes)]
    return header_bottom, find_gutters(body, float(page.width), min_gap)


def regions(page: pdfplumber.page.Page, min_gap: float = 8.0) -> list[Region]:
    """Regions in reading order: running header, then, between full-width boxes, each column left to right, then
    the box. Nothing to split: a single "page" region."""
    w, h = float(page.width), float(page.height)
    header_bottom, gutters = layout(page, min_gap)
    boxes = [b for b in full_width_boxes(page) if b[1] >= header_bottom]
    if not gutters and not boxes:
        return [Region("page", (0.0, 0.0, w, h))]
    out = [Region("header", (0.0, 0.0, w, header_bottom))]
    edges = [0.0, *gutters, w]
    tops = [wd["top"] for wd in page.extract_words()]
    y = header_bottom
    for box in [*boxes, None]:
        bottom = box[1] if box else h
        if any(y <= t < bottom for t in tops):          # a band with no words gives no empty columns
            out += [Region("column", (x0, y, x1, bottom)) for x0, x1 in zip(edges, edges[1:])]
        if box:
            out.append(Region("box", (0.0, box[1], w, box[3])))
            y = box[3]
    return out


def extract_by_columns(page: pdfplumber.page.Page, min_gap: float = 8.0) -> str:
    """Running header first, then each column top to bottom, left to right. One column: same as extract_text()."""
    regs = regions(page, min_gap)
    if regs[0].kind == "page":
        return page.extract_text() or ""
    parts = [page.crop(r.bbox).extract_text() or "" for r in regs]
    return "\n".join(p for p in parts if p.strip())
