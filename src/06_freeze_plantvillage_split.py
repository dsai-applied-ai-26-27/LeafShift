"""Freeze the PlantVillage grouped train/validation split (seed 42)."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED = PROJECT_ROOT / "data" / "processed"
SEED = 42
VAL_FRACTION = 0.20

CLASSES = [
    ("Tomato___healthy", "Tomato healthy"),
    ("Tomato___Bacterial_spot", "Tomato bacterial spot"),
    ("Tomato___Early_blight", "Tomato early blight"),
    ("Tomato___Late_blight", "Tomato late blight"),
    ("Tomato___Leaf_Mold", "Tomato leaf mold"),
    ("Tomato___Septoria_leaf_spot", "Tomato Septoria leaf spot"),
    ("Tomato___Tomato_mosaic_virus", "Tomato mosaic virus"),
    ("Tomato___Tomato_Yellow_Leaf_Curl_Virus", "Tomato yellow leaf curl virus"),
    ("Potato___Early_blight", "Potato early blight"),
    ("Potato___Late_blight", "Potato late blight"),
]
CLASS_NAME = dict(CLASSES)
MOSAIC = "Tomato___Tomato_mosaic_virus"


def main() -> None:
    rows = list(csv.DictReader(open(PROCESSED / "03_plantvillage_leaf_groups.csv", encoding="utf-8-sig")))
    retained = [r for r in rows if r["action"] == "retain"]

    units: dict[tuple[str, str], int] = defaultdict(int)
    for r in retained:
        units[(r["class_folder"], r["split_group_id"])] += 1

    by_class: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for (cls, gid), n in sorted(units.items()):
        by_class[cls].append((gid, n))

    rng = np.random.default_rng(SEED)
    val_units: set[tuple[str, str]] = set()
    per_class = []
    for cls, _name in CLASSES:
        groups = by_class[cls]
        total = sum(n for _gid, n in groups)
        if cls == MOSAIC:
            per_class.append({"class_folder": cls, "shared_class": CLASS_NAME[cls],
                              "images": total, "train": total, "validation": 0, "validation_units": 0})
            continue
        target = round(VAL_FRACTION * total)
        count = 0
        added = 0
        for i in rng.permutation(len(groups)):
            gid, n = groups[i]
            if count + n <= target:
                val_units.add((cls, gid))
                count += n
                added += 1
        per_class.append({"class_folder": cls, "shared_class": CLASS_NAME[cls],
                          "images": total, "train": total - count, "validation": count,
                          "validation_units": added})

    out_rows = []
    for r in retained:
        split = "validation" if (r["class_folder"], r["split_group_id"]) in val_units else "train"
        out_rows.append({"image_path": r["image_path"], "class_folder": r["class_folder"],
                         "shared_class": CLASS_NAME[r["class_folder"]],
                         "split_group_id": r["split_group_id"], "split": split})
    class_order = {cls: i for i, (cls, _n) in enumerate(CLASSES)}
    out_rows.sort(key=lambda r: (class_order[r["class_folder"]], r["image_path"]))

    sides: dict[tuple[str, str], set[str]] = defaultdict(set)
    for r in out_rows:
        sides[(r["class_folder"], r["split_group_id"])].add(r["split"])
    assert all(len(v) == 1 for v in sides.values()), "a group is on both sides"
    assert all(r["split"] == "train" for r in out_rows if r["class_folder"] == MOSAIC)
    assert len(out_rows) == len(retained)

    with open(PROCESSED / "06_plantvillage_frozen_split.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["image_path", "class_folder", "shared_class", "split_group_id", "split"])
        w.writeheader()
        w.writerows(out_rows)

    summary = {
        "seed": SEED,
        "validation_target_fraction_per_class": VAL_FRACTION,
        "unit": "class-scoped split group (class_folder, split_group_id)",
        "rule": "Groups shuffled per class with seed 42 are added to validation while they fit within the 20% class target. Groups that do not fit stay in training. All mosaic virus photos (one group) stay in training.",
        "mosaic_virus": "all train; validation has 9 classes; in-domain mosaic score unavailable",
        "images": len(out_rows),
        "train": sum(1 for r in out_rows if r["split"] == "train"),
        "validation": sum(1 for r in out_rows if r["split"] == "validation"),
        "groups": len(sides),
        "per_class": per_class,
        "split_file": "data/processed/06_plantvillage_frozen_split.csv",
        "script": "src/06_freeze_plantvillage_split.py",
    }
    with open(PROCESSED / "06_plantvillage_split_summary.json", "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, sort_keys=True)
        fh.write("\n")

    print(f"images={summary['images']} train={summary['train']} validation={summary['validation']} groups={summary['groups']}")
    for e in per_class:
        print(f"{e['shared_class']}: train={e['train']} validation={e['validation']}")


if __name__ == "__main__":
    main()
