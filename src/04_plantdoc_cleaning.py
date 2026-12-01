"""Rebuild the cleaned PlantDoc list from the reviewed decisions."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from subprocess import check_output

import imagehash
import numpy as np
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA = PROJECT_ROOT / "data"
PD_ROOT = DATA / "PlantDoc-Dataset"
PD_CLONE = DATA / "PlantDoc-Dataset-clone"
PROCESSED = DATA / "processed"

PD_CLASSES = [
    "Potato leaf early blight",
    "Potato leaf late blight",
    "Tomato Early blight leaf",
    "Tomato leaf",
    "Tomato leaf bacterial spot",
    "Tomato leaf late blight",
    "Tomato leaf mosaic virus",
    "Tomato leaf yellow virus",
    "Tomato mold leaf",
    "Tomato Septoria leaf spot",
]

EXPECTED = {
    "pd_images": 966,
    "pd_retained": 868,
    "pd_test_retained": 71,
    "pd_pairs": 49,
    "pd_groups": 45,
    "pd_duplicates": 73,
    "pd_nonphotos": 25,
}

PLANTDOC_COMMIT = "5467f6012d78d1c446145d5f582da6096f852ae8"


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


def pd_images() -> list[Path]:
    images: list[Path] = []
    for split in ("train", "test"):
        for folder in sorted(PD_CLASSES):
            directory = PD_ROOT / split / folder
            if directory.is_dir():
                images.extend(sorted(p for p in directory.glob("*") if p.is_file()))
    return images


def image_record(path: Path) -> dict:
    """Get the hash, size and image hash of one photo."""
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    try:
        with Image.open(BytesIO(data)) as image:
            image.load()
            width, height = image.size
            phash = int(str(imagehash.phash(image.convert("RGB"))), 16)
        error = ""
    except Exception as exc:  # noqa: BLE001 - record any photo that fails to open
        width = height = phash = None
        error = repr(exc)[:120]
    return {
        "path": str(path),
        "sha256": digest,
        "width": width,
        "height": height,
        "phash": phash,
        "error": error,
    }


def hash_images(paths: list[Path], workers: int = 8) -> list[dict]:
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(image_record, paths))


def phash_pairs(records: list[dict], max_distance: int = 4) -> list[tuple[int, int, int]]:
    """Pairs of photos with a hash distance up to max_distance."""
    usable = [(index, record["phash"]) for index, record in enumerate(records) if record["phash"] is not None]
    if not usable:
        return []
    indices = np.array([item[0] for item in usable], dtype=np.int64)
    hashes = np.array([item[1] for item in usable], dtype=np.uint64)
    popcount = np.array([bin(value).count("1") for value in range(256)], dtype=np.uint8)

    def distance(matrix: np.ndarray) -> np.ndarray:
        bytes_view = matrix.view(np.uint8).reshape(*matrix.shape, 8)
        return popcount[bytes_view].sum(axis=-1)

    pairs: list[tuple[int, int, int]] = []
    chunk = 500
    for start in range(0, len(hashes), chunk):
        block = hashes[start : start + chunk]
        distances = distance(block[:, None] ^ hashes[None, :])
        left, right = np.nonzero(distances <= max_distance)
        for row, column in zip(left.tolist(), right.tolist()):
            first = start + row
            if first < column:
                pairs.append((int(indices[first]), int(indices[column]), int(distances[row, column])))
    return pairs


def path_map() -> tuple[dict[str, str], dict[str, str]]:
    """Map numbered paths back to the original GitHub names."""
    assert PD_CLONE.is_dir(), "data/PlantDoc-Dataset-clone is required for original paths"
    head = check_output(["git", "-C", str(PD_CLONE), "rev-parse", "HEAD"], text=True).strip()
    assert head == PLANTDOC_COMMIT, f"PlantDoc clone is at {head[:12]}, expected {PLANTDOC_COMMIT[:12]}"
    entries = check_output(
        ["git", "-C", str(PD_CLONE), "ls-tree", "-r", "-z", "HEAD", "--", "train", "test"]
    ).split(b"\0")
    windows_to_original: dict[str, str] = {}
    original_to_windows: dict[str, str] = {}
    count = 0
    for entry in filter(None, entries):
        metadata, raw_path = entry.split(b"\t", 1)
        _, kind, _ = metadata.split()
        if kind != b"blob":
            continue
        count += 1
        original = raw_path.decode("utf-8")
        split, class_folder, filename = original.split("/", 2)
        suffix = Path(filename).suffix.lower()
        windows = f"{split}/{class_folder}/{count:04d}{suffix}"
        windows_to_original[windows] = original
        original_to_windows[original] = windows
    assert count == 2578, f"git tree entries {count}"
    return windows_to_original, original_to_windows


def union_find(pairs: list[tuple[str, str]]) -> list[set[str]]:
    parent: dict[str, str] = {}

    def find(item: str) -> str:
        parent.setdefault(item, item)
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    def union(first: str, second: str) -> None:
        left, right = find(first), find(second)
        if left != right:
            parent[right] = left

    for first, second in pairs:
        union(first, second)
    groups: dict[str, set[str]] = {}
    for item in parent:
        groups.setdefault(find(item), set()).add(item)
    return sorted(groups.values(), key=lambda group: sorted(group)[0])


def main() -> None:
    windows_to_original, _ = path_map()
    paths = pd_images()
    records = hash_images(paths)
    for record in records:
        record["relative"] = relative(Path(record["path"]), PD_ROOT)
    records.sort(key=lambda record: record["relative"])
    assert len(records) == EXPECTED["pd_images"], f"PlantDoc images {len(records)}"
    assert all(record["error"] == "" for record in records), "unreadable PlantDoc image"
    by_windows = {record["relative"]: record for record in records}

    missing = [record["relative"] for record in records if record["relative"] not in windows_to_original]
    assert not missing, f"extracted images absent from the git tree: {missing[:3]}"

    pairs = phash_pairs(records, max_distance=4)
    computed = {
        frozenset((records[a]["relative"], records[b]["relative"])): distance
        for a, b, distance in pairs
    }
    review_rows = read_csv(PROCESSED / "04_plantdoc_duplicate_pairs.csv")
    reviewed = {
        frozenset((row["windows_path_a"], row["windows_path_b"])): int(row["phash_distance"])
        for row in review_rows
    }
    assert len(computed) == EXPECTED["pd_pairs"], f"computed pairs {len(computed)}"
    assert len(reviewed) == EXPECTED["pd_pairs"], f"reviewed pairs {len(reviewed)}"
    assert not (computed.keys() - reviewed.keys()), "pairs on disk but not reviewed"
    assert not (reviewed.keys() - computed.keys()), "reviewed pairs not on disk"
    assert all(computed[pair] == reviewed[pair] for pair in computed), "pHash distance mismatch"

    sha_of = {record["relative"]: record["sha256"] for record in records}
    for row in review_rows:
        same_bytes = sha_of[row["windows_path_a"]] == sha_of[row["windows_path_b"]]
        if row["review"] == "Byte-identical":
            assert same_bytes, f"pair labelled byte-identical is not SHA-equal: {row['pair']}"
        else:
            assert not same_bytes, f"pair labelled visual match is byte-identical: {row['pair']}"

    computed_groups = union_find([tuple(sorted(pair)) for pair in computed])
    assert len(computed_groups) == EXPECTED["pd_groups"], f"computed groups {len(computed_groups)}"

    log_rows = read_csv(PROCESSED / "04_plantdoc_cleaning_log.csv")
    assert len(log_rows) == 117, f"cleaning log rows {len(log_rows)}"
    assert len({row["original_path"] for row in log_rows}) == 116, "unique images in cleaning log"
    duplicate_rows = [row for row in log_rows if row["stage"] == "duplicate"]
    nonphoto_rows = [row for row in log_rows if row["stage"] == "nonphoto"]
    assert len(duplicate_rows) == 92, f"duplicate log rows {len(duplicate_rows)}"
    assert len(nonphoto_rows) == 25, f"non-photo log rows {len(nonphoto_rows)}"

    for row in log_rows:
        assert row["windows_path"] in by_windows, f"log path missing on disk: {row['windows_path']}"
        assert (
            windows_to_original[row["windows_path"]] == row["original_path"]
        ), f"original path mismatch: {row['windows_path']}"

    log_groups: dict[str, set[str]] = {}
    for row in duplicate_rows:
        log_groups.setdefault(row["group_id"], set()).add(row["windows_path"])
    assert len(log_groups) == EXPECTED["pd_groups"], f"log groups {len(log_groups)}"
    assert {frozenset(group) for group in computed_groups} == {
        frozenset(group) for group in log_groups.values()
    }, "cleaning log groups do not match the reviewed pairs"

    retained_rows = [row for row in duplicate_rows if row["action"] == "retain"]
    kept_groups = {row["group_id"] for row in retained_rows if row["final_action"] == "keep"}
    assert len(retained_rows) == 19, f"retained duplicate rows {len(retained_rows)}"
    assert len(kept_groups) == 18, f"groups keeping an image {len(kept_groups)}"

    for group_id, group in log_groups.items():
        rows = [row for row in duplicate_rows if row["group_id"] == group_id]
        keep_rows = [row for row in rows if row["final_action"] == "keep"]
        assert len(keep_rows) <= 1, f"more than one keeper in {group_id}"
        if keep_rows:
            keeper = keep_rows[0]
            assert all(
                row["retained_original_path"] == keeper["original_path"] for row in rows
            ), f"retained_original_path mismatch in {group_id}"

    pd010 = [row for row in log_rows if row["group_id"] == "PD-010" and row["action"] == "retain"]
    np019 = [row for row in log_rows if row["group_id"] == "NP-019"]
    assert len(pd010) == 1 and len(np019) == 1, "PD-010/NP-019 rows missing"
    assert pd010[0]["windows_path"] == np019[0]["windows_path"], "PD-010 and NP-019 are different images"
    assert pd010[0]["final_action"] == "exclude", "PD-010 must end excluded"
    assert pd010[0]["superseded_by"] == "NP-019", "PD-010 must name NP-019 as superseding"
    assert np019[0]["final_action"] == "exclude", "NP-019 must be excluded"

    nonphoto_paths = {row["windows_path"] for row in nonphoto_rows}
    assert len(nonphoto_paths) == EXPECTED["pd_nonphotos"], f"non-photo images {len(nonphoto_paths)}"

    final: dict[str, str] = {record["relative"]: "keep" for record in records}
    decisions: dict[str, set[str]] = {}
    for row in log_rows:
        decisions.setdefault(row["windows_path"], set()).add(row["final_action"])
        if row["final_action"] == "exclude":
            final[row["windows_path"]] = "exclude"
    conflicts = {path: values for path, values in decisions.items() if len(values) > 1}
    assert not conflicts, f"images with conflicting final decisions: {conflicts}"

    excluded = [path for path, action in final.items() if action == "exclude"]
    retained = [path for path, action in final.items() if action == "keep"]
    assert len(excluded) == EXPECTED["pd_images"] - EXPECTED["pd_retained"], f"excluded {len(excluded)}"
    assert len(retained) == EXPECTED["pd_retained"], f"retained {len(retained)}"
    assert sum(1 for path in retained if path.startswith("test/")) == EXPECTED["pd_test_retained"], "test retained"

    duplicate_group_of = {}
    for row in duplicate_rows:
        duplicate_group_of[row["windows_path"]] = row["group_id"]
    nonphoto_of = {row["windows_path"]: row["group_id"] for row in nonphoto_rows}
    reason_of: dict[str, list[str]] = {}
    reviewer_of: dict[str, list[str]] = {}
    for row in log_rows:
        reason_of.setdefault(row["windows_path"], []).append(f"{row['group_id']}: {row['reason']}")
        reviewer_of.setdefault(row["windows_path"], []).append(row["reviewed_by"])

    review_output = []
    for record in records:
        windows = record["relative"]
        review_output.append(
            {
                "original_path": windows_to_original[windows],
                "windows_path": windows,
                "class_folder": windows.split("/")[1],
                "split": windows.split("/")[0],
                "sha256": record["sha256"],
                "width": record["width"],
                "height": record["height"],
                "duplicate_group": duplicate_group_of.get(windows, ""),
                "nonphoto_id": nonphoto_of.get(windows, ""),
                "final_action": final[windows],
                "reason": " | ".join(dict.fromkeys(reason_of.get(windows, ["No duplicate or non-photo exclusion."]))),
                "reviewed_by": " | ".join(dict.fromkeys(reviewer_of.get(windows, []))),
            }
        )
    write_csv(
        PROCESSED / "04_plantdoc_review.csv",
        [
            "original_path",
            "windows_path",
            "class_folder",
            "split",
            "sha256",
            "width",
            "height",
            "duplicate_group",
            "nonphoto_id",
            "final_action",
            "reason",
            "reviewed_by",
        ],
        review_output,
    )

    manifest = [
        {
            "original_path": windows_to_original[windows],
            "windows_path": windows,
            "class_folder": windows.split("/")[1],
        }
        for windows in retained
    ]
    manifest.sort(key=lambda row: row["original_path"])
    write_csv(
        PROCESSED / "04_plantdoc_clean_manifest.csv",
        ["original_path", "windows_path", "class_folder"],
        manifest,
    )

    duplicate_excluded = sum(1 for row in duplicate_rows if row["action"] == "exclude")
    summary = {
        "images": len(records),
        "test_raw": sum(1 for record in records if record["relative"].startswith("test/")),
        "pairs": len(computed),
        "pair_distances": dict(sorted(Counter(distance for _, _, distance in pairs).items())),
        "groups": len(computed_groups),
        "duplicate_rows": len(duplicate_rows),
        "duplicate_excluded": duplicate_excluded,
        "groups_with_keep": len(kept_groups),
        "groups_without_keep": len(computed_groups) - len(kept_groups),
        "nonphotos": len(nonphoto_paths),
        "excluded_total": len(excluded),
        "retained": len(retained),
        "retained_train": len(retained) - sum(1 for path in retained if path.startswith("test/")),
        "retained_test": sum(1 for path in retained if path.startswith("test/")),
        "log_rows": len(log_rows),
        "log_unique_images": len({row["windows_path"] for row in log_rows}),
    }
    write_json(PROCESSED / "04_plantdoc_summary.json", summary)

    assert duplicate_excluded == EXPECTED["pd_duplicates"], f"duplicate exclusions {duplicate_excluded}"
    print("Images:", len(records), "| test:", summary["test_raw"])
    print("Pairs:", len(computed), "| distances:", summary["pair_distances"], "| groups:", len(computed_groups))
    print("Duplicate exclusions:", duplicate_excluded, "| non-photos:", len(nonphoto_paths), "| total:", len(excluded))
    print("Retained:", len(retained), "(train", summary["retained_train"], ", test", summary["retained_test"], ")")
    print("Groups keeping an image:", len(kept_groups), "of", len(computed_groups))


if __name__ == "__main__":
    main()
