# -*- coding: utf-8 -*-
"""مقایسهٔ تنظیم‌ها روی یک فایل صوتی با متن درست؛ خروجی: جدول WER/CER.
اجرا:
  python tools/ab_test.py --audio samples/sample1.ogg --ref samples/sample1.ref.txt
  python tools/ab_test.py --audio a.ogg --ref a.ref.txt --models large-v3 large-v3-turbo --only baseline no_prompt hotwords
هر تنظیم یک بار رونویسی می‌کند (روی CPU ممکن است چند دقیقه طول بکشد). مدل‌ها فقط یک بار بارگذاری می‌شوند.
فقط یک متغیر در هر ردیف نسبت به baseline عوض می‌شود تا اثرش جدا دیده شود.
توجه: نتیجه روی یک فایل است؛ برای تصمیم‌گیری چند فایل با گویندهٔ متفاوت اضافه کنید."""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from benchmark import wer  # noqa: E402
from review import add_pause_punct  # noqa: E402
from transcriber import Transcriber, load_hotwords  # noqa: E402

# نام: (kwargs برای Transcriber، آیا hotwords فایل/آرگومان استفاده شود)
VARIANTS = {
    "baseline":      ({}, False),
    "no_prompt":     ({"use_prompt": False}, False),
    "hotwords":      ({}, True),
    "no_enhance":    ({"enhance": False}, False),
    "rep_penalty_1": ({"repetition_penalty": 1.0}, False),
    "cond_prev":     ({"condition_on_previous_text": True}, False),
    "beam_8":        ({"beam_size": 8}, False),
}

ap = argparse.ArgumentParser()
ap.add_argument("--audio", required=True)
ap.add_argument("--ref", required=True)
ap.add_argument("--models", nargs="+", default=["large-v3"])
ap.add_argument("--only", nargs="*", help="فقط این تنظیم‌ها: " + ", ".join(VARIANTS))
ap.add_argument("--hotwords", default="", help="واژه‌های اضافه (علاوه بر data/hotwords.txt)")
a = ap.parse_args()

ref = Path(a.ref).read_text(encoding="utf-8")
names = a.only or list(VARIANTS)
rows = []
for model in a.models:
    for name in names:
        kw, use_hw = VARIANTS[name]
        t0 = time.time()
        tr = Transcriber(model=model, **kw)
        # بدون hotwords: فایل data/hotwords.txt هم نباید اثر بگذارد → مسیر خالی
        import transcriber as T
        old = T.HOTWORDS_FILE
        if not use_hw:
            T.HOTWORDS_FILE = Path("/nonexistent")
        try:
            res = tr.transcribe(a.audio, hotwords=a.hotwords if use_hw else "")
        finally:
            T.HOTWORDS_FILE = old
        for label, text in (("خام", res.text), ("+مکث", add_pause_punct(res.text, res.all_words()))):
            w, c = wer(ref, text)
            rows.append((model, name, label, w, c, time.time() - t0))
            print(f"{model:16} {name:14} {label:5} WER={w:6.1%} CER={c:6.1%}  ({time.time() - t0:.0f}s)", flush=True)

best = min(rows, key=lambda r: r[3])
print(f"\nبهترین: {best[0]} / {best[1]} / {best[2]} با WER={best[3]:.1%}")
