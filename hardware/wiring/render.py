"""Generate frikkbot's wiring diagram and evidence-linked connection tables."""

import argparse
import csv
from copy import deepcopy
from dataclasses import replace
from itertools import count
from html import escape
from pathlib import Path
from urllib.parse import quote, urlsplit
from xml.etree import ElementTree as ET

from wiring_atlas import Cable, Circuit, ComponentEndpoint, PortEndpoint, SpliceEndpoint, auto_route, cable_rows, connection_rows, render_svg

from wiring_atlas.svg import _safe_id

from validate import PLACEMENT_TAG, ROOT, cable_memberships, ordered_cable_ends, repository_inputs


SVG = "http://www.w3.org/2000/svg"
CATALOG_URL = "https://github.com/VictorJohansen/frikkbot/blob/main/hardware/parts/catalog.md"


def possible_terminal_label(ids):
    return "One of " + ", ".join(ids)


def untraced_landing(components, references, source):
    """Draw the open end at a diagram reference, leaving the device's real screws intact."""
    device = source["component"]
    if device not in references:
        reference = f"{device} (terminal unspecified)"
        while reference in components:
            reference += "?"
        components[reference] = {
            "label": f"Terminal unspecified · {components[device]['label']}",
            "kind": "external", "terminals": {},
        }
        references[device] = reference
    reference = references[device]
    terminals = components[reference]["terminals"]
    marker = f"?{len(terminals) + 1}"
    terminals[marker] = {"label": possible_terminal_label(source["possible_terminals"])}
    return {"component": reference, "terminal": marker}


def atlas_circuit(wiring, interfaces, model_names):
    components = deepcopy(wiring.get("boundaries", {}))
    device_labels = wiring.get("device_labels", {})
    for device in wiring["devices"]:
        tag = device if isinstance(device, str) else device["id"]
        model = tag.rsplit("-", 1)[0]
        interface = interfaces["models"][model]
        components[tag] = {k: deepcopy(v) for k, v in interface.items() if k != "sources"}
        components[tag]["label"] = device_labels.get(tag, model_names[model])
    topology = {}
    for kind in ("cables", "wires"):
        topology[kind] = {
            key: {k: v for k, v in record.items() if k not in ("model", "evidence", "note", "type")}
            for key, record in wiring.get(kind, {}).items()
        }
    # A core can stop at a declared cable end. Other port-level wire ends
    # still need distinct drawing anchors to render their individual paths.
    wires = topology["wires"]
    memberships = cable_memberships(wiring, components)
    sequences = {}
    references = {}
    for key in sorted(wires):
        wire = wires[key]
        cable = topology["cables"].get(wire.get("cable"), {})
        # Inference describes our evidence for a landing; Atlas needs only its topology.
        ends = [{k: v for k, v in end.items() if k != "inferred"} for end in wire["ends"]]
        landings = None
        if "ends" in cable and any("possible_terminals" in end for end in ends):
            landings = ordered_cable_ends(ends, cable["ends"], components, f"wires.{key}.ends", wire["cable"])
        for index, end in enumerate(ends):
            if "possible_terminals" in end:
                if landings is None:
                    ends[index] = untraced_landing(components, references, end)
                else:
                    ends[index] = landings[index]
                continue
            if "port" not in end or end in cable.get("ends", ()):
                continue
            component, port = end["component"], end["port"]
            interface = components[component]
            terminals = interface.setdefault("terminals", {})
            members = interface["ports"][port].setdefault("terminals", [])
            if not members:
                # The first drawing anchor makes membership explicit in Atlas. Retain
                # real contacts that existing cables already associate with this port.
                members.extend(sorted(pin for (device, pin), owner in memberships.items()
                                      if device == component and owner == port))
            numbers = sequences.setdefault(component, count(1))
            anchor = f"?{next(numbers)}"
            while anchor in terminals:
                anchor = f"?{next(numbers)}"
            terminals[anchor] = {}
            members.append(anchor)
            ends[index] = {"component": component, "terminal": anchor}
        wires[key]["ends"] = ends
    return Circuit.from_dict({
        "schema_version": 1, "components": components, "splices": wiring.get("splices", {}), **topology
    })


def show_plug_ins(circuit, plug_ins):
    """Draw a directly fitted module at its host socket. Keep separately wired modules visible."""
    if not plug_ins:
        return circuit
    components = dict(circuit.components)
    keep_boxes = {record["socket"]["component"] for record in plug_ins.values()}
    for link in (*circuit.cables.values(), *circuit.wires.values()):
        keep_boxes.update(end.component for end in link.ends or () if not isinstance(end, SpliceEndpoint))
    for module, record in plug_ins.items():
        socket = record["socket"]
        host = components[socket["component"]]
        port = host.ports[socket["port"]]
        ports = dict(host.ports)
        ports[port.id] = replace(port, label=f"{circuit.components[module].label} · {module}")
        components[host.id] = replace(host, ports=ports)
        if module not in keep_boxes:
            del components[module]
    return replace(circuit, components=components)


