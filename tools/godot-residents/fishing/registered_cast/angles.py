"""Lift corrections in degrees. Rotate about the knot in local hand coordinates."""

import numpy as np

WHEAT = {
    ("claude", "front-right"): -34,
    ("gemini", "front-right"): -43,
    ("gemini", "left"): 33,
    ("gemini", "right"): 33,
    ("glm", "front-right"): -36,
    ("gpt", "front-right"): -58,
    ("grok", "front-right"): -42,
    ("kimi", "front-right"): -39,
    ("minimax", "left"): 39,
    ("qwen", "front-right"): -40,
    ("qwen", "right"): 35,
    ("wenxin", "front-left"): -35,
    ("whale-maid", "front-right"): -45,
    ("whale-maid", "front-left"): -52,
}


# Rice has a fan-shaped head and a longer overhang than wheat. Keep the
# turn into the settling frames so the last falling grains miss the cheek.
RICE = {
    ("claude", "front-right"): -38,
    ("gemini", "front-right"): -52,
    ("gemini", "left"): 28,
    ("gemini", "right"): 29,
    ("gpt", "front-right"): -53,
    ("gpt", "right"): 22,
    ("grok", "front-right"): -52,
    ("grok", "left"): 19,
    ("minimax", "left"): 24,
    ("qwen", "front-right"): -43,
    ("qwen", "right"): 29,
    ("qwen", "front-left"): 24,
    ("wenxin", "front-left"): -39,
    ("whale-maid", "front-right"): -53,
    ("whale-maid", "left"): 20,
    ("whale-maid", "front-left"): -55,
}


def angle_at(i, angle):
    return np.deg2rad(angle) * np.interp(
        i, [6, 7, 8, 9, 10, 11, 12, 13], [0, 0.14, 0.65, 1, 0.67, 0, 0, 0]
    )


def tilt_for(crop, actor, direction, i):
    key = actor, direction
    if crop == "rice":
        # Keep the last hanging tip outside the left eye as the maid settles.
        settle = (0.68, 0.47) if key == ("whale-maid", "front-left") else (0.58, 0.32)
        return np.deg2rad(RICE.get(key, 0)) * np.interp(
            i, [6, 7, 8, 9, 10, 11, 12, 13], [0, 0.18, 0.63, 1, 0.87, *settle, 0]
        )
    return angle_at(i, WHEAT.get(key, 0)) if crop == "wheat" else 0.0
