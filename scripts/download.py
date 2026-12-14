"""Download the official PDFs of the corpus into data/raw/ and check each one against its sha256.

    .venv/Scripts/python -m scripts.download            # download what is missing, check what is there
    .venv/Scripts/python -m scripts.download --force    # download again and replace files that differ

Links and hashes live in src/corpus.py. A download whose sha256 does not match is never written: the issuer changed
the file, so check the new version (and docs/corpus.md) before using it. A file already in data/raw/ with another
sha256 is reported and kept; --force replaces it with the official one.
Exits with 1 if any document is missing or does not match.
"""
import argparse
import hashlib
import sys
import tempfile
import urllib.request
from pathlib import Path

from src.config import RAW_DIR
from src.corpus import DOCS, DocSpec

USER_AGENT = "Mozilla/5.0 (compatible; corpus-fetch)"   # some official sites refuse urllib's default agent


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def download(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as resp, open(dest, "wb") as f:
        while block := resp.read(1 << 20):
            f.write(block)


def fetch(spec: DocSpec, raw_dir: Path, force: bool = False, get=download) -> tuple[bool, str]:
    """(ok, message) for one document. get(url, dest) is the downloader, replaced in the tests."""
    target = raw_dir / spec.file
    if target.exists():
        if sha256_of(target) == spec.sha256:
            return True, "ok (sha256 matches)"
        if not force:
            return False, "present but its sha256 differs from the official file: kept; --force replaces it"
    with tempfile.TemporaryDirectory(dir=raw_dir) as tmp:
        part = Path(tmp) / spec.file
        get(spec.url, part)
        got = sha256_of(part)
        if got != spec.sha256:
            return False, f"downloaded, but sha256 {got} != expected {spec.sha256}: not written (the source changed?)"
        part.replace(target)
    return True, "downloaded (sha256 matches)"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="replace files in data/raw/ whose sha256 differs")
    args = ap.parse_args()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    failed = 0
    for spec in DOCS:
        try:
            ok, msg = fetch(spec, RAW_DIR, args.force)
        except OSError as e:
            ok, msg = False, f"download failed: {e}"
        failed += not ok
        print(f"{'OK ' if ok else 'ERR'} #{spec.num} {spec.file}: {msg}")
    print(f"\n{len(DOCS) - failed}/{len(DOCS)} documents ready in {RAW_DIR}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
