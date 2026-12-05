"""Validate frikkbot's part interfaces and wiring references, including partial pinouts."""

import argparse
import csv
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
PLACEMENT_TAG = re.compile(r"([A-Z]{3}-[A-Z]{3}-[0-9]{3})-([0-9]{3})")


def load_json(path):
    """Read UTF-8 JSON without silently replacing duplicate IDs or fields."""
    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key {key!r}")
            result[key] = value
        return result

    path = Path(path)
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from error


def text(value, where):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{where}: expected nonblank text")
    return value


def object_map(value, where):
    if not isinstance(value, dict):
        raise ValueError(f"{where}: expected an object")
    for key in value:
        text(key, f"{where} key")
    return value


def fields(value, where, allowed, required=()):
    object_map(value, where)
    unexpected = value.keys() - set(allowed)
    if unexpected:
        raise ValueError(f"{where}: unsupported field(s) {', '.join(sorted(unexpected))}")
    missing = set(required) - value.keys()
    if missing:
        raise ValueError(f"{where}: missing field(s) {', '.join(sorted(missing))}")


def array(value, where):
    if not isinstance(value, list):
        raise ValueError(f"{where}: expected an array")
    return value


def strings(value, where):
    return [text(item, f"{where}[{i}]") for i, item in enumerate(array(value, where))]


def version(doc, where):
    supplied = doc.get("schema_version", 1)
    if type(supplied) is not int or supplied != 1:
        raise ValueError(f"{where}.schema_version: expected 1")


def validate_interfaces(doc, model_tags):
    fields(doc, "interfaces", {"schema_version", "models"}, {"schema_version", "models"})
    version(doc, "interfaces")
    for model, record in object_map(doc["models"], "models").items():
        where = f"models.{model}"
        if model not in model_tags:
            raise ValueError(f"{where}: unknown model tag in parts-list.csv")
        fields(record, where, {"kind", "terminals", "ports", "sources", "description"})
        if record.get("kind", "component") not in ("component", "rack"):
            raise ValueError(f"{where}.kind: expected 'component' or 'rack'")
        if "description" in record:
            text(record["description"], f"{where}.description")
        strings(record.get("sources", []), f"{where}.sources")
        validate_contacts(record, where)


def validate_contacts(record, where):
    terminals = object_map(record.get("terminals", {}), f"{where}.terminals")
    for key, terminal in terminals.items():
        location = f"{where}.terminals.{key}"
        fields(terminal, location, {"label"})
        if "label" in terminal:
            text(terminal["label"], f"{location}.label")
    owners = {}
    for key, port in object_map(record.get("ports", {}), f"{where}.ports").items():
        location = f"{where}.ports.{key}"
        fields(port, location, {"label", "connector_type", "terminals"})
        for name in ("label", "connector_type"):
            if name in port:
                text(port[name], f"{location}.{name}")
        for terminal in strings(port.get("terminals", []), f"{location}.terminals"):
            if terminal not in terminals:
                raise ValueError(f"{location}: unknown terminal {terminal!r}")
            if terminal in owners:
                raise ValueError(f"{location}: terminal {terminal!r} already belongs to port {owners[terminal]!r}")
            owners[terminal] = key


def resolve_contact(device, contact, kind, where, devices):
    device = text(device, f"{where}.component")
    contact = text(contact, where)
    if device not in devices:
        raise ValueError(f"{where}: unknown device {device!r}")
    if contact not in devices[device].get(kind + "s", {}):
        raise ValueError(f"{where}: unknown {kind} {contact!r} on {device!r}")
    return device, contact


