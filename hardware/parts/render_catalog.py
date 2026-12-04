"""Generate the model and placement indexes from the reviewed hardware records."""
import argparse
import csv
import io
import json
import os
import re
import struct
from collections import defaultdict
from html import escape
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree

from builder_files import builder_files, render_downloads
from catalog_io import atomic_write, catalog_lock

PARTS = Path(__file__).resolve().parent
CAD = PARTS.parent / "cad"
ROOT = PARTS.parent.parent
BUILD_SCOPES = {"Assembly model", "Documented design", "Physical build"}
PLACEMENT_TAG = re.compile(r"[A-Z]{3}-[A-Z]{3}-[0-9]{3}-[0-9]{3}")
LINK_LABEL_ESCAPES = str.maketrans({c: f"&#{ord(c)};" for c in "\\[]*_`~|!\r\n"})


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def derive_placed_parts(path, placements, wiring_placements=()):
    """Update placed quantities and tags, retaining the authored CSV around affected rows."""
    by_model = defaultdict(list)
    seen_placements = set()
    cad_models = {row["model_tag"] for row in placements}
    for row in [*placements, *wiring_placements]:
        tag, model = row["placement_tag"], row["model_tag"]
        if not model or not PLACEMENT_TAG.fullmatch(tag) or tag.endswith("-000"):
            raise ValueError(f"Missing model or invalid placement tag: {tag!r}, {model!r}")
        if tag.rsplit("-", 1)[0] != model or tag in seen_placements:
            raise ValueError(f"Duplicate placement or mismatched model: {tag}, {model}")
        seen_placements.add(tag)
        by_model[model].append(tag)

    with path.open(encoding="utf-8", newline="") as stream:
        lines = stream.readlines()
    reader = csv.DictReader(lines)
    columns = reader.fieldnames
    start = reader.line_num
    output = lines[:start]
    seen_models = set()
    records = []
    for row in reader:
        model = row["model_tag"]
        if not model or model in seen_models:
            raise ValueError(f"Missing or duplicate model tag in parts-list.csv: {model!r}")
        seen_models.add(model)
        tags = sorted(by_model.get(model, ()))
        used_in = " ".join(tags)
        quantity = row["quantity"]
        if row["scope"] not in BUILD_SCOPES:
            quantity = ""
        elif model in cad_models or row["scope"] == "Assembly model":
            quantity = str(len(tags))
        elif tags and quantity and int(quantity) < len(tags):
            raise ValueError(f"{model} has {len(tags)} installed placements but a build quantity of {quantity}")
        original = lines[start:reader.line_num]
        start = reader.line_num
        if (row["used_in"], row["quantity"]) == (used_in, quantity):
            output.extend(original)
        else:
            row["used_in"], row["quantity"] = used_in, quantity
            # DictReader permits empty lines between records. Preserve them and the original
            # newline convention even when the edited row contains quoted multiline fields.
            while original and not original[0].strip():
                output.append(original.pop(0))
            end = re.search(r"(\r\n|\n|\r)$", original[-1])
            newline = end[0] if end else "\n"
            buffer = io.StringIO(newline="")
            csv.DictWriter(buffer, columns, lineterminator=newline).writerow(row)
            formatted = buffer.getvalue()
            output.append(formatted if end else formatted[:-len(newline)])
        records.append(row)
    output.extend(lines[start:])
    unknown = set(by_model) - seen_models
    if unknown:
        raise ValueError(f"Placements refer to unknown model tags: {', '.join(sorted(unknown))}")
    return records, "".join(output)


def table_cell(value):
    return value.replace("|", "&#124;").replace("\n", " ").strip()


def local_link(label, path):
    filename, _, anchor = path.partition("#")
    target = Path(filename)
    if target.is_absolute() or ".." in target.parts:
        raise ValueError(f"Expected a repository-relative path, got {path}")
    url = quote(os.path.relpath(ROOT / target, PARTS))
    return f"[{label}]({url}{'#' + quote(anchor) if anchor else ''})"


