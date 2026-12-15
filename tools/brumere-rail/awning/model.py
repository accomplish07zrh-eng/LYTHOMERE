"""Local GLB edits for ten owner-supplied Brumère buildings. Python standard library."""

import hashlib
import json
import math
from pathlib import Path
import struct


RECIPES = Path(__file__).with_name("recipes.json")


def require(ok, message):
    if not ok:
        raise ValueError(message)


class Field:
    """One typed view of the original BIN chunk, without repacking other fields."""

    def __init__(self, glb, number):
        self.raw = glb.data
        self.meta = a = glb.doc["accessors"][number]
        view = glb.doc["bufferViews"][a["bufferView"]]
        require(view["buffer"] == 0 and "sparse" not in a, "不支持外部或稀疏访问器")
        kind = {5126: "f", 5123: "H", 5125: "I"}[a["componentType"]]
        width = {"VEC3": 3, "VEC4": 4, "SCALAR": 1}[a["type"]]
        self.item = struct.Struct(f"<{width}{kind}")
        self.count = a["count"]
        self.stride = view.get("byteStride", self.item.size)
        offset = a.get("byteOffset", 0)
        self.start = view.get("byteOffset", 0) + offset
        size = (self.count - 1) * self.stride + self.item.size
        require(self.count > 0 and self.stride >= self.item.size and offset >= 0
                and offset + size <= view["byteLength"] and 0 <= self.start <= len(self.raw) - size,
                "访问器越界")

    def __getitem__(self, i):
        if not 0 <= i < self.count:
            raise IndexError(i)
        return self.item.unpack_from(self.raw, self.start + i * self.stride)

    def __setitem__(self, i, values):
        if not 0 <= i < self.count:
            raise IndexError(i)
        self.item.pack_into(self.raw, self.start + i * self.stride, *values)

    def limits(self):
        # Always use stored binary32 values, including for the JSON bounds.
        lo, hi = list(self[0]), list(self[0])
        for row in self:
            for j, value in enumerate(row):
                lo[j] = min(lo[j], value)
                hi[j] = max(hi[j], value)
        return {"min": lo, "max": hi}

    def bounds(self):
        self.meta.update(self.limits())


class Glb:
    """GLB v2 with a JSON chunk followed by a single uncompressed BIN chunk."""

    def __init__(self, raw):
        require(len(raw) >= 28 and struct.unpack_from("<4sII", raw) == (b"glTF", 2, len(raw)),
                "GLB 文件头异常")
        size, tag = struct.unpack_from("<I4s", raw, 12)
        end = 20 + size
        require(tag == b"JSON" and size % 4 == 0 and end + 8 <= len(raw), "JSON 块异常")
        length, tag = struct.unpack_from("<I4s", raw, end)
        require(tag == b"BIN\0" and length % 4 == 0 and end + 8 + length == len(raw), "BIN 块异常")
        self.json_chunk = raw[20:end]
        self.doc = json.loads(self.json_chunk)
        self.data = bytearray(memoryview(raw)[end + 8:])

    def primitive(self, mesh):
        primitive, = self.doc["meshes"][mesh]["primitives"]
        return primitive

    def field(self, mesh, semantic):
        return Field(self, self.primitive(mesh)["attributes"][semantic])

    def encode(self, keep_json=False):
        meta = self.json_chunk
        if not keep_json:
            meta = json.dumps(self.doc, ensure_ascii=False, separators=(",", ":"),
                              allow_nan=False).encode("utf-8")
            meta += b" " * (-len(meta) % 4)
        size = 28 + len(meta) + len(self.data)
        return b"".join((struct.pack("<4sIII4s", b"glTF", 2, size, len(meta), b"JSON"),
                         meta, struct.pack("<I4s", len(self.data), b"BIN\0"), self.data))


IDENTITY = ((1, 0, 0), (0, 1, 0), (0, 0, 1))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def mul(matrix, point):
    return tuple(sum(x * y for x, y in zip(row, point)) for row in matrix)


def unit(v):
    n = math.sqrt(sum(x * x for x in v))
    return tuple(x / n for x in v)


def center(points):
    return tuple(sum(axis) / len(axis) for axis in zip(*points))


def span(points, axis):
    values = [p[axis] for p in points]
    return min(values), max(values)


def block(field, start, size):
    return [field[i] for i in range(start, start + size)]


def position(glb, mesh, name):
    p = glb.primitive(mesh)
    require(glb.doc['materials'][p['material']]['name'] == name, f'网格 {mesh} 应为 {name}')
    return glb.field(mesh, 'POSITION')


