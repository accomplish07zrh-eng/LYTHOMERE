"""A tapered river rod, cork grip, turned ferrules, spool and bound line guides."""

import math

import numpy as np
from PIL import Image, ImageDraw


def draw_rod(curve, height, outward):
    """Rasterise only the rod's bounds at 3x. Return its layer and screen offset."""
    vec = np.diff(curve, axis=0)
    tangent = vec / np.maximum(np.linalg.norm(vec, axis=1)[:, None], 1e-5)
    tangent = np.concatenate((tangent, tangent[-1:]))
    normals = np.column_stack((-tangent[:, 1], tangent[:, 0]))
    # The reel hangs beneath a low pole and to the inside of a lifted handle.
    facing = 1 if outward >= 0 else -1
    down = normals * facing
    stem = tangent[0]
    butt = curve[0] - stem * (height * 0.060)
    reel = curve[0] - stem * (height * 0.020) + down[0] * (height * 0.028)
    outer = np.vstack((curve, butt, reel))
    pad = int(height * 0.038) + 3
    origin = np.floor(outer.min(axis=0)).astype(int) - pad
    end = np.ceil(outer.max(axis=0)).astype(int) + pad
    size = tuple((end - origin).tolist())
    ss = 3
    image = Image.new("RGBA", (size[0] * ss, size[1] * ss))
    pen = ImageDraw.Draw(image)

    def pos(v):
        return tuple(np.rint((np.asarray(v) - origin) * ss).astype(int))

    def line(points, color, width):
        pen.line(
            [pos(p) for p in points],
            fill=color,
            width=max(1, round(width * ss)),
            joint="curve",
        )

    def oval(center, rx, ry, fill):
        pen.ellipse([pos(center - [rx, ry]), pos(center + [rx, ry])], fill=fill)

    u = np.linspace(0.0, 1.0, len(curve))
    radius = height * (0.0018 + 0.0044 * (1 - u) ** 1.6)
    pen.polygon(
        [
            pos(p)
            for p in np.vstack(
                (
                    curve + normals * radius[:, None],
                    (curve - normals * radius[:, None])[::-1],
                )
            )
        ],
        fill=(46, 48, 52, 255),
    )
    line(
        curve[:-1] - normals[:-1] * radius[:-1, None] * 0.38,
        (183, 159, 107, 255),
        height * 0.0032,
    )
    line(
        curve[:18] - normals[:18] * radius[:18, None] * 0.49,
        (215, 185, 127, 255),
        height * 0.0022,
    )
    # Brass and dark-silk bindings, each ring a little smaller than the last.
    guides = []
    for index in (9, 20, 30, 38, 44, 48):
        p, n, t = curve[index], down[index], tangent[index]
        r = radius[index]
        width = height * (0.0039 if index < 38 else 0.0028)
        line([p - t * width, p + t * width], (43, 66, 63, 255), 2 * r + 0.6)
        line(
            [p - t * width * 0.65, p - t * width * 0.20],
            (224, 188, 119, 255),
            2 * r + 0.5,
        )
        size_r = height * (0.0063 - 0.0036 * u[index])
        guide = p + n * (r + size_r * 1.2)
        line([p - t * width, guide, p + t * width], (76, 79, 73, 255), height * 0.0029)
        line(
            [guide - t * size_r * 0.45, guide + t * size_r * 0.55],
            (214, 214, 178, 255),
            height * 0.0019,
        )
        guides.append(guide)
    # Handle cork, brass butt cap, reel seat and fine winding.
    line([butt, curve[4]], (56, 49, 46, 255), height * 0.016)
    line([butt + stem * 0.8, curve[3]], (165, 119, 76, 255), height * 0.012)
    line(
        [butt + stem * 1.1 - down[0] * 0.7, curve[2] - down[0] * 0.7],
        (215, 170, 115, 255),
        height * 0.0038,
    )
    for v in np.linspace(0.08, 0.9, 9):
        p = butt + (curve[2] - butt) * v
        line(
            [
                p - down[0] * height * 0.004 - stem * 0.45,
                p + down[0] * height * 0.004 + stem * 0.45,
            ],
            (128, 93, 68, 255),
            height * 0.0022,
        )
    line([butt, butt + stem * height * 0.005], (207, 172, 111, 255), height * 0.014)
    post = curve[0] - stem * (height * 0.020)
    line([post, reel], (65, 65, 61, 255), height * 0.009)
    r = height * 0.014
    oval(reel, r * 1.15, r, (49, 57, 60, 255))
    oval(reel - down[0] * 0.55, r * 0.90, r * 0.76, (180, 151, 106, 255))
    oval(reel, r * 0.65, r * 0.55, (89, 112, 109, 255))
    oval(reel, r * 0.26, r * 0.24, (230, 208, 151, 255))
    for angle in (-0.6, 1.6, 3.6):
        pt = reel + np.array([math.cos(angle) * r * 0.62, math.sin(angle) * r * 0.47])
        oval(pt, r * 0.12, r * 0.11, (51, 73, 72, 255))
    nib = reel + stem * r * 0.95 + down[0] * r * 0.83
    line([reel, nib], (99, 82, 61, 255), height * 0.0032)
    oval(nib, r * 0.31, r * 0.25, (77, 65, 57, 255))
    # Only the running line between guides is painted. The water float is positioned by the game.
    line(
        [reel + down[0] * r * 0.5, *guides],
        (175, 185, 169, 160),
        max(0.36, height * 0.0015),
    )
    return image.resize(size, Image.Resampling.LANCZOS), origin
