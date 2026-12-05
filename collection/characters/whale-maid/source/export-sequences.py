"""Bake the current painted rig to portable, transparent motion clips."""
import argparse
import json
import math
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
import tempfile

from PIL import Image, ImageDraw
from proof import paint, rig

HERE = Path(__file__).resolve().parent
MOTION = HERE.parents[3] / "tools" / "character-motion" / "motion.py"
VIEWS = dict(front="front", fr="front-right", pr="right", br="back-right",
             back="back", bl="back-left", side="left", fl="front-left")
COUNTS = {"idle": 32, "walk": 12, "run": 12}
SCALE = 0.5

def run(*args):
    subprocess.run([str(x) for x in args], check=True)

def export(out, action, view):
    name = VIEWS[view]
    clip = out / action / name
    if clip.exists():
        raise FileExistsError(clip)
    data = json.loads(subprocess.check_output(
        ["node", str(HERE / "sample-loop.mjs"), view, action, str(COUNTS[action])],
        text=True))
    poses = data["frames"]
    frames = [paint(view, pose, scale=SCALE) for pose in poses]
    size = frames[0].size
    # proof.paint uses (source + [40,-60]) * scale, same transform for every frame.
    pivot = [(rig["anchor"][0]+40)*SCALE, (rig["anchor"][1]-60)*SCALE]
    for frame in frames:
        box = frame.getchannel("A").getbbox()
        if not box or box[0] <= 0 or box[1] <= 0 or box[2] >= size[0] or box[3] >= size[1]:
            raise ValueError(f"Empty or clipped frame: {action}/{name}: {box}")
    fps = Fraction(len(poses) / data["period"]).limit_denominator(100000)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        raw = tmp / "frames"
        raw.mkdir()
        for i, frame in enumerate(frames):
            frame.save(raw / f"{i:04d}.png")
        run(sys.executable, MOTION, "extract", raw, tmp / "source", "--fps", str(fps))
        run(sys.executable, MOTION, "prepare", tmp / "source/source.json", clip,
            "--name", action, "--direction", name, "--loop", "--size", *size,
            "--pivot", *pivot, "--anchor", *pivot, "--review")
        run(sys.executable, MOTION, "validate", clip / "clip.json")
    (clip / "locomotion.json").write_text(json.dumps({
        "sourceRig": rig["format"], "view": view, "action": action,
        "speedMetresPerSecond": data["speed"], "strideMetres": data["stride"],
        "cycleSeconds": data["period"], "frameCount": len(poses),
        "sourcePixelsPerMetre": rig["pixelsPerMetre"] * SCALE,
        "rootMotion": "in-place"
    }, indent=2) + "\n", encoding="utf-8")
    # A regular untrimmed sheet supplements packed atlases for manual slicing.
    cols = min(8, len(frames))
    rows = math.ceil(len(frames)/cols)
    sheet = Image.new("RGBA", (cols*size[0], rows*size[1]))
    for i, frame in enumerate(frames):
        sheet.paste(frame, ((i%cols)*size[0], (i//cols)*size[1]))
    sheet.save(clip / "sheet.png")
    (clip / "sheet.json").write_text(json.dumps({
        "columns": cols, "rows": rows, "frameWidth": size[0],
        "frameHeight": size[1], "frameCount": len(frames), "pivot": pivot,
        "frameDurationMs": data["period"]*1000/len(frames), "loop": True,
        "order": "row-major"
    }, indent=2)+"\n", encoding="utf-8")
    print(f"Exported {action}/{name}: {len(frames)} frames", flush=True)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--action", choices=COUNTS)
    p.add_argument("--view", choices=VIEWS)
    args = p.parse_args()
    for action in ([args.action] if args.action else COUNTS):
        for view in ([args.view] if args.view else VIEWS):
            export(args.output.resolve(), action, view)

if __name__ == "__main__":
    main()
