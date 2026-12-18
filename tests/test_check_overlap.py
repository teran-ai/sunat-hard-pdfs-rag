import numpy as np

from scripts import check_overlap as co

# invented questions
A = {"1": "¿Cuánto pesa el elefante gris?", "2": "¿Dónde compro pan integral?"}
B = {"7": "¿Cuánto pesa un elefante gris adulto?", "8": "¿Quién pinta la puerta?"}


def test_shared_words_ignore_accents_case_and_stopwords():
    assert co.shared_words("¿Cuánto PESA el elefante?", "el elefante pesa mucho") == 1.0
    assert co.shared_words("¿Dónde está?", "¿Cuándo es?") == 0.0          # only stopwords: nothing to compare


def test_a_pair_is_flagged_by_either_threshold():
    assert co.flagged(("1", "7", co.COSINE_MIN, 0.0)) and co.flagged(("1", "7", 0.0, co.WORDS_MIN))
    assert not co.flagged(("1", "7", co.COSINE_MIN - 0.01, co.WORDS_MIN - 0.01))


def test_a_set_against_itself_compares_each_pair_once():
    assert [p[:2] for p in co.pairs(A, None, np.eye(2))] == [("1", "2")]


def test_the_report_gives_ids_and_similarities_but_no_question():
    found = co.pairs(A, B, np.array([[0.95, 0.1], [0.2, 0.3]]))
    text = "\n".join(co.report("new vs other", found))
    assert "1 flagged of 4 pairs" in text and "#1 ~ #7  cosine 0.95" in text
    words = set().union(*(co.content_words(q) for q in [*A.values(), *B.values()]))
    assert not any(w in text for w in words)


def test_with_nothing_flagged_the_report_shows_the_closest_pairs():
    lines = co.report("x", co.pairs(A, {"8": B["8"]}, np.array([[0.1], [0.2]])), show=1)
    assert lines == ["x: 0 flagged of 2 pairs; the 1 closest:", "  #2 ~ #8  cosine 0.20  words 0%"]
