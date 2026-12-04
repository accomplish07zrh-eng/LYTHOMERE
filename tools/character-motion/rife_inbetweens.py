"""Insert AI in-betweens into an existing transparent take with RIFE 4.26."""

import argparse
from fractions import Fraction
from pathlib import Path
import sys
import time

import numpy as np
from PIL import Image

from motion_io import load_source, require, write_json, write_source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--upstream", required=True, type=Path, help="Official Practical-RIFE checkout")
    parser.add_argument("--weights", required=True, type=Path, help="Extracted RIFEv4.26_0921 weight directory")
    parser.add_argument("--factor", type=int, choices=range(2, 9), default=2, metavar="2..8")
    parser.add_argument("--device", choices=("cpu", "cuda"))
    parser.add_argument("--hold", type=int, nargs="+", default=[], metavar="FRAME",
                        help="Keep a frame unchanged until the next key; use for blinks and cut poses")
    args = parser.parse_args()
    source = load_source(args.source)
    require(len(source.files) >= 2, "RIFE needs at least two existing poses")
    held = set(args.hold)
    require(all(0 <= frame < len(source.files) - 1 for frame in held),
            "Held intervals must start before the last source frame")
    for path in (args.upstream / "model" / "warplayer.py", args.weights / "IFNet_HDv3.py", args.weights / "flownet.pkl"):
        require(path.is_file(), f"Missing RIFE file: {path}")

    import torch
    import torch.nn.functional as F

    device = args.device or ("cuda" if torch.cuda.is_available() else "cpu")
    require(device != "cuda" or torch.cuda.is_available(), "CUDA was requested but is unavailable")
    if device == "cpu":
        torch.set_num_threads(min(4, torch.get_num_threads()))
    sys.path[:0] = [str(args.weights.resolve()), str(args.upstream.resolve())]
    from IFNet_HDv3 import IFNet

    net = IFNet()
    weights = torch.load(args.weights / "flownet.pkl", map_location="cpu", weights_only=True)
    weights = {name.removeprefix("module."): value for name, value in weights.items()}
    net.load_state_dict({name: value for name, value in weights.items()
                         if not name.startswith(("teacher.", "caltime."))})
    net = net.eval().to(device)
    pad = (0, -source.width % 64, 0, -source.height % 64)

    def input_frame(image):
        rgba = torch.from_numpy(np.array(image)).to(device=device, dtype=torch.float32) / 255
        rgba = rgba.permute(2, 0, 1).unsqueeze(0)
        alpha, rgb = rgba[:, 3:4], rgba[:, :3]
        # RIFE estimates motion on a neutral BGR foreground composite. The same predicted
        # flows then advect premultiplied color and alpha together, avoiding key-colored edges.
        linear = torch.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
        bgr = (rgb * alpha + 0.43 * (1 - alpha)).flip((1,))
        return F.pad(torch.cat((bgr, linear * alpha, alpha), dim=1), pad, mode="replicate")

    def unpack(planes):
        planes = planes[0, 3:7, :source.height, :source.width].clamp(0, 1)
        alpha = planes[3:4]
        rgb = (planes[:3] / alpha.clamp(min=1 / 255)).clamp(0, 1)
        rgb = torch.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - 0.055)
        image = torch.cat((rgb, alpha)).permute(1, 2, 0).mul(255).round().to(torch.uint8).cpu().numpy()
        return Image.fromarray(image)

    origin = []

    def generated():
        left_image = source.image(0)
        with torch.inference_mode():
            left = input_frame(left_image)
            for i in range(len(source.files) - 1):
                right_image = source.image(i + 1)
                right = input_frame(right_image)
                duration = source.durations[i]
                if i in held:
                    origin.append({"source": i, "held": True})
                    yield left_image, source.times[i], duration
                    left_image, left = right_image, right
                    continue
                pair = torch.cat((left, right), 1)
                require(duration >= args.factor, "An input frame is too short to divide into more timestamps")
                for part in range(args.factor):
                    begin = round(Fraction(duration * part, args.factor))
                    end = round(Fraction(duration * (part + 1), args.factor))
                    if part == 0:
                        image = left_image
                    else:
                        _, _, merged = net(pair, timestep=part / args.factor, scale_list=[16, 8, 4, 2, 1])
                        image = unpack(merged[-1])
                    origin.append({"source": i} if part == 0 else {"between": [i, i + 1], "fraction": part / args.factor})
                    yield image, source.times[i] + begin, end - begin
                left_image, left = right_image, right
            origin.append({"source": len(source.files) - 1})
            yield left_image, source.times[-1], source.durations[-1]

    if device == "cuda":
        torch.cuda.reset_peak_memory_stats()
    start = time.monotonic()
    out = write_source(generated(), args.out)
    seconds = round(time.monotonic() - start, 3)
    write_json(out.parent / "interpolation.json", {"version": 1, "method": "RIFE 4.26", "sourceId": source.identity,
               "device": device, "seconds": seconds, "frames": origin,
               "gpu": torch.cuda.get_device_name() if device == "cuda" else None,
               "peakCudaBytes": torch.cuda.max_memory_allocated() if device == "cuda" else None})
    print(f"{out} ({device}, {seconds:.2f} s, {len(source.files)} source poses)")


if __name__ == "__main__":
    main()
