import pytest

from src import config
from src.tokens import count_tokens

needs_tokenizer = pytest.mark.skipif(not config.TOKENIZER_PATH.exists(),
                                     reason="run scripts.download_tokenizer first")


def test_the_tokenizer_is_pinned_and_local():
    assert config.TOKENIZER_REVISION in config.TOKENIZER_URL
    assert config.TOKENIZER_PATH.is_relative_to(config.DATA_DIR)   # data/ is never versioned


@needs_tokenizer
def test_counts_without_special_tokens_and_grows_with_text():
    assert count_tokens("") == 0
    one = count_tokens("Artículo 5.- Tasa del Impuesto")
    assert 0 < one < count_tokens("Artículo 5.- Tasa del Impuesto. " * 3)
