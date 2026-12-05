"""Straight-alpha preparation, anchored registration, and deterministic atlas packing."""

from collections import Counter
import hashlib
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np
from PIL import Image, ImageDraw

from motion_io import CLIP_FORMAT, integer, local_file, pixel_pair, read_json, require, write_json
from tracking import load_tracks


SRGB_TO_LINEAR = (np.arange(256, dtype=np.float32) / 255)
SRGB_TO_LINEAR = np.where(SRGB_TO_LINEAR <= 0.04045, SRGB_TO_LINEAR / 12.92,
                          ((SRGB_TO_LINEAR + 0.055) / 1.055) ** 2.4)


def unmix(rgb, background, alpha):
    """Recover straight foreground RGB from a known background in linear light."""
    coverage = alpha[..., None]
    linear = (SRGB_TO_LINEAR[rgb] - SRGB_TO_LINEAR[background] * (1 - coverage)) / np.maximum(coverage, 1 / 255)
    linear = np.clip(linear, 0, 1)
    srgb = np.where(linear <= 0.0031308, linear * 12.92, 1.055 * linear ** (1 / 2.4) - 0.055)
    return np.rint(srgb * 255).astype(np.uint8)


class Matte:
    def __init__(self, canvas, masks=None, key=None, plate=None, threshold=(7, 46), refine=0, holes=()):
        self.masks = Path(masks) if masks is not None else None
        self.background = None
        self.inner, self.outer = threshold
        self.refine = refine
        self.holes = holes
        require(math.isfinite(self.inner) and math.isfinite(self.outer)
                and 0 <= self.inner < self.outer <= 255, "Matte thresholds must satisfy 0 <= inner < outer <= 255")
        if key is not None:
            self.background = np.array(key, dtype=np.uint8)
        if plate is not None:
            with Image.open(plate) as image:
                require(image.size == canvas, "The clean plate must match source dimensions")
                self.background = np.array(image.convert("RGB"))

    def apply(self, image, name):
        if self.background is None and self.masks is None:
            require(image.getchannel("A").getextrema()[0] < 255,
                    f"{name} has no alpha. Supply --masks, --key, or --plate.")
            return image
        rgba = np.array(image)
        rgb = rgba[..., :3]
        if self.masks is not None:
            path = self.masks / name
            require(path.is_file(), f"Missing mask: {path}")
            with Image.open(path) as mask:
                require(mask.size == image.size, f"Wrong mask dimensions: {path}")
                channel = mask.getchannel("A") if "A" in mask.getbands() else mask.convert("L")
                alpha = np.asarray(channel, dtype=np.float32) / 255
        else:
            distance = np.sqrt(np.mean(np.square(rgb.astype(np.float32) - self.background), axis=2))
            alpha = np.clip((distance - self.inner) / (self.outer - self.inner), 0, 1)
            alpha = alpha * alpha * (3 - 2 * alpha)
        if self.background is not None:
            require(image.getchannel("A").getextrema() == (255, 255),
                    f"{name}: Known-background recovery requires opaque composite input")
            if self.refine:
                alpha = self.refine_coverage(rgba, alpha, name)
            rgb[:] = unmix(rgb, self.background, alpha)
        rgba[..., 3] = np.minimum(rgba[..., 3], np.rint(alpha * 255).astype(np.uint8))
        return Image.fromarray(rgba)

    def refine_coverage(self, rgba, alpha, name):
        rgb = rgba[..., :3]
        distance = np.sqrt(np.mean(np.square(rgb.astype(np.float32) - self.background), axis=2))
        near_key = distance <= self.inner
        # Do not flood exterior background through clothing that the supplied matte knows is opaque.
        _, exterior_labels = cv2.connectedComponents((near_key & (alpha < 0.94)).astype(np.uint8), connectivity=4)
        outside = set(np.unique(np.concatenate((exterior_labels[0], exterior_labels[-1],
                                               exterior_labels[:, 0], exterior_labels[:, -1]))))
        outside.discard(0)
        known_background = np.isin(exterior_labels, list(outside))
        if self.holes:
            _, hole_labels = cv2.connectedComponents(near_key.astype(np.uint8), connectivity=4)
            holes = set()
            for x, y in self.holes:
                require(0 <= x < rgb.shape[1] and 0 <= y < rgb.shape[0] and hole_labels[y, x] != 0,
                        f"{name}: Hole seed {(x, y)} must be on the known background color")
                holes.add(hole_labels[y, x])
            known_background |= np.isin(hole_labels, list(holes))
        inside = ((alpha >= 0.5) & ~known_background).astype(np.uint8)
        width = 2 * self.refine + 1
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (width, width))
        core = cv2.erode(inside, kernel) > 0
        if not core.any():
            return np.where(known_background, 0, alpha)
        band = (cv2.dilate(inside, kernel) > 0) & ~core & ~known_background
        palette, indices = nearest_rgb(rgba, core)
        expected = SRGB_TO_LINEAR[self.background]
        expected = expected if expected.ndim == 1 else expected[band]
        foreground = SRGB_TO_LINEAR[palette[indices[band]]] - expected
        observed = SRGB_TO_LINEAR[rgb[band]] - expected
        contrast = np.sum(foreground * foreground, axis=1)
        coverage = np.sum(foreground * observed, axis=1) / np.maximum(contrast, 1e-6)
        estimate = np.clip(coverage, 0, 1)
        residual = np.linalg.norm(observed - foreground * estimate[:, None], axis=1)
        # Preserve painted colors when the adjacent swatch cannot explain the edge.
        likely_pale_paint = (distance[band] < 32) & (alpha[band] > 0.66)
        match = (contrast > 0.018) & (residual <= 0.14) & ~likely_pale_paint
        result = np.where(core, np.maximum(alpha, 0.995), 0)
        result[band] = np.where(match, estimate, alpha[band])
        return result


