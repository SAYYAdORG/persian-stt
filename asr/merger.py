# -*- coding: utf-8 -*-
"""ادغام نتیجهٔ قطعه‌های هم‌پوشان بدون تکرار یا حذف کلمه.

قاعده: ناحیهٔ هم‌پوشانی میان قطعهٔ i و i+1 را «مرز» می‌گیریم (وسط ناحیه). هر قطعهٔ متنی که نقطهٔ میانی‌اش
قبل از مرز باشد از قطعهٔ i می‌آید و بعد از مرز از قطعهٔ i+1. قطعه‌های دقیقاً تکراری کنار هم هم حذف می‌شوند."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class TimedSeg:
    start: float
    end: float
    text: str
    extra: dict = field(default_factory=dict)


def _norm(t: str) -> str:
    return "".join(ch for ch in t if ch.isalnum())


def merge(chunk_segments: list[list[TimedSeg]], bounds: list[tuple[float, float]]) -> list[TimedSeg]:
    """chunk_segments[i]: قطعه‌های متنی قطعهٔ i با زمان مطلق؛ bounds[i]: (شروع، پایان) قطعهٔ i."""
    if len(chunk_segments) != len(bounds):
        raise ValueError("تعداد قطعه‌ها و مرزها برابر نیست")
    out: list[TimedSeg] = []
    n = len(chunk_segments)
    for i, segs in enumerate(chunk_segments):
        left = (bounds[i - 1][1] + bounds[i][0]) / 2 if i > 0 else float("-inf")      # وسط هم‌پوشانی با قبلی
        right = (bounds[i][1] + bounds[i + 1][0]) / 2 if i < n - 1 else float("inf")  # وسط هم‌پوشانی با بعدی
        for s in segs:
            mid = (s.start + s.end) / 2
            if not (left <= mid < right):
                continue
            if out and _norm(out[-1].text) == _norm(s.text) and abs(out[-1].start - s.start) < 1.0:
                continue
            out.append(s)
    out.sort(key=lambda s: s.start)
    return out
