"""Copy PlantDoc photos from git into Windows-safe numbered names."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path, PurePosixPath
from subprocess import PIPE, Popen, check_output

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA = PROJECT_ROOT / "data"
CLONE = DATA / "PlantDoc-Dataset-clone"
DESTINATION = DATA / "PlantDoc-Dataset"
EXPECTED_FILES = 2578
PLANTDOC_COMMIT = "5467f6012d78d1c446145d5f582da6096f852ae8"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="replace an existing extraction")
    args = parser.parse_args()

    if not CLONE.is_dir():
        raise SystemExit(
            "Missing data/PlantDoc-Dataset-clone. Clone it with:\n"
            "  git clone --depth 1 --no-checkout "
            "https://github.com/pratikkayal/PlantDoc-Dataset.git data/PlantDoc-Dataset-clone"
        )

    if DESTINATION.exists() and any(DESTINATION.iterdir()):
        if not args.force:
            raise SystemExit(
                f"{DESTINATION} already exists. Pass --force to replace it."
            )
        shutil.rmtree(DESTINATION)

    git = ["git", "-C", str(CLONE)]
    head = check_output([*git, "rev-parse", "HEAD"], text=True).strip()
    if head != PLANTDOC_COMMIT:
        raise SystemExit(
            f"PlantDoc clone is at {head[:12]}, expected {PLANTDOC_COMMIT[:12]}"
        )
    entries = check_output(
        [*git, "ls-tree", "-r", "-z", "HEAD", "--", "train", "test"]
    ).split(b"\0")
    count = 0

    with Popen([*git, "cat-file", "--batch"], stdin=PIPE, stdout=PIPE) as blobs:
        try:
            for entry in filter(None, entries):
                metadata, raw_path = entry.split(b"\t", 1)
                _, kind, object_id = metadata.split()
                if kind != b"blob":
                    continue

                source = PurePosixPath(raw_path.decode("utf-8"))
                blobs.stdin.write(object_id + b"\n")
                blobs.stdin.flush()
                header = blobs.stdout.readline().split()
                if len(header) != 3 or header[1] != b"blob":
                    raise RuntimeError(f"Git could not read {source}")

                size = int(header[2])
                content = blobs.stdout.read(size)
                if len(content) != size or blobs.stdout.read(1) != b"\n":
                    raise RuntimeError(f"Incomplete Git data for {source}")

                count += 1
                folder = DESTINATION.joinpath(*source.parts[:-1])
                folder.mkdir(parents=True, exist_ok=True)
                (folder / f"{count:04d}{source.suffix.lower()}").write_bytes(content)
        finally:
            blobs.stdin.close()

        if blobs.wait() != 0:
            raise SystemExit("Git could not finish reading the clone.")

    if count != EXPECTED_FILES:
        raise SystemExit(f"Expected {EXPECTED_FILES} files, extracted {count}.")
    print(f"Extracted {count} files into {DESTINATION.relative_to(PROJECT_ROOT)}.")
    print("Shared 10-class files: 966 (train 881, test 85).")


if __name__ == "__main__":
    main()
