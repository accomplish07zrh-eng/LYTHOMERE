"""Offline correction on the registered R3 plates. No changes to town code or timing."""

from contextlib import contextmanager
import json
from zipfile import ZipFile
import cv2
import numpy as np
from PIL import Image

import painting
import fieldwork
from . import WHEEL, FARM

# Screen coordinates on the original 360x400 chair paintings. Cut along the
# white cuff, fingers and sleeve. Do not move spokes, knees or the chair arms.
SLEEVES = {
    "front": [
        (212, 167),
        (218, 171),
        (224, 182),
        (229, 188),
        (239, 196),
        (243, 200),
        (243, 210),
        (247, 216),
        (246, 219),
        (252, 229),
        (261, 236),
        (264, 243),
        (262, 253),
        (260, 253),
        (258, 244),
        (253, 241),
        (250, 241),
        (249, 250),
        (246, 246),
        (244, 242),
        (244, 233),
        (236, 227),
        (233, 226),
        (229, 222),
        (220, 222),
        (216, 216),
        (214, 208),
        (210, 200),
        (210, 192),
        (211, 187),
    ],
    "front-right": [
        (208, 192),
        (211, 192),
        (214, 201),
        (215, 205),
        (219, 210),
        (222, 212),
        (221, 216),
        (226, 220),
        (230, 224),
        (230, 229),
        (232, 232),
        (238, 236),
        (241, 241),
        (237, 240),
        (230, 237),
        (225, 236),
        (221, 234),
        (223, 231),
        (222, 226),
        (218, 220),
        (215, 216),
        (213, 210),
    ],
    "back-right": [
        (193, 160),
        (197, 161),
        (201, 167),
        (204, 175),
        (210, 190),
        (212, 197),
        (216, 199),
        (221, 205),
        (223, 211),
        (222, 220),
        (225, 227),
        (229, 231),
        (238, 237),
        (243, 244),
        (244, 249),
        (242, 249),
        (239, 244),
        (238, 251),
        (235, 254),
        (229, 255),
        (226, 255),
        (222, 253),
        (221, 250),
        (221, 244),
        (217, 236),
        (214, 236),
        (211, 230),
        (205, 229),
        (199, 223),
        (195, 213),
        (192, 203),
        (188, 195),
        (185, 189),
        (186, 179),
        (189, 169),
    ],
    "back": [
        (133, 176),
        (132, 184),
        (132, 193),
        (132, 208),
        (131, 220),
        (126, 220),
        (121, 225),
        (118, 224),
        (116, 225),
        (110, 229),
        (107, 233),
        (104, 233),
        (102, 236),
        (98, 240),
        (96, 241),
        (96, 235),
        (98, 229),
        (102, 224),
        (107, 221),
        (110, 216),
        (109, 212),
        (113, 208),
        (113, 200),
        (116, 196),
        (124, 191),
        (129, 182),
    ],
    "back-left": [
        (160, 164),
        (162, 169),
        (163, 176),
        (168, 186),
        (171, 189),
        (170, 198),
        (166, 205),
        (163, 214),
        (159, 218),
        (153, 221),
        (148, 225),
        (144, 224),
        (136, 227),
        (131, 232),
        (126, 233),
        (123, 236),
        (125, 237),
        (122, 240),
        (116, 239),
        (113, 236),
        (114, 229),
        (119, 222),
        (127, 220),
        (134, 215),
        (138, 211),
        (140, 208),
        (142, 206),
        (142, 201),
        (144, 195),
        (149, 192),
        (151, 183),
        (154, 172),
    ],
    "left": [
        (188, 162),
        (192, 168),
        (195, 179),
        (202, 187),
        (205, 199),
        (205, 210),
        (202, 214),
        (195, 220),
        (189, 221),
        (185, 226),
        (181, 225),
        (175, 229),
        (171, 234),
        (168, 236),
        (167, 243),
        (165, 243),
        (164, 241),
        (164, 236),
        (161, 236),
        (158, 240),
        (154, 240),
        (151, 239),
        (152, 233),
        (158, 226),
        (168, 222),
        (174, 216),
        (178, 212),
        (176, 206),
        (178, 196),
        (173, 192),
        (171, 182),
        (175, 171),
        (181, 163),
    ],
    "front-left": [
        (198, 160),
        (202, 158),
        (208, 161),
        (213, 166),
        (222, 175),
        (226, 178),
        (237, 187),
        (241, 193),
        (240, 201),
        (243, 208),
        (242, 210),
        (248, 220),
        (250, 229),
        (250, 239),
        (246, 241),
        (243, 243),
        (240, 244),
        (236, 245),
        (237, 239),
        (235, 233),
        (231, 236),
        (230, 232),
        (233, 227),
        (237, 222),
        (232, 216),
        (229, 211),
        (223, 211),
        (215, 208),
        (211, 199),
        (204, 191),
        (199, 189),
        (196, 185),
        (195, 171),
    ],
}
# Registered upper rims. Fit the exposed arc on the opposite side and borrow
# only the small patch beneath the original fingers. The rest comes from ink.
RIMS = {
    "left": (204, 302, 72, 72),
    "back-right": (217, 300, 50, 68),
    "back-left": (148, 299, 55, 69),
    "front-left": (245, 298, 52, 68),
}


