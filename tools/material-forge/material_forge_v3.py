#!/usr/bin/env python3
"""
LYTHOMERE / Aureth World (Rev-3) — Open 128-Layer Multi-Scale Physical PBR Material Forge.
Generates 128 genuinely distinct, seamlessly tileable PBR materials (16x8 grid) + 8 distinct
micro-detail normal/height layers (4x2 grid), outputs Godot-native CompressedTexture2DArray
sheets + UTF-8(no-BOM) .import files + open registry.json + optional 1024/2048px archival masters.
"""
import argparse
import hashlib
import json
import math
import pathlib
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image


# ── Deterministic Seed & Seamless Periodic Primitives ────────────────────────

def _seed(mat_id: str, salt: int = 0) -> int:
    h = hashlib.blake2b(f"{mat_id}:{salt}".encode("utf-8"), digest_size=4).digest()
    return int.from_bytes(h, "little") & 0x7FFFFFFF


def _rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def _smoothstep(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - e0) / max(1e-6, e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def periodic_value_noise(size: int, freq_x: int, freq_y: int, seed: int) -> np.ndarray:
    r = _rng(seed)
    fx_n = max(2, min(size // 2, int(freq_x)))
    fy_n = max(2, min(size // 2, int(freq_y)))
    grid = r.random((fy_n, fx_n), dtype=np.float32)
    y = np.linspace(0.0, fy_n, size, endpoint=False, dtype=np.float32)
    x = np.linspace(0.0, fx_n, size, endpoint=False, dtype=np.float32)
    y0 = np.floor(y).astype(np.int32) % fy_n
    x0 = np.floor(x).astype(np.int32) % fx_n
    y1 = (y0 + 1) % fy_n
    x1 = (x0 + 1) % fx_n
    fy = y - np.floor(y)
    fx = x - np.floor(x)
    uy = fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0)
    ux = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)
    v00 = grid[np.ix_(y0, x0)]
    v10 = grid[np.ix_(y0, x1)]
    v01 = grid[np.ix_(y1, x0)]
    v11 = grid[np.ix_(y1, x1)]
    top = v00 * (1.0 - ux[None, :]) + v10 * ux[None, :]
    bot = v01 * (1.0 - ux[None, :]) + v11 * ux[None, :]
    return (top * (1.0 - uy[:, None]) + bot * uy[:, None]).astype(np.float32)


def periodic_fbm(size: int, base_fx: int, base_fy: int, octaves: int, seed: int, persistence: float = 0.5) -> np.ndarray:
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    for o in range(octaves):
        acc += amp * periodic_value_noise(size, base_fx * (1 << o), base_fy * (1 << o), seed + o * 101)
        norm += amp
        amp *= persistence
    return acc / max(norm, 1e-6)


def periodic_voronoi(size: int, nx: int, ny: int, jitter: float, seed: int):
    r = _rng(seed)
    pts_x = (np.arange(nx, dtype=np.float32)[None, :] + 0.5 + (r.random((ny, nx)).astype(np.float32) - 0.5) * jitter)
    pts_y = (np.arange(ny, dtype=np.float32)[:, None] + 0.5 + (r.random((ny, nx)).astype(np.float32) - 0.5) * jitter)
    cell_val = r.random((ny, nx)).astype(np.float32)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    gx = xx * (nx / float(size))
    gy = yy * (ny / float(size))
    cx = np.floor(gx).astype(np.int32)
    cy = np.floor(gy).astype(np.int32)
    f1 = np.full((size, size), 1e9, dtype=np.float32)
    f2 = np.full((size, size), 1e9, dtype=np.float32)
    cid = np.zeros((size, size), dtype=np.float32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ix = (cx + dx) % nx
            iy = (cy + dy) % ny
            px = pts_x[iy, ix] + ((cx + dx) - ix)
            py = pts_y[iy, ix] + ((cy + dy) - iy)
            d = np.hypot(gx - px, gy - py)
            m1 = d < f1
            f2 = np.where(m1, f1, np.minimum(f2, d))
            f1 = np.where(m1, d, f1)
            cid = np.where(m1, cell_val[iy, ix], cid)
    return f1, np.clip(f2 - f1, 0.0, 2.0), cid


def height_to_normal_and_ao(height: np.ndarray, strength: float = 2.6, ao_radius: float = 2.2):
    h = np.clip(height, 0.0, 1.0).astype(np.float32)
    l = np.roll(h, 1, axis=1)
    r = np.roll(h, -1, axis=1)
    u = np.roll(h, 1, axis=0)
    d = np.roll(h, -1, axis=0)
    ul = np.roll(u, 1, axis=1)
    ur = np.roll(u, -1, axis=1)
    dl = np.roll(d, 1, axis=1)
    dr = np.roll(d, -1, axis=1)
    dx = (3.0 * (ur - ul) + 10.0 * (r - l) + 3.0 * (dr - dl)) * (strength / 16.0)
    dy = (3.0 * (dl - ul) + 10.0 * (d - u) + 3.0 * (dr - ur)) * (strength / 16.0)
    nx = -dx
    ny = dy
    nz = np.ones_like(h)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    normal = np.stack([(nx * inv_len) * 0.5 + 0.5, (ny * inv_len) * 0.5 + 0.5, (nz * inv_len) * 0.5 + 0.5], axis=-1)
    blur_s = gaussian_filter(h, sigma=ao_radius, mode="wrap")
    blur_l = gaussian_filter(h, sigma=ao_radius * 2.8, mode="wrap")
    cavity = np.clip(1.0 - np.maximum(0.0, blur_s - h) * 2.3 - np.maximum(0.0, blur_l - h) * 1.1, 0.34, 1.0)
    return np.clip(normal, 0.0, 1.0), cavity.astype(np.float32)


def _norm_albedo(rgb: np.ndarray, target_mean: float = 0.90) -> np.ndarray:
    """Keep Brumère vertex-color photometric balance while delivering rich local micro-contrast."""
    cur = float(rgb.mean())
    if cur > 1e-4:
        rgb = rgb * (target_mean / cur)
    return np.clip(rgb, 0.20, 1.0).astype(np.float32)


def _bricks_pattern(size: int, cols: int, rows: int, mortar_w: float, seed: int, stagger: float = 0.5, irreg: float = 0.002):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    if irreg > 0.0:
        xx = (xx + (periodic_fbm(size, 6, 6, 3, seed + 5) - 0.5) * irreg) % 1.0
        yy = (yy + (periodic_fbm(size, 6, 6, 3, seed + 9) - 0.5) * irreg) % 1.0
    ry = yy * rows
    row_i = np.floor(ry).astype(np.int32) % rows
    rx = (xx * cols + (row_i % 2) * stagger) % cols
    col_i = np.floor(rx).astype(np.int32) % cols
    fx = rx - np.floor(rx)
    fy = ry - np.floor(ry)
    r = _rng(seed)
    tile_tone = r.random((rows, cols)).astype(np.float32)[row_i, col_i]
    tile_tilt = (r.random((rows, cols)).astype(np.float32) - 0.5)[row_i, col_i]
    edge_x = np.minimum(fx, 1.0 - fx)
    edge_y = np.minimum(fy, 1.0 - fy)
    mx = _smoothstep(mortar_w * 0.42, mortar_w * 1.38, edge_x)
    my = _smoothstep(mortar_w * 0.42, mortar_w * 1.38, edge_y * (cols / float(max(1, rows))))
    return mx * my, tile_tone, tile_tilt, fx, fy, row_i, col_i


# ── Family Archetype Generators (Distinct Geometry, Microstructure & PBR) ────

def _gen_brick(size: int, seed: int, p: dict):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    mode = p.get("mode", "running")
    cols, rows = p.get("cols", 8), p.get("rows", 16)
    mw = p.get("mortar", 0.024)
    if mode == "herringbone":
        # True 45-deg interlocking herringbone brick pattern
        u = ((xx + yy) * cols) % cols
        v = ((xx - yy + 1.0) * cols) % cols
        iu = np.floor(u).astype(np.int32)
        iv = np.floor(v).astype(np.int32)
        parity = (iu + iv) & 1
        lu = u - iu
        lv = v - iv
        fx = np.where(parity == 0, lu, lv)
        fy = np.where(parity == 0, (lv + (iu & 1) * 0.5) % 1.0, (lu + (iv & 1) * 0.5) % 1.0)
        ex = np.minimum(fx, 1.0 - fx)
        ey = np.minimum(fy, 1.0 - fy)
        face = _smoothstep(mw * 0.5, mw * 1.6, ex) * _smoothstep(mw * 0.5, mw * 1.6, ey)
        r = _rng(seed)
        tb = r.random((cols * 2, cols * 2)).astype(np.float32)
        tone = tb[(iu % (cols * 2)), (iv % (cols * 2))]
        tilt = tone - 0.5
    elif mode == "flemish":
        # Alternating stretcher & header bricks per course
        ry = yy * rows
        row_i = np.floor(ry).astype(np.int32) % rows
        rx = (xx * cols + (row_i % 2) * 0.5) % cols
        pair = np.floor(rx).astype(np.int32) % cols
        fp = rx - np.floor(rx)
        # 0..0.66 stretcher, 0.66..1.0 header
        is_hdr = fp > 0.667
        fx = np.where(is_hdr, (fp - 0.667) / 0.333, fp / 0.667)
        fy = ry - np.floor(ry)
        ex = np.minimum(fx, 1.0 - fx)
        ey = np.minimum(fy, 1.0 - fy)
        face = _smoothstep(mw * 0.4, mw * 1.35, ex * np.where(is_hdr, 0.55, 1.0)) * _smoothstep(mw * 0.4, mw * 1.35, ey * (cols / float(rows)))
        r = _rng(seed)
        t_s = r.random((rows, cols)).astype(np.float32)[row_i, pair]
        t_h = r.random((rows, cols)).astype(np.float32)[row_i, (pair + 3) % cols]
        tone = np.where(is_hdr, t_h * 0.85, t_s)
        tilt = tone - 0.5
    else:
        face, tone, tilt, fx, fy, _, _ = _bricks_pattern(size, cols, rows, mw, seed, p.get("stagger", 0.5), p.get("irreg", 0.0025))

    grain = periodic_fbm(size, 18, 18, 4, seed + 33)
    pits = _smoothstep(0.66, 0.90, periodic_fbm(size, 32, 32, 3, seed + 71))
    soot = p.get("soot", 0.0)
    lime = p.get("lime", 0.0)
    moss = p.get("moss", 0.0)
    glaze = p.get("glaze", 0.0)
    h = np.clip(0.30 + face * (0.50 + 0.12 * grain + 0.07 * tilt - 0.13 * pits * (1.0 - 0.7 * glaze)) + (1.0 - face) * 0.11 * grain, 0.0, 1.0)
    if lime > 0.0:
        wash = periodic_fbm(size, 6, 6, 3, seed + 99)
        h = np.clip(h * (1.0 - 0.32 * lime) + 0.58 * lime + 0.06 * wash * lime, 0.0, 1.0)
    normal, ao = height_to_normal_and_ao(h, strength=p.get("nstr", 2.4), ao_radius=1.8)
    ao = np.clip(0.50 + 0.50 * ao, 0.50, 1.0)
    tint = np.array(p.get("tint", [1.02, 0.96, 0.93]), dtype=np.float32)
    bcol = np.stack([
        (0.86 + 0.12 * tone + 0.05 * grain - 0.08 * soot) * tint[0],
        (0.84 + 0.10 * tone + 0.04 * grain - 0.09 * soot) * tint[1],
        (0.82 + 0.09 * tone + 0.04 * grain - 0.07 * soot) * tint[2],
    ], axis=-1)
    mcol = np.stack([0.88 + 0.05 * grain, 0.87 + 0.05 * grain, 0.84 + 0.05 * grain], axis=-1) * (1.0 - 0.18 * soot)
    if moss > 0.0:
        mm = (1.0 - face) * _smoothstep(0.38, 0.76, periodic_fbm(size, 10, 10, 3, seed + 123)) * moss
        mcol = mcol * (1.0 - mm[..., None]) + np.array([0.68, 0.84, 0.64], dtype=np.float32) * mm[..., None]
    albedo = mcol * (1.0 - face[..., None]) + bcol * face[..., None]
    if lime > 0.0:
        wash = _smoothstep(0.28, 0.78, periodic_fbm(size, 5, 5, 3, seed + 141)) * lime
        albedo = albedo * (1.0 - 0.55 * wash[..., None]) + np.array([0.96, 0.95, 0.92], dtype=np.float32) * (0.55 * wash[..., None])
    albedo = _norm_albedo(albedo, p.get("mean", 0.91))
    base_r = p.get("rough", 0.80)
    rough = np.clip(0.95 * (1.0 - face) + (base_r - 0.10 + 0.18 * grain) * face, 0.16 if glaze > 0.5 else 0.45, 0.98)
    return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)


def _gen_plaster(size: int, seed: int, p: dict):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    broad = periodic_fbm(size, p.get("bfreq", 4), p.get("bfreq", 4), 4, seed + 11)
    trowel_f = p.get("trowel_f", 6.0)
    trowel = np.sin((xx * trowel_f + broad * p.get("swirl", 1.8)) * math.tau) * 0.5 + 0.5
    sand = periodic_fbm(size, 32, 32, 3, seed + 45)
    _, edge, _ = periodic_voronoi(size, p.get("cracks_n", 5), p.get("cracks_n", 5), 0.85, seed + 91)
    crack_w = p.get("crack_w", 0.012)
    cracks = (1.0 - _smoothstep(0.0, crack_w, edge)) * p.get("crack_amp", 0.20)
    molding = 0.0
    if p.get("cornice", False):
        molding = (np.sin(yy * 6.0 * math.tau) * 0.14 + np.sin(yy * 18.0 * math.tau) * 0.05)
    timber = np.zeros_like(xx)
    if p.get("half_timber", False):
        # Subtle warm lath-and-plaster infill relief (no jarring box-frame tiling!)
        lath = 0.5 + 0.5 * np.sin((yy * 14.0 + broad * 0.6) * math.tau)
        timber = lath * 0.18
    h = np.clip(0.50 + p.get("bamp", 0.20) * broad + p.get("tamp", 0.12) * trowel + p.get("samp", 0.10) * sand - 0.34 * cracks + molding + 0.10 * timber, 0.0, 1.0)
    normal, ao = height_to_normal_and_ao(h, strength=p.get("nstr", 1.9), ao_radius=2.5)
    tint = np.array(p.get("tint", [1.01, 1.00, 0.98]), dtype=np.float32)
    base = 0.86 + 0.10 * broad + 0.05 * sand - 0.18 * cracks + 0.05 * molding
    if p.get("salt", 0.0) > 0.0:
        eff = _smoothstep(0.58, 0.86, periodic_fbm(size, 10, 16, 4, seed + 151)) * p["salt"]
        base = base + 0.12 * eff
    albedo = np.stack([base * tint[0], base * tint[1], base * tint[2]], axis=-1)
    if p.get("moss", 0.0) > 0.0:
        mm = _smoothstep(0.45, 0.80, periodic_fbm(size, 8, 8, 3, seed + 177)) * p["moss"]
        albedo = albedo * (1.0 - 0.35 * mm[..., None]) + np.array([0.66, 0.82, 0.64], dtype=np.float32) * (0.35 * mm[..., None])
    if p.get("half_timber", False):
        albedo = albedo * (1.0 - 0.15 * timber[..., None]) + np.array([0.84, 0.78, 0.70], dtype=np.float32) * (0.15 * timber[..., None])
    albedo = _norm_albedo(albedo, p.get("mean", 0.92))
    rough = np.clip(p.get("rough", 0.84) + 0.10 * sand - 0.12 * broad + 0.10 * cracks, 0.36, 0.98)
    return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)


def _gen_stone(size: int, seed: int, p: dict):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    pat = p.get("pat", "ashlar")
    grain = periodic_fbm(size, 22, 22, 4, seed + 37)
    fine = periodic_fbm(size, 44, 44, 3, seed + 61)
    if pat == "rubble":
        f1, edge, cid = periodic_voronoi(size, p.get("nx", 7), p.get("ny", 8), 0.78, seed + 13)
        face = _smoothstep(0.03, 0.11, edge)
        crown = np.clip(1.0 - f1 * 0.85, 0.0, 1.0)
        tone = cid
    elif pat == "cobble":
        f1, edge, cid = periodic_voronoi(size, p.get("nx", 11), p.get("ny", 11), p.get("jit", 0.42), seed + 23)
        face = _smoothstep(0.035, 0.14, edge)
        crown = np.sqrt(np.clip(1.0 - (f1 * 1.45) ** 2, 0.0, 1.0))
        tone = cid
    elif pat == "radial":
        # Concentric fan/radial plaza cobblestones (tiling via symmetric quadratic fan grid!)
        dx = (xx - 0.5)
        dy = (yy - 0.5)
        rad = np.hypot(dx, dy) * 14.0
        ang = (np.arctan2(dy, dx) / math.tau + 0.5) * np.maximum(6.0, np.floor(rad) * 4.0)
        fr = rad - np.floor(rad)
        fa = ang - np.floor(ang)
        er = np.minimum(fr, 1.0 - fr)
        ea = np.minimum(fa, 1.0 - fa)
        face = _smoothstep(0.04, 0.13, er) * _smoothstep(0.04, 0.13, ea)
        crown = np.sqrt(np.clip(1.0 - ((fr - 0.5) * 1.7) ** 2 - ((fa - 0.5) * 1.7) ** 2, 0.0, 1.0))
        tone = periodic_value_noise(size, 16, 16, seed + 29)
    elif pat == "fluted":
        # Classical fluted monumental limestone column / pilaster
        flute = 0.5 + 0.5 * np.cos(xx * p.get("flutes", 12) * math.tau)
        face = _smoothstep(0.08, 0.25, flute)
        crown = 0.35 + 0.65 * np.sqrt(np.clip(flute, 0.0, 1.0))
        tone = 0.5 + 0.2 * periodic_fbm(size, 4, 8, 3, seed + 19)
    elif pat == "gravel":
        f1, edge, cid = periodic_voronoi(size, 26, 26, 0.90, seed + 41)
        f2, _, _ = periodic_voronoi(size, 48, 48, 0.92, seed + 83)
        face = np.clip(0.55 + 0.45 * (1.0 - f1), 0.0, 1.0)
        crown = np.clip(0.50 * (1.0 - f1) + 0.35 * (1.0 - f2) + 0.25 * grain, 0.0, 1.0)
        tone = cid
    else:
        face, tone, tilt, fx, fy, _, _ = _bricks_pattern(size, p.get("cols", 5), p.get("rows", 9), p.get("mortar", 0.022), seed + 7, p.get("stagger", 0.5), p.get("irreg", 0.004))
        crown = 0.72 + 0.18 * (1.0 - np.abs(fx - 0.5) * 0.6) + 0.10 * tilt

    chisel = 0.0
    if p.get("chisel", 0.0) > 0.0:
        chisel = (np.sin((xx * 28.0 + yy * 14.0 + grain * 2.0) * math.tau) * 0.5 + 0.5) * p["chisel"]
    wheelrut = 0.0
    if p.get("wheelrut", False):
        rut = np.exp(-((xx - 0.28) / 0.10) ** 2) + np.exp(-((xx - 0.72) / 0.10) ** 2)
        wheelrut = 0.22 * rut
    h = np.clip(0.18 + face * (0.42 * crown + 0.24 * grain + 0.10 * fine + 0.08 * chisel) - wheelrut + (1.0 - face) * 0.10 * fine, 0.0, 1.0)
    normal, ao = height_to_normal_and_ao(h, strength=p.get("nstr", 3.0), ao_radius=2.0)
    tint = np.array(p.get("tint", [0.99, 0.98, 0.96]), dtype=np.float32)
    scol = np.stack([
        (0.84 + 0.15 * tone + 0.07 * grain) * tint[0],
        (0.84 + 0.14 * tone + 0.07 * grain) * tint[1],
        (0.83 + 0.13 * tone + 0.07 * grain) * tint[2],
    ], axis=-1)
    joint = np.stack([0.74 + 0.08 * fine, 0.75 + 0.08 * fine, 0.72 + 0.08 * fine], axis=-1)
    albedo = joint * (1.0 - face[..., None]) + scol * face[..., None]
    if p.get("moss", 0.0) > 0.0:
        mm = (1.0 - face * 0.72) * _smoothstep(0.32, 0.72, periodic_fbm(size, 9, 9, 3, seed + 167)) * p["moss"]
        albedo = albedo * (1.0 - 0.45 * mm[..., None]) + np.array([0.62, 0.84, 0.58], dtype=np.float32) * (0.45 * mm[..., None])
    albedo = _norm_albedo(albedo, p.get("mean", 0.90))
    rough = np.clip(p.get("rough", 0.76) + 0.14 * (1.0 - face) - 0.12 * crown - 0.15 * wheelrut + 0.08 * fine, 0.36, 0.98)
    return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)


def _gen_roof(size: int, seed: int, p: dict):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    pat = p.get("pat", "slate")
    grain = periodic_fbm(size, 20, 20, 4, seed + 43)
    metal_v = p.get("metal", 0.0)
    if pat == "diamond":
        u = ((xx + yy) * 10.0) % 10.0
        v = ((xx - yy + 1.0) * 10.0) % 10.0
        fu, fv = u - np.floor(u), v - np.floor(v)
        eu, ev = np.minimum(fu, 1.0 - fu), np.minimum(fv, 1.0 - fv)
        face = _smoothstep(0.03, 0.09, eu) * _smoothstep(0.03, 0.09, ev)
        lap = np.clip(0.5 * fu + 0.5 * fv, 0.0, 1.0)
        tone = periodic_value_noise(size, 12, 12, seed + 51)
        h = np.clip(0.24 + face * (0.38 + 0.32 * lap + 0.08 * grain), 0.0, 1.0)
    elif pat == "barrel":
        # Curved terracotta Spanish/Mediterranean barrel tiles
        cols, rows = p.get("cols", 10), p.get("rows", 9)
        cx = (xx * cols) % 1.0
        cy = (yy * rows) % 1.0
        arch = np.sin(cx * math.pi)
        step_y = _smoothstep(0.04, 0.15, cy)
        face = step_y
        tone = _rng(seed + 17).random((rows, cols)).astype(np.float32)[np.floor(yy * rows).astype(np.int32) % rows, np.floor(xx * cols).astype(np.int32) % cols]
        h = np.clip(0.18 + 0.56 * arch * (0.45 + 0.55 * cy) * step_y + 0.12 * grain, 0.0, 1.0)
    elif pat == "seam":
        # Standing seam rolled metal (copper/lead/zinc)
        ribs = p.get("ribs", 10)
        fx = (xx * ribs) % 1.0
        seam = np.exp(-((np.minimum(fx, 1.0 - fx)) / 0.045) ** 2)
        buckle = periodic_fbm(size, 6, 12, 3, seed + 31)
        brush = periodic_fbm(size, 6, 48, 3, seed + 79)
        face = 1.0 - 0.35 * seam
        tone = buckle
        h = np.clip(0.36 + 0.48 * seam + 0.10 * buckle + 0.06 * brush, 0.0, 1.0)
    else:
        cols, rows = p.get("cols", 10), p.get("rows", 14)
        face, tone, tilt, fx, fy, _, _ = _bricks_pattern(size, cols, rows, 0.018, seed + 19, 0.5, 0.002)
        h = np.clip(0.22 + face * (0.28 + 0.40 * (1.0 - fy) + 0.08 * grain + 0.06 * tilt), 0.0, 1.0)

    normal, ao = height_to_normal_and_ao(h, strength=p.get("nstr", 2.9), ao_radius=2.0)
    tint = np.array(p.get("tint", [0.97, 0.98, 1.02]), dtype=np.float32)
    albedo = np.stack([
        (0.84 + 0.15 * tone + 0.06 * grain) * tint[0],
        (0.84 + 0.14 * tone + 0.06 * grain) * tint[1],
        (0.84 + 0.14 * tone + 0.06 * grain) * tint[2],
    ], axis=-1)
    if p.get("moss", 0.0) > 0.0:
        mm = _smoothstep(0.45, 0.80, periodic_fbm(size, 10, 10, 3, seed + 181)) * p["moss"]
        albedo = albedo * (1.0 - 0.40 * mm[..., None]) + np.array([0.62, 0.84, 0.58], dtype=np.float32) * (0.40 * mm[..., None])
    albedo = _norm_albedo(albedo, p.get("mean", 0.90))
    rough = np.clip(p.get("rough", 0.68) + 0.14 * grain - 0.10 * (1.0 - face), 0.24, 0.96)
    metal = np.full_like(h, metal_v, dtype=np.float32)
    return albedo, normal, np.stack([ao, rough, metal, h], axis=-1)


def _gen_wood(size: int, seed: int, p: dict):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    pat = p.get("pat", "plank")
    if pat == "bark":
        # Deep anisotropic vertical bark fissures
        warp = (periodic_fbm(size, 5, 3, 4, seed + 11) - 0.5) * p.get("warp", 0.24)
        f1, edge, cid = periodic_voronoi(size, p.get("nx", 12), p.get("ny", 4), 0.72, seed + 29)
        ridges = _smoothstep(0.04, 0.22, edge)
        fib = periodic_fbm(size, 28, 6, 4, seed + 67)
        h = np.clip(0.15 + 0.62 * ridges + 0.20 * fib + 0.10 * warp, 0.0, 1.0)
        normal, ao = height_to_normal_and_ao(h, strength=p.get("nstr", 3.5), ao_radius=2.4)
        tint = np.array(p.get("tint", [1.01, 0.97, 0.93]), dtype=np.float32)
        base = 0.72 + 0.22 * ridges + 0.10 * fib + 0.08 * cid
        albedo = _norm_albedo(np.stack([base * tint[0], base * tint[1], base * tint[2]], axis=-1), p.get("mean", 0.89))
        rough = np.clip(0.90 - 0.08 * ridges + 0.08 * fib, 0.72, 0.98)
        return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)

    if pat == "chevron":
        # Classic French oak chevron parquet flooring
        cols = 6
        u = (xx * cols) % 1.0
        col_i = np.floor(xx * cols).astype(np.int32) % cols
        flip = np.where((col_i & 1) == 0, u, 1.0 - u)
        v = (yy * 12.0 + flip * 2.0) % 1.0
        row_i = np.floor(yy * 12.0 + flip * 2.0).astype(np.int32) % 12
        face = _smoothstep(0.015, 0.045, np.minimum(u, 1.0 - u)) * _smoothstep(0.02, 0.06, np.minimum(v, 1.0 - v))
        tone = _rng(seed + 13).random((12, cols)).astype(np.float32)[row_i, col_i]
        grain = 0.5 + 0.5 * np.sin((flip * 18.0 + periodic_fbm(size, 8, 16, 3, seed + 41) * 3.5) * math.tau)
    elif pat == "panel":
        # Raised architectural wainscot / door carpentry panels
        face, tone, _, fx, fy, _, _ = _bricks_pattern(size, p.get("cols", 3), p.get("rows", 2), 0.025, seed + 17, 0.0, 0.0)
        inset = _smoothstep(0.14, 0.19, np.minimum(fx, 1.0 - fx)) * _smoothstep(0.14, 0.19, np.minimum(fy, 1.0 - fy))
        face = face * (0.72 + 0.28 * inset)
        grain = periodic_fbm(size, 24, 6, 4, seed + 53)
    else:
        # Planks / clinker / sleepers / slats
        planks = p.get("planks", 8)
        joints = p.get("joints", 2)
        horiz = p.get("horiz", False)
        u_ax, v_ax = (yy, xx) if horiz else (xx, yy)
        pi = np.floor(u_ax * planks).astype(np.int32) % planks
        fu = (u_ax * planks) % 1.0
        fv = (v_ax * joints + (pi % 2) * 0.45) % 1.0
        ji = np.floor(v_ax * joints + (pi % 2) * 0.45).astype(np.int32) % max(1, joints)
        eu = np.minimum(fu, 1.0 - fu)
        ev = np.minimum(fv, 1.0 - fv)
        face = _smoothstep(0.012, 0.048, eu) * (_smoothstep(0.008, 0.026, ev) if joints > 1 else 1.0)
        tone = _rng(seed + 23).random((planks, max(1, joints))).astype(np.float32)[pi, ji]
        warp = periodic_fbm(size, 4 if not horiz else 16, 16 if not horiz else 4, 4, seed + 61)
        rings = np.sin((fu * p.get("rings", 5.5) + warp * 4.2 + pi * 0.7) * math.tau) * 0.5 + 0.5
        fib = periodic_fbm(size, 32 if not horiz else 6, 6 if not horiz else 32, 3, seed + 89)
        grain = 0.62 * rings + 0.38 * fib

    h = np.clip(0.20 + face * (0.50 + 0.22 * grain + 0.06 * tone), 0.0, 1.0)
    normal, ao = height_to_normal_and_ao(h, strength=p.get("nstr", 2.4), ao_radius=2.0)
    tint = np.array(p.get("tint", [1.02, 0.98, 0.93]), dtype=np.float32)
    wcol = np.stack([
        (0.82 + 0.14 * tone + 0.10 * grain) * tint[0],
        (0.81 + 0.13 * tone + 0.09 * grain) * tint[1],
        (0.79 + 0.12 * tone + 0.08 * grain) * tint[2],
    ], axis=-1)
    seam_c = np.full_like(wcol, 0.52)
    albedo = _norm_albedo(seam_c * (1.0 - face[..., None]) + wcol * face[..., None], p.get("mean", 0.90))
    rough = np.clip(p.get("rough", 0.72) + 0.14 * (1.0 - grain) + 0.12 * (1.0 - face), 0.18, 0.96)
    return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)


