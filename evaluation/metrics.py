# -*- coding: utf-8 -*-
"""WER/CER همراه با تفکیک جایگزینی (S)، حذف (D) و درج (I)."""
from __future__ import annotations

from dataclasses import dataclass

from .normalize import normalize, raw


@dataclass
class Score:
    n_ref: int
    sub: int
    dele: int
    ins: int

    @property
    def errors(self) -> int:
        return self.sub + self.dele + self.ins

    @property
    def rate(self) -> float:
        return self.errors / max(self.n_ref, 1)

    @property
    def sub_rate(self) -> float:
        return self.sub / max(self.n_ref, 1)

    @property
    def del_rate(self) -> float:
        return self.dele / max(self.n_ref, 1)

    @property
    def ins_rate(self) -> float:
        return self.ins / max(self.n_ref, 1)

    def __add__(self, o: "Score") -> "Score":   # جمع کلمه‌ای (micro-average) برای مجموعه‌ای از فایل‌ها
        return Score(self.n_ref + o.n_ref, self.sub + o.sub, self.dele + o.dele, self.ins + o.ins)


def align_counts(ref: list, hyp: list) -> Score:
    n, m = len(ref), len(hyp)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]))
    i, j, s, de, ins = n, m, 0, 0, 0
    while i > 0 or j > 0:
        if i > 0 and j > 0 and d[i][j] == d[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]):
            s += ref[i - 1] != hyp[j - 1]
            i, j = i - 1, j - 1
        elif i > 0 and d[i][j] == d[i - 1][j] + 1:
            de += 1
            i -= 1
        else:
            ins += 1
            j -= 1
    return Score(n, s, de, ins)


def wer(ref: str, hyp: str, normalized: bool = True) -> Score:
    f = normalize if normalized else raw
    return align_counts(f(ref).split(), f(hyp).split())


def cer(ref: str, hyp: str, normalized: bool = True) -> Score:
    f = normalize if normalized else raw
    return align_counts(list(f(ref).replace(" ", "")), list(f(hyp).replace(" ", "")))


def rtf(elapsed: float, duration: float) -> float:
    return elapsed / duration if duration else 0.0
