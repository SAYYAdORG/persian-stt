from asr.confidence import flag_segment, segment_confidence
from asr.ensemble import Alternative, choose, word_diff_ratio
from asr.profiles import load_profile, _mini_yaml


def test_confidence_range():
    assert segment_confidence(0.0) == 1.0
    assert 0 < segment_confidence(-1.0) < 0.4


def test_flags():
    words = [("a", 0, 1, 0.2), ("b", 1, 2, 0.2), ("c", 2, 3, 0.9)]
    f = flag_segment(-1.5, words, 0.9, 3.0)
    assert {"low_confidence", "low_word_probs", "repetition", "maybe_no_speech"} <= set(f)
    assert flag_segment(-0.1, [("a", 0, 1, 0.9)]) == []


def test_choose_never_replaces_by_default():
    alt = Alternative("متن دیگر", 0.99, "m", [])
    assert choose("متن اصلی", 0.3, [alt])[1] == "disputed"
    assert choose("متن اصلی", 0.3, [alt])[0] == "متن اصلی"


def test_choose_replace_with_margin():
    alt = Alternative("متن اصلی خوب", 0.9, "m", [])
    assert choose("متن اصلی", 0.5, [alt], replace=True)[1] == "replaced"
    assert choose("متن اصلی", 0.88, [alt], replace=True)[1] == "disputed"   # حاشیهٔ اطمینان کافی نیست


def test_agree():
    assert choose("الف ب", 0.5, [Alternative("الف ب", 0.9, "m", [])])[1] == "agree"
    assert word_diff_ratio("الف ب", "الف ب") == 0


def test_profiles_load():
    for n in ("fast", "balanced", "accuracy"):
        assert load_profile(n)["profile"] == n
    assert load_profile("accuracy")["recheck"] is True
    assert load_profile("accuracy")["replace"] is False
    assert _mini_yaml("a: 1\nt:\n  x: 0.5\n")["t"]["x"] == 0.5
