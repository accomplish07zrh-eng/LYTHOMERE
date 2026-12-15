"""Offline tests. All mesh data below is a synthetic square tube and one loose triangle."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import math
import struct
import unittest

TOOLS = Path(__file__).resolve().parents[1] / "tools" / "brumere-arbor"


def load(name):
    spec = spec_from_file_location(name, TOOLS / (name + ".py"))
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


audit = load("audit")
a = audit.arbor
stems = load("stems")
PARAMS = dict(scale_y=0.75, offset_y=0.5, drift=[0.125, -0.25], sapling=1.0)
MATRIX = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 1, 3, 2, 1]


def tube(n=4):
    # The final vertex duplicates the first on each ring, like a UV seam.
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))
    points = [(x + j / 4, j - 0.5, z) for j in range(n) for x, z in corners]
    ix = []
    for j in range(n - 1):
        for i in range(4):
            k = j * 5 + i
            ix.extend((k, k + 5, k + 1, k + 1, k + 5, k + 6))
    ix.extend(range(len(points), len(points) + 3))
    points.extend(((3.0, 1.0, 0.0), (4.0, 1.0, 0.0), (3.0, 2.0, 0.0)))
    return points, ix


def synthetic():
    points, ix = tube()
    body = bytearray()
    fields, views = [], []

    def add(rows, kind, code):
        start = len(body)
        for row in rows:
            body.extend(struct.pack("<" + code, *row))
        views.append({"buffer": 0, "byteOffset": start, "byteLength": len(body) - start})
        fields.append(
            {
                "bufferView": len(fields),
                "componentType": 5123 if code == "H" else 5126,
                "count": len(rows),
                "type": kind,
                "min": list(map(min, zip(*rows))),
                "max": list(map(max, zip(*rows))),
            }
        )
        body.extend(bytes(-len(body) % 4))

    add(points, "VEC3", "3f")
    add([(1.0, 0.0, 0.0)] * len(points), "VEC3", "3f")
    add([(0.0, 1.0, 0.0, -1.0)] * len(points), "VEC4", "4f")
    add([(i / 32.0, 0.0) for i in range(len(points))], "VEC2", "2f")
    add([(i,) for i in ix], "SCALAR", "H")
    attrs = {"POSITION": 0, "NORMAL": 1, "TANGENT": 2, "TEXCOORD_0": 3}
    nodes = [{"children": [1, 2, 3, 4]}, {"name": "bark", "mesh": 0}]
    nodes.extend({"name": name, "matrix": MATRIX} for name in ("spray", "iron", "ground"))
    return a.pack(
        {
            "asset": {"version": "2.0"},
            "buffers": [{"byteLength": len(body)}],
            "bufferViews": views,
            "accessors": fields,
            "nodes": nodes,
            "meshes": [{"primitives": [{"indices": 4, "attributes": attrs}]}],
        },
        body,
    )


def example():
    raw = synthetic()
    mid = a.transform(raw, PARAMS)
    finished = a.transform(raw, dict(PARAMS, root_drop=0.333))
    rule = dict(
        PARAMS, root_drop=0.333, source=a.digest(raw), crown=a.digest(mid), target=a.digest(finished)
    )
    return raw, mid, finished, rule


class LedgerTests(unittest.TestCase):
    def test_registered_coverage_and_evidence(self):
        book = a.recipes()
        report = json.loads((TOOLS / "verification.json").read_bytes())
        self.assertEqual(a.evidence(), report)
        self.assertEqual(list(report["versions"].values()), ["e998837", "1bc4ddf", "f679091"])
        self.assertEqual(list(book["versions"].values()), list(report["versions"].values()))
        self.assertEqual(report["ledger_sha256"], dict(recipes=a.RECIPE_HASH, batches=a.BATCH_HASH))
        for name in a.STATES:
            table = a.tree_table(book, name)
            tiles = a.batch_table(name)
            related = a.related_table(name)
            self.assertEqual((len(table), len(tiles), len(related)), (182, 111, 5))
            self.assertEqual(a.summary(related), report["related_snapshots"][name]["sha256"])
            self.assertEqual(a.summary(table), report["models"]["snapshots"][name]["sha256"])
            self.assertEqual(a.summary(tiles), report["batch_snapshots"][name]["sha256"])
            for key, sha in {**table, **tiles}.items():
                self.assertEqual(key, Path(key).name)
                self.assertRegex(sha, "^[0-9a-f]{64}$")
        for step, total in [("crown", 143), ("roots", 72), ("final", 170)]:
            rows = a.select(book, step)
            outputs = {k: v["crown" if step == "crown" else "target"] for k, v in rows.items()}
            self.assertEqual(
                report["models"]["rebuilt"][step], dict(files=total, sha256=a.summary(outputs))
            )
            self.assertEqual(len(rows), total)
        self.assertEqual(len(set(a.select(book, "crown")) & set(a.select(book, "roots"))), 45)
        self.assertEqual(len(book["unchanged"]), 12)
        self.assertEqual(sum(report["recorded_ground"]["after"]["samples"]), 62360)
        self.assertEqual(report["models"]["geometry"]["roots"]["other_wood"], 0)
        for row in report["indexed_faces"]["final"]["stems"]["lod"]:
            self.assertEqual(
                (row["exact_trees"], row["triangles"], row["missing"], row["extra"]), (182, 7768, 0, 0)
            )

    def test_wrong_ledger(self):
        with self.assertRaisesRegex(ValueError, "unrecognized ledger"):
            a.read_ledger("recipes.json", "0" * 64)


class FitTests(unittest.TestCase):
    def test_weld_for_search_only(self):
        for n in (4, 5):
            points, ix = tube(n)
            rings, trunk = a.stem_rings(points, ix)
            self.assertEqual([len(r) for r in rings], [5] * n)
            self.assertEqual(trunk, set(range(5 * n)))
        with self.assertRaises(ValueError):
            a.stem_rings(*tube(3))

    def test_crown_and_foot(self):
        p, ix = tube()
        lifted, slope = a.fit_wood(p, ix, PARAMS)
        self.assertEqual(p[:10], lifted[:10])
        self.assertEqual(lifted[-3], (3.125, 1.25, -0.25))
        self.assertEqual(slope[5], (1.0, 1.0625, 1.0, 0.0625, -0.125))
        deep, corrected = a.fit_wood(p, ix, dict(PARAMS, root_drop=0.25))
        self.assertEqual(deep[5:], lifted[5:])
        self.assertEqual(corrected[10:], slope[10:])
        self.assertEqual((deep[0][1], corrected[0][1], corrected[5][1]), (-0.75, 1.25, 1.1875))
        self.assertEqual(a.leaf_matrix(MATRIX, PARAMS)[12:], [1.125, 2.75, 1.75, 1.0])

    def test_sapling_follows_inclined_axis(self):
        p, ix = tube()
        params = dict(scale_y=1.0, offset_y=0.0, drift=[0.0, 0.0], sapling=0.5)
        small, jac = a.fit_wood(p, ix, params)
        self.assertEqual(p[:-3], small[:-3])
        self.assertAlmostEqual(small[-3][0], (3.0 + 0.175) / 2.0)
        self.assertAlmostEqual(small[-3][2], -0.1)
        self.assertEqual(jac[-3], (0.5, 1.0, 0.5, 0.125, 0.0))
        self.assertEqual(a.leaf_matrix(MATRIX, params)[12:], [0.8, 3.0, 1.6, 1.0])

    def test_normal_tangent_and_handedness(self):
        n, t = a.frame_vectors((1.0, 0.0, 0.0), (0.0, 1.0, 0.0, -1.0), (0.4, 2.0, 0.7, -0.25, 0.5))
        self.assertAlmostEqual(math.hypot(*n), 1.0)
        self.assertAlmostEqual(math.hypot(*t[:3]), 1.0)
        self.assertAlmostEqual(sum(x * y for x, y in zip(n, t)), 0.0)
        self.assertEqual(t[3], -1.0)
        with self.assertRaises(ValueError):
            a.frame_vectors(n, t, (1.0, -1.0, 1.0, 0.0, 0.0))

    def test_malformed_geometry_rejected(self):
        with self.assertRaises(ValueError):
            a.unpack(synthetic()[:-1])
        with self.assertRaisesRegex(ValueError, "collapsed"):
            a.fit_wood(*tube(), dict(PARAMS, offset_y=-2.0))
        with self.assertRaises(ValueError):
            a.fit_wood(*tube(), dict(PARAMS, root_drop=-0.01))
        doc, body = a.unpack(synthetic())
        doc["bufferViews"][1]["byteStride"] = 16
        with self.assertRaises(ValueError):
            a.transform(a.pack(doc, body), PARAMS)
        tilted = MATRIX.copy()
        tilted[1] = 0.1
        with self.assertRaises(ValueError):
            a.leaf_matrix(tilted, PARAMS)

    def test_geometry_audit_and_binary_bounds(self):
        src, mid, dst, rule = example()
        self.assertEqual(a.rebuild(src, rule, "crown"), mid)
        self.assertEqual(a.rebuild(src, rule, "roots"), dst)
        self.assertEqual(a.rebuild(src, rule), dst)
        data = Counter()
        audit.compare_geometry("sample", mid, dst, "roots", data)
        self.assertEqual((data["root"], data["other_wood"], data["leaf_matrices"]), (5, 0, 0))
        self.assertEqual(a.unpack(dst)[0]["nodes"][3:], a.unpack(src)[0]["nodes"][3:])
        doc, body = a.unpack(dst)
        doc["accessors"][0]["min"][1] = -999
        with self.assertRaisesRegex(ValueError, "extrema"):
            audit.compare_geometry("sample", mid, a.pack(doc, body), "roots", Counter())
        doc, body = a.unpack(dst)
        body[doc["bufferViews"][3]["byteOffset"]] ^= 1
        with self.assertRaisesRegex(ValueError, "outside"):
            audit.compare_geometry("sample", mid, a.pack(doc, body), "roots", Counter())

    def test_input_and_output_sha_checks(self):
        src, mid, dst, rule = example()
        for wrong in (mid, dst, src[:-1]):
            with self.assertRaisesRegex(ValueError, "source SHA"):
                a.rebuild(wrong, rule, "roots")
        with self.assertRaisesRegex(ValueError, "rebuilt SHA"):
            a.rebuild(src, dict(rule, target="0" * 64))


class FileTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source, self.prior, self.compare, self.out = (
            self.root / n for n in ("initial", "middle", "final", "result")
        )
        src, mid, dst, rule = example()
        for directory, content in ((self.source, src), (self.prior, mid), (self.compare, dst)):
            directory.mkdir()
            (directory / "sample.glb").write_bytes(content)
        self.book = {"trees": {"sample.glb": rule}}

    def test_read_only_and_fresh_write(self):
        data = a.build(self.source, "roots", self.compare, prior=self.prior, book=self.book)
        self.assertFalse(self.out.exists())
        saved = a.build(
            self.source / "sample.glb", "final", self.compare / "sample.glb", self.out, book=self.book
        )
        self.assertEqual(data, saved)
        self.assertEqual(
            (self.out / "sample.glb").read_bytes(), (self.compare / "sample.glb").read_bytes()
        )
        self.assertEqual((self.source / "sample.glb").read_bytes(), synthetic())
        self.assertEqual(a.inspect_folder(self.out, saved, True), a.summary(saved))
        with self.assertRaisesRegex(ValueError, "new output"):
            a.build(self.source, out=self.out, book=self.book)
        with self.assertRaisesRegex(ValueError, "separate"):
            a.build(self.source, out=self.source / "nested", book=self.book)

    def test_failure_before_write(self):
        (self.prior / "sample.glb").write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "pre-root"):
            a.build(self.source, "roots", self.compare, self.out, self.prior, book=self.book)
        with self.assertRaisesRegex(ValueError, "comparison failed"):
            a.build(self.source, "final", self.prior, self.out, book=self.book)
        self.book["trees"]["second.glb"] = self.book["trees"]["sample.glb"]
        (self.source / "second.glb").write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "source SHA"):
            a.build(self.source, out=self.out, book=self.book)
        self.assertFalse(self.out.exists())

    def test_import_count_and_bidirectional_distances(self):
        path = self.root / "imports.csv"
        header = "tree,authored,imported,max_import_to_authored,max_authored_to_import\n"
        rows = "".join(
            "trees/" + k[:-4] + ",4,4,.0001,.0002\n" for k in a.tree_table(a.recipes(), "final")
        )
        path.write_text(header + rows, encoding="utf8")
        result = audit.verify_import(path)
        self.assertEqual(result["vertices_each"], 728)
        self.assertEqual(result["max_error_m"]["max_authored_to_import"], 0.0002)
        path.write_text(header + rows.replace(",4,4,", ",4,3,", 1), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "vertex count"):
            audit.verify_import(path)

    def test_ground_coverage_and_limits(self):
        self.assertEqual(
            audit.derive_drops({"low": -0.0121, "edge": -0.012, "high": 0.0231}),
            {"edge": 0.024, "high": 0.06},
        )
        path = self.root / "sample.csv"
        text = "tree,lod,hit,gap\n" + "".join(f"trees/demo,{i},1,-0.01\n" for i in range(4))
        path.write_text(text, encoding="utf8")
        stats, peaks = audit.survey(path, ["demo.glb"])
        self.assertEqual(stats["trees_with_gap"], [0] * 4)
        self.assertEqual(peaks, {"demo.glb": -0.01})
        for broken in (text.replace(",1,1,", ",2,1,"), text.replace(",1,-", ",-100,-")):
            path.write_text(broken, encoding="utf8")
            with self.assertRaises(ValueError):
                audit.survey(path, ["demo.glb"])


class TileTests(unittest.TestCase):
    def test_indexed_faces_multiplicity_and_tolerance(self):
        p, ix = tube()
        triangles = [tuple(p[i] for i in ix[j : j + 3]) for j in range(0, len(ix), 3)]
        index = stems.StemIndex()
        index.add("test", (0.0, 0.0, 0.0), synthetic())
        self.assertEqual(sum(index.triangles.values()), 24)
        self.assertEqual(index.match(triangles), index.triangles)
        self.assertEqual(index.match([t[::-1] for t in triangles]), index.triangles)
        missing = index.triangles - index.match(triangles[1:])
        extra = index.match(triangles + [triangles[0]]) - index.triangles
        self.assertEqual((sum(missing.values()), sum(extra.values())), (1, 1))
        self.assertIsNotNone(index.nearest((-1.0002, -0.5, -1.0)))
        self.assertIsNone(index.nearest((-1.0003, -0.5, -1.0)))
        wood = stems.StemIndex(True)
        wood.add("test", (0.0, 0.0, 0.0), synthetic())
        self.assertEqual(sum(wood.match(triangles).values()), 25)

    def test_no_script_execution_or_mixed_snapshot(self):
        line = "1,0,0,0,0,1,0,0,0,0,1,0,3,4,5,1, # 0 trees/demo"
        self.assertEqual(stems.origins("ignore this line\n" + line), {"demo.glb": [3.0, 4.0, 5.0]})
        with self.assertRaises(ValueError):
            stems.origins("2" + line[1:])
        with self.assertRaisesRegex(ValueError, "registered version"):
            stems.scan(lambda path: b"wrong", "final")


if __name__ == "__main__":
    unittest.main()