def _gen_metal(size: int, seed: int, p: dict):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    pat = p.get("pat", "brushed")
    if pat == "girder":
        # Riveted structural iron/steel plates
        face, tone, _, fx, fy, _, _ = _bricks_pattern(size, 2, 2, 0.015, seed + 11, 0.0, 0.0)
        # Perimeter rivets
        rx = (fx * 8.0) % 1.0 - 0.5
        ry = (fy * 8.0) % 1.0 - 0.5
        edge_band = (np.minimum(fx, 1.0 - fx) < 0.125) | (np.minimum(fy, 1.0 - fy) < 0.125)
        riv = np.where(edge_band, _smoothstep(0.26, 0.08, np.hypot(rx, ry)), 0.0)
        grain = periodic_fbm(size, 18, 18, 4, seed + 47)
        h = np.clip(0.32 + 0.32 * face + 0.28 * riv + 0.08 * grain, 0.0, 1.0)
    elif pat == "seam":
        ribs = p.get("ribs", 8)
        fx = (xx * ribs) % 1.0
        seam = np.exp(-((np.minimum(fx, 1.0 - fx)) / 0.04) ** 2)
        grain = periodic_fbm(size, 6, 36, 4, seed + 37)
        h = np.clip(0.34 + 0.46 * seam + 0.16 * grain, 0.0, 1.0)
    elif pat == "hammered":
        f1, _, cid = periodic_voronoi(size, 14, 14, 0.85, seed + 23)
        grain = periodic_fbm(size, 24, 24, 3, seed + 59)
        h = np.clip(0.42 + 0.34 * np.clip(1.0 - f1 * 1.2, 0.0, 1.0) + 0.14 * grain + 0.06 * cid, 0.0, 1.0)
    elif pat == "corrugated":
        wave = 0.5 + 0.5 * np.sin(xx * 18.0 * math.tau)
        grain = periodic_fbm(size, 10, 28, 3, seed + 61)
        h = np.clip(0.22 + 0.62 * wave + 0.12 * grain, 0.0, 1.0)
    else:
        # Anisotropic brushed / rolled metal
        grain = periodic_fbm(size, p.get("bfx", 6), p.get("bfy", 44), 4, seed + 31)
        mottle = periodic_fbm(size, 8, 8, 3, seed + 73)
        h = np.clip(0.40 + 0.32 * grain + 0.22 * mottle, 0.0, 1.0)

    patina = _smoothstep(0.45, 0.82, periodic_fbm(size, 7, 7, 4, seed + 131)) * p.get("patina", 0.0)
    rust = _smoothstep(0.48, 0.84, periodic_fbm(size, 9, 9, 4, seed + 157)) * p.get("rust", 0.0)
    normal, ao = height_to_normal_and_ao(h, strength=p.get("nstr", 2.0), ao_radius=1.8)
    tint = np.array(p.get("tint", [0.98, 0.99, 1.01]), dtype=np.float32)
    base = 0.82 + 0.16 * h
    albedo = np.stack([base * tint[0], base * tint[1], base * tint[2]], axis=-1)
    if p.get("patina", 0.0) > 0.0:
        albedo = albedo * (1.0 - 0.45 * patina[..., None]) + np.array([0.62, 0.92, 0.84], dtype=np.float32) * (0.45 * patina[..., None])
    if p.get("rust", 0.0) > 0.0:
        albedo = albedo * (1.0 - 0.50 * rust[..., None]) + np.array([0.92, 0.66, 0.48], dtype=np.float32) * (0.50 * rust[..., None])
    albedo = _norm_albedo(albedo, p.get("mean", 0.90))
    rough = np.clip(p.get("rough", 0.42) + 0.14 * (1.0 - h) + 0.36 * patina + 0.42 * rust, 0.14, 0.96)
    metal = np.clip(p.get("metal", 0.88) * (1.0 - 0.72 * patina) * (1.0 - 0.82 * rust), 0.0, 1.0)
    return albedo, normal, np.stack([ao, rough, metal, h], axis=-1)


