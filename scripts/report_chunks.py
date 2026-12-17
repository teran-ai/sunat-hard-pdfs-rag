"""Summary and permanent checks of data/processed/chunks.jsonl (run scripts.chunk first). Prints only.

    .venv/Scripts/python -m scripts.report_chunks

Checks (exit 1 if any fails):
- no chunk above CHUNK_MAX_TOKENS;
- no table row left in the text chunks of its pages (tables are taken out of the text);
- every scanned document has the same units as its digital original;
- coverage of the draft table questions of docs/corpus.md: all the answer's terms in one chunk of its document.
"""
import collections
import json
import re
import statistics
import sys
import unicodedata

import pdfplumber

from src import config
from src.calc import param_problems, source_problems
from src.chunker import chunk_document
from src.corpus import DOCS, by_num
from src.doc_rules import RULES
from src.pii import leftovers, table_names

RERANKER_MAX_TOKENS = 512          # limit of the usual cross-encoders (previous project's checklist)
MIN_ROW_CHARS = 8                  # shorter rows ("0 | 1") are too generic to search for in the text

# Draft questions of docs/corpus.md (BORRADOR – sin verificar): terms of the expected answer, by document.
# Q4 (#5, scan) is left out until its answer is checked by hand against the PDF.
COVERAGE = (
    ("Q1", 1, ("hasta 15 uit", "10%", "29.5%")),
    ("Q1", 7, ("hasta 15 uit", "10%", "29.5%")),
    ("Q2", 6, ("hasta 300 uit", "1%", "1700 uit", "1.5%")),
    ("Q3", 4, ("comprendidos dentro de los alcances de la ley n° 31940", "| 3 | 1 de junio de 2026 |")),
    ("Q5", 6, ("registro de ventas", "registro de compras", "libro diario", "libro mayor")),
)


def norm(text: str) -> str:
    """Lowercase, no accents, decimal comma as point ("29,50%" = "29.5%"), no space before %, single spaces."""
    text = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)).lower()
    text = re.sub(r"(\d),(\d)", r"\1.\2", text)
    text = re.sub(r"\s+%", "%", text)
    text = re.sub(r"(\d+\.\d*?)0+%", r"\1%", text)
    text = re.sub(r"(\d)\.%", r"\1%", text)
    return " ".join(text.split())