def validate_ends(record, where, kind, devices, splices=None):
    pair = array(record["ends"], f"{where}.ends")
    if len(pair) != 2:
        raise ValueError(f"{where}.ends: expected two {kind} endpoints")
    for i, end in enumerate(pair):
        location = f"{where}.ends[{i}]"
        object_map(end, location)
        if splices is not None and "splice" in end:
            fields(end, location, {"splice"}, {"splice"})
            joint = text(end["splice"], f"{location}.splice")
            if joint not in splices:
                raise ValueError(f"{location}: unknown splice {joint!r}")
            continue
        if end.keys() == {"component"}:
            if kind == "terminal" and "cable" not in record:
                raise ValueError(f"{location}: a direct component landing requires a cable with declared ends")
            device = text(end["component"], f"{location}.component")
            if device not in devices:
                raise ValueError(f"{location}: unknown device {device!r}")
            continue
        if kind == "terminal" and "possible_terminals" in end:
            fields(end, location, {"component", "possible_terminals"}, {"component", "possible_terminals"})
            candidates = strings(end["possible_terminals"], f"{location}.possible_terminals")
            if len(candidates) < 2 or len(candidates) != len(set(candidates)):
                raise ValueError(f"{location}.possible_terminals: expected at least two distinct terminals")
            for candidate in candidates:
                resolve_contact(end["component"], candidate, "terminal", location, devices)
            continue
        # Conductors can be traced to a connector while its exact contact is unknown.
        contact = "port" if kind == "terminal" and "port" in end else kind
        required = {"component", contact}
        allowed = required | {"inferred", "side"} if contact == "terminal" and "terminal" in end else required
        fields(end, location, allowed, required)
        if "inferred" in end and type(end["inferred"]) is not bool:
            raise ValueError(f"{location}.inferred: expected true or false")
        device, _ = resolve_contact(end["component"], end[contact], contact, location, devices)
        if contact == "terminal" and devices[device].get("kind") == "rack":
            if end.get("side") not in ("a", "b"):
                raise ValueError(f"{location}.side: rack terminals require physical side 'a' or 'b'")
        elif "side" in end:
            raise ValueError(f"{location}.side: only rack terminals have a physical side")


def annotations(record, where):
    strings(record.get("colors", []), f"{where}.colors")
    if "note" in record:
        text(record["note"], f"{where}.note")
    for i, observation in enumerate(array(record.get("evidence", []), f"{where}.evidence")):
        location = f"{where}.evidence[{i}]"
        fields(observation, location, {"scope", "source"}, {"scope", "source"})
        for name in ("scope", "source"):
            text(observation[name], f"{location}.{name}")


def validate_plug_ins(records, devices, hosts):
    """Reserve each installed module's plug and its device or boundary socket."""
    occupied = {}
    mounting_order = TopologicalSorter()
    for module, record in object_map(records, "plug_ins").items():
        where = f"plug_ins.{module}"
        fields(record, where, {"plug", "socket", "evidence", "note"}, {"plug", "socket"})
        socket = record["socket"]
        fields(socket, f"{where}.socket", {"component", "port"}, {"component", "port"})
        plug = resolve_contact(module, record["plug"], "port", f"{where}.plug", devices)
        receptacle = resolve_contact(socket["component"], socket["port"], "port", f"{where}.socket", hosts)
        if plug[0] == receptacle[0]:
            raise ValueError(f"{where}: a module cannot plug into itself")
        for contact in (plug, receptacle):
            if contact in occupied:
                raise ValueError(f"{where}: {contact!r} already occupied by plug-in {occupied[contact]!r}")
            occupied[contact] = module
        mounting_order.add(module, receptacle[0])
        annotations(record, where)
    try:
        mounting_order.prepare()
    except CycleError as exc:
        raise ValueError(f"plug_ins: mounting cycle: {' -> '.join(exc.args[1])}") from exc
    return occupied


def terminal_options(end):
    """Physical contacts compatible with a known or partially traced wire landing."""
    if "terminal" in end:
        return (end["terminal"],)
    return end.get("possible_terminals", ())


def matches_landing(end, cable_end, devices):
    if "splice" in end:
        return True
    options = terminal_options(end)
    if not options:
        return end == cable_end
    device = cable_end["component"]
    if end["component"] != device:
        return False
    ports = devices[device].get("ports", {})
    listed = ports.get(cable_end.get("port"), {}).get("terminals", [])
    if listed:
        return set(options).issubset(listed)
    candidates = set(options)
    return all(candidates.isdisjoint(other.get("terminals", [])) for other in ports.values())


