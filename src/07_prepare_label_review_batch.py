"""Prepare blind label-review batch 1, or score agreement when the sheet is filled."""

from __future__ import annotations

import csv
import json
import shutil
from collections import Counter
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED = PROJECT_ROOT / "data" / "processed"
PD_ROOT = PROJECT_ROOT / "data" / "PlantDoc-Dataset"
REVIEW_DIR = PROJECT_ROOT / "data" / "label_review_batch1"
SHEET = PROCESSED / "04_plantdoc_label_review_batch1.csv"
KEY = PROCESSED / "04_plantdoc_label_review_batch1_key.csv"
SUMMARY = PROCESSED / "04_plantdoc_label_review_batch1_summary.json"
SEED = 42
PER_CLASS = 5
OUTCOMES = ["correct", "wrong", "unusable"]

PD_CLASSES = [
    "Tomato leaf", "Tomato leaf bacterial spot", "Tomato Early blight leaf",
    "Tomato leaf late blight", "Tomato mold leaf", "Tomato Septoria leaf spot",
    "Tomato leaf mosaic virus", "Tomato leaf yellow virus",
    "Potato leaf early blight", "Potato leaf late blight",
]


def kappa(a: list[str], b: list[str]) -> float:
    n = len(a)
    agree = sum(1 for x, y in zip(a, b) if x == y)
    po = agree / n
    pe = 0.0
    for c in OUTCOMES:
        pe += (a.count(c) / n) * (b.count(c) / n)
    return 1.0 if pe == 1.0 else (po - pe) / (1.0 - pe)


def score_agreement() -> None:
    rows = list(csv.DictReader(open(SHEET, encoding="utf-8-sig")))
    a, b, bad = [], [], []
    for r in rows:
        x, y = r["reviewer1_outcome"].strip().lower(), r["reviewer2_outcome"].strip().lower()
        if x or y:
            if x in OUTCOMES and y in OUTCOMES:
                a.append(x)
                b.append(y)
            else:
                bad.append(r["review_id"])
    result = {"reviewed_pairs": len(a), "invalid_or_partial": bad}
    if a:
        result["percent_agreement"] = round(sum(1 for x, y in zip(a, b) if x == y) / len(a), 4)
        result["cohen_kappa"] = round(kappa(a, b), 4)
        result["kappa_below_0_40"] = result["cohen_kappa"] < 0.40
    if SUMMARY.exists():
        summary = json.load(open(SUMMARY, encoding="utf-8"))
    else:
        summary = {"batch_size": len(rows), "seed": SEED, "outcomes": OUTCOMES}
    summary["agreement"] = result
    with open(SUMMARY, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, sort_keys=True)
        fh.write("\n")
    print("agreement:", json.dumps(result, sort_keys=True))
    if not a:
        print("No completed reviewer pairs yet. Agreement is pending human review.")


def prepare() -> None:
    manifest = list(csv.DictReader(open(PROCESSED / "04_plantdoc_clean_manifest.csv", encoding="utf-8-sig")))
    rng = np.random.default_rng(SEED)
    picked = []
    for cls in PD_CLASSES:
        rows = sorted([r for r in manifest if r["class_folder"] == cls], key=lambda r: r["windows_path"])
        for i in rng.permutation(len(rows))[:PER_CLASS]:
            picked.append(rows[i])
    order = rng.permutation(len(picked))
    picked = [picked[i] for i in order]

    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    sheet_rows, key_rows = [], []
    for n, r in enumerate(picked, start=1):
        rid = f"LR-{n:03d}"
        fname = f"{rid}.jpg"
        shutil.copy2(PD_ROOT / r["windows_path"], REVIEW_DIR / fname)
        sheet_rows.append({"review_id": rid, "file": fname, "reviewer1_outcome": "",
                           "reviewer2_outcome": "", "adjudicated_outcome": "", "notes": ""})
        key_rows.append({"review_id": rid, "file": fname, "original_path": r["original_path"],
                         "windows_path": r["windows_path"], "class_folder": r["class_folder"]})

    with open(SHEET, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(sheet_rows[0]))
        w.writeheader()
        w.writerows(sheet_rows)
    with open(KEY, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(key_rows[0]))
        w.writeheader()
        w.writerows(key_rows)

    summary = {
        "seed": SEED,
        "batch_size": len(sheet_rows),
        "per_class_selected": PER_CLASS,
        "classes": len(PD_CLASSES),
        "reviewers": "Armin Memisevic and Muhammed Pasic, independently and blind to the original labels",
        "adjudicator": "Emin Hadziabdic",
        "outcomes": OUTCOMES,
        "agreement": {"reviewed_pairs": 0, "status": "pending human review"},
        "sheet": "data/processed/04_plantdoc_label_review_batch1.csv",
        "key_file_coordinator_only": "data/processed/04_plantdoc_label_review_batch1_key.csv",
        "images_dir": "data/label_review_batch1/",
    }
    with open(SUMMARY, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, sort_keys=True)
        fh.write("\n")
    print(f"prepared {len(sheet_rows)} blinded photos in {REVIEW_DIR} (5 per class, seed {SEED})")
    print(f"sheet={SHEET.name} key={KEY.name} (keep the key away from reviewers)")


if __name__ == "__main__":
    if SHEET.exists():
        score_agreement()
    else:
        prepare()
