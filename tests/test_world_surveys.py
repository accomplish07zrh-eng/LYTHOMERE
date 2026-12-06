"""Record and verify the world survey format using deliberately synthetic HTML."""

from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from struct import iter_unpack
from tempfile import TemporaryDirectory
import unittest


SURVEYS = Path(__file__).resolve().parents[1] / "collection/atmosphere/brumere-surface-finishes/surveys"
FIXTURE = SURVEYS / "fixture"
SPEC = importlib.util.spec_from_file_location("export_surveys", SURVEYS / "export_surveys.py")
EXPORT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(EXPORT)
PIXELS = bytes((17, 81, 208, 0, 28, 7, 99, 255, 254, 36, 4, 167, 200, 13, 8, 1))


class SurveysTest(unittest.TestCase):
    def setUp(self):
        self.html = FIXTURE / "site.html"
        self.specification = FIXTURE / "survey.json"
        self.descriptor = json.loads(self.specification.read_bytes())

    def test_read_only_requested_grid_and_preserve_zero_fourth_channel(self):
        files, hashes = EXPORT.read_grids(self.html.read_bytes(), self.descriptor)
        self.assertEqual(files, {"test-grid": PIXELS})
        self.assertEqual(hashes["html_sha256"], self.descriptor["source"]["html_sha256"])

    def test_png_round_trip_and_corrupted_grid_detection(self):
        from PIL import Image

        with TemporaryDirectory() as temporary:
            output = Path(temporary) / "generated"
            EXPORT.run(self.html, self.specification, output)
            png = output / "test-grid.png"
            self.assertEqual(EXPORT.read_png(png, [2, 2]), PIXELS)
            self.assertEqual(set(p.name for p in output.iterdir()), {"manifest.json", "test-grid.png"})
            EXPORT.run(self.html, self.specification, output, verify=True)
            image = Image.frombytes("RGBA", (2, 2), bytes([0]) + PIXELS[1:])
            image.save(png)
            self.assertRaisesRegex(ValueError, "PNG samples differ", EXPORT.run,
                                   self.html, self.specification, output, True)

    def test_archived_street_shifts_sum_to_streets_red(self):
        descriptor = json.loads((SURVEYS / "shifts.json").read_bytes())
        grid = descriptor["maps"]["shifts"]
        png = SURVEYS / grid["file"]
        size = [890, 750]
        self.assertEqual(grid["size_px"], size)
        self.assertEqual(sha256(png.read_bytes()).hexdigest(), grid["reference_png_sha256"])
        shifts = EXPORT.read_png(png, size)
        self.assertEqual(sha256(shifts).hexdigest(), grid["rgba_sha256"])
        streets = EXPORT.read_png(SURVEYS / "streets.png", size)
        combined = bytes(sum(cell) for cell in iter_unpack("4B", shifts))
        self.assertEqual(combined, streets[::4])

    def test_bad_input_never_publishes_an_output(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            html, output = root / "another.html", root / "generated"
            html.write_bytes(self.html.read_bytes() + b" ")
            self.assertRaisesRegex(ValueError, "Input HTML SHA-256", EXPORT.run, html, self.specification, output)
            self.assertFalse(output.exists())

    def test_wrong_pixel_count_is_rejected(self):
        self.descriptor["maps"]["test-grid"]["size_px"] = [10, 2]
        self.assertRaisesRegex(ValueError, "Invalid RGBA extent", EXPORT.read_grids,
                               self.html.read_bytes(), self.descriptor)

    def test_world_spacing_is_checked(self):
        self.descriptor["maps"]["test-grid"]["metres_per_texel"] = 0.5
        self.assertRaisesRegex(ValueError, "Grid sampling does not match", EXPORT.read_grids,
                               self.html.read_bytes(), self.descriptor)
