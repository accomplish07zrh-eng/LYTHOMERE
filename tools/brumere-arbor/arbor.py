"""Refit locally owned Y-up GLB trees with a locked Brumere recipe (stdlib only)."""

from argparse import ArgumentParser
from bisect import bisect_left
from hashlib import sha256
from pathlib import Path
import json
import math
import re
import struct

HERE = Path(__file__).resolve().parent
RECIPE_HASH = "e0ff07d603fc6cbd1d0c92aa6e2756f3566b911de94dfa4180e5a5f7f1cc9a18"


def digest(data):
    return sha256(data).hexdigest()


def summary(mapping):
    return digest(json.dumps(mapping, sort_keys=True, separators=(",", ":")).encode())


def stem_rings(points, indices):
    """Find the wood connected to buried vertices, welding only for this search."""
    keys = [tuple(round(c * 10000) for c in p) for p in points]
    neighbors = {key: set() for key in keys}
    for i in range(0, len(indices), 3):
        a, b, c = (keys[j] for j in indices[i : i + 3])
        neighbors[a].update((b, c))
        neighbors[b].update((a, c))
        neighbors[c].update((a, b))
    pending = [k for k, p in zip(keys, points) if p[1] < 0]
    connected = set(pending)
    while pending:
        for neighbor in neighbors[pending.pop()]:
            if neighbor not in connected:
                pending.append(neighbor)
                connected.add(neighbor)
    trunk = [i for i, k in enumerate(keys) if k in connected]
    bands = []
    for i in sorted(trunk, key=lambda j: points[j][1]):
        if not bands or points[i][1] - points[bands[-1][-1]][1] > 0.05:
            bands.append([])
        bands[-1].append(i)
    if len(bands) not in (4, 5) or len({len(b) for b in bands}) != 1:
        raise ValueError("expected four or five even rings at the planting origin")
    return bands, set(trunk)


IDENTITY = (1.0, 1.0, 1.0, 0.0, 0.0)


def fit_wood(points, indices, recipe):
    """Return positions and Jacobians (three scales, dx/dy, dz/dy)."""
    bands, trunk = stem_rings(points, indices)
    centers = [tuple(sum(points[i][j] for i in band) / len(band) for j in range(3)) for band in bands]
    heights = [p[1] for p in centers]
    sy, lift = recipe["scale_y"], recipe["offset_y"]
    dx, dz = recipe["drift"]
    tie = recipe["sapling"]
    drop = recipe.get("root_drop", 0.0)
    if not (0 < tie <= 1 and sy > 0 and 0 <= drop <= 2):
        raise ValueError("invalid fit parameters")
    output = list(points)
    frames = [IDENTITY] * len(points)
    if tie < 1:
        # Follow the leaning stem while binding juvenile branches inward.
        for i, (x, y, z) in enumerate(points):
            if i in trunk:
                continue
            j = bisect_left(heights[1:-1], y)
            a, b = centers[j : j + 2]
            sx, sz = ((b[axis] - a[axis]) / (b[1] - a[1]) for axis in (0, 2))
            step = min(max(y, a[1]), b[1]) - a[1]
            cx, cz = a[0] + step * sx, a[2] + step * sz
            output[i] = (cx + (x - cx) * tie, y, cz + (z - cz) * tie)
            frames[i] = (tie, 1.0, tie, sx * (1 - tie), sz * (1 - tie))
    elif (sy, lift, dx, dz) != (1, 0, 0, 0):
        fixed = set(bands[0] + bands[1])
        for i, (x, y, z) in enumerate(points):
            if i not in fixed:
                output[i] = (x + dx, y * sy + lift, z + dz)
                frames[i] = (1.0, sy, 1.0, 0.0, 0.0)
        if min(output[i][1] for i in bands[2]) <= max(points[i][1] for i in bands[1]):
            raise ValueError("stem collapsed at the first fork")
        # The two rings beside the transition share a centered slope.
        for j in (1, 2):
            low, high = heights[j - 1], heights[j + 1]
            span = high - low
            for i in bands[j]:
                frames[i] = (1.0, (high * sy + lift - low) / span, 1.0, dx / span, dz / span)
    if drop:
        for i in bands[0]:
            x, y, z = output[i]
            output[i] = (x, y - drop, z)
        for j in (0, 1):
            extend = drop / (heights[j + 1] - heights[0])
            for i in bands[j]:
                a, b, c, d, e = frames[i]
                frames[i] = (a, b + extend, c, d, e)
    return output, frames


