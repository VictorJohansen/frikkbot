import importlib.util
from pathlib import Path
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("frikkbot_firmware_build", ROOT / "build.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class FirmwareBuildTests(unittest.TestCase):
    def setUp(self):
        self.lock = builder.read_json(ROOT / "upstream.lock.json")

    def test_release_inputs_and_required_headers(self):
        config = builder.check_inputs(self.lock)
        self.assertEqual(set(config), {"Configuration.h", "Configuration_adv.h"})

    def test_modified_input_fails_before_build(self):
        self.lock["reference"]["inputs_sha256"]["configuration.json"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "configuration.json"):
            builder.check_inputs(self.lock)

    def test_header_override_semantics(self):
        source = "// #define ENABLE_MOTION 0\n#define OLD_MODE 99\n#define FEED 600\n"
        settings = {"ENABLE_MOTION": "", "OLD_MODE": None, "FEED": "1200"}
        self.assertEqual(builder.configure(source, settings),
                         "#define ENABLE_MOTION\n// #define OLD_MODE\n#define FEED 1200\n")

    def test_ambiguous_upstream_define_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "found 2"):
            builder.configure("#define FEED 300\n#define FEED 400\n", {"FEED": "600"})

    def test_invalid_upstream_archive_is_rejected_before_extraction(self):
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            archive = work / "source.tar.gz"
            archive.write_bytes(b"incorrect release")
            with self.assertRaisesRegex(ValueError, "archive checksum"):
                builder.prepare(work, archive, work, {}, self.lock)
            self.assertEqual(list(work.iterdir()), [archive])