def lifted(art, polygon, offset, rim=None):
    mask = np.zeros(art.paint.shape[:2], np.uint8)
    cv2.fillPoly(
        mask,
        [np.rint((np.array(polygon) + offset) * 16).astype(np.int32)],
        255,
        lineType=cv2.LINE_AA,
        shift=4,
    )

    def separate(tex):
        # Remove the old warm finger fringe from the fixed backing only.
        interior = cv2.dilate(mask, np.ones((5, 5), np.uint8))
        base, _ = art.separate_arm(tex, interior)
        arm = ((tex.astype(np.uint16) * mask[..., None] + 127) // 255).astype(np.uint8)
        if rim:
            cx, cy, rx, ry = rim
            x = art.full_x - offset[0]
            y = art.full_y - offset[1]
            r = np.hypot((x - cx) / rx, (y - cy) / ry)
            cover = (interior > 0) & (r < 1.07) & (r > 0.76) & (y < cy)
            # Transfer a clean arc from the far shoulder of the same rim.
            theta = np.arctan2((x - cx) / rx, (cy - y) / ry)
            angle = theta + (0.74 if art.view in ("left", "back-left") else -0.76)
            if art.view == "front-left":
                angle = theta + 0.85
            u = (cx + offset[0] + rx * r * np.sin(angle)).astype("f")
            v = (cy + offset[1] - ry * r * np.cos(angle)).astype("f")
            sample = cv2.remap(tex, u, v, cv2.INTER_LINEAR)
            valid = cv2.remap(interior, u, v, cv2.INTER_LINEAR) == 0
            base[cover & valid] = sample[cover & valid]
        return base, arm

    art.arm_parts = separate(art.paint)
    art.arm_lids = separate(art.lids) if art.lids is not None else None
    art.lift_arm = True


# Far palm peeking out past the book bag. Use it on the front-left farm
# poses so a hoe, moving water or the harvested bulb clears the footrest.
FAR = [
    (134, 202),
    (135, 205),
    (132, 215),
    (130, 222),
    (130, 230),
    (127, 233),
    (124, 234),
    (124, 229),
    (122, 228),
    (116, 233),
    (117, 229),
    (120, 223),
    (125, 219),
    (128, 214),
    (131, 210),
]


def forearm_plate(view, rig):
    # Reuse the resident's own painted cuff and fingers, in premultiplied RGBA.
    donor = view(WHEEL, "left")
    offset = donor.foot - rig["left"]["ground"]
    limb = np.zeros(donor.paint.shape[:2], np.uint8)
    cv2.fillPoly(
        limb,
        [np.array(SLEEVES["left"], np.int32) + offset.astype(np.int32)],
        255,
        lineType=cv2.LINE_AA,
    )
    palm = np.array([162, 233]) + offset
    elbow = np.array([191, 201]) + offset
    axis = elbow - palm
    u = ((donor.full_x - palm[0]) * axis[0] + (donor.full_y - palm[1]) * axis[1]) / (
        axis @ axis
    )
    limb = np.rint(limb * painting.smooth((1.19 - u) / 0.34)).astype(np.uint8)
    return (
        ((donor.paint.astype(np.uint16) * limb[:, :, None] + 127) // 255).astype(
            "uint8"
        ),
        palm,
        elbow,
    )


def far_arm(art, view, rig):
    # Only a few pixels of the far hand exist behind the satchel in the front
    # diagonals. Supply a continuous forearm when reaching beyond the bag.
    sign = art.sign
    src, palm, elbow = forearm_plate(view, rig)
    for layer in (art.arm_parts, art.arm_lids):
        if layer is not None:
            layer[1].fill(0)
    orig = art.body_pose

    def axes(start, end, mirror):
        v = np.asarray(end) - start
        n = np.array([-v[1], v[0]]) / np.linalg.norm(v)
        return np.float32([start, end, start + n * 10 * mirror])

    def pose(ch, breathe, blink):
        body, g, s = orig(ch, breathe, blink)
        # Set the elbow just inside the satchel outline. Keep the sleeve full
        # width, including the backswing where the forearm folds towards camera.
        base = art.joints[1] + (g - art.joints[2]) * 0.25
        axis = base - g
        dist = np.linalg.norm(axis)
        if dist < 23:
            axis = np.array([-sign * 24.0, -7.0]) + axis * 0.35
        size = np.linalg.norm(axis)
        base = g + axis * np.clip(size, 25, 62) / size
        transform = cv2.getAffineTransform(
            axes(palm, elbow, 1), axes(g, base, -sign * 0.86)
        )
        mat = cv2.warpAffine(src, transform, art.size, flags=cv2.INTER_LINEAR)
        # Feather the sleeve into the existing fabric behind the book strap.
        t = (
            (art.full_x - g[0]) * (base[0] - g[0])
            + (art.full_y - g[1]) * (base[1] - g[1])
        ) / np.sum((base - g) ** 2)
        opacity = painting.smooth((0.99 - t) / 0.23)
        mat = np.rint(mat * opacity[:, :, None]).astype(np.uint8)
        body.alpha_composite(
            Image.frombytes("RGBa", art.size, mat.tobytes()).convert("RGBA")
        )
        return body, g, s

    art.body_pose = pose


def chair(view, master, d, k):
    with ZipFile(master) as z:
        rig = json.loads(z.read("variants/wenxin-wheelchair/rig.json"))
    if d == "front-left" and k in FARM:
        art = view(
            WHEEL, d, {"shoulder": [151, 179], "elbow": [136, 205], "grip": [124, 226]}
        )
        lifted(art, FAR, art.foot - rig[d]["ground"])
        far_arm(art, view, rig)
        return art
    art = view(WHEEL, d)
    if d == "right":
        art.lift_arm = True
        art.arm_parts = art.work_layers
        art.arm_lids = art.work_lids
    else:
        offset = art.foot - rig[d]["ground"]
        lifted(art, SLEEVES[d], offset, RIMS.get(d))
        if d == "front-right":
            far_arm(art, view, rig)
    return art


# (additional reach, rotation multiplier, handle offset, width)
# Grip towards the rear of the arched handle and tilt gently. The rose must
# continue to point at the original side. The release tail uses the same pose.
# Small lateral clearances after the second full-direction review.
LIGHT = {
    ("claude", "right"),
    ("glm", "front-left"),
    ("gpt", "back"),
    ("mistral", "front-left"),
    ("qwen", "right"),
    (WHEEL, "back-right"),
    ("whale-maid", "right"),
}
WATER = {
    ("grok", "back-left"): (0.020, 0.78, 13, 1.00),
    ("minimax", "back-left"): (0.105, 0.70, 17, 1.08),
    ("claude", "front-right"): (0.188, 0.67, 18, 1.13),
    ("doubao", "front-right"): (0.133, 0.69, 17, 1.06),
    ("doubao", "front-left"): (0.133, 0.69, 17, 1.06),
    ("gemini", "front-right"): (0.131, 0.67, 17, 1.06),
    ("glm", "front-right"): (0.117, 0.73, 17, 1.06),
    ("gpt", "front-right"): (0.083, 0.74, 16, 1.04),
    ("grok", "front-right"): (0.084, 0.74, 16, 1.04),
    ("kimi", "front-right"): (0.166, 0.64, 18, 1.12),
    ("minimax", "front-right"): (0.151, 0.71, 17, 1.07),
    ("qwen", "front-right"): (0.191, 0.68, 18, 1.13),
    ("qwen", "front-left"): (0.032, 0.8, 12, 1.0),
    ("wenxin", "front-left"): (0.175, 0.67, 18, 1.09),
    (WHEEL, "left"): (0.07, 0.82, 9, 1.0),
    (WHEEL, "front-left"): (0.024, 0.82, 8, 1.0),
    ("whale-maid", "front-right"): (0.157, 0.66, 18, 1.08),
    ("whale-maid", "front-left"): (0.157, 0.66, 18, 1.08),
}

for pair in sorted(LIGHT):
    WATER[pair] = (
        (0.025, 0.90, 8, 1.05)
        if pair == ("mistral", "front-left")
        else (0.012, 0.94, 5, 1.02)
    )


@contextmanager
def posture(art):
    setting = WATER.get((art.actor, art.view))
    if setting is None:
        yield
        return
    reach, turn, handle, width = setting
    original = fieldwork._pose
    water = fieldwork._water
    previous = fieldwork._palm_at

    def pose(a, k, i, style):
        channels, breath, blink, angle = original(a, k, i, style)
        if k == FARM[2]:
            t = float(
                np.interp(
                    i, (0, 2, 4, 5, 11, 12, 14, 15), (0, 0.31, 0.9, 1, 1, 0.87, 0.22, 0)
                )
            )
            channels[2] += reach * t
            channels[3] += reach * t * a.depth * 0.18
            # Drop the rose below protruding hems, pigtail tips and the paper lantern.
            lower = {
                "claude": 0.087,
                "qwen": 0.100,
                "grok": 0.118,
                "minimax": 0.060,
                "wenxin": 0.025,
                "whale-maid": 0.02,
            }.get(a.actor, 0.0)
            if (a.actor, a.view) not in LIGHT and (a.actor, a.view) not in [
                ("grok", "front-right"),
                ("minimax", "front-right"),
                ("qwen", "front-left"),
            ]:
                channels[3] -= lower * t
            angle *= turn
        return channels, breath, blink, angle

    def pour(a, g, i, angle, size, side, old_width, style):
        def hold(palm, tilt):
            theta = fieldwork._angle(tilt, style)
            return palm + size * np.array(
                [
                    side * (width * handle * np.cos(theta) + 1.0 * np.sin(theta)),
                    width * handle * np.sin(theta) - np.cos(theta),
                ]
            )

        def tail(a, k, j, style):
            palm, tilt = previous(a, k, j, style)
            return hold(palm, tilt), tilt

        fieldwork._palm_at = tail
        try:
            return water(a, hold(g, angle), i, angle, size, side, width, style)
        finally:
            fieldwork._palm_at = previous

    fieldwork._pose = pose
    fieldwork._water = pour
    fieldwork._DRAW[FARM[2]] = pour
    try:
        yield
    finally:
        fieldwork._pose = original
        fieldwork._water = water
        fieldwork._DRAW[FARM[2]] = water
