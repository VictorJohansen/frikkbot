import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

PARTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PARTS))
import add_interface as cli


class InterfaceCommandTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.parts = self.root / "hardware/parts"
        self.parts.mkdir(parents=True)
        self.registry = self.parts / "interfaces.json"
        self.initial = {"ports": {"lead": {"label": "Lead attachment"}}}
        self.registry.write_bytes(cli.json_bytes({"schema_version": 1, "models": {"SEN-LIM-001": self.initial}}))
        (self.parts / "parts-list.csv").write_text("model_tag,part\nSEN-LIM-001,Switch\nSEN-CAM-001,Camera\n")
        cad = self.root / "hardware/cad"
        cad.mkdir()
        (cad / "placements.csv").write_text("placement_tag,model_tag\nSEN-LIM-001-001,SEN-LIM-001\n")
        wiring = self.root / "hardware/wiring"
        wiring.mkdir()
        (wiring / "wiring.json").write_text('{"schema_version":1,"devices":["SEN-LIM-001-001"]}')

    def command(self, *args):
        messages = io.StringIO()
        with contextlib.redirect_stdout(messages), contextlib.redirect_stderr(messages):
            code = cli.main(args, root=self.root)
        return code, messages.getvalue()

    def models(self):
        return cli.load_json(self.registry)["models"]

    def test_starter_is_idempotent_and_existing_entries_survive(self):
        self.registry.chmod(0o644)
        self.assertEqual(self.command("SEN-CAM-001", "--no-edit")[0], 0)
        self.assertEqual(self.models(), {"SEN-LIM-001": self.initial, "SEN-CAM-001": {"ports": {}, "terminals": {}}})
        self.assertEqual(self.registry.stat().st_mode & 0o777, 0o644)
        with patch.object(cli, "atomic_write", side_effect=AssertionError("Unexpected write")):
            self.assertEqual(self.command("SEN-LIM-001", "--no-edit")[0], 0)
            self.assertEqual(self.command("SEN-CAM-001", "--no-edit")[0], 0)

    def test_rejects_unknown_tag_and_invalid_json_with_no_write(self):
        before = self.registry.read_bytes()
        self.assertEqual(self.command("SEN-CAM-099", "--no-edit")[0], 1)
        self.assertEqual(self.command("SEN-LIM-001-001", "--no-edit")[0], 1)
        entry = self.root / "candidate.json"
        for problem in ['{"terminals":{"1":{},"1":{}}}', '{"ports":{"lead":{"terminals":["unknown"]}}}', '[]']:
            with self.subTest(problem=problem):
                entry.write_text(problem)
                self.assertEqual(self.command("SEN-CAM-001", "--from-file", str(entry))[0], 1)
        self.assertEqual(self.registry.read_bytes(), before)

    def test_file_can_supply_repeated_labels_and_unknown_contacts(self):
        entry = {"terminals": {"1": {"label": "GND"}, "2": {"label": "GND"}}, "ports": {"USB": {}}}
        file = self.root / "entry.json"
        file.write_bytes(cli.json_bytes(entry))
        self.assertEqual(self.command("SEN-CAM-001", "--from-file", str(file))[0], 0)
        self.assertEqual(self.models()["SEN-CAM-001"], entry)

    def test_removing_a_port_used_by_the_wiring_is_rejected(self):
        with (self.root / "hardware/cad/placements.csv").open("a") as stream:
            stream.write("SEN-LIM-001-002,SEN-LIM-001\n")
        devices = ["SEN-LIM-001-001", "SEN-LIM-001-002"]
        cable = {"ends": [{"component": tag, "port": "lead"} for tag in devices]}
        (self.root / "hardware/wiring/wiring.json").write_bytes(cli.json_bytes(
            {"schema_version": 1, "devices": devices, "cables": {"test": cable}}))
        file = self.root / "changed.json"
        file.write_text('{"ports":{}}')
        code, message = self.command("SEN-LIM-001", "--from-file", str(file))
        self.assertEqual(code, 1)
        self.assertIn("lead", message)
        self.assertEqual(self.models()["SEN-LIM-001"], self.initial)

    def test_editor_receives_only_the_one_entry_and_merges_unrelated_edit(self):
        def edit(argv, *, check):
            self.assertTrue(check)
            self.assertEqual(argv[:-1], ["my editor", "--wait"])
            file = Path(argv[-1])
            self.assertEqual(cli.load_json(file), self.initial)
            self.assertEqual(self.command("SEN-CAM-001", "--no-edit")[0], 0)
            file.write_bytes(cli.json_bytes({"description": "Verified switch", **self.initial}))
        with patch.dict(cli.os.environ, {"VISUAL": '"my editor" --wait', "EDITOR": "unused"}), \
                patch.object(cli.subprocess, "run", side_effect=edit):
            self.assertEqual(self.command("SEN-LIM-001")[0], 0)
        self.assertEqual(self.models()["SEN-LIM-001"]["description"], "Verified switch")
        self.assertIn("SEN-CAM-001", self.models())

    def test_same_entry_conflict_preserves_other_writer_and_edited_draft(self):
        other = {**self.initial, "description": "Other contributor"}
        mine = {**self.initial, "description": "This contributor"}
        drafts = []

        def edit(argv, *, check):
            file = Path(argv[-1])
            drafts.append(file)
            self.addCleanup(file.unlink, missing_ok=True)
            cli.save_entry(self.root, self.registry, "SEN-LIM-001", self.initial, other)
            file.write_bytes(cli.json_bytes(mine))
        with patch.dict(cli.os.environ, {"VISUAL": "editor"}), patch.object(cli.subprocess, "run", side_effect=edit):
            code, message = self.command("SEN-LIM-001")
        self.assertEqual(code, 1)
        self.assertIn("changed during editing", message)
        self.assertEqual(cli.load_json(drafts[0]), mine)
        self.assertEqual(self.models()["SEN-LIM-001"], other)

    def test_exiting_editor_without_changes_or_with_error_leaves_register_alone(self):
        before = self.registry.read_bytes()
        with patch.dict(cli.os.environ, {"VISUAL": "editor"}):
            with patch.object(cli.subprocess, "run"):
                self.assertEqual(self.command("SEN-CAM-001")[0], 0)
            with patch.object(cli.subprocess, "run", side_effect=subprocess.CalledProcessError(1, ["editor"])):
                self.assertEqual(self.command("SEN-CAM-001")[0], 1)
        self.assertEqual(self.registry.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
