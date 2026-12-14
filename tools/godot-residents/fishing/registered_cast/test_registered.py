"""Synthetic and recipe tests. No town assets, master archive or GPU required."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import sys
import unittest
from unittest.mock import patch

import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bake
import field_props
import fieldwork
from registered_cast import WHEEL
from registered_cast.angles import RICE, WHEAT, tilt_for
from registered_cast.chair_water import posture
from registered_cast.harvest import Produce, active_frames, changed, pixels, Lift
from registered_cast.poses import registration, targets


class RegistrationTest(unittest.TestCase):
    def test_r3_selection(self):
        keys = list(targets(bake.DIRECTIONS))
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(len(keys), 161)
        self.assertEqual(sum(k == "farm-harvest" for _, k, _ in keys), 15)
        self.assertNotIn((WHEEL, "farm-harvest", "right"), keys)
        self.assertIn(("grok", "farm-harvest", "back-left"), keys)
        self.assertIn(("mistral", "fishing-wait", "back"), keys)

    def test_alignment_and_release(self):
        original = fieldwork._pose
        draw = fieldwork._DRAW["farm-water"]
        for actor, expected in [("claude", 1 - 0.48 * 0.22), ("mistral", 1)]:
            art = SimpleNamespace(actor=actor, view="back", depth=-1.0, seated=False)
            with patch.object(
                fieldwork, "_pose", side_effect=lambda *_: ([0, 0, 1, 0, 0], 0, 0, 0)
            ):
                with registration(art):
                    self.assertAlmostEqual(
                        fieldwork._pose(art, "farm-harvest", 8, None)[0][2], expected
                    )
        art = SimpleNamespace(actor="grok", view="back-left")
        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            with registration(art), posture(art):
                raise RuntimeError("interrupted")
        self.assertIs(fieldwork._pose, original)
        self.assertIs(fieldwork._DRAW["farm-water"], draw)
        self.assertIs(fieldwork._water, draw)

    def test_turn_is_limited_to_the_lift(self):
        for name, angles in (("wheat", WHEAT), ("rice", RICE)):
            for (actor, view), degrees in angles.items():
                for i in (0, 4, 5, 6, 13):
                    self.assertEqual(tilt_for(name, actor, view, i), 0)
                self.assertAlmostEqual(
                    np.rad2deg(tilt_for(name, actor, view, 9)), degrees
                )
                self.assertEqual(tilt_for("carrot", actor, view, 9), 0)
        self.assertNotEqual(
            tilt_for("rice", "qwen", "front-left", 9),
            tilt_for("wheat", "qwen", "front-left", 9),
        )

    def test_knot_stays_in_palm(self):
        ink = Image.new("RGBA", (192, 160))
        ImageDraw.Draw(ink).ellipse((61, 107, 73, 119), fill="#d6a14f")
        prop = Produce(np.asarray(ink.convert("RGBa")), (67, 113), 0.66)
        palm = np.array([52.125, 77.75])
        for sign in (-1, 1):
            for angle in (-1.2, 0, 0.69):
                paint = field_props.Paint([palm], 24)
                mapped = prop.draw(paint, palm, angle, 0.93, sign)
                np.testing.assert_allclose(mapped, palm, atol=1e-9, rtol=0)
                p = tuple(
                    np.rint((palm - paint.offset) * field_props._SUPERSAMPLE).astype(
                        int
                    )
                )
                self.assertEqual(paint.image.getpixel(p)[3], 255)

    def test_transparent_bleed_and_erasures(self):
        x = Image.new("RGBA", (4, 4), (198, 90, 210, 0))
        y = Image.new("RGBA", (4, 4))
        mask = SimpleNamespace(eye_mask=np.ones((4, 4), bool))
        self.assertEqual(Lift.eye_overlap(mask, x, y), 0)
        self.assertFalse(changed(x, y).any())
        self.assertEqual(pixels(x), pixels(y))
        x.putpixel((1, 2), (12, 78, 80, 255))
        self.assertEqual(Lift.eye_overlap(mask, x, y), 1)
        self.assertEqual(Image.fromarray(changed(x, y)).getbbox(), (1, 2, 2, 3))
        x.paste(y.crop((1, 2, 2, 3)), (1, 2))
        self.assertEqual(pixels(x), pixels(y))

    def test_atlas_offsets_and_hash(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "clip.json"
            atlas = path.parent / "tile.png"
            Image.new("RGBA", (4, 5), "#b73e30").save(atlas)
            doc = {
                "canvas": [20, 24],
                "atlases": [
                    {
                        "file": atlas.name,
                        "sha256": sha256(atlas.read_bytes()).hexdigest(),
                    }
                ],
                "frames": [{"rect": [1, 1, 2, 3], "offset": [6, 7], "page": 0}],
            }
            self.assertEqual(next(active_frames(path, doc)).getbbox(), (6, 7, 8, 10))
            atlas.write_bytes(b"newer-page")
            with self.assertRaisesRegex(ValueError, "Atlas hash mismatch"):
                next(active_frames(path, doc))


if __name__ == "__main__":
    cv2.setNumThreads(1)
    cv2.ocl.setUseOpenCL(False)
    unittest.main()
