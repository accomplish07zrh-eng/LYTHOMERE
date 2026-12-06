"""Standing and seated loops, with soles solved in the registered image space."""
from __future__ import annotations

import math

import cv2
import numpy as np
from PIL import Image


def eased(v):
    v = np.clip(v, 0.0, 1.0)
    return v * v * (3 - 2 * v)


def cycle(phase, stride, lift, duty):
    if phase < duty:
        t = phase / duty
        toe = eased((t - .66) / .34)
        return stride * (1 - 2 * t), 0., float(toe), True
    t = (phase - duty) / (1 - duty)
    # Match the support slope at both boundaries, without overshooting the ankle far.
    cubic = t * t * (3 - 2 * t)
    back = min(.70, .55 * (1 - duty) / duty)
    d = stride * (2 * cubic - 1 - back * math.sin(2 * math.pi * t) / math.pi)
    return d, lift * math.sin(math.pi * t) ** 1.35, math.cos(math.pi * t) * (1 - .62*t), False


def pose(profile, rig, action, phase):
    scale = rig['scalePx']
    yaw = math.radians(rig['yaw'])
    travel = math.sin(yaw)
    depth = math.cos(yaw) * math.sin(math.radians(rig['projectionDegrees']))
    gait = profile['walk'] if action == 'idle' else profile[action]
    _, stride, lift, duty, arms = gait
    if action == 'idle':
        angles = [0, 0]
        stance = [True, True]
        feet = [(0., 0.), (0., 0.)]
        root = (math.sin(phase * math.tau) * scale * .0017,
                math.cos(phase * math.tau) * scale * .0025)
        return dict(feet=feet, stance=stance, angles=angles, root=root, phase=phase,
                    effort=.24, travel=travel, lean=0., arms=0., action=action, airborne=0.)
    drive = 1.20 if action == 'run' else .73
    feet, stance, angles = [], [], []
    flight = 0.
    if duty < .5 and phase % .5 > duty:
        flight = math.sin(math.pi * (phase % .5 - duty) / (.5 - duty))
    for i in range(2):
        displacement, height, push, grounded = cycle((phase + .5 * i) % 1,
                                                      stride * scale, lift * scale, duty)
        # Front and back are foreshortened. Thighs stay separated on their original sides.
        shift = travel * displacement + math.cos(2*math.pi*phase) * scale * .004 * (2*i-1) * (1 - abs(travel))
        rise = depth * displacement - height - scale * .012 * flight
        feet.append((shift, rise))
        stance.append(grounded)
        angles.append(-travel * push * math.radians(5 if action == 'walk' else 11))
    compressed = math.cos(math.tau * 2 * (phase - .07))
    y = scale * (.002 + .005 * drive * compressed - .026 * drive * flight)
    x = scale * (.008 * math.sin(math.tau * phase) * (1 - abs(travel)) + travel * .005 * drive * compressed)
    return dict(feet=feet, stance=stance, angles=angles, root=(x, y), phase=phase,
                effort=drive, travel=travel, lean=(-.009 if action == 'walk' else -.025)*travel,
                arms=arms, action=action, airborne=flight)


def gaussian(x, y, zone):
    px, py, rx, ry, gain = zone
    return gain * np.exp(-2.1 * (((x - px) / rx)**2 + ((y - py) / ry)**2))


def body_field(x, y, rig, p, secondary):
    phase, effort = p['phase'] * math.tau, p['effort']
    travel = p['travel']
    h = rig['scalePx']
    waist = rig['waist']
    neck = rig['neck']
    shoulder = eased((waist[1] - y) / max(6, waist[1] - neck[1]))
    # Root translates the torso. Shoulder shear fades before it reaches the face.
    dx = np.full(x.shape, p['root'][0], dtype=np.float32)
    dy = np.full(x.shape, p['root'][1], dtype=np.float32)
    dx += h * (p['lean'] * -.72 + .004 * effort * math.sin(phase)) * shoulder
    dy += h * .0025 * effort * math.sin(phase) * shoulder * np.clip((x-neck[0])/(.24*h), -1, 1)
    hanging = eased((y - waist[1]) / max(10, h * .27))
    dx += hanging * h * secondary[0] * effort * (.70*travel*math.sin(2*phase-.5) + .38*math.sin(phase))
    dy += hanging * h * secondary[0] * effort * (.32*math.cos(2*phase-.5) * (.5 + .5 * abs(travel))
                                                  + .40*np.clip((x-waist[0])/(.28*h), -1, 1)*math.sin(phase))
    for kind, amp, delay in [('soft', secondary[1], .8), ('tail', secondary[2], 1.25)]:
        for zone in rig.get(kind, []):
            weight = gaussian(x, y, zone) * h * effort * amp
            dx += weight * math.sin(phase - delay)
            dy += weight * (.64 * math.cos(phase - delay) + abs(travel) * .24 * math.sin(2*phase - delay))
    for zone in rig.get('arm', []):
        px, py = zone[:2]
        sign = (1 if px > waist[0] else -1) if abs(travel) < .45 else 1
        weight = gaussian(x, y, zone) * h * p['arms'] * effort
        dx += weight * (.033 * travel + .010 * sign) * math.sin(phase-.16)
        dy += weight * .017 * sign * math.cos(phase-.16)
    return dx, dy


def premultiply(image):
    rgba = np.asarray(image, dtype=np.float32) / 255
    rgba[..., :3] *= rgba[..., 3:]
    return rgba


def unpremultiply(rgba):
    rgb = rgba[..., :3] / np.maximum(rgba[..., 3:], 1/1024)
    return Image.fromarray(np.rint(np.clip(np.dstack((rgb, rgba[..., 3])), 0, 1) * 255).astype(np.uint8))


