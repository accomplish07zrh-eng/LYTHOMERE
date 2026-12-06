"""Room survey tests preserve all four IDs and the original Float32 bit patterns."""

from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


ROOMS = Path(__file__).resolve().parents[1] / "collection/atmosphere/brumere-surface-finishes/surveys/rooms"
SPEC = importlib.util.spec_from_file_location("export_rooms", ROOMS / "export_rooms.py")
EXPORT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(EXPORT)
GRID = bytes((1, 0, 0, 0, 0, 0, 0, 0))
VALUES = bytes(48) + struct.pack("<12f", 1.125, 2.5, 3.125, 1.85, 0, -1, 0, 1.95, 1, .32, -1000, 0)
SHAPE = {"bounds": {"west": 12, "north": 32, "width": 2, "depth": 1}, "gridSize": [2, 1], "tableSize": [3, 2]}


class RoomLightsTest(unittest.TestCase):
    def test_grid_round_trip_preserves_first_id_when_alpha_is_zero(self):
        png = EXPORT.png_bytes(GRID, [2, 1])
        self.assertEqual(EXPORT.decode_grid(png, [2, 1]), GRID)
        self.assertEqual(EXPORT.describe(SHAPE, GRID, VALUES, png)["table"]["emitter_count"], 1)

    def test_float_rows_and_little_endian_round_trip(self):
        rows = EXPORT.read_rows(VALUES, [3, 2])
        self.assertEqual(rows[0], [0.0] * 12)
        self.assertAlmostEqual(rows[1][3], 1.85, places=6)
        self.assertEqual(rows[1][10], -1000)
        self.assertEqual(b"".join(struct.pack("<12f", *row) for row in rows), VALUES)
        with self.assertRaisesRegex(ValueError, "sentinel"):
            EXPORT.read_rows(bytes((1,)) + VALUES[1:], [3, 2])

    def test_grid_rejects_out_of_range_ids_and_zero_gaps(self):
        for first_cell in (bytes((2, 0, 0, 0)), bytes((0, 1, 0, 0)), bytes((1, 1, 0, 0))):
            with self.subTest(first_cell=first_cell), self.assertRaisesRegex(ValueError, "Invalid room ID"):
                EXPORT.check_grid(first_cell + GRID[4:], [2, 1], 1)

    def test_archive_verifier_rejects_modified_binary(self):
        with TemporaryDirectory() as root, patch.object(EXPORT, "original_inputs", return_value=(SHAPE, GRID, VALUES)):
            output = Path(root) / "archive"
            EXPORT.run(Path(root), output)
            EXPORT.run(Path(root), output, verify=True)
            (output / "room-values.bin").write_bytes(VALUES[:-1] + b"\x01")
            with self.assertRaisesRegex(ValueError, "Float32 table differs"):
                EXPORT.run(Path(root), output, verify=True)

    def test_archived_original_grid_and_table_match_their_pins(self):
        info = json.loads((ROOMS / "rooms.json").read_bytes())
        png, values = ((ROOMS / name).read_bytes() for name in ("room-grid.png", "room-values.bin"))
        grid = EXPORT.decode_grid(png, [178, 150])
        self.assertEqual(info["table"]["emitter_count"], 40)
        self.assertEqual(info["table"]["size_texels"], [3, 41])
        self.assertEqual(sha256(values).hexdigest(), "d83bdbfadcb5ea250ef9d9d65fb2325d5965e868383e30a4631a1c287247a544")
        self.assertEqual(sha256(grid).hexdigest(), "2b7a678548899bd5bf4299770a3ca9dd506fdaf5c56cc728acbe88e477cd86ce")
        self.assertEqual(sha256(png).hexdigest(), info["grid"]["png_sha256"])
        self.assertEqual(info["rows"], EXPORT.read_rows(values, [3, 41]))
        self.assertEqual(values, b"".join(struct.pack("<12f", *row) for row in info["rows"]))
        EXPORT.check_grid(grid, [178, 150], 40)
        self.assertTrue(any(r != 0 and a == 0 for r, _, _, a in struct.iter_unpack("4B", grid)))


if __name__ == "__main__":
    unittest.main()
