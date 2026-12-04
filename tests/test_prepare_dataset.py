from training.prepare_dataset import build


def test_split_no_leak(tmp_path):
    (tmp_path / "audio").mkdir(); (tmp_path / "references").mkdir()
    for i in range(20):
        (tmp_path / "audio" / f"f{i}.wav").write_bytes(b"x")
        (tmp_path / "references" / f"f{i}.txt").write_text("سلام، دنیا", encoding="utf-8")
    parts = build(tmp_path, 0.1, 0.1)
    ids = [{r["id"] for r in v} for v in parts.values()]
    assert sum(len(x) for x in ids) == 20 and not (ids[0] & ids[1]) and not (ids[0] & ids[2])
    assert parts["train"][0]["text"] == "سلام دنیا" and parts["test"] and parts["val"]
