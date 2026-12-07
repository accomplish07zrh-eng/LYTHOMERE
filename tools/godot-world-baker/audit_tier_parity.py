import json, pathlib, math, sys
import numpy as np
from PIL import Image

SCRATCH = pathlib.Path(r"C:\Users\17018\.gemini\antigravity\brain\3f40a048-ef97-49a1-bb04-74c86b2d9b9a\scratch")
FINAL = SCRATCH / "rev3_final"

def load_rgb(p: pathlib.Path, size=None):
    im = Image.open(p).convert("RGB")
    if size and im.size != size:
        im = im.resize(size, Image.Resampling.LANCZOS)
    return np.asarray(im, dtype=np.float32) / 255.0

def ssim_psnr_luma(a, b):
    mse = float(((a - b) ** 2).mean())
    psnr = 20.0 * math.log10(1.0 / math.sqrt(max(mse, 1e-10)))
    mae = float(np.abs(a - b).mean())
    def ssim_ch(x, y):
        c1, c2 = 0.01**2, 0.03**2
        h, w = x.shape
        bh, bw = h // 8, w // 8
        xb = x[:bh*8, :bw*8].reshape(bh, 8, bw, 8)
        yb = y[:bh*8, :bw*8].reshape(bh, 8, bw, 8)
        mx = xb.mean(axis=(1, 3)); my = yb.mean(axis=(1, 3))
        vx = ((xb - mx[:, None, :, None])**2).mean(axis=(1, 3))
        vy = ((yb - my[:, None, :, None])**2).mean(axis=(1, 3))
        cov = ((xb - mx[:, None, :, None]) * (yb - my[:, None, :, None])).mean(axis=(1, 3))
        return float((((2*mx*my + c1)*(2*cov + c2)) / ((mx**2 + my**2 + c1)*(vx + vy + c2))).mean())
    ssim = sum(ssim_ch(a[:, :, c], b[:, :, c]) for c in range(3)) / 3.0
    la = float((0.299*a[:,:,0] + 0.587*a[:,:,1] + 0.114*a[:,:,2]).mean())
    lb = float((0.299*b[:,:,0] + 0.587*b[:,:,1] + 0.114*b[:,:,2]).mean())
    return {"ssim": round(ssim, 4), "psnr": round(psnr, 2), "mae": round(mae, 4), "luma_a": round(la, 4), "luma_b": round(lb, 4)}

def sharpness(a):
    g = 0.299*a[:,:,0] + 0.587*a[:,:,1] + 0.114*a[:,:,2]
    lap = -4*g[1:-1,1:-1] + g[:-2,1:-1] + g[2:,1:-1] + g[1:-1,:-2] + g[1:-1,2:]
    return float(lap.var() * 10000.0)

def audit_cross_tier():
    out = {}
    for view in ["720p_day", "720p_night", "720p_fountain", "720p_rain", "720p_snow"]:
        ref_p = FINAL / f"final_rtx5070_gl_{view}.png"
        if not ref_p.exists():
            continue
        ref = load_rgb(ref_p)
        ref_sz = (ref.shape[1], ref.shape[0])
        out[view] = {"rtx5070_sharp": round(sharpness(ref), 3)}
        for tier in ["final_radeon610m", "final_cpu_warp", "final_cpu_lavapipe"]:
            tp = FINAL / f"{tier}_{view}.png"
            if tp.exists():
                cur = load_rgb(tp, size=ref_sz)
                m = ssim_psnr_luma(ref, cur)
                m["sharp"] = round(sharpness(cur), 3)
                out[view][tier] = m
    print("=== CROSS-TIER VISUAL PARITY (vs RTX 5070 Reference) ===")
    for view, d in out.items():
        print(f"  [{view}] rtx_sharp={d['rtx5070_sharp']:.2f}")
        for k, m in d.items():
            if k == "rtx5070_sharp": continue
            print(f"    {k:20s}: SSIM={m['ssim']:.4f} PSNR={m['psnr']:5.2f}dB MAE={m['mae']:.4f} luma={m['luma_b']:.3f}(ref {m['luma_a']:.3f}) sharp={m['sharp']:.2f}")
    (FINAL / "cross_tier_parity.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

def audit_46_views():
    ref_dir = pathlib.Path(r"D:\dev\aureth-art-evidence-20261206\final\A-registered")
    r2_dir = SCRATCH / "final_46"
    r3_dir = FINAL / "views_46"
    if not r3_dir.exists():
        return
    rows = []
    for p3 in sorted(r3_dir.glob("*.png")):
        key = p3.stem
        pa = ref_dir / f"{key}.png"
        p2 = r2_dir / f"{key}.png"
        a3 = load_rgb(p3)
        sh3 = sharpness(a3)
        rec = {"key": key, "r3_sharp": round(sh3, 3)}
        if pa.exists():
            aa = load_rgb(pa, size=(a3.shape[1], a3.shape[0]))
            rec["vs_threejs"] = ssim_psnr_luma(aa, a3)
            rec["threejs_sharp"] = round(sharpness(aa), 3)
            rec["sharp_ratio_vs_threejs"] = round(sh3 / max(1e-6, rec["threejs_sharp"]), 3)
        if p2.exists():
            a2 = load_rgb(p2, size=(a3.shape[1], a3.shape[0]))
            rec["vs_r2"] = ssim_psnr_luma(a2, a3)
            rec["r2_sharp"] = round(sharpness(a2), 3)
            rec["sharp_ratio_vs_r2"] = round(sh3 / max(1e-6, rec["r2_sharp"]), 3)
        rows.append(rec)
    if not rows:
        return
    sh_ratios_3 = sorted(r["sharp_ratio_vs_threejs"] for r in rows if "sharp_ratio_vs_threejs" in r)
    sh_ratios_r2 = sorted(r["sharp_ratio_vs_r2"] for r in rows if "sharp_ratio_vs_r2" in r)
    mean_ssim_3 = sum(r["vs_threejs"]["ssim"] for r in rows if "vs_threejs" in r) / max(1, len(sh_ratios_3))
    mean_ssim_r2 = sum(r["vs_r2"]["ssim"] for r in rows if "vs_r2" in r) / max(1, len(sh_ratios_r2))
    med = lambda arr: arr[len(arr)//2] if arr else 0.0
    print(f"\n=== 46 OFFICIAL VIEWS AUDIT (n={len(rows)}) ===")
    print(f"  vs Original Three.js : mean SSIM={mean_ssim_3:.4f} | median sharpness ratio={med(sh_ratios_3):.3f}x")
    print(f"  vs Round-2 Baseline  : mean SSIM={mean_ssim_r2:.4f} | median sharpness ratio={med(sh_ratios_r2):.3f}x")
    (FINAL / "audit_46_views.json").write_text(json.dumps({
        "count": len(rows),
        "mean_ssim_vs_threejs": round(mean_ssim_3, 4),
        "median_sharp_ratio_vs_threejs": round(med(sh_ratios_3), 3),
        "mean_ssim_vs_r2": round(mean_ssim_r2, 4),
        "median_sharp_ratio_vs_r2": round(med(sh_ratios_r2), 3),
        "views": rows,
    }, indent=2), encoding="utf-8")

if __name__ == "__main__":
    audit_cross_tier()
    audit_46_views()
