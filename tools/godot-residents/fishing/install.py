"""Incrementally install baked fishing and farming actions into the town's resident packs.

By default, discover supported actions in the bake for all registered residents.
Use --action fishing or --action farm for a staged release, and --actor for a
single completed resident. Use --check to verify assets without writing packs.
"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from hashlib import sha256
import importlib
from io import BytesIO
import json
import math
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory, gettempdir
from time import sleep

from PIL import Image

MOTION_TOOLS = Path(__file__).resolve().parents[2] / "character-motion"
sys.path.insert(0, str(MOTION_TOOLS))
from motion_io import integer, local_file, pixel_pair, require

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sources import DIRECTIONS

REGISTER = Path(__file__).resolve().parents[3] / "collection/characters/first-residents-r3/register.json"
ACTORS = tuple(record["id"] for record in json.loads(REGISTER.read_bytes())["characters"])
FISHING_ACTIONS = ("fishing-cast", "fishing-wait", "fishing-reel")
FARM_ACTIONS = ("farm-till", "farm-sow", "farm-water", "farm-harvest")
ACTIONS = FISHING_ACTIONS + FARM_ACTIONS
RUNTIME_FORMAT = "lythomere.godot-resident-runtime"
CLIP_FORMAT = "lythomere.godot-resident-clip"
BUNDLE_FORMAT = "lythomere.godot-resident-character-bundle"
HD_PREFIX = "../resident-runtime-hd/"
MIB = 1048576


def json_bytes(document, *, pretty=False, newline=False):
    text = json.dumps(document, ensure_ascii=False, allow_nan=False,
                      indent=2 if pretty else None, separators=None if pretty else (",", ":"))
    return (text + ("\n" if newline else "")).encode("utf-8")


def document(path):
    try:
        return json.loads(path.read_bytes())
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from error


def digest(raw, length=64):
    return sha256(raw).hexdigest()[:length]


def dimensions(value, name, limit=None):
    result = pixel_pair(value, name)
    for axis in result:
        integer(axis, name, 1)
        require(limit is None or axis <= limit, f"{name} exceeds {limit} pixels")
    return result


def number(value, name):
    require(type(value) in (int, float) and math.isfinite(value), f"Invalid {name}: {value!r}")
    return value


def validate_clip(clip, key):
    require(clip["format"] == CLIP_FORMAT and clip["version"] == 1, "Expected a v1 resident clip")
    require((clip["character_id"], clip["action"], clip["direction"]) == key, "Clip identity differs from its path")
    require(type(clip["loop"]) is bool, "Expected a boolean loop flag")
    if key[1] in FISHING_ACTIONS:
        require(clip["loop"] is (key[1] == "fishing-wait"), "Only fishing-wait must loop among the fishing actions")
    require(number(clip["pixels_per_metre"], "pixels_per_metre") > 0, "Expected positive pixels_per_metre")
    cw, ch = dimensions(clip["canvas"], "canvas")
    px, py = pixel_pair(clip["pivot"], "pivot")
    require(0 <= px <= cw and 0 <= py <= ch, "Pivot is outside the canvas")
    require(clip["atlases"] and clip["frames"], "A clip needs atlas pages and frames")
    sizes = [dimensions(a["size"], "atlas size", 4096) for a in clip["atlases"]]
    starts = []
    total = 0.0
    for frame in clip["frames"]:
        page = integer(frame["page"], "frame page")
        require(page < len(sizes), "Frame points to a missing atlas")
        x, y, w, h = (integer(v, "frame rect") for v in frame["rect"])
        ox, oy = (integer(v, "frame offset") for v in frame["offset"])
        aw, ah = sizes[page]
        require(w > 0 and h > 0 and x + w <= aw and y + h <= ah, "Frame rect is outside its atlas")
        require(ox + w <= cw and oy + h <= ch, "Frame is outside its canvas")
        hold = number(frame["duration_ms"], "frame duration_ms")
        require(hold > 0, "Frame duration must be positive")
        starts.append(total)
        total += hold
    require(math.isclose(total, number(clip["duration_ms"], "duration_ms"), abs_tol=1e-6),
            "Clip duration differs from the sum of frame durations")
    for event in clip.get("events", []):
        frame = integer(event["frame"], "event frame")
        require(frame < len(starts) and isinstance(event["name"], str) and event["name"]
                and math.isclose(starts[frame], number(event["time_ms"], "event time"), abs_tol=1e-6),
                "Event differs from the frame timeline")


def lossless_webp(raw):
    # VP8L can follow extended WebP headers and metadata chunks.
    pos = 12
    while pos + 8 <= len(raw):
        kind = raw[pos:pos + 4]
        if kind in (b"VP8 ", b"VP8L"):
            return kind == b"VP8L"
        size = int.from_bytes(raw[pos + 4:pos + 8], "little")
        pos += 8 + size + (size & 1)
    return False


def verify_page(raw, page, path, *, master=False):
    hash_value = page["sha256"]
    require(len(raw) == page["bytes"] and digest(raw, 64 if master else 16) == hash_value,
            f"Atlas bytes or hash differ at {path}")
    with Image.open(BytesIO(raw)) as image:
        require(image.format == "WEBP" and image.n_frames == 1 and list(image.size) == page["size"],
                f"Expected a static WebP of size {page['size']} at {path}")
        if master:
            require(image.mode == "RGBA" and lossless_webp(raw), f"Expected lossless RGBA WebP at {path}")
        else:
            require(not any(axis % 4 for axis in image.size), f"Web atlas dimensions must align to 4 at {path}")
        image.load()


def load_packs(master, web):
    indexes = [document(root / "index.json") for root in (master, web)]
    for index in indexes:
        require(index["format"] == RUNTIME_FORMAT and index["version"] == 1, "Expected a v1 resident pack")
    master_index, web_index = indexes
    require(web_index.get("rev") == 4 and web_index.get("content_addressed") is True,
            "Expected the existing Rev-4 content-addressed Web pack")
    require(master_index["characters"].keys() == web_index["characters"].keys(), "The pack rosters differ")
    require(all((root / "bindings.json").is_file() and (root / ".gdignore").is_file() for root in (master, web)),
            "Both town packs need their existing bindings.json and .gdignore for export")
    bundles = {}
    for cid, entry in web_index["characters"].items():
        path = local_file(web, entry["bundle"])
        raw = path.read_bytes()
        bundle = json.loads(raw)
        require((bundle["format"], bundle["version"], bundle["character_id"]) == (BUNDLE_FORMAT, 2, cid),
                f"Invalid Web bundle at {path}")
        require(digest(raw, 12) == entry["bundle_sha256"] and len(raw) == entry["bundle_bytes"]
                and entry["bundle"] == f"clips/{cid}.{entry['bundle_sha256']}.json", f"Bundle hash differs at {path}")
        require(entry["clips"] == bundle_paths(bundle, entry["bundle"]), f"Bundle and index disagree at {path}")
        bundles[cid] = bundle
    return master_index, web_index, bundles


def bundle_paths(bundle, path):
    return {action: dict.fromkeys(directions, path) for action, directions in bundle["clips"].items()}


def stage_clip(source, master, stage, canonical, current, key, assets):
    raw = source.read_bytes()
    clip = json.loads(raw)
    validate_clip(clip, key)
    relative = canonical
    if current and document(local_file(master, current)) == clip:
        relative = current
    elif (master / canonical).is_file() and document(master / canonical) != clip:
        # Keep both versions reachable while desktop manifests and Web indexes are being swapped.
        relative = (Path(canonical).parent / digest(json_bytes(clip), 16) / "clip.json").as_posix()

    staged = stage / relative
    staged.parent.mkdir(parents=True, exist_ok=True)
    staged.write_bytes(raw)
    for atlas in clip["atlases"]:
        name = atlas["file"]
        require(isinstance(name, str) and re.fullmatch(r"atlas-[A-Za-z0-9_-]+\.webp", name),
                f"Invalid atlas filename: {name!r}")
        source_page = local_file(source.parent, name)
        payload = source_page.read_bytes()
        verify_page(payload, atlas, source_page, master=True)
        staged_page = staged.parent / name
        if staged_page.exists():
            raise ValueError(f"Atlas is listed more than once: {name}")
        staged_page.write_bytes(payload)
        assets[local_file(master, str(Path(relative).parent / name))] = staged_page
    assets[local_file(master, relative)] = staged
    return relative, clip


def matches_master(compiled, source, relative, target_ppm):
    ppm = float(source["pixels_per_metre"])
    scale = min(1.0, target_ppm / ppm)
    if any(compiled.get(field) != source.get(field) for field in (
        "character_id", "action", "direction", "loop", "duration_ms", "events",
        "projection_degrees", "yaw_degrees", "stride_metres", "speed_metres_per_second", "in_place",
    )):
        return False
    if (compiled["pixels_per_metre"] != round(ppm * scale, 3)
            or compiled["canvas"] != [max(4, round(axis * scale)) for axis in source["canvas"]]
            or compiled["pivot"] != [round(axis * scale, 3) for axis in source["pivot"]]
            or [f["duration_ms"] for f in compiled["frames"]] != [f["duration_ms"] for f in source["frames"]]):
        return False
    if scale == 1.0:
        return "hd_meta" not in compiled
    parent = Path(relative).parent
    return compiled.get("hd_meta") == {
        "canvas": source["canvas"], "pivot": source["pivot"], "pixels_per_metre": ppm,
        "atlases": [dict(page, file=HD_PREFIX + (parent / page["file"]).as_posix(), sha256=page["sha256"][:16])
                    for page in source["atlases"]],
        "frames": [{k: f[k] for k in ("page", "rect", "offset", "duration_ms")} for f in source["frames"]],
    }


def pages_for_low_clip(clip):
    for page in clip["atlases"]:
        hash_value = page["sha256"]
        require(re.fullmatch(r"[0-9a-f]{16}", hash_value) and page["file"] == f"pages/{hash_value}.webp",
                f"Invalid content-addressed page path: {page['file']}")
        yield page


def compile_updates(godot, stage, web, web_index, bundles, changes, assets, workers):
    if not changes:
        return
    sys.path.insert(0, str(godot / "tools"))
    compiler = importlib.import_module("compile_resident_web_pack")
    compiler.cv2.setNumThreads(1)
    settings = (web_index["target_ppm"], web_index["quality"], web_index["alpha_quality"],
                False, web_index.get("lossless", False))
    tasks = [(cid, str(stage), {"clips": paths}, *settings) for cid, paths in changes.items()]
    with ProcessPoolExecutor(max_workers=min(workers, len(tasks)),
                             initializer=compiler.cv2.setNumThreads, initargs=(1,)) as pool:
        for result in pool.map(compiler.compile_character, tasks):
            cid = result["cid"]
            for action, directions in result["compiled_clips"].items():
                for direction, clip in directions.items():
                    validate_clip(clip, (cid, action, direction))
                    relative = changes[cid][action][direction]
                    require(matches_master(clip, document(stage / relative), relative, settings[0]),
                            f"Compiled clip differs from its master metadata: {relative}")
                    for page in pages_for_low_clip(clip):
                        data = result["pages_out"][page["sha256"]]
                        verify_page(data, page, page["file"])
                        assets[local_file(web, page["file"])] = data
                bundles[cid]["clips"].setdefault(action, {}).update(directions)
            raw = json_bytes(bundles[cid])
            hash_value = digest(raw, 12)
            relative = f"clips/{cid}.{hash_value}.json"
            assets[local_file(web, relative)] = raw
            web_index["characters"][cid].update(bundle=relative, bundle_bytes=len(raw), bundle_sha256=hash_value,
                                                 clips=bundle_paths(bundles[cid], relative))


def clip_stats(clips):
    pages = [page for clip in clips for page in clip["atlases"]]
    return len(pages), sum(p["bytes"] for p in pages), sum(4 * math.prod(p["size"]) for p in pages)


def read_master_clips(master, stage, index):
    result = {}
    for cid, entry in index["characters"].items():
        result[cid] = actions = {}
        for action, directions in entry["clips"].items():
            actions[action] = clips = {}
            for direction, relative in directions.items():
                path = local_file(master, relative)
                staged = stage / relative
                clips[direction] = document(staged if staged.is_file() else path)
    return result


def refresh_reports(master_index, master_docs, web_index, bundles, assembly, report):
    raw_total = Counter()
    pages = {}
    per_character = report.setdefault("per_character", {})
    for cid, bundle in bundles.items():
        source, low = master_docs[cid], bundle["clips"]
        require(source.keys() == low.keys() and all(source[a].keys() == low[a].keys() for a in source),
                f"Master and Web clips differ for {cid}")
        master_clips = [clip for dirs in source.values() for clip in dirs.values()]
        low_clips = [clip for dirs in low.values() for clip in dirs.values()]
        raw_pages, raw_bytes, raw_vram = clip_stats(master_clips)
        _, web_bytes, web_vram = clip_stats(low_clips)
        character_pages = set()
        for clip in low_clips:
            for page in pages_for_low_clip(clip):
                hash_value = page["sha256"]
                require(pages.setdefault(hash_value, page) == page, f"Conflicting Web atlas metadata: {hash_value}")
                character_pages.add(hash_value)
        frames = sum(len(c["frames"]) for c in master_clips)
        require(frames == sum(len(c["frames"]) for c in low_clips), f"Master and Web frame counts differ for {cid}")
        per_character.setdefault(cid, {}).update(
            clips=len(master_clips), frames=frames, raw_bytes=raw_bytes, web_bytes=web_bytes,
            raw_vram_bytes=raw_vram, web_vram_bytes=web_vram, unique_pages=len(character_pages),
            bundle_bytes=web_index["characters"][cid]["bundle_bytes"], ratio=round(raw_bytes / max(1, web_bytes), 2),
            vram_ratio=round(raw_vram / max(1, web_vram), 2),
        )
        raw_total.update(clips=len(master_clips), frames=frames, pages=raw_pages, raw_bytes=raw_bytes,
                         raw_vram=raw_vram, web_vram=web_vram)
    assembly.update(clips=raw_total["clips"], atlas_pages=raw_total["pages"], frames=raw_total["frames"])
    web_index["pack_hash"] = digest(json.dumps(sorted(pages)).encode("utf-8"), 16)
    index_size = len(json_bytes(web_index))
    json_size = index_size + sum(entry["bundle_bytes"] for entry in web_index["characters"].values())
    webp_size = sum(page["bytes"] for page in pages.values())
    # Keep the town compiler's first-entry estimate based on its current starter actions and bundle sizes.
    starters = {"whale-maid": ("idle", "walk"), "doubao": ("idle",), "claude": ("idle",), "gemini": ("idle",)}
    essential_pages = set()
    essential = index_size
    for cid, actions in starters.items():
        if cid not in bundles:
            continue
        essential += web_index["characters"][cid]["bundle_bytes"]
        directions = ("front", "front-left", "front-right", "back") if cid == "whale-maid" else ("front", "front-left")
        for action in actions:
            clips = bundles[cid]["clips"].get(action, {})
            essential_pages.update(p["sha256"] for d in directions if d in clips for p in clips[d]["atlases"])
    essential += sum(pages[hash_value]["bytes"] for hash_value in essential_pages)
    report.update(characters=len(master_index["characters"]), total_clips=raw_total["clips"],
                  total_frames=raw_total["frames"], unique_pages=len(pages), raw_webp_bytes=raw_total["raw_bytes"],
                  web_webp_bytes=webp_size, web_json_bytes=json_size, web_total_bytes=webp_size + json_size,
                  compression_ratio=round(raw_total["raw_bytes"] / max(1, webp_size + json_size), 2),
                  raw_vram_mib=round(raw_total["raw_vram"] / MIB, 2), web_vram_mib=round(raw_total["web_vram"] / MIB, 2),
                  vram_reduction_ratio=round(raw_total["raw_vram"] / max(1, raw_total["web_vram"]), 2),
                  first_entry_essential_bytes=essential, first_entry_essential_mb=round(essential / MIB, 3))


def verify_active_pages(master, web, master_index, master_docs, bundles):
    checked = set()
    for cid, actions in master_docs.items():
        bundle = bundles[cid]["clips"]
        for action, directions in actions.items():
            for direction, clip in directions.items():
                relative = master_index["characters"][cid]["clips"][action][direction]
                folder = local_file(master, relative).parent
                low = bundle[action][direction]
                for page in clip["atlases"]:
                    path = local_file(folder, page["file"])
                    if (path, page["sha256"]) not in checked:
                        verify_page(path.read_bytes(), page, path, master=True)
                        checked.add((path, page["sha256"]))
                hd = low.get("hd_meta")
                if hd:
                    expected = [dict(p, file=HD_PREFIX + (Path(relative).parent / p["file"]).as_posix(),
                                     sha256=p["sha256"][:16]) for p in clip["atlases"]]
                    require(hd["atlases"] == expected, f"HD links differ from the master: {relative}")
                for page in pages_for_low_clip(low):
                    path = local_file(web, page["file"])
                    if (path, page["sha256"]) not in checked:
                        verify_page(path.read_bytes(), page, path)
                        checked.add((path, page["sha256"]))
    return len(checked)


def payload_bytes(payload):
    return payload.read_bytes() if isinstance(payload, Path) else payload


def atomic_write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = NamedTemporaryFile(dir=path.parent, prefix=".fishing-", suffix=".tmp", delete=False)
    pending = Path(temp.name)
    try:
        with temp:
            temp.write(raw)
        for attempt in range(5):
            try:
                pending.replace(path)
                break
            except PermissionError:
                if attempt == 4:
                    raise
                sleep(0.1 * (attempt + 1))
    finally:
        pending.unlink(missing_ok=True)


def publish(assets, metadata):
    for path, source in assets.items():
        raw = payload_bytes(source)
        if path.exists():
            # The master JSON may have different whitespace, while its binary pages and its Web bundle use exact bytes.
            existing = path.read_bytes()
            require(existing == raw or (path.name == "clip.json" and json.loads(existing) == json.loads(raw)),
                    f"Refusing to replace a different immutable asset: {path}")
        else:
            atomic_write(path, raw)
    replaced = []
    try:
        for path, before, after in metadata:
            require(path.read_bytes() == before, f"Pack was edited during installation: {path}")
            if before != after:
                atomic_write(path, after)
                replaced.append((path, before))
    except (OSError, ValueError, KeyboardInterrupt):
        for path, raw in reversed(replaced):
            atomic_write(path, raw)
        raise


@contextmanager
def pack_lock(godot):
    name = digest(os.path.normcase(str(godot)).encode("utf-8"), 24)
    with (Path(gettempdir()) / f"lythomere-fishing-{name}.lock").open("a+b") as lock:
        try:
            if os.name == "nt":
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise ValueError(f"Another resident action installer is using {godot}") from error
        yield


def choose_actions(source, actors, selection):
    if selection:
        return tuple(action for action in ACTIONS if action in selection or action.split("-", 1)[0] in selection)
    return tuple(action for action in ACTIONS if any((source / "clips" / actor / action).is_dir() for actor in actors))


def install(source, godot, actors, workers, check, selection=None):
    actions = choose_actions(source, actors, selection)
    require(actions, f"No supported fishing or farming actions in {source}")
    install_selected(source, godot, ((cid, action, direction) for cid in actors
                     for action in actions for direction in DIRECTIONS), workers, check)


def clip_key(text):
    parts = tuple(text.split("/"))
    if len(parts) != 3 or parts[0] not in ACTORS or parts[1] not in ACTIONS or parts[2] not in DIRECTIONS:
        raise ValueError(f"Expected a registered actor/action/direction: {text!r}")
    return parts


def install_selected(source, godot, keys, workers, check):
    master, web = godot / "resident-runtime", godot / "resident-runtime-web"
    require(not source.is_relative_to(master) and not source.is_relative_to(web),
            "Choose a bake directory outside both destination packs")
    expected = {clip_key("/".join(key)): f"clips/{'/'.join(key)}/clip.json" for key in keys}
    require(expected, "Select at least one clip")
    missing = [relative for relative in expected.values() if not (source / relative).is_file()]
    require(not missing, f"Bake is missing {len(missing)} required clips: " + ", ".join(missing[:8]))
    with pack_lock(godot), TemporaryDirectory(prefix="lythomere-fishing-") as temp:
        stage = Path(temp)
        metadata_paths = (master / "assembly.json", web / "compression_report.json", master / "index.json", web / "index.json")
        before = [p.read_bytes() for p in metadata_paths]
        assembly, report = (json.loads(raw) for raw in before[:2])
        master_index, web_index, bundles = load_packs(master, web)
        target_ppm = number(web_index["target_ppm"], "Web target_ppm")
        require(target_ppm > 0, "Expected a positive Web target_ppm")
        changes, assets = {}, {}
        for key, canonical in expected.items():
            cid, action, direction = key
            require(cid in bundles, f"Actor is missing from the town packs: {cid}")
            entry = master_index["characters"][cid]["clips"].setdefault(action, {})
            previous = entry.get(direction)
            baked = local_file(source, canonical)
            try:
                relative, clip = stage_clip(baked, master, stage, canonical, previous, key, assets)
            except (OSError, ValueError, KeyError, TypeError) as error:
                raise ValueError(f"{baked}: {error}") from error
            require(clip["pixels_per_metre"] > target_ppm, f"Expected a master above {target_ppm} ppm: {baked}")
            entry[direction] = relative
            active = bundles[cid]["clips"].get(action, {}).get(direction)
            if (previous != relative or not active or not matches_master(active, clip, relative, target_ppm)
                    or any(not local_file(web, p["file"]).is_file() for p in pages_for_low_clip(active))):
                changes.setdefault(cid, {}).setdefault(action, {})[direction] = relative
        count = sum(len(d) for actions in changes.values() for d in actions.values())
        if check:
            require(count == 0, f"{count} selected clips are missing or differ from the current bake")
            for path in assets:
                require(path.is_file(), f"Missing installed master asset: {path}")
        else:
            compile_updates(godot, stage, web, web_index, bundles, changes, assets, workers)
            if changes:
                report.setdefault("fidelity_scope", "Per-character PSNR and alpha MAE are from the previous full compile")
        master_docs = read_master_clips(master, stage, master_index)
        refresh_reports(master_index, master_docs, web_index, bundles, assembly, report)
        if check:
            require([assembly, report, master_index, web_index] == [json.loads(raw) for raw in before],
                    "Active pack statistics or indexes differ from their manifests")
            pages = verify_active_pages(master, web, master_index, master_docs, bundles)
            print(f"Verified {len(expected)} selected clips and {pages} active desktop/Web pages")
        else:
            after = (json_bytes(assembly, pretty=True, newline=True), json_bytes(report, pretty=True),
                     json_bytes(master_index, pretty=True, newline=True), json_bytes(web_index))
            publish(assets, zip(metadata_paths, before, after, strict=True))
            print(f"Installed {count}/{len(expected)} selected clips, total {assembly['clips']} clips / {assembly['frames']} frames")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--src", type=Path, required=True, help="Bake runtime directory containing clips/")
    parser.add_argument("--godot", type=Path, required=True, help="Town checkout's godot directory")
    parser.add_argument("--actor", choices=ACTORS, action="append", help="Select this actor, repeatable (default all registered actors)")
    parser.add_argument("--action", choices=("fishing", "farm", *ACTIONS), action="append",
                        help="Select an action or a group, repeatable (default discover from bake)")
    parser.add_argument("--clip", action="append", metavar="ACTOR/ACTION/DIRECTION",
                        help="Install just this direction, repeatable")
    parser.add_argument("--workers", type=int, default=4, help="Maximum concurrent character compiles (default 4)")
    parser.add_argument("--check", action="store_true", help="Verify the installed layer and active pack assets")
    args = parser.parse_args()
    try:
        require(args.workers > 0, "--workers must be positive")
        if args.clip:
            require(not (args.actor or args.action), "Use --clip separately from --actor and --action")
            install_selected(args.src.resolve(), args.godot.resolve(), map(clip_key, args.clip), args.workers, args.check)
        else:
            install(args.src.resolve(), args.godot.resolve(), tuple(dict.fromkeys(args.actor or ACTORS)),
                    args.workers, args.check, args.action)
    except (OSError, ValueError, KeyError, TypeError, ImportError) as error:
        parser.exit(1, f"Resident action install failed: {error}\n")


if __name__ == "__main__":
    main()
