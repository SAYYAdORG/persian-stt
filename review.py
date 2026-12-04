# -*- coding: utf-8 -*-
"""بازبینی کلمات مشکوک: اطمینان هر کلمه از Whisper + واژگان + پیشنهاد گزینه + نشانه‌گذاری از روی مکث.

داده‌ی ورودی: فهرست «کلمات خام» به شکل (کلمه، شروع، پایان، احتمال) که Whisper می‌دهد و متن نهایی.
"""
from __future__ import annotations

import difflib
import html
import re
from pathlib import Path

DATA = Path(__file__).parent / "data"

_DIAC = re.compile("[\u064B-\u065F\u0670\u0640\u200c\u200d\u200e\u200f]")
_EDGE = re.compile(r"^[^\w\u064B-\u065F]+|[^\w\u064B-\u065F]+$")
_LET = "\u0621-\u063A\u0641-\u064A\u067E\u0686\u0698\u06A9\u06AF\u06CC\u06C0\u200c"  # فقط حروف (بدون نشانه‌گذاری عربی)
_FA = re.compile(f"[{_LET}]")
_END_PUNCT = "،؛؟!.:…,;?"
# بعد از این واژه‌ها هرگز ویرگول/نقطه نمی‌گذاریم (حرف اضافه و ربط)
_NO_PUNCT_AFTER = {"و", "که", "تا", "یا", "اما", "ولی", "با", "از", "به", "در", "را", "این", "آن", "اون",
                   "یه", "یک", "هم", "اگه", "اگر", "چون", "پس", "برای", "مثل", "مثلا", "بعد", "هی", "یعنی"}


def core(tok: str) -> str:
    """شکل مقایسه‌ای: بدون نشانه، اعراب و نیم‌فاصله؛ ی/ک فارسی."""
    t = _EDGE.sub("", tok)
    return _DIAC.sub("", t).replace("ي", "ی").replace("ك", "ک")


def _tokens(text: str) -> list[tuple[int, int, str]]:
    return [(m.start(), m.end(), m.group()) for m in re.finditer(r"\S+", text)]


def _ts(sec: float) -> str:
    m, s = divmod(int(sec), 60)
    return f"{m:02d}:{s:02d}"


# ------------------------------------------------------------------ هم‌ترازی متن نهایی با کلمات خام
def align(tokens: list[str], words: list[tuple]) -> dict[int, tuple[float, float, float]]:
    """نگاشت اندیس توکن متن → (شروع، پایان، احتمال). توکنی که معادل خام ندارد در نگاشت نیست."""
    a = [core(t) for t in tokens]
    b = [core(w[0]) for w in words]
    mapping: dict[int, tuple[float, float, float]] = {}
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1):
            for k in range(i2 - i1):
                w = words[j1 + k]
                mapping[i1 + k] = (w[1], w[2], w[3])
        elif tag == "replace":  # تعداد کلمه فرق دارد (ادغام/تفکیک): بازه و کمترین احتمال را بده
            ws = words[j1:j2]
            span = (min(w[1] for w in ws), max(w[2] for w in ws), min(w[3] for w in ws))
            for k in range(i1, i2):
                mapping[k] = span
    return mapping


# ------------------------------------------------------------------ نشانه‌گذاری از روی مکث
def add_pause_punct(text: str, words: list[tuple], comma_gap: float = 0.6, period_gap: float = 1.3) -> str:
    """بین دو کلمه‌ای که مکث دارند ویرگول یا نقطه می‌گذارد (اگر خودش نشانه نداشته باشد)."""
    toks = _tokens(text)
    if not toks or not words:
        return text
    mp = align([t[2] for t in toks], words)
    out, last = [], 0
    for i, (s, e, tok) in enumerate(toks):
        piece = tok
        if i + 1 < len(toks) and i in mp and (i + 1) in mp:
            between = text[e:toks[i + 1][0]]
            gap = mp[i + 1][0] - mp[i][1]
            if ("\n" not in between and tok[-1] not in _END_PUNCT and gap >= comma_gap
                    and core(tok) not in _NO_PUNCT_AFTER):
                piece = tok + ("." if gap >= period_gap else "،")
        out.append(text[last:s])
        out.append(piece)
        last = e
    out.append(text[last:])
    return "".join(out)


def _lev1(a: str, b: str) -> bool:
    """آیا فاصلهٔ ویرایش دو رشته حداکثر ۱ است؟"""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    s_, l_ = (a, b) if len(a) < len(b) else (b, a)
    return any(l_[:i] + l_[i + 1:] == s_ for i in range(len(l_)))


