"""Render the print guide from the tagged manufacturing manifest."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from builder_files import builder_files
from catalog_io import atomic_write


PRINTS = Path(__file__).resolve().parent / "print-files"


def print_downloads(index, root=PRINTS):
    """Resolve checked-in print inputs and verify that sliced downloads reproduce the recorded program."""
    links = {}
    programs = {plate["sliced"]: plate["embedded_gcode_sha256"] for plate in index["plates"].values()}
    for entry in index["files"]:
        if "download" not in entry:
            continue
        name = Path(entry["download"])
        if len(name.parts) != 2 or (name.parent.name, name.suffix) not in {("meshes", ".stl"), ("jobs", ".3mf")}:
            raise ValueError(f"Unexpected print download path: {name}")
        path = root / name
        if path.is_symlink() or path.parent.is_symlink() or not path.is_file():
            raise ValueError(f"Missing or indirect print download: {name}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != entry.get("download_sha256", entry["sha256"]):
            raise ValueError(f"Print download differs from its manifest: {name}")
        if entry["path"] in programs:
            with ZipFile(path) as archive:
                files = [member for member in archive.namelist() if member.endswith(".gcode")]
                if len(files) != 1 or hashlib.sha256(archive.read(files[0])).hexdigest() != programs[entry["path"]]:
                    raise ValueError(f"Sliced download differs from the recorded printer program: {name}")
        links[entry["path"]] = name.as_posix()
    files = {path.relative_to(root).as_posix() for folder in ("jobs", "meshes")
             for path in (root / folder).rglob("*") if path.is_file() and path.name != ".DS_Store"}
    if files != set(links.values()) or len(links) != len(files):
        raise ValueError("Print downloads and the manufacturing manifest disagree")
    return links


def model_row(tag, model, downloads, manufacturing):
    inputs = model["print_inputs"]
    projects = dict.fromkeys(a["editable_project"] for a in inputs if "editable_project" in a)
    plates = dict.fromkeys(plate for a in inputs for plate in a["plates"])
    links = [f"[{plate}](#plate-{plate})" for plate in plates]
    links.extend(f"[Editable project](#project-{name.lower()})" for name in projects)
    stls = [f"[CAD STL](../{path.relative_to(PRINTS.parent)})" for path in downloads.get(tag, ()) if path.suffix == ".stl"]
    for variant in inputs:
        for mesh in variant.get("meshes", []):
            if mesh in manufacturing:
                stls.append(f'[Print STL · {variant["part_revision"]}]({manufacturing[mesh]})')
    return (
        f'| <a id="model-{tag.lower()}"></a>[`{tag}`](../catalog.md#{tag.lower()}) '
        f'{model["name"]} | {" · ".join(stls) or "Archive record"} | {" · ".join(links) or "—"} '
        f'| {model["revision_note"]} |'
    )


def render(index):
    downloads = builder_files()
    manufacturing = print_downloads(index)
    lines = [
        "# Print files", "",
        "The CAD STL follows the assembly orientation. The print STL is the archived input mesh for the named revision, "
        "in its recorded orientation. "
        "The [parts list](../catalog.md) gives the quantity per build. An original plate may "
        "include extra copies or parts from other revisions.", "",
        "The [print manifest](print-index.json) records the model revisions, plate quantities, "
        "printer settings, historical mesh paths and SHA-256 checksums. Published geometry is listed in "
        "[builder downloads](../downloads/README.md).", "",
    ]
    models = index["tagged_models"]
    for title, active in (("Assembly printables", True), ("Options and other catalogued designs", False)):
        lines.extend([f"## {title}", "",
                      "| Model | Geometry | Plate or job | Revision |",
                      "| --- | --- | --- | --- |"])
        for tag, model in sorted(models.items()):
            if (model["scope"] == "assembly") == active:
                lines.append(model_row(tag, model, downloads, manufacturing))
        lines.append("")
    lines.extend([
        "## Bambu P1S print jobs", "",
        "These jobs use the Bambu Lab P1S and a 0.4 mm nozzle. The project can be re-sliced. "
        "The sliced file contains the recorded printer program. Select a compatible printer, "
        "nozzle and material when preparing your own job.", "",
        "Downloadable plates contain only parts in the builder selection. Mixed or earlier plates are listed by archive filename. "
        "The blank-cover plates share one sliced file. Copies with slicer account metadata removed have their own "
        "`download_sha256` in the [manifest](print-index.json). The embedded G-code matches the recorded job byte for byte.", "",
        "| Plate | Editable plate | Sliced program | Material and layer height | Recorded outcome |",
        "| --- | --- | --- | --- | --- |",
    ])
    for name, plate in index["plates"].items():
        profile = plate["profile"]
        material = ", ".join(dict.fromkeys(profile["filament_settings_id"]))
        project, program = (f"[{label}]({manufacturing[plate[field]]})" if plate[field] in manufacturing
                            else f'`{Path(plate[field]).name}`'
                            for field, label in (("project", "Plate project"), ("sliced", "Sliced job")))
        lines.append(f'| <a id="plate-{name}"></a>{plate["title"]} (`{name}`) '
                     f'| {project} | {program} '
                     f'| {material}, {profile["layer_height"]} mm | {plate["recorded_outcome"]} |')
    lines.extend(["", "## Leondex editable projects", "",
                  "These source projects contain slicer settings for the actuator parts. "
                  "The exact sliced jobs used on the machine are unknown.", "",
                  "| Project | Nozzle | Material | Layer height |", "| --- | --- | --- | --- |"])
    for name, project in index["upstream_editable_projects"].items():
        profile = project["profile"]
        lines.append(f'| <a id="project-{name.lower()}"></a>{name} '
                     f'| {profile["nozzle_mm"]} mm | {profile["filament"]} | {profile["layer_height_mm"]} mm |')
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report a stale print guide")
    args = parser.parse_args()
    index = json.loads((PRINTS / "print-index.json").read_text(encoding="utf-8"))
    output = render(index).encode()
    path = PRINTS / "README.md"
    if path.is_file() and path.read_bytes() == output:
        return
    if args.check:
        raise SystemExit("Print guide is stale. Run just parts.")
    atomic_write(path, output)


if __name__ == "__main__":
    main()
