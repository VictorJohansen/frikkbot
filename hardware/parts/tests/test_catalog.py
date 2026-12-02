import csv
from pathlib import Path
import sys
import tempfile
import unittest

PARTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PARTS))
from render_catalog import derive_placed_parts, render_catalog
from builder_files import build_category


class BuilderDownloadTests(unittest.TestCase):
    def test_printed_and_wooden_parts_keep_one_category_across_families(self):
        with (PARTS / "parts-list.csv").open(encoding="utf-8", newline="") as stream:
            rows = {row["model_tag"]: row for row in csv.DictReader(stream)}
        expected = {"STR-CAP-001": "print", "STR-PLT-002": "wood", "TRN-PLT-001": "wood",
                    "STR-EXT-002": "structure", "SEN-CAM-002": None}
        for tag, category in expected.items():
            with self.subTest(tag=tag):
                self.assertEqual(build_category(rows[tag]), category)


class BuildQuantityTests(unittest.TestCase):
    def test_placed_option_and_spare_do_not_add_to_build_quantity(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "parts.csv"
            with path.open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(("model_tag", "scope", "quantity", "used_in"))
                writer.writerow(("SEN-LIM-001", "Assembly model", "", ""))
                writer.writerow(("SEN-HAL-001", "Assembly design option", "1", ""))
                writer.writerow(("STR-PLT-004", "Owned spare", "1", ""))
                writer.writerow(("ELE-JMP-001", "Physical build", "", ""))
                writer.writerow(("WIR-USB-001", "Physical build", "1", ""))
            placements = [
                {"model_tag": tag, "placement_tag": f"{tag}-{number:03}"}
                for tag, number in (("SEN-LIM-001", 1), ("SEN-LIM-001", 2), ("SEN-HAL-001", 1))
            ]
            rows, updated = derive_placed_parts(path, placements)
            self.assertEqual([row["quantity"] for row in rows], ["2", "", "", "", "1"])
            self.assertEqual(rows[1]["used_in"], "SEN-HAL-001-001")
            path.write_bytes(updated.encode())
            self.assertEqual(derive_placed_parts(path, placements)[1], updated)

    def test_installed_wiring_tag_links_to_wiring_and_retains_physical_build_quantity(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "parts.csv"
            columns = next(csv.reader((PARTS / "parts-list.csv").read_text().splitlines()))
            model = "PWR-SUP-001"
            key = model + "-001"
            with path.open("w", newline="") as stream:
                writer = csv.DictWriter(stream, columns)
                writer.writeheader()
                writer.writerow({"model_tag": model, "scope": "Physical build", "quantity": "2"})
            wired = [{"model_tag": model, "placement_tag": key}]
            rows, updated = derive_placed_parts(path, [], wired)
            self.assertEqual((rows[0]["used_in"], rows[0]["quantity"]), (key, "2"))
            self.assertIn(f"[{key}](../wiring/connections.md#{key.lower()})", render_catalog(rows, {}, {key}))
            path.write_text(updated)
            self.assertEqual(derive_placed_parts(path, [], wired)[1], updated)
            with self.assertRaisesRegex(ValueError, "Duplicate placement"):
                derive_placed_parts(path, wired, wired)

    def test_used_in_anchors_select_each_placement_and_preserve_its_destination(self):
        with (PARTS / "parts-list.csv").open(newline="") as stream:
            row = dict.fromkeys(csv.DictReader(stream).fieldnames, "")
        model = "SEN-LIM-001"
        first, second = f"{model}-001", f"{model}-002"
        row.update(model_tag=model, used_in=f"{first} {second}")
        catalog = render_catalog([row], {}, {second})
        for tag, destination in ((first, "../cad/placement-index.md"), (second, "../wiring/connections.md")):
            anchor = f'<a name="{tag.lower()}"></a>'
            self.assertEqual(catalog.count(anchor), 1)
            self.assertIn(f"{anchor}[{tag}]({destination}#{tag.lower()})", catalog)