# ------------------------------------------------------------------ واژگان و پیشنهاد
class Vocab:
    """واژگان برای شناسایی واژه ناشناخته و پیشنهاد گزینه.

    منابع: data/words.txt (اختیاری، یک واژه در هر خط؛ فرهنگ لغت اصلی)،
    ضرب‌المثل‌ها، اصطلاحات، سمت درست corrections.txt و واژه‌های ویژهٔ کاربر.
    """

    def __init__(self, glossary: str = "", data_dir: Path = DATA):
        self.dict: set[str] = set()
        wp = data_dir / "words.txt"
        if wp.exists():
            for line in wp.read_text(encoding="utf-8").splitlines():
                w = core(line.strip())
                if w:
                    self.dict.add(w)
        self.has_dict = bool(self.dict)
        extra: set[str] = set()
        for name in ("proverbs.txt", "idioms.txt"):
            p = data_dir / name
            if p.exists():
                for line in p.read_text(encoding="utf-8").splitlines():
                    if not line.startswith("#"):
                        extra.update(re.findall(f"[{_LET}\u064B-\u065F]+", line))
        cp = data_dir / "corrections.txt"
        if cp.exists():
            for line in cp.read_text(encoding="utf-8").splitlines():
                if "=>" in line and not line.startswith("#"):
                    extra.update(re.findall(f"[{_LET}\u064B-\u065F]+", line.split("=>", 1)[1]))
        self.glossary = {w for w in re.findall(f"[{_LET}\u064B-\u065F]+", glossary or "")}
        extra |= self.glossary
        self.extra = {core(w) for w in extra if len(core(w)) > 1}
        self.display = {}  # شکل نمایشی (با نیم‌فاصله) برای واژه‌های غیر فرهنگ لغت
        for w in extra:
            self.display.setdefault(core(w), w)
        pool = sorted(self.dict | self.extra)
        self._pool = pool

    def known(self, c: str) -> bool:
        return c in self.dict or c in self.extra

    def _show(self, c: str) -> str:
        return self.display.get(c, c)

    def suggest(self, word: str, n: int = 4) -> list[str]:
        c = core(word)
        if not c:
            return []
        out: list[str] = []
        if self.dict and len(c) >= 4:            # «ستا» → «سه تا»
            for k in range(2, len(c) - 1):
                a, b = c[:k], c[k:]
                if a in self.dict and b in self.dict:
                    out.append(f"{a} {b}")
                    if len(out) >= 2:
                        break
        pool = [w for w in self._pool if abs(len(w) - len(c)) <= 3]
        if len(c) <= 3:                           # کلمهٔ کوتاه: «ثه» → «سه» (یک حرف تفاوت)
            short = [w for w in pool if len(w) in (len(c) - 1, len(c), len(c) + 1) and _lev1(c, w)]
            out += [self._show(x) for x in short[:3] if x != c]
        try:
            from rapidfuzz import fuzz, process
            res = process.extract(c, pool, scorer=fuzz.ratio, limit=8, score_cutoff=70)
            cands = [r[0] for r in res]
        except Exception:
            cands = difflib.get_close_matches(c, pool, n=8, cutoff=0.7)
        out += [self._show(x) for x in cands if x != c]
        seen, uniq = set(), []
        for x in out:
            if x not in seen:
                seen.add(x)
                uniq.append(x)
        return uniq[:n]


# ------------------------------------------------------------------ بازبینی
def build_review(text: str, words: list[tuple], vocab: Vocab | None = None, threshold: float = 0.5,
                 skip_starts: set | None = None) -> list[dict]:
    """فهرست کلمات مشکوک. هر مورد: word, occ, start, end, prob, kind, context, cands, span."""
    toks = _tokens(text)
    mp = align([t[2] for t in toks], words) if words else {}
    skip = skip_starts or set()
    counts: dict[str, int] = {}
    flagged: list[dict] = []
    for i, (s, e, tok) in enumerate(toks):
        w = _EDGE.sub("", tok)
        if not w:
            continue
        occ = counts.get(w, 0)
        counts[w] = occ + 1
        c = core(tok)
        if len(c) < 2 or not _FA.search(c) or c.isdigit():
            continue
        m = mp.get(i)
        low = m is not None and m[2] < threshold
        unknown = bool(vocab and vocab.has_dict and not vocab.known(c))
        if not (low or unknown):
            continue
        if m is not None and round(m[0], 2) in skip:
            continue
        ctx = " ".join(t[2] for t in toks[max(0, i - 3): i + 3])
        off = tok.find(w)
        flagged.append({
            "word": w, "occ": occ, "span": (s + off, s + off + len(w)),
            "start": m[0] if m else None, "end": m[1] if m else None,
            "prob": m[2] if m else None,
            "kind": "unknown" if unknown else "low",
            "context": ctx,
            "cands": vocab.suggest(w) if vocab else [],
        })
    return flagged