def _gen_nature(size: int, seed: int, p: dict):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    pat = p.get("pat", "loam")
    if pat == "pebble":
        f1, edge, cid = periodic_voronoi(size, p.get("nx", 16), p.get("ny", 16), 0.86, seed + 19)
        f2, _, _ = periodic_voronoi(size, 32, 32, 0.88, seed + 47)
        peb = np.sqrt(np.clip(1.0 - (f1 * 1.4) ** 2, 0.0, 1.0)) * _smoothstep(0.02, 0.10, edge)
        fine = periodic_fbm(size, 28, 28, 3, seed + 71)
        h = np.clip(0.18 + 0.58 * peb + 0.16 * (1.0 - f2) + 0.08 * fine, 0.0, 1.0)
        tone = 0.78 + 0.24 * cid
    elif pat == "grass":
        # Directional fibrous grass blades
        blades = periodic_fbm(size, 36, 8, 4, seed + 23)
        tuft = periodic_fbm(size, 10, 10, 3, seed + 53)
        h = np.clip(0.24 + 0.54 * blades + 0.22 * tuft, 0.0, 1.0)
        tone = 0.82 + 0.18 * blades + 0.08 * tuft
    elif pat == "petal":
        # Soft radial/longitudinal organic blossom vein pattern
        veins = 0.5 + 0.5 * np.sin((xx * 14.0 + periodic_fbm(size, 6, 6, 3, seed + 31) * 1.8) * math.tau)
        silk = periodic_fbm(size, 12, 12, 3, seed + 67)
        h = np.clip(0.42 + 0.28 * veins + 0.22 * silk, 0.0, 1.0)
        tone = 0.88 + 0.12 * silk + 0.06 * veins
    elif pat == "ivy":
        f1, edge, cid = periodic_voronoi(size, 12, 12, 0.85, seed + 37)
        leaves = _smoothstep(0.05, 0.18, edge) * (0.6 + 0.4 * cid)
        vein = periodic_fbm(size, 26, 26, 3, seed + 79)
        h = np.clip(0.20 + 0.62 * leaves + 0.16 * vein, 0.0, 1.0)
        tone = 0.78 + 0.24 * leaves
    elif pat == "water":
        # Caustic & gentle ripple basin surface
        w1 = np.sin((xx * 5.0 + yy * 3.0 + periodic_fbm(size, 5, 5, 3, seed + 17) * 2.2) * math.tau)
        w2 = np.cos((xx * 7.0 - yy * 6.0 + periodic_fbm(size, 8, 8, 3, seed + 43) * 1.8) * math.tau)
        h = np.clip(0.50 + 0.24 * w1 + 0.20 * w2, 0.0, 1.0)
        tone = 0.84 + 0.16 * np.abs(w1 * w2)
    else:
        # Loam / garden soil / ballast / mulch / moss / scree
        clump = periodic_fbm(size, p.get("fx", 10), p.get("fy", 10), 4, seed + 13)
        grit = periodic_fbm(size, 36, 36, 3, seed + 41)
        f1, _, cid = periodic_voronoi(size, p.get("vn", 18), p.get("vn", 18), 0.90, seed + 83)
        furrow = (0.5 + 0.5 * np.sin(xx * 10.0 * math.tau + clump * 2.0)) * p.get("furrow", 0.0)
        h = np.clip(0.22 + 0.42 * clump + 0.18 * grit + 0.18 * (1.0 - f1) + 0.16 * furrow, 0.0, 1.0)
        tone = 0.80 + 0.16 * clump + 0.10 * cid

    normal, ao = height_to_normal_and_ao(h, strength=p.get("nstr", 2.8), ao_radius=2.2)
    tint = np.array(p.get("tint", [0.98, 1.01, 0.95]), dtype=np.float32)
    albedo = _norm_albedo(np.stack([tone * tint[0], tone * tint[1], tone * tint[2]], axis=-1), p.get("mean", 0.90))
    rough = np.clip(p.get("rough", 0.88) + 0.10 * (1.0 - h), 0.12, 0.98)
    return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)


