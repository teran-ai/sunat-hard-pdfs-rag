"""Does the quote of each evidence cell appear on the page its expected source cites? An aid to the manual review of a
question set, never a verdict.

    .venv/Scripts/python -m scripts.check_evidence [--questions eval/demo-set.xlsx]

Fills the column evidence_check of the workbook (added at the end if missing; no other cell changes):
- OK: the quote is on a page cited in expected_sources ("art. 5" = the pages of that article's chunks);
- OTRA_PAGINA:<n>: it is on another page of the same document;
- NO_ENCONTRADA: it is not in the document.
With several quotes that do not agree, one state per quote, in order. A row without evidence stays empty.

An evidence cell reads «#7 p. 5: «first part … second part»; #4 p. 3: «…»»; the parts between "…" or "·" are searched
one by one. Case, accents and spaces are ignored. The text is the digital original's, also for the scanned documents
(#2, #5), so an OCR error does not hide a right quote. Prints ids and states only, never a quote.
"""
import argparse
from copy import copy
from functools import cache
from pathlib import Path
import re

from openpyxl import load_workbook
import pdfplumber

from eval.compare import normalize
from src.columns import extract_by_columns
from src.config import ROOT, utf8_console
from src.corpus import by_num
from src.index import load_chunks
from src.refs import DOC_ALIASES, alternatives, find, split_refs
from src.tables import cell, data_tables

COLUMN = "evidence_check"
OK, OTHER_PAGE, NOT_FOUND = "OK", "OTRA_PAGINA", "NO_ENCONTRADA"


def squash(text: str) -> str:
    """No case, accents nor spaces."""
    return re.sub(r"\s+", "", normalize(text))


def quotes(evidence: str) -> list[tuple[int, list[str]]]:
    """(document number, parts) of every quote. A column name between «» in the label ("columna «8 y 9»") is not one."""
    out = []
    for block in re.split(r";\s*(?=#\d)", evidence):
        m = re.match(r"\s*#(\d+)", block)
        body = re.search(r":\s*«(.*)»", block, re.DOTALL)
        if m and body:
            parts = [squash(p).strip("«»|") for p in re.split(r"…|·", body.group(1))]     # «a» · «b» too
            out.append((int(m.group(1)), [p for p in parts if p]))
    return out


def cited_pages(expected_sources: str, doc_id: str, chunks: list[dict]) -> set[int]:
    """The pages of one document that the expected sources point to."""
    pages: set[int] = set()
    for ref in (a for r in split_refs([expected_sources]) for a in alternatives(r)):
        found = [c for c in find(ref, chunks) if c["doc_id"] == doc_id]
        if not found:
            continue
        if m := re.search(r" p\. (\d+)(?:-(\d+))?$", ref):           # the page itself, not the range of its chunks
            pages.update(range(int(m.group(1)), int(m.group(2) or m.group(1)) + 1))
        else:
            for c in found:
                pages.update(range(c["page_start"], c["page_end"] + 1))
    return pages


def quote_state(parts: list[str], pages: dict[int, str], cited: set[int]) -> str:
    """pages: page number → squashed text of one document."""
    away = None
    for part in parts:
        where = [n for n, text in pages.items() if part in text]
        if not where:
            return NOT_FOUND
        if not cited & set(where) and away is None:
            away = where[0]
    return OK if away is None else f"{OTHER_PAGE}:{away}"


def row_state(states: list[str]) -> str:
    return states[0] if len(set(states)) == 1 else "; ".join(states)


@cache
def document_pages(num: int) -> dict[int, str]:
    """Squashed text of every page of the digital original: its text, by columns where the corpus says so, plus the
    rows of its tables ("cell | cell"), because a cell of two lines is broken in the text."""
    doc, out = by_num(num), {}
    with pdfplumber.open(doc.raw_path) as pdf:
        for n, page in enumerate(pdf.pages, 1):
            text = extract_by_columns(page) if doc.layout == "columns" else page.extract_text() or ""
            rows = [" | ".join(cell(c) for c in r) for t in data_tables(page) for r in t.rows]
            out[n] = squash("\n".join([text, *rows]))
    return out


def check_row(evidence: str | None, expected_sources: str | None, chunks: list[dict], read=document_pages) -> str:
    if not evidence:
        return ""
    states = [quote_state(parts, read(num), cited_pages(expected_sources or "", by_num(num).doc_id, chunks))
              for num, parts in quotes(evidence)]
    return row_state(states) if states else NOT_FOUND


def check_workbook(path: Path, chunks: list[dict], read=document_pages) -> list[tuple[str, str]]:
    """Fill the column and save. (id, state) of every row."""
    wb = load_workbook(path)
    ws = wb.active
    col = {c.value: c.column for c in ws[1]}
    if COLUMN not in col:
        col[COLUMN] = ws.max_column + 1
        head = ws.cell(1, col[COLUMN], COLUMN)
        head.font = copy(ws.cell(1, 1).font)
        ws.column_dimensions[head.column_letter].width = 20
    out = []
    for r in range(2, ws.max_row + 1):
        if ws.cell(r, col["id"]).value is None:
            continue
        state = check_row(ws.cell(r, col["evidence"]).value, ws.cell(r, col["expected_sources"]).value, chunks, read)
        ws.cell(r, col[COLUMN], state or None)
        out.append((str(ws.cell(r, col["id"]).value), state))
    wb.save(path)
    return out


def main() -> None:
    utf8_console()
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--questions", type=Path, default=ROOT / "eval" / "demo-set.xlsx")
    for i, state in check_workbook(p.parse_args().questions, load_chunks()):
        print(f"#{i:>2} {state or '— (no evidence)'}")


if __name__ == "__main__":
    main()
