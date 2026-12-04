# -*- coding: utf-8 -*-
"""رجیستری مدل‌ها. مدل فارسی آماده از آینهٔ GitHub (devie-dev/persian-stt-models) دانلود می‌شود.

هشدار: این مدل نسخهٔ CTranslate2 (int8) از vhdm/whisper-large-fa-v1 است (مجوز MIT طبق README مخزن).
منشأ دادهٔ آموزشی و دقت واقعی آن روی گفتار شما معلوم نیست؛ فقط با benchmark/compare_models.py
روی نمونه‌های خودتان با Baseline مقایسه شود."""
from __future__ import annotations

import tarfile
import urllib.request
from pathlib import Path

MODELS_DIR = Path(__file__).resolve().parent.parent / "models"

# نام کوتاه → آدرس دانلود آرشیو CTranslate2
GITHUB_MODELS = {
    "fa-v1": {
        "url": "https://github.com/devie-dev/persian-stt-models/releases/download/v1.0/whisper-large-fa-v1-ct2.tar.gz",
        "dir": "whisper-large-fa-v1-ct2",
        "size_mb": 654,
    },
}


def is_github_model(name: str) -> bool:
    return name in GITHUB_MODELS


def _find_model_dir(root: Path) -> Path | None:
    for p in [root, *root.rglob("*")]:
        if p.is_dir() and (p / "model.bin").exists():
            return p
    return None


def ensure_github_model(name: str, progress=None) -> str:
    """مدل را اگر نیست دانلود و باز می‌کند؛ مسیر پوشهٔ دارای model.bin را برمی‌گرداند."""
    spec = GITHUB_MODELS[name]
    dest = MODELS_DIR / spec["dir"]
    found = _find_model_dir(dest) if dest.exists() else None
    if found:
        return str(found)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    arc = MODELS_DIR / (spec["dir"] + ".tar.gz.part")
    if progress:
        progress(0.0, f"دانلود مدل {name} (حدود {spec['size_mb']}MB، فقط بار اول)…")

    def hook(blocks, bs, total):
        if progress and total > 0:
            progress(min(blocks * bs / total, 1.0) * 0.9, f"دانلود مدل {name}…")

    urllib.request.urlretrieve(spec["url"], arc, hook)
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(arc) as tf:
        base = dest.resolve()
        for m in tf.getmembers():  # جلوگیری از path traversal
            if not (dest / m.name).resolve().is_relative_to(base):
                raise RuntimeError(f"آرشیو ناامن است: {m.name}")
        tf.extractall(dest)
    arc.unlink(missing_ok=True)
    found = _find_model_dir(dest)
    if not found:
        raise RuntimeError("پس از باز کردن آرشیو، model.bin پیدا نشد.")
    return str(found)
