"""exp-ocr: measure OCR options on the synthetic scans (#2, #5) with the number recall, and write docs/exp-ocr.md.

    TESSERACT_CMD="C:/Program Files/Tesseract-OCR/tesseract.exe" .venv/Scripts/python -m scripts.exp_ocr

Options (at most 3, the default does not change without approval):
  a) render the page at 2x before Tesseract;  b) --psm 4 and --psm 6 instead of the default (3);
  c) the bounded post-correction of src/ocr_fix.py. Rule for c): applied to the text of the digital ORIGINALS of
     #2 and #5 it must change nothing; if it changes anything, it is discarded.
"""
import sys
import time
from dataclasses import dataclass
from datetime import date

from scripts.extraction_report import pct, recall_cell, score
from src import config
from src.corpus import SCANNED, by_num
from src.extract import extract_layers, ocr_pages, tesseract_version
from src.ocr_fix import fix_degree_after_article

REPORT_PATH = config.DOCS_DIR / "exp-ocr.md"


@dataclass(frozen=True)
class Variant:
    key: str
    label: str
    scale: float = 1.0
    psm: int | None = None
    fix_degree: bool = False


VARIANTS = (
    Variant("base", "Actual (1x, psm 3 por defecto, sin corrección)"),
    Variant("a", "a) Imagen escalada 2x", scale=2.0),
    Variant("b4", "b) --psm 4", psm=4),
    Variant("b6", "b) --psm 6", psm=6),
    Variant("c", "c) Corrección de ° tras \"artículo\"", fix_degree=True),
)


def run(variant: Variant, references: dict) -> dict:
    out, pages_done, seconds = {}, 0, 0.0
    for spec in SCANNED:
        pages = extract_layers(spec.scanned_path, scanned=True)
        t0 = time.perf_counter()
        ocr_pages(spec.scanned_path, pages, scale=variant.scale, psm=variant.psm, fix_degree=variant.fix_degree)
        seconds += time.perf_counter() - t0
        pages_done += len(pages)
        out[spec.num] = score(references[spec.num], "\n".join(p.ocr_text or "" for p in pages))
    out["s_per_page"] = seconds / pages_done
    return out


def zero_change_check() -> dict[int, int]:
    """Replacements that option c makes on the digital originals (must be 0 for #2 and #5)."""
    return {d.num: sum(fix_degree_after_article(p.plumber_text)[1] for p in extract_layers(d.raw_path))
            for d in (*SCANNED, by_num(1), by_num(7))}


def render(rows: list[tuple[Variant, dict]], changes: dict[int, int], tesseract: str) -> str:
    c_ok = all(changes[d.num] == 0 for d in SCANNED)
    lines = [
        "# Experimento exp-ocr: el ° y las opciones de Tesseract",
        "",
        f"Generado el {date.today().isoformat()} con `python -m scripts.exp_ocr` (Tesseract {tesseract}, `spa`, "
        f"{config.OCR_DPI} dpi base). **No editar a mano.**",
        "Mide cada opción sobre los escaneados sintéticos frente al texto del original oficial. Una sola corrida;",
        "el tiempo es solo el de Tesseract y varía entre corridas. Ninguna opción está adoptada por defecto.",
        "",
        "| Opción | Recall números #2 | Recall números #5 | CER #2 | CER #5 | Tiempo/pág. |",
        "|---|---|---|---|---|---|",
    ]
    for v, r in rows:
        lines.append(f"| {v.label} | {recall_cell(r[2].numbers)} | {recall_cell(r[5].numbers)} | {pct(r[2].cer)} "
                     f"| {pct(r[5].cer)} | {r['s_per_page']:.2f} s |".replace(f"{r['s_per_page']:.2f}",
                                                                         f"{r['s_per_page']:.2f}".replace(".", ",")))
    lines += [
        "",
        "## Regla de la opción c: 0 cambios sobre los originales digitales",
        "",
        "| Original | Reemplazos | ¿Cuenta para la regla? |",
        "|---|---|---|",
        *(f"| #{n} | {k} | {'sí' if n in (2, 5) else 'no, solo informativo'} |" for n, k in changes.items()),
        "",
        f"**Resultado:** {'cumple (0 cambios en #2 y #5)' if c_ok else 'NO cumple: la opción c se descarta'}.",
        "",
    ]
    others = {n: k for n, k in changes.items() if n not in (2, 5) and k}
    if others:
        lines += [
            "**Aviso:** en otros originales digitales la regla sí cambia algo ("
            + ", ".join(f"#{n}: {k}" for n, k in others.items())
            + "). Son números de artículo escritos sin °: si ese documento pasara por OCR, la corrección los rompería.",
            "",
        ]
    return "\n".join(lines)


def main() -> None:
    tesseract = tesseract_version()
    if tesseract is None:
        sys.exit(f"Tesseract with '{config.OCR_LANG}' not found at {config.TESSERACT_CMD}: set TESSERACT_CMD.")
    references = {d.num: "\n".join(p.plumber_text for p in extract_layers(d.raw_path)) for d in SCANNED}
    rows = []
    for v in VARIANTS:
        print(f"{v.key} ...", flush=True)
        rows.append((v, run(v, references)))
    REPORT_PATH.write_text(render(rows, zero_change_check(), tesseract), encoding="utf-8")
    print(f"written {REPORT_PATH}")


if __name__ == "__main__":
    main()
