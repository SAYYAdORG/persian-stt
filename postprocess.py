# -*- coding: utf-8 -*-
"""پس‌پردازش متن فارسی: نویسه‌ها، نیم‌فاصله، نشانه‌گذاری، لحن و ضرب‌المثل‌ها."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from rapidfuzz import fuzz, process

DATA_DIR = Path(__file__).parent / "data"
ZWNJ = "\u200c"

# ۳۲ حرف الفبای فارسی
PERSIAN_ALPHABET = list("ابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی")
assert len(PERSIAN_ALPHABET) == 32

# ---------------------------------------------------------------- نویسه‌ها
_CHAR_MAP = str.maketrans({
    "ي": "ی", "ى": "ی", "ئ": "ئ", "ك": "ک", "ة": "ه", "ۃ": "ه",
    "أ": "ا", "إ": "ا", "ٱ": "ا", "ہ": "ه", "ھ": "ه", "ە": "ه",
    **{ord("٠") + i: ord("۰") + i for i in range(10)},
    **{ord("۰") + i: ord("۰") + i for i in range(10)},
})
_LATIN_DIGITS = str.maketrans({ord("0") + i: ord("۰") + i for i in range(10)})
_HARAKAT = re.compile("[\u064B-\u065F\u0670\u0640]")
_FOREIGN = re.compile(
    "[\u0400-\u052F\u0590-\u05FF\u0900-\u0DFF\u0E00-\u0E7F\u3040-\u30FF\u3400-\u9FFF\uAC00-\uD7AF]"
)
_HALLUC = re.compile(
    r"^\s*((ترجمه\s+و\s+)?زیرنویس(\s+(شده\s+)?(از|توسط|به))?\s.*|.*amara\.org.*|.*subtitles?\s+by.*)$",
    re.IGNORECASE,
)

# ---------------------------------------------------------------- نیم‌فاصله
_MI = re.compile(r"(?<![\u0600-\u06FF])(ن?می)\s+(?=[\u0600-\u06FF])")
_SUFFIX = re.compile(r"(?<=[\u0600-\u06FF])\s+(ها|های|هایی|ترین|تر)(?![\u0600-\u06FF])")
_EH_AI = re.compile(r"(?<=[\u0647])\s+(ای)(?![\u0600-\u06FF])")   # «سرمه ای» → «سرمه‌ای»
# فعل‌های چسبیده: «نمیفهمن» → «نمی‌فهمن». اسم‌های رایجی که با «می» شروع می‌شوند استثنا هستند.
_MI_JOINED = re.compile(r"(?<![\u0600-\u06FF\u200c])(ن?می)([\u0600-\u06FF]{3,})(?![\u0600-\u06FF\u200c])")
_MI_NOUNS = {
    "میز", "میزان", "میدان", "میوه", "میل", "میلاد", "میخ", "میخانه", "میهن", "میهمان", "میراث",
    "میانه", "میان", "میانبر", "میانگین", "میکروفون", "میکس", "میلیون", "میلیارد", "میمون", "میگو",
    "میرزا", "میثاق", "میعاد", "میکروب", "میگرن", "میتینگ", "میکروسکوپ", "میناکاری", "میانبور",
    "میدانی", "میلی", "میلیمتر", "میلیگرم", "میکرو", "میهمانی", "میوه", "میز",
}
_MI_NOUN_SUFFIX = ("", "ها", "های", "ی", "م", "ت", "ش", "مون", "تون", "شون", "ای")

# ---------------------------------------------------------------- لحن (محاوره ↔ رسمی)
# کلید: شکل بدون نیم‌فاصله → (گفتاری، رسمی)
_COLLOQUIAL = {
    "میخوام": ("می‌خوام", "می‌خواهم"), "نمیخوام": ("نمی‌خوام", "نمی‌خواهم"),
    "میخوای": ("می‌خوای", "می‌خواهی"), "نمیخوای": ("نمی‌خوای", "نمی‌خواهی"),
    "میخواد": ("می‌خواد", "می‌خواهد"), "نمیخواد": ("نمی‌خواد", "نمی‌خواهد"),
    "میدونم": ("می‌دونم", "می‌دانم"), "نمیدونم": ("نمی‌دونم", "نمی‌دانم"),
    "میدونی": ("می‌دونی", "می‌دانی"), "نمیدونی": ("نمی‌دونی", "نمی‌دانی"),
    "میتونم": ("می‌تونم", "می‌توانم"), "نمیتونم": ("نمی‌تونم", "نمی‌توانم"),
    "میتونی": ("می‌تونی", "می‌توانی"), "نمیتونی": ("نمی‌تونی", "نمی‌توانی"),
    "میتونه": ("می‌تونه", "می‌تواند"), "نمیتونه": ("نمی‌تونه", "نمی‌تواند"),
    "میشه": ("می‌شه", "می‌شود"), "نمیشه": ("نمی‌شه", "نمی‌شود"),
    "میره": ("می‌ره", "می‌رود"), "نمیره": ("نمی‌ره", "نمی‌رود"),
    "میرم": ("می‌رم", "می‌روم"), "نمیرم": ("نمی‌رم", "نمی‌روم"),
    "میاد": ("می‌اد", "می‌آید"), "نمیاد": ("نمی‌اد", "نمی‌آید"),
    "میگه": ("می‌گه", "می‌گوید"), "نمیگه": ("نمی‌گه", "نمی‌گوید"),
    "میگم": ("می‌گم", "می‌گویم"), "میگن": ("می‌گن", "می‌گویند"),
    "میکنم": ("می‌کنم", "می‌کنم"), "میکنه": ("می‌کنه", "می‌کند"),
    "نمیکنم": ("نمی‌کنم", "نمی‌کنم"), "میکنی": ("می‌کنی", "می‌کنی"),
    "خونه": ("خونه", "خانه"), "اونجا": ("اونجا", "آنجا"),
    "اون": ("اون", "آن"), "اونا": ("اونا", "آنها"),
    "چیه": ("چیه", "چیست"), "هستش": ("هستش", "است"),
}
_WORD = re.compile(r"[\u0600-\u06FF\u200c]+")

# ---------------------------------------------------------------- نشانه‌گذاری
_PUNCT = "،؛؟!.:«»\"'()[]{}…,;?-–—"
_TOKEN = re.compile(r"[^\s" + re.escape(_PUNCT) + r"]+")
_Q_START = ("آیا", "چرا", "چطور", "چگونه", "کی ", "کجا", "چه کسی", "چه چیزی",
            "چه زمانی", "چه وقت", "چه کار", "چند", "کدام", "چقدر", "مگه")
_Q_END = ("مگه", "می‌شه", "میشه", "چیه", "کیه", "کجاست", "چطوره", "چنده", "درسته", "می‌شود")


@dataclass
class Entry:
    canon: str
    key: str
    nwords: int


def _key(s: str) -> str:
    s = s.replace(ZWNJ, "")
    s = "".join(" " if c in _PUNCT else c for c in s)
    return " ".join(s.split())


def _mi_joined(m: re.Match) -> str:
    word = m.group(1) + m.group(2)
    if m.group(1) == "می" and any(word == n + suf for n in _MI_NOUNS for suf in _MI_NOUN_SUFFIX):
        return word
    return m.group(1) + ZWNJ + m.group(2)


def fix_zwnj(t: str) -> str:
    t = _MI.sub(lambda m: m.group(1) + ZWNJ, t)
    t = _MI_JOINED.sub(_mi_joined, t)
    t = _EH_AI.sub(lambda m: ZWNJ + m.group(1), t)
    t = _SUFFIX.sub(lambda m: ZWNJ + m.group(1), t)
    return t


class PostProcessor:
    """mode: 'spoken' (گفتاری، همان‌گونه که گفته شده) یا 'formal' (رسمی/نوشتاری)."""

    def __init__(self, mode: str = "spoken", digits: str = "keep", data_dir: Path = DATA_DIR):
        self.mode = mode
        self.digits = digits
        self.proverbs = self._load(Path(data_dir) / "proverbs.txt", min_len=10)
        self.idioms = self._load(Path(data_dir) / "idioms.txt", min_len=6)

    # ------------------------------------------------------------ دیتابیس
    @staticmethod
    def _load(path: Path, min_len: int) -> list[Entry]:
        entries: list[Entry] = []
        if not path.exists():
            return entries
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            canon = fix_zwnj(line.translate(_CHAR_MAP)).rstrip(".،؛ ")
            key = _key(canon)
            n = len(key.split())
            if n >= 2 and len(key) >= min_len:
                entries.append(Entry(canon, key, n))
        return entries

    # ------------------------------------------------------------ پاک‌سازی
    def clean_segment(self, text: str) -> str:
        t = text.strip().translate(_CHAR_MAP)
        if self.digits == "fa":
            t = t.translate(_LATIN_DIGITS)
        t = _HARAKAT.sub("", t)
        t = _FOREIGN.sub("", t)
        if _HALLUC.match(t):
            return ""
        t = fix_zwnj(t)
        t = self._colloquial(t)
        return " ".join(t.split())

    def _colloquial(self, t: str) -> str:
        formal = self.mode == "formal"

        def rep(m: re.Match) -> str:
            w = m.group(0)
            hit = _COLLOQUIAL.get(w.replace(ZWNJ, ""))
            if not hit:
                return w
            return hit[1] if formal else hit[0]

        return _WORD.sub(rep, t)

    # ------------------------------------------------------------ نشانه‌گذاری
    @staticmethod
    def fix_punct(t: str) -> str:
        t = t.replace(",", "،").replace("?", "؟").replace(";", "؛")
        t = re.sub(r"\s+([،؛؟!.:])", r"\1", t)
        t = re.sub(r"([،؛؟!])(?=[^\s\d»)\"])", r"\1 ", t)
        t = re.sub(r"\.(?=[\u0600-\u06FF])", ". ", t)
        t = re.sub(r"\.{4,}", "...", t)
        return re.sub(r"[ \t]{2,}", " ", t).strip()

    @staticmethod
    def _is_question(t: str) -> bool:
        body = t[:-1] if t and t[-1] in ".؟!" else t
        cut = max(body.rfind("."), body.rfind("؟"), body.rfind("!"))
        last = body[cut + 1:].strip().lstrip("،؛ ")
        return last.startswith(_Q_START) or last.endswith(_Q_END)

    def ensure_end(self, text: str) -> str:
        t = text.rstrip()
        if not t:
            return t
        if t[-1] in ".؟!؛…»)\"":
            return t
        t = t.rstrip("،:,؛ ")
        return t + ("؟" if self._is_question(t) else ".")

    # ------------------------------------------------------------ ضرب‌المثل و اصطلاح
    def _apply(self, text: str, entries: list[Entry], threshold: int) -> str:
        toks = list(_TOKEN.finditer(text))
        if len(toks) < 2 or not entries:
            return text
        keys = [m.group().replace(ZWNJ, "") for m in toks]
        found: list[tuple[int, tuple[int, int], Entry | None]] = []
        for e in entries:
            cands, spans = [], []
            for size in {e.nwords - 1, e.nwords, e.nwords + 1}:
                if size < 2 or size > len(keys):
                    continue
                for i in range(len(keys) - size + 1):
                    cands.append(" ".join(keys[i:i + size]))
                    spans.append((i, i + size))
            if not cands:
                continue
            for _, score, idx in process.extract(
                e.key, cands, scorer=fuzz.ratio, score_cutoff=threshold, limit=3
            ):
                found.append((int(score), spans[idx], e if score < 100 else None))
        found.sort(key=lambda x: -x[0])
        used: set[int] = set()
        chosen: list[tuple[tuple[int, int], Entry]] = []
        for score, (i, j), e in found:
            rng = set(range(i, j))
            if rng & used:
                continue
            used |= rng
            if e is not None:
                chosen.append(((i, j), e))
        for (i, j), e in sorted(chosen, key=lambda x: -x[0][0]):
            text = text[: toks[i].start()] + e.canon + text[toks[j - 1].end():]
        return text

    def correct_lexicon(self, text: str) -> str:
        text = self._apply(text, self.proverbs, 86)   # ضرب‌المثل‌ها (کل عبارت)
        text = self._apply(text, self.idioms, 90)     # اصطلاحات (بخش ثابت، بدون فعل)
        return text

    def finalize(self, text: str) -> str:
        t = self.fix_punct(text)
        t = self.correct_lexicon(t)
        t = self.fix_punct(t)
        return self.ensure_end(t)
