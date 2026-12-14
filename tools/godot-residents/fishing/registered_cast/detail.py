"""Painted-sleeve outlines and face clearance, in full-resolution plate pixels."""

import cv2
import numpy as np
from PIL import Image

import painting
from . import FISH

# The rear diagonals have the same attachment error as the historical skirt
# defect. Coordinates are relative to each painting's *own* palm. Nothing is
# rescaled, relabelled or retimed in the runtime clip.
CUFF = {
    ("mistral", "back-left"): [
        (-15, -3),
        (-11, -2),
        (-3, -6),
        (-1, -9),
        (-2, -14),
        (4, -15),
        (6, -18),
        (5, -23),
        (4, -28),
        (6, -32),
        (11, -34),
        (19, -38),
        (14, -30),
        (16, -20),
        (21, -11),
        (24, -6),
        (20, -4),
        (20, 6),
        (14, 4),
        (12, 2),
        (7, 4),
        (0, 7),
        (-6, 6),
        (-13, 4),
    ],
    ("mistral", "back-right"): [
        (12, -3),
        (8, -3),
        (0, -7),
        (-2, -9),
        (1, -13),
        (-4, -14),
        (-8, -16),
        (-6, -21),
        (-6, -28),
        (-9, -32),
        (-20, -38),
        (-27, -40),
        (-20, -31),
        (-18, -20),
        (-24, -11),
        (-22, -6),
        (-24, -5),
        (-23, 6),
        (-18, 5),
        (-14, 3),
        (-6, 6),
        (3, 7),
        (9, 5),
    ],
    ("grok", "back-left"): [
        (-19, -50),
        (-11, -43),
        (-8, -36),
        (-4, -26),
        (0, -20),
        (1, -16),
        (4, -10),
        (0, -7),
        (3, -4),
        (4, 3),
        (2, 6),
        (-2, 3),
        (-6, -2),
        (-8, -6),
        (-11, -15),
        (-14, -29),
    ],
    ("grok", "back-right"): [
        (-28, -52),
        (-20, -55),
        (-13, -48),
        (-10, -37),
        (-9, -30),
        (-4, -27),
        (3, -24),
        (8, -22),
        (6, -15),
        (4, -10),
        (2, -7),
        (7, -6),
        (9, 0),
        (6, 7),
        (0, 6),
        (-2, 4),
        (-4, 7),
        (-7, 6),
        (-7, 2),
        (-9, -4),
        (-10, -8),
        (-16, -6),
        (-19, -21),
        (-21, -35),
    ],
    ("gemini", "back-left"): [
        (9, -51),
        (17, -59),
        (26, -62),
        (32, -55),
        (32, -41),
        (30, -31),
        (27, -25),
        (22, -11),
        (19, -8),
        (16, -5),
        (13, 0),
        (10, 2),
        (7, 5),
        (3, 8),
        (-4, 6),
        (-9, 4),
        (-10, 0),
        (-7, -7),
        (-9, -11),
        (-6, -17),
        (-7, -22),
        (-7, -28),
        (-1, -33),
        (4, -38),
    ],
    ("gemini", "back-right"): [
        (-11, -51),
        (-17, -59),
        (-26, -62),
        (-31, -55),
        (-31, -43),
        (-28, -31),
        (-24, -20),
        (-22, -12),
        (-18, -9),
        (-14, -3),
        (-11, 2),
        (-4, 6),
        (0, 8),
        (6, 6),
        (10, 1),
        (9, -6),
        (8, -8),
        (9, -12),
        (7, -18),
        (8, -24),
        (6, -29),
        (1, -33),
        (-5, -38),
    ],
    ("qwen", "back-left"): [
        (21, -40),
        (27, -42),
        (38, -35),
        (42, -30),
        (39, -20),
        (37, -10),
        (33, -1),
        (30, 8),
        (28, 11),
        (21, 10),
        (10, 3),
        (4, 6),
        (-4, 7),
        (-9, 3),
        (-9, -4),
        (-6, -8),
        (-2, -8),
        (-6, -12),
        (0, -18),
        (8, -22),
        (10, -32),
    ],
    ("qwen", "back-right"): [
        (-24, -41),
        (-33, -37),
        (-42, -32),
        (-43, -25),
        (-37, -15),
        (-33, -5),
        (-31, 6),
        (-29, 12),
        (-25, 14),
        (-19, 11),
        (-11, 7),
        (-8, 4),
        (-2, 7),
        (5, 8),
        (9, 4),
        (9, -2),
        (7, -6),
        (3, -7),
        (4, -10),
        (2, -13),
        (-5, -19),
        (-10, -25),
        (-14, -33),
    ],
}


