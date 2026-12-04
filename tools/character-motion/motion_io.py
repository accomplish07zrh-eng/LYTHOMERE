"""Source frames and their original presentation times."""

from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image, ImageOps


SOURCE_FORMAT = "lythomere.motion.source"
TRACK_FORMAT = "lythomere.motion.tracks"
CLIP_FORMAT = "lythomere.motion.clip"
IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp", ".ora"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, value):
    Path(path).write_text(
        json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def pixel_pair(value, name):
    require(isinstance(value, list) and len(value) == 2, f"{name} needs two numbers")
    require(all(type(n) in (float, int) and math.isfinite(n) for n in value),
            f"{name} needs two finite numbers")
    return value


def integer(value, name, minimum=0):
    require(type(value) is int and value >= minimum, f"{name} must be an integer >= {minimum}")
    return value


def local_file(base, name):
    require(isinstance(name, str) and name and not Path(name).is_absolute(),
            f"Expected a relative file path, got {name!r}")
    path = (base / name).resolve()
    require(path.is_relative_to(base.resolve()), f"Path leaves its package: {name}")
    return path


def open_rgba(path):
    with Image.open(path) as image:
        return ImageOps.exif_transpose(image).convert("RGBA")


def load_openraster(path):
    from io import BytesIO

    with ZipFile(path) as archive:
        with Image.open(BytesIO(archive.read("mergedimage.png"))) as image:
            return image.convert("RGBA")


@dataclass(frozen=True)
class Source:
    path: Path
    width: int
    height: int
    files: list[Path]
    times: list[int]
    durations: list[int]
    identity: str

    def image(self, index):
        image = open_rgba(self.files[index])
        require(image.size == (self.width, self.height), f"Wrong source frame size: {self.files[index]}")
        return image


def load_source(path):
    path = Path(path).resolve()
    data = read_json(path)
    require(data.get("format") == SOURCE_FORMAT and data.get("version") == 1,
            "Expected a version 1 source manifest. Run extract first.")
    width = integer(data["width"], "source width", 1)
    height = integer(data["height"], "source height", 1)
    files, times, durations = [], [], []
    elapsed = 0
    for entry in data["frames"]:
        duration = integer(entry["durationUs"], "frame duration in microseconds", 1)
        require(entry["timeUs"] == elapsed, "Source timestamps must be contiguous")
        file = local_file(path.parent, entry["file"])
        require(file.is_file(), f"Missing source frame: {file}")
        require(hashlib.sha256(file.read_bytes()).hexdigest() == entry["sha256"],
                f"Source frame has changed. Extract again: {file}")
        files.append(file)
        times.append(elapsed)
        durations.append(duration)
        elapsed += duration
    require(bool(files), "Source has no frames")
    identity = hashlib.sha256(path.read_bytes()).hexdigest()
    return Source(path, width, height, files, times, durations, identity)


def image_paths(directory):
    def natural_key(path):
        parts = re.split(r"(\d+)", path.name.casefold())
        return tuple(int(part) if index % 2 else part for index, part in enumerate(parts)), path.name

    return sorted(
        (file for file in Path(directory).iterdir() if file.is_file() and file.suffix.lower() in IMAGE_TYPES),
        key=natural_key,
    )


def load_images(path, fps):
    require(fps is not None and fps > 0, "Image input requires --fps, e.g. --fps 24000/1001")
    paths = image_paths(path) if path.is_dir() else [path]
    step = Fraction(1_000_000, 1) / fps
    for index, file in enumerate(paths):
        time = round(index * step)
        duration = round((index + 1) * step) - time
        image = load_openraster(file) if file.suffix.lower() == ".ora" else open_rgba(file)
        yield image, time, duration


def video_rotation(stream, frame):
    if hasattr(frame, "rotation"):
        angle = frame.rotation
    else:
        angle = int(stream.metadata.get("rotate", 0))
    angle %= 360
    require(angle in (0, 90, 180, 270), f"Unsupported video rotation: {angle}")
    return getattr(Image.Transpose, f"ROTATE_{angle}") if angle else None


def load_video(path):
    import av  # Video support is only needed by extract.

    with av.open(str(path)) as container:
        require(bool(container.streams.video), "Input has no video stream")
        stream = container.streams.video[0]
        default = (
            round(1_000_000 / stream.average_rate) if stream.average_rate else None
        )
        previous, origin, last_step = None, None, None
        for frame in container.decode(stream):
            if frame.pts is not None and frame.time_base is not None:
                timestamp = round(frame.pts * frame.time_base * 1_000_000)
                if origin is None:
                    origin = timestamp - (previous[1] + (previous[2] or default or 0) if previous else 0)
                time = timestamp - origin
            else:
                require(previous is None or previous[2] or default,
                        "Missing video timestamps and rate. Export time-coded frames from the editor.")
                time = 0 if previous is None else previous[1] + (previous[2] or default)
            duration = round(frame.duration * frame.time_base * 1_000_000) if frame.duration and frame.time_base else None
            if previous:
                last_step = time - previous[1]
                require(last_step > 0, "Video presentation timestamps are not strictly increasing")
                yield previous[0], previous[1], last_step
            image = frame.to_image() if frame.format.name == "rgb24" else Image.fromarray(frame.to_ndarray(format="rgba"))
            rotation = video_rotation(stream, frame)
            if rotation is not None:
                image = image.transpose(rotation)
            previous = (image, time, duration)
        if previous:
            duration = previous[2] or last_step or default
            require(duration is not None, "Cannot infer the last frame duration")
            yield previous[0], previous[1], duration


def write_source(frames, out):
    """Write frames from a stream of (Pillow image, timeUs, durationUs) tuples."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    require(not (out / "source.json").exists() and not (out / "frames").exists(),
            "Use a fresh output folder for source frames")
    with TemporaryDirectory(prefix=".source-", dir=out) as folder:
        staging = Path(folder)
        (staging / "frames").mkdir()
        entries, canvas, elapsed = [], None, 0
        for index, (image, time, duration) in enumerate(frames):
            require(duration > 0 and time == elapsed, "Source frames need positive, contiguous durations")
            if canvas is None:
                canvas = image.size
            require(image.size == canvas, "All source frames must have the same size")
            name = f"frames/{index:06d}.png"
            frame_path = staging / name
            image.save(frame_path)
            entries.append({"file": name, "timeUs": time, "durationUs": duration,
                            "sha256": hashlib.sha256(frame_path.read_bytes()).hexdigest()})
            elapsed += duration
        require(bool(entries), "Input contains no frames")
        write_json(staging / "source.json", {"format": SOURCE_FORMAT, "version": 1,
                   "width": canvas[0], "height": canvas[1], "frames": entries})
        (staging / "frames").replace(out / "frames")
        (staging / "source.json").replace(out / "source.json")
    return out / "source.json"


def extract(path, out, fps=None, crop=None):
    path, out = Path(path), Path(out)
    require(path.exists(), f"Missing input: {path}")
    require(path.resolve() != out.resolve(), "Use a different folder for extracted frames")
    is_images = path.is_dir() or path.suffix.lower() in IMAGE_TYPES
    if not is_images:
        require(fps is None, "Video preserves presentation times. --fps is for image sequences.")
    frames = load_images(path, fps) if is_images else load_video(path)

    def cropped():
        left, top, right, bottom = crop
        for image, time, duration in frames:
            require(0 <= left < right <= image.width and 0 <= top < bottom <= image.height,
                    "Crop is outside the source image")
            yield image.crop(crop), time, duration

    return write_source(cropped() if crop is not None else frames, out)
