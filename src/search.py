"""Retrieval: bge-m3 embeddings → Chroma top RERANK_CANDIDATES → bge-reranker-v2-m3 → top k.

Reused from peru-university-regulations-rag (rag/search.py), without its contextual-enrichment experiment. The cap per
document counts chunks of the same doc_id. score = reranker score with rerank (higher is better), cosine similarity
(1 - distance) without it, and the RRF score when the question is searched together with rewritten variants (multi-query,
off by default: see fuse). The dense candidates come from Chroma's HNSW index or, with dense="exact", from an exact
cosine search over the stored embeddings (see _exact).
"""

from functools import lru_cache

import numpy as np

from src.config import (COLLECTION, COLLECTION_ENRICHED, DENSE_SEARCH, DENSE_SEARCHES, EMBEDDING_MODEL,
                        EMBEDDING_REVISION, ENRICHED_INDEX, EXTRA_CAP,
                        MAX_EXTRA_CHUNKS, MAX_PER_DOC, RANKING, RANKINGS, RERANK_CANDIDATES, RERANKER_MAX_LENGTH, RERANKER_MODEL, RERANKER_REVISION,
                        REWRITE_ORIGINAL_WEIGHT, RRF_K, TOP_K, embedding_device)
from src.index import INDEXED_TEXT, open_collection

_active = COLLECTION_ENRICHED if ENRICHED_INDEX else COLLECTION


def _model_kwargs() -> dict:
    """fp16 on GPU: the LLM shares the 24 GB card; with both models in fp32 Windows spilled to shared memory and
    generation went from ~3 s to ~60 s in the previous project."""
    return {"model_kwargs": {"torch_dtype": "float16"}} if embedding_device() == "cuda" else {}


def _release_gpu_cache() -> None:
    if embedding_device() == "cuda":
        import torch
        torch.cuda.empty_cache()   # hand the activations' memory back before the LLM runs


@lru_cache(maxsize=1)
def _embedder():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(EMBEDDING_MODEL, revision=EMBEDDING_REVISION, device=embedding_device(),
                               **_model_kwargs())


@lru_cache(maxsize=1)
def _reranker():
    from sentence_transformers import CrossEncoder
    return CrossEncoder(RERANKER_MODEL, revision=RERANKER_REVISION, max_length=RERANKER_MAX_LENGTH,
                        device=embedding_device(), **_model_kwargs())


@lru_cache(maxsize=1)
def _collection():
    return open_collection(_active)


def use_index(enriched: bool) -> None:
    """Switch this process to the enriched collection or back to the default one (to measure both)."""
    global _active
    _active = COLLECTION_ENRICHED if enriched else COLLECTION
    _collection.cache_clear()
    _stored.cache_clear()


def _hit(cid: str, text: str, score: float, meta: dict) -> dict:
    """A search hit: the original text and the metadata, without the enriched text (the LLM must never see it)."""
    return {"chunk_id": cid, "text": text, "score": score, **{k: v for k, v in meta.items() if k != INDEXED_TEXT}}


@lru_cache(maxsize=1)
def _stored() -> tuple[list[str], list[str], list[dict], np.ndarray]:
    """Every chunk of the collection: ids, texts, metadata and embeddings (float64, unit length)."""
    got = _collection().get(include=["embeddings", "documents", "metadatas"])
    vectors = np.asarray(got["embeddings"], dtype=np.float64)
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    return got["ids"], got["documents"], got["metadatas"], vectors


def stored_chunks() -> list[dict]:
    """Every chunk of the index, shaped like search hits with score 0.0 (to resolve references, src/refs.py)."""
    ids, docs, metas, _ = _stored()
    return [_hit(cid, doc, 0.0, meta) for cid, doc, meta in zip(ids, docs, metas)]


def by_ids(chunk_ids: list[str]) -> list[dict]:
    """Stored chunks by id, in the given order, shaped like search hits (score 0.0: not retrieved, added on purpose)."""
    got = _collection().get(ids=list(chunk_ids), include=["documents", "metadatas"])
    found = {cid: (doc, meta) for cid, doc, meta in zip(got["ids"], got["documents"], got["metadatas"])}
    return [_hit(cid, found[cid][0], 0.0, found[cid][1]) for cid in chunk_ids if cid in found]


