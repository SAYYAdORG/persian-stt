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


def sdi(a: list, b: list) -> tuple[int, int, int, int]:
    """(جایگزینی، حذف، درج، تعداد مرجع) با هم‌ترازی کمینهٔ فاصلهٔ ویرایش."""
    n, m = len(a), len(b)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
    i, j, S, D, I = n, m, 0, 0, 0
    while i or j:
        if i and j and d[i][j] == d[i - 1][j - 1] + (a[i - 1] != b[j - 1]):
            S += a[i - 1] != b[j - 1]; i -= 1; j -= 1
        elif i and d[i][j] == d[i - 1][j] + 1:
            D += 1; i -= 1
        else:
            I += 1; j -= 1
    return S, D, I, n


def detail(ref: str, hyp: str) -> dict:
    """WER (روی متن نرمال‌شده) به‌همراه نرخ جایگزینی/حذف/درج."""
    S, D, I, n = sdi(words_of(ref), words_of(hyp))
    n = max(n, 1)
    return dict(wer=(S + D + I) / n, sub=S / n, dele=D / n, ins=I / n, words=n)


def wer(ref: str, hyp: str) -> tuple[float, float]:
    r, h = words_of(ref), words_of(hyp)
    w = edit_distance(r, h) / max(len(r), 1)
    rc, hc = list("".join(r)), list("".join(h))
    c = edit_distance(rc, hc) / max(len(rc), 1)
    return w, c


def run_dir(folder: Path, model: str, profile: str, mode: str, no_prompt: bool, hotwords: str):
    """پوشهٔ samples/ با audio/، references/ و metadata.csv (ستون‌های id,category,...)؛ خروجی: جدول به تفکیک دسته."""
    import csv
    import time
    from collections import defaultdict
    from transcriber import Transcriber
    meta = {}
    mp = folder / "metadata.csv"
    if mp.exists():
        for r in csv.DictReader(mp.open(encoding="utf-8-sig")):
            meta[r.get("id", "")] = r.get("category", "all") or "all"
    tr = Transcriber(model=model, mode=mode, use_prompt=not no_prompt, profile=profile)
    agg = defaultdict(lambda: dict(S=0, D=0, I=0, N=0, dur=0.0, el=0.0))
    for ref in sorted((folder / "references").glob("*.txt")):
        audio = next(iter(sorted((folder / "audio").glob(ref.stem + ".*"))), None)
        if not audio:
            continue
        res = tr.transcribe(audio, hotwords=hotwords)
        S, D, I, N = sdi(words_of(ref.read_text(encoding="utf-8")), words_of(res.text))
        for key in ("ALL", meta.get(ref.stem, "all")):
            a = agg[key]
            a["S"] += S; a["D"] += D; a["I"] += I; a["N"] += N
            a["dur"] += res.duration; a["el"] += res.elapsed
        print(f"  {ref.stem}: WER={(S + D + I) / max(N, 1):.1%}", flush=True)
    print(f"\nمدل={model} پروفایل={profile}")
    print(f"{'دسته':<14}{'WER':>8}{'جایگزین':>9}{'حذف':>7}{'درج':>7}{'RTF':>7}{'کلمه':>7}")
    for k, a in sorted(agg.items(), key=lambda kv: (kv[0] != "ALL", kv[0])):
        n = max(a["N"], 1)
        print(f"{k:<14}{(a['S'] + a['D'] + a['I']) / n:>8.1%}{a['S'] / n:>9.1%}{a['D'] / n:>7.1%}"
              f"{a['I'] / n:>7.1%}{a['el'] / max(a['dur'], 1e-9):>7.2f}{a['N']:>7}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref")
    ap.add_argument("--hyp")
    ap.add_argument("--audio")
    ap.add_argument("--dir", help="پوشهٔ samples (audio/ references/ metadata.csv)؛ چند مدل: --model a,b,c")
    ap.add_argument("--model", default="large-v3")
    ap.add_argument("--profile", default="fast", choices=["fast", "balanced", "accuracy"])
    ap.add_argument("--mode", default="spoken", choices=["spoken", "formal"])
    ap.add_argument("--no-prompt", action="store_true", help="بدون initial_prompt")
    ap.add_argument("--hotwords", default="")
    a = ap.parse_args()
    if a.dir:
        for m in a.model.split(","):
            run_dir(Path(a.dir), m.strip(), a.profile, a.mode, a.no_prompt, a.hotwords)
        sys.exit(0)
    if not a.ref:
        sys.exit("--ref یا --dir لازم است.")
    ref = Path(a.ref).read_text(encoding="utf-8")
    if a.audio:
        from transcriber import Transcriber
        tr = Transcriber(model=a.model, mode=a.mode, use_prompt=not a.no_prompt, profile=a.profile)
        r = tr.transcribe(a.audio, hotwords=a.hotwords)
        hyp = r.text
        rtf = f"   RTF = {r.elapsed / max(r.duration, 1e-9):.2f}"
    elif a.hyp:
        hyp = Path(a.hyp).read_text(encoding="utf-8")
        rtf = ""
    else:
        sys.exit("یکی از --audio یا --hyp لازم است.")
    w, c = wer(ref, hyp)
    d = detail(ref, hyp)
    print(f"WER = {w:.1%}   CER = {c:.1%}   جایگزین {d['sub']:.1%} | حذف {d['dele']:.1%} | درج {d['ins']:.1%}{rtf}"
          f"   (مدل: {a.model if a.audio else '-'}، پروفایل: {a.profile})")
