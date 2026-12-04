"""Manual anchor keys, assisted tracking, and editable pose guides."""

from bisect import bisect_left
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

from motion_io import TRACK_FORMAT, pixel_pair, read_json, require, write_json


def read_annotations(path, source):
    data = read_json(path)
    require(data.get("version") == 1 and isinstance(data.get("points"), dict),
            "Expected version 1 annotations with a points object")
    require(bool(data["points"]), "Give at least one named anchor")
    require(data.get("sourceId", source.identity) == source.identity,
            "Anchor keys belong to a different source")
    for name, point in data["points"].items():
        require(bool(name) and point.get("method", "linear") in ("linear", "flow"),
                f"Bad tracking method for {name!r}")
        keys = point.get("keys", {})
        require(isinstance(keys, dict) and bool(keys), f"{name}: needs at least one saved key")
        for index, xy in keys.items():
            require(index.isascii() and index.isdecimal() and str(int(index)) == index
                    and int(index) < len(source.files), f"Invalid frame key: {name}/{index}")
            x, y = pixel_pair(xy, f"{name}/{index}")
            require(0 <= x <= source.width and 0 <= y <= source.height, f"Point outside source: {name}/{index}")
    validate_bones(data.get("bones", {}), data["points"])
    return data


def validate_bones(bones, points):
    require(isinstance(bones, dict), "bones must be an object")
    for name, bone in bones.items():
        ends = bone.get("ends")
        require(isinstance(ends, list) and len(ends) == 2
                and all(isinstance(end, str) and end in points for end in ends)
                and ends[0] != ends[1], f"Bad endpoints for bone {name!r}")
        seen = {name}
        while (parent := bone.get("parent")) is not None:
            require(parent in bones and parent not in seen, f"Invalid bone parent chain: {name!r}")
            seen.add(parent)
            bone = bones[parent]


def grayscale(image):
    flat = Image.alpha_composite(Image.new("RGBA", image.size, (119, 119, 119, 255)), image)
    return np.asarray(flat.convert("L"))


def flow_pass(source, keys, order):
    result = {name: {} for name in keys}
    active, previous = {}, None
    lk = {"winSize": (21, 21), "maxLevel": 3,
          "criteria": (cv2.TERM_CRITERIA_COUNT | cv2.TERM_CRITERIA_EPS, 30, 0.01)}
    for frame in order:
        image = grayscale(source.image(frame))
        if active:
            names = list(active)
            start = np.asarray(list(active.values()), dtype=np.float32).reshape(-1, 1, 2)
            forward, success, residual = cv2.calcOpticalFlowPyrLK(previous, image, start, None, **lk)
            back, returned, _ = cv2.calcOpticalFlowPyrLK(image, previous, forward, None, **lk)
            roundtrip = np.linalg.norm((start - back).reshape(-1, 2), axis=1)
            active = {}
            for name, pos, found, reverse_ok, error, difference in zip(
                names, forward.reshape(-1, 2), success.ravel(), returned.ravel(), residual.ravel(), roundtrip
            ):
                x, y = map(float, pos)
                if found and reverse_ok and difference <= 1.35 and error <= 28 and 0 <= x < source.width and 0 <= y < source.height:
                    active[name] = (x, y)
                    result[name][frame] = (x, y)
        for name, manual in keys.items():
            if frame in manual:
                x, y = manual[frame]
                if x < source.width and y < source.height:
                    active[name] = (x, y)
                else:
                    active.pop(name, None)
        previous = image
    return result


def mix(a, b, ratio):
    return [x + (y - x) * ratio for x, y in zip(a, b)]


def track(source, annotations, out):
    data = read_annotations(annotations, source)
    manual = {name: {int(frame): xy for frame, xy in point["keys"].items()} for name, point in data["points"].items()}
    flow_keys = {name: keys for name, keys in manual.items() if data["points"][name].get("method") == "flow"}
    count = len(source.files)
    if flow_keys:
        cv2.setNumThreads(1)
        forward = flow_pass(source, flow_keys, range(count))
        backward = flow_pass(source, flow_keys, range(count - 1, -1, -1))
    else:
        forward, backward = {}, {}
    samples = {}
    for name, keys in manual.items():
        indices = sorted(keys)
        samples[name] = []
        for frame, time in enumerate(source.times):
            if frame in keys:
                samples[name].append({"xy": keys[frame], "method": "manual"})
                continue
            slot = bisect_left(indices, frame)
            before = indices[max(0, slot - 1)]
            after = indices[min(slot, len(indices) - 1)]
            ratio = (time - source.times[before]) / (source.times[after] - source.times[before]) if before != after else 0
            point = mix(keys[before], keys[after], ratio)
            method = "held" if before == after else "linear"
            if name in flow_keys:
                a, b = forward[name].get(frame), backward[name].get(frame)
                if a is not None and b is not None and math.dist(a, b) <= max(3.5, source.height * 0.006):
                    point, method = mix(a, b, ratio), "flow"
                elif (a is None) != (b is None):
                    point, method = a if a is not None else b, "flow.one-way"
                else:
                    method = "review"
            samples[name].append({"xy": [round(value, 4) for value in point], "method": method})
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_json(out, {"format": TRACK_FORMAT, "version": 1, "sourceId": source.identity,
                     "width": source.width, "height": source.height, "timesUs": source.times,
                     "points": samples, "bones": data.get("bones", {})})
    return out