def lace(view):
    donor = view("mistral", "back-left")
    off = np.rint(donor.joints[2]).astype(int)
    box = (off[0] - 18, off[1] - 20, off[0] + 23, off[1] + 9)
    patch = donor.paint[box[1] : box[3], box[0] : box[2]].copy()
    y, x = np.indices(patch.shape[:2])
    x = x - 18
    y = y - 20
    mask = np.zeros(patch.shape[:2], np.uint8)
    cv2.fillPoly(
        mask,
        [np.array(CUFF["mistral", "back-left"], np.int32) + (18, 20)],
        255,
        lineType=cv2.LINE_AA,
    )
    fade = (
        painting.smooth((18 - x) / 8)
        * painting.smooth((y + 20) / 8)
        * painting.smooth((x + 15) / 4)
    )
    layer = np.rint(patch * (fade * mask / 255)[:, :, None]).astype(np.uint8)
    return layer


def rear_cuff(art, view):
    layer = lace(view)
    # The original back grip is a tiny, dark palm partly occluded by the basket.
    # Recover the rider's own hand and lace from the adjacent painted turn.
    fn = art.body_pose

    def pose(p, b, blink):
        body, g, s = fn(p, b, blink)
        mat = cv2.getRotationMatrix2D((18.0, 20.0), -11, 0.84)
        mat[:, 2] += g - [18, 20]
        sleeve = cv2.warpAffine(layer, mat, art.size)
        body.alpha_composite(
            Image.frombytes("RGBa", art.size, sleeve.tobytes()).convert("RGBA")
        )
        return body, g, s

    art.body_pose = pose


# Confirmed profile views. Follow the existing shoulder occlusion rule over
# the whole raised arc, not just beyond the original 86 degree cutoff.
PROFILE = {
    "claude": ("left",),
    "doubao": ("left", "right"),
    "gemini": ("left", "right"),
    "glm": ("left", "right"),
    "gpt": ("right",),
    "grok": ("left", "right"),
    "kimi": ("left", "right"),
    "minimax": ("left", "right"),
    "mistral": ("left",),
    "qwen": ("left", "right"),
    "wenxin": ("right",),
    "whale-maid": ("left", "right"),
}
# Mid-rod flex at the line of the eyes. Endpoints (events and fingers) are
# invariant. A small counter-lean makes room for foreshortened tip projections.
# Each value: (mid-rod dx, dy, head dx, dy), indexed by movement keyframe.
DIAGONAL = {
    ("claude", "front-right"): {
        "cast": {9: (20, 0, -16, 0)},
        "reel": {5: (-8, -21, 0, 8)},
    },
    ("gemini", "front-right"): {"cast": {9: (13, 0, -7, 0)}},
    ("glm", "front-right"): {"cast": {9: (14, 0, -11, 0)}},
    ("doubao", "front-right"): {
        "cast": {0: (11, 0, -17, 0), 1: (0, 0, -3, 0), 2: (0, 0, 0, 0)},
        "reel": {
            6: (0, -24, 0, 5),
            9: (0, 0, 0, 0),
            12: (0, 0, 0, 0),
            14: (8, 0, -14, 0),
            15: (11, 0, -17, 0),
        },
    },
    ("doubao", "front-left"): {
        "cast": {0: (-9, 0, 17, 0)},
        "reel": {
            6: (0, -26, 0, 8),
            9: (0, 0, 0, 0),
            12: (0, 0, 0, 0),
            14: (-8, 0, 14, 0),
            15: (-9, 0, 17, 0),
        },
    },
    ("gpt", "front-right"): {
        "cast": {0: (-17, 0, 0, 0)},
        "reel": {13: (-22, 0, 0, 0), 15: (-17, 0, 0, 0)},
    },
    ("grok", "front-right"): {
        "cast": {0: (-13, 0, 0, 0)},
        "reel": {13: (-25, 0, 0, 0), 15: (-13, 0, 0, 0)},
    },
    ("glm", "front-left"): {"reel": {13: (13, 0, 0, 0)}},
    ("mistral", "front-left"): {
        "cast": {0: (20, 0, 0, 0), 3: (0, 0, 0, 0), 6: (0, 0, 0, 0), 8: (18, 0, 0, 0)},
        "reel": {
            10: (5, 0, 0, 0),
            13: (31, 0, 0, 0),
            14: (33, 0, 0, 0),
            15: (20, 0, 0, 0),
        },
    },
    ("qwen", "front-left"): {
        "cast": {0: (20, 0, 0, 0), 3: (0, 0, 0, 0), 6: (0, 0, 0, 0), 8: (25, 0, 0, 0)},
        "reel": {
            6: (0, -8, 0, 0),
            8: (0, 0, 0, 0),
            10: (13, 0, 0, 0),
            13: (27, 0, 0, 0),
            14: (28, 0, 0, 0),
            15: (20, 0, 0, 0),
        },
    },
    ("whale-maid", "front-right"): {"reel": {13: (-15, 0, 0, 0)}},
    ("whale-maid", "front-left"): {"reel": {13: (17, 0, 0, 0), 14: (18, 0, 0, 0)}},
}


