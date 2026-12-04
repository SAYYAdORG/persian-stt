from evaluation.normalize import normalize, raw


def test_arabic_letters_and_digits():
    assert normalize("كتاب ۱۲۳ ي") == "کتاب 123 ی"


def test_punct_diacritics_zwnj():
    assert normalize("می‌روم، بله!") == "می روم بله"
    assert normalize("سَلام") == "سلام"


def test_raw_keeps_punct():
    assert raw("  سلام،   دنیا ") == "سلام، دنیا"