def load_tracks(path, source):
    data = read_json(path)
    require(data.get("format") == TRACK_FORMAT and data.get("version") == 1, "Expected version 1 tracks")
    require(data.get("sourceId") == source.identity and data.get("timesUs") == source.times
            and (data["width"], data["height"]) == (source.width, source.height),
            "Tracks and source disagree. Regenerate tracks with the matching source.")
    for name, samples in data["points"].items():
        require(len(samples) == len(source.files), f"Wrong sample count: {name}")
        for sample in samples:
            pixel_pair(sample["xy"], name)
    validate_bones(data.get("bones", {}), data["points"])
    return data


def joint(frame, name, points):
    return points[name][frame]["xy"]


def draw_pose(canvas, points, bones, frame, labels=False):
    colors = ("#FFB865", "#93DCF4", "#98ECC0", "#E8A8F4", "#F695A3", "#D4DD72")
    draw = ImageDraw.Draw(canvas)
    width = max(2, canvas.height // 150)
    for index, bone in enumerate(bones.values()):
        a, b = (joint(frame, end, points) for end in bone["ends"])
        draw.line((tuple(a), tuple(b)), fill=colors[index % len(colors)], width=width)
    radius = max(2, width)
    for name, samples in points.items():
        x, y = joint(frame, name, points)
        fill = "#FF6257" if labels and samples[frame].get("method") == "review" else "#FFFFFF"
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=fill, outline="#172334")
        if labels:
            draw.text((x + radius + 2, y + radius), name, fill=fill, stroke_width=1, stroke_fill="#172334")


def guide_angles(points, bones, count):
    angles = {name: [] for name in bones}
    for frame in range(count):
        for name, bone in bones.items():
            a, b = (joint(frame, end, points) for end in bone["ends"])
            angle = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) if math.dist(a, b) > 1e-6 else None
            angles[name].append(angle)
    local = {}
    for name, bone in bones.items():
        parent = bone.get("parent")
        previous = None
        local[name] = []
        for i, raw in enumerate(angles[name]):
            reference = angles[parent][i] if parent is not None else 0
            if raw is None or reference is None:
                local[name].append(None)
                continue
            angle = raw - reference
            if previous is not None:
                angle = previous + (angle - previous + 180) % 360 - 180
            previous = angle
            local[name].append(angle)
    return local


def guides(source, tracks, out, root=None, rest=0, overlay=False):
    data = load_tracks(tracks, source)
    points, bones = data["points"], data.get("bones", {})
    require(root is None or root in points, f"Unknown root: {root}")
    count = len(source.files)
    require(0 <= rest < count, "Rest index must be a source frame")
    angles = guide_angles(points, bones, count)
    out = Path(out)
    (out / "maps").mkdir(parents=True, exist_ok=True)
    if overlay:
        (out / "overlay").mkdir(exist_ok=True)
    pose_frames = []
    for frame, time in enumerate(source.times):
        canvas = Image.new("RGB", (source.width, source.height))
        draw_pose(canvas, points, bones, frame)
        name = f"{frame:06d}.png"
        canvas.save(out / "maps" / name)
        if overlay:
            canvas = Image.alpha_composite(Image.new("RGBA", canvas.size, "#283343"), source.image(frame)).convert("RGB")
            draw_pose(canvas, points, bones, frame, labels=True)
            canvas.save(out / "overlay" / name)
        root_position = joint(frame, root, points) if root else (0, 0)
        relative = {name: [round((axis - origin) / source.height, 7)
                           for axis, origin in zip(joint(frame, name, points), root_position)] for name in points}
        rotations = {name: round(samples[frame] - samples[rest], 5)
                     if samples[frame] is not None and samples[rest] is not None else None
                     for name, samples in angles.items()}
        pose_frames.append({"timeUs": time, "durationUs": source.durations[frame], "map": f"maps/{name}",
                            "rootPx": list(root_position), "pointsBySourceHeight": relative, "boneDeltaDeg": rotations,
                            "reviewPoints": [name for name, samples in points.items()
                                             if samples[frame].get("method") in ("review", "flow.one-way")]})
    write_json(out / "poses.json", {"format": "lythomere.motion.poses", "version": 1,
                                     "sourceId": source.identity, "sourceSize": [source.width, source.height],
                                     "root": root, "restFrame": rest, "bones": bones, "frames": pose_frames})
    return out / "poses.json"