def read_preview_sizes(directory):
    sizes = {}
    for path in directory.glob("*.png"):
        with path.open("rb") as stream:
            header = stream.read(24)
        if not header.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR") or len(header) != 24:
            raise ValueError(f"Invalid PNG header in {path}")
        sizes[path.name] = struct.unpack(">II", header[16:])
        if 0 in sizes[path.name]:
            raise ValueError(f"Invalid image dimensions in {path}")
    return sizes


def preview_image(row, preview_sizes, *, thumbnail=False):
    filename = f"{row['model_tag']}.png"
    if filename not in preview_sizes:
        return "—" if thumbnail else ""
    path = f"previews/{filename}"
    alt = escape(f"CAD view of {row['part']}")
    source_width, source_height = preview_sizes[filename]
    width = 65 if thumbnail else 240
    height = max(1, round(width * source_height / source_width))
    dimensions = f'width="{width}" height="{height}"'
    if thumbnail:
        return f'[<img src="{path}" {dimensions} alt="Enlarge {table_cell(alt)}">]({path})'
    return f'<img src="{path}" {dimensions} alt="{alt}">'


def read_diagram_links(path):
    """Index the labeled uses in the published diagram by catalog model."""
    anchors = ElementTree.parse(path).findall(".//{http://www.w3.org/2000/svg}a[@data-part-model]")
    by_model = defaultdict(list)
    for anchor in sorted(anchors, key=lambda node: node.attrib["data-part-use"]):
        label = escape(anchor.attrib["data-part-use"], quote=False).translate(LINK_LABEL_ESCAPES)
        fragment = quote(anchor.attrib["id"], safe="")
        by_model[anchor.attrib["data-part-model"]].append(f"[{label}](../wiring/diagram.svg#{fragment})")
    return by_model


