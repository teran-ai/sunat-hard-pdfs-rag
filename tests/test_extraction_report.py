from scripts.extraction_report import DocResult, render, score
from src.corpus import by_num
from src.extract import PageExtraction


def result_of_scan():
    p = PageExtraction(1, "", "", 0, 1.0, needs_ocr=True, ocr_text="Hasta 15 UIT 10% vence 15-02",
                       ocr_raw_text="Hasta 159 UIT 10% vence 15-02")
    r = DocResult(by_num(5), "scanned/x.pdf", [p])
    reference = "Hasta 15 UIT 10% vence 15/02 y 300 UIT"
    r.page_scores[1] = r.doc_score = score(reference, p.ocr_text)
    r.page_scores_raw[1] = r.doc_score_raw = score(reference, p.ocr_raw_text)
    return r


def result_with_text_layer():
    return DocResult(by_num(1), "raw/y.pdf", [PageExtraction(1, "a" * 120, "a" * 100, 2, 0.0)])


def test_score_measures_ocr_against_the_reference():
    s = score("Tasa 10% hasta 15 UIT", "Tasa 10% hasta 15 UIT")
    assert s.cer == 0 and s.wer == 0 and s.numbers.recall == 1
    assert score("Régimen 15", "regimen 15").cer_loose == 0


def test_report_has_one_summary_row_per_document_and_page_details():
    md = render([result_with_text_layer(), result_of_scan()], "5.4.0", "2026-12-14")
    rows = [line for line in md.splitlines() if line.startswith("| #") and not line.startswith("| # |")]
    assert len(rows) == 2
    assert "| #1 | indexable | `raw/y.pdf` | 1 | 0 | 120 | 100 | 2 | 0 | 0 | — |" in rows[0]
    assert rows[1].startswith("| #5 | indexable (escaneado) |") and "75,0 % (3/4)" in rows[1]
    assert md.count("<details>") == 2 and "Tesseract 5.4.0" in md


def test_report_never_contains_extracted_text():
    md = render([result_of_scan()], "5.4.0", "2026-12-14")
    assert "vence" not in md and "Hasta 15 UIT" not in md


def test_report_gives_recall_without_and_with_the_degree_fix_and_its_caveats():
    md = render([result_of_scan()], "5.4.0", "2026-12-14")
    assert "50,0 % (2/4) | 75,0 % (3/4) |" in md          # summary: without -> with the correction
    assert "**#5:** 50,0 % (2/4) sin corrección → 75,0 % (3/4) con corrección." in md
    assert "sobreajuste" in md and "artículo 119." in md and "Descartadas" in md


def test_report_shows_the_validation_of_the_degree_fix_and_the_known_defects():
    from scripts.extraction_report import Validation
    v = Validation(by_num(1), score("art. 85 y 119", "art. 859 y 119"), score("art. 85 y 119", "art. 85 y 119"),
                   {"correctas": 16, "falsas": 1, "indeterminadas": 0})
    md = render([result_of_scan()], "5.4.0", "2026-12-14", [v])
    assert "escaneado no visto (#1" in md and "16 correctos, 1 falso, 0 indeterminados" in md
    assert "50,0 % (1/2) sin corrección → 100,0 % (2/2) con corrección" in md
    assert "## Defectos y limitaciones conocidas" in md and "celda partida" in md and "encabezados del RUC" in md
