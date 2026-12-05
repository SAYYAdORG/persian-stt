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
    ap.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    ap.add_argument("--mode", default="spoken", choices=["spoken", "formal"])
    ap.add_argument("--timestamps", action="store_true")
    ap.add_argument("--srt", action="store_true")
    ap.add_argument("--no-enhance", action="store_true")
    ap.add_argument("--hotwords", default="")
    ap.add_argument("--profile", default="fast", choices=["fast", "balanced", "accuracy"],
                    help="fast: یک بار پردازش | balanced/accuracy: بازبینی انتخابی قطعه‌های مشکوک")
    ap.add_argument("--llm", action="store_true", help="اصلاح هوشمند قطعه‌های مشکوک با مدل زبانی محلی (Ollama)")
    ap.add_argument("--llm-model", default=None, help="نام مدل (پیش‌فرض qwen2.5:7b)")
    ap.add_argument("--llm-url", default=None, help="آدرس OpenAI-compatible (پیش‌فرض http://localhost:11434/v1)")
    ap.add_argument("--save-raw", action="store_true", help="خروجی خام ASR را در outputs/raw ذخیره کن")
    ap.add_argument("--out", default=str(OUTPUT_DIR))
    a = ap.parse_args()

    tr = Transcriber(model=a.model, device=a.device, mode=a.mode, digits="fa", enhance=not a.no_enhance,
                     profile=a.profile, llm=a.llm or None, llm_model=a.llm_model, llm_url=a.llm_url, raw_dir=Path(a.out) / "raw" if a.save_raw else None)
    for f in a.files:
        print(f"→ {f}")
        res = tr.transcribe(f, lambda p, d: print(f"\r  {p * 100:5.1f}% {d}   ", end="", flush=True), a.hotwords)
        print()
        for n in res.notes:
            print("  " + n)
        for out in write_outputs(res, Path(f).stem, a.out, a.timestamps, a.srt):
            print("  ✔", out)


if __name__ == "__main__":
    main()