def render_route_labels(drawing, cable_types, *, theme, cutaway_ports):
    """Route by stable IDs, then let Atlas size and place the physical captions."""
    layout = auto_route(drawing)
    # Atlas 0.6 uses a cable's ID as its caption. Give the display copy unique
    # names, reserving room for each type even when several cables share it.
    names = {}
    cables = {}
    for key, cable in drawing.cables.items():
        caption = cable_types[key]
        name = caption
        suffix = count(2)
        while name in cables:
            name = f"{caption} ({next(suffix)})"
        names[key] = name
        cables[name] = replace(cable, id=name)
    wires = {
        key: replace(wire, cable=names[wire.cable] if wire.cable else None, core_id=None)
        for key, wire in drawing.wires.items()
    }
    drawing = replace(drawing, cables=cables, wires=wires)

    def named_ends(entries):
        return {(names[key], end): pin for (key, end), pin in entries.items()}

    layout = replace(
        layout,
        boxes={key: replace(box, cable_entries=named_ends(box.cable_entries))
               for key, box in layout.boxes.items()},
        cables={names[key]: path for key, path in layout.cables.items()},
        port_leads={names[key]: paths for key, paths in layout.port_leads.items()},
        port_attached_cables=frozenset(names[key] for key in layout.port_attached_cables),
        jacket_landings=named_ends(layout.jacket_landings),
    )
    root = ET.fromstring(render_svg(drawing, layout, title="frikkbot wiring diagram",
                                    theme=theme, cutaway_ports=cutaway_ports))
    # Restore the record IDs used by the SVG fragments and the catalog links.
    original = {name: key for key, name in names.items()}
    for group in root.findall(".//*[@data-cable-id]"):
        key = original[group.get("data-cable-id")]
        group.set("data-cable-id", key)
        group.set("id", _safe_id("cable", key))
        group.find("{*}title").text = cable_types[key]
        label = group.find("{*}text[@class='wire-label']")
        if label is not None:
            label.text = cable_types[key]
    for group in root.findall(".//*[@data-wire-id]"):
        colors = "/".join(drawing.wires[group.get("data-wire-id")].colors)
        group.find("{*}title").text = colors or "Wire"
        if not colors:
            for item in group.findall("{*}text") + group.findall("{*}line[@class='label-leader']"):
                group.remove(item)
    for group in root.findall(".//*[@data-splice-id]"):
        for item in group.findall("{*}text") + group.findall("{*}title"):
            group.remove(item)
        group.set("aria-label", "Wire splice")
    return root


def render_plug_in_diagram(circuit, plug_ins, *, cable_types=None, theme="light"):
    drawing = show_plug_ins(circuit, plug_ins)
    cables = dict(drawing.cables)
    captions = {key: (cable_types or {}).get(key, "Cable") for key in cables}
    direct_fits = {}
    fitted_ports = set()
    numbers = count(1)
    for module, record in sorted(plug_ins.items()):
        if module not in drawing.components:
            continue
        # Atlas routes between two ports using a cable. Use this edge only for
        # layout, crossings and label placement, then draw it as a direct fit.
        ends = (PortEndpoint(module, record["plug"]), PortEndpoint(**record["socket"]))
        while True:
            n = next(numbers)
            label = "Direct fit" if n == 1 else f"Direct fit {n}"
            if label not in cables:
                break
        cables[label] = Cable(label, ends=ends)
        captions[label] = label
        direct_fits[label] = module
        fitted_ports.update(ends)

    cable_ports = None
    if direct_fits:
        cable_ports = [PortEndpoint(key, port) for key, device in drawing.components.items()
                       for port in device.ports if PortEndpoint(key, port) not in fitted_ports]
    root = render_route_labels(replace(drawing, cables=cables), captions, theme=theme,
                               cutaway_ports=cable_ports)
    if not direct_fits:
        return ET.tostring(root, encoding="unicode")
    for group in root.findall(".//*[@data-cable-id]"):
        label = group.get("data-cable-id")
        if label not in direct_fits:
            continue
        module = direct_fits[label]
        del group.attrib["data-cable-id"]
        group.set("data-plug-in-id", module)
        group.set("id", f"direct-fit-{module}")
        # Drop the jacket outline and end caps. Keep the routed stroke, its
        # crossing mask, the endpoint description and the collision-placed label.
        outline, stroke = group.findall(f"{{{SVG}}}path")
        group.remove(outline)
        for cap in group.findall(f"{{{SVG}}}rect"):
            group.remove(cap)
        stroke.set("stroke-width", "3")
        stroke.set("stroke-dasharray", "8 5")
    root.find(f"{{{SVG}}}desc").text = (
        f"{len(drawing.components)} components, {len(drawing.wires)} wires, "
        f"{len(drawing.cables)} cables, {len(drawing.splices)} splices, "
        f"{len(drawing.jumper_bars)} jumper bars. Dashed lines mark direct plug-in connections."
    )
    return ET.tostring(root, encoding="unicode")


