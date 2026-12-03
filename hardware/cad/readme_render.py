"""Check or record which verified Fusion assembly the README image depicts."""

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CAD = ROOT / "hardware/cad"
IMAGE = ROOT / "docs/images/frikkbot.png"
RECORD = IMAGE.with_suffix(".json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=int, metavar="VERSION",
                        help="record a visually reviewed render for this assembly version")
    args = parser.parse_args()

    versions = [int(p.stem.removeprefix("assembly-v")) for p in CAD.glob("assembly-v*.json")]
    if not versions:
        raise ValueError("No verified assembly revision found in hardware/cad.")
    version = max(versions)
    assembly = json.loads((CAD / f"assembly-v{version}.json").read_text())
    if assembly["saved_and_reopened_version"] != version:
        raise ValueError(f"The v{version} assembly record disagrees with its filename.")

    image = IMAGE.read_bytes()
    if not image.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError(f"Expected a PNG image at {IMAGE.relative_to(ROOT)}.")
    expected = {"assembly_version": version, "png_sha256": hashlib.sha256(image).hexdigest()}
    if args.record is not None:
        if args.record != version:
            raise ValueError(f"Requested v{args.record}, but the current recorded assembly is v{version}.")
        RECORD.write_text(json.dumps(expected, indent=2) + "\n")
    elif not RECORD.is_file() or json.loads(RECORD.read_text()) != expected:
        raise ValueError(f"README render needs review for assembly v{version}. "
                         "See docs/cad-changes.md#refresh-the-readme-render.")

    print(f"README render matches the reviewed image for assembly v{version}.")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError) as error:
        raise SystemExit(str(error))
