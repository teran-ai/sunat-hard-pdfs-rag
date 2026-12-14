import numpy as np
import pypdf
import pytest
from PIL import Image, ImageDraw

from src.scan import ScanParams, degrade, page_rng, scan_pdf

PARAMS = ScanParams(dpi=72)   # small images keep the tests fast


@pytest.fixture
def text_pdf(tmp_path):
    """A 2-page PDF to scan."""
    pages = []
    for n in (1, 2):
        img = Image.new("L", (300, 200), 255)
        ImageDraw.Draw(img).text((20, 80), f"Pagina {n}: tasa 10% hasta 15 UIT", fill=0)
        pages.append(img)
    path = tmp_path / "in.pdf"
    pages[0].save(path, "PDF", save_all=True, append_images=pages[1:], resolution=72)
    return path


def test_same_seed_gives_the_same_pixels(text_pdf, tmp_path):
    a = scan_pdf(text_pdf, tmp_path / "a.pdf", doc_num=2, seed=7, params=PARAMS)
    b = scan_pdf(text_pdf, tmp_path / "b.pdf", doc_num=2, seed=7, params=PARAMS)
    assert a == b


def test_another_seed_or_document_changes_the_pixels(text_pdf, tmp_path):
    base = scan_pdf(text_pdf, tmp_path / "a.pdf", doc_num=2, seed=7, params=PARAMS)
    other_seed = scan_pdf(text_pdf, tmp_path / "b.pdf", doc_num=2, seed=8, params=PARAMS)
    other_doc = scan_pdf(text_pdf, tmp_path / "c.pdf", doc_num=5, seed=7, params=PARAMS)
    assert base[0].pixels_sha256 != other_seed[0].pixels_sha256
    assert base[0].pixels_sha256 != other_doc[0].pixels_sha256


def test_the_scan_keeps_the_pages_and_has_no_text_layer(text_pdf, tmp_path):
    report = scan_pdf(text_pdf, tmp_path / "out.pdf", doc_num=2, params=PARAMS)
    reader = pypdf.PdfReader(tmp_path / "out.pdf")
    assert len(report) == len(reader.pages) == 2
    assert all(not (p.extract_text() or "").strip() for p in reader.pages)


def test_rotation_stays_within_the_limit_and_noise_is_light():
    img = Image.new("L", (200, 200), 255)
    for page in range(1, 50):
        out, rotation = degrade(img, page_rng(20261214, 2, page), ScanParams(blur_radius=0))
        assert abs(rotation) <= ScanParams().max_rotation
    # a white page stays almost white: noise only, no content added
    assert abs(float(np.asarray(out).mean()) - 255) < 10
