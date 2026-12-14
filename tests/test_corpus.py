import re

from src.config import DOCS_DIR, RAW_DIR, SCANNED_DIR
from src.corpus import DOCS, SCANNED, by_num

CORPUS_MD = (DOCS_DIR / "corpus.md").read_text(encoding="utf-8")


def test_manifest_matches_the_decisions_of_docs_corpus_md():
    assert [d.num for d in DOCS] == [1, 2, 3, 4, 5, 6, 7, 8]          # #9 was dropped
    assert {d.num for d in DOCS if d.role == "indexable"} == {1, 2, 4, 5, 6, 7, 8}
    assert {d.num for d in DOCS if d.role == "fixture"} == {3}
    assert {d.num for d in SCANNED} == {2, 5}


def test_every_url_is_official_and_listed_in_docs_corpus_md():
    for d in DOCS:
        assert d.url.startswith("https://"), d.num
        assert d.url in CORPUS_MD, f"#{d.num} url not in docs/corpus.md"


def test_ids_files_and_hashes_are_well_formed_and_unique():
    for d in DOCS:
        assert re.fullmatch(r"[0-9a-f]{64}", d.sha256), d.num
        assert d.file.endswith(".pdf") and d.pages > 0
    for field in ("doc_id", "file", "sha256", "url"):
        values = [getattr(d, field) for d in DOCS]
        assert len(values) == len(set(values)), field


def test_scans_are_indexed_instead_of_their_originals_and_the_fixture_is_not_indexed():
    assert by_num(2).indexed_path == SCANNED_DIR / by_num(2).file
    assert by_num(5).indexed_path == SCANNED_DIR / by_num(5).file
    assert by_num(1).indexed_path == RAW_DIR / by_num(1).file
    assert by_num(3).indexed_path is None


def test_column_layout_is_set_by_hand_only_for_3_and_4():
    from src.corpus import LAYOUTS
    assert {d.num for d in DOCS if d.layout == "columns"} == {3, 4}
    assert all(d.layout in LAYOUTS for d in DOCS)


def test_the_validation_scan_is_never_indexed():
    from src.corpus import VALIDATION_SCANS
    assert [d.num for d in VALIDATION_SCANS] == [1]
    for d in VALIDATION_SCANS:
        assert d.validation_scan_path.parent == SCANNED_DIR / "validation"
        assert d.indexed_path != d.validation_scan_path