def rod_frame(points, new_tail_yz, head):
    """Rotate in YZ and scale the axial direction only. Keep both ring radii."""
    rings = sorted(points, key=lambda p: p[2])
    tail, tip = center(rings[:14]), center(rings[14:])
    dst = (head[0], *new_tail_yz)
    old_axis = sub(tip, tail)[1:]
    new_axis = sub(head, dst)[1:]
    length_ratio = math.hypot(*new_axis) / math.hypot(*old_axis)
    u, v = unit(old_axis), unit(new_axis)
    # The transverse unit vectors are (-u.z, u.y) and (-v.z, v.y).
    # Inverse transpose differs only in the stretch along the shaft.
    def basis(stretch):
        a, b = u
        c, d = v
        return ((1, 0, 0), (0, stretch*c*a + d*b, stretch*c*b - d*a),
                (0, stretch*d*a - c*b, stretch*d*b + c*a))
    J = basis(length_ratio)
    return J, sub(dst, mul(J, tail)), basis(1 / length_ratio)


def supports(glb, settings):
    wood = position(glb, 2, 'wood')
    fabric = position(glb, 6, 'cloth')
    iron = position(glb, 7, 'iron')
    # The solid hem has a front and a rear face. Bias the shared pin slightly
    # inwards for the asymmetric seven-sided lower stay.
    hem = block(fabric, 12, 58)
    z = sum(span(hem, 2)) / 2 + settings['joint_bias_mm'] / 1000
    y = span(hem, 1)[1] - settings['joint_below_hem_top_mm'] / 1000
    back = span(block(wood, 0, 24), 2)[1] - settings['post_inset_mm'] / 1000
    for side, post, offset in [('left', 24, 0), ('right', 96, 56)]:
        x = sum(span(block(wood, post, 24), 0)) / 2
        for kind, first in [('lower', offset), ('upper', offset + 28)]:
            points = block(iron, first, 28)
            _, rear_y, rear_z = center(sorted(points, key=lambda p: p[2])[:14])
            if kind == 'upper':
                rear_z = back
            frame = rod_frame(points, (rear_y, rear_z), (x, y, z))
            yield f'{side}_{kind}', 7, range(first, first + 28), frame


def hanger(glb, spec, settings):
    # Keep the support, ties, board and relief rigidly registered. Sample the
    # actual quoin or plaster face so that both rear mounts enter the support.
    wall = spec['wall_mesh']
    substrate = position(glb, wall, 'stone' if wall == 0 else 'plaster')
    face = span(block(substrate, spec['wall_first'], 24), 2)[1]
    start = spec['bracket_first']
    board = spec['board_first']
    relief = spec['paint_mesh']
    bracket = block(position(glb, 7, 'iron'), start, 28)
    edge = span(block(position(glb, 6, 'cloth'), 0, 70), 0)[0]
    right = span(block(position(glb, relief, 'paint'), 0, 120), 0)[1]
    dx = edge - settings['sign_gap_mm'] / 1000 - right
    dz = face - settings['sign_inset_mm'] / 1000 - span(bracket, 2)[0]
    frame = IDENTITY, (dx, 0, dz), IDENTITY
    for mesh, first, count, material in [(2, board, 24, 'wood'), (7, start, 56, 'iron'),
                                         (9, 24, 56, 'brass'), (relief, 0, 120, 'paint')]:
        position(glb, mesh, material)
        yield 'hanger', mesh, range(first, first + count), frame


def eave(glb, mesh, settings):
    # Retract only corners on the front face. Axis-aligned face frames
    # stay unchanged. The rear split corners and the big porch are untouched.
    small = block(position(glb, mesh, 'zinc'), 0, 24)
    mid = sum(span(small, 2)) / 2
    ids = [i for i, p in enumerate(small) if p[2] > mid]
    require(len(ids) == 12, '锌檐前沿点数错误')
    yield 'eave_front', mesh, ids, (IDENTITY, (0, 0, -settings['eave_trim_mm'] / 1000), IDENTITY)


def edit(raw, spec, settings):
    require(hashlib.sha256(raw).hexdigest() == spec['source_sha256'], spec['file'] + ' 原件 SHA 不符')
    glb = Glb(raw)
    if 'zinc_mesh' in spec:
        plan = list(eave(glb, spec['zinc_mesh'], settings))
    else:
        plan = list(supports(glb, settings))
        if 'hanger' in spec:
            plan.extend(hanger(glb, spec['hanger'], settings))
    dirty = {}
    for name, mesh, ids, (J, offset, normal_matrix) in plan:
        pos = glb.field(mesh, 'POSITION')
        dirty[mesh, 'POSITION'] = pos
        if J != IDENTITY:
            require('TANGENT' not in glb.primitive(mesh)['attributes'], '杆件的属性布局已改变')
            normal = glb.field(mesh, 'NORMAL')
            dirty[mesh, 'NORMAL'] = normal
        for i in ids:
            pos[i] = tuple(x + y for x, y in zip(mul(J, pos[i]), offset))
            if J != IDENTITY:
                normal[i] = unit(mul(normal_matrix, normal[i]))
    for field in dirty.values():
        field.bounds()
    keep = glb.doc == json.loads(glb.json_chunk)
    return glb.encode(keep_json=keep), plan
