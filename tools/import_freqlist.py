# -*- coding: utf-8 -*-
"""ساخت data/words.txt از فهرست بسامد «FrequencyWords» (زیرنویس‌های فارسی؛ شامل واژه‌های گفتاری).
اجرا:
  curl -L -o fa_50k.txt https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/fa/fa_50k.txt
  python tools/import_freqlist.py fa_50k.txt --min-count 20
مجوز داده: CC-BY-SA 4.0 (مخزن hermitdave/FrequencyWords) — پیش از استفادهٔ تجاری خودتان بررسی کنید."""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from review import _LET, core  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("file")
ap.add_argument("--min-count", type=int, default=20)
ap.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "data/words.txt"))
ap.add_argument("--append", action="store_true", help="به words.txt موجود اضافه کن")
a = ap.parse_args()

words: set[str] = set()
out = Path(a.out)
if a.append and out.exists():
    words.update(x.strip() for x in out.read_text(encoding="utf-8").splitlines() if x.strip())
for line in Path(a.file).read_text(encoding="utf-8", errors="ignore").splitlines():
    p = line.split()
    if len(p) != 2 or not p[1].isdigit() or int(p[1]) < a.min_count:
        continue
    if re.fullmatch(f"[{_LET}]+", p[0]) and len(core(p[0])) >= 2:
        words.add(core(p[0]))
out.write_text("\n".join(sorted(words)) + "\n", encoding="utf-8")
print(f"{len(words)} واژه در {out} نوشته شد.")
