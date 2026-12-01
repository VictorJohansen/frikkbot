"""Render the print guide from the tagged manufacturing manifest."""
import argparse
import json
from pathlib import Path
from urllib.parse import quote

from catalog_io import atomic_write


PRINTS = Path(__file__).resolve().parent / "print-files"


def link(label, path):
    return f"[{label}]({quote(path)})"


def model_row(tag, model):
    inputs = model["print_inputs"]
    projects = dict.fromkeys(a["editable_project"] for a in inputs if "editable_project" in a)
    plates = dict.fromkeys(plate for a in inputs for plate in a["plates"])
    links = [f"[{plate}](#plate-{plate})" for plate in plates]
    links.extend(f"[Editable project](#project-{name.lower()})" for name in projects)
    extension = Path(model["part_geometry"]).suffix[1:].upper()
    downloads = [link(extension, model["part_geometry"])]
    for item in inputs:
        downloads.extend(link(f"{item['part_revision']} mesh", mesh) for mesh in item["meshes"])
    return (
        f'| <a id="model-{tag.lower()}"></a>[`{tag}`](../catalog.md#{tag.lower()}) '
        f'{model["name"]} | {" · ".join(downloads)} | {" · ".join(links) or "—"} '
        f'| {model["revision_note"]} |'
    )


def render(index):
    lines = [
        "# Print files", "",
        "Use the tagged assembly STL for the modeled part in millimetres. The second mesh, "
        "where available, is the input associated with the recorded print or editable plate. "
        "The [parts list](../catalog.md) gives the quantity per build. An original plate may "
        "include extra copies or parts from other revisions.", "",
        "The [print manifest](print-index.json) records the model revisions, plate quantities, "
        "printer settings, mesh comparisons and SHA-256 checksums. The local file bundle "
        "provides the download targets during review. From the repository root, run "
        "`just parts-files-check` to verify the bundle.", "",
    ]
    models = index["tagged_models"]
    for title, active in (("Assembly printables", True), ("Options and other catalogued designs", False)):
        lines.extend([f"## {title}", "",
                      "| Model | Geometry | Plate or job | Revision |",
                      "| --- | --- | --- | --- |"])
        for tag, model in sorted(models.items()):
            if (model["scope"] == "assembly") == active:
                lines.append(model_row(tag, model))
        lines.append("")
    lines.extend([
        "## Bambu P1S print jobs", "",
        "These jobs use the Bambu Lab P1S and a 0.4 mm nozzle. The project can be re-sliced. "
        "The sliced file contains the recorded printer program. Select a compatible printer, "
        "nozzle and material when preparing your own job.", "",
        "| Plate | Editable plate | Sliced program | Material and layer height | Recorded outcome |",
        "| --- | --- | --- | --- | --- |",
    ])
    for name, plate in index["plates"].items():
        profile = plate["profile"]
        material = ", ".join(dict.fromkeys(profile["filament_settings_id"]))
        lines.append(f'| <a id="plate-{name}"></a>{plate["title"]} (`{name}`) '
                     f'| {link("3MF", plate["project"])} | {link("G-code 3MF", plate["sliced"])} '
                     f'| {material}, {profile["layer_height"]} mm | {plate["recorded_outcome"]} |')
    lines.extend(["", "## Leondex editable projects", "",
                  "These source projects contain slicer settings for the actuator parts. "
                  "The exact sliced jobs used on the machine are unknown.", "",
                  "| Project | Nozzle | Material | Layer height |", "| --- | --- | --- | --- |"])
    for name, project in index["upstream_editable_projects"].items():
        profile = project["profile"]
        lines.append(f'| <a id="project-{name.lower()}"></a>{link(name, project["project"])} '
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
