# -*- coding: utf-8 -*-
"""ارزیابی مدل صادرشده (CTranslate2) روی samples ثابت و مقایسه با Baseline (دروازهٔ رگرسیون).

python -m training.evaluate_checkpoint --model export/fa-small-ct2 --baseline reports/large-v3.json --samples samples"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from evaluation.evaluate import run
from evaluation.regression import check


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--samples", default="samples")
    ap.add_argument("--baseline", default="")
    ap.add_argument("--out", default="reports/checkpoint.json")
    a = ap.parse_args()
    rep = run(Path(a.samples), a.model, "fast")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    o = rep["overall"]
    print(f"WER={o['wer_norm']:.1%} CER={o['cer_norm']:.1%}")
    if a.baseline:
        why = check(json.loads(Path(a.baseline).read_text("utf-8")), rep)
        print("❌ " + "; ".join(why) if why else "✅ پذیرفته")
        sys.exit(1 if why else 0)


if __name__ == "__main__":
    main()
