from evaluation.regression import check
from evaluation.evaluate import summarize


def rep(w, d=0.02, cats=None):
    return {"overall": {"wer_norm": w, "del": d}, "by_category": {k: {"wer_norm": v} for k, v in (cats or {}).items()}}


def test_accept_improvement():
    assert check(rep(0.30, cats={"a": 0.3}), rep(0.24, cats={"a": 0.24}), min_gain=0.15) == []


def test_reject_small_gain():
    assert check(rep(0.30), rep(0.29), min_gain=0.15)


def test_reject_category_drop_and_deletions():
    why = check(rep(0.30, 0.02, {"a": 0.2, "b": 0.4}), rep(0.25, 0.05, {"a": 0.3, "b": 0.3}))
    assert len(why) == 2


def test_summarize_by_category():
    rows = [{"id": "1", "category": "x", "ref": "الف ب", "hyp": "الف ب", "duration": 10, "elapsed": 5},
            {"id": "2", "category": "y", "ref": "الف ب", "hyp": "الف", "duration": 10, "elapsed": 5}]
    s = summarize(rows)
    assert s["by_category"]["x"]["wer_norm"] == 0 and s["by_category"]["y"]["del"] == 0.5
    assert s["overall"]["rtf"] == 0.5
