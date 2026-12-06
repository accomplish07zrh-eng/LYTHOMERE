"""Export LYTHOMERE's registered residents to independently loadable Godot WebP clips."""

import argparse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
import os
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from zipfile import BadZipFile

# Share the catalogue's clip conventions and nearest-color sampling.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "character-motion"))

import cv2

from clips import export_clip
from gestures import bake_gesture, gesture_inputs
from motion_io import read_json, require, write_json
from sources import DIRECTIONS, delivery_inputs, release_inputs


INDEX_SCHEMA = "lythomere.godot-resident-runtime"


def export(args):
    start = perf_counter()
    output = args.output.resolve()
    require(not output.exists(), f"Use a new output directory: {output}")
    if args.catalogue_whale:
        whale = Path(__file__).resolve().parents[2] / "collection" / "characters" / "whale-maid"
        index = Path(__file__).resolve().with_name("whale-catalogue.json")
        jobs, provenance, source = delivery_inputs(args.catalogue_whale, args.character, index, args.check_sequences)
        asset = read_json(whale / "asset.json")
        provenance["whale-maid"].update(name=asset["title"], source_rights=asset["rights"],
                                        source_asset="collection/characters/whale-maid/asset.json")
        source["kind"] = "catalogue-whale-sequences"
    elif args.release:
        require(args.release.is_dir(), "Release must be the unpacked packages directory")
        jobs, provenance, source = release_inputs(args.release, args.delivery, args.character, args.check_sequences)
    else:
        jobs, provenance, source = delivery_inputs(args.delivery, args.character, loose_sequences=args.check_sequences)
    gestures = []
    if args.whale_gestures and "whale-maid" in provenance:
        gestures, files = gesture_inputs(jobs, include_wave=bool(args.catalogue_whale))
        provenance["whale-maid"]["gesture_source_sha256"] = files
    cv2.setNumThreads(1)
    index = {"format": INDEX_SCHEMA, "version": 1, "distribution": "local-only",
             "direction_order": DIRECTIONS, "characters": {}}
    for character, record in provenance.items():
        entry = {"name": record["name"], "clips": {}}
        if character == "wenxin-wheelchair":
            entry["variant_of"] = "wenxin"
        if character == "wenxin" and "wenxin-wheelchair" in provenance:
            entry["variants"] = {"wheelchair": "wenxin-wheelchair"}
        index["characters"][character] = entry
        record["clips"] = {}
    results = {}
    output.parent.mkdir(parents=True, exist_ok=True)
    # Publish the complete directory in one rename, leaving no playable partial index.
    with TemporaryDirectory(prefix=".resident-export-", dir=output.parent) as temp:
        stage = Path(temp) / "ready"
        stage.mkdir()
        processing = perf_counter()
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = {pool.submit(export_clip, job, stage, args.divisor, args.max_page,
                                   args.check_sequences): job for job in jobs}
            collect(futures, results, provenance, processing, "release")
        if gestures:
            gesture_start = perf_counter()
            with ProcessPoolExecutor(max_workers=args.workers) as pool:
                futures = {pool.submit(bake_gesture, job, stage, args.divisor, args.max_page): job for job in gestures}
                collect(futures, results, provenance, gesture_start, "gesture")
        require(bool(results), "No clips were found")
        for job in [*jobs, *gestures]:
            path = f"clips/{job.label}/clip.json"
            index["characters"][job.character]["clips"].setdefault(job.action, {})[job.direction] = path
        ordered = dict(sorted(results.items()))
        totals = {key: sum(record[key] for record in ordered.values()) for key in (
            "frames", "unique_tiles", "source_png_frames_compared", "source_atlas_bytes", "pages", "webp_bytes",
        )}
        verification = {"settings": {"scale_divisor": args.divisor, "max_page_px": args.max_page, "workers": args.workers},
                        "totals": {"characters": sum("variant_of" not in r for r in index["characters"].values()),
                                   "variants": sum("variant_of" in r for r in index["characters"].values()),
                                   "clips": len(ordered), "catalogue_gestures": len(gestures), **totals},
                        "bytes_per_clip": {"median": round(median(r["webp_bytes"] for r in ordered.values())),
                                           "max": max(r["webp_bytes"] for r in ordered.values()),
                                           "largest_page": max(r["largest_page_bytes"] for r in ordered.values()),
                                           "max_decoded_rgba": max(r["decoded_rgba_bytes"] for r in ordered.values())},
                        "seconds": {"preflight": round(processing-start, 3), "clips": round(perf_counter()-processing, 3),
                                    "total": round(perf_counter()-start, 3)}, "clips": ordered}
        write_json(stage / "provenance.json", {"distribution": "local-only", "source": source,
                                               "characters": provenance})
        write_json(stage / "verification.json", verification)
        write_json(stage / "index.json", index)
        require(not output.exists(), f"Output directory appeared during export: {output}")
        stage.rename(output)
    print(f"{len(ordered)} clips, {totals['frames']} frames, {totals['webp_bytes'] / 1024**2:.2f} MiB WebP -> {output}")
    return verification


def collect(futures, results, provenance, start, kind):
    try:
        for count, future in enumerate(as_completed(futures), 1):
            job = futures[future]
            try:
                results[job.label], record = future.result()
            except Exception as error:
                raise ValueError(f"{job.label}: {error}") from error
            provenance[job.character]["clips"][f"{job.action}/{job.direction}"] = record
            interval = 8 if kind == "gesture" else 24
            if count == 1 or count % interval == 0 or count == len(futures):
                print(f"{count}/{len(futures)} {kind} clips verified in {perf_counter()-start:.1f}s", flush=True)
    finally:
        for future in futures:
            future.cancel()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, help="unpacked release packages directory, including game/sources.json")
    parser.add_argument("--delivery", type=Path, help="unpacked delivery directory, also used for byte comparison with --release")
    parser.add_argument("--catalogue-whale", type=Path, help="output from the catalogue whale-maid export-sequences.py")
    parser.add_argument("--output", type=Path, required=True, help="new local output directory")
    parser.add_argument("--character", action="append", default=[], help="export only this ID, repeat to select several")
    parser.add_argument("--check-sequences", action="store_true", help="compare source atlas frames with their registered PNG sequences")
    parser.add_argument("--whale-gestures", action="store_true",
                        help="bake the other authored whale-maid gesture curves for local testing")
    parser.add_argument("--divisor", type=int, default=2, choices=(1, 2, 4), help="1 = source size, 2 = half, 4 = quarter")
    parser.add_argument("--max-page", type=int, default=1024, choices=(512, 1024, 2048), help="maximum atlas width and height")
    parser.add_argument("--workers", type=int, default=min(6, os.cpu_count() or 1), help="number of clips to process concurrently")
    args = parser.parse_args(argv)
    if not (args.release or args.delivery or args.catalogue_whale) or args.workers < 1:
        parser.error("Supply --release, --delivery, or --catalogue-whale and a positive worker count")
    if args.catalogue_whale and (args.release or args.delivery):
        parser.error("--catalogue-whale uses the catalogue export instead of --release or --delivery")
    try:
        export(args)
    except (OSError, ValueError, KeyError, BadZipFile) as error:
        parser.exit(1, f"Export failed: {error}\n")


if __name__ == "__main__":
    main()
