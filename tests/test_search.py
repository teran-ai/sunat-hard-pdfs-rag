from src import search as search_mod
from src.search import add_extra, cap_per_document, fuse, rrf, search, select


def hits(*docs):
    """Hits in score order; chunk_id = document letter + rank."""
    return [{"chunk_id": f"{f}{i}", "doc_id": f} for i, f in enumerate(docs, 1)]


def ids(result):
    return [h["chunk_id"] for h in result]


def test_off_returns_the_plain_top_k():
    h = hits("u", "u", "u", "u", "u", "r")
    assert ids(cap_per_document(h, 5, None)) == ["u1", "u2", "u3", "u4", "u5"]


def test_cap_lets_the_best_chunk_of_another_document_in():
    # case #1: the reranker puts 5 UTP chunks first; RENATI art. 20 is 6th
    h = hits("u", "u", "u", "u", "u", "r", "r", "u")
    assert ids(cap_per_document(h, 5, 4)) == ["u1", "u2", "u3", "u4", "r6"]


def test_cap_keeps_score_order_and_skips_only_the_excess():
    # case #15: the law chunk is already 4th, nothing changes with a cap of 4
    h = hits("u", "u", "u", "l", "u", "u", "l")
    assert ids(cap_per_document(h, 5, 4)) == ["u1", "u2", "u3", "l4", "u5"]


def test_cap_applies_to_every_document():
    h = hits("r", "r", "r", "u", "u", "u", "l")
    assert ids(cap_per_document(h, 5, 2)) == ["r1", "r2", "u4", "u5", "l7"]


def test_too_few_other_candidates_fill_with_the_skipped_ones():
    h = hits("u", "u", "u", "r", "u", "u")
    assert ids(cap_per_document(h, 5, 2)) == ["u1", "u2", "r4", "u3", "u5"]


def test_fewer_hits_than_k():
    assert ids(cap_per_document(hits("u", "r"), 5, 1)) == ["u1", "r2"]


# ---------------------------------------------------------------- exp-extra: a looser cap adds chunks after the top-k

def test_extra_keeps_the_capped_top_k_first_and_appends_what_the_looser_cap_lets_in():
    h = hits("u", "u", "u", "u", "u", "u", "u", "r", "r", "r", "r")
    assert ids(cap_per_document(h, 8, 4)) == ["u1", "u2", "u3", "u4", "r8", "r9", "r10", "r11"]
    assert ids(add_extra(h, 8, 4, 6)) == ["u1", "u2", "u3", "u4", "r8", "r9", "r10", "r11", "u5", "u6"]


def test_extra_adds_nothing_when_both_caps_agree():
    h = hits("u", "r", "u", "r", "u", "r", "u", "r", "u")
    assert ids(add_extra(h, 8, 4, 6)) == ids(cap_per_document(h, 8, 4))


def test_extra_respects_its_maximum():
    h = hits("u", "u", "u", "u", "u", "u", "u", "r", "r", "r", "r")
    assert len(add_extra(h, 8, 4, 8, max_extra=1)) == 9


def test_extra_applies_by_default_with_and_without_rewriting(monkeypatch):
    h = hits("u", "u", "u", "u", "u", "u", "u", "r", "r", "r", "r")
    monkeypatch.setattr(search_mod, "_ranked", lambda q, n, rerank, **kw: [dict(x) for x in h])
    assert len(search("q", k=8)) == 10                                       # extras by default
    assert ids(search("q", k=8, variants=["v"])) == ids(search("q", k=8))    # same lists: variants change nothing
    assert len(search("q", k=8, extra_cap=None)) == len(search("q", k=8, variants=["v"], extra_cap=None)) == 8


# ---------------------------------------------------------------- multi-query: RRF fusion

def test_rrf_sums_reciprocal_ranks_over_the_lists():
    a = hits("u", "r")              # u1, r2
    b = [{"chunk_id": "r2", "doc_id": "r"}, {"chunk_id": "u1", "doc_id": "u"}]
    fused = rrf([a, b], k=60)
    assert {h["chunk_id"]: round(h["score"], 6) for h in fused} == \
        {"u1": round(1 / 61 + 1 / 62, 6), "r2": round(1 / 62 + 1 / 61, 6)}


def test_rrf_rewards_chunks_found_by_several_queries():
    # x is 1st in one list only; y is 2nd in three lists: consensus wins
    lists = [[{"chunk_id": "x", "doc_id": "u"}, {"chunk_id": "y", "doc_id": "r"}],
             [{"chunk_id": "z", "doc_id": "u"}, {"chunk_id": "y", "doc_id": "r"}],
             [{"chunk_id": "w", "doc_id": "u"}, {"chunk_id": "y", "doc_id": "r"}]]
    assert ids(rrf(lists))[0] == "y"


