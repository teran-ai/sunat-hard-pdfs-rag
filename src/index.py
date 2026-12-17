"""Embed data/processed/chunks.jsonl with BAAI/bge-m3 and store it in a persistent Chroma collection.

Reused from peru-university-regulations-rag (ingest/index.py). The collection is recreated on every run (reproducible).
The model name, revision and dimension are stored in the collection metadata; open_collection() refuses an index built
with another model, because vectors of different models raise no error, they only return bad results.
Run: python -m src.index
     python -m src.index --enriched    # the enriched collection only (docs/exp-enrichment.md), the default is not touched
"""

import argparse
import json
import time

import chromadb

from src import enrich
from src.config import (CHUNKS_PATH, COLLECTION, COLLECTION_ENRICHED, EMBEDDING_BATCH_SIZE, EMBEDDING_MODEL,
                        EMBEDDING_REVISION, INDEX_DIR, embedding_device, utf8_console)

METADATA_KEYS = ("doc_id", "num", "title", "kind", "route", "unit", "page_start", "page_end", "part", "parts",
                 "n_tokens", "scanned", "source")
INDEXED_TEXT = "indexed_text"    # enriched collection only: the text that was embedded and that the reranker reads


class ModelMismatch(RuntimeError):
    pass


def load_chunks(path=CHUNKS_PATH) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh]


def doc_name(route: str) -> str:
    """The short document name that heads every route: 'Carpeta tributaria RMT > 2. CÁLCULO…' → 'Carpeta tributaria
    RMT'."""
    return route.split(" > ")[0]


def metadata(chunk: dict) -> dict:
    return {**{k: chunk[k] for k in METADATA_KEYS}, "doc": doc_name(chunk["route"])}


def open_collection(name: str = COLLECTION):
    collection = chromadb.PersistentClient(path=str(INDEX_DIR)).get_collection(name)
    meta = collection.metadata or {}
    if (meta.get("embedding_model"), meta.get("embedding_revision")) != (EMBEDDING_MODEL, EMBEDDING_REVISION):
        raise ModelMismatch(f"collection '{name}' was built with {meta.get('embedding_model')!r} at "
                            f"{meta.get('embedding_revision')!r}, src/config.py says {EMBEDDING_MODEL!r} at "
                            f"{EMBEDDING_REVISION!r}: run python -m src.index")
    return collection


def enriched_texts(chunks: list[dict], records: dict[str, dict], template: str) -> list[str]:
    """The text to embed and rerank of every chunk; fails if the enrichment of any chunk is missing or stale."""
    prompt_sha = enrich.sha256(template)
    stale = [c["chunk_id"] for c in chunks
             if not enrich.fresh(records.get(c["chunk_id"]), c, prompt_sha, enrich.LLM_MODEL)]
    if stale:
        raise ValueError(f"{len(stale)} chunks without a fresh enrichment ({stale[:3]}…): run python -m scripts.enrich")
    return [enrich.indexed_text(c, records[c["chunk_id"]]) for c in chunks]


def build_index(enriched: bool = False) -> None:
    """enriched: the embeddings come from the enriched text, kept in the metadata (INDEXED_TEXT) for the reranker; the
    stored document is always the original text, the only one the LLM may see."""
    from sentence_transformers import SentenceTransformer

    name = COLLECTION_ENRICHED if enriched else COLLECTION
    chunks = load_chunks()
    metadatas, texts = [metadata(c) for c in chunks], [c["text"] for c in chunks]
    if enriched:
        texts = enriched_texts(chunks, enrich.load_cache(), enrich.ENRICH_PROMPT.read_text(encoding="utf-8"))
        metadatas = [{**m, INDEXED_TEXT: t} for m, t in zip(metadatas, texts)]
    device = embedding_device()
    t0 = time.perf_counter()
    model = SentenceTransformer(EMBEDDING_MODEL, revision=EMBEDDING_REVISION, device=device)
    t_load = time.perf_counter() - t0
    t0 = time.perf_counter()
    vectors = model.encode(texts, batch_size=EMBEDDING_BATCH_SIZE,
                           normalize_embeddings=True, show_progress_bar=True)
    t_embed = time.perf_counter() - t0

    client = chromadb.PersistentClient(path=str(INDEX_DIR))
    if name in [c.name for c in client.list_collections()]:
        client.delete_collection(name)
    collection = client.create_collection(
        name,
        configuration={"hnsw": {"space": "cosine"}},
        metadata={"embedding_model": EMBEDDING_MODEL, "embedding_revision": EMBEDDING_REVISION,
                  "dimension": int(vectors.shape[1])},
    )
    collection.add(ids=[c["chunk_id"] for c in chunks], embeddings=vectors.tolist(),
                   documents=[c["text"] for c in chunks], metadatas=metadatas)
    kinds = {k: sum(c["kind"] == k for c in chunks) for k in ("text", "table")}
    print(f"{collection.count()} chunks ({kinds['text']} text, {kinds['table']} table) · dim {vectors.shape[1]} · "
          f"device {device} · model load {t_load:.1f}s · embed {t_embed:.1f}s → {INDEX_DIR} ('{name}')")


if __name__ == "__main__":
    utf8_console()
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--enriched", action="store_true", help="build the enriched collection instead of the default one")
    build_index(p.parse_args().enriched)
