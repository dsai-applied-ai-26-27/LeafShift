"""Build PlantDoc-train pool/holdout manifests with a locked-test audit.

Method (researched 19 Dec 2026, see docs/raw/12_improvement_preregistration.md):
sha256 exact check, then pHash/dHash distances at ONE shared best alignment
(the orientation-variant pair minimising pHash+dHash jointly; variants are
identity, mirror, and 90/180/270 rotations). Taking independent minima per
hash over variant pairs was measured to over-exclude leaf photos (52%).

Hard exclude (any class): aligned pHash <= 8, or (aligned dHash <= 8 and
aligned pHash <= 14). Review exclude (same class as the locked photo only):
aligned pHash <= 16 and aligned dHash <= 14 and colour-histogram distance
(L1/2 over 4x4x4 RGB bins at best alignment) <= 0.40. Cross-class review
hits are retained and logged; cross-class hard hits are excluded and
flagged as possible label errors. Remaining photos are clustered by hard
edges (union-find) and whole clusters assigned to holdout (target 15% per
class, seed 42) or pool. No cluster is ever split. Locked photos are only
hashed for the audit and self-calibration; they are never written out.

Outputs (data/processed/):
  12_plantdoc_train_pool.csv      Track B future training pool
  12_plantdoc_train_holdout.csv   selection-only holdout, never trained on
  12_plantdoc_audit_summary.json  counts, calibration, targets vs achieved
"""

import csv
import hashlib
import io
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
PD_ROOT = ROOT / "data" / "PlantDoc-Dataset"
SEED = 42
HOLDOUT_FRACTION = 0.15

