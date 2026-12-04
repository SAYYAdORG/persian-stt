# -*- coding: utf-8 -*-
"""اصلاح املا، نیم‌فاصله، نشانه‌گذاری و دستور زبان فارسی روی متنِ خروجی.

دو لایه:
  ۱) قواعد آفلاین (سریع، رایگان، بدون اینترنت): data/corrections.txt + قواعد نشانه‌گذاری
  ۲) اختیاری: بازبینی هوشمند با Claude (نیاز به کلید API و اینترنت)
"""
from __future__ import annotations

import difflib
import html
import json
import os
import re
import urllib.error
import urllib.request
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).parent / "data"
_P = "\u0600-\u06FF\u200c"          # حروف عربی/فارسی + نیم‌فاصله
_B = f"(?<![{_P}]){{}}(?![{_P}])"   # مرز واژه برای متن فارسی


@lru_cache(maxsize=1)
def _rules() -> list[tuple[re.Pattern, str]]:
    path = DATA / "corrections.txt"
    rules = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=>" not in line:
                continue
            wrong, right = (x.strip() for x in line.split("=>", 1))
            if wrong and wrong != right:
                rules.append((re.compile(_B.format(re.escape(wrong))), right))
    # عبارت‌های طولانی‌تر اول اعمال شوند
    rules.sort(key=lambda r: -len(r[0].pattern))
    return rules


def reload_rules() -> None:
    _rules.cache_clear()


_PUNCT = [
    (re.compile(r"([؟!])\1{1,}"), r"\1"),                   # ؟؟؟ → ؟
    (re.compile(r"[ \t]+([،؛؟!.:,;?])"), r"\1"),          # فاصله قبل از نشانه
    (re.compile(r"([،؛؟!:])(?=[^\s\d\)\]»”\"'])"), r"\1 "),  # فاصله بعد از نشانه
    (re.compile(r"(?<=[\u0600-\u06FF]),"), "،"),            # ویرگول لاتین
    (re.compile(r"(?<=[\u0600-\u06FF]);"), "؛"),
    (re.compile(r"(?<=[\u0600-\u06FF])\?"), "؟"),
    (re.compile(r"\.{4,}"), "…"),
    (re.compile(r"[ \t]{2,}"), " "),
]
# ی/ک عربی، «می » و «نمی » جداشده، ها/تر/ترین/ام/ای جدا مانده
_AFFIX = [
    (re.compile(rf"(?<![{_P}])(ن?می) (?=[\u0600-\u06FF]{{2,}})"), "\\1\u200c"),
    (re.compile(rf"([\u0600-\u06FF]{{2,}}) (ها|های|هایی|ها‌ی)(?![{_P}])"), "\\1\u200c\\2"),
    (re.compile(rf"([\u0600-\u06FF]{{2,}}) (تر|ترین)(?![{_P}])"), "\\1\u200c\\2"),
]
_REPEAT = re.compile(rf"(?<![{_P}])([\u0600-\u06FF]{{1,12}})(?:\s+\1(?![{_P}])){{2,}}")  # «که که که که»


def rule_fix(text: str) -> str:
    t = text.replace("ي", "ی").replace("ك", "ک")
    for pat, rep in _rules():
        t = pat.sub(rep, t)
    for pat, rep in _AFFIX:
        t = pat.sub(rep, t)
    t = _REPEAT.sub(r"\1", t)   # فقط سه بار یا بیشتر پشت‌سرهم؛ تکرار دوبار ممکن است عمدی باشد
    for pat, rep in _PUNCT:
        t = pat.sub(rep, t)
    return "\n".join(line.strip() for line in t.split("\n")).strip()


# ------------------------------------------------------------------ Claude
SYSTEM = """تو ویراستار حرفه‌ای زبان فارسی هستی. متنی که به تو داده می‌شود خروجی خودکار تبدیل گفتار به متن است و ممکن است غلط املایی، نیم‌فاصلهٔ اشتباه، نشانه‌گذاری ناقص یا خطای دستوری داشته باشد.

وظیفه: فقط خطاها را اصلاح کن (املا، نیم‌فاصله، نشانه‌گذاری، ساختار دستوری آشکارا غلط، واژه‌ای که به‌روشنی اشتباه شنیده شده).
قواعد سخت:
- معنا، ترتیب جمله‌ها و محتوا را تغییر نده؛ چیزی اضافه یا حذف نکن؛ خلاصه یا بازنویسی نکن.
- {tone}
- ضرب‌المثل‌ها و اصطلاحات را به شکل درستشان نگه دار.
- نام افراد و واژه‌های تخصصی را اگر مطمئن نیستی دست نزن.
- ساختار پاراگراف‌ها و خط‌های خالی را حفظ کن.
- فقط متن اصلاح‌شده را برگردان؛ بدون توضیح، بدون مقدمه، بدون علامت‌گذاری مارک‌داون."""

TONES = {
    "keep": "لحن را همان‌طور که هست نگه دار: اگر گفتاری/محاوره‌ای است محاوره‌ای بماند (مثلاً «می‌خوام» را رسمی نکن).",
    "formal": "متن را به فارسی رسمی و نوشتاری تبدیل کن، بدون تغییر معنا.",
}
API_URL = "https://api.anthropic.com/v1/messages"
DEFAULT_MODEL = "claude-sonnet-5-5"


