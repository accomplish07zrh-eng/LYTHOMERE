"""Rebuild four Brumère GLBs from owner-supplied originals. Standard library only."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import struct


RECIPES = Path(__file__).with_name("recipes.json")
FLOAT = struct.Struct("<f")


def f32(x):
    """Round one arithmetic result to IEEE 754 binary32."""
    return FLOAT.unpack(FLOAT.pack(x))[0]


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
        kind = {5126: "f", 5121: "B", 5123: "H", 5125: "I"}[a["componentType"]]
        width = {"VEC2": 2, "VEC3": 3, "VEC4": 4, "SCALAR": 1}[a["type"]]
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
                if not math.isfinite(value):
                    raise ValueError("访问器含非有限数")
                if value < lo[j]:
                    lo[j] = value
                if value > hi[j]:
                    hi[j] = value
        return {"min": lo, "max": hi}

    def bounds(self, keys=("min", "max")):
        actual = self.limits()
        for key in keys:
            self.meta[key] = actual[key]

    def refresh_declared(self):
        # Keep the spelling of unchanged integer components and absent optional bounds.
        for key, values in self.limits().items():
            if key in self.meta:
                old = self.meta[key]
                require(len(old) == len(values), "极值宽度不匹配")
                for j, value in enumerate(values):
                    if old[j] != value:
                        old[j] = value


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

    def triangles(self, mesh):
        primitive = self.primitive(mesh)
        indices = Field(self, primitive["indices"])
        require(primitive.get("mode", 4) == 4 and indices.count % 3 == 0, "需要索引三角形")
        for i in range(0, indices.count, 3):
            yield indices[i][0], indices[i + 1][0], indices[i + 2][0]

    def encode(self, keep_json=False):
        meta = self.json_chunk
        if not keep_json:
            meta = json.dumps(self.doc, ensure_ascii=False, separators=(",", ":"),
                              allow_nan=False).encode("utf-8")
            meta += b" " * (-len(meta) % 4)
        size = 28 + len(meta) + len(self.data)
        return b"".join((struct.pack("<4sIII4s", b"glTF", 2, size, len(meta), b"JSON"),
                         meta, struct.pack("<I4s", len(self.data), b"BIN\0"), self.data))


def courtyard(glb, p):
    # Move just the strip facing the passage, including the matching railing.
    u, v = p["axis_xz"]
    lo, hi = p["projection_range"]
    left, right = p["x_range"]
    dx, dz = f32(u * p["offset"]), f32(v * p["offset"])
    total = 0
    for mesh, expected in p["mesh_counts"].items():
        positions = glb.field(int(mesh), "POSITION")
        count = 0
        for i, (x, y, z) in enumerate(positions):
            if left < x < right and y > p["min_y"] and lo < x * u + z * v < hi:
                positions[i] = x + dx, y, z + dz
                count += 1
        require(count == expected, f"庭院网格 {mesh} 选中 {count}，预期 {expected}")
        total += count
    return total


def waterfront(glb, p):
    positions = glb.field(p["mesh"], "POSITION")
    edge = positions.meta["max"][0]
    low, high = p["y_range"]
    dx = f32(p["offset_x"])
    count = 0
    for i, (x, y, z) in enumerate(positions):
        if abs(x - edge) < p["edge_tolerance"] and low < y < high:
            positions[i] = x + dx, y, z
            count += 1
    positions.bounds(("max",))
    return count


def center(points):
    return tuple(sum(axis) / len(points) for axis in zip(*points))


def stairs(glb, p):
    # Each step has two six-face boxes. Read each box's original basis before
    # editing. Preserve face splits and the tangent handedness of every corner.
    pos, norm, tan = (glb.field(p["mesh"], name) for name in ("POSITION", "NORMAL", "TANGENT"))
    first = p["first_vertex"]
    anchor = center([pos[i] for i in range(first, first + 24)])
    origin = tuple(a + b for a, b in zip(anchor, p["origin_from_first_box"]))
    cos_y, sin_y = p["yaw_cos_sin"]
    require(abs(cos_y**2 + sin_y**2 - 1) < 1e-8, "台阶方向需要单位向量")

    def rotate(x, y, z):
        return cos_y * x + sin_y * z, y, cos_y * z - sin_y * x

    for part in range(2 * p["steps"]):
        step, top = divmod(part, 2)
        shape = p["cap" if top else "riser"]
        cy, cz = shape["center_yz"]
        hy, hz = shape["half_size_yz"]
        hx = p["half_width"] + step * p["widen_per_step"]
        start = first + 24 * part
        ids = range(start, start + 24)
        box = center([pos[i] for i in ids])
        nx, ny, nz = norm[start]
        require(abs(ny) < 1e-6 and abs(nx**2 + nz**2 - 1) < 1e-5, "台阶原轴异常")

        def in_box(x, y, z):
            return -nz * x + nx * z, y, -nx * x - nz * z

        corners = set()
        for i in ids:
            delta = (value - mid for value, mid in zip(pos[i], box))
            sx, sy, sz = (1 if a > 0 else -1 for a in in_box(*delta))
            corners.add((sx, sy, sz))
            xyz = rotate(sx * hx, sy * hy + cy - step * p["drop"], sz * hz + cz + step * p["run"])
            pos[i] = tuple(o + d for o, d in zip(origin, xyz))
            norm[i] = rotate(*in_box(*norm[i]))
            tangent = tan[i]
            tan[i] = (*rotate(*in_box(*tangent[:3])), tangent[3])
        require(len(corners) == 8, "台阶构件没有八个独立角点")
    for field in (pos, norm, tan):
        field.bounds()
    return 48 * p["steps"]


def whole_parts(points, triangles, p):
    """Select entire connected parts. Coincident face splits stay together."""
    left, right = p["x_range"]
    bottom, top = p["y_range"]
    neighbors = {}
    for i, j, k in triangles:
        a, b, c = points[i], points[j], points[k]
        neighbors.setdefault(a, set()).update((b, c))
        neighbors.setdefault(b, set()).update((a, c))
        neighbors.setdefault(c, set()).update((a, b))
    # Flood from all points outside the box. This excludes anything crossing
    # the boundary even where individual triangles lie entirely inside it.
    outside = {v for v in neighbors if not (left < v[0] < right and bottom < v[1] < top
                                           and v[2] > p["min_z"])}
    stack = list(outside)
    while stack:
        for v in neighbors[stack.pop()]:
            if v not in outside:
                outside.add(v)
                stack.append(v)
    return [i for i, v in enumerate(points) if v in neighbors and v not in outside]


def stretch_unit(vector, scale):
    x, y, z = vector[:3]
    z *= scale
    length = math.sqrt(x*x + y*y + z*z)
    require(length > 0, "无法归一化零向量")
    return (x / length, y / length, z / length, *vector[3:])


def bay(glb, p):
    ratio = p["depth_ratio"]
    pivot = f32(p["pivot_z"])
    require(ratio > 0, "进深比例必须为正数")
    total = 0
    for mesh in range(len(glb.doc["meshes"])):
        pos = glb.field(mesh, "POSITION")
        ids = whole_parts(list(pos), glb.triangles(mesh), p)
        if not ids:
            continue
        norm = glb.field(mesh, "NORMAL")
        has_tangent = "TANGENT" in glb.primitive(mesh)["attributes"]
        tan = glb.field(mesh, "TANGENT") if has_tangent else None
        for i in ids:
            x, y, z = pos[i]
            pos[i] = x, y, pivot + f32(f32(z - pivot) * f32(ratio))
            norm[i] = stretch_unit(norm[i], 1.0 / ratio)
            if tan is not None:
                tan[i] = stretch_unit(tan[i], ratio)
        pos.bounds()
        norm.refresh_declared()
        if tan is not None:
            tan.refresh_declared()
        total += len(ids)
    return total


OPERATIONS = {"courtyard": courtyard, "waterfront": waterfront, "stairs": stairs, "bay": bay}


def verify_accessors(glb):
    """Read all fields, including UV, colors, indices and unedited attributes."""
    positions = {p["attributes"]["POSITION"] for mesh in glb.doc["meshes"] for p in mesh["primitives"]}
    for i, meta in enumerate(glb.doc["accessors"]):
        for key, actual in Field(glb, i).limits().items():
            if key not in meta:
                require(i not in positions, f"POSITION[{i}] 缺少 {key}")
                continue
            declared = meta[key]
            if meta["componentType"] == 5126:
                declared = [f32(x) for x in declared]
            require(declared == actual, f"accessors[{i}].{key} 与二进制数据不符")


def rebuild(raw, recipe, *, from_previous=False):
    source_hash = hashlib.sha256(raw).hexdigest()
    operation = recipe["operation"]
    if from_previous:
        require(operation == "bay" and source_hash == recipe.get("previous_sha256"),
                f"旧成品 SHA-256 不匹配，实际 {source_hash}")
        model = Glb(raw)
        normals = {p["attributes"].get("NORMAL") for mesh in model.doc["meshes"] for p in mesh["primitives"]}
        for i in recipe["previous_normal_accessors"]:
            require(i in normals, f"访问器 {i} 并非法线")
            Field(model, i).refresh_declared()
    else:
        require(source_hash == recipe["source_sha256"], f"原始 SHA-256 不匹配，实际 {source_hash}")
        model = Glb(raw)
        verify_accessors(model)
        count = OPERATIONS[operation](model, recipe["parameters"])
        require(count == recipe["vertices"], f"选中 {count} 个顶点，预期 {recipe['vertices']}")
    result = model.encode(keep_json=(operation == "courtyard"))
    result_hash = hashlib.sha256(result).hexdigest()
    require(result_hash == recipe["output_sha256"], f"成品 SHA-256 不匹配，实际 {result_hash}")
    saved = Glb(result)
    verify_accessors(saved)
    if from_previous:
        require(memoryview(raw)[-len(saved.data):] == saved.data, "旧成品二进制块发生变化")
    return result


def compare_bytes(path, expected):
    """Compare the entire reference, including padding, signed zeros and trailing bytes."""
    data = memoryview(expected)
    step = 65536
    with path.open("rb") as stream:
        for offset in range(0, len(data), step):
            actual = stream.read(step)
            block = data[offset:offset + step]
            if actual != block:
                pos = next((i for i, pair in enumerate(zip(actual, block)) if pair[0] != pair[1]),
                           min(len(actual), len(block)))
                raise ValueError(f"{path.name} 逐字节比对失败，首处差异在 {offset + pos}")
        require(not stream.read(1), f"{path.name} 尾部多出数据")


def run(source, *, compare=None, out=None, recipes=RECIPES, from_previous=False):
    rules = json.loads(recipes.read_bytes())
    require(isinstance(rules, dict) and rules and
            all(Path(name).name == name and name.endswith(".glb") for name in rules),
            "规则只接受 GLB 文件名")
    require(not from_previous or not source.is_dir(), "旧成品修复仅接受单个凸窗文件")
    if source.is_dir():
        inputs = [source / name for name in rules]
    else:
        require(source.name in rules, "请指定规则中的原始 GLB，或含全部原件的目录")
        inputs = [source]
    if compare is not None and len(inputs) > 1:
        require(compare.is_dir(), "批量比对需要成品目录")
    if out is not None:
        require(not out.exists(), "输出目录已存在，请另选一个新目录")

    # Complete every requested check before creating the output directory.
    ready = {}
    for path in inputs:
        rule = rules[path.name]
        try:
            result = rebuild(path.read_bytes(), rule, from_previous=from_previous)
            if compare is not None:
                compare_bytes(compare / path.name if compare.is_dir() else compare, result)
        except ValueError as error:
            raise ValueError(f"{path.name} / {error}") from error
        if out is not None:
            ready[path.name] = result
        source_hash = rule["previous_sha256" if from_previous else "source_sha256"]
        change = "metadata only" if from_previous else f"{rule['vertices']} vertices"
        print(f"{path.name}  {change}  {len(result)} bytes  ALL ACCESSOR BOUNDS OK")
        print(f"  SHA-256 OK  {source_hash} -> {rule['output_sha256']}")
        if compare is not None:
            print("  BYTE MATCH")
    if out is not None:
        out.mkdir()
        for name, data in ready.items():
            dest = out / name
            with dest.open("xb") as stream:
                stream.write(data)
            compare_bytes(dest, data)
        print(f"WRITE + READBACK OK  {len(ready)}")
    else:
        print(f"VERIFY OK  {len(inputs)}  (no files written)")


def main(argv=None):
    parser = argparse.ArgumentParser(description="用自备原件复现四项局部修订，默认仅在内存中验证。")
    parser.add_argument("source", type=Path, help="一个原始 GLB，或平铺全部原件的目录")
    parser.add_argument("--compare", type=Path, help="逐字节核对本地成品文件或目录")
    parser.add_argument("--out", type=Path, help="通过校验后写入一个新目录，父目录需已存在")
    parser.add_argument("--from-previous", action="store_true", help="只更新旧版凸窗成品的法线范围")
    parser.add_argument("--recipes", default=RECIPES, type=Path, help="可选的自编规则 JSON")
    args = parser.parse_args(argv)
    try:
        run(args.source, compare=args.compare, out=args.out, recipes=args.recipes,
            from_previous=args.from_previous)
    except OSError as error:
        name = Path(error.filename).name if error.filename else "文件"
        parser.error(f"{name} / {error.strerror}")
    except (ValueError, KeyError, IndexError, TypeError, OverflowError, struct.error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
