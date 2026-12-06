"""Bake existing whale-maid gesture curves through the catalogue's weighted mesh renderer."""

from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import cv2

from atlas import registered_tile
from clips import write_clip
from motion_io import read_json, require
from sources import DIRECTIONS, sha_file


WHALE = Path(__file__).resolve().parents[2] / "collection" / "characters" / "whale-maid"
SOURCE_PROOF = WHALE / "source"
SOURCE_SCALE = 0.5
FPS = 24


@dataclass(frozen=True)
class Gesture:
    action: str
    direction: str
    view: str
    duration: float
    character: str = "whale-maid"

    @property
    def label(self):
        return f"{self.character}/{self.action}/{self.direction}"


def gesture_inputs(covered, *, include_wave):
    rig = read_json(WHALE / "runtime/rig.json")
    motion = read_json(WHALE / "runtime" / rig["motions"])
    views = {direction: view for view, direction in rig["sourceViews"].items()}
    rendered = {job.action for job in covered if job.character == "whale-maid"}
    if not include_wave:
        rendered.add("wave")
    jobs = [Gesture(action, direction, views[direction], clip["duration"])
            for action, clip in motion["clips"].items() if clip.get("tracks") and action not in rendered
            for direction in DIRECTIONS]
    files = ("asset.json", "pose.js", "runtime/rig.json", "runtime/" + rig["motions"], "runtime/" + rig["mesh"],
             "runtime/" + rig["texture"], "source/proof.py", "source/sample-motion.mjs")
    return jobs, {name: sha_file(WHALE / name) for name in files}


def pose_timing(duration):
    length = Fraction(str(duration))
    count = max(1, round(length * FPS))
    boundaries = [Fraction(0), *(length * Fraction(2 * i + 1, 2 * count) for i in range(count)), length]
    microseconds = [round(t * 1_000_000) for t in boundaries]
    return count, [round((end - start) / 1000, 3) for start, end in zip(microseconds, microseconds[1:])]


def bake_gesture(job, output, divisor, limit):
    sys.path.insert(0, str(SOURCE_PROOF))
    import proof

    cv2.setNumThreads(1)
    rig = proof.rig
    count, times = pose_timing(job.duration)
    require(abs(sum(times) - job.duration * 1000) < 1e-6, "Gesture timeline changed the source duration")
    process = subprocess.run(["node", str(SOURCE_PROOF / "sample-motion.mjs"), job.view, job.action,
                              str(count), str(count / job.duration), "--include-start"],
                             check=True, capture_output=True, encoding="utf-8")
    poses = json.loads(process.stdout)
    require(len(poses) == len(times) and poses[0]["mix"] == poses[-1]["mix"] == 0,
            "Gesture endpoint or timeline disagrees with the source pose")
    canvas = tuple(round(n * SOURCE_SCALE) for n in proof.CANVAS)
    pivot = ((rig["anchor"] + proof.ORIGIN) * SOURCE_SCALE / divisor).tolist()
    frames, keys, tiles = [], [], {}
    margin = min(canvas)
    for pose, duration in zip(poses, times, strict=True):
        image = proof.paint(job.view, pose, scale=SOURCE_SCALE)
        box = image.getchannel("A").getbbox()
        require(bool(box) and image.size == canvas, f"Empty or unregistered frame in {job.label}")
        margin = min(margin, box[0], box[1], canvas[0] - box[2], canvas[1] - box[3])
        require(margin > 0, f"Source rendering touched the canvas edge in {job.label}")
        tile, offset = registered_tile(image.crop(box), box[:2], canvas, divisor)
        key = (tile.size, sha256(tile.tobytes()).digest())
        tiles.setdefault(key, tile)
        keys.append(key)
        frames.append({"offset": offset, "duration_ms": duration})
    require(len(tiles) > 1, f"Source curves did not produce motion in {job.label}")
    manifest = {"character_id": job.character, "action": job.action, "direction": job.direction,
                "canvas": [(n + divisor - 1) // divisor for n in canvas], "pivot": pivot,
                "pixels_per_metre": rig["pixelsPerMetre"] * SOURCE_SCALE / divisor,
                "projection_degrees": rig["projectionDegrees"], "yaw_degrees": rig["views"][job.view]["angle"],
                "stride_metres": 0, "speed_metres_per_second": 0, "in_place": True,
                "loop": False, "duration_ms": round(job.duration * 1000, 3), "events": []}
    result = write_clip(output / "clips" / job.label, manifest, frames, keys, tiles, limit)
    result.update(source_png_frames_compared=0, source_atlas_bytes=0, minimum_source_canvas_margin_px=margin)
    return result, {"kind": "catalogue-gesture-curves", "view": job.view, "art_review": "pending"}
