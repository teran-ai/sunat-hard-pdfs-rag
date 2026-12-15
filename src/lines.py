"""A line of text with its position and style, and the rules that group lines into paragraphs."""
import re
from dataclasses import dataclass

PARA_GAP = 0.75          # a vertical gap above this share of the line height starts a new paragraph
LIST_MARKER = re.compile(r"^(?:[•●▪■\-–]\s|[a-zA-Z]\)\s|\(\w{1,3}\)\s|\d+(?:\.\d+)*[.)]-?\s|[ivx]+\)\s)")


@dataclass
class Line:
    page: int                    # 1-based
    text: str
    top: float | None = None     # None for OCR text (no positions)
    bottom: float | None = None
    x0: float | None = None
    x1: float | None = None
    size: float | None = None    # median font size
    bold: bool = False
    region: int = 0              # reading-order region of the page (src/columns.regions)
    source: str = "pdfplumber"   # "pdfplumber" | "ocr"
    note: bool = False           # a footnote line at the bottom of its page (src/page_text.footnote_lines)
    title_bold: bool = False     # bold up to the first "(": a title in bold with its legal reference in regular type

    @property
    def height(self) -> float:
        return (self.bottom - self.top) if self.top is not None and self.bottom is not None else 0.0


def starts_paragraph(prev: Line | None, line: Line) -> bool:
    """A new paragraph: first line, a list marker, another region, or a vertical gap (digital text only)."""
    if prev is None or LIST_MARKER.match(line.text):
        return True
    if prev.page != line.page:
        return False                          # a paragraph may continue on the next page
    if prev.region != line.region:
        return True
    if line.top is None or prev.bottom is None:
        return False
    return line.top - prev.bottom > PARA_GAP * max(prev.height, 1.0)


def join_wrapped(prev: str, nxt: str, vocab: frozenset[str] | None = None) -> str:
    """Join two wrapped lines. A word cut with a hyphen ("autode-" + "terminativa") is rejoined when the next line
    starts in lowercase, unless the first part also appears in the document as a word of its own (vocab)."""
    if not prev:
        return nxt
    m = re.search(r"(\w+)-$", prev)
    if m and nxt[:1].islower() and (vocab is None or m.group(1).lower() not in vocab):
        return prev[:-1] + nxt
    return f"{prev} {nxt}"


def join_lines(lines: list[str], vocab: frozenset[str] | None = None) -> str:
    out = ""
    for text in lines:
        out = join_wrapped(out, text.strip(), vocab)
    return out
