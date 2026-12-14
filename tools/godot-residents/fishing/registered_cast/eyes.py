"""Screen the moving eye regions on the registered (half-size) frames."""

import numpy as np
import cv2


def face(art):
    if art.view.startswith("back"):
        return []
    if art.lids is None:
        # Whale sprite has no closed plate. Use manually measured iris centres.
        pts = {
            "front": [(-34, -181), (31, -181)],
            "front-right": [(-6, -195), (43, -202)],
            "right": [(24, -209)],
            "left": [(-33, -204)],
            "front-left": [(12, -193), (-41, -200)],
        }
        return [(art.foot + xy, (17, 17)) for xy in pts[art.view]]
    mask = (abs(art.lids.astype("int16") - art.paint).max(axis=2) > 28).astype("uint8")
    n, _, b, c = cv2.connectedComponentsWithStats(mask)
    return [
        (c[i], np.minimum([21, 18], np.maximum([8, 9], b[i, 2:4] * 0.43)))
        for i in sorted(range(1, n), key=lambda i: b[i, -1], reverse=True)[:2]
        if b[i, -1] > 42
    ]


def eyes(art, points, p, breath, half=False):
    # The body deformation uses inverse mapping. A first-order forward torso
    # shift is only a candidate filter. Inspect flagged frames at full scale.
    size = 2 if half else 1
    mask = np.zeros((art.canvas[1] // size, art.canvas[0] // size), "uint8")
    for pt, r in points:
        center = pt + art.origin + art.torso(*pt, p[4], breath)
        cv2.ellipse(
            mask,
            tuple(np.rint(center / size).astype(int)),
            tuple(np.rint(np.array(r) / size).astype(int)),
            0,
            0,
            360,
            255,
            -1,
        )
    return mask > 0
