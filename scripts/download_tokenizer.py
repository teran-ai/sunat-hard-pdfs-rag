"""Download the tokenizer.json of the embedding model once, pinned by revision and sha256, into data/models/.

    .venv/Scripts/python -m scripts.download_tokenizer [--force]
"""
import sys

from scripts.download import download, sha256_of
from src import config


def main(force: bool = False) -> int:
    path = config.TOKENIZER_PATH
    if path.exists() and sha256_of(path) == config.TOKENIZER_SHA256 and not force:
        print(f"OK  {path} (already there)")
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    download(config.TOKENIZER_URL, path)
    if sha256_of(path) != config.TOKENIZER_SHA256:
        path.unlink()
        print(f"ERR {config.TOKENIZER_URL}: sha256 does not match the pinned one")
        return 1
    print(f"OK  {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(force="--force" in sys.argv))
