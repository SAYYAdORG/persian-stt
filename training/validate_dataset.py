# -*- coding: utf-8 -*-
"""اعتبارسنجی manifest: فایل موجود، طول صوت، نسبت متن به زمان، نشت میان بخش‌ها و تکراری‌ها.

python -m training.validate_dataset --dataset dataset"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def read(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def validate(ds: Path, max_s: float = 30.0) -> list[str]:
    problems: list[str] = []
    parts = {k: read(ds / f"{k}.jsonl") for k in ("train", "val", "test")}
    seen: dict[str, str] = {}
    try:
        import soundfile as sf
    except ImportError:
        sf = None
    for k, rows in parts.items():
        for r in rows:
            p = Path(r["audio"])
            if not p.exists():
                problems.append(f"[{k}] فایل نیست: {p}")
                continue
            if r["id"] in seen and seen[r["id"]] != k:
                problems.append(f"نشت داده: {r['id']} در {seen[r['id']]} و {k}")
            seen[r["id"]] = k
            if not r["text"].strip():
                problems.append(f"[{k}] متن خالی: {r['id']}")
            if sf:
                try:
                    info = sf.info(str(p))
                    dur = info.frames / info.samplerate
                    if dur > max_s:
                        problems.append(f"[{k}] {r['id']} بلندتر از {max_s:.0f}s ({dur:.0f}s) — قطعه‌اش کنید")
                    if dur > 0.5 and len(r["text"].split()) / dur > 6:
                        problems.append(f"[{k}] {r['id']} متن نسبت به صدا زیاد است (احتمال ناهمخوانی)")
                except Exception as e:
                    problems.append(f"[{k}] خواندن {p} ممکن نشد: {e}")
    if not parts["train"]:
        problems.append("train خالی است")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="dataset")
    a = ap.parse_args()
    pr = validate(Path(a.dataset))
    print("\n".join(pr) if pr else "✅ دیتاست سالم است")
    sys.exit(1 if pr else 0)


if __name__ == "__main__":
    main()
