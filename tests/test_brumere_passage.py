"""In-memory and local synthetic tests. No game or original asset is required."""

import contextlib
import hashlib
import importlib.util
import io
import json
import math
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest


HERE = Path(__file__).resolve().parent
TOOL = HERE.parent / "tools/brumere-passage/passage.py"
SPEC = importlib.util.spec_from_file_location("passage", TOOL)
P = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(P)


def fixture(points, normals=(), tangents=(), indices=()):
    """Small independent GLB writer. Pad each row to test stride and offset handling."""
    data = bytearray()
    fields, views, attrs = [], [], {}
    primitive = {"attributes": attrs}
    for name, rows, kind in (("POSITION", points, "3f"), ("NORMAL", normals, "3f"),
                             ("TANGENT", tangents, "4f"), ("indices", indices, "3H")):
        if not rows:
            continue
        offset = len(data)
        if name == "indices":
            primitive["indices"] = len(fields)
            for row in rows:
                data.extend(struct.pack("<3H", *row))
            views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(data) - offset})
            fields.append({"bufferView": len(fields), "type": "SCALAR", "componentType": 5123,
                           "count": 3 * len(rows)})
        else:
            attrs[name] = len(fields)
            for row in rows:
                data.extend(b"TEST")
                data.extend(struct.pack("<" + kind, *row))
            views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(data) - offset,
                          "byteStride": 4 + struct.calcsize("<" + kind)})
            fields.append({"bufferView": len(fields), "type": "VEC" + kind[0], "componentType": 5126,
                           "byteOffset": 4, "count": len(rows), "min": list(map(min, zip(*rows))),
                           "max": list(map(max, zip(*rows)))})
    doc = {"asset": {"version": "2.0"}, "buffers": [{"byteLength": len(data)}],
           "accessors": fields, "bufferViews": views, "meshes": [{"primitives": [primitive]}]}
    meta = json.dumps(doc, separators=(",", ":")).encode()
    meta += b" " * (-len(meta) % 4)
    data.extend(b"\0" * (-len(data) % 4))
    return (struct.pack("<4sIII4s", b"glTF", 2, 28 + len(meta) + len(data), len(meta), b"JSON")
            + meta + struct.pack("<I4s", len(data), b"BIN\0") + data)


def demo():
    old = fixture([(0., 0., 0.), (4., 2., 0.), (0., 2., 1.)])
    new = fixture([(0., 0., 0.), (3.5, 2., 0.), (0., 2., 1.)])
    rule = {"operation": "waterfront", "vertices": 1, "parameters": {
        "mesh": 0, "edge_tolerance": 0.01, "y_range": [1, 3], "offset_x": -0.5},
        "source_sha256": hashlib.sha256(old).hexdigest(), "output_sha256": hashlib.sha256(new).hexdigest()}
    return old, new, rule


