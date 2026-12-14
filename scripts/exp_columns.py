"""exp-columns: pdfplumber's default reading order against column-cropped extraction on #3 and #4 p. 3.

    .venv/Scripts/python -m scripts.exp_columns

Both outputs go to data/processed/columns/ (not versioned) for review by hand. For #3 (the El Peruano edition of
D. Leg. 1269) the single-column text of #1, the same law, is the reference: the score is the share of its 6-word
sequences that appear in the extraction. #1 is the 2023 consolidated text, so no extraction reaches 100 %; what
matters is the difference between the two methods. #4 p. 3 has no such reference: it is reviewed by hand.
Writes docs/exp-columns.md (metrics only). Nothing is adopted by default.
"""
import re
from datetime import date

import pdfplumber

from src.columns import extract_by_columns, layout
from src.config import DATA_DIR, DOCS_DIR
from src.corpus import by_num
from src.metrics import normalize_loose

OUT_DIR = DATA_DIR / "processed" / "columns"
REPORT_PATH = DOCS_DIR / "exp-columns.md"
TARGETS = ((3, (1, 2, 3, 4)), (4, (3,)))
NGRAM = 6


def for_scoring(text: str) -> list[str]:
    """Words for the continuity score: line-end hyphenation joined, then normalize_loose."""
    return normalize_loose(re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", text)).split()


def ngrams(words: list[str]) -> set[tuple[str, ...]]:
    return {tuple(words[i:i + NGRAM]) for i in range(len(words) - NGRAM + 1)}


def continuity(reference: str, text: str) -> float:
    ref = ngrams(for_scoring(reference))
    return len(ref & ngrams(for_scoring(text))) / len(ref) if ref else 0.0


def pct(x: float) -> str:
    return f"{x * 100:.1f} %".replace(".", ",")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    outputs = {}
    rows = []
    for num, pages in TARGETS:
        spec = by_num(num)
        default, cropped = [], []
        with pdfplumber.open(spec.raw_path) as pdf:
            for n in pages:
                page = pdf.pages[n - 1]
                d, c = page.extract_text() or "", extract_by_columns(page)
                stem = f"{spec.doc_id}-p{n:03d}"
                (OUT_DIR / f"{stem}.default.txt").write_text(d, encoding="utf-8")
                (OUT_DIR / f"{stem}.columns.txt").write_text(c, encoding="utf-8")
                default.append(d)
                cropped.append(c)
                rows.append(f"| #{num} p. {n} | {len(layout(page)[1]) + 1} |")
        outputs[num] = ("\n".join(default), "\n".join(cropped))

    with pdfplumber.open(by_num(1).raw_path) as pdf:
        reference = "\n".join(p.extract_text() or "" for p in pdf.pages)
    d3, c3 = outputs[3]
    lines = [
        "# Experimento exp-columns: orden de lectura en columnas",
        "",
        f"Generado el {date.today().isoformat()} con `python -m scripts.exp_columns`. **No editar a mano.** Las dos",
        "salidas por página están en `data/processed/columns/` (fuera de git) para revisarlas a mano.",
        "",
        "- **Por defecto:** `page.extract_text()` de pdfplumber, que lee cada línea de lado a lado de la página.",
        "- **Por columnas:** franja del encabezado de página y luego cada columna recortada por su bbox (`src/columns.py`);",
        "  los canales son franjas verticales de 8 pt o más sin palabras en el cuerpo.",
        "",
        "| Página | Columnas detectadas |",
        "|---|---|",
        *rows,
        "",
        f"## Continuidad en el #3 frente al texto de una columna del #1",
        "",
        f"% de las secuencias de {NGRAM} palabras del #1 (D. Leg. 1269, versión SUNAT) que aparecen seguidas en la",
        "extracción del #3 (todas sus páginas). El #1 es el texto consolidado de 2023: ningún método llega a 100 %.",
        "",
        "| Extracción del #3 | Continuidad |",
        "|---|---|",
        f"| Por defecto | {pct(continuity(reference, d3))} |",
        f"| Por columnas | {pct(continuity(reference, c3))} |",
        "",
    ]
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[10:]))
    print(f"written {REPORT_PATH}; outputs in {OUT_DIR}")


if __name__ == "__main__":
    main()
