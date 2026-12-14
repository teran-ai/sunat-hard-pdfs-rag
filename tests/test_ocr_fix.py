import pytest

from src.ocr_fix import fix_degree_after_article


@pytest.mark.parametrize("ocr, fixed", [
    ("del artículo 859 de la Ley", "del artículo 85° de la Ley"),
    ("el artículo 1199 del Reglamento", "el artículo 119° del Reglamento"),
    ("Artículo 549.- Pagos", "Artículo 54°.- Pagos"),
    ("los artículos 78% y 79", "los artículos 78° y 79"),
    ("art. 69, inciso b)", "art. 6°, inciso b)"),
])
def test_fixes_a_degree_read_as_9_or_percent_after_article(ocr, fixed):
    assert fix_degree_after_article(ocr) == (fixed, 1)


@pytest.mark.parametrize("text", [
    "artículo 85° de la Ley",      # already right
    "artículo 500 de la Ley",      # a 0 is never touched
    "artículo 118 del TUO",        # does not end in 9 or %
    "artículo 1199.5",             # not the end of the token
    "tasa de 29% sobre 1 700 UIT", # not after "artículo"
    "inciso 9) del artículo",      # inciso is out of scope
])
def test_leaves_everything_else_unchanged(text):
    assert fix_degree_after_article(text) == (text, 0)


def test_lists_the_replacements_it_would_make_without_changing_the_rule():
    from src.ocr_fix import degree_fix_replacements
    text = "el artículo 859 y el artículo 119. del TUO"
    assert degree_fix_replacements(text) == [("859", "85°"), ("119", "11°")]
    assert len(degree_fix_replacements(text)) == fix_degree_after_article(text)[1]
