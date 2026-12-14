"""Rebuild the revised R3 motion clips in a private, standalone install.py input tree."""

import argparse
from hashlib import sha256
import os
from pathlib import Path
import sys

if __name__ == "__main__":
    for name in (
        "OPENBLAS_NUM_THREADS",
        "OMP_NUM_THREADS",
        "MKL_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
    ):
        os.environ[name] = "1"
    os.environ["OPENCV_OPENCL_RUNTIME"] = "disabled"
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2
import numpy as np
from PIL import Image

import bake
import fieldwork
import install
from registered_cast import FARM, WHEEL
from registered_cast.chair_water import posture
from registered_cast.harvest import active_frames, changed
from registered_cast.poses import Plates, registration, render, targets, tile


def torso(art, action, i):
    art.work_action = action
    pose, breath, blink, _ = fieldwork._pose(art, action, i, bake.STYLES[art.actor])
    body, grip, _ = art.body_pose(pose, breath, blink)
    full = Image.new("RGBA", art.canvas)
    full.alpha_composite(body, tuple(art.origin))
    return full, grip + art.origin


def keep_implement(before, after, archive, action, i):
    # The R3 archive predates the current hoe and seed FX. Copy the original
    # exposed implement and particles on the master grid before downsampling.
    old, old_palm = torso(before, action, i)
    new, new_palm = torso(after, action, i)
    keep = changed(old, archive)
    if not np.allclose(old_palm, new_palm, atol=1e-6, rtol=0) or keep.mean() >= 0.04:
        raise ValueError(
            f"Archive pose mismatch: {after.actor}/{action}/{after.view}/{i}"
        )
    new.paste(archive, mask=Image.fromarray(keep))
    return new


def rebuild(plates, key, path, sequences, out, reference=None):
    actor, action, direction = key
    clip = install.document(path)
    install.validate_clip(clip, key)
    art = plates.corrected(*key)
    if (
        not np.allclose(art.pivot / 2, clip["pivot"])
        or abs(art.ppm / 2 - clip["pixels_per_metre"]) > 1e-6
        or list(np.array(art.canvas) // 2) != clip["canvas"]
    ):
        raise ValueError(f"Wrong master registration: {key}")
    transfer = action in FARM[:2] and (actor, direction) != (WHEEL, "front-left")
    donor = plates.view(actor, direction) if transfer else None
    records = []
    keys = []
    tiles = {}
    with registration(art), posture(art):
        for i, base in enumerate(active_frames(path, clip)):
            hold = clip["frames"][i]["duration_ms"]
            if transfer:
                png = sequences.joinpath(*key, "frames", f"{i:03d}.png")
                with Image.open(png) as image:
                    hd = image.convert("RGBA")
                if hd.size != art.canvas or (
                    reference and changed(tile(hd, clip["canvas"]), base).any()
                ):
                    raise ValueError(f"Incorrect pre-correction source: {png}")
                full = keep_implement(donor, art, hd, action, i)
            else:
                full, ms, tip = render(art, action, i)
                if ms != hold or (
                    tip is not None and tip != clip["events"][-1]["billboard_metres"][i]
                ):
                    raise ValueError(f"Timing or rod endpoint changed: {key}/{i}")
            box = full.getbbox()
            part, pos = bake.registered_tile(full.crop(box), box[:2], art.canvas, 2)
            token = (part.size, sha256(part.tobytes()).digest())
            tiles[token] = part
            keys.append(token)
            records.append({"offset": pos, "duration_ms": hold})
    metadata = {
        k: v
        for k, v in clip.items()
        if k not in ("version", "format", "gutter_px", "frames", "atlases")
    }
    folder = out.joinpath("clips", *key)
    bake.write_clip(folder, metadata, records, keys, tiles, 1024)
    result = install.document(folder / "clip.json")
    install.validate_clip(result, key)
    for atlas in result["atlases"]:
        page = folder / atlas["file"]
        install.verify_page(page.read_bytes(), atlas, page, master=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("master", "godot", "out"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument(
        "--sequences",
        type=Path,
        help="R3 sequences folder for the original hoe and sowing layers",
    )
    parser.add_argument(
        "--reference-index",
        type=Path,
        help="Optional pre-correction master index, relative clip paths still under resident-runtime",
    )
    parser.add_argument(
        "--verify-active",
        action="store_true",
        help="Require the same clip metadata and page hashes as the active corrected town",
    )
    parser.add_argument("--actors", nargs="+")
    parser.add_argument("--views", nargs="+")
    parser.add_argument("--actions", nargs="+")
    args = parser.parse_args()
    if args.out.resolve().is_relative_to(args.godot.resolve()):
        parser.error("Use a separate private output folder outside the town project")
    cv2.setNumThreads(1)
    cv2.ocl.setUseOpenCL(False)
    plates = Plates(args.master, args.godot)
    rt = args.godot / "resident-runtime"
    active = install.document(rt / "index.json")
    source = install.document(args.reference_index) if args.reference_index else active
    selected = [
        (a, k, d)
        for a, k, d in targets(active["direction_order"])
        if (not args.actors or a in args.actors)
        and (not args.views or d in args.views)
        and (not args.actions or k in args.actions)
    ]
    if not selected:
        parser.error("No revised clips matched")
    if not args.sequences and any(
        k in FARM[:2] and (a, d) != (WHEEL, "front-left") for a, k, d in selected
    ):
        parser.error("Supply --sequences for the original hoe and sowing implements")
    paths = []
    for a, k, d in selected:
        key = (a, k, d)
        path = rt / source["characters"][a]["clips"][k][d]
        result = rebuild(
            plates, key, path, args.sequences, args.out, args.reference_index
        )
        if args.verify_active:
            live = rt / active["characters"][a]["clips"][k][d]
            if result != install.document(live):
                raise ValueError(f"Active clip differs: {live}")
            for atlas in result["atlases"]:
                page = live.parent / atlas["file"]
                install.verify_page(page.read_bytes(), atlas, page, master=True)
        paths.append("/".join(key))
        print(paths[-1], install.digest(install.json_bytes(result), 16), flush=True)
    (args.out / "selection.txt").write_text("\n".join(paths) + "\n", encoding="utf-8")
    print("Rebuilt", len(paths), "registered clips")


if __name__ == "__main__":
    main()
