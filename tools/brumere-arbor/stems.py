"""Optional read-only comparison of planted GLB stems and indexed tile faces."""

from collections import Counter, defaultdict
from importlib.util import spec_from_file_location, module_from_spec
from itertools import product
from math import dist, floor
from pathlib import Path
import argparse
import json
import re
import struct

_SPEC = spec_from_file_location("arbor", Path(__file__).with_name("arbor.py"))
arbor = module_from_spec(_SPEC)
_SPEC.loader.exec_module(arbor)
LAYOUT_SHA = "876aea943fcdd8991391e52c591d424aef764d934e5be445b6feceae59c6febb"
TOLERANCE = 0.00025


def origins(text):
    # Read only numeric transforms on tree rows; never execute a local script.
    out = {}
    for line in text.splitlines():
        values, _, comment = line.partition("#")
        match = re.fullmatch(r"\s*\d+ trees/([a-z]+(?:-\d+)?)\s*", comment)
        if not match:
            continue
        a = [float(v) for v in values.strip().rstrip(",").split(",")]
        if len(a) != 16 or a[:12] != [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0] or a[15] != 1:
            raise ValueError("expected a translation-only tree transform")
        out[match[1] + ".glb"] = a[12:15]
    return out


def read_opaque(data):
    try:
        import zstandard
    except ImportError as exc:
        raise ValueError("the optional mesh scan needs zstandard") from exc
    magic, codec, block, size = struct.unpack_from("<4sIII", data)
    if (magic, codec, block) != (b"RSCC", 2, 4096) or data[-4:] != magic or size > 8000000:
        raise ValueError("unexpected compressed resource")
    count = size // block + 1
    pos = 16 + 4 * count
    zstd = zstandard.ZstdDecompressor()
    buf = bytearray()
    for (length,) in struct.iter_unpack("<I", data[16:pos]):
        if len(buf) < size:
            buf.extend(zstd.decompress(data[pos : pos + length], max_output_size=block))
        pos += length
    if pos + 4 != len(data) or len(buf) != size or buf[24:34] != b"ArrayMesh\0" or buf[-4:] != b"RSRC":
        raise ValueError("invalid array mesh")
    # Only the registered binary ArrayMesh variant is supported. The first
    # surface follows the resource header. Locate each named field in order.
    offset = 310

    def field(name, type_id):
        nonlocal offset
        marker = struct.pack("<II", 5, len(name) + 1) + name.encode() + struct.pack("<BI", 0, type_id)
        at = buf.find(marker, offset, offset + 100)
        if at < 0:
            raise ValueError("missing first surface field " + name)
        offset = at + len(marker)
        if type_id == 31:
            (n,) = struct.unpack_from("<I", buf, offset)
            start = offset + 4
            offset = start + ((n + 3) // 4) * 4
            return memoryview(buf)[start : start + n]
        fmt = {40: "<Q", 3: "<I", 15: "<6f", 50: "<4f"}[type_id]
        result = struct.unpack_from(fmt, buf, offset)
        offset += struct.calcsize(fmt)
        return result[0]

    flags, kind = field("format", 40), field("primitive", 3)
    positions, n = field("vertex_data", 31), field("vertex_count", 3)
    attrs = field("attribute_data", 31)
    field("aabb", 15)
    field("uv_scale", 50)
    indices, total = field("index_data", 31), field("index_count", 3)
    tri = struct.Struct("<3I" if n > 65536 else "<3H")
    if (
        kind != 3
        or flags != 0x80000103F
        or len(positions) != 20 * n
        or len(attrs) != 20 * n
        or total % 3
        or len(indices) != total // 3 * tri.size
    ):
        raise ValueError("unsupported opaque triangles")
    # XYZ values precede packed frames. UV2.x is the material slot in the
    # separate 20-byte attribute stream. Follow real indices, ignoring orphans.
    xyz = struct.Struct("<3f").unpack_from
    slot = struct.Struct("<f").unpack_from
    for a, b, c in tri.iter_unpack(indices):
        if slot(attrs, 20 * a + 12)[0] in (46.0, 86.0, 87.0):
            yield (xyz(positions, 12 * a), xyz(positions, 12 * b), xyz(positions, 12 * c))


class StemIndex:
    """Index planted stems, or include the full bark primitive for a broader census."""

    def __init__(self, all_wood=False):
        self.all_wood = all_wood
        self.patches = defaultdict(list)
        self.triangles = Counter()
        self.feet = Counter()
        self.max_error = 0.0

    def add(self, name, position, raw):
        doc, body = arbor.unpack(raw)
        (prim,) = doc["meshes"][doc["nodes"][1]["mesh"]]["primitives"]
        _, fmt, points = arbor.channel(doc, body, prim["attributes"]["POSITION"], "VEC3")
        v = list(fmt.iter_unpack(points))
        _, fmt, elements = arbor.channel(doc, body, prim["indices"], "SCALAR")
        ix = [t[0] for t in fmt.iter_unpack(elements)]
        _, stem = arbor.stem_rings(v, ix)
        chosen = set(v) if self.all_wood else {v[i] for i in stem}
        for p in chosen:
            world = tuple(a + b for a, b in zip(p, position))
            # Insert into all 2 mm cells touched by the matching tolerance.
            cells = [
                range(floor((c - TOLERANCE) * 500), floor((c + TOLERANCE) * 500) + 1) for c in world
            ]
            for key in product(*cells):
                self.patches[key].append((world, (name, p)))
        for j in range(0, len(ix), 3):
            if self.all_wood or ix[j] in stem:
                face = tuple(sorted(v[i] for i in ix[j : j + 3]))
                self.triangles[name, face] += 1
                if min(p[1] for p in face) < 0 < max(p[1] for p in face):
                    self.feet[name] += 1

    def nearest(self, p):
        cell = tuple(floor(c * 500) for c in p)
        best = None
        error = TOLERANCE
        for world, key in self.patches.get(cell, ()):
            delta = dist(world, p)
            if delta < error:
                best, error = key, delta
        if best is not None:
            self.max_error = max(error, self.max_error)
        return best

    def match(self, faces):
        found = Counter()
        cache = {}
        for face in faces:
            pts = []
            for p in face:
                if p not in cache:
                    cache[p] = self.nearest(p)
                if cache[p] is None:
                    break
                pts.append(cache[p])
            if len(pts) == 3 and pts[0][0] == pts[1][0] == pts[2][0]:
                found[pts[0][0], tuple(sorted(k[1] for k in pts))] += 1
        return found


def scan(load, state, all_wood=False):
    table = arbor.tree_table(arbor.recipes(), state)
    baked = arbor.batch_table(state)

    def get(path, expected):
        data = load(path)
        if arbor.digest(data) != expected:
            raise ValueError("not the registered version of " + path)
        return data

    offsets = origins(get("town_layout.gd", LAYOUT_SHA).decode("utf8"))
    if offsets.keys() != table.keys():
        raise ValueError("tree list mismatch")
    idx = StemIndex(all_wood)
    for name, sha in table.items():
        idx.add(name, offsets[name], get("models/trees/" + name, sha))
    manifest = json.loads(get("baked/manifest.json", baked["manifest.json"]))
    levels = [Counter() for _ in range(4)]
    read = set()
    for td in manifest["tiles"]:
        if not td["key"].startswith("tile_") or td["surfaces"][0] != "opaque":
            continue
        files = defaultdict(list)
        # A missing level selects the same stored fallback as the snapshot.
        for level, order in enumerate(((0, 1, 2, 3), (1, 2, 3, 0), (2, 3, 1, 0), (3, 2, 1, 0))):
            path = next(td[key] for j in order if (key := f"lod{j}_path" if j else "path") in td)
            files[path.rsplit("/", 1)[-1]].append(level)
        for name, ids in files.items():
            faces = idx.match(read_opaque(get("baked/" + name, baked[name])))
            for j in ids:
                levels[j].update(faces)
            read.add(name)
    report = {
        "scope": "wood" if all_wood else "stems",
        "models": len(table),
        "resources": len(read),
        "reference_triangles": sum(idx.triangles.values()),
        "ground_crossings": sum(idx.feet.values()),
        "min_per_tree": min(idx.feet.values()),
        "max_match_error_m": round(idx.max_error, 10),
        "lod": [],
    }
    for n, found in enumerate(levels):
        missing, extra = idx.triangles - found, found - idx.triangles
        errors = {tree for tree, _ in missing.keys() | extra.keys()}
        present = len({tree for tree, _ in found})
        report["lod"].append(
            dict(
                level=n,
                present=present,
                exact_trees=len(table) - len(errors),
                missing=sum(missing.values()),
                extra=sum(extra.values()),
                triangles=sum(found.values()),
            )
        )
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("world", type=Path, help="local assets/world with registered assets")
    ap.add_argument("--stage", choices=arbor.STATES, default="final")
    ap.add_argument(
        "--all-wood",
        action="store_true",
        help="include side branches and report expected simplification",
    )
    args = ap.parse_args()
    try:
        result = scan(lambda rel: (args.world / rel).read_bytes(), args.stage, args.all_wood)
        print(json.dumps(result, indent=2))
        reference = arbor.evidence()["indexed_faces"][args.stage][result["scope"]]
        if result != reference:
            raise ValueError("indexed faces differ from the recorded survey")
    except (ValueError, OSError) as exc:
        ap.exit(1, f"FAIL: {exc}\n")


if __name__ == "__main__":
    main()
