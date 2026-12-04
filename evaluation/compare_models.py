# -*- coding: utf-8 -*-
"""مقایسهٔ چند مدل روی همان مجموعهٔ ثابت و ساخت گزارش Markdown.

python -m evaluation.compare_models --samples samples --models large-v3 large-v3-turbo fa-v1 --out reports/compare.md"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from evaluation.evaluate import run  # noqa: E402


def to_markdown(reports: list[dict]) -> str:
    base = reports[0]["overall"]["wer_norm"]
    lines = ["| مدل | پروفایل | WER نرمال | WER خام | CER | حذف | درج | RTF | تغییر نسبی WER |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in reports:
        o = r["overall"]
        rel = (o["wer_norm"] - base) / base if base else 0
        rtf = f"{o['rtf']:.2f}" if o["rtf"] else "-"
        lines.append(f"| {r['model']} | {r['profile']} | {o['wer_norm']:.1%} | {o['wer_raw']:.1%} | {o['cer_norm']:.1%} | "
                     f"{o['del']:.1%} | {o['ins']:.1%} | {rtf} | {rel:+.1%} |")
    cats = sorted({c for r in reports for c in r["by_category"]})
    if cats:
        lines += ["", "### به تفکیک نوع گفتار (WER نرمال)", "", "| نوع | " + " | ".join(r["model"] for r in reports) + " |",
                  "|---|" + "---|" * len(reports)]
        for c in cats:
            cells = [f"{r['by_category'][c]['wer_norm']:.1%}" if c in r["by_category"] else "-" for r in reports]
            lines.append(f"| {c} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", default="samples")
    ap.add_argument("--models", nargs="+", default=["large-v3", "large-v3-turbo", "fa-v1"])
    ap.add_argument("--profile", default="fast")
    ap.add_argument("--device", default="auto")
    ap.add_argument("--out", default="reports/compare.md")
    a = ap.parse_args()
    reports = []
    for m in a.models:
        print(f"== {m}")
        reports.append(run(Path(a.samples), m, a.profile, a.device))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(to_markdown(reports), encoding="utf-8")
    out.with_suffix(".json").write_text(json.dumps(reports, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"گزارش: {out}")


if __name__ == "__main__":
    main()
