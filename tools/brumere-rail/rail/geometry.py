"""Small local readers for the 4.7.2 baked railway. No editor, scene or import step."""

import os

for env in (
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "OMP_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "BLIS_NUM_THREADS",
):
    os.environ[env] = "1"
import struct
import json
import re
from collections import defaultdict
import numpy as np
import zstandard as zs
from scipy.spatial import cKDTree

from . import BRIDGE
from .storage import grade, need, resolve, sha


def inflate(b):
    magic, codec, block, size = struct.unpack_from("<4sIII", b)
    need(
        (magic, codec, block) == (b"RSCC", 2, 4096) and b[-4:] == magic and size < 10000000,
        "unsupported resource",
    )
    n = size // block + 1
    off = 16 + 4 * n
    z = zs.ZstdDecompressor()
    r = bytearray()
    for length in struct.unpack_from("<%dI" % n, b, 16):
        if len(r) < size:
            r.extend(z.decompress(b[off : off + length], max_output_size=block))
        off += length
    need(
        len(r) == size and len(b) == off + 4 and r[24:34] == b"ArrayMesh\0" and r[-4:] == b"RSRC",
        "unexpected resource body",
    )
    return r


class Mesh:
    def __init__(self, path):
        self.name = path.stem
        raw = inflate(path.read_bytes())
        self.raw = raw
        self.offset = {}
        off = 310
        for key, tag in [
            ("format", 40),
            ("primitive", 3),
            ("vertex_data", 31),
            ("vertex_count", 3),
            ("attribute_data", 31),
            ("aabb", 15),
            ("uv_scale", 50),
            ("index_data", 31),
            ("index_count", 3),
        ]:
            pattern = (
                struct.pack("<II", 5, len(key) + 1) + key.encode() + b"\x00" + struct.pack("<I", tag)
            )
            n = raw.find(pattern, off, off + 90)
            need(n >= 0, "missing " + key + " " + self.name)
            at = n + len(pattern)
            self.offset[key] = at
            if tag == 31:
                size = struct.unpack_from("<I", raw, at)[0]
                off = at + 4 + ((size + 3) // 4) * 4
                setattr(self, key, memoryview(raw)[at + 4 : at + 4 + size])
            else:
                fmt = {40: "<Q", 3: "<I", 15: "<6f", 50: "<4f"}[tag]
                v = struct.unpack_from(fmt, raw, at)
                setattr(self, key, v[0] if len(v) == 1 else v)
                off = at + struct.calcsize(fmt)
        n = self.vertex_count
        self.end = off
        need(
            self.primitive == 3
            and self.format == 0x80000103F
            and len(self.vertex_data) == 20 * n
            and len(self.attribute_data) == 20 * n,
            "layout " + self.name,
        )
        self.v = np.frombuffer(self.vertex_data, "<f", 3 * n).reshape(n, 3)
        self.dirs = np.frombuffer(self.vertex_data, "<u8", n, 12 * n)
        self.attr = np.frombuffer(self.attribute_data, "<u4").reshape(n, 5)
        self.slot = self.attr.view("<f")[:, 3]
        self.ix = np.frombuffer(self.index_data, "<u4" if n > 65536 else "<u2").reshape(-1, 3)
        need(self.ix.size == self.index_count and self.ix.max() < n, "indices " + self.name)


def components(v, idx):
    keys, inv = np.unique(v.round(5), return_inverse=True, axis=0)
    inv = inv.ravel()
    roots = list(range(len(keys)))

    def find(i):
        while i != roots[i]:
            roots[i] = roots[roots[i]]
            i = roots[i]
        return i

    for a, b, c in inv[idx].tolist():
        head = find(a)
        roots[find(b)] = head
        roots[find(c)] = head
    groups = defaultdict(list)
    for i, j in enumerate(inv):
        groups[find(j)].append(i)
    return groups.values()


def tag(name, p, height):
    e = np.ptp(p, axis=0)
    h = height(p)
    a = h.mean()
    if name == "outsidewood":
        return "tie"
    if name == "ground":
        return "bed"
    if name == "iron":
        if len(p) == 8:
            if a > 2:
                return "wire"
            if a > 0:
                return "rail_head" if a > 0.105 else "rail_web"
            if abs(e[1] - 0.39) < 0.001:
                return "slab"
            return "flange" if a < -0.55 else "brace" if e[1] > 0.35 else "girder"
        if e[1] > 2.0:
            return "mast"
        if a > 2:
            return "arm" if e[1] < 0.25 else "stay"
        return "truss"
    if len(p) == 8:
        if abs(e[1] - 0.39) < 0.001:
            return "stone_slab"
        if e[1] > 0.35:
            return "pier"
        if a < -0.85:
            return "foot"
        if abs(e[1] - 0.33) < 0.001:
            return "cap"
        return "stone_box"
    return "arch" if len(p) == 74 else "stone_other"


class Art:
    def height(self, points):
        return points[..., 1] - self.grade * points[..., 0] - self.datum

    def __init__(self, path, roots):
        self.datum, self.grade = grade(resolve(roots, "rail_transit.gd").read_text("utf8"))
        self.parts = []
        positions = []
        owners = []
        self.raw = []
        self._read(path, positions, owners, np.eye(4), False)
        layout = resolve(roots, "town_layout.gd").read_text("utf8").splitlines()
        for obj in ["railway/railway", "bridges/build-estuary-truss"]:
            (line,) = [k for k in layout if k.rstrip().endswith(" " + obj) and "#" in k]
            mat = np.fromstring(line.split("#")[0].strip().rstrip(","), sep=",").reshape(4, 4).T
            if obj.startswith("railway"):
                need(np.array_equal(mat, np.eye(4)), "rail transform")
            else:
                self._read(resolve(roots, BRIDGE), positions, owners, mat, True)
        self._index(positions, owners)
        # RailDetails adds persistent chairs and decorative plates even when
        # the visual mesh swaps LOD. Keep the exact surveyed parts under them.
        survey = resolve(roots, "rail_survey.gd").read_text("utf8")
        need(sha(path) in survey, "rail_survey.gd belongs to another railway")
        self.anchors = defaultdict(list)
        for name, body in re.findall(r'"(\w+)":\s*\[(.*?)\]', survey, re.S):
            kind = {"arches": "arch", "ties": "tie", "girders": "slab", "piers": "cap"}[name]
            for coords in re.findall(r"Vector4\((.*?)\)", body):
                x, y, z, yaw = map(float, coords.split(","))
                near = [
                    i
                    for i in self.kinds[kind]
                    if np.linalg.norm(
                        (self.parts[i]["lo"] + self.parts[i]["hi"])[[0, 2]] * 0.5 - [x, z]
                    )
                    < 0.0001
                ]
                need(len(near) == 1, "survey match " + name + " " + str(x))
                self.anchors[kind].extend(near)
        need(
            len(self.anchors["tie"]) == 83 and sum(map(len, self.anchors.values())) == 137,
            "track attachment inventory",
        )

    def _read(self, path, positions, owners, mat, bridge):
        b = path.read_bytes()
        end = 20 + struct.unpack_from("<I", b, 12)[0]
        d = json.loads(b[20:end])
        base = end + 8

        def read(k):
            a = d["accessors"][k]
            v = d["bufferViews"][a["bufferView"]]
            fmt = {5126: "<f", 5125: "<u4", 5123: "<u2"}[a["componentType"]]
            need(v.get("byteStride", 12) == 12 and "sparse" not in a, "interleaved")
            return np.frombuffer(
                b,
                fmt,
                a["count"] * (3 if a["type"] == "VEC3" else 1),
                base + v.get("byteOffset", 0) + a.get("byteOffset", 0),
            )

        for node in d["nodes"]:
            need(
                not any(x in node for x in ["translation", "rotation", "scale"])
                and np.array_equal(np.array(node.get("matrix", np.eye(4))).reshape(4, 4), np.eye(4)),
                "changed railway transform",
            )
            if "mesh" not in node:
                continue
            name = node["name"]
            prim = d["meshes"][node["mesh"]]["primitives"][0]
            v = read(prim["attributes"]["POSITION"]).reshape(-1, 3).astype("d")
            idx = read(prim["indices"]).reshape(-1, 3)
            v = v @ mat[:3, :3].T + mat[:3, 3]
            owner = np.full(len(v), -1, "i")
            self.raw.append((name, v, idx, owner))
            for ids in components(v, idx):
                p = np.unique(v[ids].round(5), axis=0)
                o = len(self.parts)
                owner[ids] = o
                kind = tag(name, p, self.height)
                if bridge:
                    if name == "stone":
                        kind = "abutment"
                    elif np.ptp(p, axis=0).max() < 0.65:
                        kind = "rivet"
                    elif self.height(p).max() < 0:
                        kind = "truss_base"
                    else:
                        kind = "truss_side"
                self.parts.append(
                    dict(id=o, material=name, kind=kind, p=p, c=p.mean(0), lo=p.min(0), hi=p.max(0))
                )
            positions.append(v)
            owners.append(owner)

    def _index(self, positions, owners):
        self.tri_owner = np.concatenate([owner[ix[:, 0]] for _, v, ix, owner in self.raw])
        self.tri = np.concatenate([v[ix] for _, v, ix, _ in self.raw])
        self.ftree = cKDTree(self.tri.mean(1))
        self.xyz = np.concatenate(positions)
        self.owner = np.concatenate(owners)
        self.tree = cKDTree(self.xyz)
        self.kind = np.array([p["kind"] for p in self.parts] + ["other"])
        self.kinds = defaultdict(list)
        for p in self.parts:
            self.kinds[p["kind"]].append(p["id"])
        for k, v in self.kinds.items():
            v.sort(key=lambda i: self.parts[i]["c"][0])

    def classify(self, m):
        # Search the actual GLB points. No track equation or route samples are needed.
        out = np.full(len(m.v), -1, "i")
        dist, k = self.tree.query(m.v, distance_upper_bound=0.0044, workers=1)
        ok = np.isfinite(dist)
        out[ok] = self.owner[k[ok]]
        return out


def encode(raw):
    # A plain single-resource ArrayMesh has no external or post-mesh offsets.
    # Keep its original local ID. Recreate only the standard RSCC block directory.
    n = len(raw) // 4096 + 1
    z = zs.ZstdCompressor(level=3, threads=0)
    blocks = [z.compress(memoryview(raw)[j * 4096 : (j + 1) * 4096]) for j in range(n)]
    return (
        struct.pack("<4sIII", b"RSCC", 2, 4096, len(raw))
        + struct.pack("<%dI" % n, *map(len, blocks))
        + b"".join(blocks)
        + b"RSCC"
    )


def build_resource(m, v, d, attr, ix, box):
    n = len(v)
    width = "<u4" if n > 65536 else "<u2"
    need(len(d) == n == len(attr) and ix.min() >= 0 and ix.max() < n, "buffer shape")
    need(
        m.raw[276:284] == struct.pack("<II", 0, 1)
        or m.raw[272:284].find(struct.pack("<II", 0, 1)) >= 0,
        "expected a single internal mesh",
    )
    fields = {
        "vertex_data": v.astype("<f", copy=False).tobytes() + d.tobytes(),
        "attribute_data": attr.tobytes(),
        "index_data": ix.astype(width, copy=False).tobytes(),
        "vertex_count": n,
        "index_count": ix.size,
        "aabb": box,
    }
    raw = bytearray(m.raw)
    for key in sorted(fields, key=m.offset.get, reverse=True):
        a = m.offset[key]
        value = fields[key]
        if key.endswith("_data"):
            size = len(getattr(m, key))
            raw[a : a + 4 + (size + 3) // 4 * 4] = (
                struct.pack("<I", len(value)) + value + b"\0" * (-len(value) % 4)
            )
        elif key == "aabb":
            struct.pack_into("<6f", raw, a, *value)
        else:
            struct.pack_into("<I", raw, a, value)
    return encode(raw)


def bounds(old, v):
    a = np.array(old, dtype="f")
    lo = np.minimum(a[:3], v.min(0))
    hi = np.maximum(a[:3] + a[3:], v.max(0))
    size = hi - lo
    size = np.where(lo + size < hi, np.nextafter(size, np.float32(np.inf)), size)
    return tuple(np.concatenate([lo, size]).tolist())
