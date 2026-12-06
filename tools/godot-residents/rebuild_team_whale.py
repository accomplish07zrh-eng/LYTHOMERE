"""Build local Godot gait atlases using only the team's already-tracked eight stills as paint."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from hashlib import sha256
import json
from math import ceil, isclose
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "character-motion"))

import cv2
import numpy as np
from PIL import Image

from atlas import decode, registered_tile
from clips import write_clip
from export_residents import INDEX_SCHEMA
from gestures import SOURCE_PROOF, WHALE
from motion_io import read_json, require, write_json
from sources import ACTIONS, ANGLES, DIRECTIONS, sha_file


COUNTS = {"idle": 32, "walk": 12, "run": 12}
TEAM_ASSET = Path("godot/assets/characters/whale-maid")
CODE_ASSET = Path("collection/characters/whale-maid")
ASSET_PATHS = ("runtime/rig.json", "runtime/mesh.bin", "runtime/motions.json", "pose.js",
               "source/sample-loop.mjs", "source/proof.py")


def load_team_stills(folder, rig):
    manifest = read_json(folder / "manifest.json")
    projection = manifest["projection"]
    require(manifest["id"] == "whale-maid" and manifest["art_format"] == "lythomere.character-art-kit/1"
            and projection["canvas_size"] == [706, 814] and projection["foot_anchor"] == rig["anchor"]
            and projection["pixels_per_metre"] == rig["pixelsPerMetre"]
            and projection["elevation_degrees"] == rig["projectionDegrees"],
            "Team whale stills do not use the catalogue rig's registered projection")
    views = {}
    for entry in manifest["directions"]:
        view = entry["view"]
        direction = rig["sourceViews"][view]
        name = f"directions/{view}/projected-rest.png"
        require(entry["file"] == name and entry["angle_degrees"] == ANGLES[direction] and direction not in views,
                f"Bad or duplicate view: {view}")
        path = folder / name
        require(sha_file(path) == entry["sha256"], f"Team still SHA-256 differs: {name}")
        views[direction] = {**entry, "path": path}
    require(set(views) == set(DIRECTIONS), "Team asset must have eight registered views")
    return projection, views


MESH_STEP = 14


@dataclass
class StillMesh:
    grid: np.ndarray
    source_triangles: np.ndarray
    cage: np.ndarray
    weights: np.ndarray
    rows: int
    columns: int
    image_size: tuple[int, int]


def build_still_mesh(still, vertices, triangles, points):
    """Make a continuous grid over the visible still and map it to the rig's top surface."""
    left, top, right, bottom = still.getchannel("A").getbbox()
    width, height = still.size
    x0, y0 = max(0, left - MESH_STEP), max(0, top - MESH_STEP)
    x1, y1 = min(width, right + MESH_STEP), min(height, bottom + MESH_STEP)
    xs = np.linspace(x0, x1, ceil((x1 - x0) / MESH_STEP) + 1)
    ys = np.linspace(y0, y1, ceil((y1 - y0) / MESH_STEP) + 1)
    xx, yy = np.meshgrid(xs, ys)
    grid = np.column_stack((xx.ravel(), yy.ravel())).astype(np.float32)
    face_ids = np.full((height, width), -1, dtype=np.int16)
    corners = np.rint((points - 0.5) * 16).astype(np.int32)
    layers = vertices["order"][triangles[:, 0]]
    for idx in np.argsort(layers, kind="stable"):
        cv2.fillConvexPoly(face_ids, corners[triangles[idx]], int(idx), shift=4)
    visible = np.asarray(still)[..., 3] != 0
    covered = (face_ids >= 0) & visible
    require(covered.sum() >= visible.sum() * 0.998, "Public mesh does not cover the registered team still")
    _, nearest = cv2.distanceTransformWithLabels((~covered).astype(np.uint8), cv2.DIST_L2, 5,
                                                labelType=cv2.DIST_LABEL_PIXEL)
    palette_faces = np.full(int(nearest.max()) + 1, -1, dtype=np.int16)
    palette_xy = np.zeros((len(palette_faces), 2), dtype=np.float32)
    palette_faces[nearest[covered]] = face_ids[covered]
    y, x = np.nonzero(covered)
    palette_xy[nearest[covered]] = np.column_stack((x + 0.5, y + 0.5))
    nearest_to_grid = nearest[yy.astype(int).clip(0, height - 1), xx.astype(int).clip(0, width - 1)]
    picked = nearest_to_grid.ravel()
    cage = triangles[palette_faces[picked]]
    sample = palette_xy[picked]
    v = points[cage]
    a, b, c = v[:, 0], v[:, 1], v[:, 2]
    ab, ac, ap = b - a, c - a, sample - a
    determinant = ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]
    weight_b = np.divide(ap[:, 0] * ac[:, 1] - ap[:, 1] * ac[:, 0], determinant,
                         out=np.zeros_like(determinant), where=determinant != 0)
    weight_c = np.divide(ab[:, 0] * ap[:, 1] - ab[:, 1] * ap[:, 0], determinant,
                         out=np.zeros_like(determinant), where=determinant != 0)
    weights = np.column_stack((1 - weight_b - weight_c, weight_b, weight_c)).clip(0, 1)
    weights /= weights.sum(axis=1, keepdims=True)
    cells = []
    for row in range(len(ys) - 1):
        for col in range(len(xs) - 1):
            start = row * len(xs) + col
            cells.extend(((start, start + 1, start + len(xs)),
                          (start + 1, start + len(xs) + 1, start + len(xs))))
    return StillMesh(grid, np.asarray(cells), cage, weights, len(ys), len(xs), (width, height))


