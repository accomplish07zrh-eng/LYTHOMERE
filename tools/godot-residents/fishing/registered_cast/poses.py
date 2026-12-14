"""Load authorized R3 paintings and reproduce the active registered motion curves."""

from contextlib import contextmanager
from pathlib import Path
import json
from PIL import Image
import bake
import fieldwork
from . import WHEEL, FARM, FISH, detail, cloth
from .chair_water import WATER, chair

# The revised action groups use the later reach curve. Other rear views
# predate that change, including the clips with separated cuffs.
REVISED = {
    ("grok", "farm-harvest", "front-left"),
    (WHEEL, "farm-harvest", "right"),
    (WHEEL, "farm-water", "right"),
    ("mistral", "farm-harvest", "back"),
}


class Plates:
    def __init__(self, master, godot):
        self.master = Path(master)
        self.godot = Path(godot)

    def view(self, actor, direction, joints=None):
        if joints is None:
            anchor = Path(__file__).resolve().parents[1] / "anchors" / f"{actor}.json"
            joints = json.loads(anchor.read_bytes())[direction]
        return bake.PaintedView(self.master, self.godot, actor, direction, joints)

    def corrected(self, actor, action, direction):
        return corrected(self.view, self.master, actor, action, direction)


# Early field poses in the town did not yet add reach in rear views.
# Keep the grip registered to those plates. Revised harvest sidecars are
# rebuilt separately at their actual new grip.
@contextmanager
def registration(art):
    fn = fieldwork._pose

    def registered(subject, k, i, style):
        # The archived implement donor and the corrected body share a view.
        if (subject.actor, subject.view) != (art.actor, art.view):
            return fn(subject, k, i, style)
        pose, b, c, f = fn(subject, k, i, style)
        if k in FARM[1:] and (art.actor, k, art.view) not in REVISED:
            pose[2] -= (
                max(0.0, -0.52 - art.depth) * 0.22 * (0.87 if art.seated else 1.0)
            )
        return pose, b, c, f

    fieldwork._pose = registered
    try:
        yield
    finally:
        fieldwork._pose = fn


def separate_clothing(a, k, d):
    return (a, d) in detail.CUFF and (
        k in (FARM[0], FARM[3]) or (k in FISH and a in ("grok", "qwen"))
    )


def corrected(view, master, a, k, d):
    if a == WHEEL and (d != "right" or k not in FARM[2:]):
        return chair(view, master, d, k)
    art = view(a, d)
    if separate_clothing(a, k, d):
        cloth.rear(art, view)
    if a == "mistral" and d == "back" and k in FISH:
        detail.rear_cuff(art, view)
    if detail.use_pole(a, k, d):
        art.rod_pass = detail.pole
    return art


def targets(dirs):
    for d in dirs:
        for k in FISH + FARM:
            if d == "right" and k in FARM[2:]:
                continue
            yield WHEEL, k, d
    for a, d in WATER:
        if a != WHEEL:
            yield a, FARM[2], d
    yield from detail.extra_targets()
    for a, d in detail.CUFF:
        for k in FISH + FARM:
            if separate_clothing(a, k, d):
                yield a, k, d


def render(art, k, i):
    art.work_action = k
    style = bake.STYLES[art.actor]
    if k in FISH:
        pose, breath, duration = bake.sample(k, i, style)
        if art.actor == "mistral" and art.view == "back":
            pose = pose.copy()
            pose[2] += 0.045
            pose[3] += 0.029
        blink = {13: 0.25, 14: 1.0, 15: 0.28}.get(i, 0) if k == FISH[1] else 0
        if hasattr(art, "rod_pass"):
            img, tip, _, _ = art.rod_pass(art, k, i, pose, breath, blink)
        else:
            img, tip = art.pose(pose, breath, blink)
        return img, duration, tip
    img, duration = fieldwork.sample_frame(art, k, i, style)
    return img, duration, None


def tile(img, canvas):
    box = img.getbbox()
    im, pos = bake.registered_tile(img.crop(box), box[:2], img.size, 2)
    out = Image.new("RGBA", canvas)
    out.paste(im, pos)
    return out
