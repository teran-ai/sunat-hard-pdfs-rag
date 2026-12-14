"""Reading order on multi-column pages: crop each column by its bbox instead of reading lines across the page.

Not used by default yet (exp-columns, docs/exp-columns.md).
"""
import pdfplumber

HEADER_BAND_PT = 15   # words within this distance of the top line are the running header (full width)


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


def layout(page: pdfplumber.page.Page, min_gap: float = 8.0) -> tuple[float, list[float]]:
    """(bottom of the running-header band, gutter positions of the body). No words: (0, [])."""
    words = page.extract_words()
    if not words:
        return 0.0, []
    header_bottom = min(w["top"] for w in words) + HEADER_BAND_PT
    body = [w for w in words if w["top"] > header_bottom]
    return header_bottom, find_gutters(body, float(page.width), min_gap)


def extract_by_columns(page: pdfplumber.page.Page, min_gap: float = 8.0) -> str:
    """Running header first, then each column top to bottom, left to right. One column: same as extract_text()."""
    header_bottom, gutters = layout(page, min_gap)
    if not gutters:
        return page.extract_text() or ""
    parts = [page.crop((0, 0, page.width, header_bottom)).extract_text() or ""]
    edges = [0.0, *gutters, float(page.width)]
    for x0, x1 in zip(edges, edges[1:]):
        parts.append(page.crop((x0, header_bottom, x1, page.height)).extract_text() or "")
    return "\n".join(p for p in parts if p.strip())
