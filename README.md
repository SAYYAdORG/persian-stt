# Persian STT — گفتار به متن فارسی

تبدیل فایل صوتی یا تصویری (mp3، wav، m4a، ogg، opus، flac، mp4، mkv، webm و …) به **متن فارسی** با Whisper،
همراه با پس‌پردازش فارسی (نیم‌فاصله، ضرب‌المثل، اصطلاحات، لحن گفتاری/رسمی)، ابزار اصلاح املا و دستور زبان، و رابط وب.

<<<<<<< Updated upstream
> **نسخهٔ فعلی:** `1.3.0` — تاریخچه در [CHANGELOG.md](CHANGELOG.md)
=======
> **نسخهٔ فعلی:** `1.1.0` — تاریخچه در [CHANGELOG.md](CHANGELOG.md)
>>>>>>> Stashed changes

## ویژگی‌ها
- **رونویسی:** Whisper `large-v3` با زبان ثابت فارسی (faster-whisper)؛ مدل‌های `large-v3-turbo`، `medium`، `small` هم قابل انتخاب‌اند.
- **ورودی:** هر فرمتی که ffmpeg بخواند؛ چندفایلی با کشیدن و رها کردن.
- **پیش‌پردازش صدا:** فیلتر نویز پایین، یکنواخت‌سازی بلندی، VAD.
- **پس‌پردازش فارسی:** یکسان‌سازی ۳۲ حرف، حذف اعراب، نیم‌فاصله، ضرب‌المثل و اصطلاحات (`data/`)، لحن گفتاری یا رسمی.
- **اصلاح املا و دستور زبان:** قواعد آفلاین + بازبینی اختیاری با Claude API.
- **خروجی:** `.txt` و `.srt`.
- **اجرا:** رابط وب، خط فرمان، یا میانبر دسکتاپ ویندوز بدون ترمینال.

## بازبینی کلمات مشکوک (v1.1)
پس از رونویسی، کلمه‌هایی که Whisper دربارهٔ آن‌ها مطمئن نبوده (یا در فرهنگ لغت نیستند) رنگی نشان داده می‌شوند:
۱. روی هر ردیف جدول کلیک کنید؛ همان تکهٔ صدا پخش می‌شود (برای کلمهٔ جاافتاده یا نام‌ها مفید است).
۲. جایگزین را از گزینه‌ها انتخاب کنید یا بنویسید و «اعمال روی متن» را بزنید.
۳. «ساخت پرامپت» متن را برای چسباندن در هر چت (ChatGPT، Claude، Gemini) آماده می‌کند.

**فرهنگ لغت (مهم):** برای شناسایی «کلمهٔ ناموجود» و پیشنهاد گزینهٔ دقیق، فایل `data/words.txt` (یک واژه در هر خط) لازم است.
فرهنگ لغت همراه پروژه نیست؛ از متن‌های فارسی خودتان بسازید:
```bash
python tools/build_wordlist.py متن1.txt متن2.txt --min-count 3
```
بدون آن فقط اطمینان مدل سنجیده می‌شود و گزینه‌ها از ضرب‌المثل‌ها، اصطلاحات و واژه‌های ویژه می‌آیند.

## سنجش دقت
```bash
python benchmark.py --audio a.ogg --ref a.ref.txt --model large-v3-turbo
python benchmark.py --audio a.ogg --ref a.ref.txt --no-prompt     # مقایسهٔ تنظیم‌ها
python tools/eval_pairs.py                                         # سنجش پیشنهاددهنده
```

## نیازمندی‌ها
- Python 3.10 تا 3.12 پیشنهاد می‌شود. روی 3.14 ممکن است برخی کتابخانه‌ها (ctranslate2، onnxruntime) نسخهٔ آماده نداشته باشند.
- رم: حدود ۸ گیگابایت یا بیشتر برای `large-v3` روی CPU. کارت NVIDIA اختیاری است و سرعت را چند برابر می‌کند.
- فضای دیسک: ۴ تا ۵ گیگابایت (مدل + کتابخانه‌ها).

## نصب
```bash
git clone https://github.com/SAYYAdORG/persian-stt.git
cd persian-stt
python -m venv venv
venv\Scripts\activate          # لینوکس/مک: source venv/bin/activate
pip install -r requirements.txt
```
### آماده‌سازی مدل فارسی Whisper

برای استفاده از مدل فارسی `vhdm/whisper-large-fa-v1` ابتدا باید آن را به فرمت CTranslate2 تبدیل کنید.

**در ویندوز (CMD):**

