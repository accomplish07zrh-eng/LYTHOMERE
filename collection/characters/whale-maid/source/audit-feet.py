"""Measure the painted shoe soles through the same mesh and layer stack used to bake sprites."""

import argparse
import json
import math
from pathlib import Path
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw

from proof import ORIGIN, atlas, load, mounted, paint, rig, runtime


SCALE = .5
CROP = (0, 250, 353, 407)
MIN_VISIBLE = .8
SIDES = ("L", "R")


def shoe_masks(view, side):
    v, vertices, triangles, _, uv, _ = load(view)
    slot = next(s for s in v["slots"] if s["slot"] == f"leg.{side}")
    first = slot["start"]
    span = slice(first, first + slot["count"])
    left, top = uv[span].min(0).astype(int)
    right, bottom = uv[span].max(0).astype(int)
    r, g, b, a = atlas[top:bottom, left:right].astype(np.int16).transpose(2, 0, 1)
    # The navy paint separates the shoe from its white stocking. Fill around
    # painted highlights and keep the dark outer line below the upper edge.
    blue = (a >= 128) & (b > r + 14) & (b > g + 6) & (r < 132)
    blue[:blue.shape[0] // 2] = False
    count, labels, stats, _ = cv2.connectedComponentsWithStats(blue.astype(np.uint8))
    if count < 2:
        raise ValueError(f"Missing navy shoe paint in {view}/{side}")
    main = (labels == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    contours, _ = cv2.findContours(main, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(main, contours, -1, 1, cv2.FILLED)
    shoe = (cv2.dilate(main, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))) > 0) & (a >= 128)
    rows = np.nonzero(shoe)[0]
    # Follow the same paint through each frame. A bounding box of the whole
    # character would conflate the swinging shoe with the planted one.
    sole = shoe & (np.arange(a.shape[0])[:, None] >= rows.max() - 5)
    bone = rig["boneNames"].index(f"shoe.{side}")
    weights = ((vertices["j"] == bone) * vertices["w"]).sum(1) / 255
    yy, xx = np.mgrid[top:bottom, left:right].astype(float) + .5
    samples = np.stack((xx, yy, np.ones(xx.shape)), axis=-1)
    influence = np.zeros(a.shape, np.float32)
    for tri in triangles[vertices["order"][triangles[:, 0]] == slot["order"]]:
        corners = np.column_stack((uv[tri], np.ones(3)))
        coeff = np.linalg.inv(corners)
        bary = samples @ coeff
        inside = (bary >= -1e-6).all(axis=-1)
        influence[inside] = bary[inside] @ weights[tri]
    return left, top, shoe, sole, influence


def centroid(weight):
    mass = float(weight.sum())
    if not mass:
        return None
    y, x = np.mgrid[CROP[1]:CROP[3], CROP[0]:CROP[2]]
    return np.array([((axis + .5) * weight).sum() / mass for axis in (x, y)])


def observe(view, pose, masks):
    shape = (CROP[3] - CROP[1], CROP[2] - CROP[0])
    total = np.zeros((2, *shape), np.float32)
    visible = np.zeros_like(total)

    def layer(slot, x, y, patch, maps):
        coverage = patch[:, :, 3].astype(np.float32) / 255
        h, w = coverage.shape
        where = np.s_[y-CROP[1]:y-CROP[1]+h, x-CROP[0]:x-CROP[0]+w]
        visible[:, where[0], where[1]] *= 1 - coverage
        if slot in ("leg.L", "leg.R"):
            index = SIDES.index(slot[-1])
            left, top, _, sole, _ = masks[index]
            uv = maps - np.float32([left, top])
            sole_pixels = cv2.remap(sole.astype(np.float32), uv, None, cv2.INTER_LINEAR)
            total[index][where] = visible[index][where] = sole_pixels * coverage

    image = paint(view, pose, scale=SCALE, crop=CROP, on_layer=layer)
    return image, [(centroid(a), centroid(b), float(b.sum() / a.sum()) if a.any() else 0)
                   for a, b in zip(total, visible)]


def distance_range(points):
    return float(np.linalg.norm(points[:, None] - points[None, :], axis=-1).max())


def summarize(samples, direction, stance, stride):
    available = [s for s in samples if s["visible"] >= MIN_VISIBLE and s["screenPx"] is not None]
    result = {"stanceSamples": len(samples), "visibleSamples": len(available)}
    if len(available) < 2:
        return result
    phase = np.array([s["legPhase"] for s in available])
    screen = np.array([s["screenPx"] for s in available])
    world = screen + phase[:, None] * stride * direction
    slope = ((phase-phase.mean())[:, None] * screen).sum(0) / np.square(phase-phase.mean()).sum()
    result.update({"expectedTravelPx": round(float(np.linalg.norm(stride * direction * stance)), 3),
                   "observedTravelPx": round(float(-slope @ (direction / np.linalg.norm(direction)) * stance), 3),
                   "driftPx": round(distance_range(world), 3),
                   "driftXYSpanPx": np.round(np.ptp(world, axis=0), 3).tolist(),
                   "maxGroundErrorPx": round(max(s["groundErrorPx"] for s in available), 3)})
    return result


def audit(view, action, count, output):
    motion = json.loads((runtime / rig["motions"]).read_text(encoding="utf-8"))
    poses = json.loads(subprocess.check_output(
        ["node", str(Path(__file__).with_name("sample-loop.mjs")), view, action, str(count)],
        encoding="utf-8"))
    x = math.radians(rig["views"][view]["angle"])
    direction = np.array([math.sin(x), math.cos(x) * math.sin(math.radians(rig["projectionDegrees"]))])
    stride = poses["stride"] * rig["pixelsPerMetre"] * SCALE
    stance = poses["stance"]
    masks = [shoe_masks(view, side) for side in SIDES]
    _, rest = observe(view, None, masks)
    by_foot = {side: [] for side in SIDES}
    pivot = (np.array(rig["anchor"]) + ORIGIN) * SCALE
    selected = {round(i * count / min(count, 8)): i for i in range(min(count, 8))}
    contact = Image.new("RGB", (CROP[2] * len(selected), CROP[3]-CROP[1]+18), "#d9e2e4")
    draw = ImageDraw.Draw(contact)
    for index, (pose, phase) in enumerate(zip(poses["frames"], poses["phases"])):
        image, feet = observe(view, pose, masks)
        column = selected.get(index)
        if column is not None:
            contact.paste(mounted(image), (column * CROP[2], 18))
            draw.text((column * CROP[2]+8, 2), f"{action} {view} · {index:02d} · {phase:.3f}", fill="#203038")
        for side, leg, (sole, visible, fraction), (rest_center, _, _) in zip(SIDES, motion["legs"], feet, rest):
            leg_phase = (phase + leg["phase"]) % 1
            if leg_phase > stance + 1e-8:
                continue
            expected = rest_center + (stance/2 - leg_phase) * stride * direction
            by_foot[side].append({"frame": index, "legPhase": leg_phase, "visible": round(fraction, 4),
                                  "screenPx": visible.tolist() if visible is not None else None,
                                  "unoccludedPx": sole.tolist() if sole is not None else None,
                                  "expectedPx": expected.tolist(),
                                  "groundErrorPx": float(np.linalg.norm(visible-expected)) if visible is not None else None})
            if column is not None:
                ox, oy = column * CROP[2], 18 - CROP[1]
                u, v = expected + [ox, oy]
                draw.line((u-3,v,u+3,v),fill="#c66426")
                draw.line((u,v-3,u,v+3),fill="#c66426")
                if visible is not None:
                    px, py = visible + [ox, oy]
                    draw.ellipse((px-2,py-2,px+2,py+2),outline="#00e4bd")
    feet = {}
    for side, (_, _, shoe, sole, influence), (rest_center, _, rest_fraction) in zip(SIDES, masks, rest):
        feet[side] = {"shoePixels": int(shoe.sum()), "solePixels": int(sole.sum()),
                      "shoeBoneMeanShoeWeight": round(float(influence[shoe].mean()), 4),
                      "shoeBoneMeanSoleWeight": round(float(influence[sole].mean()), 4),
                      "rigidShoeFraction": round(float((influence[shoe] >= .98).mean()), 4),
                      "restSoleOffsetPx": np.round(rest_center - pivot, 3).tolist(),
                      "restSoleVisible": round(rest_fraction, 4),
                      **summarize(by_foot[side], direction, stance, stride), "samples": by_foot[side]}
    out = output / action
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{view}.json").write_text(json.dumps({"view": view, "action": action, "scale": SCALE,
        "speed": poses["speed"], "strideMetres": poses["stride"], "stanceFraction": stance,
        "samplesPerCycle": count, "minimumVisibleSoleFraction": MIN_VISIBLE, "feet": feet},
        indent=2, allow_nan=False) + "\n", encoding="utf-8")
    contact.save(out / f"{view}.png")
    print(action, view, {side: (f["visibleSamples"], f.get("driftPx"), f["rigidShoeFraction"])
                         for side, f in feet.items()}, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("action", choices=("walk", "run"))
    parser.add_argument("--view", action="append", choices=rig["views"])
    parser.add_argument("--samples", type=int, default=24)
    args = parser.parse_args()
    for view in args.view or rig["views"]:
        audit(view, args.action, args.samples, args.out)


if __name__ == "__main__":
    main()