def test_rrf_keeps_one_hit_per_chunk_with_its_metadata_and_first_seen_order_on_ties():
    fused = rrf([[{"chunk_id": "a", "doc_id": "u", "text": "A"}], [{"chunk_id": "b", "doc_id": "r", "text": "B"}]])
    assert ids(fused) == ["a", "b"] and fused[0]["text"] == "A" and fused[0]["doc_id"] == "u"


def test_rrf_smaller_k_weights_the_top_ranks_more():
    # x is 1st in one list; y is 3rd in two lists
    lists = [[{"chunk_id": "x", "doc_id": "u"}],
             [{"chunk_id": "z", "doc_id": "u"}, {"chunk_id": "v", "doc_id": "u"}, {"chunk_id": "y", "doc_id": "u"}],
             [{"chunk_id": "w", "doc_id": "u"}, {"chunk_id": "t", "doc_id": "u"}, {"chunk_id": "y", "doc_id": "u"}]]
    assert ids(rrf(lists, k=0))[0] == "x"         # 1/1 > 1/3 + 1/3
    assert ids(rrf(lists, k=60))[0] == "y"        # 1/63 + 1/63 > 1/61


def test_fuse_caps_the_fused_list_and_keeps_what_a_variant_brings_up():
    # case #1: the original query brings five UTP chunks first; a variant brings the RENATI ones up
    original = hits("u", "u", "u", "u", "u", "r")                    # u1..u5, r6
    variant = [{"chunk_id": "r6", "doc_id": "r"}, {"chunk_id": "r7", "doc_id": "r"}, {"chunk_id": "u1", "doc_id": "u"}]
    top = fuse([original, variant], k=5, max_per_doc=4)
    assert len(top) == 5 and sum(h["doc_id"] == "u" for h in top) <= 4
    assert {"r6", "r7"} <= set(ids(top))


def test_fuse_with_a_single_list_is_the_capped_search():
    h = hits("u", "u", "u", "u", "u", "r", "r")
    assert ids(fuse([h], k=5, max_per_doc=4)) == ids(cap_per_document(h, 5, 4))


def test_fuse_with_a_single_list_keeps_the_extras_of_the_single_query():
    h = hits("u", "u", "u", "u", "u", "u", "u", "r", "r", "r", "r")
    assert ids(fuse([h], k=8, max_per_doc=4, extra_cap=6)) == ids(add_extra(h, 8, 4, 6))


class _FakeCollection:
    def query(self, query_embeddings, n_results):
        return {"ids": [["a", "b"]], "documents": [["texto a", "texto b"]], "distances": [[0.1, 0.2]],
                "metadatas": [[{"doc_id": "x", "kind": "text"}, {"doc_id": "y", "kind": "table"}]]}


class _FakeVectors(list):
    def tolist(self):
        return list(self)


def test_ranked_reranks_the_chunk_text_and_keeps_the_metadata(monkeypatch):
    seen = {}

    class Embedder:
        def encode(self, texts, normalize_embeddings):
            return _FakeVectors([[0.0]])

    class Reranker:
        def predict(self, pairs):
            seen["pairs"] = pairs
            return [0.1, 0.9]   # b first

    monkeypatch.setattr(search_mod, "_embedder", lambda: Embedder())
    monkeypatch.setattr(search_mod, "_reranker", lambda: Reranker())
    monkeypatch.setattr(search_mod, "_collection", lambda: _FakeCollection())
    monkeypatch.setattr(search_mod, "_release_gpu_cache", lambda: None)
    hits_ = search_mod._ranked("q", 2, True, dense="hnsw")
    assert seen["pairs"] == [("q", "texto a"), ("q", "texto b")]
    assert [(h["chunk_id"], h["kind"], h["score"]) for h in hits_] == [("b", "table", 0.9), ("a", "text", 0.1)]


def test_rrf_ranking_fuses_the_dense_and_the_reranker_order(monkeypatch):
    dense = hits("a", "b", "c", "d", "e")                       # a1 first
    reranked = [dense[4], dense[1], dense[2], dense[3], dense[0]]  # a1 last, b2 second in both
    monkeypatch.setattr(search_mod, "_ranked", lambda q, n, rerank, **kw: [dict(x) for x in (reranked if rerank else dense)])
    assert ids(search("q", k=3, ranking="rrf", extra_cap=None))[0] == "b2"
    assert ids(search("q", k=3, extra_cap=None)) == ["e5", "b2", "c3"]          # default: the reranker's order