def _gen_living(size: int, seed: int, p: dict):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    pat = p.get("pat", "weave")
    if pat == "weave":
        tf = p.get("freq", 42.0)
        wx = 0.5 + 0.5 * np.sin(xx * tf * math.tau)
        wy = 0.5 + 0.5 * np.sin(yy * tf * math.tau)
        over = ((np.floor(xx * tf).astype(np.int32) + np.floor(yy * tf).astype(np.int32)) & 1).astype(np.float32)
        weave = wx * over + wy * (1.0 - over)
        drape = periodic_fbm(size, 5, 5, 3, seed + 17)
        h = np.clip(0.32 + 0.42 * weave + 0.22 * drape, 0.0, 1.0)
        tone = 0.84 + 0.12 * weave + 0.08 * drape
        if p.get("stripes", False):
            st = _smoothstep(0.44, 0.56, 0.5 + 0.5 * np.sin(xx * 6.0 * math.tau))
            tone = tone * (0.86 + 0.18 * st)
    elif pat == "ceramic":
        # Wheel-thrown ceramic glaze / porcelain tile
        if p.get("tile", False):
            face, tid, _, _, _, _, _ = _bricks_pattern(size, 6, 6, 0.022, seed + 19, 0.0, 0.001)
            rip = periodic_fbm(size, 10, 10, 3, seed + 43)
            h = np.clip(0.24 + face * (0.62 + 0.10 * rip), 0.0, 1.0)
            tone = 0.86 + 0.10 * tid + 0.05 * rip
        else:
            wheel = 0.5 + 0.5 * np.sin((yy * 26.0 + periodic_fbm(size, 4, 8, 3, seed + 29) * 1.4) * math.tau)
            glaze = periodic_fbm(size, 8, 8, 3, seed + 53)
            h = np.clip(0.40 + 0.28 * wheel + 0.24 * glaze, 0.0, 1.0)
            tone = 0.86 + 0.12 * glaze + 0.06 * wheel
    elif pat == "paper":
        laid = 0.5 + 0.5 * np.sin(yy * 56.0 * math.tau)
        fiber = periodic_fbm(size, 22, 22, 4, seed + 37)
        lines = 0.0
        if p.get("ruled", False):
            lines = _smoothstep(0.92, 0.98, 0.5 + 0.5 * np.sin(yy * 16.0 * math.tau)) * 0.14
        h = np.clip(0.44 + 0.24 * fiber + 0.16 * laid, 0.0, 1.0)
        tone = 0.88 + 0.10 * fiber - lines
    elif pat == "leather":
        f1, edge, cid = periodic_voronoi(size, 32, 32, 0.88, seed + 41)
        pebble = _smoothstep(0.04, 0.16, edge) * (0.65 + 0.35 * cid)
        crease = periodic_fbm(size, 6, 6, 3, seed + 73)
        h = np.clip(0.28 + 0.48 * pebble + 0.18 * crease, 0.0, 1.0)
        tone = 0.82 + 0.14 * pebble + 0.08 * crease
    else:
        # Frosted or leaded architectural glass
        ripple = periodic_fbm(size, 10, 10, 4, seed + 23)
        lead = 0.0
        if p.get("leaded", False):
            gx = np.minimum((xx * 4.0) % 1.0, 1.0 - (xx * 4.0) % 1.0)
            gy = np.minimum((yy * 4.0) % 1.0, 1.0 - (yy * 4.0) % 1.0)
            lead = 1.0 - _smoothstep(0.025, 0.055, np.minimum(gx, gy))
        h = np.clip(0.45 + 0.25 * ripple + 0.26 * lead, 0.0, 1.0)
        tone = (0.90 + 0.10 * ripple) * (1.0 - 0.45 * lead)

    normal, ao = height_to_normal_and_ao(h, strength=p.get("nstr", 1.8), ao_radius=1.8)
    tint = np.array(p.get("tint", [1.00, 0.99, 0.97]), dtype=np.float32)
    albedo = _norm_albedo(np.stack([tone * tint[0], tone * tint[1], tone * tint[2]], axis=-1), p.get("mean", 0.91))
    rough = np.clip(p.get("rough", 0.82) + 0.12 * (1.0 - h), 0.12, 0.98)
    return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)


# ── 8 Distinct Seamless Micro-Detail Normal+Height Layers (4x2 Grid) ────────

DETAIL_LAYERS = [
    "mineral_fine",   # 0: Plaster, fine limestone, mortar quartz pores
    "stone_chisel",   # 1: Dressed stone, cobbles, ashlar chisel marks
    "wood_grain",     # 2: Anisotropic wood capillaries & fibers
    "metal_brush",    # 3: Brushed/rolled metal micro-striations
    "fabric_weave",   # 4: Fine textile cross-weave & laid paper fibers
    "foliage_vein",   # 5: Organic leaf veins, bark micro-cells, soil humus
    "brick_pitted",   # 6: Kiln-fired clay grit & micro-vesicles
    "water_glaze",    # 7: Rippled glaze, frosted glass, water meniscus
]


def make_detail_map(kind: str, size: int) -> np.ndarray:
    seed = _seed("detail_" + kind, 777)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    if kind == "mineral_fine":
        h = 0.55 * periodic_fbm(size, 18, 18, 4, seed) + 0.45 * periodic_fbm(size, 56, 56, 3, seed + 13)
        strength = 1.9
    elif kind == "stone_chisel":
        ch = 0.5 + 0.5 * np.sin((xx * 32.0 + yy * 12.0 + periodic_fbm(size, 8, 8, 3, seed + 5) * 1.6) * math.tau)
        h = 0.48 * ch + 0.34 * periodic_fbm(size, 24, 24, 4, seed + 19) + 0.18 * periodic_fbm(size, 64, 64, 2, seed + 41)
        strength = 2.4
    elif kind == "wood_grain":
        h = 0.65 * periodic_fbm(size, 44, 6, 4, seed + 7) + 0.35 * periodic_fbm(size, 88, 12, 3, seed + 29)
        strength = 2.3
    elif kind == "metal_brush":
        h = 0.72 * periodic_fbm(size, 6, 72, 4, seed + 11) + 0.28 * periodic_fbm(size, 28, 28, 3, seed + 37)
        strength = 1.7
    elif kind == "fabric_weave":
        wx = 0.5 + 0.5 * np.sin(xx * 64.0 * math.tau)
        wy = 0.5 + 0.5 * np.sin(yy * 64.0 * math.tau)
        h = 0.45 * wx + 0.45 * wy + 0.10 * periodic_fbm(size, 16, 16, 3, seed + 23)
        strength = 2.0
    elif kind == "foliage_vein":
        f1, edge, _ = periodic_voronoi(size, 18, 18, 0.85, seed + 31)
        h = 0.45 * _smoothstep(0.02, 0.14, edge) + 0.35 * periodic_fbm(size, 24, 24, 4, seed + 47) + 0.20 * (1.0 - f1)
        strength = 2.1
    elif kind == "brick_pitted":
        pits = _smoothstep(0.62, 0.90, periodic_fbm(size, 42, 42, 3, seed + 53))
        h = np.clip(0.58 * periodic_fbm(size, 28, 28, 4, seed + 17) + 0.30 * periodic_fbm(size, 72, 72, 2, seed + 61) - 0.32 * pits, 0.0, 1.0)
        strength = 2.4
    else:
        # water_glaze
        w = 0.5 + 0.5 * np.sin((xx * 10.0 + yy * 14.0 + periodic_fbm(size, 6, 6, 3, seed + 71) * 1.4) * math.tau)
        h = 0.55 * w + 0.45 * periodic_fbm(size, 16, 16, 3, seed + 83)
        strength = 1.4
    nrm, _ = height_to_normal_and_ao(h, strength=strength, ao_radius=1.4)
    return np.concatenate([nrm, h[..., None]], axis=-1).astype(np.float32)


# ── Complete 128-Material Open Physical Catalog (16 x 8 = 128) ──────────────
# Tuple: (id, category, detail_layer, normal_scale, roughness, metallic, water_absorb, snow_ret, polish, title, gen_kind, params)

