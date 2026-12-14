"""exp-ocr-round2: preprocessing for the shaded headers of #5, and validation of the degree fix on an unseen scan.

    TESSERACT_CMD="C:/Program Files/Tesseract-OCR/tesseract.exe" .venv/Scripts/python -m scripts.exp_ocr_round2

1. #5 header row (8 RUC digits Tesseract does not read): Otsu binarization and, apart, removing the grey background,
   only on OCR'd pages. Measured with number recall on #5 and, as a control, on #2 (it must not drop).
2. The degree fix (adopted, tuned on #2) measured on a scan of #1 made with the same recipe and seed. #1 is only a
   validation set: it is not indexed and the rule is NOT tuned with this result.
Everything stays switched off by default. Writes docs/exp-ocr-round2.md (metrics only).
"""
import re
import sys
import time
from collections import Counter
from datetime import date

from scripts.extraction_report import pct, recall_cell, score
from src import config
from src.corpus import SCANNED, by_num
from src.extract import extract_layers, ocr_pages, tesseract_version
from src.metrics import decimals_of, numbers
from src.ocr_fix import degree_fix_replacements
from src.scan import scan_pdf

REPORT_PATH = config.DOCS_DIR / "exp-ocr-round2.md"
VALIDATION_DIR = config.SCANNED_DIR / "validation"   # not indexed
OPTIONS = ((None, "Actual (sin preprocesado)"), ("otsu", "Binarización Otsu"),
           ("degray", f"Quitar fondo gris (> {config.OCR_GRAY_THRESHOLD} → blanco)"))
_ARTICLE_RX = re.compile(r"\b(?:[Aa]rt[íi]culos?|ART[ÍI]CULOS?|[Aa]rt\.)\s+(\d{1,4})(°)?")


def reference(spec) -> str:
    return "\n".join(p.plumber_text for p in extract_layers(spec.raw_path))


def ocr(path, preprocess=None):
    pages = extract_layers(path, scanned=True)
    t0 = time.perf_counter()
    ocr_pages(path, pages, preprocess=preprocess)
    return pages, (time.perf_counter() - t0) / len(pages)


def missing(ref: str, hyp: str) -> Counter:
    r = numbers(ref)
    return r - numbers(hyp, decimals=decimals_of(r))


def task_headers() -> list[str]:
    refs = {d.num: reference(d) for d in SCANNED}
    base_missing = None
    rows = []
    for mode, label in OPTIONS:
        res = {}
        for d in SCANNED:
            pages, per_page = ocr(d.scanned_path, mode)
            text = "\n".join(p.ocr_text or "" for p in pages)
            res[d.num] = (score(refs[d.num], text), missing(refs[d.num], text), per_page)
        if base_missing is None:
            base_missing = res[5][1]                       # the 8 header digits #5 loses without preprocessing
        lost = res[5][1]
        recovered = sum(n - min(n, lost[k]) for k, n in base_missing.items())
        new_misses = sum((lost - base_missing).values())
        rows.append(f"| {label} | {recall_cell(res[5][0].numbers)} | {recovered} de {sum(base_missing.values())} "
                    f"| {new_misses} | {recall_cell(res[2][0].numbers)} | {pct(res[5][0].cer)} | {pct(res[2][0].cer)} "
                    f"| {res[5][2]:.2f} s |".replace(f"{res[5][2]:.2f}", f"{res[5][2]:.2f}".replace(".", ",")))
    return [
        "## 1. Encabezados del RUC en el #5 (fondo gris)",
        "",
        "Preprocesado solo en las páginas que pasan por OCR; la corrección del ° (adoptada) sigue activa en todas.",
        "\"Recuperados\": de los dígitos de encabezado que se pierden sin preprocesado. \"Pérdidas nuevas\": números",
        "del #5 que la opción pierde y antes no. El #2 es el control: su recall no debe bajar.",
        "",
        "| Opción | Recall #5 | Encabezados recuperados | Pérdidas nuevas #5 | Recall #2 (control) | CER #5 | CER #2 "
        "| Tiempo/pág. #5 |",
        "|---|---|---|---|---|---|---|---|",
        *rows,
        "",
    ]


def classify(replacements, ref: str) -> Counter:
    """Each replacement of the fix checked against the digital original of the same document."""
    articles = Counter((n, bool(deg)) for n, deg in _ARTICLE_RX.findall(ref))
    out = Counter()
    for read, fixed in replacements:
        if articles[(fixed[:-1], True)]:
            out["correctas"] += 1                    # the original has "artículo 85°"
        elif read[-1] == "9" and articles[(read, False)]:
            out["falsas"] += 1                       # the original has a real "artículo 119"
        else:
            out["indeterminadas"] += 1
    return out


def task_validation() -> list[str]:
    spec = by_num(1)
    dest = VALIDATION_DIR / spec.file
    scan_pdf(spec.raw_path, dest, spec.num)          # same recipe and seed as #2 and #5
    pages, _ = ocr(dest)
    ref = reference(spec)
    raw = "\n".join(p.ocr_raw_text or "" for p in pages)
    fixed = "\n".join(p.ocr_text or "" for p in pages)
    without, with_fix = score(ref, raw), score(ref, fixed)
    kinds = classify(degree_fix_replacements(raw), ref)
    total = sum(kinds.values())
    return [
        "## 2. Validación de la corrección del ° en un escaneado no visto (#1)",
        "",
        f"El #1 se rasterizó con la misma receta y semilla ({config.SCAN_SEED}) en `data/scanned/validation/`. No se",
        "indexa y la regla **no se ajusta** con este resultado: solo se mide.",
        "",
        "| | Recall de números #1 | CER #1 |",
        "|---|---|---|",
        f"| Sin corrección | {recall_cell(without.numbers)} | {pct(without.cer)} |",
        f"| Con corrección | {recall_cell(with_fix.numbers)} | {pct(with_fix.cer)} |",
        "",
        f"Reemplazos de la regla: **{total}** — correctas {kinds['correctas']}, **falsas {kinds['falsas']}**, "
        f"indeterminadas {kinds['indeterminadas']}. Correcta: el original dice \"artículo N°\"; falsa: el original "
        "dice \"artículo N9\" sin ° (como \"artículo 119.\"); indeterminada: el original no permite decidirlo.",
        "",
    ]


def main() -> None:
    tesseract = tesseract_version()
    if tesseract is None:
        sys.exit(f"Tesseract with '{config.OCR_LANG}' not found at {config.TESSERACT_CMD}: set TESSERACT_CMD.")
    out = [
        "# Experimento exp-ocr-round2",
        "",
        f"Generado el {date.today().isoformat()} con `python -m scripts.exp_ocr_round2` (Tesseract {tesseract}, `spa`, "
        f"{config.OCR_DPI} dpi). **No editar a mano.** Una sola corrida; el tiempo varía entre corridas.",
        "Nada de esto está adoptado por defecto.",
        "",
        *task_headers(),
        *task_validation(),
    ]
    REPORT_PATH.write_text("\n".join(out), encoding="utf-8")
    print(f"written {REPORT_PATH}")


if __name__ == "__main__":
    main()
