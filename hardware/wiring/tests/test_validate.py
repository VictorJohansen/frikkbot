import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validate import load_json, validate_interfaces, validate_repository, validate_wiring


BOARD = "ELE-CTL-001"
DRIVER = "ELE-DRV-001"
SWITCH = "SEN-LIM-001"
LEAD = "WIR-HAR-003"
CONTROL = BOARD + "-001"
RADIAL = SWITCH + "-002"
MODEL_NAMES = {BOARD: "Board", DRIVER: "Driver module", SWITCH: "Switch", LEAD: "Harness"}
TAGS = set(MODEL_NAMES)
PLACEMENTS = {CONTROL: BOARD, RADIAL: SWITCH}


def fixture():
    interfaces = {"schema_version": 1, "models": {
        BOARD: {"ports": {"X-": {"terminals": ["X1"]}, "X+": {"terminals": ["X2"]}},
                "terminals": {"X1": {"label": "GND"}, "X2": {"label": "GND"}}},
        SWITCH: {"ports": {"lead": {}}, "terminals": {"outer": {}, "middle": {}}},
        DRIVER: {"ports": {"plug": {}}, "terminals": {"step": {}}},
    }}
    wiring = {"devices": [CONTROL, RADIAL], "cables": {"harness": {
        "model": LEAD, "ends": [{"component": CONTROL, "port": "X-"},
                                {"component": RADIAL, "port": "lead"}],
    }}}
    return interfaces, wiring