def register(image, size, anchor, pivot, scale):
    shift_x, shift_y = (source - dest / scale for source, dest in zip(anchor, pivot))
    if scale == 1 and shift_x == shift_y == 0 and image.size == tuple(size):
        # A registered sprite already in place should keep its straight-alpha
        # colors. Pillow's RGBA transform premultiplies and rounds them.
        return image.copy()
    return image.transform(tuple(size), Image.Transform.AFFINE, (1 / scale, 0, shift_x, 0, 1 / scale, shift_y),
                           resample=Image.Resampling.BICUBIC)


def nearest_rgb(rgba, seeds):
    _, labels = cv2.distanceTransformWithLabels((~seeds).astype(np.uint8), cv2.DIST_L2, 5,
                                                labelType=cv2.DIST_LABEL_PIXEL)
    palette = np.zeros((int(labels.max()) + 1, 3), dtype=np.uint8)
    palette[labels[seeds]] = rgba[..., :3][seeds]
    return palette, labels


def bleed_rgb(tile, padding):
    rgba = np.pad(np.asarray(tile), ((padding, padding), (padding, padding), (0, 0)))
    alpha = rgba[..., 3]
    palette, labels = nearest_rgb(rgba, alpha >= min(224, int(alpha.max())))
    transparent = alpha == 0
    rgba[..., :3][transparent] = palette[labels[transparent]]
    return Image.fromarray(rgba)