def _exact(query: list[float], n: int) -> dict:
    """Exact cosine search, in the shape of Chroma's query result: the n stored chunks most similar to the query
    vector, ties broken by chunk_id, so the same vector gives the same list in every process (HNSW is approximate and
    did not: docs/bitacora.md, 2026-12-16 (8))."""
    ids, docs, metas, vectors = _stored()
    q = np.asarray(query, dtype=np.float64)
    sims = vectors @ (q / np.linalg.norm(q))
    top = sorted(range(len(ids)), key=lambda i: (-sims[i], ids[i]))[:n]
    return {"ids": [[ids[i] for i in top]], "documents": [[docs[i] for i in top]],
            "distances": [[1 - float(sims[i]) for i in top]], "metadatas": [[metas[i] for i in top]]}


def warmup(rerank: bool = True) -> None:
    """Load models and index outside any timer."""
    _collection()
    _embedder().encode(["warmup"], normalize_embeddings=True)
    if rerank:
        _reranker().predict([("warmup", "warmup")])
    _release_gpu_cache()


def cap_per_document(hits: list[dict], k: int, max_per_doc: int | None) -> list[dict]:
    """Top-k of hits (best first) with at most max_per_doc chunks of the same document. If the other documents do not
    have enough candidates, the skipped chunks fill the remaining places in their order: always k results."""
    if not max_per_doc:
        return hits[:k]
    kept, skipped, per_doc = [], [], {}
    for h in hits:
        if per_doc.get(h["doc_id"], 0) < max_per_doc:
            kept.append(h)
            per_doc[h["doc_id"]] = per_doc.get(h["doc_id"], 0) + 1
        else:
            skipped.append(h)
        if len(kept) == k:
            return kept
    return kept + skipped[: k - len(kept)]


def add_extra(hits: list[dict], k: int, max_per_doc: int | None, extra_cap: int,
              max_extra: int = MAX_EXTRA_CHUNKS) -> list[dict]:
    """The usual capped top-k, unchanged and first, then up to max_extra chunks that enter the top-k with the looser
    cap extra_cap and were left out by max_per_doc (best first)."""
    top = cap_per_document(hits, k, max_per_doc)
    seen = {h["chunk_id"] for h in top}
    return top + [h for h in cap_per_document(hits, k, extra_cap) if h["chunk_id"] not in seen][:max_extra]


def rrf(lists: list[list[dict]], k: int = RRF_K, weights: list[float] | None = None) -> list[dict]:
    """Reciprocal rank fusion: each chunk scores sum(w / (k + rank)) over the lists it appears in (rank from 1; w is the
    list's weight, 1 by default). Returns one hit per chunk, best first, with "score" = its RRF score; ties keep
    first-seen order."""
    weights = weights or [1] * len(lists)
    if len(weights) != len(lists):
        raise ValueError(f"{len(weights)} weights for {len(lists)} lists")
    fused: dict[str, dict] = {}
    for hits, w in zip(lists, weights):
        for rank, h in enumerate(hits, start=1):
            if h["chunk_id"] not in fused:
                fused[h["chunk_id"]] = dict(h, score=0.0)
            fused[h["chunk_id"]]["score"] += w / (k + rank)
    return sorted(fused.values(), key=lambda h: h["score"], reverse=True)


def fuse(ranked_lists: list[list[dict]], k: int, max_per_doc: int | None, rrf_k: int = RRF_K,
         extra_cap: int | None = None, original_weight: float = REWRITE_ORIGINAL_WEIGHT) -> list[dict]:
    """Multi-query: the lists (one per query, best first) are fused with RRF and the fused list goes through the same
    selection as a single query (select): capped top-k, plus the extras when extra_cap. The cap is not applied to each
    list before the fusion (it reordered them and left no room for the extras), so one list alone gives exactly the
    single-query result and turning the variants on changes nothing else (exp/query-rewrite, 2026-12-16).
    The first list is the original question's: it weighs original_weight in the RRF, each variant 1."""
    weights = [original_weight] + [1] * (len(ranked_lists) - 1)
    return select(rrf(ranked_lists, rrf_k, weights), k, max_per_doc, extra_cap)


