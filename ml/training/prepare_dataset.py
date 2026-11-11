"""Dataset import / preparation utility.

    python -m ml.training.prepare_dataset                 # validate + prepare data/original -> data/processed
    python -m ml.training.prepare_dataset --validate-only # only report problems, write nothing

Reads YOLO-format data from data/original/images + data/original/labels (never modifies it),
validates it, splits train/val/test and writes data/processed + dataset.yaml + a dataset report.
Class mapping comes from configs/classes.json (index == class_id in your label files).
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
IMG_EXT = {".jpg", ".jpeg", ".png"}


@dataclass
class Report:
    images_found: int = 0
    labels_found: int = 0
    valid_pairs: int = 0
    missing_labels: list[str] = field(default_factory=list)
    orphan_labels: list[str] = field(default_factory=list)
    corrupt_images: list[str] = field(default_factory=list)
    bad_label_files: dict[str, list[str]] = field(default_factory=dict)
    class_counts: Counter = field(default_factory=Counter)
    empty_label_images: int = 0
    split_counts: dict[str, int] = field(default_factory=dict)

    @property
    def errors(self) -> int:
        return len(self.corrupt_images) + len(self.bad_label_files)


def load_classes(classes_file: Path) -> list[str]:
    data = json.loads(classes_file.read_text(encoding="utf-8"))["classes"]
    data = sorted(data, key=lambda c: c["id"])
    if [c["id"] for c in data] != list(range(len(data))):
        raise SystemExit("configs/classes.json: class ids must be 0..N-1 without gaps.")
    return [c["name"] for c in data]


def check_label(path: Path, n_classes: int) -> tuple[list[str], list[int]]:
    """Return (problems, class_ids) for one YOLO label file: `class_id cx cy w h` (normalised 0..1)."""
    problems, ids = [], []
    for ln, raw in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != 5:
            problems.append(f"line {ln}: expected 5 values (class_id cx cy w h), got {len(parts)}")
            continue
        try:
            cid = int(parts[0])
            vals = [float(v) for v in parts[1:]]
        except ValueError:
            problems.append(f"line {ln}: non-numeric value")
            continue
        if not 0 <= cid < n_classes:
            problems.append(f"line {ln}: class id {cid} outside 0..{n_classes - 1} (check configs/classes.json)")
        if any(v < 0 or v > 1 for v in vals):
            problems.append(f"line {ln}: coordinates must be normalised to 0..1 (found pixel values?)")
        if vals[2] <= 0 or vals[3] <= 0:
            problems.append(f"line {ln}: width/height must be > 0")
        ids.append(cid)
    return problems, ids


def image_ok(path: Path) -> bool:
    try:
        with Image.open(path) as im:
            im.verify()
        return True
    except Exception:  # noqa: BLE001
        return False


def scan(source: Path, classes: list[str]) -> tuple[Report, list[tuple[Path, Path]]]:
    img_dir, lbl_dir = source / "images", source / "labels"
    rep = Report()
    if not img_dir.is_dir() or not lbl_dir.is_dir():
        raise SystemExit(f"Expected {img_dir} and {lbl_dir}. See docs/ORIGINAL_DATA_SETUP.md")
    images = sorted(p for p in img_dir.rglob("*") if p.suffix.lower() in IMG_EXT)
    labels = {p.stem: p for p in lbl_dir.rglob("*.txt")}
    rep.images_found, rep.labels_found = len(images), len(labels)
    stems = {p.stem for p in images}
    rep.orphan_labels = sorted(s for s in labels if s not in stems)
    pairs = []
    for img in images:
        if not image_ok(img):
            rep.corrupt_images.append(img.name)
            continue
        lbl = labels.get(img.stem)
        if lbl is None:
            rep.missing_labels.append(img.name)
            continue
        problems, ids = check_label(lbl, len(classes))
        if problems:
            rep.bad_label_files[lbl.name] = problems
            continue
        if not ids:
            rep.empty_label_images += 1
        rep.class_counts.update(ids)
        pairs.append((img, lbl))
    rep.valid_pairs = len(pairs)
    return rep, pairs


def split(pairs, ratios, seed):
    rng = random.Random(seed)
    items = pairs[:]
    rng.shuffle(items)
    n = len(items)
    n_train = int(n * ratios[0])
    n_val = int(n * ratios[1])
    return {"train": items[:n_train], "val": items[n_train:n_train + n_val], "test": items[n_train + n_val:]}


def write_outputs(out: Path, splits, classes, rep: Report, source: Path):
    for s in ("train", "val", "test"):
        (out / "images" / s).mkdir(parents=True, exist_ok=True)
        (out / "labels" / s).mkdir(parents=True, exist_ok=True)
        for img, lbl in splits[s]:
            shutil.copy2(img, out / "images" / s / img.name)
            shutil.copy2(lbl, out / "labels" / s / (img.stem + ".txt"))
        rep.split_counts[s] = len(splits[s])
    names = "\n".join(f"  {i}: {n}" for i, n in enumerate(classes))
    (out / "dataset.yaml").write_text(
        f"# generated by ml.training.prepare_dataset\npath: {out.as_posix()}\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n{names}\n",
        encoding="utf-8")
    (out / "dataset_report.json").write_text(json.dumps(report_dict(rep, classes, source), indent=2), encoding="utf-8")


def report_dict(rep: Report, classes, source: Path) -> dict:
    return {"source": str(source), "images_found": rep.images_found, "labels_found": rep.labels_found,
            "valid_pairs": rep.valid_pairs, "missing_labels": rep.missing_labels, "orphan_labels": rep.orphan_labels,
            "corrupt_images": rep.corrupt_images, "bad_label_files": rep.bad_label_files,
            "empty_label_images": rep.empty_label_images, "split_counts": rep.split_counts,
            "class_distribution": {classes[i]: rep.class_counts.get(i, 0) for i in range(len(classes))}}


def print_report(rep: Report, classes):
    print(f"\nImages found:         {rep.images_found}\nLabel files found:    {rep.labels_found}\nValid image/label pairs: {rep.valid_pairs}")
    print(f"Missing labels:       {len(rep.missing_labels)}\nOrphan labels:        {len(rep.orphan_labels)}\nCorrupt images:       {len(rep.corrupt_images)}\nInvalid label files:  {len(rep.bad_label_files)}")
    for n, probs in list(rep.bad_label_files.items())[:5]:
        print(f"  - {n}: {probs[0]}")
    print("\nClass distribution (annotations):")
    for i, n in enumerate(classes):
        print(f"  {i} {n:<16} {rep.class_counts.get(i, 0)}")
    if rep.split_counts:
        print("\nSplit:", rep.split_counts)


def prepare(source: Path, out: Path, classes_file: Path, ratios=(0.7, 0.2, 0.1), seed=42, validate_only=False,
            strict=False) -> Report:
    classes = load_classes(classes_file)
    rep, pairs = scan(source, classes)
    print_report(rep, classes)
    if strict and rep.errors:
        raise SystemExit("Validation errors found and --strict was set. Nothing written.")
    if validate_only:
        return rep
    if not pairs:
        raise SystemExit("No valid image/label pairs. Nothing written.")
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} is not empty. Remove it or pass --out to a new folder (processed data is never overwritten silently).")
    write_outputs(out, split(pairs, ratios, seed), classes, rep, source)
    print(f"\nProcessed dataset written to {out}\nDataset config: {out / 'dataset.yaml'}\nReport:         {out / 'dataset_report.json'}")
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", type=Path, default=ROOT / "data" / "original")
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "processed")
    ap.add_argument("--classes-file", type=Path, default=ROOT / "configs" / "classes.json")
    ap.add_argument("--ratios", type=float, nargs=3, default=(0.7, 0.2, 0.1), metavar=("TRAIN", "VAL", "TEST"))
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--validate-only", action="store_true")
    ap.add_argument("--strict", action="store_true", help="abort if any corrupt image / invalid label is found")
    a = ap.parse_args(argv)
    if abs(sum(a.ratios) - 1) > 1e-6:
        raise SystemExit("Ratios must sum to 1.")
    prepare(a.source, a.out, a.classes_file, tuple(a.ratios), a.seed, a.validate_only, a.strict)
    return 0


if __name__ == "__main__":
    sys.exit(main())
