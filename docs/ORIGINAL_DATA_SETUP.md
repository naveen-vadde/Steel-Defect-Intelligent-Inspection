# Original data setup

Your own dataset lives **only** in `data/original/` (git-ignored). Demo data lives in `data/demo/`. They are never mixed.

```
data/original/
├── images/   <- all your .jpg / .jpeg / .png images (sub-folders are fine)
├── labels/   <- one .txt per image, same file name (image_001.jpg -> image_001.txt)
├── train/ val/ test/   <- OPTIONAL, unused by default (see "Splits")
└── metadata/           <- optional notes (source, licence, capture setup)
```

## Label format (YOLO)
One line per defect, values normalised to 0..1 relative to image width/height:

```
class_id center_x center_y width height
```
Example: `1 0.512 0.430 0.120 0.085`. An empty `.txt` means "no defects" (a valid background image).

## Class mapping
`configs/classes.json` is the single place that defines the mapping. The default is:

| id | name |
|---|---|
| 0 | crazing |
| 1 | inclusion |
| 2 | patches |
| 3 | pitted_surface |
| 4 | rolled-in_scale |
| 5 | scratches |

**This mapping is an assumption. Verify it against your dataset.** If your labels use a different order, edit the `id` values (and add/remove classes) in `configs/classes.json` *before* running the preparation script. The same file drives the API, UI, dashboard and reports.

## Splits
Give the preparation script all images/labels in `images/` and `labels/`; it creates the train/val/test split (default 70/20/10, seed 42, `--ratios` and `--seed` to change). If you already have your own split, put everything into `images/` + `labels/` anyway and tell the script your ratios, or train directly with your own `dataset.yaml`.

## Run
```bash
python -m ml.training.prepare_dataset --validate-only   # report only, writes nothing
python -m ml.training.prepare_dataset                   # validate + write data/processed/
```
It finds images and labels, reports missing labels, orphan labels, corrupt images, invalid class IDs and bad coordinates, prints the class distribution, splits, writes `data/processed/{images,labels}/{train,val,test}`, `dataset.yaml` and `dataset_report.json`. Original files are copied, never modified. It refuses to write into a non-empty `data/processed/`.

## Switching the app to your data
```
DATA_MODE=research
DATA_ROOT=./data/original        # or an absolute path, e.g. D:/datasets/steel-defects
```
Each mode has its own database (`storage/<mode>.db`) and upload folder, so demo records never appear next to research records.
