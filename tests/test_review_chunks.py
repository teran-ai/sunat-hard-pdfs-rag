from scripts.review_chunks import image_bbox


def test_the_image_shows_the_table_and_the_space_above_it_inside_the_page():
    assert image_bbox([36, 242, 239, 398], 489, 780, above=90) == (36, 152, 239, 398)
    assert image_bbox([-2, 40, 500, 790], 489, 780, above=90) == (0.0, 0.0, 489, 780)
