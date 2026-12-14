"""Back diagonals. Independent cloth, palms and fixed accessories, in premultiplied RGBA."""

import cv2
import numpy as np


import painting
from .detail import CUFF


def stencil(art, zone):
    mask = np.zeros(art.paint.shape[:2], np.uint8)
    cv2.fillPoly(
        mask,
        [np.rint((np.array(zone) + art.joints[2]) * 16).astype(np.int32)],
        255,
        lineType=cv2.LINE_AA,
        shift=4,
    )
    return mask


def replace_edge(art, tex, base, inside, view):
    # Do not smear a plaid/pleat into the background. Sample the adjacent fold
    # along the weave and cut a new silhouette in the area hidden by the hand.
    a, d = art.actor, art.view
    left = d == "back-left"
    g = art.joints[2]
    side = 1 if left else -1
    x = (art.full_x - g[0]) * side
    y = art.full_y - g[1]

    def stamp(pos, source):
        pick = inside & pos
        base[pick] = source[pick]

    def sample(u, v):
        return cv2.remap(
            tex, (g[0] + side * u).astype("f"), (g[1] + v).astype("f"), cv2.INTER_LINEAR
        )

    def ink(u, v, bound, shade=0.85):
        src = sample(u, v).astype("f")
        src[:, :, :3] *= shade
        return np.rint(src * painting.smooth(bound + 0.55)[:, :, None]).astype("uint8")

    if a == "grok":
        r = x * side
        edge = np.interp(
            y,
            (-53, -41, -28, -19, -7, 5, 13),
            (-16, -13, -10, -7, -2, 3, 6) if left else (-18, -15, -12, -10, -7, -4, -2),
        )
        # Golden jacket trim, plaid and key chain sit behind the cuff.
        u = r - (21 if left else 26)
        v = y + np.clip((y + 42) / 23, 0, 1) * (3 if left else 1)
        stamp(y > -46, ink(side * u, v, edge - r, 0.92))
        if not left:
            tail = (r > -5) & (r < 7) & (y >= 3) & (y < 13)
            base[tail] = 0
        if left:
            donor = view("grok", "back-right")
            patch = stencil(donor, CUFF["grok", "back-right"])
            v = donor.paint.astype("uint16")
            rgba = ((v * patch[..., None] + 127) // 255).astype("uint8")
            off = donor.joints[2]
            copied = cv2.remap(
                rgba,
                (x * 1.15 + off[0]).astype("f"),
                (y + off[1]).astype("f"),
                cv2.INTER_LINEAR,
            )
            return copied
    elif a == "gemini":
        # Reconstruct the lilac pleat down to the short hem. Recover the pink
        # ribbon of hair beyond its edge from the curl immediately below the wrist.
        edge = np.interp(y, (-60, -44, -25, -11, 3, 14), [23, 21, 18, 17, 14, 10])
        cloth = ink(x + 26, y, x - edge, 0.91)
        hair = sample(x * 0.74 - 5, 10 - y * 0.38)
        hair = np.rint(hair * painting.smooth((y + 32) / 17)[:, :, None]).astype(
            "uint8"
        )
        stamp(y > -51, hair)
        stamp((y > -51) & (x >= edge), cloth)
    elif a == "mistral":
        # Restore the orange flare from the neighbouring fold. Keep the red lock
        # covering the shoulder, which is painted over the sleeve in both views.
        edge = np.interp(
            y,
            (-40, -22, -7, 0, 10),
            (16, 17, 15, 13, 3) if left else (21, 20, 17, 14, 5),
        )
        stamp(y > -38, ink(x + 15, y + 1, x - edge, 0.93))
    elif a == "qwen":
        # Isolate the fan rib from the working sleeve. Hang the glass lantern
        # at the waist with a short silk loop rather than stretching it with a hand.
        edge = np.interp(y, (-44, -28, -15, 0, 13), (23, 22, 20, 18, 16))
        stamp(y > -36, ink(x + 25, y, x - edge, 0.93))
        sign = 1 if left else -1
        for path in [
            [(-7, 10), (-4, 6), (2, 4), (14, 1), (27, -5), (35, -12)],
            [(-4, 10), (0, 9), (8, 8), (21, 4), (29, 0), (34, -5)],
        ]:
            pts = np.rint(np.array(path) * [sign, 1] + g).astype("int32")
            cv2.polylines(base, [pts], False, (69, 47, 62, 255), 2, cv2.LINE_AA)
            cv2.polylines(base, [pts], False, (214, 160, 93, 255), 1, cv2.LINE_AA)
    return None


def rear(art, view):
    mask = stencil(art, CUFF[art.actor, art.view])
    inner = cv2.dilate(mask, np.ones((3, 3), np.uint8))

    def separate(tex):
        base, _ = art.separate_arm(tex, inner)
        arm = ((tex.astype(np.uint16) * mask[..., None] + 127) // 255).astype(np.uint8)
        palm = replace_edge(art, tex, base, inner > 0, view)
        if palm is not None:
            arm = palm
        if art.actor == "mistral":
            # Long white bell sleeve. The painted lock covers the elbow in the
            # neutral view. Complete the hidden seam before applying joint weights.
            side = 1 if art.view == "back-left" else -1
            g = art.joints[2]
            x = (art.full_x - g[0]) * side
            y = art.full_y - g[1]
            centre = np.interp(
                y,
                (-55, -40, -31, -23, -14, -7),
                (35, 25, 18, 15, 13, 12) if side == 1 else (40, 29, 23, 19, 16, 12),
            )
            radius = np.interp(y, (-53, -42, -30, -21, -11, -7), (3, 10, 12, 11, 9, 8))
            r = (x - centre) / radius
            opacity = (
                painting.smooth((1 - abs(r)) * 9)
                * painting.smooth((-y - 6) / 5)
                * painting.smooth((y + 54) / 9)
            )
            # Warm lining, narrow dark edge and a reflected cream highlight.
            colours = np.array(
                [
                    [122, 55, 43],
                    [235, 205, 190],
                    [255, 249, 238],
                    [249, 230, 219],
                    [195, 128, 106],
                    [110, 54, 39],
                ]
            )
            sleeve = np.stack(
                [np.interp(r, [-1, -0.79, -0.40, 0.21, 0.84, 1], v) for v in colours.T]
                + [np.full(r.shape, 255)],
                axis=2,
            )
            fold = np.exp(-(((y + 26 + 3 * r) / 1.45) ** 2)) * (
                0.14 - 0.09 * r
            ) + 0.17 * np.exp(-(((y + 17 - 2 * r) / 1.1) ** 2))
            sleeve[:, :, :3] *= 1 - fold[:, :, None]
            sleeve = np.rint(sleeve * opacity[:, :, None]).astype("uint8")
            keep = painting.smooth((y + 16) / 5)
            arm = (
                np.rint(
                    arm * keep[:, :, None]
                    + sleeve * (1 - keep[:, :, None] * arm[:, :, 3:4] / 255)
                )
                .clip(0, 255)
                .astype("uint8")
            )
        return base, arm

    art.arm_parts = separate(art.paint)
    art.arm_lids = separate(art.lids) if art.lids is not None else None
    art.lift_arm = True
