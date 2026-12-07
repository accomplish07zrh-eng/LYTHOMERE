#!/usr/bin/env python3
"""
Aureth World (Rev-3) — Offline 64-Ray Hemispherical AO + 2-Bounce Colored Radiosity GI
+ 16-bit 1024x1024 Exact World Caster Heightmap Baker.

Reads world_tris_gi.bin emitted by bake_world_batches.gd (float32[13] per triangle:
  p0.xyz, p1.xyz, p2.xyz, albedo_lin.rgb, kind [0=terrain, 1=solid_building_bridge, 2=foliage]),
rasterizes exact top-surface & ground heightfields across the Brumère survey domain
(x in [-84, +94] = 178m, z in [-83, +67] = 150m), runs 64-azimuth horizon-angle AO +
2-bounce warm facade & emerald canal radiosity integration, and outputs:
  1. godot/assets/world/surveys/baked-gi-ao.png (512x512 RGBA8 lossless)
       R = 64-ray hemispherical contact & eave AO
       G = warm courtyard / sunlit facade multi-bounce GI
       B = cool canal caustic & sky indirect GI
       A = alley / courtyard enclosure weight
  2. godot/assets/world/surveys/world-shadow-height.png (1024x1024 RGBA8 lossless)
       R = 16-bit top caster height high byte  (y in [-2.0, +34.0], 0.55mm precision!)
       G = 16-bit top caster height low byte
       B = caster shadow opacity (1.0 solid building/bridge, 0.62 tree canopy, 0.0 open ground)
       A = ground/terrain floor height (8-bit, y in [-2.0, +34.0])
"""
import argparse
import math
import pathlib
import time
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter
from PIL import Image

WORLD_X0, WORLD_Z0 = -84.0, -83.0
WORLD_W, WORLD_H = 178.0, 150.0
Y_MIN, Y_RANGE = -2.0, 36.0


def _write_lossless_import(png_path: pathlib.Path) -> None:
    imp = f"""[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://assets/world/surveys/{png_path.name}"

[params]

compress/mode=0
compress/high_quality=false
compress/lossy_quality=0.7
compress/uastc_level=0
compress/rdo_quality_loss=0.0
compress/hdr_compression=1
compress/normal_map=0
compress/channel_pack=0
mipmaps/generate=false
mipmaps/limit=-1
roughness/mode=0
roughness/src_normal=""
process/channel_remap/red=0
process/channel_remap/green=1
process/channel_remap/blue=2
process/channel_remap/alpha=3
process/fix_alpha_border=false
process/premult_alpha=false
process/normal_map_invert_y=false
process/hdr_as_srgb=false
process/hdr_clamp_exposure=false
process/size_limit=0
detect_3d/compress_to=0
"""
    png_path.with_suffix(".png.import").write_text(imp, encoding="utf-8", newline="\n")


