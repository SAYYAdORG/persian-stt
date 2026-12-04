# -*- coding: utf-8 -*-
"""خط فرمان:  python cli.py a.mp3 b.m4a --model large-v3 --mode formal --srt"""
import argparse
import os
from pathlib import Path

if not os.environ.get("HF_TOKEN"):
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"

from transcriber import OUTPUT_DIR, Transcriber, write_outputs


def main():
    ap = argparse.ArgumentParser(description="تبدیل فایل صوتی به متن فارسی")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--model", default="large-v3")
    ap.add_argument("--profile", default="fast", choices=["fast", "balanced", "accuracy"])
    ap.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    ap.add_argument("--mode", default="spoken", choices=["spoken", "formal"])
    ap.add_argument("--timestamps", action="store_true")
    ap.add_argument("--srt", action="store_true")
    ap.add_argument("--no-enhance", action="store_true")
    ap.add_argument("--hotwords", default="")
    ap.add_argument("--out", default=str(OUTPUT_DIR))
    a = ap.parse_args()

    tr = Transcriber(model=a.model, device=a.device, mode=a.mode, digits="fa", enhance=not a.no_enhance, profile=a.profile)
    for f in a.files:
        print(f"→ {f}")
        res = tr.transcribe(f, lambda p, d: print(f"\r  {p * 100:5.1f}% {d}   ", end="", flush=True), a.hotwords)
        print()
        for out in write_outputs(res, Path(f).stem, a.out, a.timestamps, a.srt):
            print("  ✔", out)


if __name__ == "__main__":
    main()
