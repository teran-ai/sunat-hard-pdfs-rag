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
# exp-ocr (docs/exp-ocr.md): switched off until approved
OCR_SCALE = 1.0             # render at OCR_DPI * OCR_SCALE (option a: 2.0)
OCR_PSM: int | None = None  # Tesseract page segmentation mode; None = its default, 3 (option b: 4 or 6)
OCR_FIX_DEGREE = False      # src/ocr_fix.py after OCR (option c)
OCR_MIN_CHARS = 50          # a page with fewer extracted characters is OCR'd
OCR_MIN_IMAGE_AREA = 0.5    # a page whose images cover more than this share of its area is OCR'd