def warp_still(still_pixels, mesh, moved):
    original = mesh.grid[mesh.source_triangles]
    delta = (moved[mesh.cage] * mesh.weights[..., None]).sum(axis=1).reshape(mesh.rows, mesh.columns, 2)
    # Smooth transitions where the flattened paint switches from one bone to another.
    delta = cv2.GaussianBlur(delta, (3, 3), 0.7).reshape(-1, 2)
    warped = (mesh.grid + delta)[mesh.source_triangles]
    width, height = mesh.image_size
    maps = np.full((height, width, 2), -10, dtype=np.float32)
    for source, target in zip(original, warped, strict=True):
        x0, y0 = np.maximum(0, np.floor(target.min(axis=0) - 0.5).astype(int))
        x1, y1 = np.minimum((width, height), np.ceil(target.max(axis=0) + 0.5).astype(int))
        if x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        xx += 0.5
        yy += 0.5
        edge = np.roll(target, -1, axis=0) - target
        cross = (xx[..., None] - target[:, 0]) * edge[:, 1] - (yy[..., None] - target[:, 1]) * edge[:, 0]
        inside = (cross.min(axis=2) >= -0.001) | (cross.max(axis=2) <= 0.001)
        transform = cv2.getAffineTransform(target, source)
        patch = maps[y0:y1, x0:x1]
        for axis in (0, 1):
            patch[..., axis][inside] = (xx * transform[axis, 0] + yy * transform[axis, 1] + transform[axis, 2] - 0.5)[inside]
    sample = cv2.remap(still_pixels, maps, None, cv2.INTER_LINEAR)
    np.divide(sample[..., :3], sample[..., 3:4], out=sample[..., :3], where=sample[..., 3:4] > 0)
    return Image.fromarray(np.rint(sample).astype(np.uint8))


