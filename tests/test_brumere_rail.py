"""Asset-free regression tests. No engine, external packages or scratch files."""
import hashlib
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'tools' / 'brumere-rail'
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
from awning.art import directions, dot, frame, mul, unit
from awning.metadata import patch_metadata
from awning.select_points import measure_faces, resolve_faces
from awning.workspace import res_file
from locks import MAN, MAP, Release, fold, locked, sha, verify_files
from rail.build import edit_metadata
from rail.storage import grade, read_table
from rebuild import destination


class ReleaseTests(unittest.TestCase):
    def test_split_matches_full(self):
        all_files = Release()
        a, r = Release('awning'), Release('rail')
        self.assertEqual((len(a.base), len(r.base), len(all_files.base)), (364, 41, 368))
        self.assertEqual((len(a.patch), len(r.patch), len(all_files.patch)), (39, 34, 59))
        self.assertEqual(a.patch | r.patch, all_files.patch)
        self.assertEqual(a.installed | r.installed, all_files.installed)
        self.assertEqual(all_files.base | all_files.patch, all_files.installed)
        for key, digest in r.base.items():
            self.assertEqual((all_files.base | a.patch)[key], digest)
        self.assertEqual(len(set(a.patch) & set(r.patch)), 14)
        self.assertEqual(sum(k.endswith('.res') for k in all_files.patch), 47)

    def test_skipped_or_repeated_layer_rejected(self):
        state = Release().base.copy()
        garden, bridge, seats = (locked('locks/' + s + '.json') for s in ('garden246', 'bridge', 'seats'))
        with self.assertRaises(ValueError):
            fold(state, bridge)
        fold(state, garden)
        with self.assertRaises(ValueError):
            fold(state, seats)
        fold(state, bridge)
        fold(state, seats)
        with self.assertRaises(ValueError):
            fold(state, seats)
        self.assertEqual(state[MAN], Release().installed[MAN])
        self.assertEqual(state[MAP], Release().installed[MAP])

    def test_two_bridge_outputs_survive(self):
        r = Release('rail')
        self.assertEqual(set(r.layers['bridge']) - set(r.layers['seats']),
                         {f'baked/tile_1_0_lod{n}.res' for n in (2, 3)})
        self.assertNotEqual(r.base | r.layers['seats'], r.installed)
        self.assertNotEqual(r.base | r.layers['seats'] | r.layers['bridge'], r.installed)

    def test_duplicate_or_escaping_target_rejected(self):
        state = {MAP: 'a' * 64}
        row = dict(path=MAP, before=state[MAP], after='b' * 64)
        with self.assertRaises(ValueError):
            fold(state, [row, row])
        with self.assertRaises(ValueError):
            fold(state, [dict(row, path='../foreign')])
        self.assertEqual(state, {MAP: 'a' * 64})
        with self.assertRaises(ValueError):
            res_file('res://assets/world/baked/../file.res')

    def test_destination_is_disjoint(self):
        world = ROOT.parent.parent.parent / 'example-input'
        for out in (world / 'scratch', world, ROOT / 'scratch', ROOT.parent, ROOT.parent.parent.parent):
            with self.assertRaises(ValueError):
                destination(world, out)

    def test_read_only_verifier_requires_exact_set_and_bytes(self):
        folder = ROOT / 'locks'
        expected = {p.name: sha(p) for p in folder.glob('*.json')}
        verify_files(folder, expected)
        with self.assertRaises(ValueError):
            verify_files(folder, dict(expected, **{'bridge.json': hashlib.sha256(b'wrong').hexdigest()}))
        del expected['bridge.json']
        with self.assertRaises(ValueError):
            verify_files(folder, expected)