def render_catalog(records, acquisitions, wiring_tags, downloads=None, preview_sizes=None, diagram_links=None):
    downloads = downloads or {}
    preview_sizes = preview_sizes or {}
    diagram_links = diagram_links or {}
    references = defaultdict(list)
    for ref in read_rows(CAD / "standalone-references.csv"):
        references[ref["model_tag"]].append(ref)
    groups = defaultdict(list)
    for row in sorted(records, key=lambda r: r["model_tag"]):
        groups[row["model_tag"].rsplit("-", 1)[0]].append(row)
    lines = [
        "# frikkbot parts catalog", "",
        "The build list gives the quantity to obtain for one machine. CAD placements supply the "
        "quantities for modeled parts. An unknown quantity marks an installed item whose total is unresolved. "
        "Design options, spares and earlier models are listed separately. Select a model tag for specifications, "
        "sources, print files and the tags of its individual placements.", "",
        "[Tag guide](../../docs/part-tags.md) · [Sortable parts list](parts-list.csv) · "
        "[Placement index](../cad/placement-index.md) · [Materials and fixing sets](acquiring.csv) · "
        "[Builder downloads](downloads/README.md) · [Print records](print-files/README.md)", "",
        "[Parts for one machine](#parts-for-one-machine) · "
        "[Options, spares and earlier models](#options-spares-and-earlier-models) · "
        "[Model details](#model-details)", "",
        "## Parts for one machine", "",
        "| Preview | Model | Part | Quantity per build | How to obtain | Supplier or donor |",
        "| :---: | --- | --- | ---: | --- | --- |",
    ]
    ordered = sorted(records, key=lambda row: row["model_tag"])
    for row in ordered:
        if row["scope"] in BUILD_SCOPES:
            tag = row["model_tag"]
            source = row["purchase_source"] or "—"
            lines.append(f"| {preview_image(row, preview_sizes, thumbnail=True)} | [{tag}](#{tag.lower()}) | {table_cell(row['part'])} | "
                         f"{row['quantity'] or 'Unknown'} | {table_cell(row['how_to_obtain'])} | "
                         f"{table_cell(source)} |")
    lines += ["", "## Options, spares and earlier models", "",
              "These entries are outside the baseline build quantities. Some options have tagged positions in CAD.", "",
              "| Preview | Model | Part | Scope |", "| :---: | --- | --- | --- |"]
    for row in ordered:
        if row["scope"] not in BUILD_SCOPES:
            tag = row["model_tag"]
            lines.append(f"| {preview_image(row, preview_sizes, thumbnail=True)} | [{tag}](#{tag.lower()}) | "
                         f"{table_cell(row['part'])} | {table_cell(row['scope'])} |")
    lines += ["", "## Model details", "", " · ".join(f"[{code}](#{code.lower()})" for code in groups), ""]
    for family, rows in groups.items():
        lines += [f"### {family}", ""]
        for row in rows:
            tag = row["model_tag"]
            placements = row["used_in"].split()
            if placements:
                # Existing placement bookmarks should also open at the model heading.
                lines += ["".join(f'<a name="{key.lower()}"></a>' for key in placements), ""]
            lines += [f"#### {tag}", "", f"**{row['part']}** · {row['assembly']} · {row['scope']}", ""]
            if image := preview_image(row, preview_sizes):
                lines += [image, ""]
            lines += [row["specification"], ""]
            if row["scope"] in BUILD_SCOPES:
                basis = f" ({row['basis']})" if row["basis"] else ""
                lines += [f"**Quantity per build** · {row['quantity'] or 'Unknown'}{basis}", ""]
            lines += [f"**How to obtain** · {row['how_to_obtain']}", ""]
            if placements:
                links = []
                for key in placements:
                    index = "../wiring/connections.md" if key in wiring_tags else "../cad/placement-index.md"
                    anchor = key.lower()
                    links.append(f'[{key}]({index}#{anchor})')
                lines += ["**Used in** · " + " · ".join(links), ""]
            if tag in diagram_links:
                lines += ["**Wiring diagram** · " + " · ".join(diagram_links[tag]), ""]
            if tag in downloads:
                files = [f"[{p.suffix[1:].upper()}]({p.relative_to(PARTS)})" for p in downloads[tag]]
                lines += ["**Builder files** · " + " · ".join(files), ""]
            elif row["cad_file"]:
                lines += [f"**Archived CAD file** · `{row['cad_file']}` · [CAD access](../cad/README.md)", ""]
            if row["cad_basis"]:
                lines += [row["cad_basis"], ""]
            if references[tag]:
                lines += ["**Standalone part references** · [Source and verification register](../cad/standalone-references.csv)", ""]
                for ref in references[tag]:
                    lines += [ref["basis"] + f" · `{ref['file']}`", ""]
            if row["print_record"]:
                lines += [local_link("Print record", row["print_record"]), ""]
            supplier = row["purchase_source"]
            url = row["purchase_url"]
            if supplier or url:
                link = f"[{supplier or 'Product listing'}]({url})" if url else supplier
                lines += [f"**Supplier or donor** · {link}", ""]
            materials = acquisitions.get(tag, [])
            if materials:
                lines += ["**Materials and fixing sets**", ""]
                for item in materials:
                    sku = f" (`{item['supplier_sku']}`)" if item["supplier_sku"] else ""
                    lines.append(f"- {item['item']}{sku}. {item['detail']}")
                lines.append("")
            primary = row["source_record"]
            if primary:
                ref = f"[Reference]({primary})" if primary.startswith("https://") else local_link(primary, primary)
                lines += [ref, ""]
    return "\n".join(lines).rstrip() + "\n"


