import copy
from fractions import Fraction
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image, ImageDraw

from motion import parser_for_tools
from motion_io import extract, load_source, read_json, write_json
from sprites import Matte, bleed_rgb, prepare, validate
from tracking import guides, track


HERE = Path(__file__).resolve().parent
WORK = HERE / ".work"


class MotionTests(unittest.TestCase):
    def setUp(self):
        WORK.mkdir(exist_ok=True)
        directory = tempfile.TemporaryDirectory(prefix="test-", dir=WORK)
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def sequence(self, pairs):
        folder = self.root / "input"
        folder.mkdir()
        for index, (position, size) in enumerate(pairs):
            x, y = position
            w, h = size
            image = Image.new("RGBA", (64, 64))
            ImageDraw.Draw(image).rectangle((x, y, x + w - 1, y + h - 1), fill=(20, 99, 170, 255))
            image.save(folder / f"drawing{index + 1}.png")
        return load_source(extract(folder, self.root / "source", fps=Fraction(12)))

    def pack(self, source, folder, options=()):
        out = self.root / folder
        argv = ["prepare", str(source.path), str(out), "--name", "test", "--direction", "front",
                "--size", "64", "64", "--pivot", "28", "45", "--padding", "3", "--max-atlas", "32"]
        args = parser_for_tools().parse_args(argv + list(options))
        return prepare(source, args)

    def test_vfr_preserves_presentation_and_alpha(self):
        import av
        path = self.root / "input.mkv"
        with av.open(str(path), "w") as movie:
            stream = movie.add_stream("ffv1", rate=25)
            stream.width = stream.height = 32
            stream.pix_fmt = "bgra"
            stream.time_base = stream.codec_context.time_base = Fraction(1, 1000)
            for timestamp in (0, 49, 123):
                image = np.zeros((32, 32, 4), dtype=np.uint8)
                image[8:16, 8:16] = [75, 29, 125, 137]
                frame = av.VideoFrame.from_ndarray(image, format="rgba")
                frame.pts, frame.time_base = timestamp, Fraction(1, 1000)
                for packet in stream.encode(frame):
                    movie.mux(packet)
            for packet in stream.encode():
                movie.mux(packet)
        source = load_source(extract(path, self.root / "out"))
        self.assertEqual(source.times, [0, 49000, 123000])
        self.assertEqual(source.durations[:2], [49000, 74000])
        self.assertEqual(source.image(0).getpixel((8, 8)), (75, 29, 125, 137))

    def test_register_loop_events_and_determinism(self):
        source = self.sequence([((8, 11), (19, 18)), ((14, 12), (19, 18)), ((8, 11), (19, 18))])
        annotations = self.root / "anchors.json"
        tracks = self.root / "tracks.json"
        events = self.root / "events.json"
        write_json(annotations, {"version": 1, "points": {"ground": {"keys": {"0": [17, 29], "1": [23, 30], "2": [17, 29]}}}})
        write_json(events, [{"frame": 1, "name": "foot.contact"}])
        track(source, annotations, tracks)
        options = ("--tracks", str(tracks), "--events", str(events), "--loop", "--review")
        clip = self.pack(source, "clip", options)
        duplicate = self.pack(source, "duplicate", options)
        original = validate(clip)
        self.assertEqual(len({tuple(frame["rect"]) for frame in original["frames"]}), 1)
        self.assertEqual(original["events"][0]["timeMs"], 83.333)
        self.assertEqual(read_json(clip.parent / "quality.json")["loopSeamDelta"], 0)
        for name in ("clip.json", "atlas-00.png", "quality.json", "preview.webp"):
            self.assertEqual((clip.parent / name).read_bytes(), (duplicate.parent / name).read_bytes(), name)
        with Image.open(clip.parent / "atlas-00.png") as atlas:
            self.assertEqual(atlas.getpixel((0, 0)), (20, 99, 170, 0))

    def test_pack_pages_and_reject_visible_gutter(self):
        source = self.sequence([((5, 10), (20, 20)), ((5, 10), (21, 20)), ((5, 10), (20, 22))])
        clip = self.pack(source, "clip", ("--anchor", "25", "35"))
        data = validate(clip)
        self.assertEqual(len(data["atlases"]), 3)
        bad = copy.deepcopy(data)
        bad["events"] = [{"frame": 1, "timeMs": 0, "name": "wrong"}]
        write_json(clip.parent / "bad.json", bad)
        with self.assertRaisesRegex(ValueError, "outside clip timing"):
            validate(clip.parent / "bad.json")
        atlas = clip.parent / data["atlases"][1]["file"]
        with Image.open(atlas) as image:
            pixels = image.copy()
        pixels.putpixel((0, 0), (0, 0, 0, 255))
        pixels.save(atlas)
        with self.assertRaisesRegex(ValueError, "gutter"):
            validate(clip)

    def test_key_does_not_premultiply_the_export(self):
        tile = Image.new("RGBA", (3, 3), (30, 80, 150, 255))
        tile.putpixel((1, 1), (30, 80, 150, 128))
        padded = bleed_rgb(tile, 2)
        self.assertEqual(padded.getpixel((3, 3)), (30, 80, 150, 128))
        self.assertEqual(padded.getpixel((0, 0)), (30, 80, 150, 0))
        plate = Image.new("RGBA", (8, 8), (245, 247, 255, 255))
        plate.putpixel((3, 3), (24, 140, 60, 255))
        keyed = Matte(plate.size, key=(245, 247, 255)).apply(plate, "frame.png")
        self.assertEqual(keyed.getpixel((3, 3)), (24, 140, 60, 255))
        self.assertEqual(keyed.getpixel((0, 0))[3], 0)

    def test_guides_contain_local_rotations_and_stop_stale_sources(self):
        source = self.sequence([((8, 11), (19, 18)), ((10, 12), (19, 18))])
        annotations = self.root / "anchors.json"
        tracks = self.root / "tracks.json"
        write_json(annotations, {"version": 1, "points": {"ground": {"keys": {"0": [12, 32], "1": [12, 32]}},
            "elbow": {"keys": {"0": [20, 32], "1": [12, 24]}}, "hand": {"keys": {"0": [28, 32], "1": [20, 24]}}},
            "bones": {"upper": {"ends": ["ground", "elbow"]}, "lower": {"ends": ["elbow", "hand"], "parent": "upper"}}})
        track(source, annotations, tracks)
        exported = read_json(guides(source, tracks, self.root / "guides", root="ground", overlay=True))["frames"]
        self.assertEqual(exported[1]["boneDeltaDeg"], {"upper": -90, "lower": 90})
        self.assertEqual(exported[0]["pointsBySourceHeight"]["ground"], [0.0, 0.0])
        Image.new("RGBA", (64, 64), "red").save(source.files[0])
        with self.assertRaisesRegex(ValueError, "Source frame has changed"):
            load_source(source.path)


if __name__ == "__main__":
    unittest.main()
