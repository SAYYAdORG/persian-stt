# -*- coding: utf-8 -*-
"""اصلاح خودکار کلمه‌های کم‌اطمینان که به یکی از واژه‌های ویژه (data/hotwords.txt) بسیار نزدیک‌اند.

مثال: «کابیلتی» با احتمال کم ← «کابینتی». فقط وقتی جایگزین می‌شود که هر دو شرط برقرار باشد:
۱) احتمال کلمه از max_prob کمتر باشد؛  ۲) فاصلهٔ ویرایشی با واژهٔ ویژه کوچک باشد (کلمه‌های کوتاه ≤۱، بلندتر ≤۲)."""
from __future__ import annotations

import re

try:
    from rapidfuzz.distance import Levenshtein
except ImportError:  # پشتیبان خالص-پایتون اگر rapidfuzz نصب نبود
    class Levenshtein:  # type: ignore
        @staticmethod
        def distance(a: str, b: str) -> int:
            prev = list(range(len(b) + 1))
            for i, x in enumerate(a, 1):
                cur = [i]
                for j, y in enumerate(b, 1):
                    cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
                prev = cur
            return prev[-1]

ZWNJ = "\u200c"
_PUNCT = ".,،؛:!?؟…«»\"'()[]"


def _plain(w: str) -> str:
    return w.replace(ZWNJ, "").strip(_PUNCT + " ")


def _max_dist(n: int) -> int:
    return 1 if n <= 5 else 2


def best_match(word: str, hotwords: list[str]) -> str | None:
    w = _plain(word)
    if len(w) < 3:
        return None
    best, best_d = None, 99
    for h in hotwords:
        hp = _plain(h)
        if " " in hp or abs(len(hp) - len(w)) > 2:
            continue
        if w == hp:
            return None  # خودش درست است
        d = Levenshtein.distance(w, hp)
        if d <= _max_dist(min(len(w), len(hp))) and d < best_d:
            best, best_d = h, d
    return best


def fix_hotwords(text: str, words: list, hotwords: list[str], max_prob: float = 0.5) -> tuple[str, list[tuple[str, str]]]:
    """words: (کلمه، شروع، پایان، احتمال). خروجی: (متن اصلاح‌شده، فهرست (قبل، بعد))."""
    changes: list[tuple[str, str]] = []
    if not hotwords or not words:
        return text, changes
    for w in words:
        raw, prob = w[0], w[3]
        if prob >= max_prob:
            continue
        core = raw.strip(_PUNCT + " ")
        h = best_match(core, hotwords)
        if not h or not core:
            continue
        pat = re.compile(r"(?<![\w\u200c])" + re.escape(core) + r"(?![\w\u200c])")
        new, n = pat.subn(h, text, count=1)
        if n:
            text = new
            changes.append((core, h))
    return text, changes
