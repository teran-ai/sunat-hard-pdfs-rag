"""Masking of personal data before indexing (docs/exp-pii-masking.md). Applied to every chunk in chunk_document.

- DNI: only with its label ("DNI", "DNI N°", "DNI:"), the label is kept: "DNI N° [DNI]". Bare 8-digit numbers are
  not touched (that would be a heuristic).
- RUC 10 (a natural person's tax number, which contains the DNI): the whole number becomes "[RUC 10]". RUC 20
  (companies) is not touched.
- Names: an explicit list per (doc_id, page) with the number of words and the sha256 of the normalized name, so the
  repository never holds a name. A name is masked only in chunks that cover its page.
- Names in a table: by structure, with no list. Every cell below a "Nombres y apellidos" header becomes "[NOMBRE]"
  (mask_table), in the rows and in the markdown text.
"""
import hashlib
import re
import unicodedata

DNI_RX = re.compile(r"(\bDNI\b\s*(?:N\s*[°º.o]+)?\s*:?\s*)\d{8}\b")
RUC10_RX = re.compile(r"\b10\d{9}\b")
EDGE_PUNCT = ".,;:()[]«»\"'“”"

# (doc_id, page) -> [(number of words, sha256 of name_key)]; found on 2026-12-16 (docs/bitacora.md (9)).
NAMES: dict[tuple[str, int], list[tuple[int, str]]] = {
    ("cartilla-2025", 28): [(4, "5600f7dd93b9be70f0a1d3eaa9bc1b0eec5089563988050d4226cbe964800c77")],
    ("caso-rmt", 2): [(3, "5a995fc306bc3e25b07eaad3cf4158060b64a40a2a08601e50593c13fa0f5ae8")],
}


def name_key(words: list[str]) -> str:
    """sha256 of the words, normalized: NFC, lower case, edge punctuation stripped, single spaces."""
    norm = " ".join(unicodedata.normalize("NFC", w).strip(EDGE_PUNCT).lower() for w in words)
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


def _mask_names(text: str, targets: list[tuple[int, str]]) -> str:
    words = list(re.finditer(r"\S+", text))
    spans = []
    for n, digest in targets:
        for i in range(len(words) - n + 1):
            window = words[i:i + n]
            if name_key([w.group() for w in window]) == digest:
                last = window[-1].group()
                end = window[-1].start() + len(last.rstrip(EDGE_PUNCT))
                spans.append((window[0].start(), end))
    for start, end in sorted(spans, reverse=True):
        text = text[:start] + "[NOMBRE]" + text[end:]
    return text


def mask(text: str, doc_id: str, pages, names: dict = NAMES) -> str:
    """text with the DNI, RUC 10 and listed names of doc_id's pages replaced by placeholders."""
    if not text:
        return text
    text = DNI_RX.sub(lambda m: m.group(1) + "[DNI]", text)
    text = RUC10_RX.sub("[RUC 10]", text)
    targets = [t for p in pages for t in names.get((doc_id, p), [])]
    return _mask_names(text, targets) if targets else text


# ---------- tables with a column of people's names (by structure, no list) ----------

NAME_MARK = "[NOMBRE]"
NAME_HEADER_RX = re.compile(r"\bnombres?\s+y\s+apellidos?\b|\bapellidos?\s+y\s+nombres?\b", re.IGNORECASE)
SUMMARY_RX = re.compile(r"(?:sub)?totale?s?", re.IGNORECASE)


def _cell(value) -> str:
    """A cell as src.tables.to_markdown writes it (single spaces, "|" escaped)."""
    return " ".join(str(value or "").split()).replace("|", "\\|")


def name_column(rows: list[list]) -> int | None:
    """Column of people's names: a cell of the header row (the first, as in src.tables.to_markdown) with "nombres y
    apellidos" or "apellidos y nombres". "Razón social" (companies) is not one. A two-column form whose labels go down
    the first column ("Apellidos y nombres | <value>") is not a column either: its value is beside it, not below."""
    if not rows:
        return None
    head = rows[0]
    for ci, value in enumerate(head):
        if value and NAME_HEADER_RX.search(str(value)):
            return None if ci == 0 and len(head) == 2 else ci
    return None


def table_names(rows: list[list]) -> list[str]:
    """The names in the name column below the header: no empty cells, summary rows (TOTAL, TOTALES, SUBTOTAL) nor
    cells already masked. Empty once the table is masked."""
    ci = name_column(rows)
    if ci is None:
        return []
    values = (_cell(r[ci]) for r in rows[1:] if ci < len(r))
    return [v for v in values if v and v != NAME_MARK and not SUMMARY_RX.fullmatch(v)]


def mask_table(text: str, rows: list[list]) -> tuple[str, list[list]]:
    """The chunk's text and rows with every name of the name column replaced by [NOMBRE]. In the text only whole
    markdown cells are replaced, so the same words elsewhere on the page are not touched. A table split in parts
    carries all its rows, so a part masks the names it shows."""
    names = set(table_names(rows))
    if not names:
        return text, rows
    ci = name_column(rows)
    rows = [rows[0]] + [[NAME_MARK if j == ci and _cell(v) in names else v for j, v in enumerate(r)] for r in rows[1:]]
    for name in sorted(names, key=len, reverse=True):
        text = text.replace(f"| {name} |", f"| {NAME_MARK} |")
    left = [n for n in names if f"| {n} |" in text]
    if left:
        raise ValueError(f"{len(left)} name cells left in a table chunk after masking")
    return text, rows


def leftovers(text: str, doc_id: str, pages, names: dict = NAMES) -> int:
    """How many personal data the masking would still replace in text (0 once masked)."""
    return int(mask(text, doc_id, pages, names) != text)