```cmd
set HF_HUB_DISABLE_IMPLICIT_TOKEN=1
set HF_TOKEN=
python tools/convert_model.py vhdm/whisper-large-fa-v1 models/whisper-large-fa-v1-ct2
```

**توضیحات:**
- دستور اول ارسال خودکار توکن ذخیره‌شده Hugging Face را غیرفعال می‌کند.
- دستور دوم توکن Hugging Face را فقط برای همین پنجره CMD خالی می‌کند.
- دستور سوم مدل فارسی را دانلود کرده و به فرمت CTranslate2 تبدیل می‌کند.

پس از پایان موفقیت‌آمیز تبدیل، پوشه زیر ایجاد می‌شود:

```text
models/whisper-large-fa-v1-ct2/
```

اکنون می‌توانید مدل فارسی را از داخل برنامه انتخاب کنید.

**نکته:** تبدیل مدل فقط یک بار لازم است. در اجراهای بعدی نیازی به تکرار آن نیست، مگر اینکه پوشه مدل حذف شود.

## اجرا
```bash
python app.py                      # رابط وب: http://127.0.0.1:7860
python app.py --open               # باز کردن خودکار پنجرهٔ برنامه
python app.py --share              # لینک عمومی موقت (Gradio)
python cli.py a.mp3 b.m4a --srt    # خط فرمان
```
بار اول، مدل از Hugging Face دانلود می‌شود (حدود ۳ گیگابایت برای `large-v3`).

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
transcriber.py    ffmpeg، مدل Whisper، رونویسی
postprocess.py    پس‌پردازش فارسی (حروف، نیم‌فاصله، ضرب‌المثل، لحن)
grammar.py        اصلاح املا/دستور زبان (آفلاین + Claude)
review.py         کلمات مشکوک، گزینه‌ها، نشانه‌گذاری از مکث، پرامپت
benchmark.py      سنجش WER/CER
tools/, samples/  ابزارهای سنجش و ساخت فرهنگ لغت
data/             proverbs.txt، idioms.txt، corrections.txt
*.bat, *.vbs      اجرای ویندوز بدون ترمینال
```

## عیب‌یابی
| خطا | علت و راه‌حل |
|---|---|
| `startup-events failed (code 503)` | VPN/پروکسی localhost را رهگیری می‌کند؛ `NO_PROXY=127.0.0.1,localhost` (در کد اعمال شده). |
| `401 ... User Access Token expired` | توکن قدیمی Hugging Face؛ دانلود با `token=False` انجام می‌شود. |
| `open() got an unexpected keyword argument 'metadata_errors'` | ناسازگاری PyAV؛ صدا مستقیم با numpy خوانده می‌شود. |
| نوار پیشرفت روی ۲٪ مانده | مدل در حال دانلود است؛ صبر کنید یا مدل سبک‌تر انتخاب کنید. |

## محدودیت‌ها
- «لحن» یعنی گفتاری/رسمی و پرسشی/خبری؛ Whisper احساس (طعنه، عصبانیت) را تشخیص نمی‌دهد.
- دقت ۱۰۰٪ ممکن نیست؛ برای متن مهم بازخوانی لازم است.
- فهرست ضرب‌المثل‌ها و اصطلاحات در حد نمونه است و با خطوط جدید گسترش می‌یابد.

## نسخه‌گذاری و مشارکت
- نسخه در فایل `VERSION` و تگ‌های Git (`v1.0.0`، …) ثبت می‌شود؛ تغییرات در `CHANGELOG.md`.
- پیام کامیت‌ها: `feat:` ویژگی، `fix:` رفع اشکال، `docs:` مستندات، `chore:` کارهای جانبی.


## نسخهٔ ۱.۳ — موتور دقت

```
python cli.py a.mp3 --profile accuracy --save-raw
python -m evaluation.evaluate --samples samples --model large-v3 --out reports/large-v3.json
python -m evaluation.compare_models --samples samples --models large-v3 large-v3-turbo fa-v1
python -m evaluation.regression --baseline reports/large-v3.json --new reports/new.json --min-gain 0.15
```
نمونهٔ ارزیابی: `samples/audio/x.wav` + `samples/references/x.txt` + `samples/metadata.csv` (قالب: `metadata.csv.example`).
هیچ تغییری بدون benchmark پذیرفته نشود؛ هدف اولیه ۱۵٪ کاهش نسبی WER نسبت به Baseline است (هدف مهندسی، نه تضمین).
آموزش اختصاصی: `notebooks/colab_finetune.ipynb`.