DCT_C = np.array([[np.cos(np.pi * (2 * n + 1) * k / 64.0) for n in range(32)] for k in range(32)])


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def sha256_of(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def phash(gray32):
    coeffs = DCT_C @ np.asarray(gray32, dtype=np.float64) @ DCT_C.T
    block = coeffs[:8, :8]
    ac = np.delete(block.flatten(), 0)
    bits = (block > np.median(ac)).flatten()
    value = 0
    for bit in bits:
        value = (value << 1) | int(bit)
    return value


def dhash(gray9x8):
    arr = np.asarray(gray9x8)
    bits = (arr[:, :-1] < arr[:, 1:]).flatten()
    value = 0
    for bit in bits:
        value = (value << 1) | int(bit)
    return value


def variant_images(pil_rgb):
    base = ImageOps.exif_transpose(pil_rgb)
    return [base, ImageOps.mirror(base),
            base.transpose(Image.Transpose.ROTATE_90),
            base.transpose(Image.Transpose.ROTATE_180),
            base.transpose(Image.Transpose.ROTATE_270)]


def hashes_of(variants):
    phashes, dhashes = [], []
    for img in variants:
        gray = img.convert("L")
        phashes.append(phash(gray.resize((32, 32), Image.BILINEAR)))
        dhashes.append(dhash(gray.resize((9, 8), Image.BILINEAR)))
    return phashes, dhashes


def color_hist_l1_half(pil_a64, pil_b64):
    def hist(pil):
        arr = np.asarray(pil.resize((64, 64), Image.BILINEAR)).reshape(-1, 3) // 64
        bins = (arr[:, 0] * 16 + arr[:, 1] * 4 + arr[:, 2]).astype(int)
        counts = np.bincount(bins, minlength=64).astype(np.float64)
        return counts / counts.sum()

    return float(np.abs(hist(pil_a64) - hist(pil_b64)).sum() / 2.0)


def aligned_distance(entry_a, entry_b):
    """Return (phash_dist, dhash_dist, hist_dist) at the shared best alignment."""
    best = None
    for ia, pa in enumerate(entry_a["phashes"]):
        for ib, pb in enumerate(entry_b["phashes"]):
            ph = (pa ^ pb).bit_count()
            dh = (entry_a["dhashes"][ia] ^ entry_b["dhashes"][ib]).bit_count()
            if best is None or ph + dh < best[0]:
                best = (ph + dh, ph, dh, ia, ib)
    _score, ph, dh, ia, ib = best
    hist = color_hist_l1_half(entry_a["thumbs"][ia], entry_b["thumbs"][ib])
    return ph, dh, hist


def is_hard(ph, dh):
    return ph <= 8 or (dh <= 8 and ph <= 14)


def is_review(ph, dh, hist):
    return ph <= 16 and dh <= 14 and hist <= 0.40


def load_entry(row, mapping):
    path = PD_ROOT / row["windows_path"]
    pil = Image.open(path).convert("RGB")
    variants = variant_images(pil)
    phashes, dhashes = hashes_of(variants)
    thumbs = [img.resize((64, 64), Image.BILINEAR) for img in variants]
    return {
        "image_path": row["windows_path"],
        "class_folder": row["class_folder"],
        "shared_class": mapping[row["class_folder"]],
        "sha256": sha256_of(path),
        "phash": phashes[0],
        "dhash": dhashes[0],
        "phashes": phashes,
        "dhashes": dhashes,
        "thumbs": thumbs,
    }


def jpeg_copy(pil, quality):
    buf = io.BytesIO()
    pil.save(buf, format="JPEG", quality=quality)
    return Image.open(io.BytesIO(buf.getvalue())).convert("RGB")


def entry_from_pil(pil, class_folder, shared_class, image_path, sha):
    variants = variant_images(pil)
    phashes, dhashes = hashes_of(variants)
    return {
        "image_path": image_path, "class_folder": class_folder, "shared_class": shared_class,
        "sha256": sha, "phash": phashes[0], "dhash": dhashes[0],
        "phashes": phashes, "dhashes": dhashes,
        "thumbs": [img.resize((64, 64), Image.BILINEAR) for img in variants],
    }


def calibration(locked):
    """Per-transform tier catch rates on transformed copies of locked photos."""
    transforms = {
        "resize50": lambda im: im.resize((max(1, im.width // 2), max(1, im.height // 2)), Image.BILINEAR),
        "flip": lambda im: ImageOps.mirror(im),
        "crop5": lambda im: im.crop((int(im.width * 0.025), int(im.height * 0.025),
                                     int(im.width * 0.975), int(im.height * 0.975))),
        "jpeg60": lambda im: jpeg_copy(im, 60),
    }
    result = {}
    for name, fn in transforms.items():
        tiers = Counter()
        for entry in locked:
            pil = Image.open(PD_ROOT / entry["image_path"]).convert("RGB")
            copy_entry = entry_from_pil(fn(pil), entry["class_folder"], entry["shared_class"],
                                        entry["image_path"] + "#copy", entry["sha256"])
            ph, dh, hist = aligned_distance(copy_entry, entry)
            if is_hard(ph, dh):
                tiers["hard"] += 1
            elif is_review(ph, dh, hist):
                tiers["review"] += 1
            else:
                tiers["miss"] += 1
        n = len(locked)
        result[name] = {tier: {"count": tiers.get(tier, 0), "rate": round(tiers.get(tier, 0) / n, 4)}
                        for tier in ("hard", "review", "miss")}
    return result


def negative_hist_calibration(train):
    """Colour-hist distance distribution for random same-class different photos."""
    rng = random.Random(SEED)
    by_class = defaultdict(list)
    for e in train:
        by_class[e["shared_class"]].append(e)
    dists = []
    for cls, members in sorted(by_class.items()):
        for _ in range(20):
            a, b = rng.sample(members, 2)
            _ph, _dh, hist = aligned_distance(a, b)
            dists.append(hist)
    dists = sorted(dists)
    return {
        "n_pairs": len(dists),
        "median": round(float(np.median(dists)), 4),
        "p10": round(float(dists[int(0.10 * len(dists))]), 4),
        "frac_below_0_40": round(float(np.mean([d <= 0.40 for d in dists])), 4),
    }


class UnionFind:
    def __init__(self, n):
        self.parent = list(range(n))

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def main():
    mapping = {r["plantdoc_folder"]: r["shared_class"] for r in read_csv(PROCESSED / "05_class_mapping.csv")}
    manifest = read_csv(PROCESSED / "04_plantdoc_clean_manifest.csv")
    train_rows = [r for r in manifest if r["windows_path"].startswith("train/")]
    locked_rows = [r for r in manifest if r["windows_path"].startswith("test/")]
    assert len(locked_rows) == 71 and len(train_rows) == 797, (len(train_rows), len(locked_rows))
    print(f"train candidates: {len(train_rows)}, locked: {len(locked_rows)}")

    locked = [load_entry(r, mapping) for r in locked_rows]
    train = [load_entry(r, mapping) for r in train_rows]
    locked_sha = {e["sha256"] for e in locked}
    exact_overlap = [e["image_path"] for e in train if e["sha256"] in locked_sha]
    print("exact sha256 overlap train vs locked:", len(exact_overlap))

    calib = calibration(locked)
    print("self-calibration per transform/tier:", calib)
    neg_hist = negative_hist_calibration(train)
    print("negative (same-class different photos) hist:", neg_hist)

    excluded_hard, excluded_review, cross_class_hard_flags = [], [], []
    hard_details = []
    cross_class_review_kept = 0
    remaining = []
    for entry in train:
        hard_hit = review_hit = False
        hard_cross = review_cross = False
        for lock in locked:
            ph, dh, hist = aligned_distance(entry, lock)
            same_class = lock["shared_class"] == entry["shared_class"]
            if is_hard(ph, dh):
                if not hard_hit:
                    hard_details.append({
                        "train_image_path": entry["image_path"],
                        "locked_image_path": lock["image_path"],
                        "phash_dist": ph, "dhash_dist": dh,
                        "same_class": same_class,
                    })
                hard_hit = True
                if not same_class:
                    hard_cross = True
            elif same_class and is_review(ph, dh, hist):
                review_hit = True
            elif not same_class and is_review(ph, dh, hist):
                review_cross = True
        if hard_hit:
            excluded_hard.append(entry["image_path"])
            if hard_cross:
                cross_class_hard_flags.append(entry["image_path"])
        elif review_hit:
            excluded_review.append(entry["image_path"])
        else:
            remaining.append(entry)
            if review_cross:
                cross_class_review_kept += 1
    print(f"excluded hard: {len(excluded_hard)} (cross-class flags: {len(cross_class_hard_flags)}), "
          f"review same-class: {len(excluded_review)}, remaining: {len(remaining)}, "
          f"cross-class review kept: {cross_class_review_kept}")

    uf = UnionFind(len(remaining))
    for i in range(len(remaining)):
        for j in range(i + 1, len(remaining)):
            ph, dh, _hist = aligned_distance(remaining[i], remaining[j])
            if is_hard(ph, dh):
                uf.union(i, j)
    clusters = defaultdict(list)
    for i, entry in enumerate(remaining):
        clusters[uf.find(i)].append(entry)
    cluster_list = list(clusters.values())
    print(f"clusters among remaining: {len(cluster_list)}, largest: {max(len(c) for c in cluster_list)}")

    remaining_per_class = Counter(e["shared_class"] for e in remaining)
    targets = {cls: round(HOLDOUT_FRACTION * n) for cls, n in remaining_per_class.items()}
    rng = random.Random(SEED)
    order = list(range(len(cluster_list)))
    rng.shuffle(order)
    order.sort(key=lambda i: len(cluster_list[i]))
    holdout_counts = Counter()
    holdout_ids = set()
    for ci in order:
        members = cluster_list[ci]
        counts = Counter(e["shared_class"] for e in members)
        if all(holdout_counts[cls] + k <= targets[cls] + 1 for cls, k in counts.items()):
            holdout_ids.update(id(e) for e in members)
            holdout_counts.update(counts)
    holdout = [e for e in remaining if id(e) in holdout_ids]
    pool = [e for e in remaining if id(e) not in holdout_ids]
    print("holdout:", len(holdout), "pool:", len(pool))
    print("per-class holdout:", dict(sorted(holdout_counts.items())))
    print("targets:", dict(sorted(targets.items())))

    cross = 0
    for e in pool:
        for h in holdout:
            ph, dh, _hist = aligned_distance(e, h)
            if is_hard(ph, dh):
                cross += 1
    assert cross == 0, f"hard edges across pool/holdout: {cross}"
    assert not (locked_sha & {e["sha256"] for e in holdout + pool})
    print("verifications: cross-split hard edges 0, locked sha overlap 0")

    fields = ["image_path", "class_folder", "shared_class", "sha256", "phash_hex", "dhash_hex"]

    def write_csv(path, entries):
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields)
            writer.writeheader()
            for e in sorted(entries, key=lambda x: (x["shared_class"], x["image_path"])):
                writer.writerow({
                    "image_path": e["image_path"], "class_folder": e["class_folder"],
                    "shared_class": e["shared_class"], "sha256": e["sha256"],
                    "phash_hex": f"{e['phash']:016x}", "dhash_hex": f"{e['dhash']:016x}",
                })

    write_csv(PROCESSED / "12_plantdoc_train_pool.csv", pool)
    write_csv(PROCESSED / "12_plantdoc_train_holdout.csv", holdout)
    summary = {
        "seed": SEED, "holdout_fraction_target": HOLDOUT_FRACTION,
        "train_candidates": len(train), "locked_n": len(locked),
        "exact_sha_overlap": len(exact_overlap),
        "excluded_hard": len(excluded_hard),
        "excluded_hard_details": hard_details,
        "excluded_hard_cross_class_flags": cross_class_hard_flags,
        "excluded_review_same_class": len(excluded_review),
        "cross_class_review_kept_in_remaining": cross_class_review_kept,
        "remaining": len(remaining), "clusters": len(cluster_list),
        "holdout_n": len(holdout), "pool_n": len(pool),
        "holdout_per_class": dict(sorted(holdout_counts.items())),
        "targets_per_class": dict(sorted(targets.items())),
        "self_calibration": calib,
        "negative_hist_calibration": neg_hist,
        "cross_split_hard_edges": cross,
        "method": "sha256 exact; pHash/dHash at one shared best alignment (min pHash+dHash over "
                  "identity/mirror/rot90/180/270 variant pairs); hard: pHash<=8 or "
                  "(dHash<=8 and pHash<=14); review same-class only: pHash<=16 and dHash<=14 and "
                  "colour-hist L1/2<=0.40 at best alignment; whole hard-edge clusters assigned, never split",
        "residual_risk": "crops >=5% and arbitrary-angle rotations can evade hash tiers; "
                         "same-leaf different-photo pairs are not caught by hashes",
    }
    with open(PROCESSED / "12_plantdoc_audit_summary.json", "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, sort_keys=True)
        fh.write("\n")
    print("wrote pool/holdout CSVs and audit summary")


if __name__ == "__main__":
    main()
