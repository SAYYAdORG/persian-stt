# -*- coding: utf-8 -*-
"""تبدیل مدل Whisper فارسی (Hugging Face) به CTranslate2 برای faster-whisper، حتی وقتی tokenizer.json ندارد.

مشکل: مدل vhdm/whisper-large-fa-v1 فایل tokenizer.json (و شاید preprocessor_config.json / generation_config.json) ندارد
و مبدل CTranslate2 با خطای «File tokenizer.json does not exist» متوقف می‌شود.
راه‌حل: این اسکریپت مدل را بدون توکن دانلود می‌کند، فایل‌های جاافتاده را از مدل پایه‌اش
(openai/whisper-large-v3-turbo طبق model card) می‌گیرد، و بعد تبدیل را انجام می‌دهد.

نصب لازم (یک بار):   pip install torch --index-url https://download.pytorch.org/whl/cpu
                      pip install transformers
اجرا (داخل پوشهٔ پروژه، با venv فعال):
    python tools/convert_fa_model.py
    python tools/convert_fa_model.py vhdm/whisper-large-fa-v1 models/whisper-large-fa-v1-ct2 --quantization int8
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_IMPLICIT_TOKEN", "1")  # توکن قدیمی/منقضی ارسال نشود (باید قبل از import hub باشد)

NEEDED = ("tokenizer.json", "preprocessor_config.json", "generation_config.json")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", nargs="?", default="vhdm/whisper-large-fa-v1", help="مدل Hugging Face")
    ap.add_argument("output", nargs="?", default="models/whisper-large-fa-v1-ct2", help="پوشهٔ خروجی")
    ap.add_argument("--base", default="openai/whisper-large-v3-turbo", help="مدل پایه برای فایل‌های جاافتاده")
    ap.add_argument("--quantization", default="float16", choices=["float16", "int8", "int8_float16", "float32"],
                    help="float16 = دقت بیشتر؛ int8 = حجم کمتر (حدود نصف)")
    ap.add_argument("--force", action="store_true", help="اگر پوشهٔ خروجی هست، بازنویسی شود")
    a = ap.parse_args()

    try:
        import torch  # noqa: F401
        import transformers  # noqa: F401
        from ctranslate2.converters import TransformersConverter
        from huggingface_hub import hf_hub_download, snapshot_download
    except ImportError as e:
        sys.exit(f"کتابخانهٔ لازم نصب نیست ({e.name}). اول این‌ها را بزنید:\n"
                 "  pip install torch --index-url https://download.pytorch.org/whl/cpu\n"
                 "  pip install transformers")

    out = Path(a.output)
    if out.exists() and not a.force:
        sys.exit(f"پوشهٔ خروجی از قبل هست: {out}\nبرای بازنویسی --force بزنید.")
    out.parent.mkdir(parents=True, exist_ok=True)

    print(f"۱) دانلود {a.model} (بدون توکن)…")
    src = Path(snapshot_download(a.model, token=False))

    stage = out.parent / f"_src_{out.name}"
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True)
    print("۲) آماده‌سازی پوشهٔ موقت…")
    for f in src.iterdir():
        if not f.is_file():
            continue
        real = f.resolve()
        dst = stage / f.name
        try:
            os.link(real, dst)          # بدون کپی دوباره (هم‌درایو)
        except OSError:
            shutil.copy2(real, dst)

    for name in NEEDED:
        if not (stage / name).exists():
            try:
                p = hf_hub_download(a.base, name, token=False)
            except Exception as e:
                if name == "tokenizer.json":
                    sys.exit(f"گرفتن {name} از {a.base} ممکن نشد: {e}")
                print(f"   هشدار: {name} از {a.base} گرفته نشد ({e}); ادامه می‌دهیم.")
                continue
            shutil.copy2(p, stage / name)
            print(f"   {name} از مدل پایه ({a.base}) گرفته شد")

    copy_files = [n for n in ("tokenizer.json", "preprocessor_config.json") if (stage / n).exists()]
    print(f"۳) تبدیل به CTranslate2 ({a.quantization})… چند دقیقه طول می‌کشد")
    TransformersConverter(str(stage), copy_files=copy_files).convert(
        str(out), quantization=a.quantization, force=a.force)

    shutil.rmtree(stage, ignore_errors=True)
    print(f"\n✔ تمام شد: {out}\nفایل‌ها: {', '.join(sorted(p.name for p in out.iterdir()))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
