"""Compare pypdf, pdfplumber (text and tables) and Tesseract OCR page by page, and write docs/extraction-report.md.

    TESSERACT_CMD="C:/Program Files/Tesseract-OCR/tesseract.exe" .venv/Scripts/python -m scripts.extraction_report

For each document of src/corpus.py it analyzes the file that would be indexed (the synthetic scan for #2 and #5) and
the fixture #3. On the scans, the OCR is measured against the official original's text (pdfplumber): CER, WER and
number recall. The report holds metrics only; the extracted texts go to data/processed/extraction/ (not versioned)
for inspection. Run scripts.download and scripts.make_scans first.
"""
import platform
import sys
from dataclasses import dataclass, field
from datetime import date
from importlib.metadata import version

from src import config
from src.corpus import DOCS, VALIDATION_SCANS, DocSpec
from src.extract import PageExtraction, extract_layers, ocr_pages, tesseract_version
from src.metrics import NumberRecall, cer, normalize_basic, normalize_loose, number_recall, wer
from src.ocr_fix import classify_degree_fixes, degree_fix_replacements

REPORT_PATH = config.DOCS_DIR / "extraction-report.md"
TEXT_DIR = config.DATA_DIR / "processed" / "extraction"


@dataclass
class OcrScore:
    cer: float | None
    wer: float | None
    cer_loose: float | None
    wer_loose: float | None
    numbers: NumberRecall


def score(reference: str, hypothesis: str) -> OcrScore:
    rb, hb = normalize_basic(reference), normalize_basic(hypothesis)
    rl, hl = normalize_loose(reference), normalize_loose(hypothesis)
    return OcrScore(cer(rb, hb), wer(rb, hb), cer(rl, hl), wer(rl, hl), number_recall(reference, hypothesis))


@dataclass
class DocResult:
    spec: DocSpec
    analyzed: str                                         # file name and folder analyzed
    pages: list[PageExtraction]
    page_scores: dict[int, OcrScore] = field(default_factory=dict)
    doc_score: OcrScore | None = None
    page_scores_raw: dict[int, OcrScore] = field(default_factory=dict)   # OCR before the post-corrections
    doc_score_raw: OcrScore | None = None


def analyze(spec: DocSpec) -> DocResult:
    path = spec.indexed_path or spec.raw_path
    pages = extract_layers(path, scanned=spec.scanned, layout=spec.layout)
    ocr_pages(path, pages)
    result = DocResult(spec, f"{path.parent.name}/{path.name}", pages)
    if spec.scanned:   # ground truth: the official original, page by page
        reference = extract_layers(spec.raw_path)
        for p, ref in zip(pages, reference):
            result.page_scores[p.page] = score(ref.plumber_text, p.ocr_text or "")
            result.page_scores_raw[p.page] = score(ref.plumber_text, p.ocr_raw_text or "")
        ref_text = "\n".join(r.plumber_text for r in reference)
        result.doc_score = score(ref_text, "\n".join(p.ocr_text or "" for p in pages))
        result.doc_score_raw = score(ref_text, "\n".join(p.ocr_raw_text or "" for p in pages))
        save_texts(spec, reference, suffix="ref", attr="plumber_text")
    save_texts(spec, pages)
    return result


def save_texts(spec: DocSpec, pages: list[PageExtraction], suffix: str = "", attr: str = "") -> None:
    folder = TEXT_DIR / spec.doc_id
    folder.mkdir(parents=True, exist_ok=True)
    for p in pages:
        if suffix:
            (folder / f"p{p.page:03d}.{suffix}.txt").write_text(getattr(p, attr), encoding="utf-8")
            continue
        (folder / f"p{p.page:03d}.pypdf.txt").write_text(p.pypdf_text, encoding="utf-8")
        (folder / f"p{p.page:03d}.pdfplumber.txt").write_text(p.plumber_text, encoding="utf-8")
        if p.ocr_text is not None:
            (folder / f"p{p.page:03d}.ocr.txt").write_text(p.ocr_text, encoding="utf-8")


# ---- markdown --------------------------------------------------------------------------------------------------

def pct(x: float | None) -> str:
    return "—" if x is None else f"{x * 100:.1f} %".replace(".", ",")


