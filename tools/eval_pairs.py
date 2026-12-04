# -*- coding: utf-8 -*-
"""سنجش پیشنهاددهنده: برای هر «غلط» آیا «درست» بین گزینه‌های پیشنهادی هست؟
اجرا:  python tools/eval_pairs.py [samples/sample1_pairs.tsv] [--glossary "کلمه، کلمه"]
(فایل جفت‌ها: هر خط «غلط ⇥ درست»)"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from review import Vocab, core  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("pairs", nargs="?", default=str(Path(__file__).resolve().parent.parent / "samples/sample1_pairs.tsv"))
ap.add_argument("--glossary", default="")
a = ap.parse_args()

v = Vocab(a.glossary)
hit = tot = 0
print(f"فرهنگ لغت: {'دارد (%d واژه)' % len(v.dict) if v.has_dict else 'ندارد'}\n")
for line in Path(a.pairs).read_text(encoding="utf-8").splitlines():
    if "\t" not in line:
        continue
    wrong, right = line.split("\t")
    cands = v.suggest(wrong, n=6)
    ok = any(core(right) == core(c) for c in cands)
    hit += ok
    tot += 1
    print(("✔" if ok else "✘"), wrong, "→", right, "|", "، ".join(cands) or "—")
print(f"\nدرست بین گزینه‌ها: {hit} از {tot}")