def unit(x, y, z):
    size = math.sqrt(x * x + y * y + z * z)
    if not math.isfinite(size) or size < 1e-10:
        raise ValueError("invalid normal or tangent")
    return x / size, y / size, z / size


def frame_vectors(normal, tangent, jac):
    """Apply J^-T to the normal and J to the tangent. Keep tangent handedness."""
    a, b, c, d, e = jac
    if min(a, b, c) <= 0:
        raise ValueError("singular or mirrored frame")
    nx, ny, nz = normal
    tx, ty, tz, sign = tangent
    # Normalize negative zero as in a dense matrix product, including in the BIN chunk.
    n = unit(nx / a + 0.0, (ny - d * nx / a - e * nz / c) / b + 0.0, nz / c + 0.0)
    t = unit(a * tx + d * ty + 0.0, b * ty + 0.0, c * tz + e * ty + 0.0)
    return n, (*t, sign)


def leaf_matrix(matrix, recipe):
    if len(matrix) != 16 or max(abs(matrix[1]), abs(matrix[9])) > 1e-6:
        raise ValueError("tilted crown needs an individual recipe")
    radial = 0.8 if recipe["sapling"] < 1 else 1.0
    scale = (radial, recipe["scale_y"], radial)
    shift = (recipe["drift"][0], recipe["offset_y"], recipe["drift"][1])
    result = []
    for col in range(0, 16, 4):
        w = matrix[col + 3]
        result.extend(float(scale[j] * matrix[col + j] + shift[j] * w) + 0.0 for j in range(3))
        result.append(float(w))
    return result


def unpack(raw):
    if len(raw) < 28:
        raise ValueError("truncated GLB")
    magic, version, length, n, kind = struct.unpack_from("<4sIII4s", raw)
    if (magic, version, length, kind) != (b"glTF", 2, len(raw), b"JSON") or n % 4 or n + 28 > length:
        raise ValueError("expected GLB 2.0")
    size, tag = struct.unpack_from("<I4s", raw, n + 20)
    if tag != b"BIN\0" or size % 4 or size + n + 28 != length:
        raise ValueError("expected one embedded BIN chunk")
    return json.loads(raw[20 : 20 + n]), bytearray(raw[28 + n :])