def link_tag_labels(svg, devices, cables, *, background=None):
    """Prepare the drawing's visible labels and catalog links."""
    ET.register_namespace("", SVG)
    root = ET.fromstring(svg)
    root.set("role", "group")
    if background:
        root.set("style", f"background-color:{background}")
    targets = {}

    def catalog_link(model):
        return ET.Element(f"{{{SVG}}}a", {"href": f"{CATALOG_URL}#{model.lower()}"})

    def link_placement(label, tag, model, prefix=""):
        # Releasing a drag inside one SVG anchor can still follow its link.
        # Two adjacent anchors let a drag across the tag select it without navigating.
        family = tag.rsplit("-", 2)[0]
        label.set("data-placement-tag", tag)
        label.text = None
        if prefix:
            ET.SubElement(label, f"{{{SVG}}}tspan", {"class": "tag-prefix"}).text = prefix
        first = catalog_link(model)
        first.set("aria-label", f"{tag} in the parts catalog")
        first.text = family
        label.append(first)
        second = catalog_link(model)
        second.set("tabindex", "-1")
        second.set("aria-hidden", "true")
        second.text = tag[len(family):]
        label.append(second)
        return first

    for group in root.iter(f"{{{SVG}}}g"):
        cable_id = group.get("data-cable-id")
        if cable_id is not None:
            model = cables[cable_id].get("model")
            label = group.find("{*}text[@class='wire-label']")
            if model and label is not None:
                link = catalog_link(model)
                ET.SubElement(link, f"{{{SVG}}}title").text = f"{label.text} · {model}"
                group[list(group).index(label)] = link
                link.append(label)
                targets["cable", cable_id] = (link, model)
            continue

        tag = group.get("data-component-id")
        if tag in devices and PLACEMENT_TAG.fullmatch(tag):
            model = tag.rsplit("-", 1)[0]
            code = group.find("{*}text[@class='code']")
            link = link_placement(code, tag, model)
            targets["device", tag] = (link, model)

        if "data-port-id" in group.attrib:
            for label in group.findall("{*}text[@class='label']"):
                name, separator, tag = (label.text or "").rpartition(" · ")
                if not separator or tag not in devices or not PLACEMENT_TAG.fullmatch(tag):
                    continue
                # A fitted driver's name and tag share one positioned line of SVG text.
                model = tag.rsplit("-", 1)[0]
                link = link_placement(label, tag, model, name + separator)
                # Prefer the component heading when this module also has its own box.
                targets.setdefault(("device", tag), (link, model))
    for (kind, name), (link, model) in targets.items():
        link.set("id", f"locate-{kind}-{quote(name, safe='')}")
        link.set("data-part-model", model)
        link.set("data-part-use", name)
    ET.SubElement(root, f"{{{SVG}}}style").text = (
        "a,a>text{text-decoration:underline}"
        "[data-component-id] .name,.tag-prefix{user-select:none;-webkit-user-select:none}"
        "[data-placement-tag]{-webkit-user-select:text;user-select:text}"
        # WebKit requires atomic selection in SVG text containing multiple links.
        "@supports (font:-apple-system-body){[data-placement-tag]{-webkit-user-select:all;user-select:all}}"
        "[data-placement-tag] a{-webkit-user-drag:none}"
        "a:target,a:target>text,[data-placement-tag] a:target+a{fill:#172832;stroke:#ffdf78;"
        "stroke-width:5;stroke-linejoin:round;paint-order:stroke}"
    )
    return ET.tostring(root, encoding="unicode")


MARKDOWN_PUNCTUATION = str.maketrans({char: f"&#{ord(char)};" for char in r"\|`*~[]!"})


def cell(value):
    """Preserve labels literally inside a Markdown table."""
    return "<br>".join(escape(value, quote=False).translate(MARKDOWN_PUNCTUATION).splitlines())


def named(contact):
    return cell(contact.id + (f" ({contact.label})" if contact.label else ""))


