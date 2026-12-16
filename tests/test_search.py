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
    monkeypatch.setattr(search_mod, "_ranked", lambda q, n, rerank: [dict(x) for x in h])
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
    hits_ = search_mod._ranked("q", 2, True)
    assert seen["pairs"] == [("q", "texto a"), ("q", "texto b")]
    assert [(h["chunk_id"], h["kind"], h["score"]) for h in hits_] == [("b", "table", 0.9), ("a", "text", 0.1)]


def test_rrf_ranking_fuses_the_dense_and_the_reranker_order(monkeypatch):
    dense = hits("a", "b", "c", "d", "e")                       # a1 first
    reranked = [dense[4], dense[1], dense[2], dense[3], dense[0]]  # a1 last, b2 second in both
    monkeypatch.setattr(search_mod, "_ranked", lambda q, n, rerank: [dict(x) for x in (reranked if rerank else dense)])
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
    monkeypatch.setattr(search_mod, "_ranked", lambda q, n, rerank: [dict(x) for x in lists[q]])
    assert ids(search("q", k=1, variants=["v", "v"], extra_cap=None, original_weight=2)) == ["o"]
    assert ids(search("q", k=1, variants=["v", "v"], extra_cap=None)) == ["v"]