def render_placements(placements):
    """A placement may select several bodies, including a subset within a shared occurrence."""
    members = defaultdict(lambda: defaultdict(list))
    for body in read_rows(CAD / "body-map.csv"):
        if body["placement_tag"]:
            members[body["placement_tag"]][body["source_occurrence"]].append(body["source_body"])

    assembly_url = re.search(r"https://[^\s)]+\.autodesk360\.com/g/projects/[^\s)]+",
                             (CAD / "README.md").read_text(encoding="utf-8"))
    if not assembly_url:
        raise ValueError("Missing Fusion assembly URL in hardware/cad/README.md")
    groups = defaultdict(list)
    for row in sorted(placements, key=lambda p: p["placement_tag"]):
        groups[row["assembly"]].append(row)
    if {row["placement_tag"] for row in placements} != members.keys():
        raise ValueError("Placement tags disagree between placements.csv and body-map.csv")

    lines = [
        "# Fusion placement index", "",
        "Find a full tag here, open the [frikkbot assembly][fusion] and select that tag under "
        "**Selection Sets** in the Fusion browser. Each entry gives the source occurrence path and "
        "the selected bodies, including individual fasteners drawn in a shared occurrence. "
        "The source path identifies the module that owns the geometry.", "",
        "[Parts catalog](../parts/catalog.md) · [Fusion access](README.md) · "
        "[Finding tagged geometry](tag-migration.md) · [Placement data](placements.csv) · "
        "[Body data](body-map.csv)", "",
        " · ".join(f"[{group}](#{group.lower()})" for group in sorted(groups)), "",
    ]
    for group, rows in sorted(groups.items()):
        lines += [f"## {group}", ""]
        for row in rows:
            tag, model = row["placement_tag"], row["model_tag"]
            occurrences = members[tag]
            if (" | ".join(occurrences) != row["source_occurrences"]
                    or sum(len(bodies) for bodies in occurrences.values()) != int(row["selected_body_count"])):
                raise ValueError(f"Occurrence paths or member count disagree for {tag}")
            lines += [f"### {tag}", "",
                      f"**{row['part']}** · [Model {model}](../parts/catalog.md#{model.lower()})"
                      " · [Open assembly][fusion]", ""]
            for path, bodies in occurrences.items():
                parts = " › ".join(f"`{name}`" for name in path.split("+"))
                lines += [f"**Browser path** · {parts}", "",
                          f"**Selected {'body' if len(bodies) == 1 else 'bodies'}** · "
                          + " · ".join(f"`{name}`" for name in bodies), ""]
    lines += [f"[fusion]: {assembly_url[0]}"]
    return "\n".join(lines) + "\n"


def refresh_catalog(check):
    placements = read_rows(CAD / "placements.csv")
    wiring = json.loads((PARTS.parent / "wiring/wiring.json").read_text(encoding="utf-8"))
    wiring_placements = [
        {"placement_tag": device["id"], "model_tag": device["model"]}
        for device in wiring["devices"]
        if isinstance(device, dict)
    ]
    parts_csv = PARTS / "parts-list.csv"
    models, refreshed_parts = derive_placed_parts(parts_csv, placements, wiring_placements)
    acquisitions = defaultdict(list)
    for record in read_rows(PARTS / "acquiring.csv"):
        for tag in record["model_tags"].split():
            acquisitions[tag].append(record)
    unknown = set(acquisitions) - {model["model_tag"] for model in models}
    if unknown:
        raise ValueError(f"acquiring.csv refers to unknown model tags: {sorted(unknown)}")
    downloads = builder_files()
    preview_sizes = read_preview_sizes(PARTS / "previews")
    diagram_links = read_diagram_links(PARTS.parent / "wiring/diagram.svg")
    outputs = {
        parts_csv: refreshed_parts,
        PARTS / "catalog.md": render_catalog(models, acquisitions, {p["placement_tag"] for p in wiring_placements},
                                             downloads, preview_sizes, diagram_links),
        PARTS / "downloads/README.md": render_downloads(models, downloads),
        CAD / "placement-index.md": render_placements(placements),
    }
    stale = [path for path, text in outputs.items()
             if not path.exists() or path.read_bytes() != text.encode("utf-8")]
    if check and stale:
        paths = ", ".join(str(path.relative_to(ROOT)) for path in stale)
        raise SystemExit(f"Regenerate {paths} with just parts.")
    for path in stale:
        atomic_write(path, outputs[path].encode("utf-8"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check derived CSV columns and both generated indexes")
    args = parser.parse_args()
    with catalog_lock(PARTS):
        refresh_catalog(args.check)