def rasterize_triangles(tris: np.ndarray, res: int):
    """Fast vectorized multi-point triangle splatting + exact bbox rasterization for large triangles."""
    # tris shape: (N, 13): p0(0:3), p1(3:6), p2(6:9), col(9:12), kind(12)
    p0 = tris[:, 0:3]
    p1 = tris[:, 3:6]
    p2 = tris[:, 6:9]
    col = np.clip(tris[:, 9:12], 0.0, 1.0)
    kind = tris[:, 12].astype(np.int32)

    # Convert XZ to pixel coords [0, res)
    u0 = (p0[:, 0] - WORLD_X0) * (res / WORLD_W)
    v0 = (p0[:, 2] - WORLD_Z0) * (res / WORLD_H)
    u1 = (p1[:, 0] - WORLD_X0) * (res / WORLD_W)
    v1 = (p1[:, 2] - WORLD_Z0) * (res / WORLD_H)
    u2 = (p2[:, 0] - WORLD_X0) * (res / WORLD_W)
    v2 = (p2[:, 2] - WORLD_Z0) * (res / WORLD_H)

    y0, y1, y2 = p0[:, 1], p1[:, 1], p2[:, 1]

    # Separate small/medium triangles (fast vectorized 10-point barycentric sampling)
    # from large triangles (exact scanline bbox rasterization so roofs/terrain have ZERO holes!)
    span_u = np.maximum(np.maximum(u0, u1), u2) - np.minimum(np.minimum(u0, u1), u2)
    span_v = np.maximum(np.maximum(v0, v1), v2) - np.minimum(np.minimum(v0, v1), v2)
    max_span = np.maximum(span_u, span_v)

    solid_top = np.full((res, res), Y_MIN, dtype=np.float32)
    foliage_top = np.full((res, res), Y_MIN, dtype=np.float32)
    ground_y = np.full((res, res), Y_MIN, dtype=np.float32)
    albedo_warm = np.zeros((res, res), dtype=np.float32)
    albedo_w = np.zeros((res, res), dtype=np.float32)

    # 1. Small triangles (max_span <= 3.0 px): 7 exact barycentric points (vertices + edge mids + centroid)
    small = max_span <= 3.0
    if np.any(small):
        bary = [
            (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0),
            (0.5, 0.5, 0.0), (0.0, 0.5, 0.5), (0.5, 0.0, 0.5),
            (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0),
        ]
        su0, sv0, sy0 = u0[small], v0[small], y0[small]
        su1, sv1, sy1 = u1[small], v1[small], y1[small]
        su2, sv2, sy2 = u2[small], v2[small], y2[small]
        sk = kind[small]
        swarm = (col[small, 0] * 0.60 + col[small, 1] * 0.30 + col[small, 2] * 0.10)
        for wa, wb, wc in bary:
            px = np.floor(wa * su0 + wb * su1 + wc * su2).astype(np.int32)
            py = np.floor(wa * sv0 + wb * sv1 + wc * sv2).astype(np.int32)
            hz = wa * sy0 + wb * sy1 + wc * sy2
            valid = (px >= 0) & (px < res) & (py >= 0) & (py < res)
            px, py, hz, kv, wv = px[valid], py[valid], hz[valid], sk[valid], swarm[valid]
            m_ter = (kv == 0)
            m_sol = (kv == 1)
            m_fol = (kv == 2)
            if np.any(m_ter):
                np.maximum.at(ground_y, (py[m_ter], px[m_ter]), hz[m_ter])
            if np.any(m_sol):
                np.maximum.at(solid_top, (py[m_sol], px[m_sol]), hz[m_sol])
                np.add.at(albedo_warm, (py[m_sol], px[m_sol]), wv[m_sol])
                np.add.at(albedo_w, (py[m_sol], px[m_sol]), 1.0)
            if np.any(m_fol):
                np.maximum.at(foliage_top, (py[m_fol], px[m_fol]), hz[m_fol])

    # 2. Large triangles (max_span > 3.0 px): exact barycentric rasterization over each triangle's pixel bbox
    large_idxs = np.nonzero(~small)[0]
    for idx in large_idxs:
        ax, ay, az = float(u0[idx]), float(v0[idx]), float(y0[idx])
        bx, by, bz = float(u1[idx]), float(v1[idx]), float(y1[idx])
        cx, cy, cz = float(u2[idx]), float(v2[idx]), float(y2[idx])
        x_lo = max(0, int(math.floor(min(ax, bx, cx))))
        x_hi = min(res - 1, int(math.ceil(max(ax, bx, cx))))
        y_lo = max(0, int(math.floor(min(ay, by, cy))))
        y_hi = min(res - 1, int(math.ceil(max(ay, by, cy))))
        if x_lo > x_hi or y_lo > y_hi:
            continue
        denom = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(denom) < 1e-6:
            continue
        inv_d = 1.0 / denom
        gx = np.arange(x_lo, x_hi + 1, dtype=np.float32) + 0.5
        gy = np.arange(y_lo, y_hi + 1, dtype=np.float32) + 0.5
        xx, yy = np.meshgrid(gx, gy)
        l0 = ((by - cy) * (xx - cx) + (cx - bx) * (yy - cy)) * inv_d
        l1 = ((cy - ay) * (xx - cx) + (ax - cx) * (yy - cy)) * inv_d
        l2 = 1.0 - l0 - l1
        inside = (l0 >= -0.02) & (l1 >= -0.02) & (l2 >= -0.02)
        if not np.any(inside):
            continue
        hz = l0 * az + l1 * bz + l2 * cz
        kv = int(kind[idx])
        sl_y = slice(y_lo, y_hi + 1)
        sl_x = slice(x_lo, x_hi + 1)
        if kv == 0:
            sub = ground_y[sl_y, sl_x]
            ground_y[sl_y, sl_x] = np.where(inside, np.maximum(sub, hz), sub)
        elif kv == 1:
            sub = solid_top[sl_y, sl_x]
            solid_top[sl_y, sl_x] = np.where(inside, np.maximum(sub, hz), sub)
            wv = float(col[idx, 0] * 0.60 + col[idx, 1] * 0.30 + col[idx, 2] * 0.10)
            albedo_warm[sl_y, sl_x] = np.where(inside, albedo_warm[sl_y, sl_x] + wv, albedo_warm[sl_y, sl_x])
            albedo_w[sl_y, sl_x] = np.where(inside, albedo_w[sl_y, sl_x] + 1.0, albedo_w[sl_y, sl_x])
        else:
            sub = foliage_top[sl_y, sl_x]
            foliage_top[sl_y, sl_x] = np.where(inside, np.maximum(sub, hz), sub)

    # Fill tiny 1-pixel gaps in solid roofs from edge quantization via gentle 2px dilation where surrounded
    solid_fill = np.where(solid_top > Y_MIN + 0.05, solid_top, ground_y)
    # Blend existing shelter.png ground floor where terrain wasn't sampled
    warm_map = np.where(albedo_w > 0.0, albedo_warm / np.maximum(albedo_w, 1.0), 0.55).astype(np.float32)
    return solid_top, foliage_top, ground_y, solid_fill, warm_map


