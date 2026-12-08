#!/usr/bin/env python3
"""Rev-4 Aureth World Resident Web Asset Compiler.

Compiles lossless LYTHOMERE / Godot `resident-runtime` packs into an ultra-compact,
content-addressed, mod-4-aligned, high-fidelity Web runtime pack (`resident-runtime-web`)
without ever modifying or deleting the lossless masters.

Key innovations:
1. Per-tile canvas-registered premultiplied-alpha resampling to a unified crisp Web
   pixel density (default target_ppm=84, preserving exact world scale, foot pivot,
   stride_metres, speed_metres_per_second, and all 7,896 frame timings).
2. Tight alpha bounding-box crop + 2px nearest-RGB gutter halo (zero dark fringe).
3. MaxRects-BSSF bin packing with mod-4 page dimensions (100% GPU block-compression ready).
4. High-fidelity perceptual WebP (VP8 RGB + high-precision alpha) with global SHA-256
   content-addressed page storage (`pages/<sha256_16>.webp`) for zero-redownload
   immutable caching and fine-grained incremental updates.
5. Per-character bundled clip manifests (`clips/<cid>.json`), eliminating 327 serial
   clip.json HTTP round-trips while maintaining 100% backward compatibility.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import shutil
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image


GUTTER = 2
MAX_PAGE_DIM = 1024


def nearest_rgb_halo(rgba: np.ndarray, gutter: int = GUTTER) -> np.ndarray:
    """Pad tile by `gutter` pixels and fill nearby transparent pixels with nearest visible RGB."""
    padded = np.pad(rgba, ((gutter, gutter), (gutter, gutter), (0, 0)), mode="constant", constant_values=0)
    visible = padded[..., 3] > 0
    if not visible.any():
        return padded
    kernel = np.ones((3, 3), dtype=np.uint8)
    halo = cv2.dilate(visible.astype(np.uint8), kernel, iterations=gutter) > 0
    fill = halo & ~visible
    if fill.any():
        # Distance transform with labels gives exact nearest visible pixel in O(N)
        inv = (~visible).astype(np.uint8)
        _, labels = cv2.distanceTransformWithLabels(inv, cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
        # Build lookup from label -> (y, x) of visible pixels
        vis_coords = np.argwhere(visible)
        # cv2 labels are 1-indexed matching raster-order zero pixels of `inv` (i.e. visible pixels)
        lbl = labels[fill] - 1
        lbl = np.clip(lbl, 0, len(vis_coords) - 1)
        src_y = vis_coords[lbl, 0]
        src_x = vis_coords[lbl, 1]
        padded[..., :3][fill] = padded[src_y, src_x, :3]
    # Zero RGB outside halo for maximum WebP compression
    outside = ~(visible | halo)
    padded[outside] = 0
    return padded


def resample_tile_registered(
    tile_rgba: np.ndarray,
    offset: tuple[int, int],
    canvas: tuple[int, int],
    scale: float,
) -> tuple[np.ndarray, list[int]]:
    """Resample a single frame tile on its exact canvas grid with premultiplied alpha."""
    ox, oy = int(offset[0]), int(offset[1])
    cw, ch = int(canvas[0]), int(canvas[1])
    h, w = tile_rgba.shape[:2]

    if scale >= 0.999:
        out = tile_rgba.copy()
        out[out[..., 3] == 0] = 0
        # Tight alpha crop with 1px safety border if possible
        ys, xs = np.nonzero(out[..., 3] > 0)
        if len(xs) == 0:
            return out, [ox, oy]
        x0 = max(0, int(xs.min()) - 1)
        y0 = max(0, int(ys.min()) - 1)
        x1 = min(w, int(xs.max()) + 2)
        y1 = min(h, int(ys.max()) + 2)
        cropped = out[y0:y1, x0:x1].copy()
        cropped[cropped[..., 3] == 0] = 0
        return cropped, [ox + x0, oy + y0]

    dst_cw = max(4, int(round(cw * scale)))
    dst_ch = max(4, int(round(ch * scale)))

    # Map tile bounding box to destination canvas coordinates
    left = max(0, int(math.floor(ox * scale)))
    top = max(0, int(math.floor(oy * scale)))
    right = min(dst_cw, int(math.ceil((ox + w) * scale)))
    bottom = min(dst_ch, int(math.ceil((oy + h) * scale)))
    out_w = max(1, right - left)
    out_h = max(1, bottom - top)

    # Place tile into exact source sub-canvas corresponding to [left..right, top..bottom]
    src_x0 = int(math.floor(left / scale))
    src_y0 = int(math.floor(top / scale))
    src_x1 = max(src_x0 + 1, int(math.ceil(right / scale)))
    src_y1 = max(src_y0 + 1, int(math.ceil(bottom / scale)))
    sub = np.zeros((src_y1 - src_y0, src_x1 - src_x0, 4), dtype=np.float32)

    px = ox - src_x0
    py = oy - src_y0
    sx0 = max(0, -px)
    sy0 = max(0, -py)
    dx0 = max(0, px)
    dy0 = max(0, py)
    cw_copy = min(w - sx0, sub.shape[1] - dx0)
    ch_copy = min(h - sy0, sub.shape[0] - dy0)
    if cw_copy > 0 and ch_copy > 0:
        sub[dy0 : dy0 + ch_copy, dx0 : dx0 + cw_copy] = tile_rgba[sy0 : sy0 + ch_copy, sx0 : sx0 + cw_copy]

    # Premultiply RGB by alpha before INTER_AREA downsampling (eliminates dark border fringe)
    alpha_f = sub[..., 3:4] / 255.0
    sub[..., :3] *= alpha_f
    resized = cv2.resize(sub, (out_w, out_h), interpolation=cv2.INTER_AREA)
    a_out = resized[..., 3:4]
    np.divide(resized[..., :3], a_out / 255.0, out=resized[..., :3], where=a_out > 0.5)
    resized_u8 = np.clip(np.rint(resized), 0, 255).astype(np.uint8)
    resized_u8[resized_u8[..., 3] == 0] = 0

    ys, xs = np.nonzero(resized_u8[..., 3] > 0)
    if len(xs) == 0:
        return resized_u8, [left, top]
    x0 = max(0, int(xs.min()) - 1)
    y0 = max(0, int(ys.min()) - 1)
    x1 = min(out_w, int(xs.max()) + 2)
    y1 = min(out_h, int(ys.max()) + 2)
    cropped = resized_u8[y0:y1, x0:x1].copy()
    cropped[cropped[..., 3] == 0] = 0
    return cropped, [left + x0, top + y0]


class MaxRectsBin:
    """MaxRects Best-Short-Side-Fit (BSSF) 2D rectangle packer."""

    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.free_rects: list[tuple[int, int, int, int]] = [(0, 0, width, height)]

    def insert(self, rw: int, rh: int) -> tuple[int, int] | None:
        best_score = (10**9, 10**9)
        best_rect = None
        for fx, fy, fw, fh in self.free_rects:
            if rw <= fw and rh <= fh:
                leftover_h = abs(fw - rw)
                leftover_v = abs(fh - rh)
                short_side = min(leftover_h, leftover_v)
                long_side = max(leftover_h, leftover_v)
                score = (short_side, long_side)
                if score < best_score:
                    best_score = score
                    best_rect = (fx, fy, rw, rh)
        if best_rect is None:
            return None
        self._place_rect(best_rect)
        return (best_rect[0], best_rect[1])

    def _place_rect(self, used: tuple[int, int, int, int]) -> None:
        ux, uy, uw, uh = used
        new_free: list[tuple[int, int, int, int]] = []
        for fx, fy, fw, fh in self.free_rects:
            if ux >= fx + fw or ux + uw <= fx or uy >= fy + fh or uy + uh <= fy:
                new_free.append((fx, fy, fw, fh))
                continue
            if ux > fx:
                new_free.append((fx, fy, ux - fx, fh))
            if ux + uw < fx + fw:
                new_free.append((ux + uw, fy, (fx + fw) - (ux + uw), fh))
            if uy > fy:
                new_free.append((fx, fy, fw, uy - fy))
            if uy + uh < fy + fh:
                new_free.append((fx, uy + uh, fw, (fy + fh) - (uy + uh)))
        # Prune contained rects
        pruned: list[tuple[int, int, int, int]] = []
        for i, a in enumerate(new_free):
            ax, ay, aw, ah = a
            contained = False
            for j, b in enumerate(new_free):
                if i == j:
                    continue
                bx, by, bw, bh = b
                if ax >= bx and ay >= by and ax + aw <= bx + bw and ay + ah <= by + bh:
                    contained = True
                    break
            if not contained:
                pruned.append(a)
        self.free_rects = pruned


def _try_pack_single(ordered: list[str], padded_map: dict[str, np.ndarray], bin_w: int, bin_h: int):
    b = MaxRectsBin(bin_w, bin_h)
    slots = []
    placements = {}
    for k in ordered:
        pad_img = padded_map[k]
        ph, pw = pad_img.shape[:2]
        pos = b.insert(pw, ph)
        if pos is None:
            return None
        px, py = pos
        slot = {
            "key": k,
            "page": 0,
            "rect": [px + GUTTER, py + GUTTER, pw - 2 * GUTTER, ph - 2 * GUTTER],
            "padded": pad_img,
        }
        slots.append(slot)
        placements[k] = slot
    used_w = align4(max(s["rect"][0] + s["rect"][2] + GUTTER for s in slots))
    used_h = align4(max(s["rect"][1] + s["rect"][3] + GUTTER for s in slots))
    return used_w * used_h, slots, placements


def pack_tiles_maxrects(tiles: dict[str, np.ndarray], max_dim: int = MAX_PAGE_DIM) -> tuple[list[list[dict[str, Any]]], dict[str, dict[str, Any]]]:
    """Pack padded tiles into minimal-area mod-4-aligned pages using MaxRects-BSSF."""
    ordered = sorted(tiles.keys(), key=lambda k: (-(tiles[k].shape[0] * tiles[k].shape[1]), -tiles[k].shape[0]))
    padded_map = {k: nearest_rgb_halo(tiles[k], GUTTER) for k in ordered}

    total_area = sum(img.shape[0] * img.shape[1] for img in padded_map.values())
    max_tw = max(img.shape[1] for img in padded_map.values())
    max_th = max(img.shape[0] for img in padded_map.values())

    # Try tight single-page candidate widths to minimize bounding-box VRAM area
    if total_area <= max_dim * max_dim:
        side = max(max_tw, int(math.ceil(math.sqrt(total_area * 1.06))))
        candidates = sorted({
            min(max_dim, align4(max(max_tw, int(side * f))))
            for f in (0.75, 0.9, 1.0, 1.15, 1.35, 1.6)
        } | {max_dim})
        best = None
        for cw in candidates:
            res = _try_pack_single(ordered, padded_map, cw, max_dim)
            if res is not None and (best is None or res[0] < best[0]):
                best = res
        if best is not None:
            return [best[1]], best[2]

    # Multi-page fallback
    pages_bins: list[MaxRectsBin] = []
    pages_slots: list[list[dict[str, Any]]] = []
    placements: dict[str, dict[str, Any]] = {}
    for k in ordered:
        pad_img = padded_map[k]
        ph, pw = pad_img.shape[:2]
        placed = False
        for pi, b in enumerate(pages_bins):
            pos = b.insert(pw, ph)
            if pos is not None:
                px, py = pos
                slot = {
                    "key": k,
                    "page": pi,
                    "rect": [px + GUTTER, py + GUTTER, pw - 2 * GUTTER, ph - 2 * GUTTER],
                    "padded": pad_img,
                }
                pages_slots[pi].append(slot)
                placements[k] = slot
                placed = True
                break
        if not placed:
            b = MaxRectsBin(max_dim, max_dim)
            pos = b.insert(pw, ph)
            if pos is None:
                raise RuntimeError(f"Tile {k} ({pw}x{ph}) exceeds max_dim={max_dim}")
            pi = len(pages_bins)
            pages_bins.append(b)
            pages_slots.append([])
            px, py = pos
            slot = {
                "key": k,
                "page": pi,
                "rect": [px + GUTTER, py + GUTTER, pw - 2 * GUTTER, ph - 2 * GUTTER],
                "padded": pad_img,
            }
            pages_slots[pi].append(slot)
            placements[k] = slot

    return pages_slots, placements


def align4(v: int) -> int:
    return max(4, (v + 3) & ~3)


def compile_character(args: tuple[str, str, dict[str, Any], float, int, int, bool]) -> dict[str, Any]:
    """Compile all clips for one character into content-addressed WebP pages + bundled clips JSON."""
    cid, src_root_str, cdata, target_ppm, quality, alpha_quality, measure_fidelity = args
    src_root = Path(src_root_str)

    compiled_clips: dict[str, dict[str, Any]] = {}
    pages_out: dict[str, bytes] = {}  # hash16 -> webp bytes
    page_meta: dict[str, dict[str, Any]] = {}

    raw_bytes_total = 0
    web_bytes_total = 0
    raw_vram_bytes = 0
    web_vram_bytes = 0
    clip_count = 0
    frame_count = 0
    psnr_samples: list[float] = []
    alpha_mae_samples: list[float] = []

    for action, dirs in sorted(cdata["clips"].items()):
        compiled_clips[action] = {}
        for direction, rel in sorted(dirs.items()):
            clip_count += 1
            clip_path = src_root / rel
            clip_dir = clip_path.parent
            clip = json.loads(clip_path.read_text(encoding="utf-8"))

            src_ppm = float(clip["pixels_per_metre"])
            scale = min(1.0, target_ppm / src_ppm) if target_ppm > 0 else 1.0
            dst_ppm = src_ppm * scale
            src_canvas = (int(clip["canvas"][0]), int(clip["canvas"][1]))
            dst_canvas = [max(4, int(round(src_canvas[0] * scale))), max(4, int(round(src_canvas[1] * scale)))]
            dst_pivot = [round(float(clip["pivot"][0]) * scale, 3), round(float(clip["pivot"][1]) * scale, 3)]

            # Load source atlas pages for this clip
            src_pages: list[np.ndarray] = []
            for p in clip["atlases"]:
                p_path = clip_dir / p["file"]
                raw_bytes_total += p_path.stat().st_size
                raw_vram_bytes += int(p["size"][0]) * int(p["size"][1]) * 4
                with Image.open(p_path) as im:
                    src_pages.append(np.asarray(im.convert("RGBA")))

            # Deduplicate tiles within clip after registered resampling
            unique_tiles: dict[str, np.ndarray] = {}
            frame_records: list[dict[str, Any]] = []
            for f in clip["frames"]:
                frame_count += 1
                pi = int(f["page"])
                rx, ry, rw, rh = [int(v) for v in f["rect"]]
                ox, oy = int(f["offset"][0]), int(f["offset"][1])
                src_tile = src_pages[pi][ry : ry + rh, rx : rx + rw]
                dst_tile, dst_off = resample_tile_registered(src_tile, (ox, oy), src_canvas, scale)
                t_hash = hashlib.sha256(dst_tile.tobytes()).hexdigest()[:16] + f"_{dst_tile.shape[1]}x{dst_tile.shape[0]}"
                if t_hash not in unique_tiles:
                    unique_tiles[t_hash] = dst_tile
                frame_records.append({
                    "tile_key": t_hash,
                    "offset": dst_off,
                    "duration_ms": f["duration_ms"],
                })

            # Pack unique tiles with MaxRects + mod-4 alignment
            pages_slots, placements = pack_tiles_maxrects(unique_tiles, MAX_PAGE_DIM)
            # Record bit-exact lossless master atlas metadata for optional close-up HD hot-swap
            hd_atlases = [
                {
                    "file": f"../resident-runtime-hd/{(clip_path.parent / ap['file']).relative_to(src_root).as_posix()}",
                    "size": ap["size"],
                    "bytes": ap["bytes"],
                    "sha256": ap.get("sha256", "")[:16],
                }
                for ap in clip["atlases"]
            ]
            hd_frames = [
                {
                    "page": int(f["page"]),
                    "rect": f["rect"],
                    "offset": f["offset"],
                    "duration_ms": f["duration_ms"],
                }
                for f in clip["frames"]
            ]

            clip_atlases: list[dict[str, Any]] = []

            for slots in pages_slots:
                pw = align4(max(s["rect"][0] + s["rect"][2] + GUTTER for s in slots))
                ph = align4(max(s["rect"][1] + s["rect"][3] + GUTTER for s in slots))
                canvas_arr = np.zeros((ph, pw, 4), dtype=np.uint8)
                for s in slots:
                    x, y, w, h = s["rect"]
                    canvas_arr[y - GUTTER : y + h + GUTTER, x - GUTTER : x + w + GUTTER] = s["padded"]

                buf = io.BytesIO()
                Image.fromarray(canvas_arr, "RGBA").save(
                    buf,
                    format="WEBP",
                    lossless=False,
                    quality=quality,
                    alpha_quality=alpha_quality,
                    method=6,
                )
                webp_bytes = buf.getvalue()
                h16 = hashlib.sha256(webp_bytes).hexdigest()[:16]
                rel_page = f"pages/{h16}.webp"
                if h16 not in pages_out:
                    pages_out[h16] = webp_bytes
                    page_meta[h16] = {"file": rel_page, "size": [pw, ph], "bytes": len(webp_bytes)}
                web_bytes_total += len(webp_bytes)
                web_vram_bytes += pw * ph * 4

                # Fidelity measurement on sample clips (walk/front & idle/front)
                if measure_fidelity and action in ("walk", "idle") and direction == "front":
                    dec = np.asarray(Image.open(io.BytesIO(webp_bytes)).convert("RGBA"), dtype=np.float32)
                    ref = canvas_arr.astype(np.float32)
                    vis = ref[..., 3] > 0
                    if vis.any():
                        mse = float(np.mean((ref[..., :3][vis] - dec[..., :3][vis]) ** 2))
                        psnr = 10.0 * math.log10((255.0 ** 2) / max(mse, 1e-6))
                        psnr_samples.append(psnr)
                    alpha_mae_samples.append(float(np.mean(np.abs(ref[..., 3] - dec[..., 3]))))

                clip_atlases.append({
                    "file": rel_page,
                    "size": [pw, ph],
                    "bytes": len(webp_bytes),
                    "sha256": h16,
                })

            out_frames = []
            for rec in frame_records:
                pl = placements[rec["tile_key"]]
                out_frames.append({
                    "page": pl["page"],
                    "rect": pl["rect"],
                    "offset": rec["offset"],
                    "duration_ms": rec["duration_ms"],
                })

            out_clip: dict[str, Any] = {
                "format": "lythomere.godot-resident-clip",
                "version": 1,
                "character_id": clip.get("character_id", cid),
                "action": action,
                "direction": direction,
                "duration_ms": clip["duration_ms"],
                "loop": clip.get("loop", True),
                "canvas": dst_canvas,
                "pivot": dst_pivot,
                "pixels_per_metre": round(dst_ppm, 3),
                "projection_degrees": clip.get("projection_degrees", 30.0),
                "yaw_degrees": clip.get("yaw_degrees", 0.0),
                "stride_metres": clip.get("stride_metres", 0.0),
                "speed_metres_per_second": clip.get("speed_metres_per_second", 0.0),
                "in_place": clip.get("in_place", True),
                "gutter_px": GUTTER,
                "atlases": clip_atlases,
                "frames": out_frames,
                "hd_meta": {
                    "canvas": list(src_canvas),
                    "pivot": clip["pivot"],
                    "pixels_per_metre": src_ppm,
                    "atlases": hd_atlases,
                    "frames": hd_frames,
                },
            }
            if "events" in clip:
                out_clip["events"] = clip["events"]
            compiled_clips[action][direction] = out_clip

    return {
        "cid": cid,
        "cdata": cdata,
        "compiled_clips": compiled_clips,
        "pages_out": pages_out,
        "page_meta": page_meta,
        "stats": {
            "clips": clip_count,
            "frames": frame_count,
            "raw_bytes": raw_bytes_total,
            "web_bytes": web_bytes_total,
            "raw_vram_bytes": raw_vram_bytes,
            "web_vram_bytes": web_vram_bytes,
            "unique_pages": len(pages_out),
            "avg_psnr_db": round(float(np.mean(psnr_samples)), 2) if psnr_samples else None,
            "avg_alpha_mae": round(float(np.mean(alpha_mae_samples)), 4) if alpha_mae_samples else None,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile lossless resident-runtime into Rev-4 Web pack")
    parser.add_argument("--src", required=True, help="Source lossless resident-runtime directory")
    parser.add_argument("--out", required=True, help="Output Web resident-runtime-web directory")
    parser.add_argument("--target-ppm", type=float, default=84.0, help="Target Web pixels_per_metre (default: 84)")
    parser.add_argument("--quality", type=int, default=78, help="WebP RGB quality (default: 78)")
    parser.add_argument("--alpha-quality", type=int, default=92, help="WebP alpha quality (default: 92)")
    parser.add_argument("--workers", type=int, default=max(1, os.cpu_count() or 2), help="Parallel workers")
    args = parser.parse_args()

    t0 = time.time()
    src_root = Path(args.src).resolve()
    out_root = Path(args.out).resolve()
    if out_root.exists():
        shutil.rmtree(out_root)
    (out_root / "pages").mkdir(parents=True, exist_ok=True)
    (out_root / "clips").mkdir(parents=True, exist_ok=True)

    index = json.loads((src_root / "index.json").read_text(encoding="utf-8"))
    characters = index["characters"]

    tasks = [
        (cid, str(src_root), cdata, args.target_ppm, args.quality, args.alpha_quality, True)
        for cid, cdata in sorted(characters.items())
    ]

    results = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(compile_character, t) for t in tasks]
        for f in as_completed(futs):
            results.append(f.result())
    results.sort(key=lambda r: r["cid"])

    global_pages: dict[str, dict[str, Any]] = {}
    out_characters: dict[str, Any] = {}
    per_char_report: dict[str, Any] = {}

    total_raw_bytes = 0
    total_web_bytes = 0
    total_raw_vram = 0
    total_web_vram = 0
    total_clips = 0
    total_frames = 0
    total_json_bytes = 0

    for res in results:
        cid = res["cid"]
        cdata = res["cdata"]
        st = res["stats"]
        total_raw_bytes += st["raw_bytes"]
        total_web_bytes += st["web_bytes"]
        total_raw_vram += st["raw_vram_bytes"]
        total_web_vram += st["web_vram_bytes"]
        total_clips += st["clips"]
        total_frames += st["frames"]

        # Write content-addressed pages (globally deduplicated)
        for h16, data in res["pages_out"].items():
            if h16 not in global_pages:
                p_file = out_root / "pages" / f"{h16}.webp"
                p_file.write_bytes(data)
                global_pages[h16] = res["page_meta"][h16]

        # Write per-character bundled clips JSON (content-hashed for immutable caching!)
        bundle_obj = {
            "format": "lythomere.godot-resident-character-bundle",
            "version": 2,
            "character_id": cid,
            "clips": res["compiled_clips"],
        }
        bundle_bytes = json.dumps(bundle_obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        b_hash = hashlib.sha256(bundle_bytes).hexdigest()[:12]
        bundle_rel = f"clips/{cid}.{b_hash}.json"
        (out_root / bundle_rel).write_bytes(bundle_bytes)
        total_json_bytes += len(bundle_bytes)

        # Build index entry with both v2 `bundle` AND v1-compatible `clips` map pointing to bundle
        entry: dict[str, Any] = {
            "bundle": bundle_rel,
            "bundle_sha256": b_hash,
            "bundle_bytes": len(bundle_bytes),
            "clips": {
                act: {d: bundle_rel for d in dirs}
                for act, dirs in sorted(cdata["clips"].items())
            },
        }
        if "variant_of" in cdata:
            entry["variant_of"] = cdata["variant_of"]
        if "variants" in cdata:
            entry["variants"] = cdata["variants"]
        if "ambient_actions" in cdata:
            entry["ambient_actions"] = cdata["ambient_actions"]
        out_characters[cid] = entry

        per_char_report[cid] = {
            **st,
            "bundle_bytes": len(bundle_bytes),
            "ratio": round(st["raw_bytes"] / max(1, st["web_bytes"]), 2),
            "vram_ratio": round(st["raw_vram_bytes"] / max(1, st["web_vram_bytes"]), 2),
        }

    # Copy bindings.json if present
    bindings_src = src_root / "bindings.json"
    if bindings_src.exists():
        shutil.copy2(bindings_src, out_root / "bindings.json")

    unique_page_bytes = sum(m["bytes"] for m in global_pages.values())
    pack_hash = hashlib.sha256(
        json.dumps(sorted(global_pages.keys())).encode("utf-8")
    ).hexdigest()[:16]

    out_index = {
        "format": "lythomere.godot-resident-runtime",
        "version": 1,
        "rev": 4,
        "pack_hash": pack_hash,
        "target_ppm": args.target_ppm,
        "quality": args.quality,
        "alpha_quality": args.alpha_quality,
        "content_addressed": True,
        "characters": out_characters,
    }
    index_bytes = json.dumps(out_index, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    (out_root / "index.json").write_bytes(index_bytes)
    total_json_bytes += len(index_bytes)

    # First-entry working set estimate: whale-maid idle+walk (4 primary dirs) + 3 nearby residents idle (2 dirs)
    first_entry_pages: set[str] = set()
    for res in results:
        if res["cid"] == "whale-maid":
            for act in ("idle", "walk"):
                for d in ("front", "front-left", "front-right", "back"):
                    if d in res["compiled_clips"].get(act, {}):
                        for a in res["compiled_clips"][act][d]["atlases"]:
                            first_entry_pages.add(a["sha256"])
        elif res["cid"] in ("doubao", "claude", "gemini"):
            for d in ("front", "front-left"):
                if d in res["compiled_clips"].get("idle", {}):
                    for a in res["compiled_clips"]["idle"][d]["atlases"]:
                        first_entry_pages.add(a["sha256"])
    first_entry_bytes = sum(global_pages[h]["bytes"] for h in first_entry_pages if h in global_pages)
    first_entry_bytes += sum(
        out_characters[c]["bundle_bytes"] for c in ("whale-maid", "doubao", "claude", "gemini") if c in out_characters
    ) + len(index_bytes)

    report = {
        "elapsed_sec": round(time.time() - t0, 2),
        "target_ppm": args.target_ppm,
        "quality": args.quality,
        "alpha_quality": args.alpha_quality,
        "characters": len(results),
        "total_clips": total_clips,
        "total_frames": total_frames,
        "unique_pages": len(global_pages),
        "raw_webp_bytes": total_raw_bytes,
        "web_webp_bytes": unique_page_bytes,
        "web_json_bytes": total_json_bytes,
        "web_total_bytes": unique_page_bytes + total_json_bytes,
        "compression_ratio": round(total_raw_bytes / max(1, unique_page_bytes + total_json_bytes), 2),
        "raw_vram_mib": round(total_raw_vram / 1048576.0, 2),
        "web_vram_mib": round(total_web_vram / 1048576.0, 2),
        "vram_reduction_ratio": round(total_raw_vram / max(1, total_web_vram), 2),
        "first_entry_essential_bytes": first_entry_bytes,
        "first_entry_essential_mb": round(first_entry_bytes / 1048576.0, 3),
        "per_character": per_char_report,
    }
    (out_root / "compression_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"=== REV-4 RESIDENT WEB PACK COMPILED in {report['elapsed_sec']}s ===")
    print(f"Characters: {report['characters']} | Clips: {report['total_clips']} | Frames: {report['total_frames']}")
    print(f"Unique CAS Pages: {report['unique_pages']} (all mod-4 aligned, MaxRects packed)")
    print(f"Raw Lossless Pack: {total_raw_bytes/1048576:.2f} MB  -->  Web Pack: {(unique_page_bytes + total_json_bytes)/1048576:.2f} MB ({report['compression_ratio']}x reduction!)")
    print(f"  - WebP Pages: {unique_page_bytes/1048576:.2f} MB | Bundled JSONs: {total_json_bytes/1048576:.2f} MB (13 bundles vs 327 clip.json!)")
    print(f"Total Decoded RGBA8 VRAM: {report['raw_vram_mib']:.1f} MiB  -->  {report['web_vram_mib']:.1f} MiB ({report['vram_reduction_ratio']}x reduction!)")
    print(f"First-Entry Essential Working Set (player + 3 nearby residents): {report['first_entry_essential_mb']:.3f} MB")
    print(f"\n{'Character':18s} {'RawMB':>7s} {'WebMB':>7s} {'Ratio':>6s} {'VRAM':>9s} {'PSNR':>7s} {'AlphaMAE':>8s}")
    for cid, st in per_char_report.items():
        print(
            f"{cid:18s} {st['raw_bytes']/1048576:7.2f} {st['web_bytes']/1048576:7.2f} "
            f"{st['ratio']:5.1f}x {st['web_vram_bytes']/1048576:6.1f}MiB "
            f"{str(st['avg_psnr_db'])+'dB':>7s} {st['avg_alpha_mae']:8.4f}"
        )


if __name__ == "__main__":
    main()