def conductor():
    return {"cable": "harness", "core_id": "1",
            "ends": [{"component": RADIAL, "terminal": "outer"},
                     {"component": CONTROL, "terminal": "X1"}]}


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.interfaces, self.wiring = fixture()

    def check(self):
        validate_interfaces(self.interfaces, TAGS)
        validate_wiring(self.wiring, self.interfaces, PLACEMENTS, TAGS)

    def test_partial_pinout_and_repeated_printed_labels(self):
        self.check()
        self.wiring["wires"] = {"black": conductor()}
        self.check()

    def test_feed_through_rack_requires_physical_side_on_each_named_landing(self):
        self.interfaces["models"][LEAD] = {"kind": "rack", "terminals": {"1": {}, "2": {}, "3": {}}}
        rack = LEAD + "-001"
        self.wiring["devices"].append({"model": LEAD, "id": rack, "label": "Rack"})
        end = {"component": rack, "terminal": "1", "side": "a"}
        self.wiring["wires"] = {
            "in": {"ends": [end, {"component": CONTROL, "terminal": "X1"}]},
            "bridge": {"ends": [{**end, "side": "b"}, {**end, "side": "b", "terminal": "2"}]},
        }
        self.check()
        for invalid_side in (None, "left", "A", 1):
            with self.subTest(side=invalid_side):
                end["side"] = invalid_side
                with self.assertRaisesRegex(ValueError, "rack terminals require physical side"):
                    self.check()
        del end["side"]
        with self.assertRaisesRegex(ValueError, "rack terminals require physical side"):
            self.check()
        end["side"] = "a"
        self.wiring["wires"]["in"]["ends"][1]["side"] = "b"
        with self.assertRaisesRegex(ValueError, "only rack terminals"):
            self.check()
        self.interfaces["models"][LEAD]["kind"] = "bank"
        with self.assertRaisesRegex(ValueError, "kind: expected"):
            self.check()

    def test_inferred_requires_a_boolean_on_a_named_wire_terminal(self):
        wire = conductor()
        self.wiring["wires"] = {"black": wire}
        for flag in (True, False):
            wire["ends"][0]["inferred"] = flag
            self.check()
        for value in ("true", 1, None):
            with self.subTest(value=value):
                wire["ends"][0]["inferred"] = value
                with self.assertRaisesRegex(ValueError, r"ends\[0\]\.inferred: expected true or false"):
                    self.check()
        for end in ({"component": RADIAL, "port": "lead"}, {"component": RADIAL},
                    {"component": RADIAL, "possible_terminals": ["outer", "middle"]}, {"splice": "joint"}):
            with self.subTest(end=end):
                wire["ends"][0] = {**end, "inferred": False}
                with self.assertRaisesRegex(ValueError, "unsupported field.*inferred"):
                    self.check()
        wire["ends"][0] = conductor()["ends"][0]
        self.wiring["cables"]["harness"]["ends"][0]["inferred"] = True
        with self.assertRaisesRegex(ValueError, "unsupported field.*inferred"):
            self.check()

    def test_source_json_duplicate_terminal_key(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp, "interfaces.json")
            path.write_text('{"terminals":{"pin":{},"pin":{}}}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "interfaces.json.*duplicate JSON key 'pin'"):
                load_json(path)

    def test_unused_and_empty_definitions(self):
        self.interfaces["models"][LEAD] = {}
        self.check()
        self.interfaces["models"][LEAD] = {"ports": {"plug": {"terminals": ["absent"]}}}
        with self.assertRaisesRegex(ValueError, "WIR-HAR-003.ports.plug.*unknown terminal"):
            self.check()
        self.interfaces["models"]["SEN-LIM-002"] = {}
        del self.interfaces["models"][LEAD]
        with self.assertRaisesRegex(ValueError, "unknown model tag"):
            self.check()

    def test_member_is_unique_within_and_across_ports(self):
        ports = self.interfaces["models"][BOARD]["ports"]
        for key in ["X-", "X+"]:
            with self.subTest(key=key):
                ports[key]["terminals"].append("X1")
                with self.assertRaisesRegex(ValueError, "already belongs"):
                    self.check()
                ports[key]["terminals"].pop()

    def test_device_and_cable_reference_checks(self):
        self.wiring["devices"].append(SWITCH + "-003")
        with self.assertRaisesRegex(ValueError, "unknown placement"):
            self.check()
        self.wiring["devices"].pop()
        self.wiring["cables"]["harness"]["model"] = "WIR-HAR-777"
        with self.assertRaisesRegex(ValueError, "unknown cable model"):
            self.check()
        self.wiring["cables"]["harness"]["model"] = LEAD
        self.wiring["cables"]["harness"]["ends"][0]["port"] = "Z+"
        with self.assertRaisesRegex(ValueError, "unknown port"):
            self.check()

    def test_optional_cable_type_is_nonblank_text(self):
        cable = self.wiring["cables"]["harness"]
        self.check()
        cable["type"] = "2-core lead"
        self.check()
        for invalid in (" ", 2, None):
            with self.subTest(value=invalid):
                cable["type"] = invalid
                with self.assertRaisesRegex(ValueError, r"cables\.harness\.type: expected nonblank text"):
                    self.check()

    def test_invalid_wire_endpoint_and_port_mismatch(self):
        wire = conductor()
        self.wiring["wires"] = {"black": wire}
        wire["ends"][1]["terminal"] = "X2"
        with self.assertRaisesRegex(ValueError, "do not match the ports"):
            self.check()
        wire["ends"][1]["terminal"] = "X3"
        with self.assertRaisesRegex(ValueError, "unknown terminal"):
            self.check()

    def test_device_labels_require_an_installed_tag_and_a_name(self):
        self.wiring["device_labels"] = {SWITCH: "Limit Switch R"}
        with self.assertRaisesRegex(ValueError, "unknown installed device"):
            self.check()
        self.wiring["device_labels"] = {RADIAL: " "}
        with self.assertRaisesRegex(ValueError, "nonblank text"):
            self.check()

    def test_wire_end_can_identify_multiple_possible_terminals(self):
        end = {"component": RADIAL, "possible_terminals": ["outer", "middle"]}
        self.wiring["wires"] = {"return": {"ends": [end, {"component": CONTROL, "terminal": "X1"}]}}
        self.check()
        for options, message in [
            ([], "at least two distinct"), (["outer"], "at least two distinct"),
            (["outer", "outer"], "at least two distinct"), (["outer", "unknown"], "unknown terminal"),
            (["outer", ""], "nonblank text"), ("outer", "expected an array")
        ]:
            with self.subTest(options=options):
                end["possible_terminals"] = options
                with self.assertRaisesRegex(ValueError, message):
                    self.check()
        end.update(possible_terminals=["outer", "middle"], terminal="outer")
        with self.assertRaisesRegex(ValueError, "unsupported field"):
            self.check()
        del end["terminal"]
        self.wiring["cables"]["harness"]["ends"][1] = end
        with self.assertRaisesRegex(ValueError, "unsupported field.*possible_terminals"):
            self.check()

    def test_all_possible_terminals_must_match_a_single_declared_cable_end(self):
        wire = conductor()
        wire["ends"][0] = {"component": RADIAL, "possible_terminals": ["outer", "middle"]}
        self.wiring["wires"] = {"switch-lead": wire}
        self.check()  # harness lists the switch second; the wire lists it first
        switch = self.interfaces["models"][SWITCH]
        switch["ports"]["aux"] = {"terminals": ["outer"]}
        with self.assertRaisesRegex(ValueError, "do not match the ports"):
            self.check()
        del switch["ports"]["aux"]
        self.wiring["cables"]["harness"]["ends"][1] = {"component": RADIAL}
        self.check()
        self.wiring["cables"]["second"] = {"ends": [{"component": RADIAL, "port": "lead"},
                                                    {"component": CONTROL, "port": "X-"}]}
        self.wiring["wires"]["second"] = dict(conductor(), cable="second")
        with self.assertRaisesRegex(ValueError, "mapped to more than one cable landing"):
            self.check()

    def test_duplicate_cable_core_and_shared_landing(self):
        self.wiring["wires"] = {"black": conductor(), "red": conductor()}
        with self.assertRaisesRegex(ValueError, "duplicate core"):
            self.check()
        self.wiring["wires"]["red"]["core_id"] = "2"
        self.check()

    def test_off_cad_device_resolves_its_catalogued_interface(self):
        remote = SWITCH + "-003"
        self.wiring["devices"].append({"id": remote, "model": SWITCH})
        self.wiring["cables"]["harness"]["ends"][1]["component"] = remote
        wire = conductor()
        wire["ends"][0]["component"] = remote
        self.wiring["wires"] = {"lead": wire}
        self.check()

    def test_invalid_off_cad_identity(self):
        device = {"id": SWITCH + "-003", "model": SWITCH, "label": "Remote switch"}
        self.wiring["devices"].append(device)
        self.check()
        for changes, message in [
            ({"id": RADIAL}, "already identifies a CAD placement"),
            ({"id": "DRV-X", "model": DRIVER}, "must use model"),
            ({"id": SWITCH}, "must use model"),
            ({"id": BOARD + "-998"}, "must use model"),
            ({"id": SWITCH + "-000"}, "positive instance"),
            ({"model": "unknown"}, "unknown device model"),
            ({"id": LEAD + "-001", "model": LEAD}, "no interface definition"),
            ({"label": ""}, "nonblank text"),
        ]:
            with self.subTest(changes=changes):
                self.wiring["devices"][-1] = {**device, **changes}
                with self.assertRaisesRegex(ValueError, message):
                    self.check()
        self.wiring["devices"][-1] = device
        self.wiring["devices"].append(device)
        with self.assertRaisesRegex(ValueError, "duplicate device ID"):
            self.check()

    def test_cad_placement_cannot_supply_a_device_alias(self):
        self.wiring["devices"].append("DRV-X")
        with self.assertRaisesRegex(ValueError, "must use model"):
            validate_wiring(self.wiring, self.interfaces, {**PLACEMENTS, "DRV-X": DRIVER}, TAGS)

    def test_cable_with_two_ports_and_an_intermediate_splice(self):
        self.wiring["splices"] = {"splice-a": {"label": "Solder joint"}, "splice-b": {}}
        switch_end, board_end = conductor()["ends"]
        self.wiring["wires"] = {
            "switch-lead": {"ends": [switch_end, {"splice": "splice-a"}], "cable": "harness"},
            "join": {"ends": [{"splice": "splice-a"}, {"splice": "splice-b"}], "cable": "harness"},
            "board-lead": {"ends": [board_end, {"splice": "splice-b"}], "cable": "harness"},
        }
        self.check()
        board_end["terminal"] = "X2"
        with self.assertRaisesRegex(ValueError, "do not match the ports"):
            self.check()

    def test_cable_without_declared_ports_preserves_terminal_and_core_checks(self):
        del self.wiring["cables"]["harness"]["ends"]
        self.wiring["splices"] = {"joint": {}}
        wire = conductor()
        wire["ends"][0] = {"splice": "joint"}
        self.wiring["wires"] = {"board-lead": wire}
        self.check()
        self.wiring["wires"]["duplicate"] = copy.deepcopy(wire)
        with self.assertRaisesRegex(ValueError, "duplicate core"):
            self.check()
        del self.wiring["wires"]["duplicate"]
        wire["ends"][1]["terminal"] = "unlisted"
        with self.assertRaisesRegex(ValueError, "unknown terminal"):
            self.check()

    def test_splice_shape_and_reference(self):
        self.wiring["splices"] = {"joint": {}}
        wire = conductor()
        self.wiring["wires"] = {"board-lead": wire}
        wire["ends"][0] = {"splice": "other"}
        with self.assertRaisesRegex(ValueError, "unknown splice"):
            self.check()
        wire["ends"][0] = {"splice": "joint", "terminal": "outer"}
        with self.assertRaisesRegex(ValueError, "unsupported field.*terminal"):
            self.check()
        del self.wiring["wires"]
        self.wiring["cables"]["harness"]["ends"][0] = {"splice": "joint"}
        with self.assertRaisesRegex(ValueError, "unsupported field.*splice"):
            self.check()

    def test_reject_unimplemented_graph_types(self):
        self.wiring["jumper_bars"] = {}
        with self.assertRaisesRegex(ValueError, "unsupported field.*jumper_bars"):
            self.check()

    def test_plug_in_occupies_module_and_controller_ports(self):
        driver = DRIVER + "-001"
        second_driver = DRIVER + "-002"
        self.wiring["devices"].append({"id": driver, "model": DRIVER, "label": "Driver"})
        self.wiring["plug_ins"] = {driver: {
            "plug": "plug", "socket": {"component": CONTROL, "port": "X+"},
            "evidence": [{"source": "machine/inspection.md", "scope": "Seated in socket."}],
        }}
        self.check()
        self.wiring["devices"].append({"id": second_driver, "model": DRIVER, "label": "Second driver"})
        self.wiring["plug_ins"][second_driver] = copy.deepcopy(self.wiring["plug_ins"][driver])
        with self.assertRaisesRegex(ValueError, "already occupied"):
            self.check()
        del self.wiring["plug_ins"][second_driver]
        for occupied in ({"component": CONTROL, "port": "X+"}, {"component": driver, "port": "plug"}):
            with self.subTest(occupied=occupied):
                self.wiring["cables"]["harness"]["ends"][0] = occupied
                with self.assertRaisesRegex(ValueError, "already occupied"):
                    self.check()

    def test_plug_in_needs_real_devices_declared_ports_and_valid_evidence(self):
        self.wiring["cables"] = {}
        self.wiring["boundaries"] = {"WALL": {"label": "Wall", "ports": {"lead": {}}}}
        valid_socket = {"component": CONTROL, "port": "X+"}
        for module, plug, socket, message in (
            ("WALL", "lead", valid_socket, "unknown device"),
            (RADIAL, "lead", {"component": "WALL", "port": "absent"}, "unknown port"),
            (RADIAL, "absent", valid_socket, "unknown port"),
            (RADIAL, "lead", {"component": CONTROL, "port": "missing"}, "unknown port"),
            (RADIAL, "lead", {"component": RADIAL, "port": "lead"}, "cannot plug into itself"),
        ):
            with self.subTest(module=module, plug=plug, socket=socket):
                self.wiring["plug_ins"] = {module: {"plug": plug, "socket": socket}}
                with self.assertRaisesRegex(ValueError, message):
                    self.check()
        self.wiring["plug_ins"] = {RADIAL: {"plug": "lead", "socket": valid_socket,
                                          "evidence": [{"source": "test"}]}}
        with self.assertRaisesRegex(ValueError, "missing field.*scope"):
            self.check()

    def test_installed_device_reserves_boundary_socket(self):
        self.wiring["boundaries"] = {"WALL": {"label": "Mains strip", "ports": {"outlet": {}}}}
        socket = {"component": "WALL", "port": "outlet"}
        self.interfaces["models"][BOARD]["ports"]["ac"] = {}
        self.wiring["plug_ins"] = {CONTROL: {"plug": "ac", "socket": socket}}
        self.check()
        self.wiring["cables"]["harness"]["ends"][0] = socket
        with self.assertRaisesRegex(ValueError, "already occupied"):
            self.check()

    def test_plug_in_chain_requires_distinct_ports_and_an_acyclic_mounting_order(self):
        self.wiring["cables"] = {}
        self.interfaces["models"][SWITCH]["ports"]["socket"] = {}
        carrier = DRIVER + "-001"
        self.interfaces["models"][DRIVER]["ports"]["socket"] = {}
        self.wiring["devices"].append({"id": carrier, "model": DRIVER, "label": "Carrier"})
        self.wiring["plug_ins"] = {
            RADIAL: {"plug": "lead", "socket": {"component": carrier, "port": "socket"}},
            carrier: {"plug": "plug", "socket": {"component": CONTROL, "port": "X+"}},
        }
        self.check()
        self.wiring["plug_ins"][CONTROL] = {"plug": "X-", "socket": {"component": RADIAL, "port": "socket"}}
        with self.assertRaisesRegex(ValueError, "mounting cycle"):
            self.check()

    def test_boundaries_and_port_level_wire_ends(self):
        self.wiring["boundaries"] = {"FRAME": {"label": "Machine frame", "ports": {"bond": {}}}}
        frame = {"component": "FRAME", "port": "bond"}
        self.wiring["wires"] = {"earth": {"ends": [frame, {"component": CONTROL, "terminal": "X1"}]}}
        self.check()
        frame["port"] = "missing"
        with self.assertRaisesRegex(ValueError, "unknown port"):
            self.check()
        frame.update(port="bond", terminal="1")
        with self.assertRaisesRegex(ValueError, "unsupported field.*terminal"):
            self.check()
        del self.wiring["wires"]
        self.wiring["boundaries"][CONTROL] = {"label": "Duplicate"}
        with self.assertRaisesRegex(ValueError, "already identifies"):
            self.check()
        del self.wiring["boundaries"][CONTROL]
        self.wiring["boundaries"]["FRAME"]["ports"]["bond"]["terminals"] = ["missing"]
        with self.assertRaisesRegex(ValueError, "unknown terminal"):
            self.check()

    def test_cable_member_on_connector_still_matches_specified_port(self):
        wire = conductor()
        wire["ends"][1] = {"component": CONTROL, "port": "X-"}
        self.wiring["wires"] = {"member": wire}
        self.check()
        wire["ends"][1]["port"] = "X+"
        with self.assertRaisesRegex(ValueError, "do not match the ports"):
            self.check()

    def test_direct_cable_entry_matches_a_component_or_its_unowned_terminal(self):
        direct = {"component": RADIAL}
        cable = self.wiring["cables"]["harness"]
        cable["ends"][1] = direct
        wire = conductor()  # reverse order relative to the cable
        self.wiring["wires"] = {"member": wire}
        self.check()
        wire["ends"][0] = direct
        self.check()
        for wrong_end in ({"component": RADIAL, "port": "lead"}, {"component": CONTROL}):
            with self.subTest(wrong_end=wrong_end):
                wire["ends"][0] = wrong_end
                with self.assertRaisesRegex(ValueError, "do not match"):
                    self.check()
        wire["ends"][0] = {"component": RADIAL, "terminal": "outer"}
        self.interfaces["models"][SWITCH]["ports"]["lead"]["terminals"] = ["outer"]
        with self.assertRaisesRegex(ValueError, "do not match"):
            self.check()

    def test_captive_landing_requires_a_known_component_and_declared_cable_ends(self):
        ends = self.wiring["cables"]["harness"]["ends"]
        ends[1] = {"component": "missing"}
        with self.assertRaisesRegex(ValueError, "unknown device 'missing'"):
            self.check()
        wire = conductor()
        ends[1] = {"component": RADIAL}
        wire["ends"][0] = ends[1]
        self.wiring["wires"] = {"member": wire}
        del self.wiring["cables"]["harness"]["ends"]
        with self.assertRaisesRegex(ValueError, "requires declared ends"):
            self.check()
        del wire["cable"]
        with self.assertRaisesRegex(ValueError, "direct component landing requires a cable"):
            self.check()

    def test_terminal_cannot_be_assigned_to_port_and_direct_entry(self):
        harness = self.wiring["cables"]["harness"]
        self.wiring["cables"]["fixed"] = {"ends": [harness["ends"][0], {"component": RADIAL}]}
        self.wiring["wires"] = {"removable": conductor(), "fixed": dict(conductor(), cable="fixed")}
        with self.assertRaisesRegex(ValueError, "mapped to more than one cable landing"):
            self.check()

    def test_distinct_ports_on_one_component_disambiguate_partial_landings(self):
        board = self.interfaces["models"][BOARD]
        board["ports"] = {"A": {}, "B": {}}
        points = [{"component": CONTROL, "port": key} for key in ("A", "B")]
        self.wiring["cables"]["harness"]["ends"] = points
        self.wiring["wires"] = {"loop": {"cable": "harness", "ends": points[::-1]}}
        self.check()
        self.wiring["wires"]["loop"]["ends"] = [{"component": CONTROL, "terminal": key}
                                                for key in ("X1", "X2")]
        with self.assertRaisesRegex(ValueError, "ambiguous port assignment"):
            self.check()

    def test_candidate_interface_removal_breaks_live_topology(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for subdir in ("parts", "cad", "wiring"):
                (root / "hardware" / subdir).mkdir(parents=True)
            (root / "hardware/parts/parts-list.csv").write_text(
                "model_tag,part\n" + "".join(f"{tag},{name}\n" for tag, name in MODEL_NAMES.items()))
            (root / "hardware/cad/placements.csv").write_text(
                "placement_tag,model_tag\n" + "".join(f"{k},{v}\n" for k, v in PLACEMENTS.items()))
            path = root / "hardware/parts/interfaces.json"
            path.write_text(json.dumps(self.interfaces))
            (root / "hardware/wiring/wiring.json").write_text(json.dumps(self.wiring))
            validate_repository(root)
            candidate = copy.deepcopy(self.interfaces)
            del candidate["models"][SWITCH]["ports"]["lead"]
            with self.assertRaisesRegex(ValueError, "unknown port 'lead'"):
                validate_repository(root, interfaces=candidate)
            self.assertEqual(load_json(path), self.interfaces)


if __name__ == "__main__":
    unittest.main()