MATERIAL_DEFS = [
    # 0: Neutral (1)
    ("neutral_solid", "neutral", 0, 0.0, 0.85, 0.0, 0.96, 1.08, 0.0, "Neutral Untextured Surface", "neutral", {}),

    # 1..14: Brickwork & Kiln Masonry (14)
    ("brick_aged_kiln",        "mineral", 6, 0.92, 0.82, 0.0, 0.96, 1.04, 0.0, "Kiln-Fired Aged Town Brick",        "brick", {"cols": 8, "rows": 16, "nstr": 2.1}),
    ("brick_soot_industrial",  "mineral", 6, 0.96, 0.86, 0.0, 0.98, 1.02, 0.0, "Soot-Stained Industrial Mill Brick","brick", {"cols": 7, "rows": 14, "soot": 0.7, "nstr": 2.6, "mean": 0.88}),
    ("brick_flemish_bond",     "mineral", 6, 0.94, 0.80, 0.0, 0.96, 1.04, 0.0, "Flemish-Bond Civic Brick",          "brick", {"mode": "flemish", "cols": 6, "rows": 16, "nstr": 2.4}),
    ("brick_herringbone_paver","mineral", 6, 0.98, 0.78, 0.0, 0.96, 0.86, 0.0, "Herringbone Courtyard Paver Brick", "brick", {"mode": "herringbone", "cols": 6, "mortar": 0.03, "nstr": 2.6}),
    ("brick_riverbank_damp",   "mineral", 6, 0.96, 0.72, 0.0, 0.98, 1.00, 0.1, "Damp Quay Embankment Brick",        "brick", {"cols": 7, "rows": 14, "moss": 0.65, "nstr": 2.7, "rough": 0.72}),
    ("brick_limewashed_cottage","mineral",0, 0.76, 0.86, 0.0, 0.94, 1.06, 0.0, "Limewashed Cottage Brickwork",      "brick", {"cols": 8, "rows": 16, "lime": 0.72, "nstr": 1.8}),
    ("brick_bakery_oven",      "mineral", 6, 0.90, 0.84, 0.0, 0.94, 1.02, 0.0, "Fireclay Hearth & Bakery Brick",    "brick", {"cols": 9, "rows": 18, "soot": 0.3, "tint": [1.05, 0.95, 0.88], "nstr": 2.3}),
    ("brick_station_arch",     "mineral", 6, 0.96, 0.82, 0.0, 0.96, 1.02, 0.0, "Viaduct Engineering Red Brick",     "brick", {"mode": "flemish", "cols": 7, "rows": 16, "soot": 0.4, "nstr": 2.6}),
    ("brick_garden_wall",      "mineral", 6, 0.92, 0.86, 0.0, 0.96, 1.06, 0.0, "Weathered Garden Enclosure Brick",  "brick", {"cols": 7, "rows": 15, "moss": 0.55, "irreg": 0.005, "nstr": 2.5}),
    ("brick_chimney_charred",  "mineral", 6, 0.98, 0.90, 0.0, 0.98, 0.92, 0.0, "Smoke-Charred Chimney Stack Brick", "brick", {"cols": 8, "rows": 16, "soot": 0.9, "nstr": 2.7, "mean": 0.86}),
    ("brick_terracotta_roman", "mineral", 6, 0.88, 0.78, 0.0, 0.92, 1.04, 0.0, "Long Thin Roman Terracotta Brick",  "brick", {"cols": 5, "rows": 22, "mortar": 0.020, "tint": [1.04, 0.96, 0.90], "nstr": 2.3}),
    ("brick_glazed_trim",      "mineral", 7, 0.72, 0.34, 0.0, 0.45, 0.94, 0.65,"Salt-Glazed Architectural Trim Brick","brick", {"cols": 8, "rows": 16, "glaze": 0.9, "rough": 0.32, "nstr": 1.8}),
    ("brick_moss_mortar",      "mineral", 6, 0.96, 0.86, 0.0, 0.98, 1.04, 0.0, "Moss-Jointed Old Alley Brick",      "brick", {"cols": 7, "rows": 14, "moss": 0.9, "mortar": 0.032, "nstr": 2.8}),
    ("brick_cellar_vault",     "mineral", 6, 0.94, 0.84, 0.0, 0.96, 1.00, 0.0, "Vaulted Cellar & Lock Chamber Brick","brick", {"cols": 8, "rows": 15, "soot": 0.45, "moss": 0.35, "nstr": 2.6}),

    # 15..28: Plaster, Stucco & Lime Render (14)
    ("plaster_lime_warm",      "mineral", 0, 0.66, 0.86, 0.0, 0.94, 1.04, 0.0, "Warm Troweled Lime Render",         "plaster", {"nstr": 1.8, "crack_amp": 0.12}),
    ("plaster_weathered_damp", "mineral", 0, 0.82, 0.88, 0.0, 0.98, 1.02, 0.0, "Damp Cracked Riverfront Plaster",   "plaster", {"nstr": 2.4, "crack_amp": 0.45, "crack_w": 0.018, "moss": 0.35}),
    ("plaster_trowel_coarse",  "mineral", 0, 0.86, 0.90, 0.0, 0.96, 1.06, 0.0, "Coarse Fan-Troweled Cottage Stucco","plaster", {"trowel_f": 10.0, "tamp": 0.22, "nstr": 2.5}),
    ("plaster_venetian_smooth","mineral", 0, 0.46, 0.62, 0.0, 0.82, 0.98, 0.25,"Burnished Smooth Civic Stucco",      "plaster", {"bfreq": 3, "tamp": 0.05, "samp": 0.04, "crack_amp": 0.0, "rough": 0.60, "nstr": 1.2}),
    ("plaster_cracked_alley",  "mineral", 0, 0.88, 0.90, 0.0, 0.98, 1.04, 0.0, "Craquelure Weathered Alley Render", "plaster", {"cracks_n": 7, "crack_w": 0.022, "crack_amp": 0.55, "nstr": 2.7}),
    ("plaster_ochre_wash",     "mineral", 0, 0.68, 0.86, 0.0, 0.94, 1.04, 0.0, "Pigmented Ochre Lime Wash",         "plaster", {"tint": [1.04, 0.99, 0.92], "trowel_f": 7.0, "nstr": 1.9}),
    ("plaster_quay_salt",      "mineral", 0, 0.84, 0.90, 0.0, 0.98, 1.02, 0.0, "Salt-Effloresced Canal Wall Stucco","plaster", {"salt": 0.85, "crack_amp": 0.32, "nstr": 2.3}),
    ("plaster_civic_fresco",   "mineral", 0, 0.54, 0.78, 0.0, 0.90, 1.02, 0.0, "Fine Sanded Civic Hall Lime Plaster","plaster", {"bfreq": 5, "tamp": 0.07, "crack_amp": 0.08, "rough": 0.76, "nstr": 1.5}),
    ("plaster_atelier_dry",    "mineral", 0, 0.60, 0.84, 0.0, 0.92, 1.02, 0.0, "Dry Craft Atelier Wall Render",     "plaster", {"bfreq": 6, "tamp": 0.10, "samp": 0.12, "nstr": 1.7}),
    ("plaster_timber_infill",  "mineral", 0, 0.84, 0.86, 0.0, 0.96, 1.04, 0.0, "Half-Timbered Lime Infill Panel",   "plaster", {"half_timber": True, "nstr": 2.4}),
    ("plaster_cellar_lime",    "mineral", 0, 0.80, 0.92, 0.0, 0.98, 1.00, 0.0, "Rough Whitewashed Cellar Lime",     "plaster", {"bfreq": 6, "samp": 0.16, "moss": 0.45, "nstr": 2.3}),
    ("plaster_sun_bleached",   "mineral", 0, 0.64, 0.88, 0.0, 0.94, 1.04, 0.0, "Sun-Bleached Hillside Chalk Stucco","plaster", {"tint": [1.02, 1.01, 0.98], "salt": 0.45, "nstr": 1.8}),
    ("plaster_moss_plinth",    "mineral", 0, 0.84, 0.90, 0.0, 0.98, 1.04, 0.0, "Moss-Creeping Garden Plinth Render","plaster", {"moss": 0.85, "crack_amp": 0.30, "nstr": 2.5}),
    ("interior_warm_plaster",  "living",  0, 0.48, 0.86, 0.0, 0.90, 1.00, 0.0, "Fine Matte Interior Wall & Wainscot","plaster", {"tamp": 0.05, "crack_amp": 0.04, "nstr": 1.4}),

    # 29..46: Dressed Stone, Quays, Steps & Pavements (18)
    ("stone_quay_ashlar",      "mineral", 1, 0.92, 0.78, 0.0, 0.96, 1.02, 0.0, "Cut Waterfront Ashlar Quay Blocks", "stone", {"pat": "ashlar", "cols": 4, "rows": 8, "moss": 0.35, "chisel": 0.35, "nstr": 3.0}),
    ("stone_hillside_rubble",  "mineral", 1, 1.00, 0.86, 0.0, 0.98, 1.06, 0.0, "Irregular Hillside Fieldstone",     "stone", {"pat": "rubble", "nx": 7, "ny": 8, "moss": 0.45, "nstr": 3.4}),
    ("stone_civic_dressed",    "mineral", 1, 0.80, 0.76, 0.0, 0.94, 1.04, 0.0, "Carved Pale Civic Ashlar",          "stone", {"pat": "ashlar", "cols": 5, "rows": 10, "mortar": 0.016, "chisel": 0.45, "nstr": 2.4}),
    ("stone_mossy_cobble_step","mineral", 1, 0.92, 0.74, 0.0, 0.96, 0.90, 0.0, "Worn Moss-Jointed Stone Steps",     "stone", {"pat": "ashlar", "cols": 3, "rows": 10, "moss": 0.75, "nstr": 3.0}),
    ("stone_bridge_voussoir",  "mineral", 1, 0.94, 0.76, 0.0, 0.96, 0.96, 0.0, "Arched Bridge Keystone Voussoir",   "stone", {"pat": "ashlar", "cols": 6, "rows": 7, "chisel": 0.55, "nstr": 3.1}),
    ("stone_fountain_travertine","mineral",1,0.78, 0.58, 0.0, 0.86, 0.84, 0.22,"Honed Civic Fountain Travertine",    "stone", {"pat": "ashlar", "cols": 4, "rows": 6, "mortar": 0.012, "rough": 0.56, "tint": [1.03, 1.00, 0.95], "nstr": 2.2}),
    ("stone_granite_kerb",     "mineral", 1, 0.88, 0.72, 0.0, 0.94, 0.86, 0.0, "Split-Face Granite Street Kerb",    "stone", {"pat": "ashlar", "cols": 3, "rows": 6, "mortar": 0.014, "chisel": 0.65, "nstr": 2.8}),
    ("stone_limestone_carved", "mineral", 1, 0.84, 0.74, 0.0, 0.94, 1.02, 0.0, "Chiseled Warm Limestone Trim",      "stone", {"pat": "ashlar", "cols": 6, "rows": 12, "chisel": 0.70, "tint": [1.03, 1.01, 0.96], "nstr": 2.6}),
    ("stone_slate_plinth",     "mineral", 1, 0.86, 0.70, 0.0, 0.90, 0.96, 0.0, "Dark Cleaved Slate Foundation",     "stone", {"pat": "ashlar", "cols": 5, "rows": 14, "tint": [0.95, 0.98, 1.03], "nstr": 2.9}),
    ("stone_river_retaining",  "mineral", 1, 0.98, 0.76, 0.0, 0.98, 0.96, 0.0, "Heavy Riverbed Retaining Masonry",  "stone", {"pat": "rubble", "nx": 6, "ny": 7, "moss": 0.70, "nstr": 3.5}),
    ("stone_garden_drywall",   "mineral", 1, 1.02, 0.88, 0.0, 0.98, 1.08, 0.0, "Dry-Stacked Orchard Stone Wall",    "stone", {"pat": "rubble", "nx": 8, "ny": 10, "moss": 0.60, "nstr": 3.6}),
    ("stone_monument_fluted",  "mineral", 1, 0.86, 0.68, 0.0, 0.90, 0.96, 0.08,"Fluted Classical Monument Limestone","stone", {"pat": "fluted", "flutes": 12, "chisel": 0.35, "nstr": 2.8}),
    ("pave_flagstone_square",  "mineral", 1, 0.84, 0.76, 0.0, 0.96, 0.84, 0.0, "Chiseled Plaza Limestone Flagstones","stone", {"pat": "ashlar", "cols": 4, "rows": 4, "mortar": 0.020, "stagger": 0.35, "nstr": 2.6}),
    ("pave_herringbone_quay",  "mineral", 1, 0.90, 0.74, 0.0, 0.96, 0.82, 0.0, "Interlocking Quay Stone Pavers",    "brick", {"mode": "herringbone", "cols": 7, "mortar": 0.024, "tint": [0.97, 0.98, 1.00], "nstr": 2.6}),
    ("pave_radial_plaza",      "mineral", 1, 0.94, 0.72, 0.0, 0.96, 0.80, 0.0, "Concentric Fan-Set Fountain Plaza", "stone", {"pat": "radial", "nstr": 3.0}),
    ("setts_cobble_street",    "mineral", 1, 1.05, 0.72, 0.0, 0.96, 0.74, 0.0, "Crowned Granite Street Cobble Setts","stone", {"pat": "cobble", "nx": 11, "ny": 11, "jit": 0.38, "nstr": 3.4}),
    ("setts_worn_wheelrut",    "mineral", 1, 1.00, 0.64, 0.0, 0.96, 0.70, 0.12,"Cart-Worn Polished Cobble Carriageway","stone",{"pat": "cobble", "nx": 10, "ny": 12, "jit": 0.32, "wheelrut": True, "rough": 0.64, "nstr": 3.2}),
    ("macadam_gravel_lane",    "mineral", 1, 0.88, 0.90, 0.0, 0.98, 0.68, 0.0, "Compacted River-Gravel Macadam",    "stone", {"pat": "gravel", "rough": 0.90, "nstr": 2.8}),

    # 47..58: Roofing — Slates, Clay Tiles, Shingles & Seams (12)
    ("roof_slate_french",      "mineral", 1, 0.90, 0.70, 0.0, 0.12, 1.08, 0.0, "Layered Angers French Slate Shingles","roof", {"pat": "slate", "cols": 10, "rows": 14, "nstr": 2.9}),
    ("roof_slate_diamond",     "mineral", 1, 0.92, 0.68, 0.0, 0.12, 1.08, 0.0, "Diamond-Point Turret Slate",        "roof", {"pat": "diamond", "nstr": 3.0}),
    ("roof_slate_mossy",       "mineral", 1, 0.94, 0.76, 0.0, 0.18, 1.10, 0.0, "Lichen & Moss-Dusted Riverside Slate","roof",{"pat": "slate", "cols": 9, "rows": 13, "moss": 0.72, "nstr": 3.1}),
    ("roof_clay_terracotta",   "mineral", 6, 0.95, 0.78, 0.0, 0.12, 1.08, 0.0, "Curved Canal Terracotta Clay Tiles","roof", {"pat": "barrel", "cols": 10, "rows": 9, "tint": [1.04, 0.96, 0.90], "nstr": 3.1}),
    ("roof_clay_barrel",       "mineral", 6, 0.96, 0.76, 0.0, 0.12, 1.08, 0.0, "Deep Roman Barrel Clay Roof Tiles", "roof", {"pat": "barrel", "cols": 8, "rows": 8, "tint": [1.05, 0.97, 0.91], "nstr": 3.3}),
    ("roof_clay_weathered",    "mineral", 6, 0.96, 0.84, 0.0, 0.16, 1.10, 0.0, "Moss-Streaked Aged Clay Roof Tiles","roof", {"pat": "barrel", "cols": 10, "rows": 10, "moss": 0.60, "rough": 0.82, "nstr": 3.2}),
    ("roof_pantile_ridge",     "mineral", 6, 0.92, 0.76, 0.0, 0.12, 1.06, 0.0, "Interlocking S-Curve Pantile",      "roof", {"pat": "barrel", "cols": 12, "rows": 11, "nstr": 2.9}),
    ("wood_roof_shingle",      "wood",    2, 0.88, 0.82, 0.0, 0.14, 1.08, 0.0, "Split Cedar Wooden Roof Shingles",  "roof", {"pat": "slate", "cols": 12, "rows": 12, "tint": [1.03, 0.98, 0.92], "rough": 0.82, "nstr": 2.8}),
    ("roof_shingle_aged",      "wood",    2, 0.92, 0.86, 0.0, 0.18, 1.10, 0.0, "Silvered Boathouse Cedar Shingles", "roof", {"pat": "slate", "cols": 11, "rows": 11, "moss": 0.45, "rough": 0.86, "nstr": 3.0}),
    ("roof_lead_flashing",     "metal",   3, 0.74, 0.48, 0.84,0.12, 0.84, 0.9, "Hand-Dressed Lead Roof Flashing",   "roof", {"pat": "seam", "ribs": 8, "metal": 0.84, "rough": 0.48, "nstr": 2.4}),
    ("roof_copper_seam",       "metal",   3, 0.78, 0.46, 0.86,0.12, 0.84, 0.95,"Standing-Seam Patinated Copper Roof","roof", {"pat": "seam", "ribs": 10, "metal": 0.86, "moss": 0.45, "rough": 0.44, "tint": [0.92, 1.03, 0.98], "nstr": 2.5}),
    ("roof_tar_felt",          "mineral", 6, 0.82, 0.88, 0.0, 0.18, 1.02, 0.0, "Mineral-Grit Station Canopy Felt",  "stone",{"pat": "gravel", "rough": 0.88, "tint": [0.95, 0.96, 0.98], "nstr": 2.4}),

    # 59..78: Timber, Carpentry, Boats & Bark (20)
    ("wood_weathered_dock",    "wood",    2, 0.92, 0.84, 0.0, 0.98, 1.04, 0.0, "Weathered River-Oak Pier Planks",   "wood", {"planks": 8, "joints": 2, "rough": 0.84, "nstr": 2.7}),
    ("wood_structural_beam",   "wood",    2, 0.90, 0.82, 0.0, 0.96, 1.04, 0.0, "Rough-Hewn Structural Timber Beams","wood", {"planks": 4, "joints": 1, "rings": 7.0, "rough": 0.82, "nstr": 2.8}),
    ("wood_interior_oak",      "wood",    2, 0.70, 0.64, 0.0, 0.90, 1.00, 0.0, "Planed Warm Interior Oak",          "wood", {"planks": 7, "joints": 2, "rings": 5.0, "rough": 0.62, "nstr": 2.1}),
    ("wood_painted_shutter",   "wood",    2, 0.54, 0.66, 0.0, 0.86, 1.04, 0.0, "Brushed Painted Timber Trim",       "wood", {"planks": 10, "joints": 1, "rings": 3.5, "rough": 0.64, "nstr": 1.6}),
    ("wood_boat_clinker",      "wood",    2, 0.80, 0.48, 0.0, 0.80, 0.95, 0.35,"Oiled Cedar Clinker Skiff Planking", "wood", {"planks": 11, "joints": 1, "horiz": True, "rough": 0.46, "nstr": 2.5}),
    ("wood_parquet_chevron",   "wood",    2, 0.72, 0.56, 0.0, 0.88, 0.98, 0.18,"French Oak Chevron Atelier Parquet", "wood", {"pat": "chevron", "rough": 0.54, "nstr": 2.2}),
    ("wood_mill_waterwheel",   "wood",    2, 0.94, 0.68, 0.0, 0.98, 0.94, 0.15,"Water-Darkened Millwheel Oak",       "wood", {"planks": 9, "joints": 2, "rough": 0.66, "tint": [0.94, 0.97, 0.92], "nstr": 2.9}),
    ("wood_railway_sleeper",   "wood",    2, 0.96, 0.88, 0.0, 0.98, 0.94, 0.0, "Creosote-Soaked Railway Sleepers",  "wood", {"planks": 6, "joints": 1, "horiz": True, "rings": 8.0, "rough": 0.88, "nstr": 3.0}),
    ("wood_bakery_counter",    "wood",    2, 0.66, 0.52, 0.0, 0.86, 0.96, 0.22,"Flour-Dusted Beech Bakery Counter",  "wood", {"planks": 5, "joints": 1, "rough": 0.50, "tint": [1.04, 1.00, 0.94], "nstr": 1.9}),
    ("wood_bindery_shelf",     "wood",    2, 0.68, 0.54, 0.0, 0.88, 0.98, 0.18,"Waxed Walnut Bookbindery Shelving", "wood", {"planks": 6, "joints": 2, "rough": 0.52, "tint": [1.02, 0.96, 0.90], "nstr": 2.0}),
    ("wood_bridge_decking",    "wood",    2, 0.92, 0.82, 0.0, 0.98, 0.94, 0.0, "Heavy Footbridge Decking Planks",   "wood", {"planks": 10, "joints": 3, "horiz": True, "rough": 0.82, "nstr": 2.7}),
    ("wood_crate_stenciled",   "wood",    2, 0.84, 0.82, 0.0, 0.94, 1.02, 0.0, "Rough Pine Quay Cargo Crate",       "wood", {"pat": "panel", "cols": 2, "rows": 2, "rough": 0.82, "nstr": 2.4}),
    ("wood_wainscot_panel",    "wood",    2, 0.76, 0.60, 0.0, 0.88, 0.98, 0.12,"Molded Interior Wainscot Paneling",  "wood", {"pat": "panel", "cols": 3, "rows": 2, "rough": 0.58, "nstr": 2.3}),
    ("wood_fencing_split",     "wood",    2, 0.92, 0.86, 0.0, 0.96, 1.06, 0.0, "Split-Paling Orchard Garden Fence", "wood", {"planks": 14, "joints": 1, "rings": 6.5, "rough": 0.86, "nstr": 2.8}),
    ("wood_bench_slats",       "wood",    2, 0.78, 0.66, 0.0, 0.92, 1.02, 0.08,"Weathered Park Bench Ash Slats",     "wood", {"planks": 12, "joints": 1, "horiz": True, "rough": 0.66, "nstr": 2.2}),
    ("wood_barrel_stave",      "wood",    2, 0.86, 0.74, 0.0, 0.94, 1.00, 0.05,"Coopered Oak Wine & Rain Barrel",    "wood", {"planks": 12, "joints": 1, "rings": 5.5, "rough": 0.74, "nstr": 2.6}),
    ("wood_signboard_carved",  "wood",    2, 0.74, 0.58, 0.0, 0.88, 1.00, 0.15,"Varnished Carved Shop Signboard",    "wood", {"planks": 4, "joints": 1, "horiz": True, "rough": 0.56, "nstr": 2.0}),
    ("bark_rough_oak",         "nature",  5, 1.05, 0.92, 0.0, 0.96, 1.06, 0.0, "Deep-Fissured Deciduous Oak Bark",  "wood", {"pat": "bark", "nx": 12, "ny": 4, "nstr": 3.6}),
    ("bark_willow_birch",      "nature",  5, 0.92, 0.90, 0.0, 0.96, 1.06, 0.0, "Furrowed Riverside Willow Bark",    "wood", {"pat": "bark", "nx": 16, "ny": 5, "warp": 0.30, "tint": [0.99, 1.01, 0.98], "nstr": 3.1}),
    ("bark_conifer_scaly",     "nature",  5, 0.98, 0.90, 0.0, 0.96, 1.06, 0.0, "Plated Scaly Conifer Pine Bark",    "wood", {"pat": "bark", "nx": 9, "ny": 7, "warp": 0.16, "tint": [1.04, 0.96, 0.91], "nstr": 3.4}),

    # 79..92: Metals, Patinas & Industrial Ironwork (14)
    ("metal_forged_iron",      "metal",   3, 0.78, 0.50, 0.88,0.40, 0.88, 1.0, "Hand-Forged Wrought Structural Iron","metal",{"pat": "hammered", "rough": 0.50, "metal": 0.88, "nstr": 2.3}),
    ("metal_cast_lamppost",    "metal",   3, 0.68, 0.58, 0.82,0.45, 0.88, 1.0, "Sand-Cast Patinated Civic Ironwork","metal",{"pat": "hammered", "rough": 0.58, "metal": 0.82, "patina": 0.25, "nstr": 2.0}),
    ("metal_steel_rail",       "metal",   3, 0.56, 0.34, 0.94,0.25, 0.76, 1.0, "Brushed Rolled Railway Steel",      "metal",{"pat": "brushed", "bfx": 4, "bfy": 64, "rough": 0.32, "metal": 0.94, "nstr": 1.6}),
    ("metal_brass_polished",   "metal",   3, 0.52, 0.30, 0.95,0.22, 0.82, 1.0, "Satin-Brushed Architectural Brass", "metal",{"pat": "brushed", "bfx": 8, "bfy": 48, "rough": 0.28, "metal": 0.95, "tint": [1.05, 1.00, 0.88], "nstr": 1.5}),
    ("metal_bronze_verdigris", "metal",   3, 0.82, 0.44, 0.88,0.35, 0.84, 1.0, "Verdigris Patinated Sculptural Bronze","metal",{"pat": "hammered", "rough": 0.44, "metal": 0.88, "patina": 0.68, "nstr": 2.4}),
    ("metal_zinc_standing_seam","metal",  3, 0.74, 0.46, 0.85,0.12, 0.84, 1.0, "Parisian Standing-Seam Rolled Zinc","metal",{"pat": "seam", "ribs": 8, "rough": 0.46, "metal": 0.85, "nstr": 2.3}),
    ("metal_copper_oxidized",  "metal",   3, 0.76, 0.42, 0.90,0.30, 0.84, 1.0, "Oxidized Riverfront Copper Trim",   "metal",{"pat": "brushed", "rough": 0.40, "metal": 0.90, "patina": 0.52, "tint": [1.04, 0.95, 0.90], "nstr": 2.1}),
    ("metal_riveted_girder",   "metal",   3, 0.86, 0.52, 0.88,0.38, 0.84, 1.0, "Riveted Iron Footbridge Girder",    "metal",{"pat": "girder", "rough": 0.52, "metal": 0.88, "rust": 0.25, "nstr": 2.8}),
    ("metal_pewter_aged",      "metal",   3, 0.60, 0.44, 0.88,0.30, 0.84, 1.0, "Dull Satin Atelier Pewter",         "metal",{"pat": "brushed", "bfx": 16, "bfy": 16, "rough": 0.44, "metal": 0.88, "nstr": 1.7}),
    ("metal_galvanized_sheet", "metal",   3, 0.80, 0.48, 0.86,0.18, 0.84, 1.0, "Corrugated Galvanized Shed Sheet",  "metal",{"pat": "corrugated", "rough": 0.48, "metal": 0.86, "nstr": 2.7}),
    ("metal_clockwork_gilt",   "metal",   3, 0.48, 0.24, 0.96,0.20, 0.80, 1.0, "Gilded Clocktower Brass & Dial",    "metal",{"pat": "brushed", "rough": 0.24, "metal": 0.96, "tint": [1.06, 1.01, 0.86], "nstr": 1.4}),
    ("metal_anchor_rusted",    "metal",   3, 0.88, 0.68, 0.72,0.55, 0.88, 0.6, "Salt-Rusted Quay Mooring Iron",     "metal",{"pat": "hammered", "rough": 0.64, "metal": 0.76, "rust": 0.72, "nstr": 2.7}),
    ("metal_tinned_canister",  "metal",   3, 0.54, 0.36, 0.92,0.24, 0.82, 1.0, "Spun Tinned Bakery & Tea Ware",     "metal",{"pat": "brushed", "bfx": 52, "bfy": 6, "rough": 0.36, "metal": 0.92, "nstr": 1.6}),
    ("metal_enamel_sign",      "metal",   7, 0.46, 0.26, 0.35,0.25, 0.80, 0.95,"Vitreous Enameled Station Plaque",   "metal",{"pat": "brushed", "bfx": 14, "bfy": 14, "rough": 0.26, "metal": 0.35, "rust": 0.14, "nstr": 1.4}),

    # 93..104: Soils, Sands, Pebbles & Botanical Surfaces (12)
    ("ground_meadow_loam",     "nature",  5, 0.78, 0.92, 0.0, 0.96, 1.16, 0.0, "Layered Valley Pasture Loam & Turf","nature",{"pat": "loam", "fx": 10, "fy": 10, "rough": 0.92, "nstr": 2.5}),
    ("ground_riverbank_pebble","nature",  1, 0.92, 0.74, 0.0, 0.98, 1.02, 0.0, "Damp River-Smoothed Shingle Pebbles","nature",{"pat": "pebble", "nx": 16, "ny": 16, "rough": 0.72, "nstr": 3.2}),
    ("ground_garden_soil",     "nature",  5, 0.86, 0.94, 0.0, 0.98, 1.12, 0.0, "Tilled Dark Humus Garden Earth",    "nature",{"pat": "loam", "fx": 12, "fy": 12, "furrow": 0.85, "rough": 0.94, "nstr": 2.9}),
    ("ground_orchard_mulch",   "nature",  5, 0.88, 0.94, 0.0, 0.98, 1.12, 0.0, "Fallen Leaf & Bark Orchard Mulch",  "nature",{"pat": "loam", "fx": 16, "fy": 16, "vn": 24, "tint": [1.03, 0.98, 0.92], "nstr": 3.0}),
    ("ground_ballast_crushed", "mineral", 1, 0.98, 0.92, 0.0, 0.96, 0.86, 0.0, "Crushed Granite Railway Ballast",   "stone", {"pat": "gravel", "rough": 0.92, "nstr": 3.3}),
    ("ground_cobble_dirt",     "nature",  1, 0.86, 0.90, 0.0, 0.98, 1.06, 0.0, "Packed Footpath Earth & Stone Grit","nature",{"pat": "pebble", "nx": 22, "ny": 22, "rough": 0.90, "nstr": 2.7}),
    ("ground_moss_carpet",     "nature",  5, 0.84, 0.94, 0.0, 0.98, 1.14, 0.0, "Velvety Shaded Bank Moss Carpet",   "nature",{"pat": "loam", "fx": 18, "fy": 18, "tint": [0.92, 1.06, 0.90], "rough": 0.94, "nstr": 2.8}),
    ("ground_silt_sandbank",   "nature",  0, 0.70, 0.84, 0.0, 0.98, 0.96, 0.0, "Rippled Fine River Silt Sandbank",  "nature",{"pat": "loam", "fx": 6, "fy": 14, "furrow": 0.55, "rough": 0.84, "nstr": 2.1}),
    ("ground_hillside_scree",  "mineral", 1, 0.96, 0.90, 0.0, 0.96, 1.08, 0.0, "Loose Limestone Hillside Scree",    "nature",{"pat": "pebble", "nx": 13, "ny": 13, "rough": 0.90, "nstr": 3.3}),
    ("foliage_meadow_grass",   "nature",  5, 0.55, 0.82, 0.0, 0.96, 1.16, 0.0, "Fibrous Meadow Grass Blades",       "nature",{"pat": "grass", "rough": 0.82, "nstr": 2.2}),
    ("foliage_blossom_petal",  "nature",  5, 0.45, 0.78, 0.0, 0.90, 1.04, 0.0, "Delicate Veined Blossom Petals",    "nature",{"pat": "petal", "rough": 0.78, "nstr": 1.6}),
    ("foliage_ivy_wall",       "nature",  5, 0.78, 0.76, 0.0, 0.94, 1.08, 0.0, "Overlapping Climbing Wall Ivy",     "nature",{"pat": "ivy", "rough": 0.76, "nstr": 2.8}),

    # 105..120: Living Crafts — Fabrics, Ceramics, Leather, Paper & Glass (16)
    ("fabric_linen_woven",     "living",  4, 0.74, 0.90, 0.0, 0.96, 1.02, 0.0, "Plain-Woven Natural Hanging Linen", "living",{"pat": "weave", "freq": 46.0, "rough": 0.90, "nstr": 2.0}),
    ("fabric_canvas_awning",   "living",  4, 0.78, 0.92, 0.0, 0.96, 1.04, 0.0, "Heavy Ribbed Shopfront Awning Canvas","living",{"pat": "weave", "freq": 28.0, "rough": 0.92, "nstr": 2.2}),
    ("fabric_sailcloth_stitched","living",4, 0.76, 0.88, 0.0, 0.94, 1.02, 0.0, "Stitched Boatyard Sailcloth Duck",  "living",{"pat": "weave", "freq": 34.0, "rough": 0.88, "nstr": 2.1}),
    ("fabric_wool_tapestry",   "living",  4, 0.82, 0.94, 0.0, 0.96, 1.04, 0.0, "Textured Gallery Wool Tapestry",    "living",{"pat": "weave", "freq": 22.0, "rough": 0.94, "nstr": 2.4}),
    ("fabric_burlap_sack",     "living",  4, 0.88, 0.94, 0.0, 0.98, 1.04, 0.0, "Coarse Jute Mill & Flour Sack",     "living",{"pat": "weave", "freq": 18.0, "rough": 0.94, "nstr": 2.6}),
    ("fabric_awning_striped",  "living",  4, 0.78, 0.90, 0.0, 0.96, 1.04, 0.0, "Woven Striped Bakery & Cafe Awning","living",{"pat": "weave", "freq": 30.0, "stripes": True, "rough": 0.90, "nstr": 2.2}),
    ("ceramic_glazed_terracotta","living",7, 0.58, 0.30, 0.0, 0.35, 0.95, 1.0, "Wheel-Thrown Glazed Kiln Ceramic",  "living",{"pat": "ceramic", "rough": 0.28, "nstr": 1.6}),
    ("ceramic_porcelain_tile", "living",  7, 0.64, 0.26, 0.0, 0.30, 0.92, 0.95,"Subway Glazed Bakery Wall Tile",     "living",{"pat": "ceramic", "tile": True, "rough": 0.26, "nstr": 1.9}),
    ("ceramic_stoneware_jug",  "living",  7, 0.70, 0.52, 0.0, 0.65, 0.98, 0.45,"Matte Salt-Fired Stoneware Pottery","living",{"pat": "ceramic", "rough": 0.52, "nstr": 2.0}),
    ("paper_parchment_rag",    "living",  4, 0.48, 0.86, 0.0, 0.92, 0.96, 0.0, "Laid Cotton-Rag Paper & Folios",    "living",{"pat": "paper", "rough": 0.86, "nstr": 1.4}),
    ("paper_ledger_lined",     "living",  4, 0.46, 0.84, 0.0, 0.90, 0.96, 0.0, "Ruled Bindery Ledger Sheets",       "living",{"pat": "paper", "ruled": True, "rough": 0.84, "nstr": 1.3}),
    ("paper_blueprint_laid",   "living",  4, 0.48, 0.82, 0.0, 0.90, 0.96, 0.0, "Drafting Boatshop Chart Paper",     "living",{"pat": "paper", "ruled": True, "tint": [0.95, 0.99, 1.04], "rough": 0.82, "nstr": 1.4}),
    ("leather_bookbind",       "living",  4, 0.68, 0.56, 0.0, 0.80, 0.92, 0.2, "Grained Bindery Leather & Trim",    "living",{"pat": "leather", "rough": 0.54, "nstr": 2.2}),
    ("leather_tooled_folio",   "living",  4, 0.72, 0.48, 0.0, 0.78, 0.92, 0.3, "Burnished Tooled Folio Calfskin",   "living",{"pat": "leather", "rough": 0.46, "tint": [1.03, 0.97, 0.92], "nstr": 2.4}),
    ("glass_frosted_pane",     "living",  7, 0.35, 0.18, 0.0, 0.15, 0.70, 1.0, "Rippled Architectural Window Glass","living",{"pat": "glass", "rough": 0.16, "nstr": 1.2}),
    ("glass_leaded_atelier",   "living",  7, 0.58, 0.22, 0.0, 0.18, 0.74, 0.9, "Leaded Mullion Atelier Glass",      "living",{"pat": "glass", "leaded": True, "rough": 0.20, "nstr": 2.0}),

    # 121..127: Specialty Artisanal & Hydrological (7)
    ("water_spring_basin",     "nature",  7, 0.62, 0.16, 0.0, 0.20, 0.50, 1.0, "Mineral Spring Basin Water",        "nature",{"pat": "water", "rough": 0.14, "nstr": 2.0}),
    ("water_millrace_foam",    "nature",  7, 0.70, 0.24, 0.0, 0.25, 0.55, 0.8, "Aerated Millrace Foam & Ripple",    "nature",{"pat": "water", "rough": 0.22, "tint": [0.96, 1.02, 1.02], "nstr": 2.4}),
    ("masonry_arch_keystone",  "mineral", 1, 0.90, 0.74, 0.0, 0.94, 0.98, 0.0, "Dressed Viaduct Arch Keystone",     "stone", {"pat": "ashlar", "cols": 5, "rows": 5, "chisel": 0.60, "nstr": 2.9}),
    ("wood_lacquer_coach",     "wood",    2, 0.42, 0.32, 0.0, 0.50, 0.84, 0.75,"Hand-Lacquered Railway Coach Timber","wood",  {"planks": 8, "joints": 1, "horiz": True, "rough": 0.30, "nstr": 1.5}),
    ("metal_boiler_black",     "metal",   3, 0.72, 0.46, 0.88,0.35, 0.82, 0.9, "Blackened Riveted Locomotive Boiler","metal",{"pat": "girder", "rough": 0.44, "metal": 0.88, "nstr": 2.4}),
    ("stone_cobble_gutter",    "mineral", 1, 0.98, 0.68, 0.0, 0.98, 0.72, 0.1, "Channeled Street Drainage Gutter",  "stone", {"pat": "cobble", "nx": 8, "ny": 14, "jit": 0.25, "rough": 0.68, "nstr": 3.3}),
    ("plaster_cornice_molding","mineral", 0, 0.78, 0.80, 0.0, 0.92, 1.02, 0.0, "Molded Architectural Eave Cornice", "plaster",{"cornice": True, "tamp": 0.04, "crack_amp": 0.06, "nstr": 2.3}),
]


