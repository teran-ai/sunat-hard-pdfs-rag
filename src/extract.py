"""Per-page extraction with pypdf, pdfplumber (text and tables) and Tesseract OCR, for the extraction report."""
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pdfplumber
import pypdf
import pypdfium2 as pdfium

from src import config

_GRID_PT = 2   # resolution, in PDF points, of the mask used to measure how much of a page images cover


@dataclass
class PageExtraction:
    page: int                     # 1-based
    pypdf_text: str
    plumber_text: str
    tables: int                   # tables found by pdfplumber
    image_share: float            # share of the page area covered by images (overlaps counted once)
    needs_ocr: bool = False
    ocr_text: str | None = None       # OCR as used (with the adopted post-corrections)
    ocr_raw_text: str | None = None   # Tesseract's output before any post-correction

    @property
    def empty(self) -> bool:
        """No usable text layer: fewer than OCR_MIN_CHARS characters with pdfplumber."""
        return len(self.plumber_text.strip()) < config.OCR_MIN_CHARS


def image_share(page: pdfplumber.page.Page) -> float:
    w, h = float(page.width), float(page.height)
    if not page.images or w <= 0 or h <= 0:
        return 0.0
    mask = np.zeros((int(h // _GRID_PT) + 1, int(w // _GRID_PT) + 1), dtype=bool)
    for im in page.images:
        x0, x1 = max(0.0, im["x0"]), min(w, im["x1"])
        top, bottom = max(0.0, im["top"]), min(h, im["bottom"])
        if x1 > x0 and bottom > top:
            mask[int(top // _GRID_PT):int(bottom // _GRID_PT) + 1, int(x0 // _GRID_PT):int(x1 // _GRID_PT) + 1] = True
    return float(mask.mean())


def needs_ocr(p: PageExtraction, scanned: bool) -> bool:
    """OCR the pages of a scan, pages without a text layer and pages mostly made of images (decision 4)."""
    return scanned or p.empty or p.image_share > config.OCR_MIN_IMAGE_AREA


def extract_layers(path: Path, scanned: bool = False, layout: str = "single") -> list[PageExtraction]:
    """Text layers and tables of every page, and which pages need OCR (not run here).
    layout="columns": pdfplumber's text is read column by column (src/columns.py). Set per document in src/corpus.py,
    never detected here."""
    from src.columns import extract_by_columns
    if layout not in ("single", "columns"):
        raise ValueError(f"unknown layout: {layout!r}")
    reader = pypdf.PdfReader(path)
    pages = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages):
            p = PageExtraction(
                page=i + 1,
                pypdf_text=reader.pages[i].extract_text() or "",
                plumber_text=(extract_by_columns(page) if layout == "columns" else page.extract_text()) or "",
                tables=len(page.find_tables()),
                image_share=image_share(page),
            )
            p.needs_ocr = needs_ocr(p, scanned)
            pages.append(p)
    return pages


def ocr_pages(path: Path, pages: list[PageExtraction], dpi: int = config.OCR_DPI, scale: float = config.OCR_SCALE,
              psm: int | None = config.OCR_PSM, fix_degree: bool = config.OCR_FIX_DEGREE,
              preprocess: str | None = config.OCR_PREPROCESS) -> None:
    """Fill ocr_text on the pages that need it, with Tesseract (config.OCR_LANG) on the page rendered at dpi * scale.
    psm: Tesseract's --psm (None = its default). fix_degree: apply src/ocr_fix.py to the OCR output.
    preprocess: image preprocessing before Tesseract (src/preprocess.py), only on the pages that go through OCR.
    Corrections only ever touch ocr_text: the text layers (pypdf_text, plumber_text) are never changed."""
    import pytesseract

    from src.ocr_fix import fix_degree_after_article
    from src.preprocess import preprocess as prepare
    pytesseract.pytesseract.tesseract_cmd = config.TESSERACT_CMD
    options = f"--psm {psm}" if psm is not None else ""
    pdf = pdfium.PdfDocument(path)
    try:
        for p in pages:
            if p.needs_ocr:
                img = pdf[p.page - 1].render(scale=dpi * scale / 72, grayscale=True).to_pil()
                img = prepare(img, preprocess, config.OCR_GRAY_THRESHOLD)
                text = pytesseract.image_to_string(img, lang=config.OCR_LANG, config=options)
                p.ocr_raw_text = text
                p.ocr_text = fix_degree_after_article(text)[0] if fix_degree else text
    finally:
        pdf.close()


def tesseract_version() -> str | None:
    """Tesseract's version, or None when the binary (or its Spanish data) is not available."""
    try:
        import pytesseract
        pytesseract.pytesseract.tesseract_cmd = config.TESSERACT_CMD
        if config.OCR_LANG not in pytesseract.get_languages():
            return None
        return str(pytesseract.get_tesseract_version())
    except Exception:
        return None
