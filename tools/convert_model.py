# -*- coding: utf-8 -*-
"""تبدیل مدل Hugging Face (مثلاً vhdm/whisper-large-fa-v1 یا خروجی LoRA ادغام‌شده) به CTranslate2 برای faster-whisper.
اجرا:  python tools/convert_model.py vhdm/whisper-large-fa-v1 models/whisper-large-fa-v1-ct2
نیاز: pip install -r requirements-train.txt  (ctranslate2 + transformers + torch؛ فقط برای تبدیل)
اگر مدل CT2 آماده دارید (مثلاً از GitHub Releases مخزن devie-dev/persian-stt-models)، فقط پوشه را در models/ باز کنید."""
import subprocess
import sys

if len(sys.argv) < 3:
    sys.exit(__doc__)
src, dst = sys.argv[1], sys.argv[2]
cmd = [sys.executable, "-m", "ctranslate2.converters.transformers", "--model", src, "--output_dir", dst,
       "--copy_files", "tokenizer.json", "preprocessor_config.json", "--quantization", "float16", "--force"]
sys.exit(subprocess.call(cmd))
