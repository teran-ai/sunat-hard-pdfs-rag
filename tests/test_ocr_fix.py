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


@pytest.mark.parametrize("ocr, fixed", [
    ("los artículos 78° y 849 del Reglamento", "los artículos 78° y 84° del Reglamento"),
    ("los artículos 78° y 840 del Reglamento", "los artículos 78° y 84° del Reglamento"),
    ("el Decreto Legislativo N9 1269, se creó", "el Decreto Legislativo N° 1269, se creó"),
])
def test_fixes_the_second_article_of_a_plural_and_a_number_sign(ocr, fixed):
    assert fix_degree_after_article(ocr) == (fixed, 1)


def test_the_plural_rule_sees_the_degree_the_first_rule_restored():
    assert fix_degree_after_article("Sustitúyase los artículos 789 y 840 del Reglamento") == (
        "Sustitúyase los artículos 78° y 84° del Reglamento", 2)


@pytest.mark.parametrize("text", [
    "los artículos 78 y 840 del TUO",     # the first has no °: a 0 may be real
    "los artículos 78° y 84° del TUO",    # already right
    "el artículo 78° y 840 soles",        # singular: no list of articles
    "N9-1269 y N9",                       # not "N9" + space + number
    "el anexo AN9 2",                     # not a word of its own
])
def test_the_new_rules_leave_everything_else_unchanged(text):
    assert fix_degree_after_article(text) == (text, 0)


def test_plural_and_number_sign_replacements_are_checked_against_the_original():
    from src.ocr_fix import classify_degree_fixes, degree_fix_replacements
    reps = degree_fix_replacements("los artículos 78% y 849 y el Decreto N9 1269")
    assert reps == [("78%", "78°"), ("849", "84°"), ("N9", "N°")]
    assert classify_degree_fixes(reps, "los artículos 78º y 84º y el Decreto Nº 1269") == {"correctas": 3}
