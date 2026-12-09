import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEG_ROOT = ROOT / "data" / "PlantVillage-Dataset" / "raw" / "segmented"

rows = list(csv.DictReader(open(ROOT / "data/processed/06_plantvillage_frozen_split.csv", encoding="utf-8-sig")))


def segmented_relpath(image_path: str) -> str:
    folder, filename = image_path.split("/", 1)
    stem = Path(filename).stem
    return f"{folder}/{stem}_final_masked.jpg"


out = []
for r in rows:
    seg = segmented_relpath(r["image_path"])
    out.append({"image_path": r["image_path"], "split": r["split"],
                "segmented_path": seg,
                "segmented_exists": (SEG_ROOT / seg).exists()})
missing = [o for o in out if not o["segmented_exists"]]
with open(ROOT / "data/processed/09_segmented_coverage.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=["image_path", "split", "segmented_path", "segmented_exists"])
    w.writeheader()
    w.writerows(out)
print("rows", len(out), "missing", len(missing))
for m in missing[:10]:
    print("missing:", m["image_path"])