def endpoint(circuit, end):
    if isinstance(end, SpliceEndpoint):
        splice = circuit.splices[end.splice]
        return cell(f"{splice.label} ({splice.id})" if splice.label else f"Splice {splice.id}")
    component = circuit.components[end.component]
    device = cell(f"{component.label} ({component.id})")
    if isinstance(end, ComponentEndpoint):
        return device + "<br>Direct entry"
    if isinstance(end, PortEndpoint):
        return device + "<br>" + named(component.ports[end.port])
    side = end.side.upper() if end.side else ""
    return device + "<br>" + side + named(component.terminals[end.terminal])


def connection_note(record, observations):
    refs = []
    for observation in record.get("evidence", []):
        key = (observation["scope"], observation["source"])
        number = observations.setdefault(key, len(observations) + 1)
        refs.append(f"[{number}](#evidence-{number})")
    return " ".join(filter(None, (cell(record.get("note", "")), ", ".join(refs)))) or "—"


def source_link(source):
    # Evidence uses public URLs or repository-root paths. Explicit ./ or ../
    # paths already start from hardware/wiring/ where the table is published.
    if not urlsplit(source).scheme and not source.startswith(("../", "./", "#")):
        source = "../../" + source
    return "[Source](<" + quote(source, safe="/:?#@!$&'()*+,;=~%") + ">)"


def interface_table(circuit, drawing_anchors, drawing_references):
    lines = [
        "## Component interfaces", "",
        "This inventory includes the documented ports and terminals on each device. "
        "The cable and wire tables above identify which connections have been recorded.", "",
        "| Component | Ports and their contacts | Other terminals |",
        "| --- | --- | --- |",
    ]
    for key, component in sorted(circuit.components.items()):
        if key in drawing_references:
            continue
        assigned = set()
        ports = []
        for port in component.ports.values():
            label = named(port)
            if port.connector_type:
                label += " · " + cell(port.connector_type)
            contacts = [named(component.terminals[contact]) for contact in port.terminals
                        if (key, contact) not in drawing_anchors]
            if contacts:
                label += " — " + ", ".join(contacts)
            assigned.update(port.terminals)
            ports.append(label)
        other = []
        for terminal, contact in component.terminals.items():
            if terminal in assigned:
                continue
            if component.kind == "rack":
                other.append("A" + cell(terminal) + " ↔ B" + named(contact))
            else:
                other.append(named(contact))
        name = cell(f"{component.label} ({key})")
        if match := PLACEMENT_TAG.fullmatch(key):
            catalog = f"../parts/catalog.md#{match[1].lower()}"
            name = f'<a id="{key.lower()}"></a>{cell(component.label)} ([{key}]({catalog}))'
        values = [name, "<br>".join(ports) or "—", "<br>".join(other) or "—"]
        lines.append("| " + " | ".join(values) + " |")
    return lines


