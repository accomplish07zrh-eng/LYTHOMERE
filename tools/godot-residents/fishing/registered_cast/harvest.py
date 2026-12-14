"""Render hand-held produce on the R3 pose. All coordinates are master pixels until tile()."""

from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
import cv2
import numpy as np
from PIL import Image

import bake
import field_props
import field_effects
import fieldwork
from .angles import tilt_for
from .eyes import face, eyes
from .poses import registration, tile

ACTION = "farm-harvest"


@dataclass(frozen=True)
class Produce:
    ink: np.ndarray
    grab: tuple
    scale: float

    @classmethod
    def load(cls, path, grab, scale):
        with Image.open(path) as im:
            if im.size != (192, 160) or im.mode != "RGBA" or im.getpixel(grab)[3] == 0:
                raise ValueError(
                    f"Expected 192 x 160 RGBA with visible grip at {grab}: {path}"
                )
            return cls(np.asarray(im.convert("RGBa")), grab, scale)

    def draw(self, paint, palm, angle, size, facing):
        # Mirror the whole local axis. The knot must map to the palm even at peak tilt.
        m = cv2.getRotationMatrix2D((0, 0), -np.degrees(angle), size * self.scale)
        m[0] *= facing
        m[:, 2] = np.asarray(palm) - paint.offset - m[:, :2] @ self.grab
        pixels = cv2.warpAffine(
            self.ink, m * field_props._SUPERSAMPLE, paint.image.size
        )
        paint.image.alpha_composite(
            Image.frombytes("RGBa", paint.image.size, pixels.tobytes()).convert("RGBA")
        )
        return m @ (*self.grab, 1) + paint.offset


def active_frames(path, clip):
    """Read just the current atlas page, checking its content against the active index."""
    last = None
    for f in clip["frames"]:
        if last != f["page"]:
            last = f["page"]
            info = clip["atlases"][last]
            page = path.parent / info["file"]
            raw = page.read_bytes()
            if sha256(raw).hexdigest() != info["sha256"]:
                raise ValueError(f"Atlas hash mismatch: {page}")
            with Image.open(BytesIO(raw)) as image:
                atlas = image.convert("RGBA")
        x, y, w, h = f["rect"]
        full = Image.new("RGBA", clip["canvas"])
        full.paste(atlas.crop((x, y, x + w, y + h)), f["offset"])
        yield full


def changed(before, after):
    a, b = np.asarray(before), np.asarray(after)
    return (a != b).any(axis=2) & ((a[..., 3] != 0) | (b[..., 3] != 0))


def pixels(im):
    rgba = np.array(im)
    rgba[rgba[..., 3] == 0] = 0
    return sha256(rgba.tobytes()).hexdigest()


