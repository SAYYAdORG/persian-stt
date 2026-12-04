# -*- coding: utf-8 -*-
"""ادغام LoRA در مدل پایه و تبدیل به CTranslate2 برای faster-whisper (قابل اجرا روی ویندوز).

python -m training.export_model --base openai/whisper-small --lora runs/small-lora/best --out export/fa-small-ct2
سپس در برنامه: --model export/fa-small-ct2 (مسیر پوشه)"""
from __future__ import annotations

import argparse
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--lora", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--quant", default="int8_float16")
    a = ap.parse_args()
    from peft import PeftModel
    from transformers import WhisperForConditionalGeneration, WhisperProcessor
    merged = Path(a.out + "_merged")
    m = WhisperForConditionalGeneration.from_pretrained(a.base)
    m = PeftModel.from_pretrained(m, a.lora).merge_and_unload()
    m.save_pretrained(merged)
    WhisperProcessor.from_pretrained(a.base).save_pretrained(merged)
    from ctranslate2.converters import TransformersConverter
    TransformersConverter(str(merged), copy_files=["tokenizer.json", "preprocessor_config.json"]).convert(
        a.out, quantization=a.quant, force=True)
    print("✔", a.out)


if __name__ == "__main__":
    main()
