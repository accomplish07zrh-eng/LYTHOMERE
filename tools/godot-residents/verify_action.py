"""Decode and compare the three retained GitHub Actions artifacts against their own review frames."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
import sys
from time import perf_counter
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "character-motion"))

import numpy as np
from PIL import Image

from atlas import decode, visible_equal
from clips import load_pages
from motion_io import require, write_json
from sources import DIRECTIONS, json_bytes, sha_file


RUN = 47532739123
COMMIT = "641d0f8601b7d90712035c33a69aaf7b14c44967"
ARTIFACTS = {
    "idle": (15938177730, "84b86b8042be746de1b1d52479dbbd6c55ce8705c80f429b5d682aafc0763a86"),
    "walk": (15937518130, "7a9ceee8ea5fcd2566336fb23aa2ae69807a97468fbba22e61d3ccdb8c5a406b"),
    "run": (15937428768, "0babaf4898d5b0eebad4aa3693c5d07dbda2bef435b2fef8b6e31bee301ccc45"),
}


def verify_direction(read, action, direction):
    clip = json_bytes(read("clip.json"))
    movement = json_bytes(read("locomotion.json"))
    frames = clip["frames"]
    count = len(frames)
    require(clip["name"] == action and clip["direction"] == direction and clip["loop"]
            and movement["frameCount"] == count and abs(sum(f["durationMs"] for f in frames) - clip["durationMs"]) < 1e-6,
            f"Unexpected clip identity or timeline: {action}/{direction}")
    canvas = (clip["width"], clip["height"])
    pages, _, _ = load_pages(read, clip)
    sheet_meta = json_bytes(read("sheet.json"))
    columns, rows = sheet_meta["columns"], sheet_meta["rows"]
    require(sheet_meta["frameCount"] == count, "Wrong sheet frame count")
    sheet = np.asarray(decode(read("sheet.png"), "PNG", (columns * canvas[0], rows * canvas[1])))
    with Image.open(BytesIO(read("contact.jpg"))) as contact:
        contact.load()
    with Image.open(BytesIO(read("preview.webp"))) as preview:
        require(preview.n_frames == count and preview.info["loop"] == 0, "Invalid looping preview")
        for index in range(count):
            preview.seek(index)
            require(preview.mode == "RGBA" and preview.getchannel("A").getbbox(), "Empty or opaque-format preview frame")
    sheet_soft_rgb_differences = 0
    for index, frame in enumerate(frames):
        original = decode(read(f"review/{index:06d}.png"), "PNG", canvas)
        x, y, w, h = frame["rect"]
        restored = Image.new("RGBA", canvas)
        restored.paste(pages[frame["page"]].crop((x, y, x+w, y+h)), tuple(frame["offset"]))
        require(visible_equal(restored, original), f"Atlas differs from registered review frame {action}/{direction}/{index}")
        left, top = index % columns * canvas[0], index // columns * canvas[1]
        grid = sheet[top:top + canvas[1], left:left + canvas[0]]
        reference = np.asarray(original)
        alpha = reference[..., 3]
        require(np.array_equal(grid[..., 3], alpha) and np.array_equal(grid[alpha == 255], reference[alpha == 255]),
                f"Sheet shape, opacity or opaque colors differ: {action}/{direction}/{index}")
        soft = (alpha > 0) & (alpha < 255)
        if not np.array_equal(grid[soft], reference[soft]):
            sheet_soft_rgb_differences += 1
    return {"frames": count, "pages": len(pages), "atlas_review_exact_frames": count,
            "sheet_alpha_and_opaque_exact_frames": count, "sheet_soft_rgb_different_frames": sheet_soft_rgb_differences,
            "preview_frames_decoded": count, "duration_ms": clip["durationMs"],
            "stride_metres": movement["strideMetres"], "speed_metres_per_second": movement["speedMetresPerSecond"]}


def verify_archive(folder, action):
    artifact_id, expected = ARTIFACTS[action]
    path = folder / f"whale-maid-{action}-8-directions.zip"
    require(sha_file(path) == expected, f"Downloaded ZIP SHA-256 differs: {path.name}")
    start = perf_counter()
    with ZipFile(path) as archive:
        require(archive.testzip() is None, f"Invalid ZIP CRC: {path.name}")
        names = archive.namelist()
        clips = {n for n in names if n.endswith("/clip.json")}
        require(clips == {f"{action}/{d}/clip.json" for d in DIRECTIONS}, "Expected all eight clip directions")
        directions = {}
        for direction in DIRECTIONS:
            prefix = f"{action}/{direction}/"
            directions[direction] = verify_direction(lambda name: archive.read(prefix + name), action, direction)
    totals = {key: sum(data[key] for data in directions.values()) for key in (
        "frames", "pages", "atlas_review_exact_frames", "sheet_alpha_and_opaque_exact_frames",
        "sheet_soft_rgb_different_frames", "preview_frames_decoded",
    )}
    print(f"{path.name}: 8 clips, {totals['frames']} decoded and compared, "
          f"{totals['sheet_soft_rgb_different_frames']} sheet frames differ at soft RGB", flush=True)
    return {"id": artifact_id, "zip_bytes": path.stat().st_size, "zip_members": len(names), "sha256": expected,
            "seconds": round(perf_counter()-start, 3), "totals": totals, "directions": directions}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with ThreadPoolExecutor(max_workers=3) as pool:
        records = list(pool.map(lambda action: verify_archive(args.archives, action), ARTIFACTS))
    report = {"repository": "accomplish07zrh-eng/LYTHOMERE", "run_id": RUN, "commit": COMMIT,
              "distribution": "local-only", "artifacts": dict(zip(ARTIFACTS, records, strict=True))}
    write_json(args.output, report)


if __name__ == "__main__":
    main()
