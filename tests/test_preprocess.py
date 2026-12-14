import numpy as np
import pytest
from PIL import Image

from src import config
from src.preprocess import binarize_otsu, otsu_threshold, preprocess, remove_gray


def image(values):
    return Image.fromarray(np.array(values, dtype=np.uint8), mode="L")


def test_otsu_splits_text_from_a_shaded_background():
    gray = np.array([30] * 100 + [190] * 300, dtype=np.uint8)
    t = otsu_threshold(gray)
    assert 30 <= t < 190
    out = np.asarray(binarize_otsu(image([[30, 190, 250]])))
    assert out.tolist() == [[0, 255, 255]]


def test_remove_gray_whitens_shading_and_keeps_text_untouched():
    out = np.asarray(remove_gray(image([[20, 120, 150, 151, 190, 240]]), threshold=150))
    assert out.tolist() == [[20, 120, 150, 255, 255, 255]]


def test_preprocessing_is_off_by_default_and_rejects_unknown_modes():
    assert config.OCR_PREPROCESS is None
    img = image([[10, 200]])
    assert preprocess(img, None, 150) is img
    with pytest.raises(ValueError):
        preprocess(img, "sharpen", 150)
