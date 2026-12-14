from src.columns import find_gutters


def word(x0, x1):
    return {"x0": x0, "x1": x1}


def test_finds_the_gutter_between_two_columns_and_ignores_the_margins():
    words = [word(35, 120), word(125, 238), word(258, 380), word(385, 455)]
    assert find_gutters(words, width=489) == [248.5]


def test_a_narrow_space_between_words_is_not_a_gutter():
    assert find_gutters([word(35, 120), word(124, 238)], width=489) == []


def test_three_columns_and_no_words():
    words = [word(30, 150), word(170, 300), word(320, 450)]
    assert find_gutters(words, width=489) == [160.5, 310.5]
    assert find_gutters([], width=489) == []