def test_unknown_ranking_fails():
    try:
        search("q", ranking="dense")
    except ValueError as e:
        assert "ranking" in str(e)
    else:
        raise AssertionError("expected ValueError")


# ---------------------------------------------------------------- exp/query-rewrite-weighted

def test_rrf_with_weights_one_is_plain_rrf():
    a, b = hits("u", "r", "u"), [{"chunk_id": "r2", "doc_id": "r"}, {"chunk_id": "x1", "doc_id": "x"}]
    assert rrf([a, b], weights=[1, 1]) == rrf([a, b])


def test_fuse_with_original_weight_one_is_the_unweighted_fusion_of_2026_12_16():
    original = hits("u", "u", "u", "u", "u", "u", "u", "r", "r", "r", "r")
    variant = [{"chunk_id": "r11", "doc_id": "r"}, {"chunk_id": "x1", "doc_id": "x"}, {"chunk_id": "u7", "doc_id": "u"}]
    unweighted = select(rrf([original, variant, variant]), 10, 4, 6)          # what fuse did on 2026-12-16
    assert ids(fuse([original, variant, variant], 10, 4, extra_cap=6, original_weight=1)) == ids(unweighted)
    assert ids(fuse([original, variant, variant], 10, 4, extra_cap=6)) == ids(unweighted)   # config default = 1


def test_the_original_question_weighs_more_with_weight_two():
    original = [{"chunk_id": "o", "doc_id": "a"}, {"chunk_id": "v", "doc_id": "b"}]
    variant = [{"chunk_id": "v", "doc_id": "b"}, {"chunk_id": "o", "doc_id": "a"}]
    assert ids(fuse([original, variant, variant], 2, None, original_weight=1)) == ["v", "o"]
    assert ids(fuse([original, variant, variant], 2, None, original_weight=2)) == ["o", "v"]


def test_search_passes_the_original_weight_to_the_fusion(monkeypatch):
    lists = {"q": [{"chunk_id": "o", "doc_id": "a"}, {"chunk_id": "v", "doc_id": "b"}],
             "v": [{"chunk_id": "v", "doc_id": "b"}, {"chunk_id": "o", "doc_id": "a"}]}
    monkeypatch.setattr(search_mod, "_ranked", lambda q, n, rerank, **kw: [dict(x) for x in lists[q]])
    assert ids(search("q", k=1, variants=["v", "v"], extra_cap=None, original_weight=2)) == ["o"]
    assert ids(search("q", k=1, variants=["v", "v"], extra_cap=None)) == ["v"]


class _StoredCollection:
    """Chroma stand-in for the exact search: get() returns every stored chunk; query() must not be called."""
    def __init__(self, ids, vectors):
        self.ids, self.vectors = ids, vectors

    def get(self, include):
        return {"ids": self.ids, "embeddings": self.vectors, "documents": [f"texto {i}" for i in self.ids],
                "metadatas": [{"doc_id": i[0], "kind": "text"} for i in self.ids]}

    def query(self, query_embeddings, n_results):
        raise AssertionError("the exact search must not use the HNSW index")


def _use_stored(monkeypatch, ids, vectors):
    monkeypatch.setattr(search_mod, "_collection", lambda: _StoredCollection(ids, vectors))
    search_mod._stored.cache_clear()


def test_exact_search_matches_a_brute_force_cosine_search(monkeypatch):
    import numpy as np
    rng = np.random.default_rng(0)
    vectors = rng.normal(size=(297, 16)) * rng.uniform(0.5, 2, size=(297, 1))   # not unit length on purpose
    ids_ = [f"c{i:04d}" for i in range(297)]
    _use_stored(monkeypatch, ids_, vectors.tolist())
    for _ in range(5):
        q = rng.normal(size=16)
        cos = (vectors @ q) / (np.linalg.norm(vectors, axis=1) * np.linalg.norm(q))
        reference = [ids_[i] for i in np.argsort(-cos, kind="stable")[:50]]
        res = search_mod._exact(q.tolist(), 50)
        assert res["ids"][0] == reference
        assert np.allclose([1 - d for d in res["distances"][0]], np.sort(cos)[::-1][:50])
    search_mod._stored.cache_clear()


def test_exact_search_breaks_ties_by_chunk_id_and_keeps_texts_and_metadata(monkeypatch):
    _use_stored(monkeypatch, ["b", "a", "c"], [[1.0, 0.0], [2.0, 0.0], [0.0, 1.0]])   # a and b: the same direction
    res = search_mod._exact([1.0, 0.0], 3)
    assert res["ids"][0] == ["a", "b", "c"]
    assert res["documents"][0] == ["texto a", "texto b", "texto c"]
    assert res["metadatas"][0][0] == {"doc_id": "a", "kind": "text"}
    search_mod._stored.cache_clear()


