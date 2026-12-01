"""Join the checks into the final class table."""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA = PROJECT_ROOT / "data"
PROCESSED = DATA / "processed"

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

EXPECTED = {
    "pv_images": 17080,
    "pv_retained": 17066,
    "pd_images": 966,
    "pd_retained": 868,
}

AUDITED_COMMITS = {
    "plantvillage": "7f7ecc7e1eaca78107e3affe7cb5abd9427e139a",
    "plantdoc": "5467f6012d78d1c446145d5f582da6096f852ae8",
    "leafmaps": "97664b03183427f3190489764e5f1c2929cd25ac",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with open(path, newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def load_json(name: str) -> dict:
    with open(PROCESSED / name, encoding="utf-8") as handle:
        return json.load(handle)


def main() -> None:
    overview = read_csv(PROCESSED / "01_dataset_overview.csv")
    exclusions = read_csv(PROCESSED / "02_plantvillage_exclusions.csv")
    leaf_groups = read_csv(PROCESSED / "03_plantvillage_leaf_groups.csv")
    manifest = read_csv(PROCESSED / "04_plantdoc_clean_manifest.csv")

    pv_before: Counter[str] = Counter()
    for row in overview:
        if row["dataset"] == "PlantVillage":
            pv_before[row["class_folder"]] += int(row["images"])
    pv_removed = Counter(row["class_folder"] for row in exclusions)
    pv_after = Counter(row["class_folder"] for row in leaf_groups if row["action"] == "retain")
    pd_before: Counter[str] = Counter()
    for row in overview:
        if row["dataset"] == "PlantDoc" and row["shared_class"]:
            pd_before[row["class_folder"]] += int(row["images"])
    pd_after = Counter(row["class_folder"] for row in manifest)

    rows = []
    for item in CLASSES:
        pv_folder = item["pv"]
        pd_folder = item["pd"]
        leaf_subset = [row for row in leaf_groups if row["class_folder"] == pv_folder]
        rows.append(
            {
                "shared_class": item["name"],
                "plantvillage_folder": pv_folder,
                "plantdoc_folder": pd_folder,
                "plantvillage_before": pv_before[pv_folder],
                "plantvillage_removed": pv_removed[pv_folder],
                "plantvillage_after": pv_after[pv_folder],
                "plantdoc_before": pd_before[pd_folder],
                "plantdoc_removed": pd_before[pd_folder] - pd_after[pd_folder],
                "plantdoc_after": pd_after[pd_folder],
                "plantvillage_without_leaf_id": sum(1 for row in leaf_subset if not row["leaf_id"]),
                "plantvillage_split_groups": len({row["split_group_id"] for row in leaf_subset}),
            }
        )

    columns = [
        "shared_class",
        "plantvillage_folder",
        "plantdoc_folder",
        "plantvillage_before",
        "plantvillage_removed",
        "plantvillage_after",
        "plantdoc_before",
        "plantdoc_removed",
        "plantdoc_after",
        "plantvillage_without_leaf_id",
        "plantvillage_split_groups",
    ]
    write_csv(PROCESSED / "05_class_mapping.csv", columns, rows)

    totals = {column: sum(row[column] for row in rows) for column in columns[3:]}
    assert totals["plantvillage_before"] == EXPECTED["pv_images"], "PlantVillage before"
    assert totals["plantvillage_removed"] == EXPECTED["pv_images"] - EXPECTED["pv_retained"], "PlantVillage removed"
    assert totals["plantvillage_after"] == EXPECTED["pv_retained"], "PlantVillage after"
    assert totals["plantdoc_before"] == EXPECTED["pd_images"], "PlantDoc before"
    assert totals["plantdoc_removed"] == EXPECTED["pd_images"] - EXPECTED["pd_retained"], "PlantDoc removed"
    assert totals["plantdoc_after"] == EXPECTED["pd_retained"], "PlantDoc after"
    assert totals["plantvillage_without_leaf_id"] == 4306, "images without leaf ID"
    assert totals["plantvillage_split_groups"] == 3364, "class-scoped split groups"

    duplicate_summary = load_json("02_plantvillage_duplicate_summary.json")
    leaf_summary = load_json("03_leafmap_summary.json")
    plantdoc_summary = load_json("04_plantdoc_summary.json")

    summary = {
        "audited_commits": AUDITED_COMMITS,
        "counts": {
            "plantvillage_raw": totals["plantvillage_before"],
            "plantvillage_removed": totals["plantvillage_removed"],
            "plantvillage_retained": totals["plantvillage_after"],
            "plantdoc_raw": totals["plantdoc_before"],
            "plantdoc_removed": totals["plantdoc_removed"],
            "plantdoc_retained": totals["plantdoc_after"],
            "plantdoc_test_raw": plantdoc_summary["test_raw"],
            "plantdoc_test_retained": plantdoc_summary["retained_test"],
        },
        "plantvillage_duplicates": duplicate_summary,
        "leaf_grouping": leaf_summary,
        "plantdoc_cleaning": plantdoc_summary,
        "files": {
            "dataset_overview": "data/processed/01_dataset_overview.csv",
            "plantvillage_exclusions": "data/processed/02_plantvillage_exclusions.csv",
            "plantvillage_leaf_groups": "data/processed/03_plantvillage_leaf_groups.csv",
            "plantdoc_review": "data/processed/04_plantdoc_review.csv",
            "plantdoc_manifest": "data/processed/04_plantdoc_clean_manifest.csv",
            "class_mapping": "data/processed/05_class_mapping.csv",
        },
    }
    write_json(PROCESSED / "05_week7_audit_summary.json", summary)

    header = f"{'Class':34s} {'PV raw':>7s} {'PV kept':>7s} {'PD raw':>6s} {'PD kept':>7s}"
    print(header)
    print("-" * len(header))
    for row in rows:
        print(
            f"{row['shared_class']:34s} {row['plantvillage_before']:7d} "
            f"{row['plantvillage_after']:7d} {row['plantdoc_before']:6d} {row['plantdoc_after']:7d}"
        )
    print("-" * len(header))
    print(
        f"{'Total':34s} {totals['plantvillage_before']:7d} {totals['plantvillage_after']:7d} "
        f"{totals['plantdoc_before']:6d} {totals['plantdoc_after']:7d}"
    )
    print("Images without a leaf ID:", totals["plantvillage_without_leaf_id"])
    print("Class-scoped split groups:", totals["plantvillage_split_groups"], "| unique IDs:", leaf_summary["unique_split_groups"])


if __name__ == "__main__":
    main()
