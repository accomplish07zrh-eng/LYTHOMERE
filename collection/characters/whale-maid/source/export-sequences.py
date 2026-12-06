"""Bake the painted rig to transparent animation frames, sheets and portable clips."""

import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from proof import ORIGIN, paint, rig, runtime


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "tools" / "character-motion"))
from motion import parser_for_tools
from motion_io import load_source, write_json, write_source
from sprites import prepare

VIEWS = tuple(rig["views"])
COUNTS = {"idle": 32, "walk": 12, "run": 12}
SCALE = .5
MOTIONS = json.loads((runtime / rig["motions"]).read_text(encoding="utf-8"))


def sample(action, view):
    data = json.loads(subprocess.check_output(
        ["node", str(HERE / "sample-loop.mjs"), view, action, str(COUNTS[action])],
        encoding="utf-8"))
    first = data["frames"][0]
    closure = data["closure"]
    drift = np.hypot(np.subtract(first["x"], closure["x"]), np.subtract(first["y"], closure["y"]))
    angle = np.subtract(first["r"], closure["r"])
    if drift.max() > .01 or np.abs(np.arctan2(np.sin(angle), np.cos(angle))).max() > 1e-4:
        raise ValueError(f"Loop does not close in pose space: {action}/{view}")
    return data


def timed_frames(frames, cycle):
    length_us = Fraction(str(cycle)) * 1_000_000
    times = [round(i * length_us / len(frames)) for i in range(len(frames) + 1)]
    return ((frame, start, end-start) for frame, start, end in zip(frames, times, times[1:]))


def export(out, action, view):
    name = rig["sourceViews"][view]
    clip = out / action / name
    if clip.exists():
        raise FileExistsError(clip)
    data = sample(action, view)
    frames = [paint(view, pose, scale=SCALE) for pose in data["frames"]]
    width, height = frames[0].size
    pivot = ((np.asarray(rig["anchor"]) + ORIGIN) * SCALE).tolist()
    for frame in frames:
        box = frame.getchannel("A").getbbox()
        if not box or box[0] <= 0 or box[1] <= 0 or box[2] >= width or box[3] >= height:
            raise ValueError(f"Empty or clipped frame: {action}/{name}: {box}")
    clip.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".bake-", dir=clip.parent) as directory:
        staging = Path(directory)
        source = write_source(timed_frames(frames, data["period"]), staging / "source")
        package = staging / "clip"
        args = parser_for_tools().parse_args([
            "prepare", str(source), str(package), "--name", action, "--direction", name,
            "--loop", "--size", str(width), str(height),
            "--pivot", *map(str, pivot), "--anchor", *map(str, pivot), "--review",
        ])
        manifest = json.loads(prepare(load_source(source), args).read_text(encoding="utf-8"))
        (package / "review").rename(package / "frames")
        durations = [frame["durationMs"] for frame in manifest["frames"]]
        count = len(frames)
        write_json(package / "locomotion.json", {
            "sourceRig": rig["format"], "view": view, "direction": name, "angleDegrees": rig["views"][view]["angle"],
            "action": action, "speedMetresPerSecond": data["speed"], "strideMetres": data["stride"],
            "cycleSeconds": data["period"], "frameCount": count,
            "sourcePixelsPerMetre": rig["pixelsPerMetre"] * SCALE,
            "footPhaseOffsets": {leg["ankle"].split(".")[-1]: leg["phase"] for leg in MOTIONS["legs"]},
            "projectionDegrees": rig["projectionDegrees"], "stanceFraction": data["stance"],
            "framePhases": [round(phase % 1, 9) % 1 for phase in data["phases"]],
            "rootMotion": "in-place",
        })
        columns = min(8, count)
        rows = math.ceil(count / columns)
        sheet = Image.new("RGBA", (columns*width, rows*height))
        for i, frame in enumerate(frames):
            sheet.paste(frame, (i % columns * width, i // columns * height))
        sheet.save(package / "sheet.png")
        write_json(package / "sheet.json", {
            "columns": columns, "rows": rows, "frameWidth": width, "frameHeight": height,
            "frameCount": count, "pivot": pivot, "file": "sheet.png", "frameDurationMs": manifest["durationMs"] / count,
            "frameDurationsMs": durations, "loop": True, "order": "row-major",
        })
        if not (package / "preview.webp").is_file():
            raise ValueError(f"Missing animated preview: {action}/{name}")
        package.rename(clip)
    print(f"Exported {action}/{name}: {len(frames)} frames", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--action", choices=COUNTS)
    parser.add_argument("--view", choices=VIEWS)
    args = parser.parse_args()
    for action in ([args.action] if args.action else COUNTS):
        for view in ([args.view] if args.view else VIEWS):
            export(args.output.resolve(), action, view)


if __name__ == "__main__":
    main()
