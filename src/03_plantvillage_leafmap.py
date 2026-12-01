"""Group photos by leaf so the same leaf stays on one side of the split."""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA = PROJECT_ROOT / "data"
PV_ROOT = DATA / "PlantVillage-Dataset" / "raw" / "color"
LEAFMAP_ROOT = DATA / "leafmaps" / "leaf_grouping" / "filtered_leafmaps"
PROCESSED = DATA / "processed"

CLASSES = [
    {"name": "Tomato healthy", "pv": "Tomato___healthy"},
    {"name": "Tomato bacterial spot", "pv": "Tomato___Bacterial_spot"},
    {"name": "Tomato early blight", "pv": "Tomato___Early_blight"},
    {"name": "Tomato late blight", "pv": "Tomato___Late_blight"},
    {"name": "Tomato leaf mold", "pv": "Tomato___Leaf_Mold"},
    {"name": "Tomato Septoria leaf spot", "pv": "Tomato___Septoria_leaf_spot"},
    {"name": "Tomato mosaic virus", "pv": "Tomato___Tomato_mosaic_virus"},
    {"name": "Tomato yellow leaf curl virus", "pv": "Tomato___Tomato_Yellow_Leaf_Curl_Virus"},
    {"name": "Potato early blight", "pv": "Potato___Early_blight"},
    {"name": "Potato late blight", "pv": "Potato___Late_blight"},
]
PV_CLASSES = [item["pv"] for item in CLASSES]
PV_TO_NAME = {item["pv"]: item["name"] for item in CLASSES}

EXPECTED = {
    "pv_images": 17080,
    "pv_retained": 17066,
    "leafmap_published": 11735,
    "leafmap_renamed": 1,
    "filename_series": 1038,
    "capture_series": 4304,
    "unknown_provenance": 2,
    "split_groups": 3362,
}

SERIES_RE = re.compile(r"(GHLB2ES|GH_HL|GHLB2|GHLB_PS|GHLB)\s+Leaf\s+(\d+)", re.IGNORECASE)
SERIES_NAME = {
    "gh_hl": "gh_hl",
    "ghlb2es": "ghlb2",
    "ghlb2": "ghlb2",
    "ghlb_ps": "ghlb_ps",
    "ghlb": "ghlb",
}
CAPTURE_TOKENS = [
    ("GHLB2", "ghlb2"),
    ("Keller.St_CG", "keller.st_cg"),
    ("JR_Sept.L.S", "jr_sept.l.s"),
    ("PSU_CG", "psu_cg"),
    ("UF.GRC_YLCV_Lab", "uf.grc_ylcv_lab"),
]
CONFLICTED_RE = re.compile(r"^(.*?)\s*\(([^)]*conflicted copy[^)]*)\)(\.\w+)$", re.IGNORECASE)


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


def relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def read_published_maps() -> tuple[dict[tuple[str, str], str], dict[tuple[str, str], str]]:
    published: dict[tuple[str, str], str] = {}
    conflicted: dict[tuple[str, str], str] = {}
    for class_folder in PV_CLASSES:
        path = LEAFMAP_ROOT / f"{class_folder}.csv"
        if not path.exists():
            assert class_folder == "Tomato___Tomato_mosaic_virus", f"missing published leaf map: {path.name}"
            continue
        with open(path, encoding="utf-8", errors="replace") as handle:
            for row in csv.DictReader(handle):
                name = row["File Name"].lower().strip()
                leaf = row["Leaf #"].strip()
                published[(class_folder, name)] = leaf
                match = CONFLICTED_RE.match(name)
                if match:
                    conflicted[(class_folder, match.group(1) + match.group(3))] = leaf
    return published, conflicted


