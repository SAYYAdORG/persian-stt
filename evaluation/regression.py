# -*- coding: utf-8 -*-
"""دروازهٔ پذیرش: گزارش جدید را با Baseline مقایسه می‌کند.

python -m evaluation.regression --baseline reports/baseline.json --new reports/new.json
کد خروج ۰ = پذیرفته، ۱ = رد."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def check(base: dict, new: dict, min_gain: float = 0.0, max_cat_loss: float = 0.02,
          max_del_increase: float = 0.01) -> list[str]:
    """فهرست دلیل‌های رد (خالی = پذیرفته).
    min_gain: کاهش نسبی لازم WER کلی (مثلاً 0.15 برای هدف ۱۵٪).
    max_cat_loss: بیشترین افزایش مطلق مجاز WER در هر دستهٔ گفتاری. max_del_increase: برای نرخ حذف کلمه."""
    why = []
    b, n = base["overall"], new["overall"]
    if b["wer_norm"] > 0 and (b["wer_norm"] - n["wer_norm"]) / b["wer_norm"] < min_gain:
        why.append(f"کاهش نسبی WER کمتر از {min_gain:.0%} است ({b['wer_norm']:.1%} → {n['wer_norm']:.1%})")
    if n["del"] - b["del"] > max_del_increase:
        why.append(f"نرخ حذف کلمه بالا رفت ({b['del']:.1%} → {n['del']:.1%})")
    for cat, bc in base.get("by_category", {}).items():
        nc = new.get("by_category", {}).get(cat)
        if nc and nc["wer_norm"] - bc["wer_norm"] > max_cat_loss:
            why.append(f"افت در دستهٔ «{cat}» ({bc['wer_norm']:.1%} → {nc['wer_norm']:.1%})")
    return why


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--min-gain", type=float, default=0.0)
    a = ap.parse_args()
    why = check(json.loads(Path(a.baseline).read_text("utf-8")), json.loads(Path(a.new).read_text("utf-8")), a.min_gain)
    if why:
        print("❌ رد شد:\n  - " + "\n  - ".join(why))
        sys.exit(1)
    print("✅ پذیرفته شد")


if __name__ == "__main__":
    main()
