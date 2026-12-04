# -*- coding: utf-8 -*-
"""ارزیابی روی مجموعهٔ ثابت:  samples/{audio,references}/ + metadata.csv

metadata.csv ستون‌ها: id,category,duration,speakers,quality,accent,ref_version
python -m evaluation.evaluate --samples samples --model large-v3 --profile accuracy --out reports/large-v3.json
گزارش: WER/CER خام و نرمال، S/D/I، RTF، و تفکیک بر اساس نوع گفتار."""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from evaluation.metrics import Score, cer, wer  # noqa: E402

AUDIO_EXT = (".wav", ".mp3", ".m4a", ".ogg", ".flac", ".opus", ".mp4", ".mkv", ".webm")


def load_metadata(samples: Path) -> dict[str, dict]:
    meta: dict[str, dict] = {}
    p = samples / "metadata.csv"
    if p.exists():
        with p.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                meta[row["id"]] = row
    return meta


def find_items(samples: Path) -> list[tuple[str, Path, Path]]:
    items = []
    for a in sorted((samples / "audio").glob("*")):
        if a.suffix.lower() in AUDIO_EXT:
            ref = samples / "references" / (a.stem + ".txt")
            if ref.exists():
                items.append((a.stem, a, ref))
    return items


def summarize(rows: list[dict]) -> dict:
    """rows: برای هر فایل {id, category, hyp, ref, duration, elapsed}. جمع کلمه‌ای (micro) محاسبه می‌شود."""
    def agg(subset):
        tot = {"wer_norm": Score(0, 0, 0, 0), "wer_raw": Score(0, 0, 0, 0), "cer_norm": Score(0, 0, 0, 0)}
        dur = el = 0.0
        for r in subset:
            tot["wer_norm"] += wer(r["ref"], r["hyp"], True)
            tot["wer_raw"] += wer(r["ref"], r["hyp"], False)
            tot["cer_norm"] += cer(r["ref"], r["hyp"], True)
            dur += r.get("duration", 0.0)
            el += r.get("elapsed", 0.0)
        w = tot["wer_norm"]
        return {"files": len(subset), "wer_norm": w.rate, "wer_raw": tot["wer_raw"].rate, "cer_norm": tot["cer_norm"].rate,
                "sub": w.sub_rate, "del": w.del_rate, "ins": w.ins_rate,
                "rtf": (el / dur) if dur else None}
    by_cat: dict[str, list] = defaultdict(list)
    for r in rows:
        by_cat[r.get("category") or "unknown"].append(r)
    return {"overall": agg(rows), "by_category": {k: agg(v) for k, v in sorted(by_cat.items())}}


def run(samples: Path, model: str, profile: str, device: str = "auto", limit: int = 0) -> dict:
    from transcriber import Transcriber
    meta = load_metadata(samples)
    tr = Transcriber(model=model, device=device, profile=profile, mode="spoken")
    rows = []
    items = find_items(samples)
    if limit:
        items = items[:limit]
    if not items:
        raise SystemExit(f"هیچ جفت صوت/مرجعی در {samples} پیدا نشد.")
    for sid, audio, ref in items:
        t0 = time.time()
        res = tr.transcribe(audio)
        rows.append({"id": sid, "category": meta.get(sid, {}).get("category", "unknown"),
                     "hyp": res.text, "ref": ref.read_text(encoding="utf-8"),
                     "duration": res.duration, "elapsed": time.time() - t0})
        print(f"  {sid}: {wer(rows[-1]['ref'], res.text).rate:.1%}")
    return {"model": model, "profile": profile, **summarize(rows),
            "per_file": {r["id"]: wer(r["ref"], r["hyp"]).rate for r in rows}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", default="samples")
    ap.add_argument("--model", default="large-v3")
    ap.add_argument("--profile", default="fast", choices=["fast", "balanced", "accuracy"])
    ap.add_argument("--device", default="auto")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    rep = run(Path(a.samples), a.model, a.profile, a.device, a.limit)
    o = rep["overall"]
    print(f"\nWER(نرمال)={o['wer_norm']:.1%}  WER(خام)={o['wer_raw']:.1%}  CER={o['cer_norm']:.1%}  "
          f"S/D/I={o['sub']:.1%}/{o['del']:.1%}/{o['ins']:.1%}  RTF={o['rtf'] and round(o['rtf'], 2)}")
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
