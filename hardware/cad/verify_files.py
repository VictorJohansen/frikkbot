"""Compare the local CAD and manufacturing files with their audit manifests."""
import csv
import hashlib
import json
from pathlib import Path

CAD = Path(__file__).resolve().parent
PRINTS = CAD.parent / "parts" / "print-files"


def indexed_files():
    for manifest in ("model-files.csv", "standalone-references.csv", "off-assembly-models.csv"):
        with (CAD / manifest).open(newline="", encoding="utf-8") as stream:
            for row in csv.DictReader(stream):
                yield CAD / row["file"], row["sha256"]
    print_index = json.loads((PRINTS / "print-index.json").read_text(encoding="utf-8"))
    for row in print_index["files"]:
        yield PRINTS / row["path"], row["sha256"]


def main():
    checked = 0
    failures = []
    for path, expected in indexed_files():
        if not path.is_file():
            failures.append(f"Missing {path}")
            continue
        with path.open("rb") as stream:
            digest = hashlib.sha256()
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() != expected:
            failures.append(f"Checksum mismatch in {path}")
        checked += 1
    if failures:
        raise SystemExit("\n".join(failures))
    print(f"Verified {checked} local CAD and print files.")


if __name__ == "__main__":
    main()
