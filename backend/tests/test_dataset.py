import json
from pathlib import Path

from PIL import Image

from ml.training.prepare_dataset import check_label, prepare

CLASSES = Path(__file__).resolve().parents[2] / "configs" / "classes.json"


def _make(src: Path, n=10):
    (src / "images").mkdir(parents=True); (src / "labels").mkdir()
    for i in range(n):
        Image.new("RGB", (64, 64), (i * 10, 50, 50)).save(src / "images" / f"a{i}.jpg")
        (src / "labels" / f"a{i}.txt").write_text("1 0.5 0.5 0.2 0.2\n")


def test_check_label_detects_problems(tmp_path):
    f = tmp_path / "x.txt"
    f.write_text("9 0.5 0.5 0.2 0.2\n1 50 50 10 10\n1 0.5 0.5\n")
    probs, _ = check_label(f, 6)
    assert len(probs) == 3


def test_prepare_splits_and_never_touches_original(tmp_path):
    src, out = tmp_path / "orig", tmp_path / "proc"
    _make(src)
    (src / "images" / "missing.jpg").write_bytes(b"")  # corrupt + no label
    (src / "labels" / "orphan.txt").write_text("0 0.5 0.5 0.1 0.1")
    before = sorted(p.name for p in src.rglob("*"))
    rep = prepare(src, out, CLASSES)
    assert sorted(p.name for p in src.rglob("*")) == before
    assert rep.valid_pairs == 10 and rep.corrupt_images == ["missing.jpg"] and rep.orphan_labels == ["orphan"]
    assert sum(rep.split_counts.values()) == 10 and (out / "dataset.yaml").exists()
    report = json.loads((out / "dataset_report.json").read_text())
    assert report["class_distribution"]["inclusion"] == 10


def test_prepare_refuses_non_empty_output(tmp_path):
    import pytest
    src, out = tmp_path / "o", tmp_path / "p"
    _make(src); out.mkdir(); (out / "x").write_text("1")
    with pytest.raises(SystemExit):
        prepare(src, out, CLASSES)
