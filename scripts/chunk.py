"""Chunk the indexable corpus into data/processed/chunks.jsonl (one JSON object per line).

    TESSERACT_CMD="C:/Program Files/Tesseract-OCR/tesseract.exe" .venv/Scripts/python -m scripts.chunk

Needs data/raw/ and data/scanned/ (scripts.download, scripts.make_scans) and the tokenizer
(scripts.download_tokenizer). Summary: scripts.report_chunks.
"""
import json
import sys

from src import config
from src.chunker import chunk_document, indexable


def main() -> int:
    missing = [d for d in indexable() if not d.indexed_path.exists()]
    if missing:
        print("Missing files: " + ", ".join(f"#{d.num}" for d in missing) + ". Run scripts.download and make_scans.")
        return 1
    chunks = []
    for spec in indexable():
        doc_chunks = chunk_document(spec)
        kinds = {k: sum(c["kind"] == k for c in doc_chunks) for k in ("text", "table")}
        print(f"#{spec.num} {spec.doc_id}: {kinds['text']} text, {kinds['table']} table", flush=True)
        chunks += doc_chunks
    config.CHUNKS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(config.CHUNKS_PATH, "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(f"{len(chunks)} chunks -> {config.CHUNKS_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