def connection_guide(circuit, wiring):
    observations = {}
    drawing_anchors = set()
    drawing_references = set()
    lines = [
        "# frikkbot wiring connections", "",
        "<picture>",
        '  <source media="(prefers-color-scheme: dark)" srcset="diagram-dark.svg">',
        '  <img src="diagram.svg" alt="frikkbot wiring diagram showing devices, cables and terminal connections">',
        "</picture>", "",
        "Open the full-size SVG in [light](diagram.svg?raw=true) or [dark](diagram-dark.svg?raw=true).", "",
        "Click a device tag or an underlined cable name to open its parts catalog entry. "
        "To copy a tag, drag from its first character to its last and copy the selection. "
        "The [cable table](#cables) and "
        "[component interface table](#component-interfaces) carry the same links.", "",
        "The diagram shows the configured wiring. Individual conductors run to their assigned terminals. "
        "Where only a plug is identified, the cable jacket ends at the plug.", "",
        "[Schematic IDs for rear blade terminals](README.md#rear-terminal-labels) · "
        "[Connector views and wiring baseline](README.md#connector-views)", "",
        "## Cables", "",
        "Each row identifies a cable or a jacketed section. Individual conductor landings appear in the wire table.", "",
        "| Cable ID | Type | Endpoints | Jacket color | Part model | Notes |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    port_pairs = {row.cable_id: row.ends for row in cable_rows(circuit)}
    members = {wire.cable for wire in circuit.wires.values() if wire.cable}
    for key, cable in sorted(circuit.cables.items()):
        record = wiring["cables"][key]
        if key in port_pairs:
            ends = "<br>↔<br>".join(endpoint(circuit, end) for end in port_pairs[key])
        elif key in members:
            ends = "See individual wire segments below"
        else:
            ends = "Cable endpoints unrecorded"
        model = record.get("model")
        model_link = f"[{model}](../parts/catalog.md#{model.lower()})" if model else "—"
        values = [cell(key), cell(record.get("type", "Cable")), ends, cell("/".join(cable.colors)) or "—",
                  model_link, connection_note(record, observations)]
        lines.append("| " + " | ".join(values) + " |")
    lines.extend(["", "## Individual wire segments", ""])
    rows = connection_rows(circuit)
    if rows:
        lines.extend([
            "| Wire | End A | End B | Cable | Core | Color | Notes |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ])
        for row in rows:
            record = wiring["wires"][row.wire_id]
            ends = []
            for end, source in zip(row.ends, record["ends"]):
                if "possible_terminals" in source:
                    device = circuit.components[source["component"]]
                    landings = possible_terminal_label(source["possible_terminals"])
                    ends.append(cell(f"{device.label} ({device.id})") + "<br>" + cell(landings))
                    if end.component != device.id:
                        drawing_references.add(end.component)
                elif isinstance(end, (PortEndpoint, ComponentEndpoint)):
                    ends.append(endpoint(circuit, end) + " · contact unspecified")
                elif "port" in source:
                    drawing_anchors.add((end.component, end.terminal))
                    port = PortEndpoint(end.component, source["port"])
                    ends.append(endpoint(circuit, port) + " · contact unspecified")
                else:
                    ends.append(endpoint(circuit, end))
            values = [cell(row.wire_id), *ends,
                      cell(row.cable or "—"), cell(row.core_id or "—"),
                      cell("/".join(row.colors)) or "—", connection_note(record, observations)]
            lines.append("| " + " | ".join(values) + " |")
    else:
        lines.append("No individual conductor connections are specified.")
    if drawing_anchors:
        lines.extend(["", "When a wire reaches a port with no contact assigned outside a declared cable end, "
                      "the diagram uses a separate `?` marker for that landing. "
                      "The number is a drawing reference. Two wires could share a physical contact."])
    if drawing_references:
        lines.extend(["", "A “Terminal unspecified” label lists the possible terminals for a loose "
                      "wire. The corresponding table row names the physical device."])
    if wiring.get("plug_ins"):
        lines.extend(["", "## Plug-in modules", "",
                      "| Module and plug | Host socket | Notes |", "| --- | --- | --- |"])
        for module, record in sorted(wiring["plug_ins"].items()):
            plug = PortEndpoint(module, record["plug"])
            socket = PortEndpoint(**record["socket"])
            cells = [endpoint(circuit, plug), endpoint(circuit, socket), connection_note(record, observations)]
            lines.append("| " + " | ".join(cells) + " |")
    lines.extend(["", *interface_table(circuit, drawing_anchors, drawing_references)])
    if observations:
        lines.extend(["", "## Evidence", ""])
        for (scope, source), number in observations.items():
            lines.append(f'- <a id="evidence-{number}"></a>**{number}.** {cell(scope)} {source_link(source)}')
    lines.extend(["", "Generated with `just wiring` from the [wiring record](wiring.json), "
                  "[model interfaces](../parts/interfaces.json) and [part names](../parts/parts-list.csv).", ""])
    return "\n".join(lines)


def render(root, *, check=False):
    wiring, interfaces, model_names = repository_inputs(root)
    circuit = atlas_circuit(wiring, interfaces, model_names)
    outputs = {}
    cable_types = {key: record.get("type", "Cable") for key, record in wiring.get("cables", {}).items()}
    for theme, name, background in (("light", "diagram.svg", None), ("dark", "diagram-dark.svg", "#0d1117")):
        svg = render_plug_in_diagram(circuit, wiring.get("plug_ins", {}), cable_types=cable_types, theme=theme)
        linked = link_tag_labels(svg, circuit.components, wiring.get("cables", {}), background=background)
        outputs[name] = linked + "\n"
    outputs["connections.md"] = connection_guide(circuit, wiring)
    folder = Path(root) / "hardware/wiring"
    stale = []
    for name, content in outputs.items():
        path = folder / name
        content = content.encode("utf-8")
        if path.is_file() and path.read_bytes() == content:
            continue
        if check:
            stale.append(name)
        else:
            path.write_bytes(content)
    if stale:
        raise ValueError(f"Run 'just wiring' to refresh {', '.join(stale)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="repository checkout root")
    parser.add_argument("--check", action="store_true", help="report missing or stale outputs")
    args = parser.parse_args()
    try:
        render(args.root, check=args.check)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"Wiring documentation: {error}\n")


if __name__ == "__main__":
    main()
