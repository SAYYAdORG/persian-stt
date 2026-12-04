# -*- coding: utf-8 -*-
"""رابط وب برای تبدیل فایل صوتی به متن فارسی.   اجرا:  python app.py"""
from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
import threading
import webbrowser
import time
import warnings
from pathlib import Path

# رفع خطای 503 در ویندوز: پروکسی/VPN نباید درخواست‌های localhost را رهگیری کند.
# باید قبل از import gradio تنظیم شود.
_LOCAL = "127.0.0.1,localhost,::1,0.0.0.0"
for _k in ("NO_PROXY", "no_proxy"):
    os.environ[_k] = (os.environ.get(_k, "") + "," + _LOCAL).strip(",")
warnings.filterwarnings("ignore", category=DeprecationWarning)

if not os.environ.get("HF_TOKEN"):
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"

import gradio as gr

from grammar import diff_html, fix_text

from transcriber import OUTPUT_DIR, Transcriber, write_outputs

CSS = """
@import url('https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/Vazirmatn-font-face.css');
.gradio-container { font-family: Vazirmatn, Tahoma, sans-serif !important; direction: rtl; max-width: 1100px !important; margin: auto; }
.gradio-container * { font-family: Vazirmatn, Tahoma, sans-serif !important; }
textarea, input[type=text] { direction: rtl; text-align: right; }
#hero { text-align: center; padding: 18px 8px 6px; }
#hero h1 { font-size: 1.9rem; margin: 0 0 6px; }
#hero p { opacity: .75; margin: 0; }
#out textarea { font-size: 1.05rem; line-height: 2; }
#go { font-size: 1.1rem; }
footer { display: none !important; }
"""

MODELS = ["large-v3", "large-v3-turbo", "large-v2", "medium", "small"]


def process(files, model, device, mode, digits, timestamps, want_srt, enhance, hotwords,
            progress=gr.Progress()):
    if not files:
        raise gr.Error("لطفاً حداقل یک فایل صوتی انتخاب کنید.")
    paths = [Path(getattr(f, "name", f)) for f in files]
    n = len(paths)
    tr = Transcriber(
        model=model, device=device, mode="formal" if mode.startswith("رسمی") else "spoken",
        digits="fa" if digits else "keep", enhance=enhance,
    )
    texts, out_files, lines = [], [], []
    t0 = time.time()
    for i, p in enumerate(paths):
        def cb(frac, desc, i=i, p=p):
            progress((i + frac) / n, desc=f"({i + 1}/{n}) {p.name} — {desc}")
        try:
            res = tr.transcribe(p, cb, hotwords=hotwords)
        except Exception as e:  # نمایش خطا برای همان فایل و ادامه
            lines.append(f"❌ {p.name}: {e}")
            continue
        stem = f"{p.stem}_{int(time.time())}"
        out_files += write_outputs(res, stem, OUTPUT_DIR, timestamps, want_srt)
        body = res.render(timestamps)
        texts.append(body if n == 1 else f"━━ {p.name} ━━\n{body}")
        lines.append(f"✅ {p.name} — مدت صدا {res.duration:.0f}s، زمان پردازش {res.elapsed:.0f}s")
    status = "\n".join(lines) + f"\n\nمجموع زمان: {time.time() - t0:.0f} ثانیه"
    return "\n\n".join(texts), out_files, status


