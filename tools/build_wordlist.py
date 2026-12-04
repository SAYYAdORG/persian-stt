# -*- coding: utf-8 -*-
"""ساخت فرهنگ لغت data/words.txt از متن‌های فارسیِ خودتان (کتاب، مقاله، ویکی‌پدیا، رونویسی‌های ویرایش‌شده).
اجرا:  python tools/build_wordlist.py متن1.txt متن2.txt --min-count 3
واژه‌هایی که حداقل min-count بار آمده باشند نگه داشته می‌شوند (غلط‌های نادر حذف می‌شوند).
مجوز متن‌های منبع با خودتان است؛ این ابزار فقط شمارش می‌کند."""
import argparse
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from review import _LET, core  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("files", nargs="+")
ap.add_argument("--min-count", type=int, default=3)
ap.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "data/words.txt"))
a = ap.parse_args()

cnt: Counter = Counter()
for f in a.files:
    text = Path(f).read_text(encoding="utf-8", errors="ignore")
    cnt.update(core(w) for w in re.findall(f"[{_LET}]+", text) if len(core(w)) > 1)
words = sorted(w for w, c in cnt.items() if c >= a.min_count)
Path(a.out).write_text("\n".join(words) + "\n", encoding="utf-8")
print(f"{len(words)} واژه در {a.out} نوشته شد.")
