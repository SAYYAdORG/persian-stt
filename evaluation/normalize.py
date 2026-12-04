# -*- coding: utf-8 -*-
"""نرمال‌سازی متن برای مقایسهٔ WER. نرمال‌سازی «خام» نداریم: raw = فقط trim و فاصله‌های اضافه."""
from __future__ import annotations

import re

_DIAC = re.compile("[\u064B-\u065F\u0670\u0640\u200e\u200f\u200d]")
_PUNCT = re.compile(r"[\u060C\u061B\u061F!\"#$%&'()*+,\-./:;<=>?@\[\]^_`{|}~«»…،؛؟]")
_MAP = str.maketrans({"ك": "ک", "ي": "ی", "ى": "ی", "ە": "ه", "ۀ": "ه", "ة": "ه", "أ": "ا", "إ": "ا", "ٱ": "ا",
                      "\u200c": " "})   # نیم‌فاصله → فاصله (کلمه‌های ترکیبی جدا شمرده می‌شوند)
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def raw(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def normalize(text: str) -> str:
    t = _DIAC.sub("", text)
    t = t.translate(_MAP).translate(_DIGITS)
    t = _PUNCT.sub(" ", t)
    return re.sub(r"\s+", " ", t).strip()
