# Persian STT — گفتار به متن فارسی

تبدیل فایل صوتی یا تصویری (mp3، wav، m4a، ogg، opus، flac، mp4، mkv، webm و …) به **متن فارسی** با Whisper،
همراه با پس‌پردازش فارسی (نیم‌فاصله، ضرب‌المثل، اصطلاحات، لحن گفتاری/رسمی)، ابزار اصلاح املا و دستور زبان، بازبینی کلمات مشکوک، سنجش دقت و رابط وب.

<<<<<<< HEAD
> **نسخهٔ فعلی:** `1.1.0` — تاریخچه در [CHANGELOG.md](CHANGELOG.md)
=======
> **نسخهٔ فعلی:** `1.3.0` (Accuracy Engine) — تاریخچه در [CHANGELOG.md](CHANGELOG.md)
>>>>>>> 7f0e6e11fda3376d7f3308d9ae284d1cd4e23f55

## ویژگی‌ها
- **رونویسی:** Whisper `large-v3` با زبان ثابت فارسی (faster-whisper)؛ مدل‌های `large-v3-turbo`، `medium`، `small` و مدل فارسی آمادهٔ `fa-v1` هم قابل انتخاب‌اند.
- **سه پروفایل پردازش (v1.3):** Accuracy (پیش‌فرض رابط)، Balanced، Fast.
- **بازبینی انتخابی (v1.3):** فقط قطعه‌های مشکوک با تنظیم یا مدل دیگر دوباره خوانده می‌شوند.
- **ورودی:** هر فرمتی که ffmpeg بخواند؛ چندفایلی با کشیدن و رها کردن.
- **پیش‌پردازش صدا:** فیلتر نویز پایین، یکنواخت‌سازی بلندی، VAD.
- **پس‌پردازش فارسی:** یکسان‌سازی ۳۲ حرف، حذف اعراب، نیم‌فاصله، ضرب‌المثل و اصطلاحات (`data/`)، لحن گفتاری یا رسمی.
- **اصلاح املا و دستور زبان:** قواعد آفلاین + بازبینی اختیاری با Claude API.
- **خروجی:** `.txt` و `.srt`؛ با `--save-raw` خروجی خام ASR هم ذخیره می‌شود.
- **اجرا:** رابط وب، خط فرمان، یا میانبر دسکتاپ ویندوز بدون ترمینال.

## پروفایل‌های پردازش (v1.3)
| پروفایل | رفتار | تنظیم |
|---|---|---|
| **Accuracy** | تشخیص اولیه + بازبینی تا ۴۰ قطعهٔ مشکوک با beam بزرگ‌تر (یا مدل دوم) | `configs/accuracy.yaml` |
| **Balanced** | تشخیص اولیه + بازبینی حداکثر ۸ قطعهٔ مشکوک | `configs/balanced.yaml` |
| **Fast** | یک بار پردازش، بدون بازبینی | `configs/fast.yaml` |

```bash
python cli.py a.mp3 --profile accuracy --save-raw
```
**نکتهٔ مهم:** در تنظیم پیش‌فرض (`replace: false`) جایگزین‌های بازبینی فقط **ثبت** می‌شوند و متن خودکار عوض نمی‌شود؛ قطعه‌ای که اختلاف دارد «مورد اختلاف» حساب می‌شود و در پیام وضعیت رابط شمارش می‌شود.
`replace: true` را فقط پس از اینکه benchmark سودمندی را نشان داد روشن کنید.
اطمینان هر قطعه `exp(avg_logprob)` است؛ نشانهٔ نسبی برای یافتن بخش‌های مشکوک است، نه احتمال واقعی درستی.

