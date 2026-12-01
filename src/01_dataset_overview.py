"""Count photos in the 10 classes and write 01_dataset_overview.csv."""

from __future__ import annotations

import csv
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA = PROJECT_ROOT / "data"
PV_ROOT = DATA / "PlantVillage-Dataset" / "raw" / "color"
PD_ROOT = DATA / "PlantDoc-Dataset"
PROCESSED = DATA / "processed"

# Class order used in every table.
CLASSES = [
    {"name": "Tomato healthy", "pv": "Tomato___healthy", "pd": "Tomato leaf"},
    {"name": "Tomato bacterial spot", "pv": "Tomato___Bacterial_spot", "pd": "Tomato leaf bacterial spot"},
    {"name": "Tomato early blight", "pv": "Tomato___Early_blight", "pd": "Tomato Early blight leaf"},
    {"name": "Tomato late blight", "pv": "Tomato___Late_blight", "pd": "Tomato leaf late blight"},
    {"name": "Tomato leaf mold", "pv": "Tomato___Leaf_Mold", "pd": "Tomato mold leaf"},
    {"name": "Tomato Septoria leaf spot", "pv": "Tomato___Septoria_leaf_spot", "pd": "Tomato Septoria leaf spot"},
    {"name": "Tomato mosaic virus", "pv": "Tomato___Tomato_mosaic_virus", "pd": "Tomato leaf mosaic virus"},
    {"name": "Tomato yellow leaf curl virus", "pv": "Tomato___Tomato_Yellow_Leaf_Curl_Virus", "pd": "Tomato leaf yellow virus"},
    {"name": "Potato early blight", "pv": "Potato___Early_blight", "pd": "Potato leaf early blight"},
    {"name": "Potato late blight", "pv": "Potato___Late_blight", "pd": "Potato leaf late blight"},
]

PV_CLASSES = [item["pv"] for item in CLASSES]
PV_TO_NAME = {item["pv"]: item["name"] for item in CLASSES}
PD_TO_NAME = {item["pd"]: item["name"] for item in CLASSES}

EXPECTED = {
    "pv_images": 17080,
    "pd_images": 966,
    "pd_test_raw": 85,
}


def size_record(path: Path) -> dict:
    """Get the width and height of one photo."""
    try:
        with Image.open(path) as image:
            image.load()
            width, height = image.size
        return {"path": str(path), "width": width, "height": height, "error": ""}
    except Exception as exc:  # noqa: BLE001 - record any photo that fails to open
        return {"path": str(path), "width": None, "height": None, "error": repr(exc)[:120]}


def median(values: list[int]) -> int | float:
    ordered = sorted(values)
    count = len(ordered)
    if count == 0:
        raise ValueError("median() requires at least one value")
    middle = count // 2
    if count % 2:
        return ordered[middle]
    average = (ordered[middle - 1] + ordered[middle]) / 2
    return int(average) if average.is_integer() else average


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def folder_quality(paths: list[Path]) -> dict:
    with ThreadPoolExecutor(max_workers=8) as pool:
        records = list(pool.map(size_record, paths))
    good = [record for record in records if record["width"]]
    widths = [record["width"] for record in good]
    heights = [record["height"] for record in good]
    return {
        "images": len(paths),
        "unreadable": len(records) - len(good),
        "min_width": min(widths) if widths else 0,
        "median_width": median(widths) if widths else 0,
        "max_width": max(widths) if widths else 0,
        "min_height": min(heights) if heights else 0,
        "median_height": median(heights) if heights else 0,
        "max_height": max(heights) if heights else 0,
        "under_224": sum(1 for record in good if min(record["width"], record["height"]) < 224),
    }


def main() -> None:
    rows: list[dict] = []

    for folder in PV_CLASSES:
        paths = sorted(p for p in (PV_ROOT / folder).glob("*") if p.is_file())
        quality = folder_quality(paths)
        assert quality["unreadable"] == 0, f"unreadable PlantVillage file in {folder}"
        rows.append(
            {
                "dataset": "PlantVillage",
                "split": "color",
                "class_folder": folder,
                "shared_class": PV_TO_NAME[folder],
                **quality,
            }
        )

    for split in ("train", "test"):
        for folder in sorted(p.name for p in (PD_ROOT / split).iterdir() if p.is_dir()):
            paths = sorted(p for p in (PD_ROOT / split / folder).glob("*") if p.is_file())
            quality = folder_quality(paths)
            assert quality["unreadable"] == 0, f"unreadable PlantDoc file in {split}/{folder}"
            rows.append(
                {
                    "dataset": "PlantDoc",
                    "split": split,
                    "class_folder": folder,
                    "shared_class": PD_TO_NAME.get(folder, ""),
                    **quality,
                }
            )

    columns = [
        "dataset",
        "split",
        "class_folder",
        "shared_class",
        "images",
        "unreadable",
        "min_width",
        "median_width",
        "max_width",
        "min_height",
        "median_height",
        "max_height",
        "under_224",
    ]
    write_csv(PROCESSED / "01_dataset_overview.csv", columns, rows)

    pv_rows = [row for row in rows if row["dataset"] == "PlantVillage"]
    pd_shared = [row for row in rows if row["dataset"] == "PlantDoc" and row["shared_class"]]
    pd_test = [row for row in pd_shared if row["split"] == "test"]

    pv_total = sum(row["images"] for row in pv_rows)
    pd_total = sum(row["images"] for row in pd_shared)
    test_total = sum(row["images"] for row in pd_test)
    assert pv_total == EXPECTED["pv_images"], f"PlantVillage total {pv_total}"
    assert pd_total == EXPECTED["pd_images"], f"PlantDoc shared total {pd_total}"
    assert test_total == EXPECTED["pd_test_raw"], f"PlantDoc test total {test_total}"
    assert all(row["unreadable"] == 0 for row in rows), "unreadable images found"

    print("PlantVillage 10 classes:", pv_total, "images, all readable")
    print("PlantDoc 10 classes:", pd_total, "images,", test_total, "in the official test folder")
    print("PlantDoc all folders:", sum(row["images"] for row in rows if row["dataset"] == "PlantDoc"))
    print("Rows written:", len(rows))
    print("Smallest PlantDoc side:", min(row["min_width"] for row in pd_shared), "px")
    print("PlantDoc images under 224 px on one side:", sum(row["under_224"] for row in pd_shared))


if __name__ == "__main__":
    main()
