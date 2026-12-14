"""Token counting with the tokenizer of the embedding model (config.EMBEDDING_MODEL), read from a local
tokenizer.json with the `tokenizers` library only: no transformers, no torch. Get the file once with
scripts.download_tokenizer."""
from functools import lru_cache
from pathlib import Path

from src import config


@lru_cache(maxsize=1)
def _tokenizer(path: Path = config.TOKENIZER_PATH):
    from tokenizers import Tokenizer
    if not path.exists():
        raise FileNotFoundError(f"{path} missing: run .venv/Scripts/python -m scripts.download_tokenizer")
    return Tokenizer.from_file(str(path))


def count_tokens(text: str) -> int:
    """Tokens of text as the embedding model sees it, without its special tokens."""
    if not text:
        return 0
    return len(_tokenizer().encode(text, add_special_tokens=False).ids)