class GeometryTests(unittest.TestCase):
    def test_shear_normal_and_handedness(self):
        basis = ((1.3, .25, .1), (0, .9, 0), (.1, 0, 1.2))
        jac = ((1, 0, 0), (0, .85, -.2), (0, .25, 1.2))
        change, normal = frame(basis, jac)
        v = (.2, 1, 3)
        self.assertLess(math.dist(mul(change, mul(basis, v)), mul(basis, mul(jac, v))), 1e-12)
        n, t = directions(change, normal, (0, 1, 0), (1, 0, 0, -1))
        self.assertLess(abs(dot(n, t)), 1e-12)
        self.assertLess(math.dist(n, unit(n)), 1e-12)
        self.assertEqual(t[3], -1)

    def test_collapsed_or_flipped_face(self):
        tri = [[3, 1, 2, 3, 0, 0, 0, 1, 0, 0, 0, 1, 0]]
        self.assertEqual(measure_faces(tri, {3: {'p': (0, 2, 0)}}), [(.5, 1., 1.)])
        for point in ((0, 0, 0), (0, -1, 0)):
            with self.assertRaises(ValueError):
                measure_faces(tri, {3: {'p': point}})

    def test_split_corners_need_unique_triangle(self):
        tri = [[7, 4, 5, 6, 0, 0, 0, 1, 0, 0, 0, 1, 0]]
        refs = [{'action': 'test/eave_front'}] * 2
        face = (8, (0, 1, None), ((0, 0, 0), (1, 0, 0), (0, 1, 0)))
        args = (tri, {4: {0}, 5: {1}}, refs)
        self.assertEqual(resolve_faces(*args, {0: [face]})[0], {4: 0, 5: 1})
        with self.assertRaises(ValueError):
            resolve_faces(*args, {0: [face, face]})

    def test_grade_is_data_only(self):
        header = 'static func rail_y(x) -> float:\n    return '
        self.assertEqual(grade(header + '1.25 + 0.03 * x\n'), (1.25, .03))
        with self.assertRaises(ValueError):
            grade(header + 'get_value() + 0.03 * x\n')


class MetadataTests(unittest.TestCase):
    def setUp(self):
        tile = dict(key='tile_0_0', bytes=100, path='res://assets/world/baked/tile_0_0.res')
        m = dict(total_bytes=350, total_triangles=80, tiles=[tile])
        for level, count in enumerate((80, 60, 40, 20)):
            tile[f'lod{level}_tris'] = m[f'static_lod{level}_triangles'] = count
        self.man = (json.dumps(m) + '\n').encode()
        self.rail = ('const TABLE := {\n\t"tile_0_0": [101, 24, [\n' + '\t\t[],\n' * 8 + '\t]],\n}\n').encode()

    def test_awning_updates_only_bytes_and_fingerprint(self):
        row = dict(file='tile_0_0.res', state='old', level=0, bytes_before=100, bytes_after=102,
                   bounds_changed=False, hash_before=101, hash_after=103, surface_vertices=24, protected=0)
        m, t, info = patch_metadata(self.man, self.rail, [row])
        self.assertEqual(m, self.man.replace(b'350', b'352').replace(b'100', b'102'))
        self.assertEqual(t, self.rail.replace(b'101', b'103'))
        self.assertEqual(info['delta'], 2)
        with self.assertRaises(ValueError):
            patch_metadata(self.man, self.rail, [dict(row, hash_before=100)])

    def test_rail_totals_and_stale_table(self):
        groups = [[2], [], [], [], [], [], [], [1]]
        change = dict(key='tile_0_0', tile='tile_0_0', level=0, old_size=100, after_size=120,
                      added=12, removed=0, old_tris=80, after_sha='test', new_count=48, groups=groups)
        row = dict(before=101, after=109, n0=24, n1=48, tris0=80, tris1=92)
        m, t, detail = edit_metadata(self.man, self.rail, [change], {'tile_0_0': row})
        self.assertEqual(read_table(t.decode())['tile_0_0'], [109, 48, groups])
        self.assertEqual(json.loads(m)['total_triangles'], 92)
        self.assertEqual(detail['triangle_delta'], [12, 0, 0, 0])
        with self.assertRaises(ValueError):
            edit_metadata(self.man, self.rail, [change], {'tile_0_0': dict(row, before=400)})


if __name__ == '__main__':
    unittest.main()
