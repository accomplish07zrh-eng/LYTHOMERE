"""Convert the collection's clip metadata without changing the original timing or gait."""

from contextlib import contextmanager, nullcontext
from hashlib import sha256
from math import isclose, isfinite
from pathlib import PurePosixPath
from zipfile import ZipFile

import numpy as np
from PIL import Image

from atlas import GUTTER, decode, registered_tile, visible_equal, write_pages
from motion_io import CLIP_FORMAT, integer, pixel_pair, require, write_json
from sources import ANGLES, access, json_bytes


CLIP_SCHEMA = "lythomere.godot-resident-clip"


def locomotion(clip, motion, job, divisor):
    values = {"pixels_per_metre": motion.get("sourcePixelsPerMetre", job.registered.get("pixelsPerMetre")),
              "projection_degrees": motion.get("projectionDegrees", job.registered.get("projectionDegrees")),
              "stride_metres": motion["strideMetres"], "speed_metres_per_second": motion["speedMetresPerSecond"],
              "yaw_degrees": motion.get("yawDegrees", motion.get("angleDegrees", ANGLES[job.direction]))}
    for name, number in values.items():
        require(type(number) in (int, float) and isfinite(number), f"Missing or invalid locomotion field {name}")
    period = motion.get("cycleSeconds", motion.get("durationSeconds", clip["durationMs"] / 1000))
    require(isclose(period * 1000, clip["durationMs"], abs_tol=0.5), "Locomotion and clip duration disagree")
    require(values["pixels_per_metre"] > 0 and values["yaw_degrees"] == ANGLES[job.direction]
            and values["stride_metres"] >= 0 and values["speed_metres_per_second"] >= 0,
            "Invalid direction, density or recorded gait")
    require(motion["action"] == job.action and motion.get("direction", job.direction) == job.direction
            and motion.get("character", job.character) == job.character
            and motion.get("frameCount", len(clip["frames"])) == len(clip["frames"])
            and motion.get("loop", clip["loop"]) == clip["loop"], "Locomotion clip identity disagrees")
    anchor = motion.get("pivotPx", motion.get("pivot", clip["pivot"]))
    require(anchor == clip["pivot"], "Locomotion and clip pivot disagree")
    values["pixels_per_metre"] /= divisor
    values["in_place"] = motion.get("inPlace", motion.get("rootMotion") == "in-place")
    return values


@contextmanager
def sequence_files(job):
    if job.sequence is None:
        folder = job.loose_sequence or job.path / "frames"
        paths = sorted(folder.glob("*.png")) if not job.member else []
        yield [path.name for path in paths], lambda name: (folder / name).read_bytes()
        return
    with ZipFile(job.sequence) as archive:
        prefix = f"{job.member}/frames/"
        files = sorted(name for name in archive.namelist() if name.startswith(prefix) and name.endswith(".png"))
        yield files, archive.read


def load_pages(read, clip):
    images, source_bytes, digests = [], 0, {}
    for entry in clip["atlases"]:
        name = entry["file"]
        require(PurePosixPath(name).name == name and name.endswith(".png") and name not in digests,
                f"Invalid source page name: {name}")
        data = read(name)
        size = [integer(entry[axis], f"atlas {axis}", 1) for axis in ("width", "height")]
        images.append(decode(data, "PNG", size))
        source_bytes += len(data)
        digests[name] = sha256(data).hexdigest()
    require(bool(images), "Source clip has no pages")
    return images, source_bytes, digests


def verify_reviewed(job, clip, motion):
    if job.reviewed is None:
        return
    ref = job.reviewed
    require(ref["canvas"] == [clip["width"], clip["height"]] and ref["pivot"] == clip["pivot"]
            and ref["cycles"] == clip["loop"] and ref["frames"] == len(clip["frames"])
            and ref["frameDurationsMs"] == [f["durationMs"] for f in clip["frames"]]
            and isclose(ref["totalMilliseconds"], clip["durationMs"], abs_tol=1e-6)
            and isclose(ref["metresPerCycle"], motion["strideMetres"], abs_tol=1e-6)
            and isclose(ref["metresPerSecond"], motion["speedMetresPerSecond"], abs_tol=1e-6),
            "Clip and release review index disagree")