def pack(doc, body):
    text = json.dumps(doc, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    return (
        struct.pack("<4sIII4s", b"glTF", 2, 28 + len(text) + len(body), len(text), b"JSON")
        + text
        + struct.pack("<I4s", len(body), b"BIN\0")
        + body
    )


def channel(doc, body, number, kind):
    field = doc["accessors"][number]
    view = doc["bufferViews"][field["bufferView"]]
    component, code = {"SCALAR": (5123, "H"), "VEC3": (5126, "3f"), "VEC4": (5126, "4f")}[kind]
    layout = struct.Struct("<" + code)
    start = view.get("byteOffset", 0)
    offset = field.get("byteOffset", 0)
    size = layout.size * field["count"]
    if (
        view["buffer"] != 0
        or field["componentType"] != component
        or field["type"] != kind
        or "sparse" in field
        or view.get("byteStride", layout.size) != layout.size
        or offset < 0
        or start < 0
        or offset + size > view["byteLength"]
        or start + offset + size > len(body)
    ):
        raise ValueError("unsupported vertex layout")
    return field, layout, memoryview(body)[start + offset : start + offset + size]


def transform(raw, recipe):
    """Transform one registered tree. No position lists or original mesh data are bundled."""
    doc, body = unpack(raw)
    bark = doc["nodes"][1]
    if bark["name"] != "bark" or set(bark).intersection(("matrix", "translation", "scale", "rotation")):
        raise ValueError("expected local bark at the planting origin")
    (prim,) = doc["meshes"][bark["mesh"]]["primitives"]
    _, fmt, indices = channel(doc, body, prim["indices"], "SCALAR")
    triangles = [v[0] for v in fmt.iter_unpack(indices)]
    fields = [
        channel(doc, body, prim["attributes"][key], kind)
        for key, kind in [("POSITION", "VEC3"), ("NORMAL", "VEC3"), ("TANGENT", "VEC4")]
    ]
    positions, normals, tangents = [list(fmt.iter_unpack(buf)) for _, fmt, buf in fields]
    if (
        prim.get("mode", 4) != 4
        or len(triangles) % 3
        or max(triangles) >= len(positions)
        or not len(positions) == len(normals) == len(tangents)
    ):
        raise ValueError("invalid bark triangles")
    moved, frames = fit_wood(positions, triangles, recipe)
    for i, frame in enumerate(frames):
        if frame != IDENTITY:
            normals[i], tangents[i] = frame_vectors(normals[i], tangents[i], frame)
    for (field, fmt, buf), values in zip(fields, (moved, normals, tangents)):
        for i, row in enumerate(values):
            fmt.pack_into(buf, i * fmt.size, *row)
        # Bounds are those of the actual stored float32 values.
        axes = list(zip(*fmt.iter_unpack(buf)))
        field["min"] = [min(column) for column in axes]
        field["max"] = [max(column) for column in axes]
    for node in doc["nodes"][2:]:
        if node["name"] not in ("iron", "ground"):
            node["matrix"] = leaf_matrix(node["matrix"], recipe)
    return pack(doc, body)


BATCH_HASH = "964a2473b528bc9ad30d1c228ae39f46a317060f7bfcff7aff9247a2041f6051"
REPORT_HASH = "799f06d5948a7084491dc94f450b62b1540f78e24249dcd6f95322061110ad95"
STATES = ("source", "crown", "final")


def read_ledger(name, fingerprint):
    data = json.loads((HERE / name).read_text(encoding="utf8"))
    if summary(data) != fingerprint:
        raise ValueError(f"{name}: unrecognized ledger")
    return data


def recipes():
    return read_ledger("recipes.json", RECIPE_HASH)


def evidence():
    return read_ledger("verification.json", REPORT_HASH)


def batch_table(state):
    changes = read_ledger("batches.json", BATCH_HASH)
    table = {}
    for step in STATES[: STATES.index(state) + 1]:
        table.update(changes[step])
    return table


def related_table(state):
    return read_ledger("batches.json", BATCH_HASH)["related"][state]


def tree_table(book, state):
    table = dict(book["unchanged"])
    key = "target" if state == "final" else state
    table.update({name: entry[key] for name, entry in book["trees"].items()})
    return table


def select(book, stage):
    if stage not in ("crown", "roots", "final"):
        raise ValueError("unknown step")
    return {
        name: row
        for name, row in book["trees"].items()
        if stage == "final"
        or (stage == "crown" and row["source"] != row["crown"])
        or (stage == "roots" and "root_drop" in row)
    }


def rebuild(raw, rule, stage="final"):
    if digest(raw) != rule["source"]:
        raise ValueError("source SHA-256 mismatch, use the original version")
    if stage not in ("crown", "roots", "final"):
        raise ValueError("unknown step")
    params = dict(rule)
    if stage == "crown":
        params.pop("root_drop", None)
    key = "crown" if stage == "crown" else "target"
    # A root pass still starts at the original. Re-fitting an already rounded
    # normal frame would change its bytes for a tree with both adjustments.
    result = raw if rule[key] == rule["source"] else transform(raw, params)
    if digest(result) != rule[key]:
        raise ValueError("rebuilt SHA-256 mismatch")
    return result


def file_hash(path):
    block = sha256()
    with path.open("rb") as stream:
        for part in iter(lambda: stream.read(262144), b""):
            block.update(part)
    return block.hexdigest()


def inspect_folder(folder, table, exact_glbs=False):
    if exact_glbs and {p.name for p in folder.glob("*.glb")} != set(table):
        raise ValueError("snapshot requires exactly the 182 registered GLB names")
    for name, expected in sorted(table.items()):
        if file_hash(folder / name) != expected:
            raise ValueError(f"{name}: recorded SHA-256 mismatch")
    return summary(table)


def separate(destination, inputs):
    target = destination.resolve()
    if destination.exists() or destination.is_symlink() or not target.parent.is_dir():
        raise ValueError("use a new output folder with an existing parent")
    for path in inputs:
        if path is None:
            continue
        folder = path.resolve()
        if folder.is_file():
            folder = folder.parent
        if target == folder or folder in target.parents or target in folder.parents:
            raise ValueError("output must be separate from the input and reference folders")


def build(source, stage="final", compare=None, out=None, prior=None, *, book=None):
    jobs = select(recipes() if book is None else book, stage)
    single = source.is_file()
    if single:
        if source.name not in jobs:
            raise ValueError("this file is not part of the selected operation")
        jobs = {source.name: jobs[source.name]}
    elif not source.is_dir():
        raise ValueError("expected an original file or folder")
    if prior is not None and stage != "roots":
        raise ValueError("--prior only applies to the roots overlay")
    if out is not None:
        separate(out, (source, compare, prior))
    hashes = {}
    for name, row in sorted(jobs.items()):
        if Path(name).name != name or not re.fullmatch(r"[a-z]+(?:-[0-9]+)?\.glb", name):
            raise ValueError("invalid asset name")
        if prior is not None and file_hash(prior / name) != row["crown"]:
            raise ValueError(f"{name}: pre-root SHA-256 mismatch")
        path = source if single else source / name
        try:
            data = rebuild(path.read_bytes(), row, stage)
        except ValueError as exc:
            raise ValueError(f"{name}: {exc}") from exc
        if compare is not None:
            ref = compare if single and compare.is_file() else compare / name
            if data != ref.read_bytes():
                raise ValueError(f"{name}: byte comparison failed")
        hashes[name] = digest(data)
    # Finish all comparisons before creating anything. A second streaming pass
    # avoids retaining a whole output collection and guards changed inputs.
    if out is not None:
        out.mkdir()
        for name, row in sorted(jobs.items()):
            data = rebuild((source if single else source / name).read_bytes(), row, stage)
            target = out / name
            with target.open("xb") as f:
                f.write(data)
            if target.read_bytes() != data:
                raise ValueError(f"{name}: readback failed")
    return hashes


def check():
    book = recipes()
    report = evidence()
    if report["ledger_sha256"] != {"recipes": RECIPE_HASH, "batches": BATCH_HASH}:
        raise ValueError("mismatched verification report")
    crown = set(select(book, "crown"))
    roots = set(select(book, "roots"))
    if (len(crown), len(roots), len(crown & roots), len(book["unchanged"])) != (143, 72, 45, 12):
        raise ValueError("wrong coverage")
    if crown | roots != set(book["trees"]) or set(book["unchanged"]) & set(book["trees"]):
        raise ValueError("wrong union")
    for name, rule in book["trees"].items():
        if (name in roots) != (rule["target"] != rule["crown"]):
            raise ValueError(f"{name}: inconsistent root history")
    for state in STATES:
        models, batches = tree_table(book, state), batch_table(state)
        related = related_table(state)
        for table, expected in (
            (models, report["models"]["snapshots"][state]),
            (batches, report["batch_snapshots"][state]),
            (related, report["related_snapshots"][state]),
        ):
            if (len(table), summary(table)) != (expected["files"], expected["sha256"]):
                raise ValueError("inconsistent snapshot: " + state)
        print(
            state,
            "GLB",
            len(models),
            summary(models),
            "tile+manifest",
            len(batches),
            summary(batches),
            "related",
            len(related),
            summary(related),
        )


def main(argv=None):
    parser = ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    subs.add_parser("check", help="check recipe and batch ledgers without any assets")
    make = subs.add_parser("build", help="rebuild and check in memory, optionally save")
    make.add_argument("source", type=Path, help="original GLB or directory of originals")
    make.add_argument("--stage", choices=["final", "crown", "roots"], default="final")
    make.add_argument("--compare", type=Path, help="byte-compare with a local reference")
    make.add_argument("--prior", type=Path, help="verify the 72 overlay inputs in the crown snapshot")
    make.add_argument("--out", type=Path, help="new separate folder for changed files only")
    verify = subs.add_parser("verify", help="check a complete local snapshot without rewriting it")
    verify.add_argument("trees", type=Path, help="directory containing all 182 GLBs")
    verify.add_argument("--stage", choices=STATES, default="final")
    verify.add_argument(
        "--related", type=Path, help="optional assets/world folder for companion checksums"
    )
    verify.add_argument(
        "--baked", type=Path, help="optional folder containing the tile resources and manifest"
    )
    args = parser.parse_args(argv)
    try:
        if args.command == "check":
            check()
        elif args.command == "build":
            result = build(args.source, args.stage, args.compare, args.out, args.prior)
            print(
                "PASS",
                args.stage,
                len(result),
                summary(result),
                "compared" if args.compare else "hash checked",
                "saved" if args.out else "in memory",
            )
        else:
            print("GLB", inspect_folder(args.trees, tree_table(recipes(), args.stage), True))
            if args.baked is not None:
                table = batch_table(args.stage)
                if {p.name for p in args.baked.glob("tile_*.res")} != set(table) - {"manifest.json"}:
                    raise ValueError("unexpected tile set")
                print("tile+manifest", inspect_folder(args.baked, table))
            if args.related is not None:
                print("related", inspect_folder(args.related, related_table(args.stage)))
            print("PASS", args.stage)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"FAIL: {exc}\n")


if __name__ == "__main__":
    main()
