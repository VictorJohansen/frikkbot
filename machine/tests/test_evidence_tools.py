"""Exercise the evidence workflow without writing to the machine's actual log."""

import base64
from concurrent.futures import ThreadPoolExecutor
import io
from contextlib import redirect_stdout
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from machine import evidence_tools as cli


PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8A"
    "AwMCAO+a1AAAAABJRU5ErkJggg=="
)


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / cli.LOG
        self.folder.mkdir(parents=True)
        shutil.copyfile(cli.ROOT / cli.LOG / "template.md", self.folder / "template.md")
        self.photo = self.root / "Switch [front] (#1) 100%.png"
        self.photo.write_bytes(PNG)

    def add(self, day="2030-05-01"):
        return cli.create_record(self.folder, day, "correction", "Trace the switch",
                                 ["SEN-LIM-001-002", "R-HOME-LEAD"])

    def command(self, *args):
        output = io.StringIO()
        with redirect_stdout(output):
            cli.main(["--root", str(self.root), *args])
        return output.getvalue().splitlines()

    def test_full_workflow_and_independent_photo_tags(self):
        [created] = self.command("add", "--date", "2030-05-01", "--type", "correction",
                                 "--title", "Check radial home", "--tag", "SEN-LIM-001-002")
        record = self.root / created
        self.assertEqual(record.name, "2030-05-01-01.md")
        text = record.read_text()
        self.assertIn("# Check radial home", text)
        self.assertIn("type: correction", text)
        self.assertEqual(cli.entry_tags(text), ["SEN-LIM-001-002"])
        self.assertIn("**Updated records**", text)
        [picture] = self.command("photo", record.stem, str(self.photo), "--tag", "R-HOME-LEAD",
                                 "--tag", "SEN-LIM-001-002", "--caption", "Lugs [1–2] <rear>")
        saved = record.read_text()
        self.assertIn("Switch%20%5Bfront%5D%20%28%231%29%20100%25.png", saved)
        self.assertIn("Lugs \\[1–2\\] &lt;rear&gt;", saved)
        self.assertEqual((self.root / picture).read_bytes(), PNG)
        self.assertEqual(self.command("find", "sen-lim-001-002"), [created, picture])
        self.assertEqual(self.command("find", "sen-lim-001-002", "--photos"), [picture])
        self.assertEqual(self.command("find", "R-HOME-LEAD", "SEN-LIM-001-002"), [picture])
        self.assertEqual(self.command("find", "R-HOME"), [])
        [other] = self.command("photo", record.stem, str(self.photo), "--tag", "h-01",
                               "--name", "other.png")
        self.assertEqual(self.command("find", "H-01"), [other])
        self.assertEqual(self.command("find", "SEN-LIM-001-002", "h-01"), [])

    def test_legacy_record_with_handwritten_tags_and_no_photo_section(self):
        record = self.folder / "2029-09-04-01.md"
        initial = "---\ntype: correction\ntags: [h-01, SEN-LIM-001-001]\n---\n\n# Height\n"
        record.write_text(initial)
        self.assertEqual(cli.entry_tags(initial), ["h-01", "SEN-LIM-001-001"])
        photo = cli.attach_photo(self.folder, record.stem, self.photo, ["H-HOME-LEAD"])
        self.assertEqual(self.command("find", "H-01"), [str(record.relative_to(self.root))])
        self.assertEqual(self.command("find", "H-HOME-LEAD", "--photos"),
                         [str(photo.relative_to(self.root))])
        self.assertTrue(record.read_text().startswith(initial))
        self.assertEqual(record.read_text().count("## Photos"), 1)

    def test_existing_file_and_invalid_input_leave_record_intact(self):
        record = self.add()
        dest = cli.attach_photo(self.folder, record.stem, self.photo, ["h-01"])
        before = record.read_bytes()
        with self.assertRaisesRegex(ValueError, "already exists"):
            cli.attach_photo(self.folder, record.stem, self.photo, ["different"])
        with self.assertRaisesRegex(ValueError, "filename"):
            cli.attach_photo(self.folder, record.stem, self.photo, ["h-01"], name="../new.png")
        with self.assertRaises(ValueError):
            cli.attach_photo(self.folder, record.stem, self.photo, ["a tag with spaces"])
        with self.assertRaises(ValueError):
            self.add("2030-02-30")
        with self.assertRaises(ValueError):
            cli.attach_photo(self.folder, "../escape", self.photo, ["h-01"])
        with self.assertRaises(FileNotFoundError):
            cli.attach_photo(self.folder, record.stem, self.root / "missing.png", ["h-01"])
        self.assertEqual(record.read_bytes(), before)
        self.assertEqual(dest.read_bytes(), PNG)

    def test_failed_entry_update_rolls_back_new_photo(self):
        record = self.add()
        before = record.read_bytes()
        with patch.object(cli, "atomic_write", side_effect=OSError("no space")):
            with self.assertRaisesRegex(OSError, "no space"):
                cli.attach_photo(self.folder, record.stem, self.photo, ["h-01"])
        self.assertEqual(record.read_bytes(), before)
        self.assertEqual(list(self.folder.rglob("*.png")), [])

    def test_concurrent_adds_and_attaches_keep_all_records_and_tags(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            entries = list(pool.map(lambda _: self.add(), range(5)))
            record = entries[0]
            photos = list(pool.map(
                lambda i: cli.attach_photo(self.folder, record.stem, self.photo,
                                           [f"TEST-{i}"], name=f"{i}.png"),
                range(4),
            ))
        self.assertEqual(sorted(e.stem for e in entries),
                         [f"2030-05-01-{i:02d}" for i in range(1, 6)])
        for i, photo in enumerate(photos):
            self.assertEqual(list(cli.find_matches(self.folder, [f"TEST-{i}"], True)), [photo])


if __name__ == "__main__":
    unittest.main()