class Atlas:
    def __init__(self, out, limit, padding):
        self.out, self.limit, self.padding = out, limit, padding
        self.image = None
        self.pages, self.entries = [], {}
        self.x = self.y = self.row = self.used_width = 0

    def add(self, tile):
        signature = (tile.size, hashlib.sha256(tile.tobytes()).digest())
        if signature in self.entries:
            return self.entries[signature], True
        pad = self.padding
        width, height = tile.width + 2 * pad, tile.height + 2 * pad
        require(max(width, height) <= self.limit, "Frame plus padding exceeds atlas limit. Lower --scale or raise --max-atlas.")
        if self.x + width > self.limit:
            self.y += self.row
            self.x = self.row = 0
        if self.y + height > self.limit:
            self.flush()
        if self.image is None:
            self.image = Image.new("RGBA", (self.limit, self.limit))
        rect = [self.x + pad, self.y + pad, tile.width, tile.height]
        self.image.paste(bleed_rgb(tile, pad), (self.x, self.y))
        self.x += width
        self.row = max(self.row, height)
        self.used_width = max(self.used_width, self.x)
        entry = (len(self.pages), rect)
        self.entries[signature] = entry
        return entry, False

    def flush(self):
        if self.image is None:
            return
        name = f"atlas-{len(self.pages):02d}.png"
        width, height = self.used_width, self.y + self.row
        # A full row may have already advanced y before the page filled.
        self.image.crop((0, 0, width, height)).save(self.out / name)
        self.pages.append({"file": name, "width": width, "height": height})
        self.image = None
        self.x = self.y = self.row = self.used_width = 0


def thumbnail(image):
    return np.asarray(image.convert("RGBa").resize((112, 112), Image.Resampling.BOX), dtype=np.float32) / 255


def image_delta(a, b):
    visible = max(float(np.maximum(a[..., 3], b[..., 3]).sum()), 1e-6)
    return float(np.abs(a - b).sum() / (visible * 4))


def color_delta(a, b):
    shared = (a[..., 3] > 0.95) & (b[..., 3] > 0.95)
    if not shared.any():
        return None
    return float(np.abs(np.median(a[shared, :3] - b[shared, :3], axis=0)).max())


def alpha_report(image, bounds):
    rgba = np.asarray(image.crop(bounds))
    alpha = rgba[..., 3]
    visible = alpha > 0
    soft = visible & (alpha < 255)
    visible_count = int(visible.sum())
    # Flag unusually different semi-transparent RGB for visual review. Some painted details
    # and colored outlines will show up here even with a clean matte.
    edge = (alpha >= 32) & (alpha <= 192)
    opaque = alpha >= 224
    outliers = None
    if edge.any() and opaque.any():
        palette, labels = nearest_rgb(rgba, opaque)
        difference = np.abs(rgba[..., :3][edge].astype(np.int16) - palette[labels[edge]])
        outliers = round(float((difference.max(axis=1) > 96).mean()), 6)
    count, _, components, _ = cv2.connectedComponentsWithStats((alpha >= 96).astype(np.uint8), connectivity=8)
    threshold = max(6, visible_count / 1800)
    small = int((components[1:count, cv2.CC_STAT_AREA] <= threshold).sum())
    return {"touchesCanvasEdge": bounds[0] == 0 or bounds[1] == 0 or bounds[2] == image.width or bounds[3] == image.height,
            "softPixels": int(soft.sum()), "foregroundPixels": visible_count, "smallAlphaIslands": small,
            "edgeRgbOutlierRatio": outliers}


