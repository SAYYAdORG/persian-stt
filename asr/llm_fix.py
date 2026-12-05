# -*- coding: utf-8 -*-
"""اصلاح هوشمند قطعه‌های مشکوک با یک مدل زبانی محلی (Ollama) یا هر سرویس سازگار با OpenAI API.

بدون وابستگی تازه (فقط urllib). پیش‌فرض: Ollama روی همین سیستم، رایگان و آفلاین:
    ollama pull qwen2.5:7b
برای سرویس دیگر: متغیرهای PERSIAN_STT_LLM_URL / _MODEL / _KEY یا گزینه‌های CLI و رابط.

ایمنی: مدل کوچک وسوسه می‌شود جمله را بازنویسی کند؛ پس خروجی‌ای که بیش از max_diff از متن اصلی
دور باشد رد می‌شود (نسبت اختلاف کلمه‌ای، همان word_diff_ratio بازبینی انتخابی)."""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Callable, Optional

from asr.ensemble import Alternative, word_diff_ratio

DEFAULT_URL = os.environ.get("PERSIAN_STT_LLM_URL", "http://localhost:11434/v1")
DEFAULT_MODEL = os.environ.get("PERSIAN_STT_LLM_MODEL", "qwen2.5:7b")


@dataclass
class LLMConfig:
    base_url: str = DEFAULT_URL
    model: str = DEFAULT_MODEL
    api_key: str = os.environ.get("PERSIAN_STT_LLM_KEY", "")
    timeout: float = 180.0
    max_diff: float = 0.5       # بیش از این نسبت کلمهٔ تغییرکرده ← رد می‌شود
    max_segments: int = 30      # سقف قطعه‌های ارسالی (هزینه/زمان)


SYSTEM = (
    "تو ویراستار متن‌هایی هستی که یک سیستم تشخیص گفتار از صدای فارسی نوشته است. "
    "سیستم گاهی کلمه‌ای را اشتباه می‌شنود (کلمه‌ای هم‌آوا یا نزدیک به‌هم که در جمله معنا نمی‌دهد). "
    "فقط همین غلط‌های شنیداری را اصلاح کن.\n"
    "قواعد: ۱) معنا، ترتیب جمله و لحن محاوره‌ای را عوض نکن و رسمی‌نویسی نکن. "
    "۲) چیزی اضافه، حذف یا خلاصه نکن. ۳) اگر دربارهٔ کلمه‌ای مطمئن نیستی، همان را نگه دار. "
    "۴) فقط جملهٔ اصلاح‌شده را بنویس؛ بدون توضیح، بدون گیومه."
)


def _headers(cfg: LLMConfig) -> dict:
    h = {"Content-Type": "application/json"}
    if cfg.api_key:
        h["Authorization"] = f"Bearer {cfg.api_key}"
    return h


def is_available(cfg: LLMConfig, timeout: float = 3.0) -> bool:
    try:
        req = urllib.request.Request(cfg.base_url.rstrip("/") + "/models", headers=_headers(cfg))
        with urllib.request.urlopen(req, timeout=timeout):
            return True
    except Exception:
        return False


def _chat(cfg: LLMConfig, messages: list[dict]) -> str:
    body = json.dumps({"model": cfg.model, "messages": messages, "temperature": 0, "stream": False}).encode()
    req = urllib.request.Request(cfg.base_url.rstrip("/") + "/chat/completions", data=body, headers=_headers(cfg))
    with urllib.request.urlopen(req, timeout=cfg.timeout) as r:
        data = json.loads(r.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def _user_msg(text: str, prev: str, nxt: str, glossary: str) -> str:
    parts = []
    if glossary:
        parts.append(f"واژه‌های ویژه (املای درست): {glossary}")
    if prev:
        parts.append(f"جملهٔ قبل (فقط زمینه): {prev}")
    if nxt:
        parts.append(f"جملهٔ بعد (فقط زمینه): {nxt}")
    parts.append(f"جملهٔ مورد بررسی:\n{text}")
    return "\n".join(parts)


_LABEL = re.compile(r"^\s*(?:جمله\S*|متن)\s+(?:اصلاح\S*|مورد\s+بررسی)\s*[:：]\s*", re.U)


def clean_reply(reply: str) -> str:
    t = " ".join(l.strip() for l in (reply or "").strip().splitlines() if l.strip())
    t = _LABEL.sub("", t).strip()
    return t.strip("«»\"'`").strip()


def is_valid(original: str, new: str, max_diff: float) -> bool:
    if not new:
        return False
    if not (0.6 <= len(new) / max(len(original), 1) <= 1.6):
        return False
    return word_diff_ratio(original, new) <= max_diff


def fix_segments(segs: list, glossary: str, cfg: LLMConfig, replace: bool = True,
                 finalize: Optional[Callable[[str], str]] = None,
                 progress: Optional[Callable[[float, str], None]] = None,
                 chat: Callable = _chat) -> tuple[int, list[str]]:
    """قطعه‌های دارای flags را اصلاح می‌کند. خروجی: (تعداد قطعهٔ تغییرکرده، یادداشت‌ها)."""
    flagged = sorted((i for i, s in enumerate(segs) if s.flags), key=lambda i: segs[i].confidence)[: cfg.max_segments]
    notes: list[str] = []
    changed = rejected = 0
    for k, i in enumerate(flagged):
        s = segs[i]
        if progress:
            progress(k / max(len(flagged), 1), f"اصلاح هوشمند {k + 1}/{len(flagged)}…")
        prev = segs[i - 1].clean if i > 0 else ""
        nxt = segs[i + 1].clean if i + 1 < len(segs) else ""
        try:
            reply = chat(cfg, [{"role": "system", "content": SYSTEM},
                               {"role": "user", "content": _user_msg(s.clean, prev, nxt, glossary)}])
        except urllib.error.HTTPError as e:
            hint = f"مدل «{cfg.model}» دانلود نشده است؛ بزنید: ollama pull {cfg.model}" if e.code == 404 else f"خطای HTTP {e.code}"
            notes.append(f"⚠️ {hint}")
            break
        except (urllib.error.URLError, OSError, KeyError, ValueError) as e:
            notes.append(f"⚠️ ارتباط با مدل زبانی قطع شد ({type(e).__name__}); بقیهٔ قطعه‌ها بدون اصلاح ماندند.")
            break
        new = clean_reply(reply)
        if new == s.clean:
            s.recheck = s.recheck or "llm_agree"
            continue
        if not is_valid(s.clean, new, cfg.max_diff):
            rejected += 1
            s.recheck = "llm_rejected"
            continue
        s.alternatives.append(Alternative(new, s.confidence, f"llm/{cfg.model}", []))
        if replace:
            s.clean, s.text = new, (finalize(new) if finalize else new)
            s.words = []  # کلمه‌ها دیگر با متن نمی‌خوانند؛ از بازبینی کلمهٔ مشکوک کنار می‌روند
            s.recheck = "llm_replaced"
            changed += 1
        else:
            s.recheck = "llm_suggested"
    if rejected:
        notes.append(f"ℹ️ {rejected} پیشنهاد مدل چون بیش از حد با متن اصلی فرق داشت رد شد.")
    return changed, notes
