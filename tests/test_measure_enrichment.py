"""The criterion and the counts of scripts/measure_enrichment.py. Invented records."""
from scripts.diagnose_retrieval import EXTRA, RERANK, TOP
from scripts.measure_enrichment import criterion, entries, repeated_questions


def src(q, stage, name="s"):
    return {"id": q, "source": name, "stage": stage}


OK = {"1": "✅", "5": "✅", "2": "⚠️"}


def test_success_needs_two_targets_with_a_source_that_enters_the_context():
    before = [src("1", TOP), src("2", RERANK), src("4", TOP), src("8", RERANK)]
    one = criterion(before, [src("1", TOP), src("2", TOP), src("4", TOP), src("8", RERANK)], OK)
    assert one["enters"] == ["2"] and not one["success"] and not one["adopt"]       # Q4 already had it: does not count
    two = criterion(before, [src("1", TOP), src("2", TOP), src("4", TOP), src("8", EXTRA)], OK)
    assert two["enters"] == ["2", "8"] and two["adopt"] and two["total"] == (2, 4)


def test_veto_a_only_when_a_correct_question_loses_all_its_sources():
    before = [src("2", RERANK), src("8", RERANK), src("1", TOP, "a"), src("1", TOP, "b"), src("5", RERANK)]
    alert = criterion(before, [src("2", TOP), src("8", TOP), src("1", TOP, "a"), src("1", RERANK, "b"),
                               src("5", RERANK)], OK)
    assert alert["veto_a"] == [] and alert["lost"] == [("1", "b")] and alert["adopt"]
    veto = criterion(before, [src("2", TOP), src("8", TOP), src("1", RERANK, "a"), src("1", RERANK, "b"),
                              src("5", RERANK)], OK)
    assert veto["veto_a"] == ["1"] and veto["success"] and not veto["adopt"]


def test_veto_b_when_the_total_drops():
    before = [src("2", RERANK), src("8", RERANK), src("3", TOP, "a"), src("3", TOP, "b"), src("3", TOP, "c")]
    after = [src("2", TOP), src("8", TOP), src("3", RERANK, "a"), src("3", RERANK, "b"), src("3", RERANK, "c")]
    got = criterion(before, after, OK)
    assert got["total"] == (3, 2) and got["veto_b"] and not got["adopt"]


def test_repeated_questions_and_entries():
    recs = [{"chunk_id": c, "questions": ["¿A?", q]} for c, q in (("x", "¿B?"), ("y", "¿C?"), ("z", "¿a?"))]
    assert repeated_questions(recs) == {"x": 1, "y": 1, "z": 2}
    ctx = {"1": {"top": ["x"], "extra": []}, "2": {"top": ["y"], "extra": ["x"]}}
    assert entries(ctx, "x") == (["1"], ["2"])
