#!/usr/bin/env python3
"""Compare 46 camera-registered views across reference, baseline, and candidate renders."""
import argparse
import json
import math
import pathlib
import numpy as np
from PIL import Image


def compute_metrics(p1: pathlib.Path, p2: pathlib.Path):
    a = np.asarray(Image.open(p1).convert("RGB"), dtype=np.float32) / 255.0
    b = np.asarray(Image.open(p2).convert("RGB"), dtype=np.float32) / 255.0
    if a.shape != b.shape:
        b = np.asarray(
            Image.open(p2).convert("RGB").resize((a.shape[1], a.shape[0]), Image.Resampling.LANCZOS),
            dtype=np.float32,
        ) / 255.0
    mae = float(np.abs(a - b).mean())
    mse = float(((a - b) ** 2).mean())
    psnr = 20.0 * math.log10(1.0 / math.sqrt(max(mse, 1e-10)))

    def ssim_ch(x, y):
        c1, c2 = 0.01 ** 2, 0.03 ** 2
        h, w = x.shape
        bh, bw = h // 8, w // 8
        xb = x[: bh * 8, : bw * 8].reshape(bh, 8, bw, 8)
        yb = y[: bh * 8, : bw * 8].reshape(bh, 8, bw, 8)
        mx = xb.mean(axis=(1, 3))
        my = yb.mean(axis=(1, 3))
        vx = ((xb - mx[:, None, :, None]) ** 2).mean(axis=(1, 3))
        vy = ((yb - my[:, None, :, None]) ** 2).mean(axis=(1, 3))
        cov = ((xb - mx[:, None, :, None]) * (yb - my[:, None, :, None])).mean(axis=(1, 3))
        num = (2.0 * mx * my + c1) * (2.0 * cov + c2)
        den = (mx ** 2 + my ** 2 + c1) * (vx + vy + c2)
        return float((num / den).mean())

    ssim = sum(ssim_ch(a[:, :, c], b[:, :, c]) for c in range(3)) / 3.0
    return mae, psnr, ssim


def main() -> None:
    ap = argparse.ArgumentParser(description="46-view SSIM / PSNR / MAE visual regression comparator.")
    ap.add_argument("--ref", required=True, type=pathlib.Path, help="Reference renders directory (e.g. Three.js A)")
    ap.add_argument("--base", type=pathlib.Path, help="Optional baseline Godot renders directory (B)")
    ap.add_argument("--cand", required=True, type=pathlib.Path, help="Candidate Godot renders directory (D)")
    ap.add_argument("--out", type=pathlib.Path, help="Optional JSON report path")
    args = ap.parse_args()

    rows = []
    for cand_png in sorted(args.cand.glob("*.png")):
        key = cand_png.stem
        rp = args.ref / f"{key}.png"
        if not rp.exists():
            continue
        bp = (args.base / f"{key}.png") if args.base else None
        mae_d, psnr_d, ssim_d = compute_metrics(rp, cand_png)
        if bp and bp.exists():
            mae_b, psnr_b, ssim_b = compute_metrics(rp, bp)
            _, _, ssim_bd = compute_metrics(bp, cand_png)
        else:
            mae_b = psnr_b = ssim_b = ssim_bd = 0.0
        rows.append(
            {
                "key": key,
                "A_vs_D_mae": round(mae_d, 4),
                "A_vs_D_psnr": round(psnr_d, 2),
                "A_vs_D_ssim": round(ssim_d, 4),
                "A_vs_B_mae": round(mae_b, 4),
                "A_vs_B_psnr": round(psnr_b, 2),
                "A_vs_B_ssim": round(ssim_b, 4),
                "B_vs_D_ssim": round(ssim_bd, 4),
                "ssim_delta_vs_B": round(ssim_d - ssim_b, 4),
            }
        )

    rows.sort(key=lambda r: r["A_vs_D_ssim"])
    n = max(1, len(rows))
    mean_d = {
        "ssim": round(sum(r["A_vs_D_ssim"] for r in rows) / n, 4),
        "psnr": round(sum(r["A_vs_D_psnr"] for r in rows) / n, 2),
        "mae": round(sum(r["A_vs_D_mae"] for r in rows) / n, 4),
    }
    mean_b = {
        "ssim": round(sum(r["A_vs_B_ssim"] for r in rows) / n, 4),
        "psnr": round(sum(r["A_vs_B_psnr"] for r in rows) / n, 2),
        "mae": round(sum(r["A_vs_B_mae"] for r in rows) / n, 4),
    }
    print(f"COMPARED {len(rows)} VIEWS")
    if args.base:
        print(f"MEAN A-vs-B: SSIM={mean_b['ssim']:.4f} PSNR={mean_b['psnr']:.2f}dB MAE={mean_b['mae']:.4f}")
    print(f"MEAN A-vs-D: SSIM={mean_d['ssim']:.4f} PSNR={mean_d['psnr']:.2f}dB MAE={mean_d['mae']:.4f}")
    out_path = args.out or (args.cand / "visual_compare_46.json")
    out_path.write_text(
        json.dumps({"count": len(rows), "mean_A_vs_B": mean_b, "mean_A_vs_D": mean_d, "views": rows}, indent=2),
        encoding="utf-8",
    )
    print("SAVED:", out_path)


if __name__ == "__main__":
    main()