## مدل فارسی آماده (`fa-v1`)
نسخهٔ CTranslate2 (int8، حدود ۶۵۴MB) از مدل `vhdm/whisper-large-fa-v1` از آینهٔ GitHub
[devie-dev/persian-stt-models](https://github.com/devie-dev/persian-stt-models) (مجوز MIT طبق README آن مخزن).
در رابط یا CLI فقط نام `fa-v1` را انتخاب کنید؛ بار اول خودکار در `models/` دانلود و باز می‌شود:
```bash
python cli.py a.mp3 --model fa-v1
```
⚠️ منشأ دادهٔ آموزشی و دقت آن روی گفتار شما معلوم نیست. فقط اگر در `compare_models` روی نمونه‌های خودتان از Baseline بهتر بود، پیش‌فرضش کنید.

## بازبینی کلمات مشکوک (v1.1)
پس از رونویسی، کلمه‌هایی که Whisper دربارهٔ آن‌ها مطمئن نبوده (یا در فرهنگ لغت نیستند) رنگی نشان داده می‌شوند:
۱. روی هر ردیف جدول کلیک کنید؛ همان تکهٔ صدا پخش می‌شود (برای کلمهٔ جاافتاده یا نام‌ها مفید است).
۲. جایگزین را از گزینه‌ها انتخاب کنید یا بنویسید و «اعمال روی متن» را بزنید.
۳. «ساخت پرامپت» متن را برای چسباندن در هر چت (ChatGPT، Claude، Gemini) آماده می‌کند.

**فرهنگ لغت:** برای شناسایی «کلمهٔ ناموجود» و پیشنهاد گزینهٔ دقیق، فایل `data/words.txt` (یک واژه در هر خط) لازم است.
نسخهٔ فعلی با فهرست بسامد زیرنویس‌های فارسی همراه است؛ برای ساخت فهرست از متن‌های خودتان:
```bash
python tools/build_wordlist.py متن1.txt متن2.txt --min-count 3
```

## اصلاح هوشمند با مدل زبانی محلی (اختیاری، رایگان)
Ollama برنامهٔ جداست و با `pip` نصب نمی‌شود؛ یک‌بار نصب و مدل را دانلود کنید:

| سیستم | نصب Ollama |
|---|---|
| ویندوز | `winget install Ollama.Ollama` (یا نصب‌کننده از [ollama.com/download](https://ollama.com/download)) |
| مک | `brew install ollama` (یا نصب‌کننده از همان صفحه) |
| لینوکس | `curl -fsSL https://ollama.com/install.sh \| sh` |

سپس (ترمینال را بعد از نصب یک‌بار ببندید و باز کنید):
```bash
ollama pull qwen2.5:7b            # یا: python tools/setup_llm.py  (نصب را بررسی و مدل را دانلود می‌کند)
python cli.py a.mp3 --profile accuracy --llm        # یا تیک «اصلاح هوشمند» در رابط وب
```
فقط قطعه‌های مشکوک فرستاده می‌شوند و پیشنهادهای بازنویسی‌گونه رد می‌شوند. سرویس دیگر: `--llm-url` و `--llm-model` (یا متغیرهای `PERSIAN_STT_LLM_URL/_MODEL/_KEY`). تأثیر آن را حتماً با `benchmark.py` روی نمونه‌های خودتان بسنجید؛ کیفیت فارسی مدل‌های کوچک متغیر است.

## سنجش دقت
### نمونهٔ سریع (تک‌فایل)
```bash
python benchmark.py --audio a.ogg --ref a.ref.txt --model large-v3-turbo
python benchmark.py --audio a.ogg --ref a.ref.txt --no-prompt     # مقایسهٔ تنظیم‌ها
python tools/eval_pairs.py                                         # سنجش پیشنهاددهنده
```
### مجموعهٔ ثابت (v1.3)
ساختار نمونه‌ها:
```
samples/
  audio/        interview_001.wav ...
  references/   interview_001.txt ...      (متن مرجع دقیق، هم‌نام صوت)
  metadata.csv  id,category,duration,speakers,quality,accent,ref_version   (قالب: metadata.csv.example)
```
```bash
python -m evaluation.evaluate --samples samples --model large-v3 --out reports/large-v3.json
python -m evaluation.compare_models --samples samples --models large-v3 large-v3-turbo fa-v1 --out reports/compare.md
python -m evaluation.regression --baseline reports/large-v3.json --new reports/new.json --min-gain 0.15
```
گزارش شامل WER نرمال‌شده، WER خام، CER، نرخ جایگزینی/حذف/درج، RTF و تفکیک بر اساس نوع گفتار است. این دو WER را با هم اشتباه نگیرید.
**معیار پذیرش:** WER کلی کم شود (هدف اولیه ۱۵٪ کاهش نسبی؛ هدف مهندسی است نه تضمین)، هیچ دسته‌ای بدون بررسی افت جدی نکند، نرخ حذف کلمه بالا نرود، و هیچ بهبودی صرفاً از یک فایل پذیرفته نشود.

## آموزش مدل اختصاصی (Google Colab)
`notebooks/colab_finetune.ipynb` مراحل را به‌ترتیب دارد: آماده‌سازی و اعتبارسنجی دیتاست، آموزش LoRA، ادغام و تبدیل به CTranslate2، ارزیابی با دروازهٔ رگرسیون و دانلود مدل.
```bash
pip install -r requirements-train.txt          # فقط Colab؛ روی ویندوز لازم نیست
python -m training.prepare_dataset --src data_raw --out dataset
python -m training.validate_dataset --dataset dataset
python -m training.train_lora --dataset dataset --base openai/whisper-small --out runs/small-lora
python -m training.export_model --base openai/whisper-small --lora runs/small-lora/best --out export/fa-small-ct2
python -m training.evaluate_checkpoint --model export/fa-small-ct2 --baseline reports/large-v3.json
```
مدل صادرشده را با مسیر پوشه در `--model` یا در کادر مدل رابط بدهید. سهمیهٔ GPU رایگان Colab تضمین‌شده نیست؛ checkpoint ها هر ۱۵۰ گام ذخیره می‌شوند و با `--resume` ادامه می‌یابند.
⚠️ اسکریپت‌های آموزش هنوز روی GPU آزمایش نشده‌اند؛ در اولین اجرا ممکن است نیاز به اصلاح جزئی باشند.

## نیازمندی‌ها
- Python 3.10 تا 3.12 پیشنهاد می‌شود. روی 3.14 ممکن است برخی کتابخانه‌ها (ctranslate2، onnxruntime) نسخهٔ آماده نداشته باشند.
- رم: حدود ۸ گیگابایت یا بیشتر برای `large-v3` روی CPU. کارت NVIDIA اختیاری است و سرعت را چند برابر می‌کند.
- فضای دیسک: ۴ تا ۵ گیگابایت (مدل + کتابخانه‌ها)؛ برای `fa-v1` حدود ۰٫۷ گیگابایت بیشتر.
- فایل‌ها: `requirements.txt` (اجرای روزمره)، `requirements-dev.txt` (آزمون‌ها)، `requirements-train.txt` (آموزش).

## نصب
```bash
git clone https://github.com/SAYYAdORG/persian-stt.git
cd persian-stt
python -m venv venv
venv\Scripts\activate          # لینوکس/مک: source venv/bin/activate
pip install -r requirements.txt
```
<<<<<<< HEAD
=======
اگر از نسخهٔ قبل ارتقا می‌دهید، دوباره `pip install -r requirements.txt` بزنید (`pyyaml` اضافه شده است).

## مدل فارسی `fa-large-v1` (اختیاری)

مدل `vhdm/whisper-large-fa-v1` یک Whisper ریزتنظیم‌شده برای فارسی است (پایه: `openai/whisper-large-v3-turbo`، مجوز MIT طبق model card).
دقت آن روی گفتار **محاوره‌ای** باید با `benchmark.py` یا `tools/ab_test.py` در برابر `large-v3` سنجیده شود؛ WER حدود ۱۴٪ مربوط به دادهٔ تمیز سازنده است.

برای استفاده باید یک بار به قالب CTranslate2 تبدیل شود:

```bash
pip install -r requirements-convert.txt        # torch و transformers؛ فقط برای تبدیل
python tools/convert_fa_model.py               # خروجی: models/whisper-large-fa-v1-ct2
python tools/convert_fa_model.py --quantization int8   # حجم کمتر (حدود نصف)
```

- اسکریپت مدل را بدون توکن دانلود می‌کند و فایل‌های جاافتاده (`tokenizer.json` و …) را از مدل پایه می‌گیرد.
- پوشهٔ `models/` در `.gitignore` است و نباید در گیت کامیت شود.
- پس از تبدیل می‌توانید `torch` و `transformers` را حذف کنید.

## عیب‌یابی (افزوده‌ها)

| خطا | علت و راه‌حل |
|---|---|
| `TypeError: get_logger() takes 1 positional argument…` و `startup-events … code 500` | FastAPI 0.142+ با OpenTelemetry ناسازگار است: `pip install "fastapi>=0.115,<0.142"` |
| `NameError: name 'torch' is not defined` هنگام تبدیل | `pip install -r requirements-convert.txt` |
| `File tokenizer.json does not exist in model …` | از `tools/convert_fa_model.py` استفاده کنید (نه مبدل مستقیم CTranslate2) |
| `مدل «fa-large-v1» نصب نیست` | هنوز تبدیل انجام نشده یا پوشهٔ `models/whisper-large-fa-v1-ct2` ناقص است (باید `model.bin` داشته باشد) |
>>>>>>> 7f0e6e11fda3376d7f3308d9ae284d1cd4e23f55

## اجرا
```bash
python app.py                      # رابط وب: http://127.0.0.1:7860
python app.py --open               # باز کردن خودکار پنجرهٔ برنامه
python app.py --share              # لینک عمومی موقت (Gradio)
python cli.py a.mp3 b.m4a --srt    # خط فرمان
python cli.py a.mp3 --profile balanced --model fa-v1
```
بار اول، مدل دانلود می‌شود (حدود ۳ گیگابایت برای `large-v3`).

### اجرا مثل یک برنامه (ویندوز)
۱. `install_app.bat` را یک بار اجرا کنید (میانبر دسکتاپ و در صورت تمایل اجرای خودکار با ویندوز).
۲. از آن به بعد روی «Persian STT» دوبار کلیک کنید. برای توقف: `stop_app.bat`. لاگ در `app.log`.

## اصلاح املا و دستور زبان
- **قواعد آفلاین:** `data/corrections.txt` با قالب `غلط=>درست`؛ هر خط اضافه‌شده همان لحظه اعمال می‌شود.
- **Claude (اختیاری):** کلید را در رابط وارد کنید یا `ANTHROPIC_API_KEY` را تنظیم کنید. مدل با `CLAUDE_MODEL` عوض می‌شود.
  ⚠️ در این حالت متن به سرور Anthropic فرستاده می‌شود؛ برای متن محرمانه فقط از قواعد آفلاین استفاده کنید.
- کلید API را **هرگز** در مخزن کامیت نکنید (`.env` در `.gitignore` است).

## ساختار پروژه
```
app.py            رابط وب (Gradio) و راه‌انداز
cli.py            خط فرمان
transcriber.py    ffmpeg، مدل Whisper، رونویسی، بازبینی انتخابی
postprocess.py    پس‌پردازش فارسی (حروف، نیم‌فاصله، ضرب‌المثل، لحن)
grammar.py        اصلاح املا/دستور زبان (آفلاین + Claude)
review.py         کلمات مشکوک، گزینه‌ها، نشانه‌گذاری از مکث، پرامپت
benchmark.py      سنجش سریع WER/CER (تک‌فایل)
asr/              مدل‌ها (fa-v1)، اطمینان، قطعه‌بندی، ادغام، بازبینی انتخابی، پروفایل‌ها
evaluation/       نرمال‌سازی، معیارها، ارزیابی، مقایسهٔ مدل‌ها، دروازهٔ رگرسیون
training/         آماده‌سازی دیتاست، آموزش LoRA، صادرات، ارزیابی checkpoint
notebooks/        colab_finetune.ipynb
configs/          fast.yaml، balanced.yaml، accuracy.yaml
tests/            آزمون‌های pytest (python -m pytest -q tests)
tools/, samples/  ابزارهای سنجش و ساخت فرهنگ لغت، نمونه‌های ارزیابی
data/             proverbs.txt، idioms.txt، corrections.txt، words.txt، hotwords.txt
*.bat, *.vbs      اجرای ویندوز بدون ترمینال
```

## عیب‌یابی
| خطا | علت و راه‌حل |
|---|---|
| `startup-events failed (code 503)` | VPN/پروکسی localhost را رهگیری می‌کند؛ `NO_PROXY=127.0.0.1,localhost` (در کد اعمال شده). |
| `401 ... User Access Token expired` | توکن قدیمی Hugging Face؛ دانلود با `token=False` انجام می‌شود. |
| `open() got an unexpected keyword argument 'metadata_errors'` | ناسازگاری PyAV؛ صدا مستقیم با numpy خوانده می‌شود. |
| نوار پیشرفت روی ۲٪ مانده | مدل در حال دانلود است؛ صبر کنید یا مدل سبک‌تر انتخاب کنید. |
| دانلود `fa-v1` قطع شد | فایل ناقص `models/*.part` را پاک و دوباره اجرا کنید؛ اگر GitHub در دسترس نیست، روش دستی بالا. |
| `ModuleNotFoundError: yaml` | `pip install -r requirements.txt` (بدون آن هم پروفایل‌ها با تجزیهٔ ساده کار می‌کنند). |

## محدودیت‌ها
- «لحن» یعنی گفتاری/رسمی و پرسشی/خبری؛ Whisper احساس (طعنه، عصبانیت) را تشخیص نمی‌دهد.
- دقت ۱۰۰٪ ممکن نیست؛ برای متن مهم بازخوانی لازم است.
- پروفایل Accuracy کندتر از Fast است؛ بازبینی انتخابی تضمین بهبود نمی‌دهد و باید با benchmark سنجیده شود.
- فهرست ضرب‌المثل‌ها و اصطلاحات در حد نمونه است و با خطوط جدید گسترش می‌یابد.

## نسخه‌گذاری و مشارکت
- نسخه در فایل `VERSION` و تگ‌های Git (`v1.0.0`، …) ثبت می‌شود؛ تغییرات در `CHANGELOG.md`.
- پیام کامیت‌ها: `feat:` ویژگی، `fix:` رفع اشکال، `docs:` مستندات، `chore:` کارهای جانبی.
- پیش از هر انتشار: `python -m pytest -q tests` و در صورت تغییر موتور، `evaluation.regression`.
