# -*- coding: utf-8 -*-
"""اطمینان در سطح قطعه (Segment).

توجه: exp(avg_logprob) احتمال واقعی درستی نیست؛ فقط شاخصی نسبی برای پیدا کردن قطعه‌های مشکوک است
و نباید به‌عنوان «درصد درستی» به کاربر نشان داده شود."""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class Thresholds:
    low_conf: float = 0.60        # exp(avg_logprob) کمتر از این → مشکوک
    low_word_prob: float = 0.35   # احتمال کلمه کمتر از این → کلمهٔ کم‌اطمینان
    low_word_ratio: float = 0.25  # نسبت کلمه‌های کم‌اطمینان به کل
    max_compression: float = 2.4  # بالاتر از این → احتمال تکرار/توهم
    no_speech: float = 0.5        # احتمال نبود گفتار بالاتر از این → مشکوک
    max_unknown_ratio: float = 0.2


def segment_confidence(avg_logprob: float) -> float:
    return math.exp(min(0.0, float(avg_logprob)))


def flag_segment(avg_logprob: float, words: list, no_speech_prob: float = 0.0,
                 compression_ratio: float = 0.0, unknown_ratio: float = 0.0,
                 th: Thresholds | None = None) -> list[str]:
    """فهرست علت‌های مشکوک بودن یک قطعه (خالی = مشکلی دیده نشد). words: (کلمه، شروع، پایان، احتمال)."""
    th = th or Thresholds()
    flags: list[str] = []
    if segment_confidence(avg_logprob) < th.low_conf:
        flags.append("low_confidence")
    if words:
        low = sum(1 for w in words if w[3] < th.low_word_prob)
        if low / len(words) >= th.low_word_ratio:
            flags.append("low_word_probs")
    if compression_ratio and compression_ratio > th.max_compression:
        flags.append("repetition")
    if no_speech_prob > th.no_speech:
        flags.append("maybe_no_speech")
    if unknown_ratio > th.max_unknown_ratio:
        flags.append("unknown_words")
    return flags


FLAG_LABELS = {
    "low_confidence": "اطمینان کلی پایین",
    "low_word_probs": "چند کلمهٔ کم‌اطمینان",
    "repetition": "احتمال تکرار/توهم",
    "maybe_no_speech": "شاید گفتار نباشد",
    "unknown_words": "واژهٔ ناشناخته",
}
