# -*- coding: utf-8 -*-
"""تبدیل فایل صوتی (هر فرمتی) به متن فارسی با faster-whisper + پس‌پردازش فارسی."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from asr.confidence import Thresholds, flag_segment, segment_confidence
from asr.ensemble import Alternative, choose
from asr.models import ensure_github_model, is_github_model
from asr.profiles import load_profile
from postprocess import PostProcessor

# مدل‌های Whisper عمومی‌اند و به توکن نیاز ندارند. اگر توکن قدیمی/منقضی Hugging Face
# روی سیستم باشد (خطای 401)، نباید به‌طور خودکار فرستاده شود.
# اگر خودتان توکن لازم دارید، HF_TOKEN را صریحاً تنظیم کنید.
if not os.environ.get("HF_TOKEN"):
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"

OUTPUT_DIR = Path(__file__).parent / "outputs"

# راهنمای سبک نگارش برای مدل (نشانه‌گذاری درست و خط فارسی)
BASE_PROMPT = "متنی فارسی با نشانه‌گذاری درست، شامل ویرگول، نقطه و علامت پرسش؟"

ProgressCb = Optional[Callable[[float, str], None]]

HOTWORDS_FILE = Path(__file__).parent / "data" / "hotwords.txt"


def load_hotwords(extra: str = "", path: Path = HOTWORDS_FILE) -> str:
    """واژه‌های ویژه (نام‌ها، برندها، اصطلاح‌های کار شما) از data/hotwords.txt + آنچه کاربر وارد کرده.
    هر خط یک واژه؛ خط‌های # نادیده گرفته می‌شوند. خروجی با «،» جدا شده است.
    توجه: در faster-whisper این‌ها فقط به prompt اولیه اضافه می‌شوند (سوگیری نرم، نه اجبار)."""
    words: list[str] = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                words.append(line)
    for w in (extra or "").replace("\n", "،").replace(",", "،").split("،"):
        w = w.strip()
        if w:
            words.append(w)
    seen, uniq = set(), []
    for w in words:
        if w not in seen:
            seen.add(w)
            uniq.append(w)
    return "، ".join(uniq)


# ------------------------------------------------------------------ ffmpeg
def _ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as e:  # pragma: no cover
        raise RuntimeError(
            "ffmpeg پیدا نشد. آن را نصب کنید (یا `pip install imageio-ffmpeg`)."
        ) from e


def to_wav(src: str | Path, enhance: bool = True) -> str:
    """هر فرمت صوتی/تصویری را به WAV تک‌کاناله ۱۶kHz تبدیل می‌کند."""
    fd, out = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    cmd = [_ffmpeg(), "-nostdin", "-y", "-v", "error", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000"]
    if enhance:
        cmd += ["-af", "highpass=f=80,dynaudnorm=f=150:g=21:p=0.95:m=15:s=5"]  # انتهای جمله‌های کم‌صدا را بلند می‌کند
    cmd += ["-c:a", "pcm_s16le", out]
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        os.remove(out)
        raise RuntimeError(f"خواندن فایل ممکن نشد: {r.stderr.strip()[:300]}")
    return out


def make_clip(src: str, start: float, end: float, pad: float = 1.5) -> str:
    """تکه‌ای از صدا (با کمی حاشیه) برای گوش دادن به کلمهٔ مشکوک؛ مسیر فایل WAV موقت را برمی‌گرداند."""
    fd, out = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    ss = max(0.0, start - pad)
    cmd = [_ffmpeg(), "-nostdin", "-y", "-v", "error", "-ss", f"{ss:.2f}", "-t", f"{(end - ss) + pad:.2f}",
           "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", out]
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        os.remove(out)
        raise RuntimeError(f"ساخت تکهٔ صوتی ممکن نشد: {r.stderr.strip()[:200]}")
    return out


def _load_wav(path: str):
    """WAV ۱۶kHz تک‌کاناله را مستقیم به آرایهٔ float32 می‌خواند (بدون نیاز به PyAV)."""
    import wave
    import numpy as np
    with wave.open(path, "rb") as w:
        raw = w.readframes(w.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


# ------------------------------------------------------------------ مدل
_MODELS: dict = {}


def _pick_device(device: str, compute: str) -> tuple[str, str]:
    try:
        import ctranslate2
        has_cuda = ctranslate2.get_cuda_device_count() > 0
    except Exception:
        has_cuda = False
    if device == "auto":
        device = "cuda" if has_cuda else "cpu"
    if compute == "auto":
        compute = "float16" if device == "cuda" else "int8"
    return device, compute


_REPOS = {
    "large-v3": "Systran/faster-whisper-large-v3",
    "large-v2": "Systran/faster-whisper-large-v2",
    "medium": "Systran/faster-whisper-medium",
    "small": "Systran/faster-whisper-small",
    "large-v3-turbo": "mobiuslabsgmbh/faster-whisper-large-v3-turbo",
}


<<<<<<< Updated upstream
LOCAL_MODELS_DIR = Path(__file__).parent / "models"
# مدل‌های فارسی تنظیم‌شده: پوشهٔ CTranslate2 را در models/<نام> بگذارید (tools/convert_model.py)
LOCAL_ALIASES = {"fa-large-v1": "whisper-large-fa-v1-ct2", "fa-lora": "fa-lora-ct2"}


def available_models() -> list[str]:
    """همهٔ مدل‌ها؛ مدل‌های محلی همیشه نشان داده می‌شوند (اگر پوشه نباشد هنگام اجرا راهنما می‌آید)."""
    return list(_REPOS) + list(LOCAL_ALIASES)


=======
>>>>>>> Stashed changes
def _resolve_model(name: str) -> str:
    """دانلود مدل بدون هیچ توکنی (token=False) تا توکن منقضی روی سیستم خطای 401 ندهد."""
    if os.path.isdir(name):
        return name
<<<<<<< Updated upstream
    if name in LOCAL_ALIASES:
        d = LOCAL_MODELS_DIR / LOCAL_ALIASES[name]
        if d.is_dir():
            return str(d)
        raise RuntimeError(f"مدل «{name}» نصب نیست. ابتدا اجرا کنید:  python tools/convert_model.py vhdm/whisper-large-fa-v1 models/{LOCAL_ALIASES[name]}  (راهنما: models/README.md)")
=======
    if is_github_model(name):  # مدل فارسی آماده (fa-v1) از آینهٔ GitHub
        return ensure_github_model(name)
>>>>>>> Stashed changes
    repo = _REPOS.get(name, name)
    if "/" not in repo:
        return name
    try:
        from huggingface_hub import snapshot_download
        return snapshot_download(repo, token=False)
    except Exception as e:  # اگر مشکل از چیز دیگری بود، روش پیش‌فرض را امتحان می‌کنیم
        print(f"[هشدار] دانلود بدون توکن ناموفق بود: {e}")
        return name


def get_model(name: str, device: str = "auto", compute: str = "auto"):
    device, compute = _pick_device(device, compute)
    key = (name, device, compute)
    if key not in _MODELS:
        from faster_whisper import WhisperModel
        name = _resolve_model(name)
        try:
            _MODELS[key] = WhisperModel(name, device=device, compute_type=compute)
        except Exception:
            if device == "cpu":
                raise
            _MODELS[key] = WhisperModel(name, device="cpu", compute_type="int8")
    return _MODELS[key]


# ------------------------------------------------------------------ نتیجه
def _ts(sec: float, srt: bool = False) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}" if srt else f"{h:02d}:{m:02d}:{s:02d}"


@dataclass
class Segment:
    start: float
    end: float
    text: str   # نهایی (با نشانه‌گذاری و اصلاح ضرب‌المثل)
    clean: str  # پاک‌سازی‌شده، بدون نقطهٔ پایانی اجباری
    words: list = field(default_factory=list)  # (کلمه، شروع، پایان، احتمال) از Whisper
    confidence: float = 0.0   # exp(avg_logprob) سطح قطعه؛ احتمال واقعی نیست
    flags: list = field(default_factory=list)         # علت‌های مشکوک بودن (asr/confidence.py)
    alternatives: list = field(default_factory=list)  # خروجی‌های بازبینی انتخابی (asr/ensemble.Alternative)
    recheck: str = ""         # kept | replaced | agree | disputed
    raw: str = ""             # خروجی خام ASR پیش از هر پاک‌سازی/اصلاح


@dataclass
class Result:
    text: str
    segments: list[Segment] = field(default_factory=list)
    duration: float = 0.0
    elapsed: float = 0.0
    source: str = ""   # مسیر فایل اصلی (برای پخش تکه‌های مشکوک)

    def all_words(self) -> list:
        return [w for s in self.segments for w in s.words]

    def timestamped(self) -> str:
        return "\n".join(f"[{_ts(s.start)}] {s.text}" for s in self.segments)

    def srt(self) -> str:
        return "\n".join(
            f"{i}\n{_ts(s.start, True)} --> {_ts(s.end, True)}\n{s.text}\n"
            for i, s in enumerate(self.segments, 1)
        )

    def render(self, timestamps: bool = False) -> str:
        return self.timestamped() if timestamps else self.text


# ------------------------------------------------------------------ رونویس‌کننده
class Transcriber:
    def __init__(
        self,
        model: str = "large-v3",
        device: str = "auto",
        compute: str = "auto",
        mode: str = "spoken",
        digits: str = "keep",
        enhance: bool = True,
        beam_size: int = 5,
        use_prompt: bool = True,
        repetition_penalty: float = 1.05,
        condition_on_previous_text: bool = False,
        profile: str = "fast",
        raw_dir: str | Path | None = None,
    ):
        self.cfg = load_profile(profile)
        self.profile = profile
        self.raw_dir = Path(raw_dir) if raw_dir else None  # اگر داده شود، خروجی خام ASR هم ذخیره می‌شود
        self.thresholds = Thresholds(**{k: v for k, v in (self.cfg.get("thresholds") or {}).items()
                                        if k in Thresholds.__dataclass_fields__})
        self.model_name, self.device, self.compute = model, device, compute
        self.enhance, self.beam_size, self.use_prompt = enhance, beam_size, use_prompt
        self.repetition_penalty = repetition_penalty
        self.condition_on_previous_text = condition_on_previous_text
        self.pp = PostProcessor(mode=mode, digits=digits)

    def transcribe(self, path: str | Path, progress: ProgressCb = None, hotwords: str = "") -> Result:
        t0 = time.time()
        if progress:
            progress(0.0, "آماده‌سازی فایل صوتی…")
        wav = to_wav(path, self.enhance)
        try:
            if progress:
                progress(0.02, "بارگذاری مدل (بار اول زمان‌بر است)…")
            model = get_model(self.model_name, self.device, self.compute)
            kwargs = dict(
                language="fa",
                task="transcribe",
                beam_size=self.beam_size,
                best_of=5,
                patience=1.2,
                temperature=[0.0, 0.2, 0.4],
                vad_filter=True,
                vad_parameters=dict(threshold=0.3, min_silence_duration_ms=700, speech_pad_ms=500, min_speech_duration_ms=100),
                condition_on_previous_text=self.condition_on_previous_text,   # پیش‌فرض False: جلوگیری از تکرار و توهم مدل
                initial_prompt=BASE_PROMPT if self.use_prompt else None,
                word_timestamps=True,   # احتمال و زمان هر کلمه برای بازبینی کلمات مشکوک
                compression_ratio_threshold=2.4,
                log_prob_threshold=-1.0,
                no_speech_threshold=0.5,
                repetition_penalty=self.repetition_penalty,
            )
            hotwords = load_hotwords(hotwords)
            if hotwords:
                kwargs["hotwords"] = hotwords
            audio = _load_wav(wav)
            import numpy as np
            audio = np.concatenate([audio, np.zeros(16000, dtype=np.float32)])  # ۱ ثانیه سکوت انتهایی تا آخر جمله بریده نشود
            seg_iter, info = model.transcribe(audio, **kwargs)
            duration = float(info.duration or 0.0)

            segs: list[Segment] = []
            for s in seg_iter:
                if progress and duration:
                    progress(0.05 + 0.9 * min(s.end / duration, 1.0), "در حال تبدیل گفتار به متن…")
                if s.no_speech_prob > 0.7 and s.avg_logprob < -1.0:
                    continue
                clean = self.pp.clean_segment(s.text)
                if not clean:
                    continue
                if len(segs) >= 2 and segs[-1].clean == clean and segs[-2].clean == clean:
                    continue  # حلقهٔ تکرار
                words = [(w.word.strip(), float(w.start), float(w.end), float(w.probability))
                         for w in (s.words or []) if w.word.strip()]
                conf = segment_confidence(s.avg_logprob)
                flags = flag_segment(s.avg_logprob, words, s.no_speech_prob, s.compression_ratio, 0.0, self.thresholds)
                segs.append(Segment(s.start, s.end, self.pp.finalize(clean), clean, words, conf, flags, raw=s.text.strip()))
            if self.cfg.get("recheck") and segs:
                if progress:
                    progress(0.96, "بازبینی قطعه‌های مشکوک…")
                self._recheck(segs, audio)
        finally:
            if os.path.exists(wav):
                os.remove(wav)

        text = "\n\n".join(self.pp.finalize(" ".join(p)) for p in _paragraphs(segs))
        if self.raw_dir:  # خروجی خام ASR همیشه قابل مقایسه با متن اصلاح‌شده بماند
            self.raw_dir.mkdir(parents=True, exist_ok=True)
            (self.raw_dir / (Path(path).stem + ".raw.txt")).write_text(
                "\n".join(s.raw for s in segs) + "\n", encoding="utf-8-sig")
        if progress:
            progress(1.0, "تمام شد")
        return Result(text=text, segments=segs, duration=duration, elapsed=time.time() - t0, source=str(path))

    def _recheck(self, segs: list, audio) -> None:
        """فقط قطعه‌های مشکوک را با مدل/تنظیم دیگر دوباره می‌خواند (بازبینی انتخابی)."""
        cfg = self.cfg
        flagged = sorted((s for s in segs if s.flags), key=lambda s: s.confidence)[: int(cfg["recheck_max_segments"])]
        if not flagged:
            return
        alt_name = cfg.get("recheck_model") or self.model_name
        model = get_model(alt_name, self.device, self.compute)
        for s in flagged:
            a, b = max(0, int((s.start - 0.3) * 16000)), min(len(audio), int((s.end + 0.3) * 16000))
            clip = audio[a:b]
            if len(clip) < 1600:
                continue
            gen, _ = model.transcribe(
                clip, language="fa", task="transcribe", beam_size=int(cfg["recheck_beam_size"]),
                temperature=[0.0], vad_filter=False, condition_on_previous_text=False,
                initial_prompt=None, word_timestamps=True, repetition_penalty=self.repetition_penalty)
            parts = list(gen)
            text = self.pp.clean_segment(" ".join(p.text for p in parts))
            if not text:
                continue
            conf = (sum(segment_confidence(p.avg_logprob) for p in parts) / len(parts))
            off = a / 16000
            words = [(w.word.strip(), float(w.start) + off, float(w.end) + off, float(w.probability))
                     for p in parts for w in (p.words or []) if w.word.strip()]
            alt = Alternative(text, conf, f"{alt_name}/beam{cfg['recheck_beam_size']}", words)
            s.alternatives.append(alt)
            new, status = choose(s.clean, s.confidence, [alt], bool(cfg.get("replace")))
            s.recheck = status
            if status == "replaced":
                s.clean, s.text, s.words, s.confidence = new, self.pp.finalize(new), words or s.words, conf


def _paragraphs(segs: list[Segment], gap: float = 2.0, max_chars: int = 450) -> list[list[str]]:
    paras: list[list[str]] = []
    cur: list[str] = []
    last_end = 0.0
    for s in segs:
        if cur and (s.start - last_end > gap or sum(len(x) for x in cur) > max_chars):
            paras.append(cur)
            cur = []
        cur.append(s.clean)
        last_end = s.end
    if cur:
        paras.append(cur)
    return paras


# ------------------------------------------------------------------ خروجی
def write_outputs(
    result: Result,
    stem: str,
    out_dir: str | Path = OUTPUT_DIR,
    timestamps: bool = False,
    srt: bool = False,
) -> list[str]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    files = []
    txt = out_dir / f"{stem}.txt"
    txt.write_text(result.render(timestamps) + "\n", encoding="utf-8-sig")
    files.append(str(txt))
    if srt:
        p = out_dir / f"{stem}.srt"
        p.write_text(result.srt(), encoding="utf-8-sig")
        files.append(str(p))
    return files
