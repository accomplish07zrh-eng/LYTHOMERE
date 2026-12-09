"""Registered original fishing poses and their projection into the painted view."""

from dataclasses import dataclass
from math import cos, sin, pi, radians

import numpy as np
from scipy.interpolate import PchipInterpolator


@dataclass(frozen=True)
class Style:
    beat: float = 1.0
    reach: float = 1.0
    flex: float = 1.0
    rest_pitch: float = 0.0


# Timing, casting reach, rod loading and preferred holding angle. These describe the
# performance, not the appearance; a new resident can also begin with Style().
STYLES = {
    "whale-maid": Style(1.07, 0.94, 1.04, 2),
    "doubao": Style(0.85, 1.13, 1.24, -7),
    "claude": Style(1.16, 0.86, 0.85, 7),
    "gpt": Style(1.06, 1.00, 0.93, 2),
    "gemini": Style(0.91, 1.07, 1.13, 4),
    "kimi": Style(1.18, 0.88, 0.89, 6),
    "qwen": Style(1.08, 0.93, 0.98, 3),
    "minimax": Style(0.89, 1.08, 1.12, -2),
    "grok": Style(0.96, 1.12, 1.17, -3),
    "glm": Style(1.08, 0.94, 1.06, 5),
    "mistral": Style(1.04, 1.02, 0.99, 0),
    "wenxin": Style(1.12, 0.89, 0.93, 3),
    "wenxin-wheelchair": Style(1.14, 0.91, 0.93, 3),
}
# Pole pitch in degrees, signed deflection at the tip, forward wrist travel,
# wrist lift and torso lead in fractions of the person's painted height.
READY = [29, -0.045, 0.039, 0.047, 0.008]
CAST = [
    (0, [66, -0.025, 0.005, 0.012, 0]),
    (0.16, [89, 0.05, -0.015, 0.047, -0.010]),
    (0.32, [127, 0.18, -0.043, 0.106, -0.031]),
    (0.42, [123, 0.245, -0.031, 0.111, -0.029]),
    (0.55, [55, 0.295, 0.052, 0.091, 0.019]),
    (0.66, [9, 0.10, 0.104, 0.065, 0.038]),
    (0.76, [13, -0.155, 0.088, 0.053, 0.031]),
    (0.88, [33, -0.069, 0.051, 0.050, 0.014]),
    (1, READY),
]
REEL = [
    (0, READY),
    (0.13, [13, -0.21, 0.068, 0.027, 0.023]),
    (0.24, [15, -0.255, 0.062, 0.032, 0.018]),
    (0.39, [72, -0.29, 0.003, 0.109, -0.024]),
    (0.51, [90, -0.19, -0.018, 0.123, -0.035]),
    (0.65, [71, -0.075, 0.008, 0.089, -0.016]),
    (0.76, [74, 0.041, 0.008, 0.081, -0.008]),
    (0.87, [62, -0.047, 0.015, 0.049, 0.003]),
    (1, [66, -0.025, 0.005, 0.012, 0]),
]
CURVES = {
    name: PchipInterpolator([k[0] for k in keys], [k[1] for k in keys], axis=0)
    for name, keys in [("fishing-cast", CAST), ("fishing-reel", REEL)]
}
ACTIONS = {
    "fishing-cast": (16, 1140),
    "fishing-wait": (20, 2840),
    "fishing-reel": (16, 1250),
}


def sample(action, frame, style):
    count, duration = ACTIONS[action]
    waiting = action == "fishing-wait"
    t = frame / (count if waiting else count - 1)
    if waiting:
        a = t * 2 * pi
        row = np.array(READY, dtype=float) + np.array(
            [
                2.5 * sin(a) - 0.9 * sin(2 * a),
                -0.030 * sin(a) + 0.018 * sin(2 * a),
                0.006 * sin(a),
                0.0065 * sin(a),
                0.003 * sin(a),
            ]
        )
        breath = 0.0045 * (1 - cos(a)) * 0.5
    else:
        row = CURVES[action](t).copy()
        breath = 0.003 * sin(pi * t) ** 2
    row[0] += style.rest_pitch
    row[1] *= style.flex
    row[2:] *= style.reach
    ticks = round(duration * style.beat)
    ms = round((frame + 1) * ticks / count) - round(frame * ticks / count)
    return row, breath, ms


def plane(yaw, hand_side):
    # Bias the casting plane toward the hand for front/back views. A rod aimed
    # directly through the lens would hide its line of action in the hand.
    angle = radians(yaw)
    lateral = sin(angle) + 0.49 * hand_side * cos(angle) ** 4
    depth = cos(angle)
    length = (lateral * lateral + depth * depth) ** 0.5
    return lateral / length, depth / length


def rod_curve(grip, height, pose, lateral, depth, hand_side, elevation, length):
    pitch, flex = radians(pose[0]), pose[1]
    e = radians(elevation)
    u = np.linspace(0.0, 1.0, 49)
    # The handle is effectively rigid. The tapered blank stores most of its
    # deflection beyond the middle guide and recoils after release.
    angle = pitch + flex * 2.5 * u**1.65
    dx = np.cos(angle) * lateral + np.sin(angle) * 0.14 * hand_side
    dy = -np.sin(angle) * cos(e) + np.cos(angle) * depth * sin(e)
    intervals = np.column_stack(((dx[1:] + dx[:-1]) * 0.5, (dy[1:] + dy[:-1]) * 0.5))
    points = np.vstack(([0.0, 0.0], np.cumsum(intervals, axis=0))) * (
        height * length / (len(u) - 1)
    )
    return grip + points
