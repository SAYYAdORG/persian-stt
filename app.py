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

from grammar import diff_html, fix_text, llm_candidates
from review import (Vocab, add_pause_punct, ai_prompt, build_review, highlight_html,
                    replace_nth, table_rows)

from transcriber import OUTPUT_DIR, Transcriber, load_hotwords, make_clip, write_outputs

CSS = """
@import url('https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/Vazirmatn-font-face.css');
.gradio-container { font-family: Vazirmatn, Tahoma, sans-serif !important; direction: rtl; max-width: 1100px !important; margin: auto; }
.gradio-container * { font-family: Vazirmatn, Tahoma, sans-serif !important; }
<<<<<<< HEAD
textarea, input[type=text], input[type=password] { direction: rtl; text-align: right; }
#hero { background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%); color: #fff; border-radius: 20px;
        padding: 26px 20px; margin: 10px 0 14px; text-align: center; box-shadow: 0 8px 24px rgba(79,70,229,.25); }
#hero h1 { font-size: 1.8rem; margin: 0 0 6px; color: #fff; }
#hero p { margin: 0; opacity: .88; font-size: .98rem; }
.card { border: 1px solid var(--border-color-primary); border-radius: 16px; padding: 14px !important;
        background: var(--background-fill-primary); box-shadow: 0 1px 4px rgba(0,0,0,.05); }
.card-title { font-weight: 700; font-size: 1.02rem; margin: 2px 0 8px; }
.hint { opacity: .7; font-size: .88rem; margin: 0 0 8px; }
button[role=tab] { font-size: 1rem !important; font-weight: 600 !important; }
#go { font-size: 1.12rem; min-height: 50px; border-radius: 12px; }
#out textarea { font-size: 1.05rem; line-height: 2; }
#status textarea { font-size: .92rem; }
=======
textarea, input[type=text] { direction: rtl; text-align: right; }
#hero { text-align: center; padding: 18px 8px 6px; }
#hero h1 { font-size: 1.9rem; margin: 0 0 6px; }
#hero p { opacity: .75; margin: 0; }
#out textarea { font-size: 1.05rem; line-height: 2; }
#go { font-size: 1.1rem; }
>>>>>>> 7f0e6e11fda3376d7f3308d9ae284d1cd4e23f55
footer { display: none !important; }
"""

MODELS = ["large-v3", "large-v3-turbo", "fa-v1", "large-v2", "medium", "small"]


def process(files, model, device, mode, digits, timestamps, want_srt, enhance, hotwords, pause_punct,
            profile="Accuracy", llm=False, llm_model="", llm_url="", progress=gr.Progress()):
    if not files:
        raise gr.Error("لطفاً حداقل یک فایل صوتی انتخاب کنید.")
    paths = [Path(getattr(f, "name", f)) for f in files]
    n = len(paths)
    tr = Transcriber(
        model=model, device=device, mode="formal" if mode.startswith("رسمی") else "spoken",
        digits="fa" if digits else "keep", enhance=enhance,
        profile=str(profile).lower(), raw_dir=OUTPUT_DIR / "raw",
        llm=bool(llm), llm_model=(llm_model or "").strip() or None, llm_url=(llm_url or "").strip() or None,
    )
    texts, out_files, lines = [], [], []
    last = None
    t0 = time.time()
    for i, p in enumerate(paths):
        def cb(frac, desc, i=i, p=p):
            progress((i + frac) / n, desc=f"({i + 1}/{n}) {p.name} — {desc}")
        try:
            res = tr.transcribe(p, cb, hotwords=hotwords)
        except Exception as e:  # نمایش خطا برای همان فایل و ادامه
            lines.append(f"❌ {p.name}: {e}")
            continue
        if pause_punct and not timestamps:
            res.text = add_pause_punct(res.text, res.all_words())
        last = res
        stem = f"{p.stem}_{int(time.time())}"
        out_files += write_outputs(res, stem, OUTPUT_DIR, timestamps, want_srt)
        body = res.render(timestamps)
        texts.append(body if n == 1 else f"━━ {p.name} ━━\n{body}")
        n_flag = sum(1 for sg in res.segments if sg.flags)
        n_disp = sum(1 for sg in res.segments if sg.recheck == "disputed")
        extra = f"، {n_flag} قطعهٔ مشکوک" + (f" ({n_disp} مورد اختلاف باقی‌مانده)" if n_disp else "") if n_flag else ""
        lines.append(f"✅ {p.name} — مدت صدا {res.duration:.0f}s، زمان پردازش {res.elapsed:.0f}s{extra}")
        lines += res.notes
    status = "\n".join(lines) + f"\n\nمجموع زمان: {time.time() - t0:.0f} ثانیه"
    state = None
    if n == 1 and last is not None:
        state = {"words": last.all_words(), "source": last.source, "glossary": load_hotwords(hotwords)}
    elif n > 1:
        status += "\nℹ️ بازبینی کلمات مشکوک فقط برای پردازش تک‌فایل فعال است."
    return "\n\n".join(texts), out_files, status, state, []


