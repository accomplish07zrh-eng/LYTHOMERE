"""Read-only verification of the source, crown and final trees. No scene or engine needed."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import argparse
import csv
import json
import math

_SPEC = spec_from_file_location("arbor", Path(__file__).with_name("arbor.py"))
arbor = module_from_spec(_SPEC)
_SPEC.loader.exec_module(arbor)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def structure(raw):
    """Compare everything except the three rewritten channels, their bounds and leaf transforms."""
    doc, body = arbor.unpack(raw)
    bark = doc["nodes"][1]
    (prim,) = doc["meshes"][bark["mesh"]]["primitives"]
    channels = []
    bounds = []
    for name, kind in (("POSITION", "VEC3"), ("NORMAL", "VEC3"), ("TANGENT", "VEC4")):
        field, layout, buf = arbor.channel(doc, body, prim["attributes"][name], kind)
        values = list(layout.iter_unpack(buf))
        channels.append(values)
        low, high = field.pop("min", None), field.pop("max", None)
        axes = list(zip(*values))
        bounds.append(low == list(map(min, axes)) and high == list(map(max, axes)))
        buf[:] = bytes(len(buf))
    _, layout, buf = arbor.channel(doc, body, prim["indices"], "SCALAR")
    ix = [index for (index,) in layout.iter_unpack(buf)]
    leaf = [node.pop("matrix") for node in doc["nodes"][2:] if node["name"] not in ("iron", "ground")]
    return (doc, body), channels, ix, leaf, all(bounds)


def compare_geometry(name, old, new, part, totals):
    base, (before, normals, tangents), ix, leaves, _ = structure(old)
    edited, (after, nn, tt), _, new_leaves, valid = structure(new)
    require(base == edited, name + ": data outside editable fields changed")
    require(valid, name + ": incorrect float32 extrema")
    require(all(a[3] == b[3] for a, b in zip(tangents, tt)), name + ": tangent sign")
    rings, trunk = arbor.stem_rings(before, ix)
    changed = {i for i, (a, b) in enumerate(zip(before, after)) if a != b}
    frame = {i for i, (n, t, a, b) in enumerate(zip(normals, tangents, nn, tt)) if n != a or t != b}
    if part == "roots":
        require(changed == set(rings[0]) and frame <= set(rings[0] + rings[1]), name + ": root span")
        require(
            all(after[i][1] < before[i][1] and after[i][::2] == before[i][::2] for i in changed),
            name + ": a root did not move straight down",
        )
        require(leaves == new_leaves, name + ": crown moved in root overlay")
    elif part == "crown":
        require(not changed.intersection(rings[0] + rings[1]), name + ": planted rings moved")
    groups = {
        "root": changed.intersection(rings[0]),
        "stem_above_root": (changed & trunk) - set(rings[0]),
        "other_wood": changed - trunk,
        "frames": frame,
        "leaf_matrices": [1 for a, b in zip(leaves, new_leaves) if a != b],
    }
    totals["files"] += 1
    for key, values in groups.items():
        totals[key] += len(values)
        totals[key + "_files"] += int(bool(values))


def verify_models(load):
    """load(state, filename) -> bytes. Read only one tree family member at a time."""
    book = arbor.recipes()
    tables = {s: arbor.tree_table(book, s) for s in arbor.STATES}
    sizes = Counter()
    jobs = {step: arbor.select(book, step) for step in ("crown", "roots", "final")}
    outputs = {step: {} for step in jobs}
    geometry = {step: Counter() for step in jobs}
    for name in sorted(tables["source"]):
        data = {}
        for state in arbor.STATES:
            raw = load(state, name)
            require(arbor.digest(raw) == tables[state][name], name + ": wrong " + state)
            data[state] = raw
            sizes[state] += len(raw)
        if name in book["unchanged"]:
            require(data["source"] == data["crown"] == data["final"], name + ": reference changed")
        for step, jobs_for_step in jobs.items():
            if name not in jobs_for_step:
                continue
            expected = data["crown" if step == "crown" else "final"]
            result = arbor.rebuild(data["source"], jobs_for_step[name], step)
            require(result == expected, name + ": byte mismatch for " + step)
            outputs[step][name] = arbor.digest(result)
            compare_geometry(
                name, data["crown" if step == "roots" else "source"], expected, step, geometry[step]
            )
    return {
        "snapshots": {
            s: {"files": len(t), "bytes": sizes[s], "sha256": arbor.summary(t)}
            for s, t in tables.items()
        },
        "rebuilt": {s: {"files": len(v), "sha256": arbor.summary(v)} for s, v in outputs.items()},
        "geometry": geometry,
        "unchanged": len(book["unchanged"]),
    }


def survey(path, registered):
    """Summarize recorded signed ground gaps by LOD. Do not store scene coordinates."""
    counts = [0] * 4
    peaks = {name: [-math.inf] * 4 for name in registered}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            name = row["tree"].removeprefix("trees/") + ".glb"
            lod, hit, gap = int(row["lod"]), float(row["hit"]), float(row["gap"])
            require(
                name in peaks
                and 0 <= lod < 4
                and math.isfinite(gap)
                and math.isfinite(hit)
                and hit > -99,
                "unknown tree, bad LOD or missed ground sample",
            )
            peaks[name][lod] = max(peaks[name][lod], gap)
            counts[lod] += 1
    require(all(all(map(math.isfinite, x)) for x in peaks.values()), "missing tree or LOD")
    columns = list(zip(*peaks.values()))
    info = {
        "samples": counts,
        "trees_with_gap": [sum(x > 0 for x in col) for col in columns],
        "max_gap_m": [max(col) for col in columns],
        "sha256": arbor.file_hash(path),
    }
    return info, {name: max(levels) for name, levels in peaks.items()}


def derive_drops(peaks):
    return {
        name: math.ceil((gap + 0.036) * 1000) / 1000 for name, gap in peaks.items() if gap >= -0.012
    }


def verify_surveys(before, after):
    book = arbor.recipes()
    names = arbor.tree_table(book, "final")
    start, gaps = survey(before, names)
    end, final_gaps = survey(after, names)
    expected = {k: v["root_drop"] for k, v in arbor.select(book, "roots").items()}
    require(derive_drops(gaps) == expected, "measured drops differ from recipe")
    require(max(final_gaps.values()) <= 0, "positive final ground gap")
    return {"before": start, "after": end, "matching_drops": len(expected)}


def verify_import(path):
    """Check both directions of an existing local import survey, without importing a model."""
    remaining = set(arbor.tree_table(arbor.recipes(), "final"))
    maxima = {"max_import_to_authored": 0.0, "max_authored_to_import": 0.0}
    vertices = files = 0
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            key = row["tree"].removeprefix("trees/") + ".glb"
            require(key in remaining, "unknown or duplicate tree")
            remaining.remove(key)
            count = int(row["authored"])
            require(count > 0 and count == int(row["imported"]), "import vertex count mismatch")
            for field in maxima:
                value = float(row[field])
                require(math.isfinite(value) and value >= 0, "invalid import distance")
                maxima[field] = max(maxima[field], value)
            files += 1
            vertices += count
    require(not remaining, "missing import rows")
    return {
        "sha256": arbor.file_hash(path),
        "files": files,
        "vertices_each": vertices,
        "max_error_m": maxima,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    cmds = ap.add_subparsers(dest="mode", required=True)
    model = cmds.add_parser("models", help="three complete GLB folders in chronological order")
    for s in arbor.STATES:
        model.add_argument(s, type=Path)
    gaps = cmds.add_parser("ground", help="two local ground survey CSVs")
    gaps.add_argument("before", type=Path)
    gaps.add_argument("after", type=Path)
    imports = cmds.add_parser("imports", help="local import-check CSV for one registered stage")
    imports.add_argument("stage", choices=("crown", "final"))
    imports.add_argument("csv", type=Path)
    args = ap.parse_args()
    try:
        report = arbor.evidence()
        if args.mode == "models":
            expected = set(arbor.tree_table(arbor.recipes(), "source"))
            for state in arbor.STATES:
                require(
                    {p.name for p in getattr(args, state).glob("*.glb")} == expected,
                    "tree set mismatch",
                )
            result = verify_models(lambda state, name: (getattr(args, state) / name).read_bytes())
            expected = report["models"]
        elif args.mode == "ground":
            result = verify_surveys(args.before, args.after)
            expected = report["recorded_ground"]
        else:
            result = verify_import(args.csv)
            expected = report["recorded_import"][args.stage]
        require(result == expected, "results or file hashes differ from the recorded version")
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, KeyError, csv.Error) as exc:
        ap.exit(1, f"FAIL: {exc}\n")


if __name__ == "__main__":
    main()
