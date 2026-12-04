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
.gradio-container { font-family: Vazirmatn, Tahoma, sans-serif !important; direction: rtl; max-width: 1180px !important; margin: auto; }
.gradio-container * { font-family: Vazirmatn, Tahoma, sans-serif !important; }
textarea, input[type=text] { direction: rtl; text-align: right; }
#hero { padding: 14px 4px 10px; display: flex; align-items: baseline; gap: 12px; flex-wrap: wrap; }
#hero h1 { font-size: 1.45rem; margin: 0; font-weight: 700; }
#hero p { opacity: .65; margin: 0; font-size: .92rem; }
.card { border: 1px solid var(--border-color-primary); border-radius: 14px; padding: 14px !important;
        background: var(--block-background-fill); }
#go { font-size: 1.05rem; padding: 12px; border-radius: 12px; }
#out textarea { font-size: 1.05rem; line-height: 2; }
#files { min-height: 0; }
.gr-group, .gradio-container .block { box-shadow: none !important; }
span[data-testid="block-info"] { background: none !important; padding: 0 !important; font-weight: 600;
        color: var(--body-text-color) !important; }
.tab-nav button, .tabs > div:first-child button { font-size: .98rem; }
footer { display: none !important; }
"""

<<<<<<< Updated upstream

def _theme():
    try:
        return gr.themes.Base(primary_hue="indigo", neutral_hue="slate", radius_size="lg").set(
            block_title_background_fill="transparent", block_title_padding="0",
            block_title_text_color="*body_text_color", block_title_text_weight="600",
            block_label_background_fill="transparent", block_label_border_width="0px")
    except Exception:
        return gr.themes.Soft()


MODELS = available_models()
=======
MODELS = ["large-v3", "large-v3-turbo", "fa-v1", "large-v2", "medium", "small"]
>>>>>>> Stashed changes


def process(files, model, device, mode, digits, timestamps, want_srt, enhance, hotwords, pause_punct,
            profile="Accuracy", progress=gr.Progress()):
    if not files:
        raise gr.Error("لطفاً حداقل یک فایل صوتی انتخاب کنید.")
    paths = [Path(getattr(f, "name", f)) for f in files]
    n = len(paths)
    tr = Transcriber(
        model=model, device=device, mode="formal" if mode.startswith("رسمی") else "spoken",
        digits="fa" if digits else "keep", enhance=enhance,
        profile=str(profile).lower(), raw_dir=OUTPUT_DIR / "raw",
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


PROFILE_CHOICES = [("سریع — یک‌بار پردازش", "fast"),
                   ("متعادل — بازبینی قطعات مشکوک", "balanced"),
                   ("دقیق — مدل دوم برای قطعات مشکوک (کندتر)", "accuracy")]
MODEL_CHOICES = [(("fa-large-v1 — فارسی تنظیم‌شده" if m == "fa-large-v1" else
                   "fa-lora — مدل آموزش‌دیدهٔ شما" if m == "fa-lora" else m), m) for m in MODELS]


def build() -> gr.Blocks:
<<<<<<< Updated upstream
    with gr.Blocks(css=CSS, title="گفتار به متن فارسی", theme=_theme()) as demo:
        gr.HTML("<div id='hero'><h1>🎙️ گفتار به متن فارسی</h1>"
                "<p>فایل صوتی یا تصویری را رها کنید؛ متن را تحویل بگیرید.</p></div>")
        state = gr.State(None)
        flagged = gr.State([])
        sel = gr.State(None)
        resolved = gr.State([])
        with gr.Row(equal_height=False):
            # ---------------- ستون ورودی
            with gr.Column(scale=4, min_width=320):
                with gr.Group(elem_classes="card"):
                    files = gr.File(label="فایل‌ها", file_count="multiple",
                                    file_types=["audio", "video"], height=120, elem_id="files")
                    model = gr.Dropdown(MODEL_CHOICES, value="large-v3", allow_custom_value=True, label="مدل",
                                        info="نام مدل Hugging Face یا مسیر پوشهٔ محلی هم قابل نوشتن است")
                    profile = gr.Dropdown(PROFILE_CHOICES, value="fast", label="دقت")
                    go = gr.Button("شروع تبدیل", variant="primary", elem_id="go")
                with gr.Accordion("تنظیمات بیشتر", open=False, elem_classes="card"):
                    mode = gr.Radio(["گفتاری (همان‌طور که گفته شده)", "رسمی (نوشتاری)"],
                                    value="گفتاری (همان‌طور که گفته شده)", label="لحن خروجی")
                    device = gr.Radio(["auto", "cuda", "cpu"], value="auto", label="پردازنده")
                    hotwords = gr.Textbox(label="واژه‌های ویژه", lines=2,
                                          info="نام افراد و اصطلاحات؛ با ویرگول جدا کنید",
                                          placeholder="دکتر رضایی، کوبرنتیز، پروتئین")
                    digits = gr.Checkbox(True, label="ارقام فارسی (۱۲۳)")
                    pause_punct = gr.Checkbox(True, label="ویرگول و نقطه از روی مکث")
                    enhance = gr.Checkbox(True, label="بهبود صدا")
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
>>>>>>> Stashed changes
                    timestamps = gr.Checkbox(False, label="زمان‌بندی در ابتدای هر خط")
                    want_srt = gr.Checkbox(False, label="ساخت زیرنویس (SRT)")
            # ---------------- ستون خروجی
            with gr.Column(scale=7, min_width=420):
                with gr.Tabs():
                    with gr.Tab("📝 متن"):
                        out = gr.Textbox(label="متن خروجی", lines=16, interactive=True, rtl=True,
                                         show_copy_button=True, elem_id="out")
                        status = gr.Textbox(label="وضعیت", lines=2, interactive=False, rtl=True)
                        dl = gr.File(label="فایل‌های خروجی", file_count="multiple")
                    with gr.Tab("🔍 بازبینی کلمات مشکوک"):
                        with gr.Row():
                            thr = gr.Slider(0.2, 0.9, value=0.5, step=0.05, scale=3,
                                            label="حساسیت", info="بالاتر = کلمات بیشتری مشکوک شمرده می‌شود")
                            rev_btn = gr.Button("یافتن کلمات مشکوک", scale=1)
                        rev_note = gr.Markdown()
                        rev_html = gr.HTML()
                        table = gr.Dataframe(
                            headers=["#", "زمان", "کلمه", "اطمینان", "نوع", "گزینه‌ها"],
                            datatype=["number", "str", "str", "str", "str", "str"],
                            interactive=False, wrap=True, label="روی یک ردیف کلیک کنید تا صدای آن قسمت پخش شود")
                        clip = gr.Audio(label="تکهٔ صدا", type="filepath", interactive=False, autoplay=True)
                        cand = gr.Dropdown(label="جایگزین", choices=[], allow_custom_value=True,
                                           info="انتخاب کنید یا بنویسید")
                        with gr.Row():
                            apply_btn = gr.Button("اعمال روی متن", variant="primary")
                            ignore_btn = gr.Button("درست است")
                            llm_btn = gr.Button("گزینه‌های Claude")
                        with gr.Accordion("پرامپت برای ChatGPT / Claude / Gemini", open=False):
                            ai_btn = gr.Button("ساخت پرامپت")
                            ai_box = gr.Textbox(label="این متن را در یک چت بچسبانید", lines=8,
                                                interactive=False, rtl=True, show_copy_button=True)
                    with gr.Tab("✍️ اصلاح املا"):
                        engine = gr.Radio(
                            [("قواعد آفلاین (رایگان)", "rules"),
                             ("قواعد + Claude (اینترنت و کلید API)", "claude")],
                            value="rules", label="روش")
                        with gr.Row():
                            tone = gr.Radio([("حفظ لحن", "keep"), ("رسمی", "formal")],
                                            value="keep", label="لحن (فقط Claude)")
                            api_key = gr.Textbox(label="کلید API", type="password",
                                                 placeholder="sk-ant-... (ذخیره نمی‌شود)")
                        fix_btn = gr.Button("اصلاح متن", variant="primary")
                        fixed = gr.Textbox(label="متن اصلاح‌شده", lines=10, interactive=True, rtl=True,
                                           show_copy_button=True)
                        diff = gr.HTML(label="تغییرات")
                        fix_msg = gr.Markdown()
        go.click(process, [files, model, device, mode, digits, timestamps, want_srt, enhance, hotwords, pause_punct, profile],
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
