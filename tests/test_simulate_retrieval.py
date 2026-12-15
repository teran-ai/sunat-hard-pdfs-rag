import pytest

from scripts.simulate_retrieval import Variant, context, fit_line, rrf_ranking, sources_reached, table


def hits(*docs):
    """Hits in rank order; chunk_id = document letter + rank."""
    return [{"chunk_id": f"{d}{i}", "doc_id": d} for i, d in enumerate(docs, 1)]


def ids(hs):
    return [h["chunk_id"] for h in hs]


def test_rrf_ranking_puts_first_what_both_rankings_like():
    dense = hits("a", "b", "c", "d", "e")                        # a1 first, b2 second
    reranked = [dense[4], dense[1], dense[2], dense[3], dense[0]]   # a1 last, b2 second
    assert ids(rrf_ranking(dense, reranked, k=60))[0] == "b2"    # 2nd in both beats 1st + 5th


def test_context_uses_the_variant_ranking_k_and_cap_plus_the_extras():
    dense = hits("u", "u", "u", "u", "u", "u", "u", "r", "r", "r", "r", "r", "r")
    reranked = list(reversed(dense))
    base = context(Variant("base", "rerank"), dense, reranked)
    assert ids(base)[:8] == ["r13", "r12", "r11", "r10", "u7", "u6", "u5", "u4"] and len(base) == 10
    assert ids(context(Variant("denso", "dense"), dense, reranked))[:8] == \
        ["u1", "u2", "u3", "u4", "r8", "r9", "r10", "r11"]
    three = hits("u", "u", "u", "u", "u", "u", "r", "r", "r", "r", "r", "s", "s", "s")
    assert ids(context(Variant("top-10", "rerank", k=10), three, three)) == \
        ["u1", "u2", "u3", "u4", "r7", "r8", "r9", "r10", "s12", "s13", "u5", "u6"]   # 10 + 2 extras
    assert ids(context(Variant("tope 3", "rerank", max_per_doc=3), three, three))[:8] == \
        ["u1", "u2", "u3", "r7", "r8", "r9", "s12", "s13"]


def test_a_source_reaches_the_context_when_any_of_its_chunks_does():
    chunks = [{"chunk_id": "dl1269-0006", "doc_id": "dl1269", "route": "D. Leg. 1269 > Artículo 5.- Tasa",
               "page_start": 4, "page_end": 4},
              {"chunk_id": "dl1269-0008", "doc_id": "dl1269", "route": "D. Leg. 1269 > Artículo 6.- Pagos",
               "page_start": 4, "page_end": 4}]
    assert sources_reached(["DL 1269 art. 5", "DL 1269 art. 6"], chunks, ["dl1269-0008", "x"]) == [False, True]


def test_fit_line_is_least_squares():
    a, b = fit_line([1, 2, 3, 4], [12, 14, 16, 18])
    assert a == pytest.approx(10) and b == pytest.approx(2)


def test_table_lists_questions_gained_and_lost_against_the_first_row():
    rows = [{"variant": "base", "sources": 7, "n_sources": 19, "questions": ["1", "3"], "n_questions": 15,
             "max_tokens": 6441},
            {"variant": "top-10", "sources": 11, "n_sources": 19, "questions": ["1", "12"], "n_questions": 15,
             "max_tokens": 7338}]
    last = table(rows).splitlines()[-1]
    assert last == "| top-10 | 11/19 | 2/15 | Q12 | Q3 | 7338 (90%) |"
