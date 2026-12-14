"""Synthetic scans: render each page to an image, degrade it like a scanner would and save an image-only PDF.

Every page gets its own random generator, seeded with (seed, document number, page number), so a page always comes
out the same whatever order or subset of documents is processed.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np
import pypdfium2 as pdfium
from PIL import Image, ImageFilter

from src import config


@dataclass(frozen=True)
class ScanParams:
    dpi: int = config.SCAN_DPI
    noise_sigma: float = config.SCAN_NOISE_SIGMA
    blur_radius: float = config.SCAN_BLUR_RADIUS
    max_rotation: float = config.SCAN_MAX_ROTATION
    jpeg_quality: int = config.SCAN_JPEG_QUALITY


@dataclass(frozen=True)
class PageScan:
    page: int            # 1-based
    rotation: float      # degrees applied
    pixels_sha256: str   # of the degraded image, independent of PDF metadata


def page_rng(seed: int, doc_num: int, page: int) -> np.random.Generator:
    return np.random.default_rng([seed, doc_num, page])


def render_page(pdf: pdfium.PdfDocument, index: int, dpi: int) -> Image.Image:
    return pdf[index].render(scale=dpi / 72, grayscale=True).to_pil().convert("L")


def degrade(img: Image.Image, rng: np.random.Generator, params: ScanParams) -> tuple[Image.Image, float]:
    """Slight rotation (white corners), light blur and gaussian noise. Returns the image and the rotation used."""
    rotation = float(rng.uniform(-params.max_rotation, params.max_rotation))
    out = img.rotate(rotation, resample=Image.Resampling.BICUBIC, expand=False, fillcolor=255)
    if params.blur_radius > 0:
        out = out.filter(ImageFilter.GaussianBlur(params.blur_radius))
    arr = np.asarray(out, dtype=np.float32)
    arr = arr + rng.normal(0.0, params.noise_sigma, arr.shape)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="L"), rotation


def scan_pdf(src: Path, dest: Path, doc_num: int, seed: int = config.SCAN_SEED,
             params: ScanParams = ScanParams()) -> list[PageScan]:
    """Write an image-only PDF of src to dest (no text layer). Returns what was applied to each page."""
    pdf = pdfium.PdfDocument(src)
    pages, report = [], []
    try:
        for i in range(len(pdf)):
            img, rotation = degrade(render_page(pdf, i, params.dpi), page_rng(seed, doc_num, i + 1), params)
            pages.append(img)
            report.append(PageScan(i + 1, rotation, sha256(img.tobytes()).hexdigest()))
    finally:
        pdf.close()
    dest.parent.mkdir(parents=True, exist_ok=True)
    pages[0].save(dest, "PDF", save_all=True, append_images=pages[1:], resolution=params.dpi,
                  quality=params.jpeg_quality)
    return report
