"""Save what pdfplumber extracts as tables from a few pages, one CSV per table, for review by hand.

    .venv/Scripts/python -m scripts.dump_tables

Output: data/processed/tables/<doc_id>-p<page>-t<n>.csv (UTF-8 with BOM, so Excel shows the accents). Not versioned.
pdfplumber's default settings, the same as docs/extraction-report.md. Nothing else is done with the tables yet.
"""
import csv
import sys
from pathlib import Path

import pdfplumber

from src.config import DATA_DIR
from src.corpus import by_num

TABLES_DIR = DATA_DIR / "processed" / "tables"
PAGES = ((1, 4), (4, 3), (6, 3), (6, 14), (7, 63))   # (document #, page), chosen for the draft questions


def write_tables(tables: list[list[list[str | None]]], folder: Path, stem: str) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for n, table in enumerate(tables, 1):
        path = folder / f"{stem}-t{n}.csv"
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f).writerows([["" if cell is None else cell for cell in row] for row in table])
        paths.append(path)
    return paths


def main() -> None:
    missing = 0
    for num, page in PAGES:
        spec = by_num(num)
        if not spec.raw_path.exists():
            print(f"ERR #{num}: {spec.file} missing, run scripts.download")
            missing += 1
            continue
        with pdfplumber.open(spec.raw_path) as pdf:
            tables = pdf.pages[page - 1].extract_tables()
        paths = write_tables(tables, TABLES_DIR, f"{spec.doc_id}-p{page:03d}")
        shapes = ", ".join(f"{len(t)}x{max((len(r) for r in t), default=0)}" for t in tables) or "none"
        print(f"#{num} p{page}: {len(tables)} table(s) [{shapes}] -> {', '.join(p.name for p in paths) or '-'}")
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