def main() -> None:
    published, conflicted = read_published_maps()
    exclusions = {
        row["image_path"]: row["duplicate_of"]
        for row in read_csv(PROCESSED / "02_plantvillage_exclusions.csv")
    }
    assert len(exclusions) == EXPECTED["pv_images"] - EXPECTED["pv_retained"], "exclusion input"

    rows: list[dict] = []
    for class_folder in PV_CLASSES:
        for path in sorted((PV_ROOT / class_folder).glob("*")):
            if not path.is_file():
                continue
            image_path = relative(path, PV_ROOT)
            name = path.name
            key = name.split("___", 1)[-1].lower().strip()

            leaf = published.get((class_folder, key))
            basis = "published_leaf_map"
            if leaf is None and (class_folder, key) in conflicted:
                leaf = conflicted[(class_folder, key)]
                basis = "published_map_conflicted_copy_name_match"
            if leaf is not None:
                leaf_id = f"published:{class_folder}:{leaf}"
                rows.append(
                    {
                        "image_path": image_path,
                        "class_folder": class_folder,
                        "leaf_id": leaf_id,
                        "group_basis": basis,
                        "provisional_group": leaf_id,
                        "split_group_id": leaf_id,
                        "action": "exclude_exact_duplicate" if image_path in exclusions else "retain",
                    }
                )
                continue

            match = SERIES_RE.search(name)
            if match:
                series = SERIES_NAME[match.group(1).lower()]
                number = int(match.group(2))
                if series == "ghlb2" and number > 1000:  # camera number, not a leaf number
                    group = f"capture:{class_folder}:ghlb2"
                    rows.append(
                        {
                            "image_path": image_path,
                            "class_folder": class_folder,
                            "leaf_id": "",
                            "group_basis": "capture_series_only",
                            "provisional_group": group,
                            "split_group_id": group,
                            "action": "exclude_exact_duplicate" if image_path in exclusions else "retain",
                        }
                    )
                    continue
                leaf_id = f"filename:{series}:{number}"
                split = f"capture:{class_folder}:ghlb2" if series == "ghlb2" else leaf_id
                rows.append(
                    {
                        "image_path": image_path,
                        "class_folder": class_folder,
                        "leaf_id": leaf_id,
                        "group_basis": "filename_leaf_series_number",
                        "provisional_group": split,
                        "split_group_id": split,
                        "action": "exclude_exact_duplicate" if image_path in exclusions else "retain",
                    }
                )
                continue

            capture = next((group for token, group in CAPTURE_TOKENS if token.lower() in name.lower()), None)
            group = f"capture:{class_folder}:{capture or 'unknown_provenance'}"
            rows.append(
                {
                    "image_path": image_path,
                    "class_folder": class_folder,
                    "leaf_id": "",
                    "group_basis": "capture_series_only" if capture else "unknown_provenance",
                    "provisional_group": group,
                    "split_group_id": group,
                    "action": "exclude_exact_duplicate" if image_path in exclusions else "retain",
                }
            )

    rows.sort(key=lambda row: row["image_path"])
    write_csv(
        PROCESSED / "03_plantvillage_leaf_groups.csv",
        ["image_path", "class_folder", "leaf_id", "group_basis", "provisional_group", "split_group_id", "action"],
        rows,
    )

    assert len(rows) == EXPECTED["pv_images"], f"leaf group rows {len(rows)}"
    basis_counts = Counter(row["group_basis"] for row in rows)
    assert basis_counts["published_leaf_map"] == EXPECTED["leafmap_published"], "published count"
    assert basis_counts["published_map_conflicted_copy_name_match"] == EXPECTED["leafmap_renamed"], "renamed count"
    assert basis_counts["filename_leaf_series_number"] == EXPECTED["filename_series"], "filename series count"
    assert basis_counts["capture_series_only"] == EXPECTED["capture_series"], "capture series count"
    assert basis_counts["unknown_provenance"] == EXPECTED["unknown_provenance"], "unknown count"
    assert sum(1 for row in rows if row["action"] == "retain") == EXPECTED["pv_retained"], "retained count"

    split_ids = {row["split_group_id"] for row in rows}
    assert len(split_ids) == EXPECTED["split_groups"], f"unique split groups {len(split_ids)}"
    class_scoped = sum(len({row["split_group_id"] for row in rows if row["class_folder"] == folder}) for folder in PV_CLASSES)
    group_folders: dict[str, set[str]] = {}
    for row in rows:
        group_folders.setdefault(row["split_group_id"], set()).add(row["class_folder"])
    reused = sorted(group for group, folders in group_folders.items() if len(folders) > 1)

    reviews = read_csv(PROCESSED / "02_plantvillage_duplicate_review.csv")
    split_of = {row["image_path"]: row["split_group_id"] for row in rows}
    same_pairs = [row for row in reviews if row["review"] in ("same_leaf_visual_match", "possible_same_leaf_grouped_conservatively")]
    assert all(
        split_of[row["image_a"]] == split_of[row["image_b"]] for row in same_pairs
    ), "a reviewed same-leaf pair is split across groups"
    pair_basis = Counter(split_of[row["image_a"]].split(":", 1)[0] for row in same_pairs)
    pair_groups = Counter(split_of[row["image_a"]] for row in same_pairs)
    largest_pair_group = max(
        (sum(1 for item in rows if item["split_group_id"] == group) for group in pair_groups),
        default=0,
    )

    coverage: list[dict] = []
    for class_folder in PV_CLASSES:
        subset = [row for row in rows if row["class_folder"] == class_folder]
        coverage.append(
            {
                "class_folder": class_folder,
                "shared_class": PV_TO_NAME[class_folder],
                "images": len(subset),
                "published": sum(1 for row in subset if row["group_basis"] == "published_leaf_map"),
                "renamed_match": sum(
                    1
                    for row in subset
                    if row["group_basis"] == "published_map_conflicted_copy_name_match"
                ),
                "filename_series": sum(1 for row in subset if row["group_basis"] == "filename_leaf_series_number"),
                "capture_series": sum(1 for row in subset if row["group_basis"] == "capture_series_only"),
                "unknown": sum(1 for row in subset if row["group_basis"] == "unknown_provenance"),
                "leaf_ids": len({row["leaf_id"] for row in subset if row["leaf_id"]}),
                "split_groups": len({row["split_group_id"] for row in subset}),
                "without_leaf_id": sum(1 for row in subset if not row["leaf_id"]),
                "excluded_exact_duplicate": sum(1 for row in subset if row["action"] != "retain"),
            }
        )
    write_csv(
        PROCESSED / "03_leafmap_coverage.csv",
        [
            "class_folder",
            "shared_class",
            "images",
            "published",
            "renamed_match",
            "filename_series",
            "capture_series",
            "unknown",
            "leaf_ids",
            "split_groups",
            "without_leaf_id",
            "excluded_exact_duplicate",
        ],
        coverage,
    )

    mosaic = [row for row in rows if row["class_folder"] == "Tomato___Tomato_mosaic_virus"]
    summary = {
        "rows": len(rows),
        "basis": dict(basis_counts),
        "actions": dict(Counter(row["action"] for row in rows)),
        "unique_split_groups": len(split_ids),
        "class_scoped_split_groups": class_scoped,
        "split_ids_reused_across_classes": reused,
        "leaf_ids": len({row["leaf_id"] for row in rows if row["leaf_id"]}),
        "without_leaf_id": sum(1 for row in rows if not row["leaf_id"]),
        "mosaic_images": len(mosaic),
        "mosaic_split_groups": len({row["split_group_id"] for row in mosaic}),
        "reviewed_same_leaf_pairs": len(same_pairs),
        "reviewed_same_leaf_pairs_by_group_basis": dict(pair_basis),
        "largest_split_group_with_reviewed_pair": largest_pair_group,
    }
    write_json(PROCESSED / "03_leafmap_summary.json", summary)

    print("Rows:", len(rows), "| split groups:", len(split_ids), "| class-scoped:", class_scoped)
    print("Basis:", dict(basis_counts))
    print("Reused split IDs:", reused)
    print("Mosaic virus:", len(mosaic), "images in", summary["mosaic_split_groups"], "split group")
    print(
        "Reviewed same-leaf pairs:",
        len(same_pairs),
        "| by group basis:",
        dict(pair_basis),
        "| largest group:",
        largest_pair_group,
    )


if __name__ == "__main__":
    main()
