"""Run with python -B -m unittest discover -s tools/godot-residents/fishing.

Set AURETH_FISHING_GODOT to the town's godot checkout if it is not under the
adjacent aureth-fishing-art worktree. All fixture output goes to temporary paths.
"""

import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image

import install


FIXTURE_ACTORS = ("claude", "wenxin-wheelchair")


def write_clip(root, cid, action, direction, *, color=180, two_pages=False, hold=40):
    path = root / "clips" / cid / action / direction / "clip.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    pages = []
    for page in range(2 if two_pages else 1):
        filename = f"atlas-{page:02d}.webp"
        im = Image.new("RGBA", (16, 16))
        im.paste((color, 65 + page * 90, 40, 255), (2, 2, 14, 14))
        raw = io.BytesIO()
        im.save(raw, "WEBP", lossless=True, exact=True)
        data = raw.getvalue()
        (path.parent / filename).write_bytes(data)
        pages.append({"file": filename, "size": [16, 16], "bytes": len(data), "sha256": install.digest(data)})
    clip = {
        "format": install.CLIP_FORMAT, "version": 1, "character_id": cid, "action": action, "direction": direction,
        "canvas": [20, 20], "pivot": [10.5, 17.5], "pixels_per_metre": 152.0, "projection_degrees": 33.18,
        "yaw_degrees": 0.0, "in_place": True, "loop": action in ("idle", "fishing-wait"),
        "stride_metres": 0.0, "speed_metres_per_second": 0.0, "gutter_px": 2, "duration_ms": hold * len(pages),
        "atlases": pages,
        "frames": [{"page": n, "rect": [2, 2, 12, 12], "offset": [3, 4], "duration_ms": hold} for n in range(len(pages))],
        "events": [{"name": "rod-tip-track", "frame": 0, "time_ms": 0, "billboard_metres": [[0.0, 0.5]] * len(pages)}],
    }
    path.write_bytes(install.json_bytes(clip, pretty=True, newline=True))
    return path


def snapshot(root):
    return {p.relative_to(root): (install.digest(p.read_bytes()), p.stat().st_mtime_ns)
            for p in root.rglob("*") if p.is_file()}


class RosterTests(unittest.TestCase):
    def test_actor_interface_follows_registration_order(self):
        register = Path(__file__).resolve().parents[3] / "collection/characters/first-residents-r3/register.json"
        records = json.loads(register.read_bytes())["characters"]
        self.assertEqual(install.ACTORS, tuple(record["id"] for record in records))


class InstallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sibling = Path(__file__).resolve().parents[4] / "aureth-fishing-art" / "godot"
        cls.compiler = Path(os.environ.get("AURETH_FISHING_GODOT", sibling)) / "tools" / "compile_resident_web_pack.py"
        if not cls.compiler.is_file():
            raise unittest.SkipTest(f"Set AURETH_FISHING_GODOT to the town Godot checkout; missing {cls.compiler}")
        temp = TemporaryDirectory(prefix="resident-fishing-fixture-base-")
        cls.addClassCleanup(temp.cleanup)
        cls.baseline = Path(temp.name)
        master, web = cls.baseline / "resident-runtime", cls.baseline / "resident-runtime-web"
        paths = {}
        for cid in (*FIXTURE_ACTORS, "wenxin"):
            clip = write_clip(master, cid, "idle", "front", color=220)
            paths[cid] = {"clips": {"idle": {"front": clip.relative_to(master).as_posix()}}}
        paths["wenxin"]["variants"] = {"wheelchair": "wenxin-wheelchair"}
        paths["wenxin-wheelchair"]["variant_of"] = "wenxin"
        (master / "index.json").write_bytes(install.json_bytes({
            "format": install.RUNTIME_FORMAT, "version": 1, "characters": paths,
        }, pretty=True, newline=True))
        (master / "assembly.json").write_bytes(install.json_bytes({"source_index_sha256": ["fixture"]}))
        (master / "bindings.json").write_text('{"useLocalCast":true}', encoding="utf-8")
        command = [sys.executable, "-B", str(cls.compiler), "--src", str(master), "--out", str(web),
                   "--target-ppm", "76", "--quality", "74", "--alpha-quality", "90", "--workers", "1"]
        subprocess.run(command, check=True, capture_output=True)
        for root in (master, web):
            (root / ".gdignore").touch()
        tools = cls.baseline / "tools"
        tools.mkdir()
        shutil.copyfile(cls.compiler, tools / cls.compiler.name)

    def setUp(self):
        temp = TemporaryDirectory(prefix="resident-fishing-fixture-")
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.godot = root / "godot"
        self.source = root / "runtime"
        shutil.copytree(self.baseline, self.godot)
        self.master = self.godot / "resident-runtime"
        self.web = self.godot / "resident-runtime-web"
        for actor in FIXTURE_ACTORS:
            for action in install.FISHING_ACTIONS:
                for direction in install.DIRECTIONS:
                    write_clip(self.source, actor, action, direction, two_pages=direction == "front")

    def cli(self, *flags, actors=FIXTURE_ACTORS, ok=True):
        command = [sys.executable, "-B", str(Path(install.__file__)), "--src", str(self.source),
                   "--godot", str(self.godot), "--workers", "2"]
        for actor in actors:
            command.extend(("--actor", actor))
        result = subprocess.run(command + list(flags), text=True, encoding="utf-8", capture_output=True)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def read(self, pack, name):
        return json.loads((pack / name).read_bytes())

    def test_increment_keeps_previous_assets_and_is_idempotent(self):
        before = snapshot(self.godot)
        old_web = self.read(self.web, "index.json")
        old_bundles = {cid: self.read(self.web, data["bundle"]) for cid, data in old_web["characters"].items()}
        old_stats = self.read(self.web, "compression_report.json")
        self.assertIn("48/48", self.cli())
        new_web = self.read(self.web, "index.json")
        new_master = self.read(self.master, "index.json")
        self.assertEqual(new_web["characters"]["wenxin"], old_web["characters"]["wenxin"])
        self.assertEqual(new_web["characters"]["wenxin-wheelchair"]["variant_of"], "wenxin")
        for cid in FIXTURE_ACTORS:
            entry = new_web["characters"][cid]
            bundle = self.read(self.web, entry["bundle"])
            self.assertEqual(bundle["clips"]["idle"], old_bundles[cid]["clips"]["idle"])
            for action in install.FISHING_ACTIONS:
                self.assertCountEqual(bundle["clips"][action], install.DIRECTIONS)
                relative = new_master["characters"][cid]["clips"][action]["front"]
                raw = self.read(self.source, relative)
                low = bundle["clips"][action]["front"]
                self.assertEqual((low["pixels_per_metre"], low["hd_meta"]["pixels_per_metre"]), (76, 152))
                self.assertEqual(low["events"], raw["events"])
                self.assertEqual([f["duration_ms"] for f in low["frames"]], [40, 40])
                self.assertEqual((self.source / relative).read_bytes(), (self.master / relative).read_bytes())
                for atlas, hd in zip(raw["atlases"], low["hd_meta"]["atlases"], strict=True):
                    self.assertEqual(hd["file"], install.HD_PREFIX + str(Path(relative).parent / atlas["file"]).replace("\\", "/"))
        assembly = self.read(self.master, "assembly.json")
        report = self.read(self.web, "compression_report.json")
        self.assertEqual(assembly["source_index_sha256"], ["fixture"])
        self.assertEqual((report["total_clips"], report["total_frames"], assembly["atlas_pages"]), (51, 57, 57))
        self.assertEqual(report["elapsed_sec"], old_stats["elapsed_sec"])
        self.assertEqual(report["per_character"]["claude"]["avg_psnr_db"], old_stats["per_character"]["claude"]["avg_psnr_db"])
        after = snapshot(self.godot)
        metadata = {Path(pack) / name for pack, name in (
            ("resident-runtime", "index.json"), ("resident-runtime-web", "index.json"),
            ("resident-runtime", "assembly.json"), ("resident-runtime-web", "compression_report.json"),
        )}
        self.assertEqual({k: after[k] for k in before.keys() - metadata}, {k: before[k] for k in before.keys() - metadata})
        self.assertIn("Verified 48 selected clips", self.cli("--check"))
        self.assertIn("0/48", self.cli())
        self.assertEqual(after, snapshot(self.godot))

    def test_exact_keys_do_not_require_or_install_adjacent_directions(self):
        keys = ['claude/fishing-cast/front', 'wenxin-wheelchair/fishing-reel/left']
        (self.source / 'clips/claude/fishing-cast/back/clip.json').unlink()
        flags = ['--clip', keys[0], '--clip', keys[1]]
        self.assertIn('2/2', self.cli(*flags, actors=()))
        index = self.read(self.master, 'index.json')['characters']
        self.assertEqual(set(index['claude']['clips']['fishing-cast']), {'front'})
        self.assertEqual(set(index['wenxin-wheelchair']['clips']['fishing-reel']), {'left'})
        self.assertNotIn('fishing-cast', index['wenxin-wheelchair']['clips'])
        self.assertIn('Verified 2 selected', self.cli(*flags, '--check', actors=()))
        self.assertIn('0/2', self.cli(*flags, actors=()))
        self.assertIn('registered actor/action/direction', self.cli('--clip', '../bad/front', actors=(), ok=False))
        self.assertIn('separately', self.cli('--actor', 'claude', *flags, actors=(), ok=False))

    def test_single_rebake_changes_only_its_entry_and_retains_the_previous_hd_url(self):
        self.cli(actors=("claude",))
        path = "clips/claude/fishing-cast/front/clip.json"
        previous_page = self.master / Path(path).parent / "atlas-00.webp"
        previous_bytes = previous_page.read_bytes()
        previous_web = self.read(self.web, "index.json")["characters"]["claude"]
        before = self.read(self.web, previous_web["bundle"])["clips"]
        write_clip(self.source, "claude", "fishing-cast", "front", color=16, two_pages=True, hold=35)
        self.assertIn("1/24", self.cli(actors=("claude",)))
        after_web = self.read(self.web, "index.json")["characters"]["claude"]
        after = self.read(self.web, after_web["bundle"])["clips"]
        self.assertEqual(before["fishing-wait"], after["fishing-wait"])
        self.assertEqual(before["fishing-cast"]["back"], after["fishing-cast"]["back"])
        self.assertNotEqual(before["fishing-cast"]["front"], after["fishing-cast"]["front"])
        self.assertNotEqual(self.read(self.master, "index.json")["characters"]["claude"]["clips"]["fishing-cast"]["front"], path)
        self.assertEqual(previous_page.read_bytes(), previous_bytes)
        self.assertTrue((self.web / previous_web["bundle"]).is_file())
        self.assertEqual(self.read(self.web, "compression_report.json")["total_frames"], 30)
        self.cli("--check", actors=("claude",))

    def test_install_fishing_then_farming_from_the_same_bake(self):
        for actor in FIXTURE_ACTORS:
            for action in install.FARM_ACTIONS:
                for direction in install.DIRECTIONS:
                    write_clip(self.source, actor, action, direction, color=70)
        self.assertIn("48/48", self.cli("--action", "fishing"))
        first = self.read(self.web, "index.json")["characters"]["claude"]
        fishing = self.read(self.web, first["bundle"])["clips"]
        self.assertFalse(set(install.FARM_ACTIONS) & fishing.keys())
        self.assertIn("16/16", self.cli("--action", "farm-till"))
        self.assertIn("48/64", self.cli("--action", "farm"))
        final = self.read(self.web, "index.json")["characters"]["claude"]
        clips = self.read(self.web, final["bundle"])["clips"]
        self.assertEqual({name: clips[name] for name in fishing}, fishing)
        self.assertEqual(self.read(self.web, "compression_report.json")["total_clips"], 115)
        self.assertIn("Verified 112 selected clips", self.cli("--check"))

    def test_missing_or_damaged_bake_publishes_nothing(self):
        before = snapshot(self.godot)
        path = self.source / "clips/claude/fishing-reel/left/clip.json"
        saved = path.read_bytes()
        path.unlink()
        self.assertIn("missing 1 required clips", self.cli(ok=False))
        path.write_bytes(saved)
        clip = json.loads(saved)
        atlas = clip["atlases"][0]
        image_path = path.parent / atlas["file"]
        original = image_path.read_bytes()
        image_path.write_bytes(b"broken")
        self.assertIn("Atlas bytes or hash differ", self.cli(ok=False))
        image_path.write_bytes(original)
        atlas["size"] = [20, 20]
        path.write_bytes(install.json_bytes(clip))
        self.assertIn("Expected a static WebP of size [20, 20]", self.cli(ok=False))
        self.assertEqual(before, snapshot(self.godot))

    def test_recovers_from_a_locked_index_and_missing_cas_page(self):
        master_before = (self.master / "index.json").read_bytes()
        web_before = (self.web / "index.json").read_bytes()
        write = install.atomic_write

        def fail_web_index(path, raw):
            if path == self.web / "index.json":
                raise PermissionError("fixture locked Web index")
            write(path, raw)

        with patch.object(install, "atomic_write", side_effect=fail_web_index):
            with self.assertRaisesRegex(PermissionError, "fixture locked Web index"):
                install.install(self.source, self.godot, ("claude",), 1, False)
        self.assertEqual((self.master / "index.json").read_bytes(), master_before)
        self.assertEqual((self.web / "index.json").read_bytes(), web_before)
        self.cli(actors=("claude",))
        index = self.read(self.web, "index.json")
        bundle = self.read(self.web, index["characters"]["claude"]["bundle"])
        page = self.web / bundle["clips"]["fishing-wait"]["front"]["atlases"][0]["file"]
        page.unlink()
        self.cli("--check", actors=("claude",), ok=False)
        self.cli(actors=("claude",))
        self.cli("--check", actors=("claude",))


if __name__ == "__main__":
    unittest.main()