def _ranked(question: str, n: int, rerank: bool, dense: str = DENSE_SEARCH) -> list[dict]:
    """The n nearest chunks, best first (reranked if rerank). dense: "hnsw" (Chroma) or "exact" (see _exact)."""
    if dense not in DENSE_SEARCHES:
        raise ValueError(f"dense={dense!r}, expected one of {DENSE_SEARCHES}")
    vector = _embedder().encode([question], normalize_embeddings=True).tolist()
    res = _exact(vector[0], n) if dense == "exact" else _collection().query(query_embeddings=vector, n_results=n)
    docs, metas = res["documents"][0], res["metadatas"][0]
    hits = [_hit(cid, doc, 1 - dist, meta) for cid, doc, dist, meta in zip(res["ids"][0], docs, res["distances"][0], metas)]
    if rerank:
        # the enriched text when the index has it, else the chunk text
        scores = _reranker().predict([(question, meta.get(INDEXED_TEXT, doc)) for doc, meta in zip(docs, metas)])
        for h, s in zip(hits, scores):
            h["score"] = float(s)
        hits.sort(key=lambda h: h["score"], reverse=True)
    _release_gpu_cache()
    return hits


def select(ranked: list[dict], k: int, max_per_doc: int | None, extra_cap: int | None) -> list[dict]:
    """From the ranked candidates to the chunks given to the LLM: capped top-k, plus extras when extra_cap."""
    return add_extra(ranked, k, max_per_doc, extra_cap) if extra_cap else cap_per_document(ranked, k, max_per_doc)


def dense_rerank_rrf(question: str, n: int, rrf_k: int = RRF_K, dense: str = DENSE_SEARCH) -> list[dict]:
    """The n dense candidates ordered by RRF over their dense rank and their reranker rank."""
    return rrf([_ranked(question, n, rerank=False, dense=dense), _ranked(question, n, rerank=True, dense=dense)],
               rrf_k)


def search(question: str, k: int = TOP_K, rerank: bool = True, max_per_doc: int | None = MAX_PER_DOC,
           variants: list[str] | None = None, extra_cap: int | None = EXTRA_CAP, ranking: str = RANKING,
           original_weight: float = REWRITE_ORIGINAL_WEIGHT, dense: str = DENSE_SEARCH) -> list[dict]:
    """Top-k chunks: {chunk_id, text, score, **metadata}, best first. max_per_doc: see cap_per_document.
    variants: rewritten questions searched as well, fused with the original by RRF (see fuse), where the original
    weighs original_weight.
    extra_cap: a few more chunks after the top-k (see add_extra), with or without variants.
    ranking: "rerank" (the reranker's order) or "rrf" (dense and reranker ranks fused, see dense_rerank_rrf).
    dense: where the dense candidates come from, "hnsw" or "exact" (see _exact)."""
    if ranking not in RANKINGS:
        raise ValueError(f"ranking={ranking!r}, expected one of {RANKINGS}")
    n = max(k, RERANK_CANDIDATES) if (rerank or max_per_doc or variants or extra_cap) else k
    if variants:
        return fuse([_ranked(q, n, rerank, dense=dense) for q in [question, *variants]], k, max_per_doc,
                    extra_cap=extra_cap, original_weight=original_weight)
    ranked = (dense_rerank_rrf(question, n, dense=dense) if ranking == "rrf"
              else _ranked(question, n, rerank, dense=dense))
    return select(ranked, k, max_per_doc, extra_cap)


def candidates(question: str, rerank: bool = True, dense: str = DENSE_SEARCH) -> list[dict]:
    """The RERANK_CANDIDATES ranked candidates of a question (for retrieval-only measurements)."""
    return _ranked(question, RERANK_CANDIDATES, rerank, dense=dense)