def profile(a, d):
    return d in PROFILE.get(a, ())


def accent(a, k, d, i):
    cues = DIAGONAL.get((a, d), {}).get(k.split("-")[-1], {})
    if not cues:
        return np.zeros(4)
    xs = sorted(cues)
    j = max(xs[0], min(i, xs[-1]))
    t = 1 - painting.smooth(abs(i - j) / 2.6)
    return np.array([np.interp(j, xs, [cues[x][m] for x in xs]) * t for m in range(4)])


def pole(art, k, i, p, br, blink):
    dx, dy, hx, hy = accent(art.actor, k, art.view, i)
    body, g, _ = art.body_pose(p, br, blink)
    size = art.height
    if hx or hy:
        factor = painting.smooth(
            (art.joints[0, 1] + 0.025 * size - art.full_y) / (0.17 * size)
        )
        # Move only the head above the collar. The grip and the contact stay fixed.
        buf = cv2.remap(
            np.asarray(body.convert("RGBa")),
            (art.full_x - hx * factor).astype("f"),
            (art.full_y - hy * factor).astype("f"),
            cv2.INTER_LINEAR,
        )
        body = Image.frombytes("RGBa", art.size, buf.tobytes()).convert("RGBA")
    curve = painting.rod_curve(
        g + art.origin,
        size,
        p,
        art.lateral,
        art.depth,
        art.sign,
        art.elevation,
        0.93 if art.seated else (0.86 if art.actor == "doubao" else 0.96),
    )
    u = np.linspace(0.0, 1.0, len(curve))
    w = 4 * u * (1 - u)
    curve += w[:, None] * [dx, dy]
    rod, offset = painting.draw_rod(curve, size, art.lateral)
    rear = (
        art.depth < -0.28 or p[0] > 86 or (profile(art.actor, art.view) and p[0] >= 43)
    )
    image = art.finish(body, g, rod, offset, behind_head=rear)
    tip = (curve[-1] - art.pivot) / art.ppm
    return image, [round(float(tip[0]), 5), round(float(-tip[1]), 5)], body, curve


# Leave unoccluded movements alone. Keep both ends of the cast/reel cycle
# registered to the waiting pose, which is unchanged in profile.
SKIP = {
    ("doubao", "left", "cast"),
    ("doubao", "right", "cast"),
    ("mistral", "left", "reel"),
    ("qwen", "left", "cast"),
    ("whale-maid", "left", "cast"),
}


def profile_targets():
    for a, ds in PROFILE.items():
        for d in ds:
            for k in (FISH[0], FISH[2]):
                if (a, d, k[8:]) not in SKIP:
                    yield a, k, d
    for k in FISH:
        yield "mistral", k, "back"


def extra_targets():
    yield from profile_targets()
    for (a, d), events in DIAGONAL.items():
        for event in events:
            yield a, "fishing-" + event, d


def use_pole(a, k, d):
    return k in FISH and (profile(a, d) or (a, d) in DIAGONAL)