def num(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def recall_cell(r: NumberRecall | None) -> str:
    if r is None or not r.total:
        return "—"
    return f"{pct(r.recall)} ({r.found}/{r.total})"


def chars(text: str | None) -> int:
    return len((text or "").strip())


def summary_row(r: DocResult) -> str:
    ps = r.pages
    ocr = [p for p in ps if p.needs_ocr]
    s = r.doc_score
    cells = [
        f"#{r.spec.num}", r.spec.role + (" (escaneado)" if r.spec.scanned else ""), f"`{r.analyzed}`", str(len(ps)),
        str(sum(p.empty for p in ps)),
        num(sum(chars(p.pypdf_text) for p in ps)), num(sum(chars(p.plumber_text) for p in ps)),
        str(sum(p.tables for p in ps)), str(len(ocr)), num(sum(chars(p.ocr_text) for p in ocr)),
        pct(s.cer) if s else "—", pct(s.wer) if s else "—",
        pct(s.cer_loose) if s else "—", pct(s.wer_loose) if s else "—",
        recall_cell(r.doc_score_raw.numbers) if r.doc_score_raw else "—",
        recall_cell(s.numbers) if s else "—",
    ]
    return "| " + " | ".join(cells) + " |"


def page_table(r: DocResult) -> list[str]:
    head = ["Pág.", "pypdf", "pdfplumber", "Tablas", "% imagen", "OCR", "Chars OCR"]
    if r.page_scores:
        head += ["CER", "WER", "CER norm.", "WER norm.", "Recall sin corr.", "Recall números"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for p in r.pages:
        cells = [str(p.page), num(chars(p.pypdf_text)), num(chars(p.plumber_text)) + (" ⚠️" if p.empty else ""),
                 str(p.tables), pct(p.image_share), "sí" if p.needs_ocr else "no",
                 num(chars(p.ocr_text)) if p.needs_ocr else "—"]
        if r.page_scores:
            s = r.page_scores[p.page]
            cells += [pct(s.cer), pct(s.wer), pct(s.cer_loose), pct(s.wer_loose),
                      recall_cell(r.page_scores_raw[p.page].numbers), recall_cell(s.numbers)]
        lines.append("| " + " | ".join(cells) + " |")
    return lines


@dataclass
class Validation:
    """The degree fix measured on a scan it was not tuned on (VALIDATION_SCANS, never indexed)."""
    spec: DocSpec
    without: OcrScore
    with_fix: OcrScore
    kinds: dict[str, int]


def validate(spec: DocSpec) -> Validation:
    pages = extract_layers(spec.validation_scan_path, scanned=True)
    ocr_pages(spec.validation_scan_path, pages)
    reference = "\n".join(p.plumber_text for p in extract_layers(spec.raw_path, layout=spec.layout))
    raw = "\n".join(p.ocr_raw_text or "" for p in pages)
    kinds = classify_degree_fixes(degree_fix_replacements(raw), reference)
    return Validation(spec, score(reference, raw), score(reference, "\n".join(p.ocr_text or "" for p in pages)),
                      {k: kinds[k] for k in ("correctas", "falsas", "indeterminadas")})


def degree_fix_section(results: list[DocResult], validations: list[Validation] = ()) -> list[str]:
    """The adopted post-OCR correction, with the recall without and with it (decision of 2026-12-14)."""
    if not config.OCR_FIX_DEGREE:
        return ["La corrección posterior del ° está **apagada** (`OCR_FIX_DEGREE = False`).", ""]
    lines = [
        "## Corrección del ° tras \"artículo\" (adoptada)",
        "",
        "Tesseract lee el ° de \"artículo 85°\" como `9` o `%`. `src/ocr_fix.py` lo repone **solo en el texto que pasó",
        "por OCR**, nunca en una capa de texto digital (lo garantiza `tests/test_extract.py`). \"Recall sin corr.\" es",
        "la salida de Tesseract tal cual; \"Recall números\", con la corrección.",
        "Reglas generales: el número tras \"artículo\" que termina en 9 o %; el segundo de \"artículos 78° y 849\" (9, 0",
        "o %, si queda mayor que el primero), y \"N9\" + espacio + número → \"N°\". Las dos últimas (2026-12-15) no",
        "cambian nada en el texto de ningún original digital.",
        "",
    ]
    for r in results:
        if r.doc_score_raw:
            lines.append(f"- **#{r.spec.num}:** {recall_cell(r.doc_score_raw.numbers)} sin corrección → "
                         f"{recall_cell(r.doc_score.numbers)} con corrección.")
    lines += [
        "- **Riesgo de sobreajuste:** la regla se ajustó mirando los errores del mismo #2 con que se mide.",
        "- **Caso conocido:** un número de artículo real que termina en 9 y se escribe sin ° (\"artículo 119.\", como",
        "  en el original del #1) se cambiaría a \"11°\" si ese documento pasara por OCR.",
        "- **Limitación conocida:** \"artículo 8590\" (85° en el #2) termina en 0 y no está en un plural: no se corrige.",
        "- **Descartadas** (`docs/exp-ocr.md`): imagen 2x y `--psm` 4 / 6.",
        "",
    ]
    for v in validations:
        total = sum(v.kinds.values())
        lines += [
            f"**Validación en un escaneado no visto (#{v.spec.num}, misma receta y semilla, no se indexa):** "
            f"{recall_cell(v.without.numbers)} sin corrección → {recall_cell(v.with_fix.numbers)} con corrección; "
            f"{total} reemplazos: {plural(v.kinds['correctas'], 'correcto')}, {plural(v.kinds['falsas'], 'falso')}, "
            f"{plural(v.kinds['indeterminadas'], 'indeterminado')}. La regla no se ajustó con este resultado.",
            "",
        ]
    return lines


def plural(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


KNOWN_DEFECTS = [
    "## Defectos y limitaciones conocidas",
    "",
    "- **#5, encabezados del RUC:** Tesseract no lee 8 dígitos de las celdas con fondo gris. Binarización Otsu y",
    "  quitar el fondo gris se descartaron (`docs/exp-ocr-round2.md`): ninguna mantiene el recall del #2.",
    "- **#4 p. 3, celda partida:** con la extracción por columnas, la celda de dos líneas \"Buenos Contribuyentes y",
    "  sujetos no obligados a inscribirse en el RUC\" queda partida alrededor de su fecha. Sin corregir todavía.",
    "- **Corrección del °:** cambia un \"artículo 119.\" real sin ° (#1) si esa página pasa por OCR.",
    "",
]


def render(results: list[DocResult], tesseract: str, today: str, validations: list[Validation] = ()) -> str:
    out = [
        "# Reporte de extracción",
        "",
        f"Generado el {today} con `python -m scripts.extraction_report`. **No editar a mano.** Solo métricas: los textos",
        "extraídos quedan en `data/processed/extraction/` (fuera de git).",
        "",
        "## Cómo se mide",
        "",
        f"- **Archivo analizado:** el que se indexaría. Para el #2 y el #5 es el escaneado sintético de `data/scanned/`; el",
        "  #3 es el fixture de columnas y no se indexa.",
        f"- **Página vacía (⚠️):** menos de {config.OCR_MIN_CHARS} caracteres con pdfplumber.",
        f"- **OCR:** Tesseract {tesseract} (`{config.OCR_LANG}`), página renderizada a {config.OCR_DPI} dpi. Se aplica a",
        f"  todas las páginas de los escaneados, a las páginas vacías y a las que tienen más de "
        f"{pct(config.OCR_MIN_IMAGE_AREA)} de su área en imágenes.",
        "- **Tablas:** `find_tables()` de pdfplumber con la configuración por defecto (bordes dibujados).",
        "- **Columnas:** el #3 y el #4 llevan `layout=\"columns\"` en `src/corpus.py`: su texto de pdfplumber se lee",
        "  columna por columna (`src/columns.py`). Es un flag por documento, sin autodetección.",
        "- **CER / WER:** OCR del escaneado frente al texto del original oficial (pdfplumber), página por página y por",
        "  documento. Primero normalizando solo espacios; después (\"norm.\") además en minúsculas, sin tildes y sin",
        "  puntuación.",
        "- **Recall de números:** % de los números y fechas del original que aparecen en el OCR, sin importar el orden",
        "  y contando repeticiones (normalizados: 1 000 = 1000, 29,50 = 29.50, 15/02 = 15-02). Un decimal del OCR",
        "  (\"0,1\") solo cuenta como decimal si el original lo tiene; si no, sus dígitos cuentan por separado.",
        "- **Ojo con el #5:** es una tabla. Si el OCR la lee en otro orden que el original, el CER y el WER suben aunque",
        "  cada celda esté bien; por eso el recall de números es la cifra más útil ahí.",
        "",
        "## Resumen por documento",
        "",
        "| # | Rol | Archivo analizado | Págs. | Vacías | Chars pypdf | Chars pdfplumber | Tablas | Págs. OCR "
        "| Chars OCR | CER | WER | CER norm. | WER norm. | Recall sin corr. | Recall números |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
        *(summary_row(r) for r in results),
        "",
        *degree_fix_section(results, validations),
        *KNOWN_DEFECTS,
        "## Detalle por página",
    ]
    for r in results:
        out += ["", f"<details><summary><b>#{r.spec.num} · {r.spec.title}</b> (<code>{r.analyzed}</code>)</summary>",
                "", *page_table(r), "", "</details>"]
    versions = ", ".join(f"{p} {version(p)}" for p in ("pypdf", "pdfplumber", "pypdfium2", "pytesseract", "jiwer"))
    out += ["", f"Entorno: Python {platform.python_version()}, {versions}, semilla de escaneo {config.SCAN_SEED}.", ""]
    return "\n".join(out)


def main() -> None:
    tesseract = tesseract_version()
    if tesseract is None:
        sys.exit(f"Tesseract with '{config.OCR_LANG}' not found at {config.TESSERACT_CMD}: set TESSERACT_CMD.")
    missing = [d for d in DOCS if not (d.indexed_path or d.raw_path).exists() or not d.raw_path.exists()]
    missing += [d for d in VALIDATION_SCANS if not d.validation_scan_path.exists()]
    if missing:
        sys.exit("Missing files: " + ", ".join(f"#{d.num}" for d in missing)
                 + ". Run scripts.download and scripts.make_scans.")
    results = []
    for spec in DOCS:
        print(f"#{spec.num} {spec.file} ...", flush=True)
        results.append(analyze(spec))
    validations = [validate(spec) for spec in VALIDATION_SCANS]
    REPORT_PATH.write_text(render(results, tesseract, date.today().isoformat(), validations), encoding="utf-8")
    print(f"written {REPORT_PATH}")


if __name__ == "__main__":
    main()