def _review_outputs(text, state, thr, resolved, glossary=None):
    if not state or not state.get("words"):
        return "<div dir='rtl' style='opacity:.7'>برای بازبینی ابتدا یک فایل را پردازش کنید.</div>", [], [], "—"
    vocab = Vocab(state.get("glossary", ""))
    fl = build_review(text, state["words"], vocab, thr, set(resolved or []))
    note = f"{len(fl)} کلمهٔ مشکوک" + ("" if vocab.has_dict else " (فرهنگ لغت data/words.txt نیست؛ فقط اطمینان مدل سنجیده شد)")
    return highlight_html(text, fl), table_rows(fl), fl, note


def review_run(text, state, thr, resolved):
    html_, rows, fl, note = _review_outputs(text, state, thr, resolved)
    return html_, rows, fl, note


def review_select(evt: gr.SelectData, fl, state):
    idx = evt.index[0] if isinstance(evt.index, (list, tuple)) else evt.index
    if not fl or idx >= len(fl):
        return None, gr.update(choices=[], value=None), None
    f = fl[idx]
    clip = None
    if f.get("start") is not None and state and state.get("source"):
        try:
            clip = make_clip(state["source"], f["start"], f["end"])
        except Exception as e:
            raise gr.Error(str(e))
    cands = f["cands"] or []
    return clip, gr.update(choices=cands, value=(cands[0] if cands else None)), idx


def review_apply(text, fl, idx, new, state, thr, resolved):
    if idx is None or not fl or idx >= len(fl):
        raise gr.Error("اول یک کلمه را از جدول انتخاب کنید.")
    f = fl[idx]
    new = (new or "").strip()
    if not new:
        raise gr.Error("جایگزین را وارد یا انتخاب کنید.")
    text = replace_nth(text, f["word"], f["occ"], new)
    resolved = list(resolved or [])
    if f.get("start") is not None:
        resolved.append(round(f["start"], 2))
    html_, rows, fl2, note = _review_outputs(text, state, thr, resolved)
    return text, html_, rows, fl2, None, resolved, note


def review_ignore(text, fl, idx, state, thr, resolved):
    if idx is None or not fl or idx >= len(fl):
        raise gr.Error("اول یک کلمه را از جدول انتخاب کنید.")
    resolved = list(resolved or [])
    if fl[idx].get("start") is not None:
        resolved.append(round(fl[idx]["start"], 2))
    html_, rows, fl2, note = _review_outputs(text, state, thr, resolved)
    return html_, rows, fl2, None, resolved, note


def review_llm(text, fl, api_key):
    if not fl:
        raise gr.Error("کلمهٔ مشکوکی برای پیشنهاد وجود ندارد.")
    try:
        got = llm_candidates(fl[:60], api_key)
    except Exception as e:
        raise gr.Error(str(e))
    for i, c in got.items():
        if i < len(fl):
            fl[i]["cands"] = list(dict.fromkeys(c + fl[i]["cands"]))[:6]
    return table_rows(fl), fl, "✅ گزینه‌های Claude اضافه شد."


