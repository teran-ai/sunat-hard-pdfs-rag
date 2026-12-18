import xml.etree.ElementTree as ET

from scripts import readme_images as ri


def test_versioned_images_match_the_published_data():
    for name, svg in ri.images().items():
        assert (ri.OUT / name).read_text(encoding="utf-8") == svg, f"{name} is old: run python -m scripts.readme_images"


def test_every_image_is_valid_xml_with_a_title():
    for name, svg in ri.images().items():
        assert ET.fromstring(svg).findtext("{http://www.w3.org/2000/svg}title"), name


def test_progress_ends_at_the_published_score():
    dev = ri.load("evaluation")["dev"]
    assert ri.scores()[-1][1] == [dev["ok"], dev["partial"], dev["fail"]]
