"""Index builder downloads against the model and print registers."""
import csv
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path


PARTS = Path(__file__).resolve().parent
DOWNLOADS = PARTS / "downloads"
CATEGORIES = {"print": "3D printed parts", "structure": "Structural parts", "wood": "Wood parts"}
WOOD_MATERIAL = re.compile(r"\b(?:plywood|wood|hardwood|softwood|MDF)\b", re.IGNORECASE)


def build_category(row):
    if row["how_to_obtain"] == "Print":
        return "print"
    if row["how_to_obtain"] in {"Fabricate", "Buy and cut"} and WOOD_MATERIAL.search(row["specification"]):
        return "wood"
    if row["model_tag"].startswith("STR-"):
        return "structure"
    return None


def builder_files():
    with (PARTS.parent / "cad/model-files.csv").open(encoding="utf-8", newline="") as stream:
        exports = {row["file"]: row for row in csv.DictReader(stream) if row["scope"] == "Assembly"}
    with (PARTS / "parts-list.csv").open(encoding="utf-8", newline="") as stream:
        parts = {row["model_tag"]: row for row in csv.DictReader(stream)}
    printables = json.loads((PARTS / "print-files/print-index.json").read_text(encoding="utf-8"))["tagged_models"]
    selected = defaultdict(list)
    for path in sorted(DOWNLOADS.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Builder downloads must be regular files: {path}")
        if path.is_dir() or path == DOWNLOADS / "README.md" or path.name == ".DS_Store":
            continue
        if path.parent.parent != DOWNLOADS or path.parent.name not in CATEGORIES:
            raise ValueError(f"Unexpected builder file {path.relative_to(DOWNLOADS)}")
        row = parts.get(path.stem)
        source = exports.get(f"models/{path.name}")
        if source is None or row is None or source["model_tag"] != path.stem:
            raise ValueError(f"Unregistered builder file {path.name}")
        if row["scope"] != "Assembly model" or build_category(row) != path.parent.name:
            raise ValueError(f"{path.name} is outside the builder download selection")
        if path.suffix == ".stl":
            record = printables.get(path.stem, {})
            if path.parent.name != "print" or record.get("part_geometry") != f"../../cad/models/{path.name}":
                raise ValueError(f"{path.name} has no matching manufacturing STL record")
        elif path.suffix != ".step":
            raise ValueError(f"Unknown builder file format {path.name}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != source["sha256"]:
            raise ValueError(f"Builder file differs from its registered export: {path.name}")
        selected[path.stem].append(path)
    return selected


def render_downloads(parts, downloads):
    lines = [
        "# Builder downloads", "",
        "Download the millimetre STL to slice a printed part, or open the STEP for solid geometry. "
        "For measured or supplier parts the STEP shows the project's fit reference. "
        "The [parts catalog](../catalog.md) gives the quantity, specification, and source of each model.", "",
        "[Print-oriented meshes](../print-files/README.md#assembly-printables) · "
        "[Bambu P1S plate projects and sliced jobs](../print-files/README.md#bambu-p1s-print-jobs)", "",
    ]
    for category, group in CATEGORIES.items():
        lines.extend([f"## {group}", "", "| Part | Model | Files |", "| --- | --- | --- |"])
        for row in sorted(parts, key=lambda item: item["model_tag"]):
            tag = row["model_tag"]
            matches = [p for p in downloads.get(tag, ()) if p.parent.name == category]
            if matches:
                files = " · ".join(f"[{p.suffix[1:].upper()}]({p.relative_to(DOWNLOADS)})" for p in matches)
                name = row["part"].replace("|", "&#124;")
                lines.append(f"| {name} | [{tag}](../catalog.md#{tag.lower()}) | {files} |")
        lines.append("")
    lines.extend([
        "## Other build files", "",
        "The [print register](../print-files/README.md) also identifies seven Leondex-derived "
        "radial gantry parts. Their redistribution terms and the tooth-profile terms for the "
        "[160-tooth platter pulley](../catalog.md#trn-pul-005) are under review. "
        "For T2020 and T2040 profiles, use the [profile specifications and lengths](../catalog.md#str-ext). "
        "Their supplier-derived sections are outside the downloadable set.", "",
        "Find each file's SHA-256 in the [export manifest](../../cad/model-files.csv). "
        "Run `just parts-check` in a checkout to verify the selected files and the generated catalog.",
    ])
    return "\n".join(lines) + "\n"
