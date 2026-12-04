# -*- coding: utf-8 -*-
"""بازبینی انتخابی: فقط قطعه‌های مشکوک دوباره با تنظیم/مدل دیگر پردازش می‌شوند.

اصل: بدون مرجع نمی‌شود فهمید کدام خروجی درست‌تر است. پس پیش‌فرض این است که جایگزین‌ها فقط **ثبت** شوند
(برای بازبینی انسانی) و فقط اگر replace=True و اطمینان جایگزین به‌طور محسوس بالاتر باشد، جایگزین شوند.
replace را فقط پس از اثبات سودمندی با benchmark روشن کنید."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Alternative:
    text: str
    confidence: float
    source: str           # مثلاً نام مدل یا تنظیم
    words: list


def word_diff_ratio(a: str, b: str) -> float:
    """نسبت اختلاف کلمه‌ای (۰ = یکسان، ۱ = کاملاً متفاوت) برای تشخیص توافق دو خروجی."""
    x, y = a.split(), b.split()
    if not x and not y:
        return 0.0
    prev = list(range(len(y) + 1))
    for i, p in enumerate(x, 1):
        cur = [i]
        for j, q in enumerate(y, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (p != q)))
        prev = cur
    return prev[-1] / max(len(x), len(y))


def choose(primary_text: str, primary_conf: float, alts: list[Alternative],
           replace: bool = False, margin: float = 0.08, max_diff: float = 0.6) -> tuple[str, str]:
    """(متن انتخابی، وضعیت). وضعیت: kept | replaced | agree | disputed.

    - agree: بیشتر جایگزین‌ها با اصلی هم‌نظرند → چیزی عوض نمی‌شود.
    - disputed: اختلاف باقی ماند → برای بازبینی انسانی."""
    if not alts:
        return primary_text, "kept"
    if all(word_diff_ratio(primary_text, a.text) == 0 for a in alts):
        return primary_text, "agree"
    best = max(alts, key=lambda a: a.confidence)
    if (replace and best.confidence - primary_conf >= margin
            and word_diff_ratio(primary_text, best.text) <= max_diff):
        return best.text, "replaced"
    return primary_text, "disputed"