def replace_nth(text: str, word: str, occ: int, new: str) -> str:
    """جایگزینی n‌امین رخداد کلمه (به‌صورت کلمه کامل)."""
    pat = re.compile(rf"(?<![{_LET}\u064B-\u065F]){re.escape(word)}(?![{_LET}\u064B-\u065F])")
    ms = list(pat.finditer(text))
    m = ms[occ] if occ < len(ms) else (ms[0] if ms else None)
    if not m:
        return text
    return text[:m.start()] + new + text[m.end():]


def highlight_html(text: str, flagged: list[dict]) -> str:
    spans = sorted(flagged, key=lambda f: f["span"][0])
    out, last = [], 0
    for f in spans:
        s, e = f["span"]
        if s < last:
            continue
        out.append(html.escape(text[last:s]))
        color = "#fecaca" if f["kind"] == "unknown" else "#fde68a"
        tip = "ناشناخته در واژگان" if f["kind"] == "unknown" else f"اطمینان {f['prob']:.0%}"
        out.append(f"<mark title='{tip}' style='background:{color};padding:0 3px;border-radius:4px'>"
                   f"{html.escape(text[s:e])}</mark>")
        last = e
    out.append(html.escape(text[last:]))
    body = "".join(out).replace("\n", "<br>")
    legend = ("<div style='opacity:.7;margin-bottom:6px'>🟨 اطمینان پایین &nbsp; 🟥 ناشناخته در واژگان "
              f"&nbsp;—&nbsp; {len(flagged)} کلمه مشکوک</div>")
    return f"<div dir='rtl' style='line-height:2.2;font-size:1.05rem'>{legend}{body}</div>"


def table_rows(flagged: list[dict]) -> list[list]:
    rows = []
    for i, f in enumerate(flagged, 1):
        rows.append([
            i, _ts(f["start"]) if f["start"] is not None else "—", f["word"],
            f"{f['prob']:.0%}" if f["prob"] is not None else "—",
            "ناشناخته" if f["kind"] == "unknown" else "اطمینان پایین",
            "، ".join(f["cands"]),
        ])
    return rows


PROMPT = """تو ویراستار حرفه‌ای زبان فارسی هستی. متن زیر خروجی خودکار تبدیل گفتار به متن است و غلط دارد.
کلمه‌هایی که بین ⟪ ⟫ آمده‌اند را سیستم مشکوک تشخیص داده (احتمالاً اشتباه شنیده شده‌اند؛ مثلاً یک حرف عوض شده، دو کلمه چسبیده یا یک کلمهٔ هم‌صدا جایش آمده). کلمه‌های بدون علامت هم ممکن است غلط باشند.

قواعد:
- با توجه به معنای جمله، نزدیک‌ترین کلمهٔ معنادار را جایگزین کن.
- لحن را حفظ کن: متن محاوره‌ای است و محاوره‌ای بماند.
- معنا و ترتیب را عوض نکن، چیزی اضافه یا خلاصه نکن.
- جای نقطه و ویرگول را درست کن و جمله‌های بلند را بشکن.
- جایی که کلمه‌ای به‌نظر جا افتاده، خودت حدس نزن؛ در همان‌جا بنویس «[؟]».
{glossary}
خروجی:
۱) متن کامل اصلاح‌شده (بدون علامت ⟪ ⟫).
۲) فهرست تغییرها به شکل «کلمهٔ قبلی ← کلمهٔ جدید».

متن:
{text}
"""


def ai_prompt(text: str, flagged: list[dict], glossary: str = "") -> str:
    marked, last = [], 0
    for f in sorted(flagged, key=lambda f: f["span"][0]):
        s, e = f["span"]
        if s < last:
            continue
        marked.append(text[last:s] + "⟪" + text[s:e] + "⟫")
        last = e
    marked.append(text[last:])
    g = f"\nواژه‌ها و نام‌های ویژه که املای درستشان این است: {glossary.strip()}\n" if glossary.strip() else ""
    return PROMPT.format(glossary=g, text="".join(marked).strip())
