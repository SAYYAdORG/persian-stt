from evaluation.metrics import align_counts, wer, cer


def test_sub_del_ins():
    s = align_counts("a b c d".split(), "a x c d e".split())
    assert (s.sub, s.dele, s.ins) == (1, 0, 1)
    assert align_counts("a b".split(), ["a"]).dele == 1


def test_wer_normalized_vs_raw():
    ref, hyp = "سلام، دنیا", "سلام دنیا"
    assert wer(ref, hyp, True).rate == 0.0
    assert wer(ref, hyp, False).rate > 0.0   # raw: «سلام،» ≠ «سلام»


def test_cer_zero():
    assert cer("كتاب", "کتاب").rate == 0.0