def bake_direction(stage, direction, entry, projection, divisor):
    sys.path.insert(0, str(SOURCE_PROOF))
    import proof

    cv2.setNumThreads(1)
    view = entry["view"]
    size = tuple(projection["canvas_size"])
    still = decode(entry["path"].read_bytes(), "PNG", size)
    _, vertices, triangles, points, _, rest = proof.load(view)
    require(still.getchannel("A").getbbox() is not None, "Empty team still")
    mesh = build_still_mesh(still, vertices, triangles, points)
    pixels = np.asarray(still, dtype=np.float32)
    pixels[..., :3] *= pixels[..., 3:4]
    pivot = [v / divisor for v in entry["anchor"]]
    canvas = [ceil(n / divisor) for n in size]
    results = {}
    for action in ACTIONS:
        count = COUNTS[action]
        command = ["node", str(SOURCE_PROOF / "sample-loop.mjs"), view, action, str(count)]
        model = json.loads(subprocess.check_output(command, encoding="utf-8"))
        period = round(model["period"] * 1_000_000)
        timeline = [round(i * period / count) for i in range(count + 1)]
        require(len(model["frames"]) == count, "Public pose solver returned a different frame count")
        tiles, keys, frames = {}, [], []
        for index, pose in enumerate(model["frames"]):
            _, moved = proof.deform_vertices(vertices, points, rest, pose)
            deformation = moved - points
            if view in ("side", "pr"):
                # The far foot shares the flattened side silhouette.
                deformation[:, 0] *= 0.78
            image = warp_still(pixels, mesh, deformation)
            box = image.getchannel("A").getbbox()
            require(box is not None and 0 < box[0] < box[2] < size[0] and 0 < box[1] < box[3] < size[1],
                    f"Rebuilt frame is empty or cropped: {action}/{direction}/{index}")
            tile, offset = registered_tile(image.crop(box), box[:2], size, divisor)
            key = (tile.size, sha256(tile.tobytes()).digest())
            tiles.setdefault(key, tile)
            keys.append(key)
            frames.append({"offset": offset, "duration_ms": (timeline[index+1] - timeline[index]) / 1000})
        require(len(tiles) > 1 and isclose(sum(f["duration_ms"] for f in frames), period / 1000, abs_tol=1e-6),
                "Rebuilt gait must contain motion and retain its cycle timing")
        folder = f"clips/whale-maid/{action}/{direction}"
        manifest = {"character_id": "whale-maid", "action": action, "direction": direction,
                    "canvas": canvas, "pivot": pivot, "pixels_per_metre": projection["pixels_per_metre"] / divisor,
                    "projection_degrees": projection["elevation_degrees"], "yaw_degrees": entry["angle_degrees"],
                    "stride_metres": model["stride"], "speed_metres_per_second": model["speed"],
                    "loop": True, "in_place": True, "duration_ms": period / 1000, "events": []}
        results[action] = {"clip": f"{folder}/clip.json", **write_clip(stage / folder, manifest, frames, keys, tiles, 1024)}
    print(f"Verified {direction}: {sum(record['frames'] for record in results.values())} gait frames", flush=True)
    return direction, results


def commit_if_checkout(directory):
    result = subprocess.run(["git", "-C", str(directory), "rev-parse", "HEAD"],
                            capture_output=True, text=True, check=False)
    return result.stdout.strip() if result.returncode == 0 else None


def rebuild(args):
    kit = args.team_checkout.resolve() / TEAM_ASSET
    output = args.output.resolve()
    require(not output.exists(), f"Use a new output directory: {output}")
    rig = read_json(WHALE / "runtime/rig.json")
    projection, views = load_team_stills(kit, rig)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".team-whale-", dir=output.parent) as temporary:
        stage = Path(temporary) / "verified"
        stage.mkdir()
        with ProcessPoolExecutor(max_workers=args.workers) as executor:
            futures = [executor.submit(bake_direction, stage, direction, views[direction], projection, args.divisor)
                       for direction in DIRECTIONS]
            records = dict(future.result() for future in futures)
        clips = {action: {direction: records[direction][action]["clip"] for direction in DIRECTIONS} for action in ACTIONS}
        write_json(stage / "index.json", {"format": INDEX_SCHEMA, "version": 1, "distribution": "local-only",
                                          "direction_order": DIRECTIONS,
                                          "characters": {"whale-maid": {"name": "鲸鱼娘", "clips": clips}}})
        write_json(stage / "provenance.json", {"distribution": "local-only",
                    "team_checkout_commit": commit_if_checkout(args.team_checkout),
                    "team_still_manifest_sha256": sha_file(kit / "manifest.json"),
                    "team_stills_sha256": {entry["file"]: entry["sha256"] for entry in views.values()},
                    "catalogue_checkout_commit": commit_if_checkout(WHALE),
                    "catalogue_files_sha256": {str(CODE_ASSET / name).replace("\\", "/"): sha_file(WHALE / name)
                                               for name in ASSET_PATHS},
                    "method": "Team still pixels deformed by a continuous grid using catalogue joint curves and mesh. Hidden layers and expression replacements are unavailable."})
        write_json(stage / "verification.json", {"clips": records})
        require(not output.exists(), "Output folder appeared while rebuilding")
        stage.rename(output)
    print(f"{len(DIRECTIONS) * len(ACTIONS)} verified clips -> {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("team_checkout", type=Path, help="existing private Godot checkout with the eight projected-rest PNGs")
    parser.add_argument("output", type=Path, help="new local runtime directory outside tracked assets")
    parser.add_argument("--divisor", type=int, default=4, choices=(2, 4), help="source pixels per output pixel")
    parser.add_argument("--workers", type=int, default=4, choices=range(1, 9))
    try:
        rebuild(parser.parse_args())
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Local whale rebuild failed: {error}\n")


if __name__ == "__main__":
    main()
