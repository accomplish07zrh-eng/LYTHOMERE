"""Run from the work directory with python -B -I -S check.py."""
from collections import Counter, defaultdict
from itertools import combinations
import json
from math import isfinite, hypot
from pathlib import Path
import sys
from struct import unpack_from
from xml.etree import ElementTree
import zlib

if not __debug__:
    raise SystemExit('Checks need assertions. Omit optimisation flags.')
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rebuild
from readback import read_glb

ROOT = rebuild.ROOT
# Envelope references in mm. In particular, keep the pivot of the asymmetric
# shutter on the opening and the pivot of the impost on the upright.
SIZES = {
    'casement': (1010, 1248, 112), 'shutter': (1217, 1248, 112),
    'gable-vent': (608, 480.5, 71), 'eave-stay': (137, 259, 532),
    'ridge-finial': (338.619, 459.832, 338.619), 'clock-ring': (1266, 1266, 79),
    'station-arch': (4550, 1703, 108), 'enamel-star': (496, 496, 87),
    'signal-window': (2068, 1305, 126), 'canopy-fan': (2838.037, 492.932, 127.5),
    'platform-sign': (2115, 465, 68), 'portal-tablet': (816, 229, 91),
    'bridge-key': (494, 310, 156), 'bridge-impost': (1790, 845, 116),
    'girder-strap': (243, 400.5, 90), 'sleeper-clip': (116, 35, 122),
}


def sub(a, b):
    return a[0]-b[0], a[1]-b[1], a[2]-b[2]


def dot(a, b):
    return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y*w-z*v, z*u-x*w, x*v-y*u


def through(p, q, a, b, c):
    """Does segment pq cross the triangle abc? All joints have a real rebate."""
    d, u, v = sub(q, p), sub(b, a), sub(c, a)
    h = cross(d, v)
    det = dot(u, h)
    if abs(det) < 1.e-13:
        return False
    s = sub(p, a)
    i = dot(s, h) / det
    if not 0 <= i <= 1:
        return False
    r = cross(s, u)
    j = dot(d, r) / det
    return 0 <= j <= 1-i and 0 <= dot(v, r) / det <= 1


def shells(name, points, normals, indices):
    # Weld hard normals by position for topology checks, without editing files.
    edges, graph, faces = Counter(), defaultdict(set), []
    for tri in indices:
        a, b, c = (points[i] for i in tri)
        axis = cross(sub(b, a), sub(c, a))
        area = hypot(*axis)
        assert area > 1.e-10, (name, 'zero area', tri)
        assert all(abs(dot(axis, normals[i])/area-1) < 1.e-5 for i in tri), (name, 'winding')
        for x, y in [(a, b), (b, c), (c, a)]:
            edges[x, y] += 1
            graph[x].add(y)
        faces.append((a, b, c))
    assert all(n == 1 and edges[b, a] == 1 for (a, b), n in edges.items()), (name, 'seam')
    result = []
    while graph:
        todo, group = {next(iter(graph))}, set()
        while todo:
            a = todo.pop()
            group.add(a)
            todo.update(graph.pop(a) - group)
        skin = [t for t in faces if t[0] in group]
        assert sum(dot(a, cross(b, c)) for a, b, c in skin) > 0, (name, 'inward shell')
        result.append((group, skin))
    return result


def bounds(points):
    return [(min(axis), max(axis)) for axis in zip(*points)]


def apart(u, v):
    return any(a > d or c > b for (a, b), (c, d) in zip(u, v))


def intersect(a, b):
    if apart(bounds(a[0]), bounds(b[0])):
        return False
    for src, dst in ((a, b), (b, a)):
        for p, q, r in src[1]:
            for x, y in ((p, q), (q, r), (r, p)):
                if x < y and any(through(x, y, *face) for face in dst[1]):
                    return True
    return False


def seat(name, pivot, pieces):
    # An independently mounted shutter also reaches the wall. For the truss,
    # start at the horizontal bottom chord instead of a backing surface.
    if pivot == 'chord':
        anchored = {i for i, (pts, _) in enumerate(pieces)
                    if any(x > 1.4 and z < -.045 for x, y, z in pts)}
    else:
        axis = 1 if pivot == 'base' else 2
        anchored = {i for i, (pts, _) in enumerate(pieces)
                    if min(p[axis] for p in pts) == 0}
    free = set(range(len(pieces))) - anchored
    while free:
        found = {i for i in free if any(intersect(pieces[i], pieces[j]) for j in anchored)}
        assert found, (name, 'unseated solid', free)
        free -= found
        anchored.update(found)


