"""آزمون _recheck با مدل ساختگی (بدون دانلود Whisper)."""
import numpy as np
from types import SimpleNamespace as NS

import transcriber as T


class FakeModel:
    def transcribe(self, clip, **kw):
        seg = NS(text=" متن بهتر ", avg_logprob=-0.1, words=[NS(word="متن", start=0.0, end=0.5, probability=0.9)])
        return iter([seg]), None


def make(profile, replace):
    tr = T.Transcriber(profile=profile)
    tr.cfg = dict(tr.cfg, replace=replace)
    return tr


def test_recheck_records_alternative_without_replacing(monkeypatch):
    monkeypatch.setattr(T, "get_model", lambda *a, **k: FakeModel())
    tr = make("accuracy", False)
    seg = T.Segment(1.0, 3.0, "متن بد.", "متن بد", [], 0.2, ["low_confidence"], raw="متن بد")
    ok = T.Segment(4.0, 6.0, "خوب.", "خوب", [], 0.95, [], raw="خوب")
    tr._recheck([seg, ok], np.zeros(16000 * 8, dtype=np.float32))
    assert seg.clean == "متن بد" and seg.recheck == "disputed" and len(seg.alternatives) == 1
    assert ok.alternatives == []          # قطعهٔ سالم دوباره پردازش نمی‌شود


def test_recheck_replace_when_enabled(monkeypatch):
    monkeypatch.setattr(T, "get_model", lambda *a, **k: FakeModel())
    tr = make("accuracy", True)
    seg = T.Segment(1.0, 3.0, "متن بد", "متن بد", [], 0.2, ["low_confidence"], raw="متن بد")
    tr._recheck([seg], np.zeros(16000 * 8, dtype=np.float32))
    assert seg.recheck == "replaced" and seg.clean == "متن بهتر" and seg.raw == "متن بد"