class PassageMath(unittest.TestCase):
    def test_courtyard_moving_edge_only(self):
        points = [(1., 2., 0.), (1., 3., 0.), (2., 2., 0.), (4., 1., 0.), (0., 0., 2.), (0., 0., -2.)]
        raw = fixture(points)
        g = P.Glb(raw)
        mask = {"axis_xz": [0., 1.], "projection_range": [-.1, .1], "min_y": 1.5,
                "x_range": [0., 3.], "offset": .25, "mesh_counts": {"0": 3}}
        self.assertEqual(P.courtyard(g, mask), 3)
        expected = [(x, y, .25) for x, y, _ in points[:3]] + points[3:]
        self.assertEqual(g.encode(keep_json=True), fixture(expected))

    def test_waterfront_reference_bytes_and_bounds(self):
        old, new, rule = demo()
        self.assertEqual(P.rebuild(old, rule), new)
        self.assertEqual(P.Glb(new).field(0, "POSITION").meta["max"][0], 3.5)

    def test_bay_keeps_partial_parts_and_seams(self):
        # Two faces meet at identical positions with different vertex indices.
        points = [(0., 0., 2.), (.5, 0., 2.), (0., .5, 2.),
                  (0., .5, 2.), (4., 0., 2.), (.1, .8, 2.),
                  (0., 0., 3.), (.5, 0., 3.), (0., .5, 3.)]
        normals = [(.6, 0., .8)] * 9
        tangents = [(.8, 0., -.6, -1.)] * 9
        faces = [(0, 1, 2), (3, 4, 5), (6, 7, 8)]
        raw = fixture(points, normals, tangents, faces)
        g = P.Glb(raw)
        p = {"x_range": [-1., 1.], "y_range": [-1., 1.], "min_z": 1., "pivot_z": 2., "depth_ratio": .5}
        self.assertEqual(P.bay(g, p), 3)
        self.assertEqual(list(g.triangles(0)), faces)
        original = P.Glb(raw)
        for key in ("POSITION", "NORMAL", "TANGENT"):
            self.assertEqual(list(g.field(0, key))[:6], list(original.field(0, key))[:6])
        self.assertEqual(g.field(0, "POSITION")[6][2], 2.5)
        n, t = g.field(0, "NORMAL")[6], g.field(0, "TANGENT")[6]
        self.assertAlmostEqual(math.hypot(*n), 1.)
        self.assertAlmostEqual(math.hypot(*t[:3]), 1.)
        self.assertAlmostEqual(sum(x*y for x, y in zip(n, t)), 0.)
        self.assertEqual(t[3], -1.)
        self.assertGreater(n[2], .8)
        saved = P.Glb(g.encode())
        P.verify_accessors(saved)
        for label in ("POSITION", "NORMAL", "TANGENT"):
            field = saved.field(0, label)
            for key, agg in (("min", min), ("max", max)):
                expected = [agg(col) for col in zip(*field)]
                self.assertEqual(field.meta[key], expected)

    def test_refresh_preserves_optional_bounds_integer_tokens_and_payload(self):
        g = P.Glb(fixture([(0., 1., 2.)], [(1., 0., -9e-9)]))
        n = g.field(0, "NORMAL")
        n.meta["min"] = [1, 0, -4e-9]
        del n.meta["max"]
        before = bytes(g.data)
        with self.assertRaisesRegex(ValueError, r"accessors\[1\].min"):
            P.verify_accessors(g)
        n.refresh_declared()
        P.verify_accessors(g)
        self.assertIs(type(n.meta["min"][0]), int)
        self.assertIs(type(n.meta["min"][1]), int)
        self.assertEqual(n.meta["min"][2], P.f32(-9e-9))
        self.assertNotIn("max", n.meta)
        self.assertEqual(bytes(g.data), before)

    def test_previous_path_edits_json_once_only(self):
        g = P.Glb(fixture([(0., 0., 0.)]*3, [(0., 0., 1.)]*3, indices=[(0, 1, 2)]))
        good = g.encode()
        g.field(0, "NORMAL").meta["min"][2] = .25
        old = g.encode()
        rule = {"operation": "bay", "previous_sha256": hashlib.sha256(old).hexdigest(),
                "output_sha256": hashlib.sha256(good).hexdigest(), "previous_normal_accessors": [1]}
        self.assertEqual(P.rebuild(old, rule, from_previous=True), good)
        self.assertEqual(P.Glb(good).data, P.Glb(old).data)
        for wrong in (good, old[:-1] + b"!", old[:10]):
            with self.assertRaisesRegex(ValueError, "旧成品 SHA-256"):
                P.rebuild(wrong, rule, from_previous=True)
        with self.assertRaisesRegex(ValueError, "并非法线"):
            P.rebuild(old, dict(rule, previous_normal_accessors=[0]), from_previous=True)
        with self.assertRaisesRegex(ValueError, "成品 SHA-256"):
            P.rebuild(old, dict(rule, output_sha256="0"*64), from_previous=True)
        with TemporaryDirectory(dir=HERE) as tmp, contextlib.redirect_stdout(io.StringIO()):
            root = Path(tmp)
            source, rules, out = root/"example.glb", root/"rules.json", root/"fixed"
            source.write_bytes(old)
            rules.write_text(json.dumps({source.name: rule}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "仅接受单个"):
                P.run(root, recipes=rules, from_previous=True)
            P.main([str(source), "--recipes", str(rules), "--from-previous", "--out", str(out)])
            self.assertEqual((out / source.name).read_bytes(), good)
            self.assertEqual(source.read_bytes(), old)

    def test_unedited_accessors_and_position_bounds_are_checked(self):
        g = P.Glb(fixture([(0., 0., 0.)]*3, indices=[(0, 1, 2)]))
        idx = g.doc["accessors"][1]
        idx["max"] = [1]
        with self.assertRaisesRegex(ValueError, r"accessors\[1\].max"):
            P.verify_accessors(g)
        idx["max"] = [2]
        P.verify_accessors(g)
        del g.field(0, "POSITION").meta["min"]
        with self.assertRaisesRegex(ValueError, "缺少 min"):
            P.verify_accessors(g)

    def test_float32_rounding_and_invalid_components(self):
        g = P.Glb(fixture([(.1, .2, .3)]))
        P.verify_accessors(g)
        g.field(0, "POSITION")[0] = (0., float("nan"), 1.)
        with self.assertRaisesRegex(ValueError, "非有限数"):
            P.verify_accessors(g)

    def test_stairs_preserve_eight_corners_and_handedness(self):
        cube = [(x, y, z) for x in (-1., 1.) for y in (-1., 1.) for z in (-1., 1.)]
        g = P.Glb(fixture(cube*12, [(0., 0., -1.)]*96, [(1., 0., 0., -1.)]*96))
        p = {"mesh": 0, "first_vertex": 0, "steps": 2, "origin_from_first_box": [0., 0., 0.],
             "yaw_cos_sin": [0., 1.], "half_width": 1., "widen_per_step": .25, "run": .5, "drop": .25,
             "riser": {"center_yz": [-.125, 0.], "half_size_yz": [.125, .125]},
             "cap": {"center_yz": [0., 0.], "half_size_yz": [.03125, .25]}}
        self.assertEqual(P.stairs(g, p), 96)
        pos = list(g.field(0, "POSITION"))
        for i in range(0, len(pos), 24):
            self.assertEqual(len(set(pos[i:i+24])), 8)
        self.assertEqual(P.center(pos[48:72]), (.5, -.375, 0.))
        self.assertEqual(g.field(0, "NORMAL")[0], (-1., 0., 0.))
        self.assertEqual(g.field(0, "TANGENT")[0], (0., 0., -1., -1.))
        self.assertEqual(g.field(0, "POSITION").meta["max"][2], 1.25)


class PassageChecks(unittest.TestCase):
    def test_rules_have_four_distinct_digest_pairs(self):
        rules = json.loads(P.RECIPES.read_bytes())
        self.assertEqual(len(rules), 4)
        self.assertEqual({row["operation"] for row in rules.values()}, set(P.OPERATIONS))
        locks = [row[k] for row in rules.values() for k in ("source_sha256", "output_sha256")]
        bay = rules["lot-28-bay.glb"]
        self.assertEqual(bay["previous_normal_accessors"], [61, 66])
        locks.append(bay["previous_sha256"])
        self.assertEqual(len(set(locks)), 9)
        for digest in locks:
            self.assertRegex(digest, r"^[a-f0-9]{64}$")
        self.assertEqual(sum(row["vertices"] for row in rules.values()), 4815)

    def test_hashes_and_vertex_counts_are_enforced(self):
        old, new, rule = demo()
        for source in (b"corrupt", new, old[:-1] + b"!"):
            with self.assertRaisesRegex(ValueError, "原始 SHA-256"):
                P.rebuild(source, rule)
        with self.assertRaisesRegex(ValueError, "顶点"):
            P.rebuild(old, dict(rule, vertices=4))
        rule["parameters"]["offset_x"] *= 2
        with self.assertRaisesRegex(ValueError, "成品 SHA-256"):
            P.rebuild(old, rule)

    def test_container_validation(self):
        raw, _, _ = demo()
        for damaged in (raw[:-1], b"bad" + raw[3:], raw.replace(b"BIN\0", b"bad!")):
            with self.assertRaises(ValueError):
                P.Glb(damaged)

    def test_reference_checks_bytes_and_length_at_chunk_boundary(self):
        with TemporaryDirectory(dir=HERE) as work:
            path = Path(work) / "sample.glb"
            raw = b"a" * 65536
            path.write_bytes(raw)
            P.compare_bytes(path, raw)
            for other in (b"", raw + b"b", raw[:-1], raw[:16384] + b"b" + raw[16385:]):
                with self.assertRaises(ValueError):
                    P.compare_bytes(path, other)
                path.write_bytes(other)
                with self.assertRaises(ValueError):
                    P.compare_bytes(path, raw)
                path.write_bytes(raw)

    def test_cli_batch_preflight_no_overwrite_and_readback(self):
        old, new, rule = demo()
        with TemporaryDirectory(dir=HERE) as work, contextlib.redirect_stdout(io.StringIO()):
            root = Path(work)
            source, ref, out = root / "originals", root / "reference", root / "result"
            source.mkdir()
            ref.mkdir()
            spec = root / "rules.json"
            names = ("one.glb", "two.glb")
            spec.write_text(json.dumps(dict.fromkeys(names, rule)), encoding="utf-8")
            for name in names:
                (source / name).write_bytes(old)
                (ref / name).write_bytes(new)
            P.main([str(source / names[0]), "--compare", str(ref / names[0]), "--recipes", str(spec)])
            self.assertEqual(set(root.iterdir()), {source, ref, spec})
            (source / names[1]).write_bytes(new)
            with self.assertRaisesRegex(ValueError, "原始 SHA-256"):
                P.run(source, recipes=spec, out=out)
            self.assertFalse(out.exists())
            (source / names[1]).write_bytes(old)
            (ref / names[1]).write_bytes(new[:-1])
            with self.assertRaisesRegex(ValueError, "逐字节"):
                P.run(source, compare=ref, recipes=spec, out=out)
            self.assertFalse(out.exists())
            (ref / names[1]).write_bytes(new)
            P.main([str(source), "--compare", str(ref), "--out", str(out), "--recipes", str(spec)])
            with self.assertRaisesRegex(ValueError, "已存在"):
                P.run(source, recipes=spec, out=out)
            self.assertEqual({p.name for p in out.iterdir()}, set(names))
            for name in names:
                self.assertEqual((out / name).read_bytes(), new)
                self.assertEqual((source / name).read_bytes(), old)
                self.assertEqual((ref / name).read_bytes(), new)


if __name__ == "__main__":
    unittest.main()
