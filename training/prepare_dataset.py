# -*- coding: utf-8 -*-
"""ساخت manifest آموزش از پوشهٔ audio/ + references/ (همان ساختار samples/) و تقسیم train/val/test.

python -m training.prepare_dataset --src data_raw --out dataset --val 0.1 --test 0.1
تقسیم بر اساس فایل منبع/گوینده انجام می‌شود تا یک فایل در دو بخش نیفتد (نشت داده)."""
from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path

from evaluation.normalize import normalize

EXT = (".wav", ".mp3", ".m4a", ".ogg", ".flac", ".opus")


def build(src: Path, val: float, test: float, seed: int = 42) -> dict[str, list[dict]]:
    meta = {}
    if (src / "metadata.csv").exists():
        with (src / "metadata.csv").open(encoding="utf-8-sig", newline="") as f:
            meta = {r["id"]: r for r in csv.DictReader(f)}
    items = []
    for a in sorted((src / "audio").glob("*")):
        r = src / "references" / (a.stem + ".txt")
        if a.suffix.lower() in EXT and r.exists():
            text = normalize(r.read_text(encoding="utf-8"))
            if text:
                m = meta.get(a.stem, {})
                items.append({"audio": str(a), "text": text, "id": a.stem,
                              "category": m.get("category", "unknown"), "group": m.get("speaker_group", a.stem)})
    groups = sorted({i["group"] for i in items})
    random.Random(seed).shuffle(groups)
    n = len(groups)
    n_test, n_val = max(1, round(n * test)) if n > 2 else 0, max(1, round(n * val)) if n > 2 else 0
    gset = {"test": set(groups[:n_test]), "val": set(groups[n_test:n_test + n_val])}
    out = {"train": [], "val": [], "test": []}
    for i in items:
        out["test" if i["group"] in gset["test"] else "val" if i["group"] in gset["val"] else "train"].append(i)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", default="dataset")
    ap.add_argument("--val", type=float, default=0.1)
    ap.add_argument("--test", type=float, default=0.1)
    a = ap.parse_args()
    parts = build(Path(a.src), a.val, a.test)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for k, v in parts.items():
        with (out / f"{k}.jsonl").open("w", encoding="utf-8") as f:
            for r in v:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"{k}: {len(v)}")


if __name__ == "__main__":
    main()
