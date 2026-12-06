"""Assemble a portable local Godot pack from selected clips and reviewed supplements."""

import argparse
from copy import deepcopy
import hashlib
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from time import sleep

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "character-motion"))
from motion_io import local_file, read_json, require, write_json


def select_clips(roots, base_actions, ambient):
    characters, clips, input_hashes = {}, {}, []
    for number, root in enumerate(roots):
        source = root / "index.json"
        index = read_json(source)
        require(index.get("format") == "lythomere.godot-resident-runtime" and index.get("version") == 1,
                f"Expected a v1 resident pack in {root}")
        input_hashes.append(hashlib.sha256(source.read_bytes()).hexdigest())
        for resident, entry in index["characters"].items():
            for action, directions in entry["clips"].items():
                if number == 0 and base_actions and action not in base_actions:
                    continue
                for direction, path in directions.items():
                    key = (resident, action, direction)
                    require(key not in clips, f"Two selected clips have the same identity: {key}")
                    clips[key] = local_file(root, path)
                    if resident not in characters:
                        characters[resident] = deepcopy(entry)
                        characters[resident]["clips"] = {}
                        characters[resident].pop("ambient_actions", None)
                    record = characters[resident]
                    record["clips"].setdefault(action, {})[direction] = path
                    if (action in entry.get("ambient_actions", []) or (resident, action) in ambient):
                        allowed = record.setdefault("ambient_actions", [])
                        if action not in allowed:
                            allowed.append(action)
    require(bool(clips), "No selected clips")
    require(all(a in characters.get(r, {}).get("clips", {}) for r, a in ambient),
            "An ambient action does not occur in the selection")
    index = read_json(roots[0] / "index.json")
    index.update(distribution="local-only", characters=characters)
    return index, clips, input_hashes


def assemble(roots, output, base_actions=(), ambient=(), demo_roster=False):
    require(not output.exists(), f"Choose a new output folder: {output}")
    index, clips, sources = select_clips(roots, base_actions, ambient)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".resident-assembly-", dir=output.parent) as temp:
        stage = Path(temp) / "resident-runtime"
        stage.mkdir()
        frames = pages = 0
        for key, source in clips.items():
            resident, action, direction = key
            entry = index["characters"][resident]
            target = local_file(stage, entry["clips"][action][direction])
            manifest = read_json(source)
            require((manifest["character_id"], manifest["action"], manifest["direction"]) == key,
                    f"Clip identity differs at {source}")
            if action in entry.get("ambient_actions", []):
                require(manifest.get("loop") is False, f"Ambient action must be a one-shot: {key}")
            require(not target.exists(), f"Two manifests use the same destination: {target}")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            for atlas in manifest["atlases"]:
                dest = local_file(target.parent, atlas["file"])
                payload = local_file(source.parent, atlas["file"]).read_bytes()
                require(len(payload) == atlas["bytes"] and hashlib.sha256(payload).hexdigest() == atlas["sha256"],
                        f"Invalid atlas in {source}: {atlas['file']}")
                if dest.exists():
                    require(dest.read_bytes() == payload, f"Different atlas at the same path: {dest}")
                else:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(payload)
                    pages += 1
            frames += len(manifest["frames"])
        if demo_roster:
            write_json(stage / "bindings.json", {"useLocalCast": True})
        summary = {"source_index_sha256": sources, "clips": len(clips), "atlas_pages": pages, "frames": frames}
        write_json(stage / "assembly.json", summary)
        write_json(stage / "index.json", index)
        # Windows thumbnail and antivirus readers can briefly share a page without delete access.
        for attempt in range(8):
            try:
                stage.rename(output)
                break
            except PermissionError:
                if output.exists() or attempt == 7:
                    raise
                sleep(min(0.25 * 2**attempt, 2.0))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", type=Path, nargs="+", help="base runtime pack, followed by reviewed supplements")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--base-action", action="append", default=[], help="action to take from the base pack (repeatable)")
    parser.add_argument("--ambient", nargs=2, action="append", metavar=("RESIDENT", "ACTION"), default=[])
    parser.add_argument("--demo-roster", action="store_true", help="assign unbound members from the installed cast")
    args = parser.parse_args()
    print(assemble(args.roots, args.output, args.base_action, {tuple(item) for item in args.ambient}, args.demo_roster))
