import scripts.diagnose_retrieval as dr
from scripts.diagnose_retrieval import (CAP, DENSE, EXTRA, RERANK, TOP, diagnose_source, docs_count, rank, stage,
                                        summary)


def test_rank_is_the_first_position_of_any_expected_chunk():
    assert rank({"b", "d"}, ["a", "b", "c", "d"]) == 2
    assert rank({"z"}, ["a", "b"]) is None


def test_stage_follows_the_pipeline():
    reranked = [f"c{i}" for i in range(1, 51)]
    assert stage({"c3"}, reranked, top=["c1", "c3"], extra=[]) == TOP
    assert stage({"c9"}, reranked, top=["c1"], extra=["c9"]) == EXTRA
    assert stage({"c5"}, reranked, top=["c1", "c2"], extra=[]) == CAP          # top-8 by the reranker, cut by the cap
    assert stage({"c20"}, reranked, top=["c1"], extra=[]) == RERANK            # a candidate, below rank 8
    assert stage({"zz"}, reranked, top=["c1"], extra=[]) == DENSE              # not among the 50 candidates


def test_a_source_reports_its_best_chunk_after_the_reranker_and_its_size():
    chunks = [{"chunk_id": "dl1269-0006", "doc_id": "dl1269", "route": "D. Leg. 1269 > Artículo 5.- Tasa",
               "page_start": 4, "page_end": 4},
              {"chunk_id": "dl1269-0007", "doc_id": "dl1269", "route": "D. Leg. 1269 > Artículo 5.- Tasa",
               "page_start": 4, "page_end": 4}]
    r = diagnose_source("DL 1269 art. 5", chunks, dense=["x", "dl1269-0006", "dl1269-0007"],
                        reranked=["x", "y", "dl1269-0007", "dl1269-0006"], top=["x", "y"], extra=[],
                        tokens={"dl1269-0006": 300, "dl1269-0007": 600})
    assert (r["dense_rank"], r["rerank_rank"], r["chunk"], r["tokens"], r["over_max"]) == (2, 3, "dl1269-0007", 600, True)
    assert r["stage"] == CAP


def test_a_source_absent_from_the_candidates_has_no_chunk():
    chunks = [{"chunk_id": "dl1269-0008", "doc_id": "dl1269", "route": "D. Leg. 1269 > Artículo 6.- Pagos",
               "page_start": 4, "page_end": 4}]
    r = diagnose_source("DL 1269 art. 6", chunks, ["x"], ["x"], ["x"], [], {"dl1269-0008": 100})
    assert r["chunk"] is None and r["over_max"] is False and r["stage"] == DENSE


def test_docs_count_orders_documents_by_chunks():
    assert docs_count([{"doc_id": "a"}, {"doc_id": "b"}, {"doc_id": "a"}]) == "a 2, b 1"


def test_summary_counts_sources_and_questions_by_their_worst_source():
    results = [{"id": "2", "stage": TOP}, {"id": "2", "stage": DENSE}, {"id": "3", "stage": TOP}]
    lines = summary(results).splitlines()
    assert lines[1].split()[-2:] == ["1", "1"]          # dense: 1 source, 1 question (Q2)
    assert lines[-2].split()[-2:] == ["2", "1"]         # top-8: 2 sources, 1 question (Q3)
    assert lines[-1].split()[-2:] == ["3", "2"]


def test_best_rank_is_the_best_position_over_the_queries():
    assert dr.best_rank({"b"}, [["a", "x", "b"], ["b"], ["c"]]) == 1
    assert dr.best_rank({"z"}, [["a"], ["b"]]) is None


def test_compare_table_marks_sources_that_reach_or_leave_the_context():
    row = lambda q, d, r, st: {"id": q, "type": "t", "source": "S", "dense_rank": d, "rerank_rank": r, "stage": st}
    before = [row("1", 8, 13, dr.RERANK), row("2", 1, 2, dr.TOP), row("3", 2, 3, dr.TOP)]
    after = [row("1", 2, 4, dr.TOP), row("2", 1, 12, dr.RERANK), row("3", 1, 2, dr.TOP)]
    lines = dr.compare_table(before, [("w1", after)], {"1": "❌", "2": "✅"}).splitlines()[2:]
    assert lines[0] == "| 1 | t | ❌ | S | 8 → 13 → lost (rerank) | 2 → 4 → top **↑** |"
    assert lines[1].endswith("1 → 12 → lost (rerank) **↓** |") and lines[2].endswith("1 → 2 → top |")
    assert "| — |" in lines[2]


def test_compare_table_has_one_column_per_run_with_variants():
    row = lambda st: {"id": "1", "type": "t", "source": "S", "dense_rank": 1, "rerank_rank": 1, "stage": st}
    table = dr.compare_table([row(dr.RERANK)], [("w1", [row(dr.RERANK)]), ("w2", [row(dr.TOP)])], {})
    head, _, line = table.splitlines()
    assert "w1: dense" in head and "w2: dense" in head
    assert line.endswith("1 → 1 → lost (rerank) | 1 → 1 → top **↑** |")
