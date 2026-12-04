# تاریخچهٔ تغییرات

قالب بر اساس [Keep a Changelog](https://keepachangelog.com/) و نسخه‌گذاری [SemVer](https://semver.org/) است:
`MAJOR.MINOR.PATCH` — ویژگی جدید = MINOR، رفع اشکال = PATCH، تغییر ناسازگار = MAJOR.
## [1.3.0] - 2026-12-04

## [1.2.0] - 2026-12-04



### افزوده‌شده
- **پروفایل‌ها** (`--profile`، رابط): `fast` (رفتار ۱.۲، پیش‌فرض)، `balanced` و `accuracy`. در دو حالت اخیر قطعاتی که `exp(avg_logprob)` آن‌ها کم است با رمزگشایی قوی‌تر (و در accuracy با مدل دوم `large-v3-turbo`) دوباره پردازش می‌شوند؛ جایگزینی فقط در صورت مطمئن‌تر بودن، و متن دیگر در `Segment.alt` می‌ماند.
- `Segment.conf` (اطمینان در سطح قطعه؛ احتمال واقعی صحت کلمه نیست).
- مدل‌های محلی: `models/` با نام‌های کوتاه `fa-large-v1` و `fa-lora` (مدل vhdm/whisper-large-fa-v1، MIT؛ از مخزن devie-dev/persian-stt-models)، و `tools/convert_model.py`.
- `benchmark.py`: نرخ جایگزینی/حذف/درج، RTF، حالت `--dir samples` با `metadata.csv` و جدول به تفکیک دسته، و مقایسهٔ چند مدل (`--model a,b`).
- `notebooks/colab_finetune.ipynb`: آموزش LoRA روی T4 با checkpoint در Drive، ادغام، تبدیل به CTranslate2، تست و ZIP.
- `requirements-train.txt` جدا از `requirements.txt` (ویندوز).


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
