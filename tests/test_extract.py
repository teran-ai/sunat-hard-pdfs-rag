import pytest
from PIL import Image, ImageDraw, ImageFont

from src import config
from src.extract import PageExtraction, extract_layers, needs_ocr, ocr_pages, tesseract_version


def text_pdf(path, lines):
    """A minimal one-page PDF with a real text layer (Helvetica), xref offsets computed."""
    def literal(t):
        return t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = "BT /F1 12 Tf 72 720 Td 14 TL " + " ".join(f"({literal(t)}) '" for t in lines) + " ET"
    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> "
        "/Contents 5 0 R >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream",
    ]
    out, offsets = "%PDF-1.4\n", []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{body}\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n" + "".join(f"{o:010d} 00000 n \n" for o in offsets)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    path.write_bytes(out.encode("latin-1"))
    return path


def image_pdf(path, text):
    img = Image.new("L", (1240, 400), 255)
    ImageDraw.Draw(img).text((60, 150), text, fill=0, font=ImageFont.load_default(size=56))
    img.save(path, "PDF", resolution=150)
    return path


def page(chars=0, image_share=0.0):
    return PageExtraction(1, "x" * chars, "x" * chars, 0, image_share)


def test_which_pages_need_ocr():
    assert needs_ocr(page(chars=500), scanned=True)                      # every page of a scan
    assert needs_ocr(page(chars=config.OCR_MIN_CHARS - 1), scanned=False)  # no text layer
    assert needs_ocr(page(chars=500, image_share=0.6), scanned=False)    # mostly screenshots
    assert not needs_ocr(page(chars=500, image_share=0.3), scanned=False)


def test_text_layer_is_read_and_not_sent_to_ocr(tmp_path):
    lines = ["Regimen MYPE Tributario: tasa de 10 por ciento hasta 15 UIT", "y 29,50 por ciento sobre el exceso."]
    [p] = extract_layers(text_pdf(tmp_path / "t.pdf", lines))
    assert "15 UIT" in p.pypdf_text and "15 UIT" in p.plumber_text
    assert not p.empty and p.image_share == 0.0 and not p.needs_ocr


def test_an_image_only_page_is_empty_covered_by_images_and_needs_ocr(tmp_path):
    [p] = extract_layers(image_pdf(tmp_path / "i.pdf", "Hasta 300 UIT"))
    assert p.empty and p.image_share > 0.9 and p.needs_ocr


@pytest.mark.skipif(tesseract_version() is None, reason="Tesseract with spa not available (TESSERACT_CMD)")
def test_ocr_reads_an_image_page(tmp_path):
    path = image_pdf(tmp_path / "i.pdf", "Hasta 300 UIT: tasa 1%")
    pages = extract_layers(path)
    ocr_pages(path, pages)
    assert "300 UIT" in pages[0].ocr_text


def test_the_degree_fix_is_on_by_default_and_only_touches_ocr_output(tmp_path, monkeypatch):
    """Option c (adopted): never applied to a text layer, only to pages that went through OCR."""
    import pytesseract
    assert config.OCR_FIX_DEGREE is True
    monkeypatch.setattr(pytesseract, "image_to_string", lambda img, lang, config: "el articulo 859 del Reglamento")

    # a digital page with a real "articulo 119." (no degree sign): the rule would break it, so it must not run there
    digital = text_pdf(tmp_path / "t.pdf", ["Segun el inciso b) del articulo 119.", "En dicho caso: tasa 10 por ciento."])
    pages = extract_layers(digital)
    before = (pages[0].pypdf_text, pages[0].plumber_text)
    ocr_pages(digital, pages)
    assert not pages[0].needs_ocr and pages[0].ocr_text is None
    assert (pages[0].pypdf_text, pages[0].plumber_text) == before and "articulo 119." in before[1]

    # an image page goes through OCR: the output is fixed, and the raw output is kept to report both figures
    scan = image_pdf(tmp_path / "i.pdf", "articulo 85")
    pages = extract_layers(scan, scanned=True)
    ocr_pages(scan, pages)
    assert pages[0].ocr_raw_text == "el articulo 859 del Reglamento"
    assert pages[0].ocr_text == "el articulo 85° del Reglamento"
    assert pages[0].plumber_text == ""


def positioned_pdf(path, items):
    """A one-page PDF with text at given (x, y) positions, y from the bottom."""
    stream = " ".join(f"BT /F1 11 Tf {x} {y} Td ({t}) Tj ET" for x, y, t in items)
    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> "
        "/Contents 5 0 R >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream",
    ]
    out, offsets = "%PDF-1.4\n", []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{body}\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n" + "".join(f"{o:010d} 00000 n \n" for o in offsets)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    path.write_bytes(out.encode("latin-1"))
    return path


@pytest.fixture
def two_columns(tmp_path):
    items = [(40, 760, "NORMAS LEGALES encabezado")]
    for i, y in enumerate((700, 686, 672)):
        items += [(40, y, f"izquierda linea {i}"), (320, y, f"derecha linea {i}")]
    return positioned_pdf(tmp_path / "cols.pdf", items)


def test_layout_columns_reads_each_column_top_to_bottom(two_columns):
    [p] = extract_layers(two_columns, layout="columns")
    lines = [line for line in p.plumber_text.splitlines() if line.strip()]
    assert lines == ["NORMAS LEGALES encabezado", "izquierda linea 0", "izquierda linea 1", "izquierda linea 2",
                     "derecha linea 0", "derecha linea 1", "derecha linea 2"]


def test_without_the_flag_nothing_is_detected_and_lines_cross_the_page(two_columns):
    [p] = extract_layers(two_columns)
    assert "izquierda linea 0 derecha linea 0" in p.plumber_text


def test_unknown_layout_is_rejected(two_columns):
    with pytest.raises(ValueError):
        extract_layers(two_columns, layout="auto")
