"""Find same-file photos and check the reviewed list."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path

import imagehash
import numpy as np
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA = PROJECT_ROOT / "data"
PV_ROOT = DATA / "PlantVillage-Dataset" / "raw" / "color"
PROCESSED = DATA / "processed"

PV_CLASSES = [
    "Tomato___healthy",
    "Tomato___Bacterial_spot",
    "Tomato___Early_blight",
    "Tomato___Late_blight",
    "Tomato___Leaf_Mold",
    "Tomato___Septoria_leaf_spot",
    "Tomato___Tomato_mosaic_virus",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    "Potato___Early_blight",
    "Potato___Late_blight",
]

EXPECTED = {
    "pv_images": 17080,
    "pv_retained": 17066,
    "pv_exact_groups": 14,
    "pv_phash_pairs": 61,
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


def pv_images() -> list[Path]:
    images: list[Path] = []
    for folder in PV_CLASSES:
        images.extend(sorted(p for p in (PV_ROOT / folder).glob("*") if p.is_file()))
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


def relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def main() -> None:
    paths = pv_images()
    records = hash_images(paths)
    for record in records:
        record["relative"] = relative(Path(record["path"]), PV_ROOT)
    assert len(records) == EXPECTED["pv_images"], f"PlantVillage images {len(records)}"
    assert all(record["error"] == "" for record in records), "unreadable PlantVillage image"

    records.sort(key=lambda record: record["relative"])

    by_sha: dict[str, list[str]] = defaultdict(list)
    for record in records:
        by_sha[record["sha256"]].append(record["relative"])
    exact_groups = [sorted(group) for group in by_sha.values() if len(group) > 1]
    exact_groups.sort()

    exclusions: list[dict] = []
    for group in exact_groups:
        kept = group[0]
        for duplicate in group[1:]:
            exclusions.append(
                {
                    "image_path": duplicate,
                    "class_folder": duplicate.split("/")[0],
                    "duplicate_of": kept,
                    "sha256": next(r["sha256"] for r in records if r["relative"] == duplicate),
                }
            )
    exclusions.sort(key=lambda row: row["image_path"])
    write_csv(
        PROCESSED / "02_plantvillage_exclusions.csv",
        ["image_path", "class_folder", "duplicate_of", "sha256"],
        exclusions,
    )

    pairs = phash_pairs(records, max_distance=4)
    computed = {frozenset((records[a]["relative"], records[b]["relative"])): distance for a, b, distance in pairs}
    review_rows = read_csv(PROCESSED / "02_plantvillage_duplicate_review.csv")
    reviewed = {frozenset((row["image_a"], row["image_b"])): int(row["phash_distance"]) for row in review_rows}

    assert len(computed) == EXPECTED["pv_phash_pairs"], f"computed pHash pairs {len(computed)}"
    assert len(reviewed) == EXPECTED["pv_phash_pairs"], f"reviewed pairs {len(reviewed)}"
    missing = computed.keys() - reviewed.keys()
    extra = reviewed.keys() - computed.keys()
    assert not missing, f"pairs on disk but not reviewed: {list(missing)[:2]}"
    assert not extra, f"reviewed pairs not on disk: {list(extra)[:2]}"
    assert all(computed[pair] == reviewed[pair] for pair in computed), "pHash distance mismatch between disk and review"

    review_counts = Counter(row["review"] for row in review_rows)
    assert review_counts["byte_identical"] == EXPECTED["pv_exact_groups"], "byte_identical review count"
    for group in exact_groups:
        for first in range(len(group)):
            for second in range(first + 1, len(group)):
                pair = frozenset((group[first], group[second]))
                assert reviewed.get(pair) == 0, f"exact group not marked byte_identical: {group}"

    cross_class = sum(
        1
        for a, b, _ in pairs
        if records[a]["relative"].split("/")[0] != records[b]["relative"].split("/")[0]
    )
    distances = Counter(distance for _, _, distance in pairs)
    by_class = Counter(records[a]["relative"].split("/")[0] for a, _, _ in pairs)

    summary = {
        "images": len(records),
        "unreadable": 0,
        "exact_groups": len(exact_groups),
        "exact_images": sum(len(group) for group in exact_groups),
        "exact_extra_copies": len(exclusions),
        "exact_groups_by_class": dict(Counter(group[0].split("/")[0] for group in exact_groups)),
        "phash_pairs": len(pairs),
        "phash_distances": {str(key): value for key, value in sorted(distances.items())},
        "review": dict(review_counts),
        "cross_class_pairs": cross_class,
        "pairs_by_class": dict(by_class),
        "retained": len(records) - len(exclusions),
    }
    write_json(PROCESSED / "02_plantvillage_duplicate_summary.json", summary)

    assert len(exclusions) == EXPECTED["pv_images"] - EXPECTED["pv_retained"], "exclusion count"
    print("Images:", len(records), "| exact groups:", len(exact_groups), "| excluded copies:", len(exclusions))
    print("Exact groups by class:", dict(summary["exact_groups_by_class"]))
    print("pHash pairs:", len(pairs), "| distances:", dict(sorted(distances.items())), "| cross-class:", cross_class)
    print("Review labels:", dict(review_counts))
    print("Retained:", summary["retained"])


if __name__ == "__main__":
    main()