def build() -> gr.Blocks:
    with gr.Blocks(css=CSS, title="گفتار به متن فارسی", theme=gr.themes.Soft()) as demo:
        gr.HTML(
            "<div id='hero'><h1>🎙️ تبدیل گفتار به متن فارسی</h1>"
            "<p>فایل صوتی یا تصویری با هر پسوندی را بکشید و رها کنید؛ متن فارسی دقیق تحویل بگیرید.</p></div>"
        )
        with gr.Row():
            with gr.Column(scale=4):
                files = gr.File(
                    label="فایل‌های صوتی / تصویری (mp3, wav, m4a, ogg, opus, flac, aac, wma, mp4, mkv, webm, …)",
                    file_count="multiple", file_types=["audio", "video"], height=170,
                )
                with gr.Accordion("تنظیمات", open=False):
                    model = gr.Dropdown(MODELS, value="large-v3", allow_custom_value=True,
                                        label="مدل (بزرگ‌تر = دقیق‌تر؛ می‌توانید نام مدل Hugging Face یا مسیر محلی بنویسید)")
                    device = gr.Radio(["auto", "cuda", "cpu"], value="auto", label="پردازنده")
                    mode = gr.Radio(["گفتاری (همان‌طور که گفته شده)", "رسمی (نوشتاری)"],
                                    value="گفتاری (همان‌طور که گفته شده)", label="لحن متن خروجی")
                    digits = gr.Checkbox(True, label="تبدیل ارقام به فارسی (۱۲۳)")
                    timestamps = gr.Checkbox(False, label="زمان‌بندی در ابتدای هر خط")
                    want_srt = gr.Checkbox(False, label="ساخت فایل زیرنویس (SRT)")
                    enhance = gr.Checkbox(True, label="بهبود صدا (حذف صدای پایین و یکنواخت‌سازی بلندی)")
                    hotwords = gr.Textbox(label="واژه‌های ویژه (نام افراد، اصطلاحات تخصصی — با ویرگول جدا کنید)",
                                          placeholder="مثلاً: دکتر رضایی، کوبرنتیز، پروتئین")
                go = gr.Button("شروع تبدیل", variant="primary", elem_id="go")
            with gr.Column(scale=5):
                out = gr.Textbox(label="متن خروجی", lines=18, interactive=True, rtl=True,
                                 show_copy_button=True, elem_id="out")
                dl = gr.File(label="دانلود فایل‌ها", file_count="multiple")
                status = gr.Textbox(label="وضعیت", lines=3, interactive=False, rtl=True)
                with gr.Accordion("✍️ اصلاح املا و دستور زبان", open=False):
                    engine = gr.Radio(
                        [("قواعد آفلاین (رایگان، سریع)", "rules"),
                         ("قواعد + بازبینی هوشمند Claude (نیاز به اینترنت و کلید API)", "claude")],
                        value="rules", label="روش")
                    tone = gr.Radio([("لحن فعلی حفظ شود", "keep"), ("تبدیل به رسمی", "formal")],
                                    value="keep", label="لحن (فقط برای Claude)")
                    api_key = gr.Textbox(label="کلید API (یا متغیر ANTHROPIC_API_KEY)", type="password",
                                         placeholder="sk-ant-...  (ذخیره نمی‌شود)")
                    fix_btn = gr.Button("اصلاح متن بالا")
                    fixed = gr.Textbox(label="متن اصلاح‌شده", lines=12, interactive=True, rtl=True,
                                       show_copy_button=True)
                    diff = gr.HTML(label="تغییرات")
                    fix_msg = gr.Markdown()
        go.click(process, [files, model, device, mode, digits, timestamps, want_srt, enhance, hotwords],
                 [out, dl, status])
        fix_btn.click(fix_ui, [out, engine, api_key, tone], [fixed, diff, fix_msg])
    return demo


def fix_ui(text, engine, api_key, tone):
    try:
        new, note = fix_text(text, engine, api_key, tone)
    except Exception as e:
        return "", "", f"❌ {e}"
    return new, diff_html(text, new), f"✅ {note}"


def open_ui(url: str) -> None:
    """رابط را مثل یک برنامه (پنجرهٔ جدا بدون نوار آدرس) باز می‌کند؛ در غیر این صورت مرورگر عادی."""
    if sys.platform == "win32":
        for exe in ("msedge", "chrome"):
            try:
                subprocess.Popen(["cmd", "/c", "start", "", exe, f"--app={url}"],
                                 creationflags=0x08000000)  # بدون پنجرهٔ کنسول
                return
            except Exception:
                pass
    webbrowser.open(url)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--share", action="store_true", help="لینک عمومی موقت")
    ap.add_argument("--open", action="store_true", help="باز کردن خودکار پنجرهٔ برنامه")
    a = ap.parse_args()
    url = f"http://127.0.0.1:{a.port}"
    with socket.socket() as s_:
        if s_.connect_ex(("127.0.0.1", a.port)) == 0:  # برنامه از قبل در حال اجراست
            if a.open:
                open_ui(url)
            sys.exit(0)
    if a.open:
        threading.Timer(4.0, open_ui, args=(url,)).start()
    build().queue().launch(server_name=a.host, server_port=a.port, share=a.share)
