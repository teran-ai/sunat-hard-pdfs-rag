"""Tables as their own chunks: pdfplumber's find_tables() (the extraction reviewed by hand on 2026-12-14), rendered
as markdown, with the route of their unit always in the header and, below it, a context line.

Context, in this order (context_source):
- in_table: the first row is a title (only its first cell filled), as on #6 p. 3;
- above: the paragraph right above the table, in its own column, cut to TABLE_CONTEXT_MAX_TOKENS keeping the end;
- above_far: the same paragraph beyond ABOVE_MAX_GAP, as a fallback, only when no other table lies between it and the
  table (far_paragraph) and it is in the table's section with no title between (checked by the chunker);
- none: no context; the header carries only the route.
"""
from dataclasses import dataclass

import pdfplumber

from src import config
from src.lines import Line, PARA_GAP, join_lines
from src.superscripts import mark_superscripts
from src.tokens import count_tokens

MIN_ROWS = 2              # a "table" with one row or one column is a framed text box: it stays in the text
MIN_COLS = 2
ABOVE_MAX_GAP = 2.5       # the paragraph above must end within this many line heights of the table's top


@dataclass
class Table:
    page: int                                   # 1-based
    index: int                                  # 1-based, among the data tables of the page
    bbox: tuple[float, float, float, float]     # x0, top, x1, bottom
    rows: list[list[str | None]]


def cell(value: str | None) -> str:
    return " ".join((value or "").split()).replace("|", "\\|")


def is_data_table(rows: list[list[str | None]]) -> bool:
    filled = [r for r in rows if any(cell(c) for c in r)]
    return len(filled) >= MIN_ROWS and max((len(r) for r in filled), default=0) >= MIN_COLS


def mark_calls(value: str | None, page: pdfplumber.page.Page, bbox: tuple[float, float, float, float]) -> str | None:
    """The text of a cell with its footnote calls marked, line by line, by the same rule as the text of the page:
    "Descripción2" -> "Descripción[^17.2]", a law "Nº 284243" -> "Nº 28424[^45.3]"."""
    if not value or not any(ch.isdigit() for ch in value):
        return value
    lines = value.split("\n")
    for tl in page.crop(bbox, strict=False).extract_text_lines(return_chars=True):
        text = tl["text"].strip()
        marked = mark_superscripts(text, tl["chars"], page.page_number)
        if marked != text and text in lines:
            lines[lines.index(text)] = marked
    return "\n".join(lines)


def data_tables(page: pdfplumber.page.Page) -> list[Table]:
    kept = [(t, rows) for t in page.find_tables() if is_data_table(rows := t.extract())]
    out = []
    for i, (t, rows) in enumerate(kept, 1):
        marked = [[mark_calls(value, page, bbox) if bbox else value for value, bbox in zip(row, cells.cells)]
                  for row, cells in zip(rows, t.rows)]
        out.append(Table(page.page_number, i, tuple(t.bbox), marked))
    return out


def split_title_row(rows: list[list[str | None]]) -> tuple[str | None, list[list[str | None]]]:
    """A first row with only its first cell filled is the table's title, not data."""
    if len(rows) > 1 and len(rows[0]) > 1 and cell(rows[0][0]) and not any(cell(c) for c in rows[0][1:]):
        return cell(rows[0][0]), rows[1:]
    return None, rows


def to_markdown(rows: list[list[str | None]]) -> list[str]:
    """Markdown lines: the first row is the header. Cells: None -> empty, inner line breaks -> space, | escaped."""
    rows = [r for r in rows if any(cell(c) for c in r)]
    if not rows:
        return []
    width = max(len(r) for r in rows)
    grid = [[cell(r[i]) if i < len(r) else "" for i in range(width)] for r in rows]
    lines = ["| " + " | ".join(grid[0]) + " |", "|" + "---|" * width]
    lines += ["| " + " | ".join(r) + " |" for r in grid[1:]]
    return lines


def trim_to_tokens(text: str, max_tokens: int) -> str:
    """Keep the end of text (where an intro ends with "siguiente cronograma:") within max_tokens."""
    if count_tokens(text) <= max_tokens:
        return text
    words = text.split()
    while words and count_tokens("… " + " ".join(words)) > max_tokens:
        words.pop(0)
    return "… " + " ".join(words)


def paragraph_above(lines_before: list[Line], table_top: float) -> list[Line]:
    """The lines of the paragraph that ends above the table, at any distance. lines_before: the lines of the same page
    and column above the table, in reading order."""
    lines = [ln for ln in lines_before if ln.bottom is not None and ln.bottom <= table_top + 1]
    if not lines:
        return []
    para = [lines[-1]]
    for prev in reversed(lines[:-1]):
        if para[0].top - prev.bottom > PARA_GAP * max(prev.height, 1.0):
            break
        para.insert(0, prev)
    return para


def paragraph_context(para: list[Line], max_tokens: int = config.TABLE_CONTEXT_MAX_TOKENS) -> str | None:
    text = join_lines([ln.text for ln in para])
    return trim_to_tokens(text, max_tokens) if text else None


def is_near(para: list[Line], table_top: float) -> bool:
    return table_top - para[-1].bottom <= ABOVE_MAX_GAP * max(para[-1].height, 1.0)


def context_above(lines_before: list[Line], table_top: float,
                  max_tokens: int = config.TABLE_CONTEXT_MAX_TOKENS) -> str | None:
    """The paragraph that ends right above the table (within ABOVE_MAX_GAP)."""
    para = paragraph_above(lines_before, table_top)
    return paragraph_context(para, max_tokens) if para and is_near(para, table_top) else None


def far_paragraph(lines_before: list[Line], table: Table, others: list[Table]) -> list[Line]:
    """Fallback for a table with no context: the paragraph above it beyond ABOVE_MAX_GAP, unless another table of the
    same column lies between them. Empty if there is none. Section and title are checked by the chunker."""
    para = paragraph_above(lines_before, table.bbox[1])
    if not para or is_near(para, table.bbox[1]):
        return []
    if any(o.bbox[1] >= para[-1].bottom - 1 and o.bbox[3] <= table.bbox[1] + 1 for o in others if o is not table):
        return []
    return para


def table_context(table: Table, lines_before: list[Line]) -> tuple[str | None, str, list[list[str | None]]]:
    """(context, context_source, data rows)."""
    title, rows = split_title_row(table.rows)
    if title:
        return title, "in_table", rows
    above = context_above(lines_before, table.bbox[1])
    if above:
        return above, "above", rows
    return None, "none", rows


def table_chunks(route: str, doc_label: str, table: Table, context: str | None, rows: list[list[str | None]],
                 max_tokens: int = config.CHUNK_MAX_TOKENS) -> list[str]:
    """The texts of the table's chunk(s): route, document/page/table line, context, markdown. Above max_tokens it
    is split by rows (never inside one), repeating header and context, with "(parte N)"."""
    md = to_markdown(rows)
    head, body = md[:2], md[2:]

    def render(part_rows: list[str], part: int | None) -> str:
        label = f"{doc_label} · p. {table.page} · Tabla {table.index}" + (f" (parte {part})" if part else "")
        lines = [route, label] + ([f"Contexto: {context}"] if context else []) + [""] + head + part_rows
        return "\n".join(lines)

    whole = render(body, None)
    if count_tokens(whole) <= max_tokens or not body:
        return [whole]
    parts, current = [], []
    for row in body:
        if current and count_tokens(render(current + [row], 1)) > max_tokens:
            parts.append(current)
            current = []
        current.append(row)
    parts.append(current)
    return [render(p, i) for i, p in enumerate(parts, 1)]