def check_models():
    for filename, raw in rebuild.models():
        actual = (ROOT / filename).read_bytes()
        if filename.endswith('.json'):
            assert json.loads(actual) == json.loads(raw), filename
        else:
            assert actual == raw, (filename, 'out of date')
    inventory = json.loads((ROOT / 'exports/inventory.json').read_bytes())
    assert [p['id'] for p in inventory['parts']] == list(SIZES)
    assembly = list(read_glb((ROOT / inventory['assembly']['file']).read_bytes()))
    assert len(assembly) == len(SIZES)
    placed, solids, count = [], 0, 0
    for item, exhibit in zip(inventory['parts'], assembly):
        name = item['id']
        model, = read_glb((ROOT / item['file']).read_bytes())
        node, points, normals, colours, faces = model
        assert node == {'name': name, 'mesh': 0, 'extras': {'pivot': item['pivot']}}
        assert exhibit[0]['name'] == name and exhibit[1:] == model[1:], name
        assert all(isfinite(v) for p in points for v in p)
        assert all(abs(hypot(*n)-1) < 1.e-6 for n in normals)
        assert all(c[3] == 65535 for c in colours) and len(set(colours)) > 1
        assert len(faces) == item['triangles'] and len(points) == item['vertices']
        assert all(abs((hi-lo)*1000-size) < .002 for (lo, hi), size in
                   zip(bounds(points), SIZES[name])), (name, 'dimensions')
        if name == 'clock-ring':
            assert all(hypot(x, y) > .5809 for x, y, z in points)
        if name == 'shutter':
            assert item['minMM'][0] == -505 and item['maxMM'][0] == 712
        if name == 'bridge-impost':
            assert item['minMM'][0] == -1281 and item['maxMM'][0] == 509
        pieces = shells(name, points, normals, faces)
        seat(name, item['pivot'], pieces)
        solids += len(pieces)
        count += len(faces)
        offset = exhibit[0]['translation']
        placed.append([(a+t, b+t) for (a, b), t in zip(bounds(points), offset)])
    assert all(apart(u, v) for u, v in combinations(placed, 2)), 'display overlap'
    assert count == inventory['assembly']['triangles']
    print(f'PASS | {len(assembly)} parts, {solids} closed and seated solids, {count} triangles')
    print('PASS | GLB rebuild, millimetres, colour, winding, normals, unscaled display')


def png_rows(data):
    assert data[:8] == b'\x89PNG\r\n\x1a\n'
    offset, chunks = 8, {}
    while offset < len(data):
        size, tag = unpack_from('>I4s', data, offset)
        payload = data[offset+8:offset+8+size]
        assert zlib.crc32(tag+payload) == unpack_from('>I', data, offset+8+size)[0]
        assert tag not in chunks
        chunks[tag] = payload
        offset += 12+size
    assert offset == len(data) and list(chunks) == [b'IHDR', b'sRGB', b'IDAT', b'IEND']
    assert chunks[b'sRGB'] == b'\0' and chunks[b'IEND'] == b''
    assert unpack_from('>2I5B', chunks[b'IHDR']) == (1400, 1260, 8, 2, 0, 0, 0)
    rows = zlib.decompress(chunks[b'IDAT'])
    assert len(rows) == 1260*4201 and not any(rows[::4201])
    return rows


def check_package():
    asset = json.loads((ROOT / 'asset.json').read_bytes())
    assert asset['id'] == 'brumere-river-joinery'
    assert asset['units'] == 'metres' and asset['upAxis'] == '+Y'
    assert asset['rights']['status'] and asset['provenance']['source']
    paths = set(asset['files'].values()) | {asset['preview'], 'asset.json'}
    for file in paths:
        path = (ROOT / file).resolve()
        assert path.is_relative_to(ROOT) and path.is_file() and path.stat().st_size
        assert path.relative_to(ROOT).as_posix() == file
    for name in SIZES:
        assert asset['files'][name] == f'exports/{name}.glb'
    for folder in ['exports', 'plates']:
        found = {path.relative_to(ROOT).as_posix() for path in (ROOT / folder).iterdir()}
        assert found == {path for path in paths if path.startswith(folder+'/')}
    svg = ElementTree.parse(ROOT / asset['files']['elevations']).getroot()
    ids = [e.attrib['id'] for e in svg.iter() if 'id' in e.attrib]
    assert len(set(ids)) == len(ids) and set(SIZES) <= set(ids)
    visible = [e.get('href', '') for e in svg]
    for name in SIZES:
        assert visible.count('#'+name) == 1, name
    for elem in svg.iter():
        tag = elem.tag.split('}')[-1]
        assert tag in {'svg', 'g', 'defs', 'title', 'desc', 'style', 'path', 'rect',
                       'linearGradient', 'stop', 'use', 'tspan', 'text'}
        if tag == 'use':
            assert elem.get('href') in {'#'+item for item in ids}
    proof = png_rows((ROOT / asset['preview']).read_bytes())
    assert proof == png_rows(rebuild.proof()), 'plate and models differ'
    print('PASS | manifest, 16 vector drawings, PNG checksum and pixel rebuild')


if __name__ == '__main__':
    check_models()
    check_package()
