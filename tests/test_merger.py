from asr.merger import TimedSeg, merge


def test_no_duplicates_in_overlap():
    # دو قطعه با هم‌پوشانی ۲۹–۳۱؛ جملهٔ «ج» در هر دو دیده شده
    c0 = [TimedSeg(0, 10, "الف"), TimedSeg(29.2, 30.9, "ج")]
    c1 = [TimedSeg(29.2, 30.9, "ج"), TimedSeg(31, 40, "د")]
    out = merge([c0, c1], [(0, 31), (29, 60)])
    assert [s.text for s in out] == ["الف", "ج", "د"]


def test_no_loss():
    c0 = [TimedSeg(0, 5, "یک"), TimedSeg(5, 12, "دو")]
    c1 = [TimedSeg(11.5, 15, "سه")]
    out = merge([c0, c1], [(0, 12), (11, 20)])
    assert [s.text for s in out] == ["یک", "دو", "سه"]


def test_single_chunk_passthrough():
    s = [TimedSeg(0, 1, "x")]
    assert merge([s], [(0, 1)]) == s
