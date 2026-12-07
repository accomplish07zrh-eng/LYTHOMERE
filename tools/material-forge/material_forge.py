#!/usr/bin/env python3
"""
LYTHOMERE / Aureth World — Open Procedural Multi-Scale Physical Material Forge.
Generates 41 genuinely distinct, seamlessly tileable PBR materials (Albedo, Tangent-Space Normal,
ORMH = [Cavity AO, Roughness, Metallic, Height]) + 4 dedicated seamless Micro-Detail maps,
outputs Godot-native Texture2DArray atlas grids + .import configs + open registry.json +
optional high-resolution (1024px) archival masters and visual contact sheets.
"""
import argparse
import json
import math
import pathlib
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image


# ── Seamless periodic noise & Voronoi primitives (100% tileable, zero seams) ──

def _rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def periodic_value_noise(size: int, freq_x: int, freq_y: int, seed: int) -> np.ndarray:
    """Bilinear-quintic periodic value noise on [0, 1] with exact integer tiling."""
    r = _rng(seed)
    grid = r.random((freq_y, freq_x), dtype=np.float32)
    y = np.linspace(0.0, freq_y, size, endpoint=False, dtype=np.float32)
    x = np.linspace(0.0, freq_x, size, endpoint=False, dtype=np.float32)
    y0 = np.floor(y).astype(np.int32) % freq_y
    x0 = np.floor(x).astype(np.int32) % freq_x
    y1 = (y0 + 1) % freq_y
    x1 = (x0 + 1) % freq_x
    fy = y - np.floor(y)
    fx = x - np.floor(x)
    # C2 quintic smoothstep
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
        fx = min(size // 2, base_fx * (1 << o))
        fy = min(size // 2, base_fy * (1 << o))
        acc += amp * periodic_value_noise(size, max(2, fx), max(2, fy), seed + o * 101)
        norm += amp
        amp *= persistence
    return acc / max(norm, 1e-6)


def periodic_voronoi(size: int, nx: int, ny: int, jitter: float, seed: int):
    """Periodic cellular Voronoi returning (f1, f2_minus_f1, cell_id_hash)."""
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


def height_to_normal_and_ao(height: np.ndarray, strength: float = 2.8, ao_radius: float = 2.5):
    """Compute exact periodic Scharr tangent-space Normal (OpenGL +Y up) & crevice Cavity AO."""
    h = np.clip(height, 0.0, 1.0).astype(np.float32)
    # Periodic Scharr 3x3 gradient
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
    ny = dy  # Godot OpenGL tangent-space +Y
    nz = np.ones_like(h)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    normal = np.stack([(nx * inv_len) * 0.5 + 0.5, (ny * inv_len) * 0.5 + 0.5, (nz * inv_len) * 0.5 + 0.5], axis=-1)
    # Multi-scale crevice AO from local height depression relative to blurred neighborhood
    blur_s = gaussian_filter(h, sigma=ao_radius, mode="wrap")
    blur_l = gaussian_filter(h, sigma=ao_radius * 3.0, mode="wrap")
    cavity = np.clip(1.0 - np.maximum(0.0, blur_s - h) * 2.2 - np.maximum(0.0, blur_l - h) * 1.1, 0.35, 1.0)
    return np.clip(normal, 0.0, 1.0), cavity.astype(np.float32)


def _norm_albedo(rgb: np.ndarray, target_mean: float = 0.90) -> np.ndarray:
    """Keep authored Brumère vertex-color photometric balance intact while preserving high-contrast micro-detail."""
    cur = float(rgb.mean())
    if cur > 1e-4:
        rgb = rgb * (target_mean / cur)
    return np.clip(rgb, 0.22, 1.0).astype(np.float32)


def _smoothstep(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - e0) / max(1e-6, e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _bricks_pattern(size: int, cols: int, rows: int, mortar_w: float, seed: int, stagger: float = 0.5, irregularity: float = 0.0):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    if irregularity > 0.0:
        wx = (periodic_fbm(size, 6, 6, 3, seed + 5) - 0.5) * irregularity
        wy = (periodic_fbm(size, 6, 6, 3, seed + 9) - 0.5) * irregularity
        xx = (xx + wx) % 1.0
        yy = (yy + wy) % 1.0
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
    mx = _smoothstep(mortar_w * 0.45, mortar_w * 1.4, edge_x)
    my = _smoothstep(mortar_w * 0.45, mortar_w * 1.4, edge_y * (cols / float(rows)))
    face = mx * my
    return face, tile_tone, tile_tilt, fx, fy


# ── 41 Distinct Physically Authored PBR Material Generators ──────────────────

def make_material(mat_id: str, size: int):
    """Returns (albedo_rgb, normal_rgb, ormh_rgba) all float32 in [0, 1]."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    seed = abs(hash(mat_id)) % 100000 + 17

    if mat_id == "neutral_solid":
        albedo = np.ones((size, size, 3), dtype=np.float32)
        normal = np.stack([np.full((size, size), 0.5), np.full((size, size), 0.5), np.ones((size, size))], axis=-1).astype(np.float32)
        ormh = np.stack([np.ones((size, size)), np.full((size, size), 0.85), np.zeros((size, size)), np.full((size, size), 0.5)], axis=-1).astype(np.float32)
        return albedo, normal, ormh

    # ── ARCHITECTURAL MINERAL (12 + 2) ──
    if mat_id in ("brick_aged_kiln", "brick_soot_industrial"):
        soot = (mat_id == "brick_soot_industrial")
        # Fine European brickwork (8x16 courses with pale lime mortar matching Brumère architectural subtlety)
        face, tone, tilt, fx, fy = _bricks_pattern(size, 8 if not soot else 7, 16 if not soot else 14, 0.024, seed, irregularity=0.0025)
        grain = periodic_fbm(size, 18, 18, 4, seed + 33)
        pits = _smoothstep(0.68, 0.90, periodic_fbm(size, 32, 32, 3, seed + 71))
        h = np.clip(0.32 + face * (0.50 + 0.12 * grain + 0.06 * tilt - 0.12 * pits) + (1.0 - face) * 0.10 * grain, 0.0, 1.0)
        normal, ao = height_to_normal_and_ao(h, strength=2.6 if soot else 2.0, ao_radius=1.8)
        ao = np.clip(0.55 + 0.45 * ao, 0.55, 1.0)
        brick_col = np.stack([
            0.88 + 0.10 * tone + 0.05 * grain - (0.07 if soot else 0.0),
            0.84 + 0.09 * tone + 0.04 * grain - (0.08 if soot else 0.0),
            0.82 + 0.08 * tone + 0.04 * grain - (0.06 if soot else 0.0),
        ], axis=-1)
        mortar_col = np.stack([0.87 + 0.05 * grain, 0.86 + 0.05 * grain, 0.83 + 0.05 * grain], axis=-1) * (0.84 if soot else 1.0)
        albedo = _norm_albedo(mortar_col * (1.0 - face[..., None]) + brick_col * face[..., None], 0.89 if soot else 0.92)
        rough = np.clip(0.94 * (1.0 - face) + (0.76 + 0.14 * grain) * face, 0.48, 0.98)
        metal = np.zeros_like(h)
        return albedo, normal, np.stack([ao, rough, metal, h], axis=-1)

    if mat_id in ("plaster_lime_warm", "plaster_weathered_damp", "interior_warm_plaster"):
        damp = (mat_id == "plaster_weathered_damp")
        interior = (mat_id == "interior_warm_plaster")
        broad = periodic_fbm(size, 4, 4, 4, seed + 11)
        trowel = np.sin((xx * 6.0 + broad * 1.8) * math.tau) * 0.5 + 0.5
        sand = periodic_fbm(size, 32, 32, 3, seed + 45)
        f1, edge, _ = periodic_voronoi(size, 5, 5, 0.85, seed + 91)
        cracks = (1.0 - _smoothstep(0.0, 0.018 if damp else 0.010, edge)) * (0.45 if damp else 0.12)
        h = np.clip(0.50 + 0.22 * broad + (0.14 if not interior else 0.06) * trowel + 0.10 * sand - 0.35 * cracks, 0.0, 1.0)
        normal, ao = height_to_normal_and_ao(h, strength=1.5 if interior else (2.4 if damp else 1.8), ao_radius=2.6)
        base = 0.86 + 0.10 * broad + 0.05 * sand - 0.16 * cracks
        albedo = _norm_albedo(np.stack([
            base * (1.01 if not damp else 0.98),
            base * 1.00,
            base * (0.98 if not damp else 1.01),
        ], axis=-1), 0.93 if interior else 0.91)
        rough = np.clip((0.86 if interior else 0.88) + 0.08 * sand - 0.06 * trowel, 0.68, 0.98)
        return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)

    if mat_id in ("stone_quay_ashlar", "stone_civic_dressed", "stone_mossy_cobble_step"):
        quay = (mat_id == "stone_quay_ashlar")
        step = (mat_id == "stone_mossy_cobble_step")
        dressed = (mat_id == "stone_civic_dressed")
        face, tone, tilt, fx, fy = _bricks_pattern(
            size, 4, 6 if quay else 7, 0.020 if quay else 0.014, seed, irregularity=0.004 if quay else 0.0025
        )
        mineral = periodic_fbm(size, 12, 12, 4, seed + 19)
        chisel = np.sin(xx * 96.0 * math.tau + mineral * 3.0) * 0.5 + 0.5
        h_base = 0.36 if dressed else 0.20
        h_span = 0.48 if dressed else 0.64
        h = np.clip(h_base + face * (h_span + 0.12 * mineral + 0.04 * chisel + 0.05 * tilt) + (1.0 - face) * 0.10 * mineral, 0.0, 1.0)
        normal, ao = height_to_normal_and_ao(h, strength=2.8 if quay else (1.7 if dressed else 2.4), ao_radius=2.2)
        if dressed:
            ao = np.clip(0.62 + 0.38 * ao, 0.62, 1.0)
        moss = (1.0 - face) * _smoothstep(0.45, 0.78, periodic_fbm(size, 8, 8, 3, seed + 63)) * (0.72 if (quay or step) else 0.08)
        s_rgb = np.stack([
            0.88 + 0.09 * tone + 0.05 * mineral,
            0.89 + 0.08 * tone + 0.05 * mineral,
            0.87 + 0.08 * tone + 0.04 * mineral,
        ], axis=-1)
        m_base = 0.81 if dressed else 0.72
        m_rgb = np.stack([m_base - 0.10 * moss, m_base + 0.01 + 0.07 * moss, m_base - 0.03 - 0.08 * moss], axis=-1)
        albedo = _norm_albedo(m_rgb * (1.0 - face[..., None]) + s_rgb * face[..., None], 0.92 if dressed else 0.90)
        rough = np.clip(0.92 * (1.0 - face) + (0.68 + 0.16 * mineral - (0.08 if step else 0.0)) * face, 0.48, 0.97)
        return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)

    if mat_id == "stone_hillside_rubble":
        f1, edge, cid = periodic_voronoi(size, 7, 10, 0.78, seed)
        face = _smoothstep(0.035, 0.11, edge)
        rock = periodic_fbm(size, 16, 16, 4, seed + 29)
        h = np.clip(0.15 + face * (0.62 + 0.22 * rock + 0.12 * cid) + (1.0 - face) * 0.15 * rock, 0.0, 1.0)
        normal, ao = height_to_normal_and_ao(h, strength=3.8, ao_radius=3.0)
        col = np.stack([
            0.78 + 0.16 * cid + 0.08 * rock,
            0.79 + 0.14 * cid + 0.08 * rock,
            0.76 + 0.12 * cid + 0.07 * rock,
        ], axis=-1)
        mortar = np.stack([0.64 + 0.08 * rock, 0.65 + 0.08 * rock, 0.60 + 0.07 * rock], axis=-1)
        albedo = _norm_albedo(mortar * (1.0 - face[..., None]) + col * face[..., None], 0.89)
        rough = np.clip(0.95 * (1.0 - face) + (0.76 + 0.14 * rock) * face, 0.55, 0.98)
        return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)

    if mat_id == "pave_flagstone_square":
        face, tone, tilt, fx, fy = _bricks_pattern(size, 4, 4, 0.020, seed, stagger=0.33, irregularity=0.003)
        wear = periodic_fbm(size, 10, 10, 4, seed + 41)
        h = np.clip(0.20 + face * (0.68 + 0.10 * wear + 0.05 * tilt) + (1.0 - face) * 0.14 * wear, 0.0, 1.0)
        normal, ao = height_to_normal_and_ao(h, strength=2.6, ao_radius=2.5)
        col = np.stack([0.85 + 0.11 * tone + 0.06 * wear, 0.86 + 0.10 * tone + 0.06 * wear, 0.84 + 0.09 * tone + 0.05 * wear], axis=-1)
        joint = np.stack([0.68 + 0.06 * wear, 0.69 + 0.06 * wear, 0.65 + 0.06 * wear], axis=-1)
        albedo = _norm_albedo(joint * (1.0 - face[..., None]) + col * face[..., None], 0.91)
        rough = np.clip(0.93 * (1.0 - face) + (0.64 + 0.18 * wear) * face, 0.45, 0.97)
        return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)

    if mat_id == "setts_cobble_street":
        face, tone, tilt, fx, fy = _bricks_pattern(size, 10, 14, 0.055, seed, stagger=0.5, irregularity=0.008)
        # Crowned dome profile on each granite cobble sett!
        dome = np.clip(1.0 - 1.65 * ((fx - 0.5) ** 2 + (fy - 0.5) ** 2), 0.0, 1.0)
        granite = periodic_fbm(size, 28, 28, 4, seed + 55)
        h = np.clip(0.10 + face * (0.48 + 0.34 * dome + 0.08 * granite + 0.06 * tilt) + (1.0 - face) * 0.12 * granite, 0.0, 1.0)
        normal, ao = height_to_normal_and_ao(h, strength=4.0, ao_radius=2.0)
        moss = (1.0 - face) * _smoothstep(0.45, 0.80, periodic_fbm(size, 8, 8, 3, seed + 88))
        stone_c = np.stack([0.82 + 0.14 * tone + 0.08 * granite, 0.83 + 0.13 * tone + 0.08 * granite, 0.86 + 0.12 * tone + 0.07 * granite], axis=-1)
        gap_c = np.stack([0.58 - 0.10 * moss, 0.61 + 0.08 * moss, 0.56 - 0.08 * moss], axis=-1)
        albedo = _norm_albedo(gap_c * (1.0 - face[..., None]) + stone_c * face[..., None], 0.89)
        # Worn smooth granite crowns (0.52) vs rough gritty gaps (0.94)!
        rough = np.clip(0.95 * (1.0 - face) + (0.50 + 0.24 * (1.0 - dome) + 0.10 * granite) * face, 0.42, 0.98)
        return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)

    if mat_id == "macadam_gravel_lane":
        f1, edge, cid = periodic_voronoi(size, 28, 28, 0.92, seed)
        peb = _smoothstep(0.02, 0.22, edge)
        dust = periodic_fbm(size, 12, 12, 4, seed + 23)
        tracks = 0.5 + 0.5 * np.cos(xx * 2.0 * math.tau)
        h = np.clip(0.28 + 0.34 * peb + 0.26 * dust + 0.08 * cid, 0.0, 1.0)
        normal, ao = height_to_normal_and_ao(h, strength=3.0, ao_radius=1.8)
        v = 0.78 + 0.16 * dust + 0.10 * cid * peb - 0.04 * tracks
        albedo = _norm_albedo(np.stack([v * 1.01, v, v * 0.98], axis=-1), 0.90)
        rough = np.clip(0.84 + 0.12 * dust - 0.08 * peb, 0.65, 0.98)
        return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)

    if mat_id == "roof_slate_french":
        face, tone, tilt, fx, fy = _bricks_pattern(size, 8, 12, 0.024, seed, stagger=0.5, irregularity=0.002)
        strata = periodic_fbm(size, 8, 32, 4, seed + 61)
        overlap = 0.35 + 0.65 * fy  # lower edge steps up cleanly
        h = np.clip(0.14 + face * (0.45 + 0.35 * overlap + 0.08 * strata + 0.05 * tilt), 0.0, 1.0)
        normal, ao = height_to_normal_and_ao(h, strength=3.4, ao_radius=2.0)
        lichen = _smoothstep(0.76, 0.90, periodic_fbm(size, 12, 12, 3, seed + 77)) * 0.35
        albedo = _norm_albedo(np.stack([
            0.80 + 0.14 * tone + 0.06 * strata + 0.06 * lichen,
            0.83 + 0.13 * tone + 0.06 * strata + 0.09 * lichen,
            0.88 + 0.12 * tone + 0.05 * strata - 0.04 * lichen,
        ], axis=-1) * (0.76 + 0.24 * face[..., None]), 0.89)
        rough = np.clip(0.60 + 0.18 * strata + 0.20 * lichen + 0.25 * (1.0 - face), 0.45, 0.95)
        return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)

    if mat_id == "roof_clay_terracotta":
        cols, rows = 10, 8
        rx = xx * cols
        ry = yy * rows
        col_i = np.floor(rx).astype(np.int32) % cols
        row_i = np.floor(ry).astype(np.int32) % rows
        fx = rx - np.floor(rx)
        fy = ry - np.floor(ry)
        r = _rng(seed)
        tone = r.random((rows, cols)).astype(np.float32)[row_i, col_i]
        flute = np.sin(fx * math.pi) ** 1.35  # curved canal terracotta barrel profile!
        lip = _smoothstep(0.0, 0.10, fy)
        clay = periodic_fbm(size, 16, 16, 4, seed + 13)
        h = np.clip(0.12 + 0.62 * flute * (0.65 + 0.35 * fy) * lip + 0.12 * clay, 0.0, 1.0)
        normal, ao = height_to_normal_and_ao(h, strength=3.8, ao_radius=2.2)
        albedo = _norm_albedo(np.stack([
            0.84 + 0.14 * tone + 0.08 * flute + 0.05 * clay,
            0.80 + 0.12 * tone + 0.07 * flute + 0.05 * clay,
            0.76 + 0.10 * tone + 0.05 * flute + 0.04 * clay,
        ], axis=-1) * (0.72 + 0.28 * lip[..., None]), 0.90)
        rough = np.clip(0.72 + 0.16 * clay + 0.14 * (1.0 - flute), 0.52, 0.96)
        return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)

    # ── WOOD & TIMBER (6 + 1) ──
    if mat_id in ("wood_weathered_dock", "wood_structural_beam", "wood_interior_oak", "wood_painted_shutter", "wood_boat_clinker", "wood_roof_shingle"):
        planks = 6 if mat_id in ("wood_weathered_dock", "wood_boat_clinker") else (4 if mat_id == "wood_structural_beam" else 8)
        seam_w = 0.022 if mat_id in ("wood_weathered_dock", "wood_roof_shingle") else 0.012
        face, tone, tilt, fx, fy = _bricks_pattern(size, 2 if mat_id != "wood_roof_shingle" else 8, planks, seam_w, seed, stagger=0.45 if mat_id != "wood_boat_clinker" else 0.0)
        # Authentic anisotropic woodgrain rings + fibrous streaks
        warp = periodic_fbm(size, 4, 10, 3, seed + 21) * 0.45
        rings = np.sin((yy * planks * 3.5 + warp * 5.0 + tone * 2.0) * math.tau) * 0.5 + 0.5
        fibres = periodic_fbm(size, 4, 48, 4, seed + 37)
        if mat_id == "wood_boat_clinker":
            clinker = 0.45 + 0.55 * fy
            h = np.clip(0.16 + face * (0.42 + 0.34 * clinker + 0.12 * fibres + 0.06 * rings), 0.0, 1.0)
        elif mat_id == "wood_painted_shutter":
            h = np.clip(0.28 + face * (0.58 + 0.08 * fibres + 0.04 * rings), 0.0, 1.0)
        else:
            h = np.clip(0.14 + face * (0.62 + 0.16 * fibres + 0.10 * rings + 0.05 * tilt), 0.0, 1.0)
        strength = 1.6 if mat_id == "wood_painted_shutter" else (3.4 if mat_id in ("wood_weathered_dock", "wood_structural_beam") else 2.4)
        normal, ao = height_to_normal_and_ao(h, strength=strength, ao_radius=2.0)
        v = 0.78 + 0.14 * tone + 0.10 * fibres + 0.06 * rings
        if mat_id == "wood_painted_shutter":
            v = 0.88 + 0.06 * tone + 0.05 * fibres
        albedo = _norm_albedo(np.stack([v * 1.02, v * 1.00, v * 0.97], axis=-1) * (0.68 + 0.32 * face[..., None]), 0.90)
        base_r = {"wood_boat_clinker": 0.42, "wood_interior_oak": 0.58, "wood_painted_shutter": 0.62, "wood_weathered_dock": 0.84, "wood_structural_beam": 0.80, "wood_roof_shingle": 0.82}[mat_id]
        rough = np.clip(base_r + 0.14 * (1.0 - rings) + 0.18 * (1.0 - face), 0.32, 0.97)
        return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)

    if mat_id in ("bark_rough_oak", "bark_willow_birch", "bark_conifer_scaly"):
        if mat_id == "bark_conifer_scaly":
            f1, edge, cid = periodic_voronoi(size, 8, 14, 0.72, seed)
            plates = _smoothstep(0.03, 0.16, edge)
            grain = periodic_fbm(size, 12, 32, 4, seed + 17)
            h = np.clip(0.14 + plates * (0.64 + 0.18 * grain + 0.10 * cid), 0.0, 1.0)
        else:
            f_x = 18 if mat_id == "bark_rough_oak" else 24
            ridge = periodic_fbm(size, f_x, 4, 4, seed + 19)
            warp = periodic_fbm(size, 6, 6, 3, seed + 31)
            furrows = np.abs(np.sin((xx * (10.0 if mat_id == "bark_rough_oak" else 14.0) + warp * 1.2) * math.tau))
            h = np.clip(0.12 + 0.52 * furrows + 0.34 * ridge, 0.0, 1.0)
        normal, ao = height_to_normal_and_ao(h, strength=4.2, ao_radius=2.4)
        v = 0.72 + 0.28 * h
        albedo = _norm_albedo(np.stack([v * 1.02, v, v * 0.96], axis=-1), 0.88)
        rough = np.clip(0.92 - 0.12 * h, 0.74, 0.98)
        return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)

    # ── METALS (6) ──
    if mat_id in ("metal_forged_iron", "metal_cast_lamppost", "metal_steel_rail", "metal_brass_polished", "metal_bronze_verdigris", "metal_zinc_standing_seam"):
        if mat_id == "metal_zinc_standing_seam":
            seams = _smoothstep(0.025, 0.055, np.minimum((xx * 6.0) % 1.0, 1.0 - ((xx * 6.0) % 1.0)))
            ox = periodic_fbm(size, 8, 8, 4, seed + 27)
            h = np.clip(0.82 * (1.0 - seams) + (0.38 + 0.16 * ox) * seams, 0.0, 1.0)
            normal, ao = height_to_normal_and_ao(h, strength=2.6, ao_radius=2.0)
            albedo = _norm_albedo(np.stack([0.84 + 0.12 * ox, 0.86 + 0.12 * ox, 0.88 + 0.10 * ox], axis=-1), 0.91)
            rough = np.clip(0.42 + 0.24 * ox, 0.30, 0.76)
            metal = np.clip(0.88 - 0.14 * ox, 0.65, 0.98)
            return albedo, normal, np.stack([ao, rough, metal, h], axis=-1)
        if mat_id == "metal_bronze_verdigris":
            f1, edge, _ = periodic_voronoi(size, 10, 10, 0.9, seed + 11)
            hammer = periodic_fbm(size, 12, 12, 4, seed + 23)
            brush = periodic_fbm(size, 32, 6, 3, seed + 41)
            h = np.clip(0.32 + 0.42 * hammer + 0.18 * (1.0 - f1) + 0.08 * brush, 0.0, 1.0)
            normal, ao = height_to_normal_and_ao(h, strength=2.4, ao_radius=2.5)
            # Subtle refined verdigris patina settled delicately in recessed bronze crevices
            verdigris = _smoothstep(0.54, 0.26, h) * _smoothstep(0.42, 0.78, periodic_fbm(size, 6, 6, 3, seed + 77))
            albedo = _norm_albedo(np.stack([
                0.91 + 0.07 * brush - 0.07 * verdigris,
                0.90 + 0.07 * brush + 0.04 * verdigris,
                0.88 + 0.06 * brush + 0.04 * verdigris,
            ], axis=-1), 0.92)
            rough = np.clip(0.28 + 0.14 * (1.0 - brush) + 0.52 * verdigris, 0.20, 0.88)
            metal = np.clip(0.96 - 0.80 * verdigris, 0.10, 1.0)
            return albedo, normal, np.stack([ao, rough, metal, h], axis=-1)
        if mat_id == "metal_steel_rail" or mat_id == "metal_brass_polished":
            aniso = periodic_fbm(size, 4, 48, 4, seed + 15)
            micro = periodic_fbm(size, 24, 24, 3, seed + 47)
            h = np.clip(0.45 + 0.28 * aniso + 0.12 * micro, 0.0, 1.0)
            normal, ao = height_to_normal_and_ao(h, strength=1.4, ao_radius=1.8)
            v = 0.86 + 0.12 * aniso + 0.04 * micro
            albedo = _norm_albedo(np.stack([v, v, v], axis=-1), 0.93)
            rough = np.clip((0.26 if mat_id == "metal_brass_polished" else 0.30) + 0.16 * (1.0 - aniso), 0.18, 0.58)
            metal = np.full_like(h, 0.96)
            return albedo, normal, np.stack([ao, rough, metal, h], axis=-1)
        # Forged iron / Cast lamppost
        cast = (mat_id == "metal_cast_lamppost")
        f1, _, _ = periodic_voronoi(size, 14 if not cast else 26, 14 if not cast else 26, 0.9, seed)
        grain = periodic_fbm(size, 24, 24, 4, seed + 39)
        h = np.clip(0.36 + 0.36 * (1.0 - np.clip(f1, 0.0, 1.0)) + 0.26 * grain, 0.0, 1.0)
        normal, ao = height_to_normal_and_ao(h, strength=2.2 if not cast else 1.8, ao_radius=2.0)
        patina = _smoothstep(0.62, 0.88, periodic_fbm(size, 8, 8, 3, seed + 83))
        v = 0.84 + 0.14 * h - 0.06 * patina
        albedo = _norm_albedo(np.stack([v * (1.0 + 0.04 * patina), v, v * (1.0 - 0.03 * patina)], axis=-1), 0.90)
        rough = np.clip((0.44 if not cast else 0.56) + 0.22 * (1.0 - h) + 0.22 * patina, 0.30, 0.88)
        metal = np.clip(0.90 - 0.45 * patina, 0.35, 0.96)
        return albedo, normal, np.stack([ao, rough, metal, h], axis=-1)

    # ── NATURE & GROUND (5) ──
    if mat_id in ("ground_meadow_loam", "ground_garden_soil", "ground_riverbank_pebble"):
        if mat_id == "ground_riverbank_pebble":
            f1, edge, cid = periodic_voronoi(size, 16, 16, 0.92, seed)
            peb = _smoothstep(0.03, 0.20, edge) * np.clip(1.0 - f1 * 1.1, 0.0, 1.0)
            silt = periodic_fbm(size, 16, 16, 4, seed + 23)
            h = np.clip(0.18 + 0.66 * peb + 0.16 * silt, 0.0, 1.0)
            normal, ao = height_to_normal_and_ao(h, strength=3.6, ao_radius=2.2)
            v = 0.78 + 0.18 * cid * peb + 0.10 * silt
            albedo = _norm_albedo(np.stack([v, v * 1.01, v * 0.99], axis=-1), 0.89)
            rough = np.clip(0.86 - 0.34 * peb, 0.42, 0.95)
            return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)
        turf = periodic_fbm(size, 8, 8, 5, seed + 17)
        fine = periodic_fbm(size, 32, 32, 3, seed + 49)
        clump = periodic_fbm(size, 16, 16, 3, seed + 73)
        if mat_id == "ground_garden_soil":
            furrow = np.sin(yy * 12.0 * math.tau + turf * 1.5) * 0.5 + 0.5
            h = np.clip(0.22 + 0.38 * furrow + 0.26 * fine + 0.14 * clump, 0.0, 1.0)
        else:
            h = np.clip(0.24 + 0.42 * turf + 0.22 * fine + 0.12 * clump, 0.0, 1.0)
        normal, ao = height_to_normal_and_ao(h, strength=2.8, ao_radius=2.4)
        v = 0.82 + 0.14 * turf + 0.08 * fine
        albedo = _norm_albedo(np.stack([v * 0.99, v * 1.02, v * 0.97], axis=-1), 0.91)
        rough = np.clip(0.88 + 0.09 * fine, 0.74, 0.98)
        return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)

    if mat_id in ("foliage_meadow_grass", "foliage_blossom_petal"):
        veins = periodic_fbm(size, 6, 32, 4, seed + 13) if mat_id == "foliage_meadow_grass" else periodic_fbm(size, 16, 16, 4, seed + 13)
        h = np.clip(0.35 + 0.45 * veins, 0.0, 1.0)
        normal, ao = height_to_normal_and_ao(h, strength=1.6, ao_radius=1.8)
        v = 0.86 + 0.14 * veins
        albedo = _norm_albedo(np.stack([v, v * 1.01, v], axis=-1), 0.93)
        rough = np.clip(0.76 + 0.14 * (1.0 - veins), 0.58, 0.94)
        return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)

    # ── LIVING, FABRIC, CERAMIC, PAPER, LEATHER, GLASS, BASIN ──
    if mat_id in ("fabric_linen_woven", "fabric_canvas_awning"):
        threads = 48 if mat_id == "fabric_linen_woven" else 28
        warp_t = np.sin(xx * threads * math.tau) * 0.5 + 0.5
        weft_t = np.sin(yy * threads * math.tau) * 0.5 + 0.5
        checker = ((np.floor(xx * threads).astype(np.int32) + np.floor(yy * threads).astype(np.int32)) & 1).astype(np.float32)
        weave = warp_t * checker + weft_t * (1.0 - checker)
        slub = periodic_fbm(size, 8, 8, 3, seed + 29)
        h = np.clip(0.28 + 0.46 * weave + 0.18 * slub, 0.0, 1.0)
        normal, ao = height_to_normal_and_ao(h, strength=2.2, ao_radius=1.6)
        v = 0.84 + 0.12 * weave + 0.06 * slub
        albedo = _norm_albedo(np.stack([v, v, v * 0.99], axis=-1), 0.92)
        rough = np.clip(0.88 + 0.08 * (1.0 - weave), 0.74, 0.98)
        return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)

    if mat_id == "ceramic_glazed_terracotta":
        rings = np.sin(yy * 28.0 * math.tau + periodic_fbm(size, 4, 8, 2, seed) * 1.2) * 0.5 + 0.5
        glaze = periodic_fbm(size, 8, 8, 3, seed + 37)
        h = np.clip(0.45 + 0.22 * rings + 0.18 * glaze, 0.0, 1.0)
        normal, ao = height_to_normal_and_ao(h, strength=1.4, ao_radius=1.8)
        v = 0.86 + 0.10 * glaze + 0.04 * rings
        albedo = _norm_albedo(np.stack([v, v, v], axis=-1), 0.92)
        rough = np.clip(0.24 + 0.14 * glaze, 0.16, 0.48)
        return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)

    if mat_id == "paper_parchment_rag" or mat_id == "leather_bookbind":
        leather = (mat_id == "leather_bookbind")
        if leather:
            f1, edge, _ = periodic_voronoi(size, 32, 32, 0.9, seed)
            h = np.clip(0.35 + 0.45 * _smoothstep(0.02, 0.24, edge) + 0.14 * periodic_fbm(size, 12, 12, 3, seed + 11), 0.0, 1.0)
            normal, ao = height_to_normal_and_ao(h, strength=2.0, ao_radius=1.6)
            v = 0.82 + 0.16 * h
            albedo = _norm_albedo(np.stack([v, v * 0.99, v * 0.97], axis=-1), 0.90)
            rough = np.clip(0.48 + 0.24 * (1.0 - h), 0.34, 0.78)
            return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)
        laid = np.sin(yy * 40.0 * math.tau) * 0.5 + 0.5
        fib = periodic_fbm(size, 16, 16, 4, seed + 53)
        h = np.clip(0.45 + 0.12 * laid + 0.24 * fib, 0.0, 1.0)
        normal, ao = height_to_normal_and_ao(h, strength=1.1, ao_radius=1.6)
        v = 0.88 + 0.08 * fib + 0.03 * laid
        albedo = _norm_albedo(np.stack([v * 1.01, v, v * 0.97], axis=-1), 0.93)
        rough = np.clip(0.84 + 0.10 * fib, 0.72, 0.96)
        return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)

    if mat_id == "glass_frosted_pane":
        # Hand-blown antique architectural glass: ultra-gentle wavy sheen & subtle mineral patina
        wave = periodic_fbm(size, 4, 6, 3, seed + 61)
        fine = periodic_fbm(size, 16, 16, 2, seed + 93)
        h = np.clip(0.46 + 0.14 * wave + 0.05 * fine, 0.0, 1.0)
        normal, ao = height_to_normal_and_ao(h, strength=0.65, ao_radius=2.0)
        v = 0.93 + 0.05 * wave
        albedo = _norm_albedo(np.stack([v * 0.99, v * 1.00, v * 1.01], axis=-1), 0.95)
        rough = np.clip(0.12 + 0.10 * fine, 0.08, 0.26)
        return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)

    if mat_id == "water_spring_basin":
        rip = periodic_fbm(size, 12, 12, 4, seed + 61)
        caust = _smoothstep(0.42, 0.82, np.abs(np.sin((xx * 6.0 + rip * 2.5) * math.tau) * np.cos((yy * 6.0 - rip * 2.2) * math.tau)))
        h = np.clip(0.40 + 0.32 * rip + 0.18 * caust, 0.0, 1.0)
        normal, ao = height_to_normal_and_ao(h, strength=1.5 if mat_id == "water_spring_basin" else 0.9, ao_radius=1.8)
        v = 0.86 + 0.12 * caust
        albedo = _norm_albedo(np.stack([v * 0.97, v * 1.01, v * 1.02], axis=-1), 0.92)
        rough = np.clip(0.14 + 0.12 * rip, 0.08, 0.34)
        return albedo, normal, np.stack([ao, rough, np.zeros_like(h), h], axis=-1)

    raise ValueError(f"Unknown material id: {mat_id}")


def make_detail_map(kind: str, size: int):
    """Seamless high-frequency micro-detail normal + roughness delta (tiled 4x at close range!)."""
    seed = abs(hash("detail_" + kind)) % 90000 + 3
    if kind == "mineral":
        h = periodic_fbm(size, 24, 24, 4, seed) * 0.65 + periodic_fbm(size, 64, 64, 2, seed + 17) * 0.35
        n, _ = height_to_normal_and_ao(h, strength=2.2, ao_radius=1.4)
    elif kind == "wood":
        h = periodic_fbm(size, 8, 64, 4, seed) * 0.75 + periodic_fbm(size, 16, 128, 2, seed + 23) * 0.25
        n, _ = height_to_normal_and_ao(h, strength=2.0, ao_radius=1.4)
    elif kind == "metal":
        h = periodic_fbm(size, 12, 64, 3, seed) * 0.55 + periodic_fbm(size, 48, 48, 3, seed + 31) * 0.45
        n, _ = height_to_normal_and_ao(h, strength=1.5, ao_radius=1.4)
    else:  # organic / fabric
        yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
        h = (np.sin(xx * 64.0 * math.tau) * np.sin(yy * 64.0 * math.tau) * 0.25 + 0.25) + 0.5 * periodic_fbm(size, 32, 32, 3, seed + 41)
        n, _ = height_to_normal_and_ao(h, strength=1.8, ao_radius=1.4)
    # Pack micro-normal XY + height/roughness modulation into RGBA8
    return np.stack([n[..., 0], n[..., 1], n[..., 2], np.clip(h, 0.0, 1.0)], axis=-1)


MATERIAL_DEFS = [
    # (id, category, detail_group, normal_scale, default_rough, default_metal, absorb, snow_ret, polish, title)
    ("neutral_solid",           "core",         0, 0.00, 0.85, 0.00, 0.96, 1.08, 0.0, "Neutral Solid Fallback"),
    ("brick_aged_kiln",         "mineral",      0, 0.88, 0.86, 0.00, 0.96, 1.05, 0.0, "Aged Kilned French Brickwork"),
    ("brick_soot_industrial",   "mineral",      0, 0.92, 0.88, 0.00, 0.96, 1.02, 0.0, "Industrial Soot-Patinated Brick"),
    ("plaster_lime_warm",       "mineral",      0, 0.62, 0.88, 0.00, 0.96, 1.06, 0.0, "Hand-Troweled Warm Lime Plaster"),
    ("plaster_weathered_damp",  "mineral",      0, 0.76, 0.90, 0.00, 0.98, 1.06, 0.0, "Weathered Damp Riverside Stucco"),
    ("stone_quay_ashlar",       "mineral",      0, 0.95, 0.82, 0.00, 0.98, 1.04, 0.0, "Dressed River-Quay Ashlar Stone"),
    ("stone_hillside_rubble",   "mineral",      0, 1.02, 0.88, 0.00, 0.96, 1.10, 0.0, "Coursed Hillside Sandstone Rubble"),
    ("stone_civic_dressed",     "mineral",      0, 0.80, 0.78, 0.00, 0.94, 1.04, 0.0, "Carved Pale Civic Ashlar"),
    ("pave_flagstone_square",   "mineral",      0, 0.82, 0.76, 0.00, 0.96, 0.84, 0.0, "Chiseled Plaza Limestone Flagstones"),
    ("setts_cobble_street",     "mineral",      0, 1.05, 0.72, 0.00, 0.96, 0.74, 0.0, "Crowned Granite Street Cobble Setts"),
    ("macadam_gravel_lane",     "mineral",      0, 0.88, 0.90, 0.00, 0.98, 0.68, 0.0, "Compacted River-Gravel Macadam"),
    ("roof_slate_french",       "mineral",      0, 0.90, 0.70, 0.00, 0.12, 1.08, 0.0, "Layered Angers French Slate Shingles"),
    ("roof_clay_terracotta",    "mineral",      0, 0.95, 0.78, 0.00, 0.12, 1.08, 0.0, "Curved Canal Terracotta Clay Tiles"),
    ("wood_weathered_dock",     "wood",         1, 0.92, 0.84, 0.00, 0.98, 1.04, 0.0, "Weathered River-Oak Pier Planks"),
    ("wood_structural_beam",    "wood",         1, 0.90, 0.82, 0.00, 0.96, 1.04, 0.0, "Rough-Hewn Structural Timber Beams"),
    ("wood_interior_oak",       "wood",         1, 0.70, 0.64, 0.00, 0.90, 1.00, 0.0, "Planed Warm Interior Oak"),
    ("wood_painted_shutter",    "wood",         1, 0.54, 0.66, 0.00, 0.86, 1.04, 0.0, "Brushed Painted Timber Trim & Shutters"),
    ("wood_boat_clinker",       "wood",         1, 0.80, 0.48, 0.00, 0.80, 0.95, 0.35, "Oiled Cedar Clinker Skiff Planking"),
    ("bark_rough_oak",          "nature",       1, 1.05, 0.92, 0.00, 0.96, 1.06, 0.0, "Deep-Fissured Deciduous Oak Bark"),
    ("bark_willow_birch",       "nature",       1, 0.92, 0.90, 0.00, 0.96, 1.06, 0.0, "Furrowed Riverside Willow Bark"),
    ("bark_conifer_scaly",      "nature",       1, 0.98, 0.90, 0.00, 0.96, 1.06, 0.0, "Plated Scaly Conifer Bark"),
    ("metal_forged_iron",       "metal",        2, 0.78, 0.50, 0.88, 0.40, 0.88, 1.0, "Hand-Forged Wrought Structural Iron"),
    ("metal_cast_lamppost",     "metal",        2, 0.68, 0.58, 0.82, 0.45, 0.88, 1.0, "Sand-Cast Patinated Civic Ironwork"),
    ("metal_steel_rail",        "metal",        2, 0.56, 0.34, 0.94, 0.25, 0.76, 1.0, "Brushed Rolled Railway Steel"),
    ("metal_brass_polished",    "metal",        2, 0.52, 0.30, 0.95, 0.22, 0.82, 1.0, "Satin-Brushed Architectural Brass"),
    ("metal_bronze_verdigris",  "metal",        2, 0.82, 0.44, 0.88, 0.35, 0.84, 1.0, "Verdigris Patinated Sculptural Bronze"),
    ("metal_zinc_standing_seam","metal",        2, 0.74, 0.46, 0.85, 0.12, 0.84, 1.0, "Parisian Standing-Seam Rolled Zinc"),
    ("ground_meadow_loam",      "nature",       3, 0.78, 0.92, 0.00, 0.96, 1.16, 0.0, "Layered Valley Pasture Loam & Turf"),
    ("ground_riverbank_pebble", "nature",       0, 0.92, 0.74, 0.00, 0.98, 1.02, 0.0, "Damp River-Smoothed Shingle Pebbles"),
    ("ground_garden_soil",      "nature",       3, 0.86, 0.94, 0.00, 0.98, 1.12, 0.0, "Tilled Dark Humus Garden Earth"),
    ("foliage_meadow_grass",    "nature",       3, 0.55, 0.82, 0.00, 0.96, 1.16, 0.0, "Fibrous Meadow Grass Blades"),
    ("foliage_blossom_petal",   "nature",       3, 0.45, 0.78, 0.00, 0.90, 1.04, 0.0, "Delicate Veined Blossom Petals"),
    ("fabric_linen_woven",      "living",       3, 0.74, 0.90, 0.00, 0.96, 1.02, 0.0, "Plain-Woven Natural Hanging Linen"),
    ("fabric_canvas_awning",    "living",       3, 0.78, 0.92, 0.00, 0.96, 1.04, 0.0, "Heavy Ribbed Shopfront Awning Canvas"),
    ("ceramic_glazed_terracotta","living",      0, 0.58, 0.30, 0.00, 0.35, 0.95, 1.0, "Wheel-Thrown Glazed Kiln Ceramic"),
    ("paper_parchment_rag",     "living",       3, 0.48, 0.86, 0.00, 0.92, 0.96, 0.0, "Laid Cotton-Rag Paper & Folios"),
    ("interior_warm_plaster",   "living",       0, 0.48, 0.86, 0.00, 0.90, 1.00, 0.0, "Fine Matte Interior Wall & Wainscot"),
    ("water_spring_basin",      "nature",       0, 0.62, 0.16, 0.00, 0.20, 0.50, 1.0, "Mineral Spring Basin Water & Caustics"),
    ("stone_mossy_cobble_step", "mineral",      0, 0.90, 0.74, 0.00, 0.96, 0.90, 0.0, "Worn Moss-Jointed Stone Steps"),
    ("wood_roof_shingle",       "wood",         1, 0.88, 0.82, 0.00, 0.14, 1.08, 0.0, "Split Cedar Wooden Roof Shingles"),
    ("leather_bookbind",        "living",       3, 0.68, 0.56, 0.00, 0.80, 0.92, 0.2, "Grained Bindery Leather & Trim"),
    ("glass_frosted_pane",      "living",       0, 0.35, 0.18, 0.00, 0.15, 0.70, 1.0, "Rippled Architectural Window Glass"),
]


def _write_import_2d_array(png_path: pathlib.Path, cols: int, rows: int, is_normal: bool, is_srgb: bool, compress_mode: int = 2) -> None:
    """Write Godot 4 native CompressedTexture2DArray .import file (zero runtime CPU decode/mipmap!)."""
    # compress/mode: 0=Lossless, 2=VRAM Compressed (S3TC/BPTC/WebGL2)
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
    ap = argparse.ArgumentParser(description="Generate open multi-scale PBR material ecosystem for Aureth World / LYTHOMERE.")
    ap.add_argument("--out-dir", required=True, type=pathlib.Path, help="Godot materials output dir (e.g. godot/assets/world/materials)")
    ap.add_argument("--size", type=int, default=512, help="Per-layer runtime resolution (512 recommended; 1024 for archival masters)")
    ap.add_argument("--detail-size", type=int, default=512, help="Micro-detail seamless tile resolution")
    ap.add_argument("--masters-dir", type=pathlib.Path, help="Optional dir to save individual PNG masters & contact sheet (for LYTHOMERE)")
    ap.add_argument("--contact-sheet", type=pathlib.Path, help="Optional path for visual QA contact sheet JPG")
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    cols, rows = 6, 7
    assert len(MATERIAL_DEFS) == cols * rows, f"Expected {cols*rows} materials, got {len(MATERIAL_DEFS)}"
    S = args.size

    atlas_base = np.zeros((rows * S, cols * S, 3), dtype=np.uint8)
    atlas_ormh = np.zeros((rows * S, cols * S, 4), dtype=np.uint8)
    atlas_norm = np.zeros((rows * S, cols * S, 3), dtype=np.uint8)

    if args.masters_dir:
        args.masters_dir.mkdir(parents=True, exist_ok=True)

    registry_materials = []
    for idx, mdef in enumerate(MATERIAL_DEFS):
        mat_id, cat, dgrp, nscale, rough, metal, absorb, sret, polish, title = mdef
        alb, nrm, ormh = make_material(mat_id, S)
        r_idx, c_idx = divmod(idx, cols)
        y0, x0 = r_idx * S, c_idx * S
        alb_u8 = np.clip(np.round(alb * 255.0), 0, 255).astype(np.uint8)
        ormh_u8 = np.clip(np.round(ormh * 255.0), 0, 255).astype(np.uint8)
        nrm_u8 = np.clip(np.round(nrm * 255.0), 0, 255).astype(np.uint8)
        atlas_base[y0:y0 + S, x0:x0 + S] = alb_u8
        atlas_ormh[y0:y0 + S, x0:x0 + S] = ormh_u8
        atlas_norm[y0:y0 + S, x0:x0 + S] = nrm_u8

        if args.masters_dir and idx > 0:
            mdir = args.masters_dir / mat_id
            mdir.mkdir(parents=True, exist_ok=True)
            Image.fromarray(alb_u8, "RGB").save(mdir / "albedo.png", optimize=True)
            Image.fromarray(nrm_u8, "RGB").save(mdir / "normal.png", optimize=True)
            Image.fromarray(ormh_u8, "RGBA").save(mdir / "ormh.png", optimize=True)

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

    # Save Godot native Texture2DArray atlas sheets
    base_png = args.out_dir / "pbr_base_array.png"
    ormh_png = args.out_dir / "pbr_ormh_array.png"
    norm_png = args.out_dir / "pbr_normal_array.png"
    Image.fromarray(atlas_base, "RGB").save(base_png, compress_level=6)
    Image.fromarray(atlas_ormh, "RGBA").save(ormh_png, compress_level=6)
    Image.fromarray(atlas_norm, "RGB").save(norm_png, compress_level=6)
    # Use compress_mode=2 (VRAM Compressed S3TC/BPTC/WebGL2) for ultra-low VRAM & 4x-8x less 4K bandwidth!
    # Keep normal_map=0 (standard RGB tangent normal) so compatibility shader reads RGB identically on Desktop & WebGL2.
    _write_import_2d_array(base_png, cols, rows, is_normal=False, is_srgb=True, compress_mode=2)
    _write_import_2d_array(ormh_png, cols, rows, is_normal=False, is_srgb=False, compress_mode=2)
    _write_import_2d_array(norm_png, cols, rows, is_normal=False, is_srgb=False, compress_mode=2)

    # Save 2x2 Micro-Detail Normal+Height Array (512x512 per slice, tiled 4x at close range)
    DS = args.detail_size
    det_atlas = np.zeros((2 * DS, 2 * DS, 4), dtype=np.uint8)
    for di, dk in enumerate(["mineral", "wood", "metal", "organic"]):
        dm = make_detail_map(dk, DS)
        dr, dc = divmod(di, 2)
        det_atlas[dr * DS:(dr + 1) * DS, dc * DS:(dc + 1) * DS] = np.clip(np.round(dm * 255.0), 0, 255).astype(np.uint8)
    det_png = args.out_dir / "pbr_detail_array.png"
    Image.fromarray(det_atlas, "RGBA").save(det_png, compress_level=6)
    _write_import_2d_array(det_png, 2, 2, is_normal=False, is_srgb=False, compress_mode=2)

    # Save open extensible registry.json
    reg = {
        "format": "lythomere.pbr_material_registry",
        "version": 1,
        "layer_resolution": S,
        "detail_resolution": DS,
        "grid": [cols, rows],
        "arrays": {
            "base": "res://assets/world/materials/pbr_base_array.png",
            "ormh": "res://assets/world/materials/pbr_ormh_array.png",
            "normal": "res://assets/world/materials/pbr_normal_array.png",
            "detail": "res://assets/world/materials/pbr_detail_array.png",
        },
        "detail_layers": ["mineral", "wood", "metal", "organic"],
        "materials": registry_materials,
    }
    (args.out_dir / "registry.json").write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")

    # Visual QA contact sheet (Albedo + Normal side-by-side miniature grid)
    if args.contact_sheet:
        cs_img = Image.fromarray(atlas_base, "RGB").resize((1536, 1792), Image.Resampling.LANCZOS)
        args.contact_sheet.parent.mkdir(parents=True, exist_ok=True)
        cs_img.save(args.contact_sheet, quality=92)
        norm_cs = args.contact_sheet.with_name(args.contact_sheet.stem + "_normals.jpg")
        Image.fromarray(atlas_norm, "RGB").resize((1536, 1792), Image.Resampling.LANCZOS).save(norm_cs, quality=92)

    print(f"MATERIAL_FORGE_DONE layers={len(MATERIAL_DEFS)} res={S}x{S} detail={DS}x{DS} out={args.out_dir}")


if __name__ == "__main__":
    main()
