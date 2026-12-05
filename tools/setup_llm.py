# -*- coding: utf-8 -*-
"""راه‌اندازی یک‌مرحله‌ای مدل زبانی محلی:   python tools/setup_llm.py [--model qwen2.5:7b]

Ollama برنامهٔ جداست (بستهٔ pip نیست) و در requirements.txt نمی‌آید. این ابزار:
۱) بررسی می‌کند Ollama نصب است؛ اگر نه، دستور نصب مناسب سیستم شما را چاپ می‌کند؛
۲) مدل را با «ollama pull» دانلود می‌کند."""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys

INSTALL = {
    "win32": "winget install Ollama.Ollama      (یا نصب‌کننده از https://ollama.com/download)",
    "darwin": "brew install ollama      (یا نصب‌کننده از https://ollama.com/download)",
    "linux": "curl -fsSL https://ollama.com/install.sh | sh",
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="qwen2.5:7b")
    a = ap.parse_args()
    if not shutil.which("ollama"):
        plat = "win32" if sys.platform.startswith("win") else "darwin" if sys.platform == "darwin" else "linux"
        print("Ollama نصب نیست. ابتدا این دستور را اجرا کنید، سپس ترمینال را ببندید و دوباره باز کنید:\n")
        print("   " + INSTALL[plat])
        print("\nبعد دوباره اجرا کنید:  python tools/setup_llm.py")
        return 1
    print(f"دانلود مدل {a.model} (بار اول چند گیگابایت است)…")
    r = subprocess.run(["ollama", "pull", a.model])
    if r.returncode == 0:
        print("✔ آماده است. در رابط وب تیک «اصلاح هوشمند» را بزنید یا در CLI از --llm استفاده کنید.")
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
