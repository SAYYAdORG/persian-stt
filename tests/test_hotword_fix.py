import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from asr.hotword_fix import fix_hotwords

HW = ["حمید", "کابینتی", "گلست‌بورد", "دیوارپوش"]


def W(word, p):
    return (word, 0.0, 1.0, p)


def test_fixes_low_prob_near_word():
    t, ch = fix_hotwords("عمید سلام کابیلتی", [W("عمید", 0.2), W("سلام", 0.9), W("کابیلتی", 0.3)], HW)
    assert t == "حمید سلام کابینتی" and len(ch) == 2


def test_keeps_confident_word():
    t, ch = fix_hotwords("عمید آمد", [W("عمید", 0.9)], HW)
    assert t == "عمید آمد" and ch == []


def test_exact_word_untouched_and_far_word_untouched():
    t, ch = fix_hotwords("حمید میز", [W("حمید", 0.1), W("میز", 0.1)], HW)
    assert t == "حمید میز" and ch == []


def test_zwnj_hotword():
    t, ch = fix_hotwords("گلست بورد", [W("گلستبورد", 0.2)], HW)  # غیرمنطبق در متن: بدون تغییر
    assert t == "گلست بورد"
