# -*- coding: utf-8 -*-
"""بارگذاری پروفایل‌های configs/*.yaml (fast / balanced / accuracy). اگر PyYAML نصب نبود، تجزیهٔ ساده."""
from __future__ import annotations

from pathlib import Path

CONFIG_DIR = Path(__file__).resolve().parent.parent / "configs"

DEFAULTS = {"profile": "fast", "model": "large-v3", "beam_size": 5, "recheck": False,
            "recheck_max_segments": 8, "recheck_beam_size": 10, "recheck_model": None,
            "replace": False, "thresholds": {},
            "llm": False, "llm_model": None, "llm_url": None, "llm_replace": True, "llm_max_segments": 30}


def _scalar(v: str):
    v = v.split("#", 1)[0].strip()
    if v in ("null", "~", ""):
        return None
    if v in ("true", "false"):
        return v == "true"
    for cast in (int, float):
        try:
            return cast(v)
        except ValueError:
            pass
    return v.strip("'\"")


def _mini_yaml(text: str) -> dict:
    out: dict = {}
    cur = None
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith((" ", "\t")) and cur is not None:
            k, _, v = line.strip().partition(":")
            out[cur][k.strip()] = _scalar(v)
        else:
            k, _, v = line.partition(":")
            if v.split("#", 1)[0].strip() == "":
                out[k.strip()] = {}
                cur = k.strip()
            else:
                out[k.strip()] = _scalar(v)
                cur = None
    return out


def load_profile(name: str) -> dict:
    p = CONFIG_DIR / f"{name}.yaml"
    cfg = dict(DEFAULTS)
    if p.exists():
        text = p.read_text(encoding="utf-8")
        try:
            import yaml
            data = yaml.safe_load(text) or {}
        except ImportError:
            data = _mini_yaml(text)
        cfg.update({k: v for k, v in data.items()})
    return cfg
