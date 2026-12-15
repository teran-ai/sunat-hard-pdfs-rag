"""Build a one-sheet sample of the chunks to review by hand: the table chunks of #4 p. 3 and a fixed random draw of
the other tables, a fixed random draw of #2 and of the rest, and every suspicious chunk.

    .venv/Scripts/python -m scripts.sample_chunks      (after scripts.chunk)

Output: data/processed/chunks/revision-chunks-muestra.xlsx (not versioned). One row per chunk with the reason it was
picked; "Veredicto" and "Nota" are left to fill in.
Suspicious: under SHORT_TOKENS, or a text body starting in lowercase (not a list item). A full chunk is not suspicious,
nor is a text not ending on a period: on 2026-12-15 none of 29 such chunks was cut (signatures, titles, amounts).
"""
import json
import random
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

from scripts.review_tables import BOX, HEAD, TODO, use_arial
from src import config
from src.chunker import LIST_ITEM

OUT = config.DATA_DIR / "processed" / "chunks" / "revision-chunks-muestra.xlsx"
SEED = 20261215
N_SCAN = 5                  # random chunks of #2
N_REST = 10                 # random text chunks of the other documents
N_TABLES = 10               # random table chunks besides TABLE_PAGE
SCAN_NUM = 2
TABLE_PAGE = (4, 3)         # (document #, page) whose table chunks are all in
SHORT_TOKENS = 50


def body(chunk: dict) -> str:
    """The chunk without its route line."""
    return chunk["text"].split("\n", 1)[1].strip() if "\n" in chunk["text"] else ""


def suspicions(chunk: dict) -> list[str]:
    out = []
    if chunk["n_tokens"] < SHORT_TOKENS:
        out.append(f"< {SHORT_TOKENS} tokens")
    text = body(chunk)
    if chunk["kind"] == "text" and text:
        first = next((ch for ch in text if ch.isalpha()), "")
        if first.islower() and not LIST_ITEM.match(text):        # "a) …", "c. …" start a list item
            out.append("empieza en minúscula")
    return out


def pick(chunks: list[dict], seed: int = SEED) -> list[tuple[dict, str]]:
    """Chunks in corpus order, each with the reasons it was picked."""
    rng = random.Random(seed)
    reasons: dict[str, list[str]] = {c["chunk_id"]: [] for c in chunks}
    tables = [c for c in chunks if c["kind"] == "table"]
    fixed = [c for c in tables if (c["num"], c["page_start"]) == TABLE_PAGE]
    for c in fixed:
        reasons[c["chunk_id"]].append(f"tabla #{TABLE_PAGE[0]} p. {TABLE_PAGE[1]}")
    others = [c for c in tables if c not in fixed]
    for c in rng.sample(others, min(N_TABLES, len(others))):
        reasons[c["chunk_id"]].append("tabla azar")
    scan = [c for c in chunks if c["num"] == SCAN_NUM]
    rest = [c for c in chunks if c["num"] != SCAN_NUM and c["kind"] != "table"]
    for c in rng.sample(scan, min(N_SCAN, len(scan))):
        reasons[c["chunk_id"]].append(f"azar #{SCAN_NUM}")
    for c in rng.sample(rest, min(N_REST, len(rest))):
        reasons[c["chunk_id"]].append("azar resto")
    for c in chunks:
        reasons[c["chunk_id"]] += suspicions(c)
    return [(c, "; ".join(reasons[c["chunk_id"]])) for c in chunks if reasons[c["chunk_id"]]]


def pages(chunk: dict) -> str:
    a, b = chunk["page_start"], chunk["page_end"]
    return str(a) if a == b else f"{a}-{b}"


def main() -> int:
    if not config.CHUNKS_PATH.exists():
        print(f"{config.CHUNKS_PATH} missing: run scripts.chunk")
        return 1
    with open(config.CHUNKS_PATH, encoding="utf-8") as f:
        chunks = [json.loads(line) for line in f]
    rows = pick(chunks)

    wb = Workbook()
    ws = wb.active
    ws.title = "muestra"
    head = ("chunk_id", "doc", "página", "tipo", "tokens", "motivo", "texto", "Veredicto (✅/⚠️/❌)", "Nota")
    for col, label in enumerate(head, 1):
        cell = ws.cell(row=1, column=col, value=label)
        cell.font, cell.fill, cell.border = Font(bold=True), HEAD, BOX
    verdicts = DataValidation(type="list", formula1='"✅,⚠️,❌"', allow_blank=True)
    ws.add_data_validation(verdicts)
    for r, (c, reason) in enumerate(rows, 2):
        values = (c["chunk_id"], c["num"], pages(c), c["kind"], c["n_tokens"], reason, c["text"], None, None)
        for col, value in enumerate(values, 1):
            cell = ws.cell(row=r, column=col, value=value)
            cell.border = BOX
            cell.alignment = Alignment(wrap_text=col in (6, 7, 9), vertical="top")
            if col >= 8:
                cell.fill = TODO
        verdicts.add(f"H{r}")
    for col, width in zip("ABCDEFGHI", (20, 5, 7, 6, 7, 22, 100, 10, 40)):
        ws.column_dimensions[col].width = width
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:I{len(rows) + 1}"
    use_arial(wb)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    tally: dict[str, int] = {}
    for _, reason in rows:
        for r in reason.split("; "):
            tally[r] = tally.get(r, 0) + 1
    print(f"{len(rows)} of {len(chunks)} chunks -> {OUT}")
    for r, n in sorted(tally.items(), key=lambda x: -x[1]):
        print(f"  {r:28} {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
