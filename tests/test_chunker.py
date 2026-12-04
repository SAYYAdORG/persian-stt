import numpy as np
from asr.chunker import split, SR


def test_short_audio_single_chunk():
    a = np.zeros(SR * 10, dtype=np.float32)
    assert len(split(a)) == 1


def test_long_audio_overlap_and_coverage():
    a = (np.random.RandomState(0).randn(SR * 100) * 0.1).astype(np.float32)
    cs = split(a, 30, 1.0)
    assert len(cs) >= 4
    assert cs[0].start == 0 and abs(cs[-1].end - 100) < 1e-6
    for x, y in zip(cs, cs[1:]):
        assert y.start < x.end          # هم‌پوشانی
        assert y.start >= x.start       # پیشرفت


def test_cut_at_quiet_point():
    a = (np.random.RandomState(1).randn(SR * 40) * 0.5).astype(np.float32)
    a[int(29 * SR): int(29.2 * SR)] = 0   # سکوت نزدیک مرز ۳۰ثانیه
    c = split(a, 30, 1.0)[0]
    assert 28.9 < c.end < 29.4