def ordered_cable_ends(wire_ends, cable_ends, devices, where, cable_id):
    """Return a cable's two attachment points in the order of this conductor's ends."""
    orders = [order for order in (cable_ends, cable_ends[::-1])
              if all(matches_landing(end, cable_end, devices) for end, cable_end in zip(wire_ends, order))]
    if not orders:
        raise ValueError(f"{where}: endpoints do not match the ports or direct landings of cable {cable_id!r}")
    if len(orders) == 2 and cable_ends[0] != cable_ends[1] and any(terminal_options(end) for end in wire_ends):
        raise ValueError(f"{where}: ambiguous port assignment on cable {cable_id!r}; list its terminals")
    return orders[0]


def device_interfaces(entries, interfaces, placement_models, model_tags):
    """Share each model interface across its CAD placements and identified off-CAD devices."""
    devices = {}
    for i, entry in enumerate(array(entries, "devices")):
        where = f"devices[{i}]"
        if isinstance(entry, str):
            tag = text(entry, where)
            if tag not in placement_models:
                raise ValueError(f"{where}: unknown placement {tag!r} in placements.csv")
            model = placement_models[tag]
        else:
            fields(entry, where, {"id", "model", "label"}, {"id", "model"})
            tag = text(entry["id"], f"{where}.id")
            if "label" in entry:
                text(entry["label"], f"{where}.label")
            model = text(entry["model"], f"{where}.model")
            if tag in placement_models:
                raise ValueError(f"{where}.id: {tag!r} already identifies a CAD placement; reference it by tag")
            if model not in model_tags:
                raise ValueError(f"{where}: unknown device model {model!r} in parts-list.csv")
        match = PLACEMENT_TAG.fullmatch(tag)
        if not match or match[1] != model or match[2] == "000":
            raise ValueError(
                f"{where}: placement {tag!r} must use model {model!r} and a positive instance "
                f"(for example, {model}-001)"
            )
        if tag in devices:
            raise ValueError(f"{where}: duplicate device ID {tag!r}")
        if model not in interfaces["models"]:
            raise ValueError(f"devices.{tag}: no interface definition for {model!r}")
        devices[tag] = interfaces["models"][model]
    return devices


def cable_memberships(wiring, devices):
    """Resolve terminal membership at each declared cable end, or None for direct entry."""
    terminal_ports = {}
    for key, wire in wiring.get("wires", {}).items():
        cable = wire.get("cable")
        cable_ends = wiring.get("cables", {}).get(cable, {}).get("ends")
        where = f"wires.{key}.ends"
        landings = wire["ends"]
        if cable_ends is None:
            if any(end.keys() == {"component"} for end in landings):
                raise ValueError(f"{where}: a direct component landing requires declared ends on cable {cable!r}")
            continue
        ordered = ordered_cable_ends(landings, cable_ends, devices, where, cable)
        for end, cable_end in zip(landings, ordered):
            # All potential contacts must belong to the same physical attachment.
            # This assigns port membership independently of which contact was used.
            for terminal in terminal_options(end):
                contact = (end["component"], terminal)
                port = cable_end.get("port")
                if terminal_ports.setdefault(contact, port) != port:
                    raise ValueError(f"{where}: terminal {contact} mapped to more than one cable landing")
    return terminal_ports


