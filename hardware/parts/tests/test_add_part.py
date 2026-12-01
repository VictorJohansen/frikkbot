import contextlib
import csv
import io
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

PARTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PARTS))
import add_part


class AddPartTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.csv_path = self.root / add_part.CATALOG
        self.csv_path.parent.mkdir(parents=True)
        with (PARTS / "parts-list.csv").open(newline="") as current:
            fields = next(csv.reader(current))
        with self.csv_path.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fields, lineterminator="\n")
            writer.writeheader()
            writer.writerow({"part": "Lever switch", "model_tag": "SEN-LIM-001", "scope": "Candidate"})
        self.baseline = self.csv_path.read_bytes()
        register = self.root / add_part.TAG_REGISTER
        register.parent.mkdir(parents=True)
        shutil.copy(add_part.ROOT / add_part.TAG_REGISTER, register)

    def command(self, *args, tty=False):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output), patch("sys.stdin.isatty", return_value=tty):
            result = add_part.main(args, root=self.root)
        self.assertEqual(result, 0)
        return output.getvalue()

    def test_reuse_cancel_and_list_never_change_catalog(self):
        original = self.csv_path.read_bytes()
        for options in ((), ("--list",), ("--reuse", "sen-lim-001")):
            self.assertIn("SEN-LIM-001", self.command("sen-lim", *options))
        with patch("builtins.input", return_value=""):
            self.command("SEN-LIM", tty=True)
        self.assertEqual(original, self.csv_path.read_bytes())

    def test_new_preserves_existing_rows_and_has_no_installed_quantity(self):
        original = self.csv_path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n").rstrip(b"\r\n")
        self.csv_path.write_bytes(original)
        name = 'Maker X, "long lever"'
        self.command("SEN-LIM", "--new", name, "--assembly", "Height", "--source", "docs/part-tags.md")
        updated = self.csv_path.read_bytes()
        self.assertTrue(updated.startswith(original + b"\r\n"))
        self.assertTrue(updated.endswith(b"\r\n"))
        with self.csv_path.open(newline="") as stream:
            row = list(csv.DictReader(stream))[-1]
        self.assertEqual((row["model_tag"], row["part"], row["source_record"]), ("SEN-LIM-002", name, "docs/part-tags.md"))
        self.assertEqual((row["quantity"], row["used_in"], row["scope"]), ("", "", "Candidate"))
        with self.assertRaises(SystemExit):
            self.command("SEN-LIM", "--new", name)
        self.assertEqual(updated, self.csv_path.read_bytes())

    def test_retired_numbers_in_history_and_machine_record_stay_reserved(self):
        self.command("SEN-LIM", "--new", "Temporary candidate")
        for args in (("init", "-q"), ("add", str(add_part.CATALOG)),
                     ("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "Add candidate")):
            subprocess.run(["git", *args], cwd=self.root, check=True)
        self.csv_path.write_bytes(self.baseline)
        self.assertIn("SEN-LIM-003", self.command("SEN-LIM", "--new", "Next option"))
        evidence = self.root / "machine/as-built.md"
        evidence.parent.mkdir()
        evidence.write_text("Retired SEN-LIM-007-001 from the lab machine.")
        self.assertIn("SEN-LIM-008", self.command("SEN-LIM", "--new", "Following option"))

    def test_first_model_and_number_exhaustion(self):
        result = self.command("ELE-CMP", "--new", "Example compute module", "--how-to-obtain", "Buy")
        self.assertIn("ELE-CMP-001", result)
        evidence = self.root / "machine/as-built.md"
        evidence.parent.mkdir()
        evidence.write_text("Retired SEN-LIM-999-001.")
        before = self.csv_path.read_bytes()
        with self.assertRaises(SystemExit):
            self.command("SEN-LIM", "--new", "A different option")
        self.assertEqual(before, self.csv_path.read_bytes())

    def test_migrated_motor_tags_stay_reserved_in_a_fresh_checkout(self):
        migration = self.root / "hardware/cad/tag-migration.md"
        migration.parent.mkdir()
        migration.write_text("Keep ACT-STP-001. The retired models were ACT-STP-002 and ACT-STP-003.")
        self.assertIn("ACT-STP-004", self.command("ACT-STP", "--new", "Another stepper model"))

    def test_invalid_family_source_or_reuse_does_not_write(self):
        before = self.csv_path.read_bytes()
        for args in (("CAD-REF", "--new", "A reference"), ("FOO-BAR", "--list"),
                     ("SEN-LIM", "--new", "Switch", "--source", "../other"),
                     ("SEN-LIM", "--new", "Switch", "--source", "missing.txt"),
                     ("SEN-LIM", "--reuse", "ELE-CMP-001")):
            with self.subTest(args=args), self.assertRaises(SystemExit):
                self.command(*args)
        self.assertEqual(before, self.csv_path.read_bytes())

    def test_concurrent_additions_have_distinct_tags(self):
        cli = self.csv_path.parent / "add_part.py"
        shutil.copy(PARTS / "add_part.py", cli)
        shutil.copy(PARTS / "catalog_io.py", cli.parent)
        processes = [subprocess.Popen([sys.executable, str(cli), "SEN-LIM", "--new", f"New option {n}"],
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for n in range(3)]
        for proc in processes:
            out, error = proc.communicate(timeout=15)
            self.assertEqual(proc.returncode, 0, out + error)
        with self.csv_path.open(newline="") as stream:
            new_tags = {r["model_tag"] for r in csv.DictReader(stream) if r["part"].startswith("New option ")}
        self.assertEqual(new_tags, {"SEN-LIM-002", "SEN-LIM-003", "SEN-LIM-004"})


if __name__ == "__main__":
    unittest.main()
