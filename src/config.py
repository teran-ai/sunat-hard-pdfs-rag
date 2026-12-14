"""Project configuration: paths and parameters shared by the scripts."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"          # official PDFs, as downloaded (sha256-checked)
SCANNED_DIR = DATA_DIR / "scanned"  # synthetic scans made from RAW_DIR
DOCS_DIR = ROOT / "docs"

# Synthetic scans (docs/corpus.md, decision 1)
SCAN_SEED = 20261214
SCAN_DPI = 200
SCAN_NOISE_SIGMA = 8.0      # gaussian noise, in grey levels (0-255)
SCAN_BLUR_RADIUS = 0.5
SCAN_MAX_ROTATION = 0.8     # degrees, drawn per page in [-max, +max]
SCAN_JPEG_QUALITY = 75

# Tesseract binary: not on PATH on purpose. Set TESSERACT_CMD to tesseract.exe.
TESSERACT_CMD = os.environ.get("TESSERACT_CMD", r"C:\Program Files\Tesseract-OCR\tesseract.exe")
OCR_LANG = "spa"
OCR_DPI = SCAN_DPI          # render pages for OCR at the scans' own resolution (no resampling)
# exp-ocr (docs/exp-ocr.md, docs/bitacora.md 2026-12-14). Number recall #2 / #5, default = 74.0 % / 92.3 %.
OCR_SCALE = 1.0             # option a (2.0) DISCARDED: 73.2 % / 81.7 %, twice the time
OCR_PSM: int | None = None  # option b DISCARDED: psm 4 = 74.0 % / 91.3 %, psm 6 = 74.0 % / 90.4 %; None = default 3
# option c ADOPTED: src/ocr_fix.py on OCR output only (never on text layers): #2 74.0 % -> 94.3 %, #5 unchanged.
# Tuned on #2 itself (overfitting risk); known false positive: "artículo 119." written without °, as in #1.
OCR_FIX_DEGREE = True
# exp-ocr-round2 (docs/exp-ocr-round2.md), both DISCARDED: number recall #5 / #2, default = 92.3 % / 94.3 %.
# otsu = 89.4 % / 92.7 % (0 of 8 #5 headers); degray = 94.2 % / 93.5 % (2 of 8 headers, but #2 drops).
OCR_PREPROCESS: str | None = None   # None | "otsu" (binarize) | "degray" (shaded background -> white)
OCR_GRAY_THRESHOLD = 150            # degray: lighter pixels become white. #5 shaded cells measure ~190, text < 128
OCR_MIN_CHARS = 50          # a page with fewer extracted characters is OCR'd
OCR_MIN_IMAGE_AREA = 0.5    # a page whose images cover more than this share of its area is OCR'd
