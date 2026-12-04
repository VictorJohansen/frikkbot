import csv
from pathlib import Path
import sys
import tempfile
import unittest

PARTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PARTS))
from render_catalog import derive_placed_parts, read_diagram_links, render_catalog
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


class CatalogPreviewTests(unittest.TestCase):
    def test_previews_share_one_model_row_and_keep_both_cad_placements(self):
        with (PARTS / "parts-list.csv").open(encoding="utf-8", newline="") as stream:
            fields = csv.DictReader(stream).fieldnames
        switch = dict.fromkeys(fields, "")
        switch.update(model_tag="SEN-LIM-001", part='Lever "A" & spring | switch',
                      scope="Assembly model", used_in="SEN-LIM-001-001 SEN-LIM-001-002")
        spare = dict(switch, model_tag="SEN-LIM-002", scope="Owned spare", used_in="")
        missing = dict(switch, model_tag="SEN-LIM-003", used_in="")
        available = {"SEN-LIM-001.png": (240, 144), "SEN-LIM-002.png": (400, 320), "sen-lim-003.png": (240, 144)}
        catalog = render_catalog([switch, spare, missing], {}, set(), preview_sizes=available)
        tables, details = catalog.split("\n## Model details\n")
        build, options = tables.split("## Options, spares and earlier models")
        for table, tag, thumb_height, detail_height in ((build, "SEN-LIM-001", 39, 144),
                                                       (options, "SEN-LIM-002", 52, 192)):
            path = f"previews/{tag}.png"
            self.assertIn(f'<img src="{path}" width="65" height="{thumb_height}"', table)
            self.assertIn(f'>]({path}) | [{tag}](#{tag.lower()})', table)
            profile = details.split(f"#### {tag}\n", 1)[1].split("\n#### ", 1)[0]
            self.assertIn(f'<img src="{path}" width="240" height="{detail_height}" alt="CAD view of ', profile)
        self.assertIn('alt="Enlarge CAD view of Lever &quot;A&quot; &amp; spring &#124; switch"', build)
        self.assertIn("| — | [SEN-LIM-003](#sen-lim-003)", build)
        self.assertEqual(tables.count("<img "), 2)
        self.assertEqual(details.count("<img "), 2)
        self.assertNotIn("<img ", details.split("#### SEN-LIM-003\n")[1])
        for tag in switch["used_in"].split():
            self.assertIn(f"[{tag}](../cad/placement-index.md#{tag.lower()})", catalog)


class CatalogDiagramTests(unittest.TestCase):
    def test_only_illustrated_models_link_to_all_their_uses(self):
        with tempfile.TemporaryDirectory() as folder:
            diagram = Path(folder) / "diagram.svg"
            diagram.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg"><g>'
                '<a data-part-model="WIR-HAR-002" data-part-use="R-MOTOR-LEAD" id="r-lead"/>'
                '<a data-part-model="WIR-HAR-002" data-part-use="H [left] &amp; right" id="h%20lead"/>'
                '<a href="catalog.md#unrelated"/>'
                '</g></svg>'
            )
            links = read_diagram_links(diagram)
        with (PARTS / "parts-list.csv").open(encoding="utf-8", newline="") as stream:
            rows = [row for row in csv.DictReader(stream) if row["model_tag"] in ("WIR-HAR-002", "WIR-HAR-003")]
        catalog = render_catalog(rows, {}, set(), diagram_links=links)
        diagram_rows = [line for line in catalog.splitlines() if line.startswith("**Wiring diagram**")]
        self.assertEqual(diagram_rows, [
            "**Wiring diagram** · [H &#91;left&#93; &amp; right](../wiring/diagram.svg#h%2520lead)"
            " · [R-MOTOR-LEAD](../wiring/diagram.svg#r-lead)"
        ])
        first, second = catalog.split("#### WIR-HAR-003")
        self.assertIn(diagram_rows[0], first.split("#### WIR-HAR-002")[1])
        self.assertNotIn("**Wiring diagram**", second)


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

    def test_placement_bookmarks_land_at_model_heading_and_used_in_links_keep_their_destinations(self):
        with (PARTS / "parts-list.csv").open(newline="") as stream:
            row = dict.fromkeys(csv.DictReader(stream).fieldnames, "")
        model = "SEN-LIM-001"
        first, second = f"{model}-001", f"{model}-002"
        row.update(model_tag=model, used_in=f"{first} {second}")
        catalog = render_catalog([row], {}, {second})
        anchors = "".join(f'<a name="{tag.lower()}"></a>' for tag in (first, second))
        self.assertIn(f"{anchors}\n\n#### {model}\n", catalog)
        for tag, destination in ((first, "../cad/placement-index.md"), (second, "../wiring/connections.md")):
            anchor = f'<a name="{tag.lower()}"></a>'
            self.assertEqual(catalog.count(anchor), 1)
            self.assertIn(f"[{tag}]({destination}#{tag.lower()})", catalog)
