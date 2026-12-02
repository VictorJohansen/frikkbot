import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from render_prints import print_downloads


class PrintDownloadTests(unittest.TestCase):
    def test_repacked_job_must_contain_the_original_gcode(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "jobs").mkdir()
            job = root / "jobs/plate.gcode.3mf"
            with ZipFile(job, "w") as archive:
                archive.writestr("Metadata/plate_1.gcode", b"G90\n")
            source = "files/plates/example.gcode.3mf"
            plate = {"sliced": source, "embedded_gcode_sha256": hashlib.sha256(b"G90\n").hexdigest()}
            record = {"path": source, "download": "jobs/plate.gcode.3mf", "sha256": "original archive",
                      "download_sha256": hashlib.sha256(job.read_bytes()).hexdigest()}
            index = {"files": [record], "plates": {"example": plate}}
            self.assertEqual(print_downloads(index, root), {source: "jobs/plate.gcode.3mf"})
            plate["embedded_gcode_sha256"] = hashlib.sha256(b"G91\n").hexdigest()
            with self.assertRaisesRegex(ValueError, "recorded printer program"):
                print_downloads(index, root)