class Lift:
    """Share the registered body and soil contact across all crops of one frame."""

    def __init__(self, art, style, frame, anchor, points):
        self.art = art
        self.frame = frame
        pose, breath, blink, pitch = fieldwork._pose(art, ACTION, frame, style)
        self.body, self.grip, _ = art.body_pose(pose, breath, blink)
        self.angle = fieldwork._angle(pitch, style)
        self.size = art.height / 340 * (0.93 if art.seated else 1.0)
        self.facing = (-1 if art.lateral < 0 else 1) if art.lateral else art.sign
        self.eye_mask = eyes(art, points, pose, breath, True)
        self.anchor = anchor
        self.palm = (
            anchor
            if frame < fieldwork._CROP_GRASP
            else np.asarray(self.grip) + art.origin
        )
        # Same contact plane and particle curve as fieldwork._harvest. No global brush replacement.
        pivot_y = art.pivot[1] + art.height * (
            0.047 * art.depth - (0.095 if art.seated else 0.0)
        )
        self.ground = np.clip(
            pivot_y, anchor[1] + 19 * self.size, anchor[1] + 66 * self.size
        )

    def render(self, prop=None, tilt=0.0):
        x, y = self.anchor
        paint = field_props.Paint(
            (self.palm, (x, self.ground)), self.art.height * 0.245
        )
        if prop is None:
            field_props.radish(
                paint,
                self.palm,
                self.angle,
                self.size,
                self.facing,
                (self.ground - y) / self.size,
            )
            grip = self.palm
        else:
            grip = prop.draw(
                paint, self.palm, self.angle + tilt, self.size, self.facing
            )
        field_effects.soil(
            paint,
            (x + 4 * self.size * self.facing, self.ground),
            (self.frame - fieldwork._ROOT_PULL) / 5.1,
            self.size * 0.69,
            self.facing,
            0.75,
        )
        layer, offset = paint.layer(ground=self.ground)
        image = self.art.finish(self.body, self.grip, layer, offset)
        return tile(image, tuple(n // 2 for n in self.art.canvas)), grip

    def eye_overlap(self, base, image):
        # Atlas bleed stores arbitrary RGB in fully transparent texels. Compare
        # premultiplied pixels, just as the visible composite does.
        diff = np.abs(
            np.asarray(image.convert("RGBa"))[self.eye_mask].astype(np.int16)
            - np.asarray(base.convert("RGBa"))[self.eye_mask]
        )
        return int((diff.max(1) > 35).sum())


def frames(plates, actor, direction, path, clip):
    """Refuse a mismatched master instead of returning a patch that overwrites the body."""
    art = plates.corrected(actor, ACTION, direction)
    art.work_action = ACTION
    style = bake.STYLES[actor]
    holds = [f["duration_ms"] for f in clip["frames"]]
    if (clip["character_id"], clip["action"], clip["direction"]) != (
        actor,
        ACTION,
        direction,
    ) or clip["events"] != fieldwork.events(ACTION, holds):
        raise ValueError(f"Unexpected identity or harvest cues: {path}")
    if (
        not np.allclose(art.pivot / 2, clip["pivot"])
        or abs(art.ppm / 2 - clip["pixels_per_metre"]) > 1e-6
        or list(np.array(art.canvas) // 2) != clip["canvas"]
        or len(clip["frames"]) != fieldwork.ACTIONS[ACTION][0]
    ):
        raise ValueError(f"Unregistered harvest clip: {path}")
    points = face(art)
    if not direction.startswith("back") and not points:
        raise ValueError(f"No visible eye landmarks for {actor}/{direction}")
    with registration(art):
        anchor, _ = fieldwork._palm_at(art, ACTION, fieldwork._CROP_GRASP, style)
        for i, base in enumerate(active_frames(path, clip)):
            lift = Lift(art, style, i, anchor, points)
            check, _ = lift.render()
            drift = int(changed(base, check).sum())
            if drift:
                raise ValueError(
                    f"Base differs by {drift} visible pixels at {actor}/{direction}/{i}. Check the active corrected plates and R3 sources."
                )
            yield base, lift


def variants(plates, actor, direction, path, props, *, audit=False):
    clip = json.loads(path.read_bytes())
    parts = {name: [] for name in props}
    report = {name: [] for name in props}
    for base, lift in frames(plates, actor, direction, path, clip):
        i = lift.frame
        for name, prop in props.items():
            tilt = tilt_for(name, actor, direction, i)
            image, grip = lift.render(prop, tilt)
            error = float(np.linalg.norm(grip - lift.palm))
            if error > 1e-6:
                raise ValueError(f"{actor}/{direction} {name} lost grip on frame {i}")
            box = Image.fromarray(changed(base, image)).getbbox()
            if not box:
                x, y = clip["frames"][i]["offset"]
                box = (x, y, x + 1, y + 1)
            parts[name].append((box[:2], image.crop(box)))
            if audit:
                report[name].append(
                    {
                        "i": i,
                        "tilt": round(float(np.rad2deg(tilt)), 3),
                        "palm": (lift.palm / 2).tolist(),
                        "grip_error": error / 2,
                        "eye": lift.eye_overlap(base, image),
                        "rgba": pixels(image),
                        "base": pixels(base),
                    }
                )
    return clip, parts, report
