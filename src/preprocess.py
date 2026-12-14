"""Image preprocessing before Tesseract (exp-ocr-round2). Off by default (config.OCR_PREPROCESS)."""
import numpy as np
from PIL import Image


def otsu_threshold(gray: np.ndarray) -> int:
    """Otsu's threshold of an 8-bit grey image: the level that best separates dark from light pixels."""
    hist = np.bincount(gray.ravel(), minlength=256).astype(np.float64)
    total = hist.sum()
    levels = np.arange(256)
    w0 = np.cumsum(hist)                       # pixels at or below each level
    sum0 = np.cumsum(hist * levels)
    w1 = total - w0
    mu0 = np.divide(sum0, w0, out=np.zeros(256), where=w0 > 0)
    mu1 = np.divide(sum0[-1] - sum0, w1, out=np.zeros(256), where=w1 > 0)
    between = w0 * w1 * (mu0 - mu1) ** 2
    return int(np.argmax(between))


def binarize_otsu(img: Image.Image) -> Image.Image:
    """Black and white: pixels darker than or equal to Otsu's threshold become black, the rest white."""
    gray = np.asarray(img.convert("L"))
    return Image.fromarray(np.where(gray > otsu_threshold(gray), 255, 0).astype(np.uint8), mode="L")


def remove_gray(img: Image.Image, threshold: int) -> Image.Image:
    """Light pixels (shaded cells, paper noise) become white; darker ones, the text, are kept as they are."""
    gray = np.asarray(img.convert("L"))
    return Image.fromarray(np.where(gray > threshold, 255, gray).astype(np.uint8), mode="L")


def preprocess(img: Image.Image, mode: str | None, gray_threshold: int) -> Image.Image:
    if mode is None:
        return img
    if mode == "otsu":
        return binarize_otsu(img)
    if mode == "degray":
        return remove_gray(img, gray_threshold)
    raise ValueError(f"unknown OCR preprocessing: {mode!r}")