def review_prompt(text, fl, state):
    return ai_prompt(text, fl or [], (state or {}).get("glossary", ""))


def build() -> gr.Blocks:
<<<<<<< HEAD
    theme = gr.themes.Soft(primary_hue="indigo", neutral_hue="slate", radius_size="lg")
    with gr.Blocks(css=CSS, title="گفتار به متن فارسی", theme=theme) as demo:
        gr.HTML(
            "<div id='hero'><h1>🎙️ تبدیل گفتار به متن فارسی</h1>"
            "<p>فایل صوتی یا تصویری را بکشید و رها کنید؛ متن را بگیرید، کلمه‌های مشکوک را بازبینی و اصلاح کنید.</p></div>"
        )
        state = gr.State(None)
        flagged = gr.State([])
        sel = gr.State(None)
        resolved = gr.State([])

        with gr.Tabs():
            # ───────────── ۱) تبدیل
            with gr.Tab("① تبدیل گفتار به متن"):
                with gr.Row(equal_height=False):
                    with gr.Column(scale=4, elem_classes="card"):
                        gr.HTML("<div class='card-title'>ورودی</div>")
                        files = gr.File(label="فایل‌های صوتی / تصویری", file_count="multiple",
                                        file_types=["audio", "video"], height=150)
                        profile = gr.Radio(
                            [("سریع", "Fast"), ("متعادل", "Balanced"), ("دقیق (کندتر)", "Accuracy")],
                            value="Accuracy", label="کیفیت پردازش")
                        hotwords = gr.Textbox(label="واژه‌های ویژه (اختیاری)", lines=1,
                                              placeholder="نام افراد و اصطلاحات تخصصی، با ویرگول جدا کنید")
                        llm = gr.Checkbox(False, label="اصلاح هوشمند قطعه‌های مشکوک با مدل زبانی محلی (Ollama، رایگان)")
                        go = gr.Button("🚀 شروع تبدیل", variant="primary", elem_id="go")
                        with gr.Accordion("⚙️ تنظیمات پیشرفته", open=False):
                            model = gr.Dropdown(MODELS, value="large-v3", allow_custom_value=True,
                                                label="مدل تشخیص گفتار (نام Hugging Face یا مسیر محلی هم قابل‌قبول است)")
                            device = gr.Radio(["auto", "cuda", "cpu"], value="auto", label="پردازنده")
                            mode = gr.Radio(["گفتاری (همان‌طور که گفته شده)", "رسمی (نوشتاری)"],
                                            value="گفتاری (همان‌طور که گفته شده)", label="لحن متن خروجی")
                            with gr.Row():
                                digits = gr.Checkbox(True, label="ارقام فارسی (۱۲۳)")
                                timestamps = gr.Checkbox(False, label="زمان‌بندی هر خط")
                                want_srt = gr.Checkbox(False, label="فایل زیرنویس SRT")
                            with gr.Row():
                                enhance = gr.Checkbox(True, label="بهبود صدا")
                                pause_punct = gr.Checkbox(True, label="ویرگول و نقطه از روی مکث")
                            llm_model = gr.Textbox(label="نام مدل زبانی", placeholder="qwen2.5:7b (پیش‌فرض)", lines=1)
                            llm_url = gr.Textbox(label="آدرس مدل زبانی", placeholder="http://localhost:11434/v1 (پیش‌فرض)", lines=1)
                    with gr.Column(scale=5, elem_classes="card"):
                        gr.HTML("<div class='card-title'>نتیجه</div>")
                        out = gr.Textbox(label="متن خروجی (قابل ویرایش)", lines=16, interactive=True, rtl=True,
                                         show_copy_button=True, elem_id="out")
                        dl = gr.File(label="دانلود فایل‌ها", file_count="multiple", height=90)
                        status = gr.Textbox(label="وضعیت", lines=3, interactive=False, rtl=True, elem_id="status")

            # ───────────── ۲) بازبینی
            with gr.Tab("② بازبینی کلمات مشکوک"):
                with gr.Column(elem_classes="card"):
                    gr.HTML("<p class='hint'>بعد از تبدیل خودکار اجرا می‌شود. روی هر ردیف جدول کلیک کنید تا صدای همان قسمت پخش شود، "
                            "سپس جایگزین را انتخاب یا بنویسید.</p>")
                    with gr.Row():
                        thr = gr.Slider(0.2, 0.9, value=0.5, step=0.05, scale=4,
                                        label="حساسیت (بالاتر = کلمات بیشتری مشکوک)")
                        rev_btn = gr.Button("🔍 یافتن کلمات مشکوک", scale=1)
                    rev_note = gr.Markdown()
                    rev_html = gr.HTML()
                with gr.Row(equal_height=False):
                    with gr.Column(scale=3, elem_classes="card"):
                        table = gr.Dataframe(
                            headers=["#", "زمان", "کلمه", "اطمینان", "نوع", "گزینه‌ها"],
                            datatype=["number", "str", "str", "str", "str", "str"],
                            interactive=False, wrap=True, label="فهرست کلمات مشکوک")
                    with gr.Column(scale=2, elem_classes="card"):
                        clip = gr.Audio(label="تکهٔ صدا", type="filepath", interactive=False, autoplay=True)
                        cand = gr.Dropdown(label="جایگزین (انتخاب کنید یا بنویسید)", choices=[], allow_custom_value=True)
                        apply_btn = gr.Button("✅ اعمال روی متن", variant="primary")
                        ignore_btn = gr.Button("درست است، نادیده بگیر")
                        llm_btn = gr.Button("گزینه‌های بیشتر با Claude (کلید API)")
                with gr.Accordion("📋 پرامپت آماده برای ChatGPT / Claude / Gemini (رایگان، دستی)", open=False):
                    ai_btn = gr.Button("ساخت پرامپت")
                    ai_box = gr.Textbox(label="این متن را در هر چتی بچسبانید", lines=8, interactive=False,
                                        rtl=True, show_copy_button=True)

            # ───────────── ۳) املا
            with gr.Tab("③ اصلاح املا و دستور زبان"):
                with gr.Row(equal_height=False):
                    with gr.Column(scale=2, elem_classes="card"):
                        engine = gr.Radio(
                            [("قواعد آفلاین (رایگان، سریع)", "rules"),
                             ("قواعد + بازبینی هوشمند Claude (اینترنت و کلید API)", "claude")],
                            value="rules", label="روش")
                        tone = gr.Radio([("لحن فعلی حفظ شود", "keep"), ("تبدیل به رسمی", "formal")],
                                        value="keep", label="لحن (فقط برای Claude)")
                        api_key = gr.Textbox(label="کلید API (یا متغیر ANTHROPIC_API_KEY)", type="password",
                                             placeholder="sk-ant-...  (ذخیره نمی‌شود)")
                        fix_btn = gr.Button("اصلاح متن تب اول", variant="primary")
                        fix_msg = gr.Markdown()
                    with gr.Column(scale=3, elem_classes="card"):
                        fixed = gr.Textbox(label="متن اصلاح‌شده", lines=12, interactive=True, rtl=True,
                                           show_copy_button=True)
                        diff = gr.HTML(label="تغییرات")

        go.click(process, [files, model, device, mode, digits, timestamps, want_srt, enhance, hotwords, pause_punct,
                           profile, llm, llm_model, llm_url],
=======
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
                    profile = gr.Radio(["Accuracy", "Balanced", "Fast"], value="Accuracy",
                                       label="پروفایل پردازش (Accuracy: بازبینی انتخابی قطعه‌های مشکوک؛ کندتر)")
                    digits = gr.Checkbox(True, label="تبدیل ارقام به فارسی (۱۲۳)")
                    timestamps = gr.Checkbox(False, label="زمان‌بندی در ابتدای هر خط")
                    want_srt = gr.Checkbox(False, label="ساخت فایل زیرنویس (SRT)")
                    enhance = gr.Checkbox(True, label="بهبود صدا (حذف صدای پایین و یکنواخت‌سازی بلندی)")
                    pause_punct = gr.Checkbox(True, label="گذاشتن ویرگول و نقطه از روی مکث‌های گفتار")
                    hotwords = gr.Textbox(label="واژه‌های ویژه (نام افراد، اصطلاحات تخصصی — با ویرگول جدا کنید)",
                                          placeholder="مثلاً: دکتر رضایی، کوبرنتیز، پروتئین")
                go = gr.Button("شروع تبدیل", variant="primary", elem_id="go")
            with gr.Column(scale=5):
                out = gr.Textbox(label="متن خروجی", lines=18, interactive=True, rtl=True,
                                 show_copy_button=True, elem_id="out")
                dl = gr.File(label="دانلود فایل‌ها", file_count="multiple")
                status = gr.Textbox(label="وضعیت", lines=3, interactive=False, rtl=True)
                state = gr.State(None)
                flagged = gr.State([])
                sel = gr.State(None)
                resolved = gr.State([])
                with gr.Accordion("🔍 بازبینی کلمات مشکوک", open=True):
                    thr = gr.Slider(0.2, 0.9, value=0.5, step=0.05,
                                    label="حساسیت (بالاتر = کلمات بیشتری مشکوک شمرده می‌شود)")
                    rev_btn = gr.Button("یافتن کلمات مشکوک")
                    rev_note = gr.Markdown()
                    rev_html = gr.HTML()
                    table = gr.Dataframe(
                        headers=["#", "زمان", "کلمه", "اطمینان", "نوع", "گزینه‌ها"],
                        datatype=["number", "str", "str", "str", "str", "str"],
                        interactive=False, wrap=True, label="روی هر ردیف کلیک کنید تا صدای همان قسمت پخش شود")
                    clip = gr.Audio(label="تکهٔ صدا", type="filepath", interactive=False, autoplay=True)
                    cand = gr.Dropdown(label="جایگزین (انتخاب کنید یا بنویسید)", choices=[], allow_custom_value=True)
                    with gr.Row():
                        apply_btn = gr.Button("اعمال روی متن", variant="primary")
                        ignore_btn = gr.Button("درست است، نادیده بگیر")
                        llm_btn = gr.Button("گزینه‌های بیشتر با Claude")
                    ai_btn = gr.Button("📋 ساخت پرامپت برای ChatGPT / Claude / Gemini")
                    ai_box = gr.Textbox(label="این متن را در هر چتی بچسبانید", lines=8, interactive=False,
                                        rtl=True, show_copy_button=True)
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
        go.click(process, [files, model, device, mode, digits, timestamps, want_srt, enhance, hotwords, pause_punct, profile],
>>>>>>> 7f0e6e11fda3376d7f3308d9ae284d1cd4e23f55
                 [out, dl, status, state, resolved]).then(
            review_run, [out, state, thr, resolved], [rev_html, table, flagged, rev_note])
        rev_btn.click(review_run, [out, state, thr, resolved], [rev_html, table, flagged, rev_note])
        table.select(review_select, [flagged, state], [clip, cand, sel])
        apply_btn.click(review_apply, [out, flagged, sel, cand, state, thr, resolved],
                        [out, rev_html, table, flagged, sel, resolved, rev_note])
        ignore_btn.click(review_ignore, [out, flagged, sel, state, thr, resolved],
                         [rev_html, table, flagged, sel, resolved, rev_note])
        llm_btn.click(review_llm, [out, flagged, api_key], [table, flagged, rev_note])
        ai_btn.click(review_prompt, [out, flagged, state], [ai_box])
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