def make_material(mat_id: str, gen_kind: str, params: dict, size: int):
    seed = _seed(mat_id)
    if gen_kind == "neutral":
        albedo = np.ones((size, size, 3), dtype=np.float32)
        normal = np.stack([np.full((size, size), 0.5), np.full((size, size), 0.5), np.ones((size, size))], axis=-1).astype(np.float32)
        ormh = np.stack([np.ones((size, size)), np.full((size, size), 0.85), np.zeros((size, size)), np.full((size, size), 0.5)], axis=-1).astype(np.float32)
        return albedo, normal, ormh
    dispatch = {
        "brick": _gen_brick,
        "plaster": _gen_plaster,
        "stone": _gen_stone,
        "roof": _gen_roof,
        "wood": _gen_wood,
        "metal": _gen_metal,
        "nature": _gen_nature,
        "living": _gen_living,
    }
    return dispatch[gen_kind](size, seed, params)


def _write_import_2d_array(png_path: pathlib.Path, cols: int, rows: int, compress_mode: int = 2) -> None:
    imp = f"""[remap]

importer="2d_array_texture"
type="CompressedTexture2DArray"

[deps]

source_file="res://assets/world/materials/{png_path.name}"

[params]

compress/mode={compress_mode}
compress/high_quality=false
compress/lossy_quality=0.7
compress/uastc_level=0
compress/rdo_quality_loss=0.0
compress/hdr_compression=1
compress/channel_pack=0
mipmaps/generate=true
mipmaps/limit=-1
slices/horizontal={cols}
slices/vertical={rows}
"""
    png_path.with_suffix(".png.import").write_text(imp, encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser(description="Generate 128-layer multi-scale PBR material library + 8 micro-detail layers.")
    ap.add_argument("--out-dir", required=True, type=pathlib.Path)
    ap.add_argument("--size", type=int, default=512)
    ap.add_argument("--detail-size", type=int, default=512)
    ap.add_argument("--masters-dir", type=pathlib.Path)
    ap.add_argument("--hero-size", type=int, default=1024)
    ap.add_argument("--ultra-size", type=int, default=2048)
    ap.add_argument("--contact-sheet", type=pathlib.Path)
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    cols, rows = 16, 8
    assert len(MATERIAL_DEFS) == cols * rows, f"Expected {cols * rows}, got {len(MATERIAL_DEFS)}"
    S = args.size

    atlas_base = np.zeros((rows * S, cols * S, 3), dtype=np.uint8)
    atlas_ormh = np.zeros((rows * S, cols * S, 4), dtype=np.uint8)
    atlas_norm = np.zeros((rows * S, cols * S, 3), dtype=np.uint8)

    registry_materials = []
    for idx, mdef in enumerate(MATERIAL_DEFS):
        mat_id, cat, dgrp, nscale, rough, metal, absorb, sret, polish, title, gkind, params = mdef
        alb, nrm, ormh = make_material(mat_id, gkind, params, S)
        r_idx, c_idx = divmod(idx, cols)
        y0, x0 = r_idx * S, c_idx * S
        atlas_base[y0:y0 + S, x0:x0 + S] = np.clip(np.round(alb * 255.0), 0, 255).astype(np.uint8)
        atlas_ormh[y0:y0 + S, x0:x0 + S] = np.clip(np.round(ormh * 255.0), 0, 255).astype(np.uint8)
        atlas_norm[y0:y0 + S, x0:x0 + S] = np.clip(np.round(nrm * 255.0), 0, 255).astype(np.uint8)
        registry_materials.append({
            "layer": idx,
            "id": mat_id,
            "title": title,
            "category": cat,
            "detail_layer": dgrp,
            "normal_scale": nscale,
            "default_roughness": rough,
            "default_metallic": metal,
            "water_absorb": absorb,
            "snow_retention": sret,
            "polish": polish,
        })

    base_png = args.out_dir / "pbr_base_array.png"
    ormh_png = args.out_dir / "pbr_ormh_array.png"
    norm_png = args.out_dir / "pbr_normal_array.png"
    Image.fromarray(atlas_base, "RGB").save(base_png, compress_level=6)
    Image.fromarray(atlas_ormh, "RGBA").save(ormh_png, compress_level=6)
    Image.fromarray(atlas_norm, "RGB").save(norm_png, compress_level=6)
    _write_import_2d_array(base_png, cols, rows, compress_mode=2)
    _write_import_2d_array(ormh_png, cols, rows, compress_mode=2)
    _write_import_2d_array(norm_png, cols, rows, compress_mode=2)

    # 8 Distinct Micro-Detail Maps (4x2 Grid)
    DS = args.detail_size
    dcols, drows = 4, 2
    det_atlas = np.zeros((drows * DS, dcols * DS, 4), dtype=np.uint8)
    for di, dk in enumerate(DETAIL_LAYERS):
        dm = make_detail_map(dk, DS)
        dr, dc = divmod(di, dcols)
        det_atlas[dr * DS:(dr + 1) * DS, dc * DS:(dc + 1) * DS] = np.clip(np.round(dm * 255.0), 0, 255).astype(np.uint8)
    det_png = args.out_dir / "pbr_detail_array.png"
    Image.fromarray(det_atlas, "RGBA").save(det_png, compress_level=6)
    _write_import_2d_array(det_png, dcols, drows, compress_mode=2)

    # Optional 1024px & 2048px Curated Archival Masters for LYTHOMERE
    HERO_1024 = [
        "brick_flemish_bond", "brick_herringbone_paver", "plaster_lime_warm", "plaster_timber_infill",
        "stone_quay_ashlar", "stone_fountain_travertine", "pave_radial_plaza", "setts_cobble_street",
        "roof_slate_french", "roof_clay_terracotta", "wood_boat_clinker", "wood_parquet_chevron",
        "metal_bronze_verdigris", "metal_riveted_girder", "fabric_awning_striped", "glass_leaded_atelier",
    ]
    ULTRA_2048 = [
        "stone_quay_ashlar", "setts_cobble_street", "roof_slate_french", "wood_boat_clinker",
    ]
    if args.masters_dir:
        args.masters_dir.mkdir(parents=True, exist_ok=True)
        by_id = {m[0]: m for m in MATERIAL_DEFS}
        for mid in HERO_1024:
            m = by_id[mid]
            ms = args.ultra_size if mid in ULTRA_2048 else args.hero_size
            alb, nrm, ormh = make_material(mid, m[10], m[11], ms)
            mdir = args.masters_dir / f"{mid}_{ms}px"
            mdir.mkdir(parents=True, exist_ok=True)
            Image.fromarray(np.clip(np.round(alb * 255.0), 0, 255).astype(np.uint8), "RGB").save(mdir / "albedo.png", optimize=True)
            Image.fromarray(np.clip(np.round(nrm * 255.0), 0, 255).astype(np.uint8), "RGB").save(mdir / "normal.png", optimize=True)
            Image.fromarray(np.clip(np.round(ormh * 255.0), 0, 255).astype(np.uint8), "RGBA").save(mdir / "ormh.png", optimize=True)

    reg = {
        "format": "lythomere.pbr_material_registry",
        "version": 3,
        "layer_resolution": S,
        "detail_resolution": DS,
        "grid": [cols, rows],
        "detail_grid": [dcols, drows],
        "arrays": {
            "base": "res://assets/world/materials/pbr_base_array.png",
            "ormh": "res://assets/world/materials/pbr_ormh_array.png",
            "normal": "res://assets/world/materials/pbr_normal_array.png",
            "detail": "res://assets/world/materials/pbr_detail_array.png",
        },
        "detail_layers": DETAIL_LAYERS,
        "materials": registry_materials,
    }
    (args.out_dir / "registry.json").write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")

    if args.contact_sheet:
        args.contact_sheet.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(atlas_base, "RGB").resize((2048, 1024), Image.Resampling.LANCZOS).save(args.contact_sheet, quality=92)
        Image.fromarray(atlas_norm, "RGB").resize((2048, 1024), Image.Resampling.LANCZOS).save(
            args.contact_sheet.with_name(args.contact_sheet.stem + "_normals.jpg"), quality=92
        )

    print(f"MATERIAL_FORGE_V3_DONE layers={len(MATERIAL_DEFS)} detail={len(DETAIL_LAYERS)} res={S}x{S} out={args.out_dir}")


if __name__ == "__main__":
    main()