def test_ranked_uses_the_exact_search_only_when_asked(monkeypatch):
    class Embedder:
        def encode(self, texts, normalize_embeddings):
            return _FakeVectors([[1.0, 0.0]])

    monkeypatch.setattr(search_mod, "_embedder", lambda: Embedder())
    monkeypatch.setattr(search_mod, "_release_gpu_cache", lambda: None)
    _use_stored(monkeypatch, ["x1", "y1"], [[0.0, 1.0], [1.0, 0.0]])
    hits_ = search_mod._ranked("q", 2, rerank=False, dense="exact")
    assert [(h["chunk_id"], round(h["score"], 6)) for h in hits_] == [("y1", 1.0), ("x1", 0.0)]
    monkeypatch.setattr(search_mod, "_collection", lambda: _FakeCollection())
    assert ids(search_mod._ranked("q", 2, rerank=False, dense="hnsw")) == ["a", "b"]   # hnsw: Chroma's query
    search_mod._stored.cache_clear()


def test_the_dense_search_is_exact_by_default_and_unknown_values_fail(monkeypatch):
    import pytest
    from src import config
    assert config.DENSE_SEARCH == "exact"
    monkeypatch.setattr(search_mod, "_embedder", lambda: None)
    with pytest.raises(ValueError):
        search_mod._ranked("q", 2, rerank=False, dense="approx")


def test_search_passes_the_dense_search_to_every_query(monkeypatch):
    seen = []
    monkeypatch.setattr(search_mod, "_ranked", lambda q, n, rerank, dense="hnsw": seen.append(dense) or hits("a"))
    search("q", k=1, extra_cap=None, dense="exact")
    search("q", k=1, variants=["v"], extra_cap=None, dense="exact")
    search("q", k=1, ranking="rrf", extra_cap=None, dense="exact")
    assert seen == ["exact"] * 5


def test_by_ids_returns_the_stored_chunks_in_the_given_order_with_score_zero(monkeypatch):
    from src import search as search_mod

    class Col:
        def get(self, ids, include):
            assert include == ["documents", "metadatas"]
            data = {"b": ("texto b", {"doc": "B"}), "a": ("texto a", {"doc": "A"})}
            got = [i for i in ("a", "b") if i in ids]           # Chroma does not keep the requested order
            return {"ids": got, "documents": [data[i][0] for i in got], "metadatas": [data[i][1] for i in got]}
    monkeypatch.setattr(search_mod, "_collection", lambda: Col())
    assert search_mod.by_ids(["b", "zz", "a"]) == [
        {"chunk_id": "b", "text": "texto b", "score": 0.0, "doc": "B"},
        {"chunk_id": "a", "text": "texto a", "score": 0.0, "doc": "A"}]


def test_with_the_enriched_index_the_reranker_reads_the_enriched_text_and_the_hits_carry_the_original(monkeypatch):
    seen = {}

    class Embedder:
        def encode(self, texts, normalize_embeddings):
            return _FakeVectors([[0.0]])

    class Reranker:
        def predict(self, pairs):
            seen["pairs"] = pairs
            return [0.5]

    class Enriched:
        def query(self, query_embeddings, n_results):
            return {"ids": [["a"]], "documents": [["original"]], "distances": [[0.1]],
                    "metadatas": [[{"doc_id": "x", "indexed_text": "original + preguntas"}]]}

        def get(self, ids, include):
            return {"ids": ["a"], "documents": ["original"], "metadatas": [{"doc_id": "x", "indexed_text": "e"}]}

    monkeypatch.setattr(search_mod, "_embedder", lambda: Embedder())
    monkeypatch.setattr(search_mod, "_reranker", lambda: Reranker())
    monkeypatch.setattr(search_mod, "_collection", lambda: Enriched())
    monkeypatch.setattr(search_mod, "_release_gpu_cache", lambda: None)
    hit = search_mod._ranked("q", 1, True, dense="hnsw")[0]
    assert seen["pairs"] == [("q", "original + preguntas")]
    assert hit == {"chunk_id": "a", "text": "original", "score": 0.5, "doc_id": "x"}
    assert "indexed_text" not in search_mod.by_ids(["a"])[0]


def test_the_default_index_is_the_one_without_enrichment():
    from src.config import COLLECTION, ENRICHED_INDEX
    assert ENRICHED_INDEX is False and search_mod._active == COLLECTION
