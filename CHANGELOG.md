# تاریخچهٔ تغییرات

قالب بر اساس [Keep a Changelog](https://keepachangelog.com/) و نسخه‌گذاری [SemVer](https://semver.org/) است:
`MAJOR.MINOR.PATCH` — ویژگی جدید = MINOR، رفع اشکال = PATCH، تغییر ناسازگار = MAJOR.

### رفع اشکال
- پین `fastapi>=0.115,<0.142` در `requirements.txt` (خطای `get_logger()` با FastAPI 0.142+ و شکست راه‌اندازی Gradio).

### افزوده‌شده
- `tools/convert_fa_model.py`: تبدیل مدل فارسی به CTranslate2 حتی بدون `tokenizer.json` (از مدل پایه گرفته می‌شود).
- `requirements-convert.txt`: وابستگی‌های فقط-تبدیل (`torch`, `transformers`).

## [1.3.0] - 2026-12-04

<<<<<<< Updated upstream
## [1.2.0] - 2026-12-04


=======
## [1.3.0] - Accuracy Engine
>>>>>>> Stashed changes

### افزوده‌شده
- **پروفایل‌های پردازش** (`configs/fast|balanced|accuracy.yaml`، گزینهٔ `--profile` در CLI و انتخاب در رابط). Accuracy پیش‌فرض رابط است.
- **بازبینی انتخابی** (`asr/ensemble.py`): فقط قطعه‌های مشکوک با beam بزرگ‌تر یا مدل دوم دوباره خوانده می‌شوند. به‌طور پیش‌فرض جایگزین‌ها فقط ثبت می‌شوند (`replace: false`)؛ تا وقتی benchmark سودمندی را نشان نداده، متن خودکار عوض نمی‌شود.
- **اطمینان سطح قطعه** (`asr/confidence.py`): `exp(avg_logprob)` + نسبت کلمه‌های کم‌اطمینان + تکرار/عدم گفتار؛ هر قطعه `flags` دارد. این احتمال واقعی درستی نیست.
- **خروجی خام ASR** با `--save-raw` در `outputs/raw` ذخیره می‌شود.
- **مدل فارسی آماده `fa-v1`** (آینهٔ GitHub `devie-dev/persian-stt-models`، نسخهٔ CTranslate2 int8 از `vhdm/whisper-large-fa-v1`، ~۶۵۴MB): در رابط/CLI با نام `fa-v1` انتخاب می‌شود و بار اول دانلود می‌شود. ⚠️ مجوز MIT طبق README مخزن؛ منشأ داده و دقت روی گفتار شما باید با benchmark تأیید شود.
- `asr/chunker.py` و `asr/merger.py`: قطعه‌بندی هم‌پوشان (برش در نقطهٔ ساکت) و ادغام بدون تکرار/حذف. (فعلاً به‌صورت کتابخانه و آزمون‌شده؛ faster-whisper خودش پنجرهٔ ۳۰ثانیه‌ای دارد.)
- `evaluation/`: نرمال‌سازی، WER/CER با تفکیک S/D/I و WER خام/نرمال، ارزیابی روی `samples/` با `metadata.csv`، مقایسهٔ مدل‌ها (`compare_models.py`) و دروازهٔ رگرسیون (`regression.py`).
- `training/` + `notebooks/colab_finetune.ipynb`: آماده‌سازی و اعتبارسنجی دیتاست، آموزش LoRA، ادغام و تبدیل به CTranslate2، ارزیابی checkpoint. (روی GPU آزمایش نشده.)
- `tests/` (pytest) و اجرای آن در CI. `requirements-train.txt` و `requirements-dev.txt` جدا شدند.

## [Unreleased]

### افزوده‌شده
- `data/words.txt` (۳۵٬۴۸۹ واژهٔ گفتاری از فهرست بسامد زیرنویس‌های فارسی) و `tools/import_freqlist.py`: پیشنهاددهنده روی ۲۱ جفت نمونه از ۱ به ۶ مورد درست رسید (۷ با واژه‌های ویژه). منبع: hermitdave/FrequencyWords (CC-BY-SA 4.0؛ پیش از استفادهٔ تجاری بررسی کنید).
- `data/hotwords.txt`: واژه‌های ویژه از فایل خوانده می‌شود (علاوه بر کادر رابط) و هم به prompt اولیه می‌رود هم به واژگان بازبینی.
- `tools/ab_test.py`: مقایسهٔ تنظیم‌ها (prompt، hotwords، پیش‌پردازش، repetition_penalty، beam، مدل) با WER/CER روی صدای واقعی.
- `samples/sample1.hyp.txt` و `sample1.ref.txt`: متن نمونه (خروجی غلط ↔ درست) برای `benchmark.py --hyp`.
- `Transcriber(repetition_penalty=, condition_on_previous_text=)` برای آزمایش.

### تغییر
- نیم‌فاصله: فعل‌های چسبیده (`نمیفهمن` ← `نمی‌فهمن`، با استثنای اسم‌هایی مثل میز/میدان/میوه) و `سرمه ای` ← `سرمه‌ای`.

## [1.1.0] - 2026-12-04

### افزوده‌شده
- **بازبینی کلمات مشکوک** (`review.py`): احتمال و زمان هر کلمه از Whisper؛ کلمه‌های کم‌اطمینان یا ناشناخته در واژگان رنگی می‌شوند، با جدول، پیشنهاد گزینه و پخش خودکار همان تکه صدا؛ اعمال جایگزین روی متن یا «نادیده بگیر».
- **پیشنهاد گزینه** از واژگان (`data/words.txt` اختیاری + ضرب‌المثل‌ها، اصطلاحات، `corrections.txt`، واژه‌های ویژهٔ کاربر) و اختیاری از Claude با توجه به جمله.
- **دکمهٔ «ساخت پرامپت»**: متن را با کلمات مشکوک علامت‌دار و پرامپت آماده برای چسباندن در هر چت (ChatGPT، Claude، Gemini) می‌سازد؛ بدون کلید API.
- **نشانه‌گذاری از روی مکث** گفتار (ویرگول و نقطه) با بازهٔ زمانی کلمات.
- `benchmark.py`: سنجش WER/CER نسبت به متن درست و مقایسهٔ تنظیمات (مدل، `--no-prompt`).
- `tools/eval_pairs.py` و `samples/sample1_pairs.tsv`: سنجش پیشنهاددهنده با نمونهٔ واقعی (۲۱ جفت غلط/درست).
- `tools/build_wordlist.py`: ساخت `data/words.txt` از متن‌های فارسی خودتان.

### تغییر
- Whisper با `word_timestamps=True` اجرا می‌شود (کمی کندتر).
- `Transcriber(use_prompt=...)` برای آزمایش با/بدون `initial_prompt`.

## [1.0.0] - 2026-12-04

### افزوده‌شده
- رونویسی گفتار فارسی با Whisper `large-v3` (از طریق faster-whisper) و ورودی هر فرمت صوتی/تصویری با ffmpeg.
- پس‌پردازش فارسی (`postprocess.py`): یکسان‌سازی ۳۲ حرف، حذف اعراب، نیم‌فاصله، ۶۱ ضرب‌المثل و ۴۰ اصطلاح، حالت گفتاری/رسمی، «؟» برای جمله‌های پرسشی.
- رابط وب راست‌به‌چپ (Gradio) با چندفایلی، نوار پیشرفت، ویرایش و دانلود `.txt`/`.srt`، و خط فرمان `cli.py`.
- ابزار اصلاح املا و دستور زبان (`grammar.py`): قواعد آفلاین (`data/corrections.txt`) و بازبینی اختیاری با Claude API، همراه با نمایش تفاوت‌ها.
- اجرای بدون ترمینال در ویندوز: `install_app.bat`، `run_hidden.vbs`، `run.bat`، `stop_app.bat`؛ پنجرهٔ برنامه‌مانند با Edge/Chrome.

### بهبود دقت
- یکنواخت‌سازی بلندی با `dynaudnorm` تا انتهای کم‌صدای جمله‌ها بهتر شنیده شود.
- تنظیم VAD (حساسیت بیشتر، حاشیهٔ ۵۰۰ms) و افزودن یک ثانیه سکوت انتهایی.

### رفع اشکال
- خطای ۵۰۳ هنگام بالا آمدن Gradio پشت VPN/پروکسی ویندوز (`NO_PROXY` برای localhost).
- خطای ۴۰۱ با توکن منقضی Hugging Face (دانلود مدل با `token=False`).
- خطای `metadata_errors` در PyAV (خواندن WAV مستقیم با numpy).