def validate_wiring(doc, interfaces, placement_models, model_tags):
    """Check topology against previously validated model definitions."""
    fields(doc, "wiring", {"schema_version", "devices", "device_labels", "boundaries", "cables", "wires", "splices", "plug_ins"},
           {"devices"})
    version(doc, "wiring")
    devices = device_interfaces(doc["devices"], interfaces, placement_models, model_tags)
    for tag, label in object_map(doc.get("device_labels", {}), "device_labels").items():
        if tag not in devices:
            raise ValueError(f"device_labels.{tag}: unknown installed device")
        text(label, f"device_labels.{tag}")
    boundaries = object_map(doc.get("boundaries", {}), "boundaries")
    for key, boundary in boundaries.items():
        where = f"boundaries.{key}"
        if key in devices or key in placement_models:
            raise ValueError(f"{where}: boundary ID already identifies a device or placement")
        fields(boundary, where, {"label", "terminals", "ports"}, {"label"})
        text(boundary["label"], f"{where}.label")
        validate_contacts(boundary, where)
    components = devices | boundaries
    occupied = validate_plug_ins(doc.get("plug_ins", {}), devices, components)

    splices = object_map(doc.get("splices", {}), "splices")
    for key, splice in splices.items():
        fields(splice, f"splices.{key}", {"label"})
        if "label" in splice:
            text(splice["label"], f"splices.{key}.label")

    cables = object_map(doc.get("cables", {}), "cables")
    for key, cable in cables.items():
        where = f"cables.{key}"
        fields(cable, where, {"type", "model", "ends", "evidence", "colors", "note"})
        if "type" in cable:
            text(cable["type"], f"{where}.type")
        if "model" in cable and text(cable["model"], f"{where}.model") not in model_tags:
            raise ValueError(f"{where}: unknown cable model {cable['model']!r}")
        annotations(cable, where)
        if "ends" in cable:
            validate_ends(cable, where, "port", components)
            for end in cable["ends"]:
                contact = (end["component"], end.get("port"))
                if contact in occupied:
                    raise ValueError(f"{where}: {contact!r} already occupied by plug-in {occupied[contact]!r}")

    cores = set()
    for key, wire in object_map(doc.get("wires", {}), "wires").items():
        where = f"wires.{key}"
        fields(wire, where, {"ends", "cable", "core_id", "evidence", "colors", "note"}, {"ends"})
        annotations(wire, where)
        validate_ends(wire, where, "terminal", components, splices)
        if "cable" not in wire:
            if "core_id" in wire:
                raise ValueError(f"{where}.core_id: a core marking requires a cable")
            continue
        cable = text(wire["cable"], f"{where}.cable")
        if cable not in cables:
            raise ValueError(f"{where}.cable: unknown cable {cable!r}")
        if "core_id" in wire:
            core = (cable, text(wire["core_id"], f"{where}.core_id"))
            if core in cores:
                raise ValueError(f"{where}: duplicate core {core[1]!r} on cable {cable!r}")
            cores.add(core)

    cable_memberships(doc, components)


def csv_index(path, key, *columns):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {key, *columns} <= set(reader.fieldnames or ()):
            raise ValueError(f"{path}: expected column(s) {', '.join((key, *columns))}")
        index = {}
        for row in reader:
            tag = text(row[key], f"{path.name}:{reader.line_num} {key}")
            if tag in index:
                raise ValueError(f"{path.name}:{reader.line_num}: duplicate {key} {tag!r}")
            index[tag] = row
        return index


def repository_inputs(root, *, interfaces=None):
    """Load a consistent, validated set of records, optionally testing a candidate interface edit."""
    root = Path(root) / "hardware"
    catalog = csv_index(root / "parts/parts-list.csv", "model_tag", "part")
    model_names = {tag: text(row["part"], f"parts-list.csv: {tag} part") for tag, row in catalog.items()}
    tags = model_names.keys()
    rows = csv_index(root / "cad/placements.csv", "placement_tag", "model_tag")
    placements = {}
    for tag, row in rows.items():
        model = row["model_tag"]
        if model not in tags or tag.rpartition("-")[0] != model:
            raise ValueError(f"placements.csv: invalid model {model!r} for placement {tag!r}")
        placements[tag] = model
    if interfaces is None:
        interfaces = load_json(root / "parts/interfaces.json")
    validate_interfaces(interfaces, tags)
    wiring = load_json(root / "wiring/wiring.json")
    validate_wiring(wiring, interfaces, placements, tags)
    return wiring, interfaces, model_names


def validate_repository(root, *, interfaces=None):
    wiring, interfaces, _ = repository_inputs(root, interfaces=interfaces)
    return {
        "model interface": len(interfaces["models"]),
        "device": len(wiring["devices"]),
        "plug-in": len(wiring.get("plug_ins", {})),
        "cable": len(wiring.get("cables", {})),
        "diagram boundary point": len(wiring.get("boundaries", {})),
        "wire": len(wiring.get("wires", {})),
        "splice": len(wiring.get("splices", {})),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="repository checkout root")
    args = parser.parse_args()
    try:
        counts = validate_repository(args.root)
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(1, f"Wiring check failed: {error}\n")
    print("Validated " + ", ".join(
        f"{count} {kind}{'' if count == 1 else 's'}" for kind, count in counts.items()
    ) + ".")


if __name__ == "__main__":
    main()