def _chunks(text: str, limit: int = 3500) -> list[str]:
    parts, cur = [], ""
    for para in text.split("\n"):
        if cur and len(cur) + len(para) + 1 > limit:
            parts.append(cur)
            cur = para
        else:
            cur = f"{cur}\n{para}" if cur else para
    if cur:
        parts.append(cur)
    return parts


def _request(system: str, user: str, key: str, model: str, max_tokens: int = 4096) -> str:
    body = json.dumps({
        "model": model,
        "max_tokens": max_tokens,
        "system": system,
        "messages": [{"role": "user", "content": user}],
    }).encode("utf-8")
    req = urllib.request.Request(API_URL, data=body, method="POST", headers={
        "content-type": "application/json",
        "x-api-key": key,
        "anthropic-version": "2023-06-01",
    })
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            data = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"خطای API ({e.code}): {detail}") from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"اتصال به اینترنت/API ممکن نشد: {e.reason}") from None
    return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text").strip()


def _call_claude(chunk: str, key: str, model: str, tone: str) -> str:
    return _request(SYSTEM.format(tone=TONES.get(tone, TONES["keep"])), chunk, key, model)


CAND_SYSTEM = """تو متخصص زبان فارسی هستی. ورودی فهرستی از کلمه‌های مشکوک در خروجی خودکار تبدیل گفتار به متن است (محاوره‌ای).
هر مورد: id، کلمهٔ مشکوک و جمله‌ای که در آن آمده. برای هر کدام حداکثر ۴ کلمه یا عبارت جایگزین معنادار بده که با توجه به جمله محتمل‌تر است (اشتباه شنیدن معمولاً یک یا دو حرف است؛ ممکن است دو کلمه به هم چسبیده باشند).
فقط یک JSON معتبر برگردان به شکل {"0": ["گزینه۱", "گزینه۲"], "1": [...]}؛ بدون توضیح و بدون مارک‌داون."""


def llm_candidates(items: list[dict], api_key: str | None = None, model: str | None = None) -> dict[int, list[str]]:
    """items: [{"word":..., "context":...}] → {اندیس: [گزینه‌ها]}"""
    key = (api_key or os.environ.get("ANTHROPIC_API_KEY", "")).strip()
    if not key:
        raise RuntimeError("کلید API وارد نشده است (ANTHROPIC_API_KEY).")
    model = (model or os.environ.get("CLAUDE_MODEL") or DEFAULT_MODEL).strip()
    payload = json.dumps([{"id": i, "word": it["word"], "context": it["context"]} for i, it in enumerate(items)],
                         ensure_ascii=False)
    raw = _request(CAND_SYSTEM, payload, key, model, 2048)
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        raise RuntimeError("پاسخ Claude قابل خواندن نبود (JSON نامعتبر).") from None
    out: dict[int, list[str]] = {}
    for k, v in data.items():
        try:
            out[int(k)] = [str(x).strip() for x in v if str(x).strip()][:4]
        except (ValueError, TypeError):
            continue
    return out


def llm_fix(text: str, api_key: str | None = None, model: str | None = None, tone: str = "keep") -> str:
    key = (api_key or os.environ.get("ANTHROPIC_API_KEY", "")).strip()
    if not key:
        raise RuntimeError("کلید API وارد نشده است (ANTHROPIC_API_KEY).")
    model = (model or os.environ.get("CLAUDE_MODEL") or DEFAULT_MODEL).strip()
    out = [_call_claude(c, key, model, tone) for c in _chunks(text)]
    return "\n".join(out).strip()


# ------------------------------------------------------------------ دیف
def diff_html(old: str, new: str) -> str:
    """تفاوت دو متن را کلمه‌به‌کلمه نشان می‌دهد: قرمز = حذف‌شده، سبز = اضافه‌شده."""
    a, b = re.findall(r"\S+|\s+", old), re.findall(r"\S+|\s+", new)
    out, changes = [], 0
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            out.append(html.escape("".join(a[i1:i2])).replace("\n", "<br>"))
            continue
        changes += 1
        if i2 > i1:
            out.append(f"<del style='background:#fecaca;text-decoration:line-through'>{html.escape(''.join(a[i1:i2]).strip())}</del> ")
        if j2 > j1:
            out.append(f"<ins style='background:#bbf7d0;text-decoration:none'>{html.escape(''.join(b[j1:j2]).strip())}</ins> ")
    body = "".join(out)
    head = f"<div style='margin-bottom:8px;opacity:.7'>{changes} تغییر</div>" if changes else \
           "<div style='opacity:.7'>تغییری لازم نبود ✔</div>"
    return f"<div dir='rtl' style='line-height:2.1;font-size:1.05rem'>{head}{body}</div>"


def fix_text(text: str, engine: str = "rules", api_key: str | None = None,
             tone: str = "keep") -> tuple[str, str]:
    """engine: 'rules' | 'claude'. خروجی: (متن اصلاح‌شده، پیام وضعیت)."""
    if not text.strip():
        return "", "متنی برای اصلاح وجود ندارد."
    fixed = rule_fix(text)
    note = "قواعد آفلاین اعمال شد."
    if engine == "claude":
        fixed = llm_fix(fixed, api_key, tone=tone)
        fixed = rule_fix(fixed)   # یک پاس نهایی برای نیم‌فاصله و نشانه‌گذاری
        note = "قواعد آفلاین + بازبینی Claude اعمال شد."
    return fixed, note
