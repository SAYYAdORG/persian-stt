# -*- coding: utf-8 -*-
"""سنجش دقت: درصد خطای کلمه (WER) و حرف (CER) نسبت به متن درست.

دو حالت:
  python benchmark.py --audio a.ogg --ref a.ref.txt [--model large-v3-turbo] [--no-prompt] [--mode spoken]
  python benchmark.py --hyp خروجی.txt --ref a.ref.txt          # مقایسهٔ مستقیم دو متن
برای مقایسهٔ تنظیمات، همان فایل را چند بار با گزینه‌های مختلف اجرا کنید و عددها را مقایسه کنید.
نشانه‌گذاری، فاصله‌ی نیم‌فاصله و اعراب در مقایسه نادیده گرفته می‌شود."""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from review import _LET, core  # noqa: E402


def words_of(text: str) -> list[str]:
    return [core(w) for w in re.findall(f"[{_LET}0-9\u06F0-\u06F9]+", text) if core(w)]


def edit_distance(a: list, b: list) -> int:
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def wer(ref: str, hyp: str) -> tuple[float, float]:
    r, h = words_of(ref), words_of(hyp)
    w = edit_distance(r, h) / max(len(r), 1)
    rc, hc = list("".join(r)), list("".join(h))
    c = edit_distance(rc, hc) / max(len(rc), 1)
    return w, c


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--hyp")
    ap.add_argument("--audio")
    ap.add_argument("--model", default="large-v3")
    ap.add_argument("--mode", default="spoken", choices=["spoken", "formal"])
    ap.add_argument("--no-prompt", action="store_true", help="بدون initial_prompt")
    ap.add_argument("--hotwords", default="")
    a = ap.parse_args()
    ref = Path(a.ref).read_text(encoding="utf-8")
    if a.audio:
        from transcriber import Transcriber
        tr = Transcriber(model=a.model, mode=a.mode, use_prompt=not a.no_prompt)
        hyp = tr.transcribe(a.audio, hotwords=a.hotwords).text
    elif a.hyp:
        hyp = Path(a.hyp).read_text(encoding="utf-8")
    else:
        sys.exit("یکی از --audio یا --hyp لازم است.")
    w, c = wer(ref, hyp)
    print(f"WER = {w:.1%}   CER = {c:.1%}   (مدل: {a.model if a.audio else '-'}، "
          f"prompt: {'خاموش' if a.no_prompt else 'روشن'})")
