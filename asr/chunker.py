# -*- coding: utf-8 -*-
"""تقسیم صدا به قطعه‌های هم‌پوشان (برای پردازش مدل‌های ضعیف‌تر یا صدای بسیار طولانی).

برش ترجیحاً در کم‌انرژی‌ترین نقطهٔ پنجرهٔ مرز انجام می‌شود تا وسط کلمه بریده نشود."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

SR = 16000


@dataclass
class Chunk:
    index: int
    start: float   # ثانیه
    end: float
    audio: np.ndarray


def _quiet_point(audio: np.ndarray, lo: int, hi: int, win: int = 800) -> int:
    """نمونهٔ با کمترین انرژی بین lo و hi."""
    hi = min(hi, len(audio))
    if hi - lo <= win:
        return (lo + hi) // 2
    seg = np.abs(audio[lo:hi]).astype(np.float32)
    k = np.ones(win, dtype=np.float32) / win
    energy = np.convolve(seg, k, mode="valid")
    return lo + int(np.argmin(energy)) + win // 2


def split(audio: np.ndarray, chunk_s: float = 30.0, overlap_s: float = 1.0,
          snap_s: float = 2.0, sr: int = SR) -> list[Chunk]:
    """هر قطعه حدود chunk_s ثانیه است و overlap_s ثانیه با قطعهٔ بعدی هم‌پوشانی دارد."""
    if chunk_s <= overlap_s * 2:
        raise ValueError("chunk_s باید از دو برابر overlap_s بزرگ‌تر باشد")
    n = len(audio)
    if n <= chunk_s * sr:
        return [Chunk(0, 0.0, n / sr, audio)]
    chunks: list[Chunk] = []
    start = 0
    while start < n:
        end = start + int(chunk_s * sr)
        if end >= n:
            end = n
        else:  # نقطهٔ برش را به ساکت‌ترین جای نزدیک مرز ببر
            end = _quiet_point(audio, end - int(snap_s * sr), end)
        chunks.append(Chunk(len(chunks), start / sr, end / sr, audio[start:end]))
        if end >= n:
            break
        start = max(end - int(overlap_s * sr), start + 1)
    return chunks