def load() -> list[dict]:
    with open(config.CHUNKS_PATH, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def sizes(chunks: list[dict]) -> list[str]:
    out = []
    for kind in ("text", "table"):
        n = [c["n_tokens"] for c in chunks if c["kind"] == kind]
        if n:
            out.append(f"  {kind:5}: {len(n):4} chunks, tokens min {min(n)} / avg {statistics.mean(n):.0f} / max {max(n)}"
                       f"; > {RERANKER_MAX_TOKENS}: {sum(x > RERANKER_MAX_TOKENS for x in n)}")
    return out


def outside_text(num: int, page: int, bbox: list[float]) -> str:
    """The page's text outside the table: a row also written there (a summary block repeating a subtotal) is not a
    leftover."""
    with pdfplumber.open(by_num(num).raw_path) as pdf:
        return norm(pdf.pages[page - 1].outside_bbox(bbox, strict=False).extract_text() or "")


def leftover_rows(chunks: list[dict]) -> list[str]:
    """Table rows still found in a text chunk of the same document that covers the table's page, and not written
    anywhere else on that page."""
    texts = collections.defaultdict(list)
    for c in chunks:
        if c["kind"] == "text":
            texts[c["doc_id"]].append(c)
    found = []
    for c in chunks:
        if c["kind"] != "table" or c["part"] != 1:
            continue
        page = c["table"]["page"]
        pool = norm(" ".join(t["text"] for t in texts[c["doc_id"]] if t["page_start"] <= page <= t["page_end"]))
        for row in c["table_rows"]:
            joined = norm(" ".join(x for x in row if x))
            if len(joined) >= MIN_ROW_CHARS and joined in pool \
                    and joined not in outside_text(c["num"], page, c["table"]["bbox"]):
                found.append(f"{c['chunk_id']} p{page}: {len(joined)} chars")
    return found


UNIT_KEY = re.compile(r"^(?:art[ií]culo\s+\d+|cap[ií]tulo\s+[ivxlc]+|[a-záéíóúñ]+(?=\s*\.))", re.IGNORECASE)


def unit_key(route: str) -> str:
    """A route by its identifiers ("Artículo 2", "PRIMERA", "CAPÍTULO I"): the scan has no bold, so article titles
    that wrap stay cut, and OCR misreads some characters of the titles."""
    parts = []
    for element in route.split(" > "):
        m = UNIT_KEY.match(element)
        parts.append(norm(m.group(0) if m else element[:40]))
    return " > ".join(parts)


def scan_units(chunks: list[dict]) -> list[str]:
    """Units of each scanned document compared with those of its digital original (same card). Documents read as a
    whole (#5) have no units to compare."""
    out = []
    for spec in DOCS:
        if not spec.scanned or spec.indexed_path is None or RULES[spec.num].kind == "whole":
            continue
        ocr = list(dict.fromkeys(unit_key(c["route"]) for c in chunks
                                 if c["doc_id"] == spec.doc_id and c["kind"] == "text"))
        raw = list(dict.fromkeys(unit_key(c["route"]) for c in chunk_document(spec, spec.raw_path)
                                 if c["kind"] == "text"))
        same = sum(r in ocr for r in raw)
        status = "OK " if ocr == raw else "ERR"
        out.append(f"  {status} #{spec.num}: {same}/{len(raw)} units of the original found in the scan, "
                   f"{len(ocr)} in the scan")
    return out


def coverage(chunks: list[dict]) -> list[tuple[str, int, int, int, str]]:
    """(question, doc, terms found in the best chunk, total terms, best chunk id)."""
    out = []
    for q, num, terms in COVERAGE:
        best = (0, "—")
        for c in chunks:
            if c["num"] == num:
                text = norm(c["text"])
                hits = sum(norm(t) in text for t in terms)
                if hits > best[0]:
                    best = (hits, c["chunk_id"])
        out.append((q, num, best[0], len(terms), best[1]))
    return out


def personal_data_left(chunks: list[dict]) -> list[str]:
    """Ids of the chunks where src.pii.mask would still replace something (text, route, context or table rows); the
    data itself is never printed."""
    def fields(c):
        return [c["text"], c["route"], c.get("context") or "", *(x for row in c.get("table_rows", []) for x in row)]
    return [c["chunk_id"] for c in chunks
            if any(leftovers(f, c["doc_id"], range(c["page_start"], c["page_end"] + 1)) for f in fields(c))
            or table_names(c.get("table_rows") or [])]          # a name column with a cell not yet [NOMBRE]


def main() -> int:
    chunks = load()
    failed = False
    print(f"{len(chunks)} chunks in {config.CHUNKS_PATH.name}")
    print(*sizes(chunks), sep="\n")

    print("\nBy document (text / table; table context: in_table / above / above_far / none):")
    for spec in DOCS:
        cs = [c for c in chunks if c["doc_id"] == spec.doc_id]
        if not cs:
            continue
        ctx = collections.Counter(c["context_source"] for c in cs if c["kind"] == "table" and c["part"] == 1)
        n_text = sum(c["kind"] == "text" for c in cs)
        print(f"  #{spec.num} {spec.doc_id:14} {n_text:4} / {len(cs) - n_text:3}   "
              f"{ctx['in_table']} / {ctx['above']} / {ctx['above_far']} / {ctx['none']}   source: {sorted({c['source'] for c in cs})}")

    ranked = sorted(chunks, key=lambda c: c["n_tokens"])
    print("\nLongest:", *[f"  {c['n_tokens']:4} {c['chunk_id']} {c['route'][:90]}" for c in ranked[-3:][::-1]], sep="\n")
    print("Shortest:", *[f"  {c['n_tokens']:4} {c['chunk_id']} {c['route'][:90]}" for c in ranked[:3]], sep="\n")

    over = [c for c in chunks if c["n_tokens"] > config.CHUNK_MAX_TOKENS]
    print(f"\n{'OK ' if not over else 'ERR'} chunks above {config.CHUNK_MAX_TOKENS} tokens: {len(over)}")
    failed |= bool(over)

    left = leftover_rows(chunks)
    print(f"{'OK ' if not left else 'ERR'} table rows left in the text: {len(left)}", *left, sep="\n  ")
    failed |= bool(left)

    pii = personal_data_left(chunks)
    print(f"{'OK ' if not pii else 'ERR'} chunks with personal data left (DNI, RUC 10, listed names, name columns): {len(pii)}",
          *pii, sep="\n  ")
    failed |= bool(pii)

    params = param_problems({c["chunk_id"]: c["text"] for c in chunks})
    print(f"{'OK ' if not params else 'ERR'} calc parameters missing from their source chunk (src/calc.py): "
          f"{len(params)}", *params, sep="\n  ")
    failed |= bool(params)

    sources = source_problems(chunks)
    print(f"{'OK ' if not sources else 'ERR'} calc sources not resolved to exactly one chunk with their figure: "
          f"{len(sources)}", *sources, sep="\n  ")
    failed |= bool(sources)

    print("Scans vs digital original:")
    units = scan_units(chunks)
    print(*units, sep="\n")
    failed |= any(u.lstrip().startswith("ERR") for u in units)

    print("Coverage of the draft table questions (all terms in one chunk):")
    for q, num, hits, total, cid in coverage(chunks):
        print(f"  {'OK ' if hits == total else 'ERR'} {q} #{num}: {hits}/{total} in {cid}")
        failed |= hits != total
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