def review_canvas(image, pivot, index, duration):
    # Two values of neutral blue-grey reveal both light and dark edge spill.
    canvas = Image.new("RGBA", image.size, "#233442")
    canvas.paste("#ccd7dc", (image.width // 2, 0, image.width, image.height))
    canvas.alpha_composite(image)
    draw = ImageDraw.Draw(canvas)
    x, y = pivot
    draw.line((x - 6, y, x + 6, y), fill="#f39e55", width=1)
    draw.line((x, y - 6, x, y + 6), fill="#f39e55", width=1)
    draw.text((5, 5), f"{index:03d}  {duration / 1000:.1f} ms", fill="white", stroke_width=1, stroke_fill="#243241")
    return canvas.convert("RGB")


def write_contact(images, out):
    width, height = max(i.width for i in images), max(i.height for i in images)
    columns = min(5, len(images))
    sheet = Image.new("RGB", (columns * width, math.ceil(len(images) / columns) * height), "#22303c")
    for index, image in enumerate(images):
        sheet.paste(image, (index % columns * width, index // columns * height))
    sheet.save(out / "contact.jpg", quality=94, subsampling=0)


def clip_events(path, times):
    if path is None:
        return []
    events = []
    for entry in read_json(path):
        frame = integer(entry["frame"], "event frame")
        name = entry["name"]
        require(frame < len(times) and isinstance(name, str) and name.strip(), "Bad frame or event name")
        event = {"frame": frame, "timeMs": times[frame] / 1000, "name": name}
        if "data" in entry:
            event["data"] = entry["data"]
        events.append(event)
    return sorted(events, key=lambda event: event["frame"])


def prepare(source, args):
    destination = Path(args.out)
    require(destination.resolve() != source.path.parent, "Keep source and runtime exports in separate folders")
    require(not destination.exists() or (destination.is_dir() and not any(destination.iterdir())),
            "Use a fresh folder for a clip export")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".clip-", dir=destination.parent) as folder:
        staging = Path(folder) / "take"
        staging.mkdir()
        prepare_staged(source, args, staging)
        if destination.is_dir():
            destination.rmdir()
        staging.replace(destination)
    return destination / "clip.json"


def prepare_staged(source, args, out):
    size, pivot, anchor = args.size, args.pivot, args.anchor
    require(all(0 <= value <= bounds for value, bounds in zip(pivot, size)), "Pivot must be in registered canvas")
    require(math.isfinite(args.scale) and args.scale > 0, "Scale must be positive")
    require(1 <= args.padding <= 64 and max(size) <= 8192 and 32 <= args.max_atlas <= 8192,
            "Use padding 1–64 and atlas size 32–8192")
    require(all(value > 0 for value in size) and (args.anchor is not None) != (args.tracks is not None),
            "Supply positive canvas size and exactly one of --anchor or --tracks")
    require(not args.known_background or (args.masks and (args.key is not None or args.plate is not None)),
            "--known-background is only for decontaminating manual masks. Supply --masks and --key/--plate.")
    require(args.known_background or not (args.masks and (args.key is not None or args.plate is not None)),
            "To decontaminate supplied masks against a known background, also pass --known-background")
    require(0 <= args.refine_key <= 12 and (not args.refine_key or args.known_background)
            and (not args.hole or args.refine_key), "Use --refine-key 1–12 with --known-background and optional --hole seeds")
    matte = Matte((source.width, source.height), args.masks, args.key, args.plate, args.threshold,
                  args.refine_key, args.hole or ())
    tracks = load_tracks(args.tracks, source) if args.tracks else None
    if tracks:
        require(args.ground in tracks["points"], f"Joint is missing from tracks: {args.ground}")
        ground = tracks["points"][args.ground]
    else:
        ground = [{"xy": anchor, "method": "fixed"}] * len(source.files)
    require(all(0 <= x <= source.width and 0 <= y <= source.height for x, y in (p["xy"] for p in ground)),
            "Source ground anchor is outside source canvas")
    events = clip_events(args.events, source.times)
    if args.review:
        (out / "review").mkdir(exist_ok=True)
    atlas = Atlas(out, args.max_atlas, args.padding)
    frames, reports, contact, previews, preview_times = [], [], [], [], []
    count = len(source.files)
    sample_indices = {round(i * (count - 1) / 19) for i in range(20)}
    elapsed_preview = 0
    review_width, review_height = 320, 420
    review_scale = min(review_width / size[0], review_height / size[1], 1)
    review_pixels = max(1, round(size[0] * review_scale) * round(size[1] * review_scale))
    animated_review = args.review and count * review_pixels <= 24_000_000
    a0 = np.asarray(ground[0]["xy"])
    first = previous = None
    for index, (file, sample) in enumerate(zip(source.files, ground)):
        image = matte.apply(source.image(index), file.name)
        source_bounds = image.getchannel("A").getbbox()
        require(source_bounds, f"Frame {index} has no visible foreground after matting")
        image = register(image, size, sample["xy"], pivot, args.scale)
        bounds = image.getchannel("A").getbbox()
        require(bounds, f"Frame {index} is empty after registration. Check the anchor and canvas.")
        (page, rect), duplicate = atlas.add(image.crop(bounds))
        duration = source.durations[index]
        frames.append({"page": page, "rect": rect, "offset": list(bounds[:2]), "durationMs": duration / 1000})
        thumb = thumbnail(image)
        if first is None:
            first = thumb
        report = alpha_report(image, bounds)
        report.update({"frame": index, "groundSourcePx": sample["xy"], "groundMethod": sample.get("method", "edited"),
                       "appliedShiftPx": [round(p - s * args.scale, 4) for p, s in zip(pivot, sample["xy"])],
                       "driftSourcePx": round(float(np.linalg.norm(a0 - sample["xy"])), 4),
                       "storedDuplicate": duplicate,
                       "adjacentDelta": round(image_delta(previous, thumb), 6) if previous is not None else None,
                       "adjacentColorDelta": color_delta(previous, thumb) if previous is not None else None,
                       "touchesSourceEdge": (source_bounds[0] == 0 or source_bounds[1] == 0
                                             or source_bounds[2] == source.width or source_bounds[3] == source.height)})
        report["nearDuplicatePrevious"] = report["adjacentDelta"] is not None and report["adjacentDelta"] <= 0.003
        previous = thumb
        reports.append(report)
        if index in sample_indices:
            preview = review_canvas(image, pivot, index, duration)
            preview.thumbnail((290, 350), Image.Resampling.LANCZOS)
            contact.append(preview)
        if args.review:
            image.save(out / "review" / file.name)
        if animated_review:
            image.thumbnail((review_width, review_height), Image.Resampling.LANCZOS)
            end = round((source.times[index] + duration) / 1000)
            if end > elapsed_preview:
                previews.append(image)
                preview_times.append(end - elapsed_preview)
                elapsed_preview = end
    atlas.flush()
    clip = {"format": CLIP_FORMAT, "version": 1, "name": args.name, "direction": args.direction,
            "loop": args.loop, "width": size[0], "height": size[1], "pivot": list(pivot),
            "padding": args.padding, "durationMs": sum(source.durations) / 1000,
            "atlases": atlas.pages, "frames": frames, "events": events}
    write_json(out / "clip.json", clip)
    validate(out / "clip.json")
    write_contact(contact, out)
    if previews:
        previews[0].save(out / "preview.webp", save_all=True, append_images=previews[1:],
                         duration=preview_times, loop=0 if args.loop else 1, lossless=True)
    transitions = [r["adjacentDelta"] for r in reports if r["adjacentDelta"] is not None and not r["nearDuplicatePrevious"]]
    seam = image_delta(first, previous) if args.loop and count > 1 else None
    median = float(np.median(transitions)) if transitions else None
    manual_reviews = []
    color_changes = [r["adjacentColorDelta"] for r in reports if r["adjacentColorDelta"] is not None]
    typical_color = float(np.median(color_changes)) if color_changes else 0
    for frame in reports:
        reasons = []
        if frame["touchesCanvasEdge"] or frame["touchesSourceEdge"]:
            reasons.append("frame-edge")
        if frame["groundMethod"] in ("review", "flow.one-way"):
            reasons.append("ground-track")
        if frame["smallAlphaIslands"]:
            reasons.append("tiny-alpha-islands")
        if (frame["edgeRgbOutlierRatio"] or 0) > 0.1:
            reasons.append("edge-color")
        if median and (frame["adjacentDelta"] or 0) > max(0.03, median * 3):
            reasons.append("pose-jump")
        if (frame["adjacentColorDelta"] or 0) > max(0.04, typical_color * 4):
            reasons.append("color-jump")
        frame["reviewReasons"] = reasons
        if reasons:
            manual_reviews.append(frame["frame"])
    write_json(out / "quality.json", {"sourceId": source.identity, "frames": reports,
                                      "groundMethods": dict(Counter(r["groundMethod"] for r in reports)),
                                      "maximumSourceDriftPx": max(r["driftSourcePx"] for r in reports),
                                      "reviewFrames": manual_reviews, "animatedReviewWritten": bool(previews),
                                      "loopSeamDelta": seam,
                                      "medianMovingFrameDelta": median,
                                      "loopSeamOverMedian": round(seam / median, 5) if seam is not None and median else None})
    return out / "clip.json"


def validate(path):
    path = Path(path).resolve()
    clip = read_json(path)
    require(clip.get("format") == CLIP_FORMAT and clip.get("version") == 1, "Expected a version 1 motion clip")
    require(type(clip["loop"]) is bool and all(isinstance(clip[key], str) and clip[key].strip()
                                              for key in ("name", "direction")), "Invalid clip name, direction or loop")
    width, height = (integer(clip[axis], axis, 1) for axis in ("width", "height"))
    pivot = pixel_pair(clip["pivot"], "pivot")
    require(0 <= pivot[0] <= width and 0 <= pivot[1] <= height, "Clip pivot outside registered canvas")
    padding = integer(clip["padding"], "padding", 1)
    require(bool(clip["atlases"]) and bool(clip["frames"]), "A clip requires atlases and frames")
    dimensions = [(integer(entry["width"], "atlas width", 1), integer(entry["height"], "atlas height", 1)) for entry in clip["atlases"]]
    rectangles = [set() for _ in dimensions]
    elapsed, times = 0, []
    for frame in clip["frames"]:
        page = integer(frame["page"], "atlas page")
        require(page < len(dimensions), "Atlas page does not exist")
        x, y, w, h = (integer(value, "rect coordinate") for value in frame["rect"])
        left, top = (integer(value, "offset") for value in frame["offset"])
        aw, ah = dimensions[page]
        require(w > 0 and h > 0 and x >= padding and y >= padding
                and x + w + padding <= aw and y + h + padding <= ah, "Sprite rect or gutter outside atlas")
        require(left + w <= width and top + h <= height, "Trimmed frame outside registered canvas")
        rectangles[page].add((x, y, w, h))
        time = frame["durationMs"]
        require(type(time) in (float, int) and math.isfinite(time) and time > 0, "Bad frame duration")
        times.append(elapsed)
        elapsed += time
    require(type(clip["durationMs"]) in (float, int) and math.isclose(clip["durationMs"], elapsed, abs_tol=0.000001),
            "Clip duration disagrees with frame durations")
    for index, entry in enumerate(clip["atlases"]):
        with Image.open(local_file(path.parent, entry["file"])) as image:
            require(image.format == "PNG" and image.mode == "RGBA" and image.size == dimensions[index],
                    f"Wrong atlas format or dimensions: {entry['file']}")
            alpha = np.asarray(image.getchannel("A"))
            occupied = np.zeros(alpha.shape, dtype=np.bool_)
            for x, y, w, h in sorted(rectangles[index]):
                padded = np.s_[y - padding:y + h + padding, x - padding:x + w + padding]
                rect = alpha[y:y + h, x:x + w]
                require(not occupied[padded].any(), "Atlas rectangles or gutters overlap")
                require(rect.any(), "Atlas frame has no visible pixels")
                require(np.count_nonzero(alpha[padded]) == np.count_nonzero(rect), "Atlas gutter contains visible pixels")
                occupied[padded] = True
            require(rectangles[index] and not (alpha[~occupied] > 0).any(), "Unused page or pixels outside registered tiles")
    for event in clip["events"]:
        frame = integer(event["frame"], "event frame")
        require(frame < len(times) and type(event["timeMs"]) in (float, int)
                and math.isclose(event["timeMs"], times[frame], abs_tol=0.000001)
                and isinstance(event["name"], str) and event["name"].strip(), "Event is outside clip timing")
    return clip
