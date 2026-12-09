"""Bake the fishing performance from a registered R3 master and matching game checkout."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import sleep

import cv2
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / "character-motion")]
from atlas import registered_tile
from clips import write_clip
from sources import ANGLES, DIRECTIONS
from motion_io import write_json
from painting import PaintedView
from performance import ACTIONS, STYLES, Style, sample


def portable(folder, frames, holds, art, manifest):
    folder.mkdir(parents=True, exist_ok=False)
    pngs = folder / "frames"
    pngs.mkdir()
    for i, frame in enumerate(frames):
        frame.save(pngs / f"{i:03d}.png", compress_level=2)
    # Crop the *same* union from every pose in the grid and preview. This keeps
    # registration and significant negative space without a square of empty sky.
    boxes = [im.getchannel("A").getbbox() for im in frames]
    left, top = (min(b[i] for b in boxes) - 2 for i in (0, 1))
    right, bottom = (max(b[i] for b in boxes) + 2 for i in (2, 3))
    box = (left, top, right, bottom)
    cells = [im.crop(box) for im in frames]
    w, h = cells[0].size
    cols = 4
    sheet = Image.new("RGBA", (cols * w, ceil(len(cells) / cols) * h))
    for i, cell in enumerate(cells):
        sheet.paste(cell, (i % cols * w, i // cols * h))
    sheet.save(folder / "sheet.png", compress_level=2)
    # APNG straight RGBA, source blend, cleared canvas. Each preview frame is a
    # lossless copy of a delivered tile and never blends the previous silhouette.
    cells[0].save(
        folder / "preview.png",
        save_all=True,
        append_images=cells[1:],
        duration=holds,
        loop=0 if manifest["loop"] else 1,
        disposal=0,
        blend=0,
        compress_level=2,
    )
    write_json(
        folder / "sequence.json",
        dict(
            format="lythomere.fishing-sequence/1",
            **{
                k: manifest[k]
                for k in (
                    "character_id",
                    "action",
                    "direction",
                    "loop",
                    "duration_ms",
                    "yaw_degrees",
                    "projection_degrees",
                    "events",
                )
            },
            canvas=list(art.canvas),
            pivot=art.pivot.tolist(),
            pixels_per_metre=art.ppm,
            frames=[
                {"file": f"frames/{i:03d}.png", "duration_ms": ms}
                for i, ms in enumerate(holds)
            ],
            sheet={
                "file": "sheet.png",
                "columns": cols,
                "rows": ceil(len(cells) / cols),
                "cell_size": [w, h],
                "offset": [left, top],
            },
            preview="preview.png",
        ),
    )


def publish_directory(source, target):
    # Windows' image indexer can briefly retain a freshly encoded sheet.
    for attempt in range(8):
        try:
            source.rename(target)
            return
        except PermissionError:
            if attempt == 7 or target.exists():
                raise
            sleep(0.08 * 2**attempt)


def render_view(args):
    master, godot, out, actor, view, *selection = args
    cv2.setNumThreads(1)
    joints = json.loads((HERE / "anchors" / f"{actor}.json").read_bytes())[view]
    art = PaintedView(master, godot, actor, view, joints)
    style = STYLES.get(actor, Style())
    result = []
    definitions = dict(ACTIONS)
    group = selection[0] if selection else "fishing"
    if group in ("farm", "both"):
        import fieldwork

        if group == "farm":
            definitions.clear()
        definitions.update(fieldwork.ACTIONS)
    selected_actions = selection[1] if len(selection) > 1 else None
    for action, (count, _) in definitions.items():
        if selected_actions and action not in selected_actions:
            continue
        art.work_action = action
        dest = out / "runtime" / "clips" / actor / action / view
        port = out / "sequences" / actor / action / view
        if (dest / "clip.json").is_file() and (port / "sequence.json").is_file():
            continue
        if dest.exists() or port.exists():
            raise ValueError(f"Conflicting incomplete output: {actor}/{action}/{view}")
        frames = []
        holds = []
        tips = []
        tiles = {}
        keys = []
        records = []
        for i in range(count):
            if action in ACTIONS:
                pose, breath, ms = sample(action, i, style)
                if actor == "mistral" and view == "back":
                    # The basket sits under the palm. Rest the wrist outside its rim.
                    pose = pose.copy()
                    pose[2] += .045
                    pose[3] += .029
                blink = (
                    {13: 0.25, 14: 1.0, 15: 0.28}.get(i, 0)
                    if action == "fishing-wait"
                    else 0
                )
                im, tip = art.pose(pose, breath, blink)
                tips.append(tip)
            else:
                im, ms = fieldwork.sample_frame(art, action, i, style)
            box = im.getchannel("A").getbbox()
            tile, offset = registered_tile(im.crop(box), box[:2], art.canvas, 2)
            key = (tile.size, sha256(tile.tobytes()).digest())
            tiles[key] = tile
            keys.append(key)
            records.append({"offset": offset, "duration_ms": ms})
            frames.append(im)
            holds.append(ms)
        if len(tiles) != len(frames):
            raise ValueError(f"Duplicate pose: {actor}/{action}/{view}")
        if action in ACTIONS:
            moves = {
                "fishing-cast": [(5, "backswing"), (9, "line-release")],
                "fishing-wait": [],
                "fishing-reel": [(4, "line-tight"), (8, "lift")],
            }[action]
            events = [
                {"name": label, "frame": i, "time_ms": sum(holds[:i])}
                for i, label in moves
            ]
            events.append(
                {
                    "name": "rod-tip-track",
                    "frame": 0,
                    "time_ms": 0,
                    "billboard_metres": tips,
                }
            )
        else:
            events = fieldwork.events(action, holds)
        manifest = dict(
            character_id=actor,
            action=action,
            direction=view,
            canvas=[n // 2 for n in art.canvas],
            pivot=(art.pivot / 2).tolist(),
            pixels_per_metre=art.ppm / 2,
            projection_degrees=art.elevation,
            yaw_degrees=ANGLES[view],
            stride_metres=0.0,
            speed_metres_per_second=0.0,
            in_place=True,
            loop=action == "fishing-wait",
            duration_ms=sum(holds),
            events=events,
        )
        # Stage each finished pose sequence before making it visible to downstream consumers.
        with TemporaryDirectory(dir=out) as temp:
            path = Path(temp)
            stats = write_clip(path / "runtime", manifest, records, keys, tiles, 1024)
            portable(path / "sequence", frames, holds, art, manifest)
            dest.parent.mkdir(parents=True, exist_ok=True)
            port.parent.mkdir(parents=True, exist_ok=True)
            publish_directory(path / "sequence", port)
            publish_directory(path / "runtime", dest)
        result.append((action, stats["frames"]))
    return actor, view, result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--masters", required=True, type=Path)
    ap.add_argument("--godot", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--group", choices=("fishing", "farm", "both"), default="both")
    ap.add_argument("--actors", nargs="+")
    ap.add_argument("--views", nargs="+", choices=DIRECTIONS, default=list(DIRECTIONS))
    ap.add_argument("--actions", nargs="+", help="Bake only these actions from the selected group")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    if args.actions:
        import fieldwork
        available = {**ACTIONS, **fieldwork.ACTIONS} if args.group == "both" else ACTIONS if args.group == "fishing" else fieldwork.ACTIONS
        if set(args.actions) - available.keys():
            ap.error("--actions must belong to the selected --group")
    actors = args.actors or sorted(p.stem for p in (HERE / "anchors").glob("*.json"))
    args.out.mkdir(parents=True, exist_ok=True)
    jobs = [
        (args.masters, args.godot, args.out, a, v, args.group, args.actions)
        for a in actors
        for v in args.views
    ]
    if args.workers == 1:
        for job in jobs:
            print(*render_view(job), flush=True)
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            for f in as_completed([pool.submit(render_view, job) for job in jobs]):
                print(*f.result(), flush=True)


if __name__ == "__main__":
    main()
