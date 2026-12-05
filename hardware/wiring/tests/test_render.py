from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_validate import BOARD, CONTROL, DRIVER, LEAD, MODEL_NAMES, RADIAL, SWITCH, fixture


@unittest.skipUnless(importlib.util.find_spec("wiring_atlas"), "requires the pinned wiring environment")
class RenderTests(unittest.TestCase):
    def test_visible_placement_tags_link_to_their_catalog_model(self):
        from render import CATALOG_URL, ROOT

        folder = ROOT / "hardware/wiring"
        wiring = json.loads((folder / "wiring.json").read_text())
        devices = {d if isinstance(d, str) else d["id"] for d in wiring["devices"]}
        headings = (ROOT / "hardware/parts/catalog.md").read_text().splitlines()
        guide = (folder / "connections.md").read_text()
        svg = ElementTree.parse(folder / "diagram.svg")
        linked = set()
        for label in svg.findall(".//*[@data-placement-tag]"):
            tag = label.get("data-placement-tag")
            model = tag.rsplit("-", 1)[0]
            links = label.findall("{*}a")
            self.assertEqual("".join(link.text for link in links), tag)
            self.assertEqual({link.get("href") for link in links}, {f"{CATALOG_URL}#{model.lower()}"})
            focusable = [link for link in links if link.get("tabindex") != "-1"]
            self.assertEqual(len(focusable), 1)
            self.assertIn(tag, focusable[0].get("aria-label"))
            self.assertEqual(headings.count(f"#### {model}"), 1)
            self.assertIn(f"[{tag}](../parts/catalog.md#{model.lower()})", guide)
            self.assertIn(f'<a id="{tag.lower()}"></a>', guide)
            linked.add(tag)
        self.assertEqual(linked, devices)

    def test_cable_label_and_table_open_the_model_for_each_installed_cable(self):
        from render import CATALOG_URL, ROOT

        folder = ROOT / "hardware/wiring"
        cables = json.loads((folder / "wiring.json").read_text())["cables"]
        groups = {g.get("data-cable-id"): g for g in
                  ElementTree.parse(folder / "diagram.svg").findall(".//*[@data-cable-id]")}
        self.assertEqual(groups.keys(), cables.keys())
        headings = (ROOT / "hardware/parts/catalog.md").read_text().splitlines()
        guide = (folder / "connections.md").read_text().splitlines()
        for key, cable in cables.items():
            with self.subTest(cable=key):
                model = cable.get("model")
                links = groups[key].findall("./{*}a")
                row = next(line for line in guide if line.startswith(f"| {key} |"))
                cable_type = cable.get("type", "Cable")
                self.assertEqual(row.split("|")[2].strip(), cable_type)
                model_cell = row.split("|")[5].strip()
                label = groups[key].find(".//{*}text[@class='wire-label']")
                self.assertEqual(label.text, cable_type)
                if model is None:
                    self.assertEqual(links, [])
                    self.assertEqual(model_cell, "—")
                    continue
                self.assertEqual(len(links), 1)
                self.assertEqual(links[0].get("href"), f"{CATALOG_URL}#{model.lower()}")
                self.assertIs(links[0].find("{*}text"), label)
                self.assertEqual(model_cell, f"[{model}](../parts/catalog.md#{model.lower()})")
                self.assertEqual(headings.count(f"#### {model}"), 1)

    def test_feed_through_rack_with_two_wire_bridges(self):
        from render import atlas_circuit, connection_guide, render_svg

        interfaces, wiring = fixture()
        rack = LEAD + "-001"
        interfaces["models"][LEAD] = {"kind": "rack", "terminals": {pin: {} for pin in ("1", "2", "3")}}
        wiring["devices"].append({"id": rack, "model": LEAD, "label": "Earth rack"})
        model_names = {**MODEL_NAMES, LEAD: "Earth rack"}

        def pin(position, side):
            return {"component": rack, "terminal": position, "side": side}
        wiring["wires"] = {
            "inlet": {"ends": [pin("1", "a"), {"component": CONTROL, "terminal": "X1"}]},
            "supply": {"ends": [pin("2", "a"), {"component": CONTROL, "terminal": "X2"}]},
            "rail": {"ends": [pin("3", "a"), {"component": RADIAL, "terminal": "outer"}]},
            "wire-12": {"ends": [pin("1", "b"), pin("2", "b")]},
            "wire-23": {"ends": [pin("2", "b"), pin("3", "b")]},
        }

        circuit = atlas_circuit(wiring, interfaces, model_names)
        svg = ElementTree.fromstring(render_svg(circuit))
        group = svg.find(f".//*[@data-component-id='{rack}']")
        self.assertEqual({(pin.get("data-side"), pin.get("data-terminal-id"))
                          for pin in group.findall(".//*[@data-terminal-id]")},
                         {(side, pos) for pos in ("1", "2", "3") for side in ("a", "b")})
        self.assertEqual({w.get("data-wire-id") for w in svg.findall(".//*[@data-wire-id]")}, set(wiring["wires"]))
        guide = connection_guide(circuit, wiring)
        for key, tags in (("inlet", ["A1"]), ("supply", ["A2"]), ("rail", ["A3"]),
                          ("wire-12", ["B1", "B2"]), ("wire-23", ["B2", "B3"])):
            row = next(line for line in guide.splitlines() if line.startswith(f"| {key} |"))
            for tag in tags:
                self.assertIn("<br>" + tag + " |", row)
        self.assertIn("A1 ↔ B1<br>A2 ↔ B2<br>A3 ↔ B3", guide)
        self.assertIn(f'<a id="{rack.lower()}"></a>Earth rack ([{rack}](../parts/catalog.md#{LEAD.lower()}))', guide)

    def test_cable_fans_out_only_at_traced_terminal_and_styles_ports_automatically(self):
        from render import atlas_circuit, render
        from wiring_atlas import ComponentEndpoint, PortEndpoint, auto_route

        interfaces, wiring = fixture()
        model_names = {**MODEL_NAMES, BOARD: "Supply", SWITCH: "Charger"}
        cable = wiring["cables"]["harness"]
        cable.pop("type", None)
        cable["colors"] = ["black"]
        for destination, expected_end, style in [
            ({"component": RADIAL, "port": "lead"}, PortEndpoint(RADIAL, "lead"), "plug"),
            ({"component": RADIAL}, ComponentEndpoint(RADIAL), "socket"),
        ]:
            with self.subTest(destination=destination):
                cable["ends"][1] = destination
                wiring["wires"] = {"power": {
                    "cable": "harness", "colors": ["brown"],
                    "ends": [destination, {"component": CONTROL, "terminal": "X1"}],
                }}
                circuit = atlas_circuit(wiring, interfaces, model_names)
                self.assertEqual(circuit.wires["power"].ends[0], expected_end)
                unknown, traced = auto_route(circuit).wires["power"]
                self.assertFalse(unknown)
                self.assertTrue(traced)

                with tempfile.TemporaryDirectory() as temp, patch(
                    "render.repository_inputs", return_value=(wiring, interfaces, model_names)
                ):
                    root = Path(temp)
                    folder = root / "hardware/wiring"
                    folder.mkdir(parents=True)
                    render(root)
                    svg = ElementTree.parse(folder / "diagram.svg")
                    guide = (folder / "connections.md").read_text()
                jacket = svg.find(".//*[@data-cable-id='harness']/{*}a/{*}text")
                self.assertIsNotNone(jacket)
                self.assertEqual(jacket.text, "Cable")
                styles = {
                    (component.get("data-component-id"), port.get("data-port-id")):
                        port.get("data-port-style")
                    for component in svg.findall(".//*[@data-component-id]")
                    for port in component.findall(".//*[@data-port-id]")
                }
                self.assertEqual(styles, {(CONTROL, "X-"): "cutaway", (CONTROL, "X+"): "socket",
                                          (RADIAL, "lead"): style})
                row = next(line for line in guide.splitlines() if line.startswith("| power |"))
                self.assertIn(RADIAL, row)
                self.assertIn("X1", row)
                self.assertIn("| harness |", row)
                self.assertNotIn("?", row)

    def test_untraced_screw_candidates_are_drawing_references_only(self):
        from render import atlas_circuit, connection_guide, render_svg

        interfaces, wiring = fixture()
        psu = "PWR-PSU-001-001"
        screws = {f"T{number}": {} for number in range(1, 10)}
        interfaces["models"]["PWR-PSU-001"] = {"terminals": screws}
        wiring["devices"].append(psu)
        model_names = {**MODEL_NAMES, "PWR-PSU-001": "Power supply"}
        candidates = {"positive": ["T1", "T2", "T3"], "return": ["T4", "T5", "T6"]}
        wiring["wires"] = {
            wire: {"ends": [{"component": psu, "possible_terminals": choices},
                            {"component": CONTROL, "terminal": controller_pin}]}
            for (wire, choices), controller_pin in zip(candidates.items(), ["X1", "X2"])
        }

        circuit = atlas_circuit(wiring, interfaces, model_names)
        svg = ElementTree.fromstring(render_svg(circuit))
        supply = svg.find(f".//*[@data-component-id='{psu}']")
        self.assertIsNotNone(supply)
        self.assertIsNone(supply.find(".//*[@data-port-id]"))
        self.assertEqual({node.get("data-terminal-id") for node in supply.findall(".//*[@data-terminal-id]")},
                         set(screws))
        guide = connection_guide(circuit, wiring)
        inventory = guide.split("## Component interfaces", 1)[1].split("Generated with", 1)[0]
        self.assertIn(psu, inventory)
        for key, choices in candidates.items():
            ref = circuit.wires[key].ends[0]
            self.assertNotIn(ref.component, wiring["devices"])
            group = svg.find(f".//*[@data-component-id='{ref.component}']")
            marker = group.find(f".//*[@data-terminal-id='{ref.terminal}']")
            self.assertIsNotNone(marker)
            # Check the labels on the actual landing of each wire, not the other rail.
            visible = " ".join(marker.itertext())
            row = next(line for line in guide.splitlines() if line.startswith(f"| {key} |"))
            for screw in choices:
                self.assertIn(screw, visible)
                self.assertIn(screw, row)
            self.assertIn(psu, row)
            self.assertNotIn(ref.component, row)
            self.assertNotIn(ref.component, inventory)

    def test_inference_metadata_does_not_change_drawn_or_tabulated_landings(self):
        from render import render

        for shared in (False, True):
            with self.subTest(shared=shared), tempfile.TemporaryDirectory() as temp:
                interfaces, wiring = fixture()
                landing = {"component": CONTROL, "terminal": "X1"}
                wiring["wires"] = {
                    "return": {"ends": [{"component": RADIAL, "terminal": "outer"}, landing]},
                }
                if shared:
                    wiring["wires"]["other"] = {"ends": [{"component": CONTROL, "terminal": "X1"},
                                                         {"component": RADIAL, "terminal": "middle"}]}
                root = Path(temp)
                folder = root / "hardware/wiring"
                folder.mkdir(parents=True)
                diagram, table = folder / "diagram.svg", folder / "connections.md"
                with patch("render.repository_inputs", return_value=(wiring, interfaces, MODEL_NAMES)):
                    render(root)
                    baseline_svg, baseline_table = diagram.read_bytes(), table.read_text()
                    landing["inferred"] = True
                    render(root)
                self.assertEqual(diagram.read_bytes(), baseline_svg)
                self.assertEqual(table.read_text(), baseline_table)
                contact = ElementTree.fromstring(baseline_svg).find(
                    f".//*[@data-component-id='{CONTROL}']//*[@data-terminal-id='X1']")
                self.assertIsNotNone(contact)
                self.assertIn("GND", " ".join(contact.itertext()))
                for wire in wiring["wires"]:
                    row = next(line for line in baseline_table.splitlines() if line.startswith(f"| {wire} |"))
                    self.assertIn("X1 (GND) |", row)

    def test_bundled_candidates_stop_at_declared_cable_attachment(self):
        from render import atlas_circuit, connection_guide
        from wiring_atlas import ComponentEndpoint, PortEndpoint, auto_route

        for is_plug in (True, False):
            with self.subTest(is_plug=is_plug):
                interfaces, wiring = fixture()
                choices = ["outer", "middle"]
                landing = {"component": RADIAL}
                expected = ComponentEndpoint(RADIAL)
                if is_plug:
                    interfaces["models"][SWITCH]["ports"]["lead"]["terminals"] = choices
                    landing["port"] = "lead"
                    expected = PortEndpoint(RADIAL, "lead")
                wiring["cables"]["harness"]["ends"][1] = landing
                wiring["wires"] = {"candidate": {"cable": "harness", "ends": [
                    {"component": CONTROL, "terminal": "X1"},
                    {"component": RADIAL, "possible_terminals": choices},
                ]}}
                circuit = atlas_circuit(wiring, interfaces, MODEL_NAMES)
                self.assertEqual(circuit.wires["candidate"].ends[1], expected)
                self.assertEqual(set(circuit.components), {CONTROL, RADIAL})
                traced, untraced = auto_route(circuit).wires["candidate"]
                self.assertTrue(traced)
                self.assertFalse(untraced)
                row = next(line for line in connection_guide(circuit, wiring).splitlines()
                           if line.startswith("| candidate |"))
                for term in choices:
                    self.assertIn(term, row)

    def test_socket_shows_installed_module_and_preserves_module_wiring(self):
        from render import atlas_circuit, connection_guide, link_tag_labels, render_plug_in_diagram, show_plug_ins

        interfaces, wiring = fixture()
        interfaces["models"][BOARD]["ports"]["DRIVER_X"] = {"label": "X driver socket"}
        driver = DRIVER + "-001"
        wiring["devices"].append({"id": driver, "model": DRIVER, "label": "Driver module"})
        wiring["plug_ins"] = {driver: {
            "plug": "plug", "socket": {"component": CONTROL, "port": "DRIVER_X"},
            "evidence": [{"scope": "Fitted carrier.", "source": "machine/check.md"}],
        }}
        circuit = atlas_circuit(wiring, interfaces, MODEL_NAMES)
        drawing = show_plug_ins(circuit, wiring["plug_ins"])

        def linked_svg(circuit):
            svg = render_plug_in_diagram(circuit, wiring["plug_ins"])
            return ElementTree.fromstring(link_tag_labels(svg, circuit.components, wiring["cables"]))

        target = f"{{*}}a[@id='locate-device-{driver}']"
        svg = linked_svg(circuit)
        self.assertIsNone(svg.find(".//*[@data-plug-in-id]"))
        socket = svg.find(".//*[@data-port-id='DRIVER_X']")
        self.assertIn(f"Driver module · {driver}", "".join(socket.itertext()))
        module_link = socket.find(".//" + target)
        self.assertEqual(svg.findall(".//" + target), [module_link])
        self.assertEqual(module_link.get("data-part-model"), DRIVER)
        self.assertEqual(module_link.get("data-part-use"), driver)
        self.assertNotIn(driver, drawing.components)
        self.assertEqual((drawing.cables, drawing.wires), (circuit.cables, circuit.wires))
        guide = connection_guide(circuit, wiring)
        self.assertIn(driver, guide.split("## Plug-in modules")[1].split("## Component interfaces")[0])
        self.assertIn("Fitted carrier. [Source]", guide)

        wiring["wires"] = {"signal": {"ends": [{"component": driver, "terminal": "step"},
                                               {"component": CONTROL, "terminal": "X1"}]}}
        wired = atlas_circuit(wiring, interfaces, MODEL_NAMES)
        svg = linked_svg(wired)
        signal = svg.find(".//*[@data-wire-id='signal']")
        self.assertIsNotNone(signal)
        self.assertIsNone(signal.find(".//{*}text"))
        self.assertIsNone(signal.find(".//*[@class='label-leader']"))
        fit = svg.find(f".//*[@data-plug-in-id='{driver}']")
        self.assertEqual(fit.find("{*}desc").text, f"{driver} / plug — {CONTROL} / DRIVER_X")
        self.assertTrue(fit.find("{*}path").get("stroke-dasharray"))
        self.assertEqual(fit.find("{*}text").text, "Direct fit")
        self.assertEqual({g.get("data-cable-id") for g in svg.findall(".//*[@data-cable-id]")},
                         set(wiring["cables"]))
        driver_box = svg.find(f".//*[@data-component-id='{driver}']")
        self.assertEqual(svg.findall(".//" + target), [driver_box.find(".//" + target)])

    def test_wired_device_plugs_directly_into_boundary_socket(self):
        from render import atlas_circuit, connection_guide, render_plug_in_diagram

        interfaces, wiring = fixture()
        interfaces["models"][BOARD]["ports"]["ac"] = {"label": "Mains plug"}
        wiring["boundaries"] = {"WALL": {"label": "Mains strip", "ports": {"outlet": {}}}}
        wiring["plug_ins"] = {CONTROL: {"plug": "ac", "socket": {"component": "WALL", "port": "outlet"}}}
        circuit = atlas_circuit(wiring, interfaces, MODEL_NAMES)
        guide = connection_guide(circuit, wiring)
        self.assertIn(f"| Board ({CONTROL})<br>ac (Mains plug) | Mains strip (WALL)<br>outlet |", guide)
        for theme in ("light", "dark"):
            with self.subTest(theme=theme):
                svg = ElementTree.fromstring(render_plug_in_diagram(circuit, wiring["plug_ins"], theme=theme))
                fit = svg.find(f".//*[@data-plug-in-id='{CONTROL}']")
                self.assertEqual(fit.find("{*}desc").text, f"{CONTROL} / ac — WALL / outlet")
                self.assertEqual([g.get("data-cable-id") for g in svg.findall(".//*[@data-cable-id]")], ["harness"])

    def test_native_bundled_endpoint_and_loose_wire_anchors_share_a_port(self):
        from render import atlas_circuit, connection_guide, render_svg
        from wiring_atlas import PortEndpoint

        interfaces, wiring = fixture()
        # Collision with the first potential drawing ID and two placements of the same
        # definition exercise collision handling and per-device isolation.
        switch = interfaces["models"][SWITCH]
        switch["terminals"]["?1"] = {"label": "Printed contact"}
        spare = SWITCH + "-003"
        wiring["devices"].append({"id": spare, "label": "Spare switch", "model": SWITCH})
        wiring["boundaries"] = {"wall": {"label": "Wall", "ports": {"outlet": {}}}}
        lead = {"component": RADIAL, "port": "lead"}
        wiring["wires"] = {
            "known": {"cable": "harness", "ends": [{"component": RADIAL, "terminal": "outer"},
                                                   {"component": CONTROL, "terminal": "X1"}]},
            "one": {"cable": "harness", "ends": [{"component": CONTROL, "terminal": "X1"}, lead]},
            "two": {"ends": [lead, {"component": "wall", "port": "outlet"}]},
            "three": {"ends": [lead, {"component": CONTROL, "terminal": "X2"}]},
        }
        original = deepcopy((interfaces, wiring))
        circuit = atlas_circuit(wiring, interfaces, MODEL_NAMES)
        self.assertEqual((interfaces, wiring), original)
        leads = circuit.components[RADIAL].ports["lead"].terminals
        self.assertIn("outer", leads)
        self.assertEqual(circuit.wires["one"].ends[1], PortEndpoint(RADIAL, "lead"))
        loose_terminals = {circuit.wires[key].ends[0].terminal for key in ("two", "three")}
        self.assertEqual(len(loose_terminals), 2)
        self.assertTrue(loose_terminals.issubset(leads))
        self.assertNotIn("?1", loose_terminals)
        self.assertEqual(circuit.components[spare].ports["lead"].terminals, ())
        guide = connection_guide(circuit, wiring)
        self.assertIn("Switch (" + RADIAL + ")<br>lead · contact unspecified", guide)
        self.assertIn("Wall (wall)<br>outlet · contact unspecified", guide)
        self.assertIn("?1 (Printed contact)", guide)
        for terminal in loose_terminals:
            self.assertNotIn(terminal, guide)
        drawing = ElementTree.fromstring(render_svg(circuit))
        for key in ("one", "two"):
            self.assertIsNotNone(drawing.find(f".//*[@data-wire-id='{key}']"))
        wiring["wires"] = dict(reversed(list(wiring["wires"].items())))
        again = atlas_circuit(wiring, interfaces, MODEL_NAMES)
        self.assertEqual(again.wires, circuit.wires)

    def test_native_diagram_and_table_keep_partial_landings_and_evidence(self):
        from render import render

        interfaces, wiring = fixture()
        ids = {"board lead": LEAD, "pigtail": LEAD}
        bench = SWITCH + "-003"
        wiring["devices"].append({"id": bench, "model": SWITCH, "label": "Legacy bench placement"})
        spare = SWITCH + "-004"
        wiring["devices"].append({"id": spare, "model": SWITCH})
        wiring["device_labels"] = {RADIAL: "Limit Switch R", bench: "Bench | Switch"}
        wiring["splices"] = {"S1": {"label": "Solder joint"}}
        wiring["cables"].update({key: {"model": model, "type": "Four-core cable"} for key, model in ids.items()})
        wiring["cables"]["pigtail"]["colors"] = ["grey"]
        wiring["cables"]["pigtail"]["note"] = "Cavities are numbered from the wire-entry side."
        wiring["wires"] = {
            "marked": {"cable": "board lead", "core_id": "7", "colors": ["green", "yellow"],
                       "ends": [{"component": CONTROL, "terminal": "X1"}, {"splice": "S1"}],
                       "evidence": [{"scope": "Continuity checked.", "source": "machine/check.md"}]},
            "lead": {"cable": "pigtail", "core_id": "8",
                     "ends": [{"splice": "S1"}, {"component": bench, "terminal": "outer"}]},
        }
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            hardware = root / "hardware"
            for subdir in ("parts", "cad", "wiring"):
                (hardware / subdir).mkdir(parents=True)
            model_names = {**MODEL_NAMES, SWITCH: "Lever | switch"}
            (hardware / "parts/parts-list.csv").write_text(
                "model_tag,part\n" + "".join(f"{tag},{name}\n" for tag, name in model_names.items()))
            (hardware / "cad/placements.csv").write_text(
                f"placement_tag,model_tag,part\n{CONTROL},{BOARD},Board\n{RADIAL},{SWITCH},R Switch\n")
            (hardware / "parts/interfaces.json").write_text(json.dumps(interfaces))
            (hardware / "wiring/wiring.json").write_text(json.dumps(wiring))
            svg_path = hardware / "wiring/diagram.svg"
            guide_path = hardware / "wiring/connections.md"
            render(root)
            svg = ElementTree.parse(svg_path)
            # Two sections of the same harness need distinct, addressable cable labels.
            for key, fragment in (("board lead", "locate-cable-board%20lead"), ("pigtail", "locate-cable-pigtail")):
                group = svg.find(f".//*[@data-cable-id='{key}']")
                target = group.find(f"{{*}}a[@id='{fragment}']")
                self.assertIsNotNone(target)
                self.assertEqual(target.get("data-part-model"), LEAD)
                self.assertEqual(target.get("data-part-use"), key)
                self.assertEqual(target.find("{*}text").text, "Four-core cable")
            all_ids = [node.get("id") for node in svg.findall(".//*[@id]")]
            self.assertEqual(len(all_ids), len(set(all_ids)))
            for attr, values in [
                ("component", (CONTROL, RADIAL, bench)), ("splice", ("S1",)),
                ("wire", ("marked", "lead")), ("cable", ("harness", "board lead", "pigtail")),
            ]:
                for value in values:
                    self.assertIsNotNone(svg.find(f".//*[@data-{attr}-id='{value}']"))
            guide = guide_path.read_text()
            self.assertIn("green/yellow", guide)
            for tag, label in [(RADIAL, "Limit Switch R"), (bench, "Bench | Switch"), (spare, "Lever | switch")]:
                component = svg.find(f".//*[@data-component-id='{tag}']")
                self.assertEqual(component.find("{*}text[@class='name']").text, label)
                self.assertIn(f'<a id="{tag.lower()}"></a>{label.replace("|", "&#124;")} ([{tag}]', guide)
            for placement_note in ("R Switch", "Legacy bench placement"):
                self.assertNotIn(placement_note, guide)
                self.assertNotIn(placement_note, list(svg.getroot().itertext()))
            self.assertIn("middle", guide)  # unused contact
            self.assertIn("Solder joint (S1)", guide)
            self.assertIn("| pigtail | Four-core cable | See individual wire segments below | grey |", guide)
            self.assertIn("Cavities are numbered from the wire-entry side.", guide)
            self.assertIn("| board lead | 7 | green/yellow |", guide)
            self.assertIn("| pigtail | 8 | — |", guide)
            self.assertIn("Continuity checked. [Source](<../../machine/check.md>)", guide)
            render(root, check=True)
            dark_path = hardware / "wiring/diagram-dark.svg"
            dark = ElementTree.parse(dark_path)
            for diagram in (svg, dark):
                marked = diagram.find(".//*[@data-wire-id='marked']")
                captions = [label.text for label in marked.findall(".//{*}text[@class='wire-label']")]
                self.assertTrue(captions)
                self.assertEqual(set(captions), {"green/yellow"})
                wire = diagram.find(".//*[@data-wire-id='lead']")
                self.assertIsNotNone(wire)
                self.assertIsNone(wire.find(".//{*}text"))
                self.assertIsNone(wire.find(".//*[@class='label-leader']"))
                splice = diagram.find(".//*[@data-splice-id='S1']")
                self.assertIsNotNone(splice.find("{*}rect"))
                self.assertIsNone(splice.find(".//{*}text"))
                self.assertIsNone(splice.find("{*}title"))
                self.assertEqual(splice.get("aria-label"), "Wire splice")
            self.assertIn('media="(prefers-color-scheme: dark)" srcset="diagram-dark.svg"', guide)
            self.assertNotEqual(svg.find(".//{*}style").text, dark.find(".//{*}style").text)
            self.assertEqual(
                [(a.get("id"), a.get("href")) for a in svg.findall(".//{*}a")],
                [(a.get("id"), a.get("href")) for a in dark.findall(".//{*}a")],
            )
            dark_path.unlink()
            with self.assertRaisesRegex(ValueError, r"refresh diagram-dark\.svg$"):
                render(root, check=True)
            render(root)
            guide_path.write_text("changed")
            svg_path.unlink()
            with self.assertRaisesRegex(ValueError, "diagram.svg, connections.md"):
                render(root, check=True)
            self.assertEqual(guide_path.read_text(), "changed")
            self.assertFalse(svg_path.exists())
            render(root)
            self.assertEqual(guide_path.read_text(), guide)


if __name__ == "__main__":
    unittest.main()