def remap_frames(clip, job, images, canvas, divisor, check_sequences):
    space = sequence_files(job) if check_sequences else nullcontext(([], None))
    frames, keys, tiles = [], [], {}
    cached = {}
    source_rects = [set() for _ in images]
    with space as (paths, read_frame):
        require(not check_sequences or len(paths) == len(clip["frames"]), "Reference PNG sequence count differs")
        for index, frame in enumerate(clip["frames"]):
            page = integer(frame["page"], "source atlas page")
            require(page < len(images), "Missing source atlas page")
            rect = tuple(integer(value, "source frame rect") for value in frame["rect"])
            x, y, width, height = rect
            left, top = (integer(value, "source frame offset") for value in frame["offset"])
            duration = frame["durationMs"]
            require(type(duration) in (int, float) and isfinite(duration) and duration > 0, "Invalid frame duration")
            pad = integer(clip["padding"], "source atlas gutter", 1)
            require(width > 0 and height > 0 and x >= pad and y >= pad
                    and x + width + pad <= images[page].width and y + height + pad <= images[page].height
                    and left + width <= canvas[0] and top + height <= canvas[1], "Source frame outside its page or canvas")
            source_rects[page].add(rect)
            key = (page, rect, left, top)
            if key not in cached or paths:
                source = images[page].crop((x, y, x + width, y + height))
                if paths:
                    reference = decode(read_frame(paths[index]), "PNG", canvas)
                    restored = Image.new("RGBA", canvas)
                    restored.paste(source, (left, top))
                    require(visible_equal(restored, reference), f"Source atlas disagrees with release PNG frame {index}")
                if key not in cached:
                    tile, offset = registered_tile(source, (left, top), canvas, divisor)
                    signature = (tile.size, sha256(tile.tobytes()).digest())
                    tiles.setdefault(signature, tile)
                    cached[key] = signature, offset
            signature, offset = cached[key]
            keys.append(signature)
            frames.append({"offset": offset, "duration_ms": duration})
    require(bool(frames) and isclose(sum(frame["duration_ms"] for frame in frames), clip["durationMs"], abs_tol=1e-6),
            "Frame durations do not equal clip duration")
    for image, rects in zip(images, source_rects, strict=True):
        used = np.zeros((image.height, image.width), dtype=np.bool_)
        alpha = np.asarray(image)[..., 3]
        for x, y, width, height in rects:
            area = used[y:y + height, x:x + width]
            require(not area.any(), "Source atlas rectangles overlap")
            area[:] = True
        require(bool(rects) and not alpha[~used].any(), "Source atlas has visible pixels outside its frame rectangles")
    return frames, keys, tiles, len(paths)


def export_clip(job, output, divisor, limit, check_sequences):
    folder = output / "clips" / job.character / job.action / job.direction
    with access(job) as read:
        clip_data, motion_data = read("clip.json"), read("locomotion.json")
        clip, motion = json_bytes(clip_data), json_bytes(motion_data)
        require(clip.get("format") == CLIP_FORMAT and clip.get("version") == 1
                and clip["name"] == job.action and clip["direction"] == job.direction and type(clip["loop"]) is bool,
                "Expected a matching version 1 motion clip")
        canvas = [integer(clip[axis], f"source canvas {axis}", 1) for axis in ("width", "height")]
        pivot = pixel_pair(clip["pivot"], "source pivot")
        require(all(0 <= p <= size for p, size in zip(pivot, canvas, strict=True)), "Pivot lies outside canvas")
        verify_reviewed(job, clip, motion)
        gait = locomotion(clip, motion, job, divisor)
        images, input_bytes, source_hashes = load_pages(read, clip)
        source_hashes.update({"clip.json": sha256(clip_data).hexdigest(), "locomotion.json": sha256(motion_data).hexdigest()})
        if job.comparison:
            require(all(sha256((job.comparison / name).read_bytes()).hexdigest() == digest
                        for name, digest in source_hashes.items()), "Delivery tree differs from the archived runtime")
        frames, keys, tiles, compared = remap_frames(clip, job, images, canvas, divisor, check_sequences)
    events = []
    for event in clip.get("events", []):
        point = integer(event["frame"], "event frame")
        time = event["timeMs"]
        require(point < len(frames) and isclose(sum(f["duration_ms"] for f in frames[:point]), time, abs_tol=1e-6)
                and isinstance(event["name"], str) and event["name"], "Event disagrees with the frame timeline")
        events.append({"frame": point, "time_ms": time, "name": event["name"]})
    manifest = {"character_id": job.character, "action": job.action, "direction": job.direction,
                "canvas": [(size + divisor - 1) // divisor for size in canvas],
                "pivot": [p / divisor for p in pivot], **gait, "loop": clip["loop"], "duration_ms": clip["durationMs"],
                "events": events}
    result = write_clip(folder, manifest, frames, keys, tiles, limit)
    result.update(source_png_frames_compared=compared, source_atlas_bytes=input_bytes)
    provenance = {"archive": job.archive_name, "member": job.member or (job.reviewed or {}).get("baseDirectory"),
                  "files_sha256": source_hashes, "matched_unpacked_delivery": job.comparison is not None}
    if job.reviewed is not None:
        provenance["review"] = {name: job.reviewed[name] for name in ("review", "gameScreen", "allFrames") if name in job.reviewed}
    return result, provenance


def write_clip(folder, manifest, frames, keys, tiles, limit):
    folder.mkdir(parents=True, exist_ok=False)
    atlases, placements = write_pages(folder, tiles, limit)
    for frame, key in zip(frames, keys, strict=True):
        entry = placements[key]
        frame.update(page=entry.page, rect=entry.rect)
    metadata = {"format": CLIP_SCHEMA, "version": 1, **manifest, "gutter_px": GUTTER,
                "atlases": atlases, "frames": frames}
    write_json(folder / "clip.json", metadata)
    return {"frames": len(frames), "unique_tiles": len(tiles), "pages": len(atlases),
            "webp_bytes": sum(page["bytes"] for page in atlases),
            "largest_page_bytes": max(page["bytes"] for page in atlases),
            "decoded_rgba_bytes": sum(4 * page["size"][0] * page["size"][1] for page in atlases)}
