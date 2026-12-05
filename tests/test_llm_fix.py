import sys
from pathlib import Path
from types import SimpleNamespace as NS
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from asr.llm_fix import LLMConfig, clean_reply, fix_segments, is_valid


def seg(t, flags=("low_confidence",), conf=0.3):
    return NS(clean=t, text=t, words=[("x", 0, 1, .1)], flags=list(flags), confidence=conf, alternatives=[], recheck="")


def test_replaces_flagged_segment():
    segs = [seg("عمید سلام خوبی مرحبا باشید ببین یه چیزی سایت گنگه"), seg("خوبه", flags=())]
    n, _ = fix_segments(segs, "حمید", LLMConfig(), chat=lambda c, m: "حمید سلام خوبی خسته نباشین ببین یه چیزی سایت گنگه")
    assert n == 1 and segs[0].clean == "حمید سلام خوبی خسته نباشین ببین یه چیزی سایت گنگه" and segs[0].recheck == "llm_replaced" and segs[0].words == []
    assert segs[1].clean == "خوبه"


def test_rejects_rewrite():
    segs = [seg("سلام عمید خوبی")]
    n, notes = fix_segments(segs, "", LLMConfig(), chat=lambda c, m: "درود فراوان بر شما و خانوادهٔ گرامی")
    assert n == 0 and segs[0].clean == "سلام عمید خوبی" and segs[0].recheck == "llm_rejected" and notes


def test_replace_false_only_suggests():
    segs = [seg("سلام عمید خوبی")]
    fix_segments(segs, "", LLMConfig(), replace=False, chat=lambda c, m: "سلام حمید خوبی")
    assert segs[0].clean == "سلام عمید خوبی" and segs[0].recheck == "llm_suggested" and segs[0].alternatives


def test_clean_reply_and_valid():
    assert clean_reply("جملهٔ اصلاح‌شده: «سلام حمید»") == "سلام حمید"
    assert not is_valid("سلام", "", 0.35)


def test_network_error_stops_gracefully():
    import urllib.error
    def boom(c, m):
        raise urllib.error.URLError("down")
    segs = [seg("الف ب ج"), seg("د ه و")]
    n, notes = fix_segments(segs, "", LLMConfig(), chat=boom)
    assert n == 0 and notes