def over(dst, src):
    dst *= 1 - src[..., 3:]
    dst += src


class Skin:
    """Regular local deformation grid. The solver samples the inverse field for antialiased edges."""
    def __init__(self, image, rig, step=14):
        self.texture = premultiply(image)
        w, h = image.size
        self.width, self.height = w, h
        self.px, self.py = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
        self.gx, self.gy = np.meshgrid(np.linspace(0, w-1, math.ceil(w/step)+1, dtype=np.float32),
                                       np.linspace(0, h-1, math.ceil(h/step)+1, dtype=np.float32))
        self.lookup = np.dstack((self.px * (self.gx.shape[1]-1)/(w-1), self.py*(self.gy.shape[0]-1)/(h-1)))
        self.rig = rig

    def warp(self, p, secondary):
        dx, dy = body_field(self.gx, self.gy, self.rig, p, secondary)
        grid = np.dstack((dx, dy))
        offset = cv2.remap(grid, self.lookup, None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        sample = self.lookup.copy()
        sample[..., 0] -= offset[..., 0] * (self.gx.shape[1]-1)/(self.width-1)
        sample[..., 1] -= offset[..., 1] * (self.gy.shape[0]-1)/(self.height-1)
        delta = cv2.remap(grid, sample, None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return cv2.remap(self.texture, self.px - delta[..., 0], self.py - delta[..., 1], cv2.INTER_LINEAR)


def triangle_map(src, dst, mx, my):
    matrix = cv2.getAffineTransform(np.float32(dst), np.float32(src))
    left, top = np.floor(np.min(dst, axis=0)).astype(int)
    right, bottom = np.ceil(np.max(dst, axis=0)).astype(int) + 1
    ys, xs = np.mgrid[top:bottom, left:right].astype(np.float32)
    grid = np.stack((xs, ys), axis=-1)
    cross = []
    for a, b in zip(dst, np.roll(dst, -1, axis=0)):
        cross.append((b[0]-a[0])*(grid[..., 1]-a[1]) - (b[1]-a[1])*(grid[..., 0]-a[0]))
    inside = (np.min(cross, axis=0) >= -.0001) | (np.max(cross, axis=0) <= .0001)
    mx[top:bottom, left:right][inside] = (matrix[0, 0] * xs + matrix[0, 1] * ys + matrix[0, 2])[inside]
    my[top:bottom, left:right][inside] = (matrix[1, 0] * xs + matrix[1, 1] * ys + matrix[1, 2])[inside]


class Leg:
    """A local strip mesh with a shared thigh, knee, ankle, and shoe line."""
    def __init__(self, image, info):
        self.texture = premultiply(image)
        self.info = info
        self.bounds = image.getchannel('A').getbbox()
        if not self.bounds:
            raise ValueError('Leg layer contains no pixels')
        x0, y0, x1, y1 = self.bounds
        self.crop = self.texture[y0:y1, x0:x1].copy()
        self.origin = np.array([x0, y0])
        x, y = info['sole']
        knee = info['knee']
        ankle = info['ankle']
        self.source = np.array([[info['hipX'], y0-3], knee, ankle, [x, y], [x, max(y+4, y1+3)]], dtype=float)
        self.radius = max(x1-min(x, knee[0], ankle[0], info['hipX']), max(x, knee[0], ankle[0], info['hipX'])-x0) + 5

    def stamp(self, canvas, shift, angle, hip_delta, direction, darker):
        old = self.source
        foot = old[3] + shift
        cos, sin = math.cos(angle), math.sin(angle)
        rotation = np.array([[cos, -sin], [sin, cos]])
        new = old.copy()
        new[0] += hip_delta
        new[2:] = (old[2:] - old[3]) @ rotation.T + foot
        # Bend the knee toward travel when the sole rises. The hip stays sewn into the garment.
        up = max(0., -shift[1])
        new[1] += .47 * (new[2] - old[2]) + .53 * np.array(hip_delta) + np.array([direction * .36 * up, 0])
        new[1, 1] = float(np.clip(new[1, 1], new[0, 1]+3, new[2, 1]-3))
        horizontal = np.tile([self.radius, 0.], (len(old), 1))
        rows_a = np.stack((old-horizontal, old+horizontal), axis=1)
        horizontal[2:] = horizontal[2:] @ rotation.T
        rows_b = np.stack((new-horizontal, new+horizontal), axis=1)
        left, top = (np.floor(rows_b.min(axis=(0,1))) - 3).astype(int)
        right, bottom = (np.ceil(rows_b.max(axis=(0,1))) + 4).astype(int)
        mx = np.full((bottom-top, right-left), -100., dtype=np.float32)
        my = mx.copy()
        rows_a -= self.origin
        rows_b -= [left, top]
        for a, b in zip(range(len(old)-1), range(1,len(old))):
            src = np.array([rows_a[a, 0], rows_a[a, 1], rows_a[b, 1], rows_a[b, 0]])
            dst = np.array([rows_b[a, 0], rows_b[a, 1], rows_b[b, 1], rows_b[b, 0]])
            for indices in ([0, 1, 2], [0, 2, 3]):
                triangle_map(src[indices], dst[indices], mx, my)
        patch = cv2.remap(self.crop, mx, my, cv2.INTER_LINEAR)
        if darker:
            patch[..., :3] *= .85
        x0, y0, x1, y1 = max(0,left), max(0,top), min(canvas.shape[1],right), min(canvas.shape[0],bottom)
        if x1 > x0 and y1 > y0:
            over(canvas[y0:y1,x0:x1], patch[y0-top:y1-top,x0-left:x1-left])
        return foot