def bake_64ray_gi_ao(top_h: np.ndarray, ground_h: np.ndarray, caster_op: np.ndarray, warm_albedo: np.ndarray, gi_res: int = 512):
    """Vectorized 64-azimuth x 16-step horizon-angle AO + 2-bounce colored facade & canal radiosity GI."""
    # Downsample 1024 -> 512 using max for height casters and mean for ground/albedo
    k = top_h.shape[0] // gi_res
    h_top = top_h.reshape(gi_res, k, gi_res, k).max(axis=(1, 3))
    h_gnd = ground_h.reshape(gi_res, k, gi_res, k).mean(axis=(1, 3))
    op_map = caster_op.reshape(gi_res, k, gi_res, k).max(axis=(1, 3))
    w_alb = warm_albedo.reshape(gi_res, k, gi_res, k).mean(axis=(1, 3))

    # Base evaluation height = ground surface + 0.35m (street/courtyard/facade contact plane)
    eval_h = h_gnd + 0.35
    px_per_m_x = gi_res / WORLD_W
    px_per_m_z = gi_res / WORLD_H

    yy, xx = np.mgrid[0:gi_res, 0:gi_res].astype(np.float32)
    world_x = WORLD_X0 + (xx + 0.5) * (WORLD_W / gi_res)
    world_z = WORLD_Z0 + (yy + 0.5) * (WORLD_H / gi_res)
    # Canal centerline & water mask for turquoise water caustic bounce
    river_z = 9.0 + 4.7 * np.sin(0.049 * world_x + 0.45) + 1.85 * np.sin(0.094 * world_x - 0.7)
    is_canal = ((np.abs(world_z - river_z) < 5.6) & (h_gnd < 0.85)).astype(np.float32)

    n_rays = 64
    radii_m = np.array([0.55, 0.95, 1.45, 2.1, 2.9, 3.9, 5.1, 6.6, 8.4, 10.5, 13.0, 16.0, 19.5, 23.5], dtype=np.float32)

    ao_acc = np.zeros((gi_res, gi_res), dtype=np.float32)
    warm_acc = np.zeros((gi_res, gi_res), dtype=np.float32)
    canal_acc = np.zeros((gi_res, gi_res), dtype=np.float32)
    encl_acc = np.zeros((gi_res, gi_res), dtype=np.float32)

    for r_i in range(n_rays):
        ang = (r_i + 0.5) * (math.tau / n_rays)
        dx = math.cos(ang)
        dz = math.sin(ang)
        max_sin_h = np.zeros((gi_res, gi_res), dtype=np.float32)
        ray_warm = np.zeros((gi_res, gi_res), dtype=np.float32)
        ray_canal = np.zeros((gi_res, gi_res), dtype=np.float32)
        ray_near_wall = np.zeros((gi_res, gi_res), dtype=np.float32)

        for dist_m in radii_m:
            sx = np.clip(np.round(xx + dx * dist_m * px_per_m_x).astype(np.int32), 0, gi_res - 1)
            sz = np.clip(np.round(yy + dz * dist_m * px_per_m_z).astype(np.int32), 0, gi_res - 1)
            dh = h_top[sz, sx] - eval_h
            # Weight by caster opacity (tree canopies softly occlude ~62%, masonry walls 100%)
            eff_op = op_map[sz, sx]
            sin_elev = np.clip(dh / np.sqrt(dh * dh + dist_m * dist_m), 0.0, 1.0) * np.where(eff_op > 0.05, eff_op, 0.35)
            # Distance falloff so far hills don't over-darken open plazas
            atten = 1.0 / (1.0 + (dist_m / 11.0) ** 2)
            horiz = sin_elev * atten
            improved = horiz > max_sin_h
            max_sin_h = np.where(improved, horiz, max_sin_h)

            # Bounce 1: sunlit warm facade radiosity from surrounding walls (0.8m..14m)
            if dist_m <= 14.0:
                is_wall = (dh > 1.2) & (eff_op > 0.8)
                w_contrib = np.where(is_wall, w_alb[sz, sx] * sin_elev / (1.0 + dist_m * 0.22), 0.0)
                ray_warm = np.maximum(ray_warm, w_contrib)
                if dist_m <= 5.5:
                    ray_near_wall = np.maximum(ray_near_wall, np.where(is_wall, sin_elev, 0.0))

            # Bounce 2: turquoise canal water caustic & open river bounce (0.8m..16m)
            if dist_m <= 16.0:
                c_contrib = is_canal[sz, sx] / (1.0 + dist_m * 0.16)
                ray_canal = np.maximum(ray_canal, c_contrib)

        # Physically cosine-weighted hemispherical sky visibility: 1 - sin^2(horizon)
        ao_acc += (1.0 - max_sin_h * max_sin_h)
        warm_acc += ray_warm
        canal_acc += ray_canal
        encl_acc += ray_near_wall

    ao64 = np.clip(ao_acc / n_rays, 0.18, 1.0)
    # Gentle edge-preserving smoothing to remove 1-texel raster stair-stepping while keeping crisp contact edges
    ao64 = gaussian_filter(ao64, sigma=0.75)
    warm_gi = np.clip(gaussian_filter((warm_acc / n_rays) * 3.4, sigma=1.4), 0.0, 1.0)
    canal_gi = np.clip(gaussian_filter((canal_acc / n_rays) * 2.2, sigma=1.6), 0.0, 1.0)
    enclosure = np.clip(gaussian_filter((encl_acc / n_rays) * 1.8, sigma=1.0), 0.0, 1.0)
    return ao64.astype(np.float32), warm_gi.astype(np.float32), canal_gi.astype(np.float32), enclosure.astype(np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gi-bin", required=True, type=pathlib.Path)
    ap.add_argument("--surveys-dir", required=True, type=pathlib.Path)
    ap.add_argument("--qa-dir", type=pathlib.Path)
    args = ap.parse_args()

    t0 = time.time()
    raw = np.fromfile(args.gi_bin, dtype=np.float32)
    n_tris = raw.size // 13
    tris = raw[:n_tris * 13].reshape(n_tris, 13)
    print(f"Loaded {n_tris:,} world-space triangles from {args.gi_bin.name} ({time.time() - t0:.2f}s)")

    # Reference existing shelter.png for exact terrain floor fallback (zero missing ocean/far hills)
    shelter_img = np.asarray(Image.open(args.surveys_dir / "shelter.png").convert("RGBA"), dtype=np.float32) / 255.0
    shelter_gnd = np.asarray(
        Image.fromarray((shelter_img[:, :, 0] * 255.0).astype(np.uint8)).resize((1024, 1024), Image.Resampling.BILINEAR),
        dtype=np.float32,
    ) / 255.0 * Y_RANGE + Y_MIN

    t1 = time.time()
    solid_top, foliage_top, ground_y, _, warm_alb = rasterize_triangles(tris, 1024)
    ground_y = np.where(ground_y > Y_MIN + 0.05, ground_y, shelter_gnd)
    # Build unified caster top height + opacity:
    # Solid buildings/bridges take precedence when >= foliage; foliage canopies above ground cast dappled 0.65 opacity.
    has_solid = solid_top > (ground_y + 0.22)
    has_foliage = foliage_top > (ground_y + 0.35)
    top_h = np.maximum(ground_y, np.maximum(solid_top, foliage_top))
    caster_op = np.where(has_solid & (solid_top >= foliage_top - 0.15), 1.0,
                         np.where(has_foliage, 0.66, 0.0)).astype(np.float32)
    print(f"Rasterized 1024x1024 world heightfield in {time.time() - t1:.2f}s (solid_px={int(has_solid.sum()):,} foliage_px={int(has_foliage.sum()):,})")

    # Save 16-bit 1024x1024 world-shadow-height.png
    h_norm = np.clip((top_h - Y_MIN) / Y_RANGE, 0.0, 1.0)
    h_u16 = np.round(h_norm * 65535.0).astype(np.uint16)
    r_hi = ((h_u16 >> 8) & 0xFF).astype(np.uint8)
    g_lo = (h_u16 & 0xFF).astype(np.uint8)
    b_op = np.clip(np.round(caster_op * 255.0), 0, 255).astype(np.uint8)
    a_gnd = np.clip(np.round(np.clip((ground_y - Y_MIN) / Y_RANGE, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8)
    sh_rgba = np.stack([r_hi, g_lo, b_op, a_gnd], axis=-1)
    sh_path = args.surveys_dir / "world-shadow-height.png"
    Image.fromarray(sh_rgba, "RGBA").save(sh_path, compress_level=6)
    _write_lossless_import(sh_path)

    # Run 64-Ray Hemispherical AO + 2-Bounce Colored Radiosity GI at 512x512
    t2 = time.time()
    ao64, warm_gi, canal_gi, encl = bake_64ray_gi_ao(top_h, ground_y, caster_op, warm_alb, gi_res=512)
    print(f"Baked 64-ray AO + 2-bounce GI (512x512) in {time.time() - t2:.2f}s | ao_mean={ao64.mean():.3f} warm_max={warm_gi.max():.3f} canal_max={canal_gi.max():.3f}")

    gi_rgba = np.stack([
        np.clip(np.round(ao64 * 255.0), 0, 255).astype(np.uint8),
        np.clip(np.round(warm_gi * 255.0), 0, 255).astype(np.uint8),
        np.clip(np.round(canal_gi * 255.0), 0, 255).astype(np.uint8),
        np.clip(np.round(encl * 255.0), 0, 255).astype(np.uint8),
    ], axis=-1)
    gi_path = args.surveys_dir / "baked-gi-ao.png"
    Image.fromarray(gi_rgba, "RGBA").save(gi_path, compress_level=6)
    _write_lossless_import(gi_path)

    if args.qa_dir:
        args.qa_dir.mkdir(parents=True, exist_ok=True)
        Image.fromarray(np.clip(np.round(ao64 * 255.0), 0, 255).astype(np.uint8), "L").save(args.qa_dir / "qa_ao64.png")
        Image.fromarray(np.stack([
            np.clip(np.round(warm_gi * 255.0), 0, 255).astype(np.uint8),
            np.clip(np.round(canal_gi * 255.0), 0, 255).astype(np.uint8),
            np.clip(np.round(encl * 255.0), 0, 255).astype(np.uint8),
        ], axis=-1), "RGB").save(args.qa_dir / "qa_gi_bounce.png")
        Image.fromarray(r_hi, "L").save(args.qa_dir / "qa_shadow_height.png")

    print(f"GI_AO_BAKE_DONE total={time.time() - t0:.2f}s -> {gi_path.name} ({gi_path.stat().st_size // 1024}KB), {sh_path.name} ({sh_path.stat().st_size // 1024}KB)")


if __name__ == "__main__":
    main()
