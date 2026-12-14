"""Run from the work directory with python -B -I -S check.py."""
from collections import Counter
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
import plate
import studies
from readback import read_glb

ROOT = rebuild.ROOT

# Reference outer dimensions in millimetres.
SIZES = {
    'sewn-section': (403.0, 36.5, 303.0),
    'cross-loaf': (337.0, 213.5, 250.0),
    'dough-board': (266.0, 130.0, 362.0),
    'wet-brush': (485.0, 41.0, 93.0),
    'hill-print': (578.0, 489.0, 63.5),
    'sail-print': (578.0, 489.0, 63.5),
    'ink-brayer': (347.0, 119.0, 411.0),
    'route-board': (1667.0, 747.0, 101.0),
    'red-ticket': (208.301, 9.5, 124.694),
}


def sub(a, b):
    return a[0]-b[0], a[1]-b[1], a[2]-b[2]


def dot(a, b):
    return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y*w-z*v, z*u-x*w, x*v-y*u


def bounds(points):
    return [(min(axis), max(axis)) for axis in zip(*points)]


def apart(u, v):
    return any(a > d or c > b for (a, b), (c, d) in zip(u, v))


def closed(name, skin):
    edges = Counter((p, q) for tri in skin for p, q in zip(tri, tri[1:]+tri[:1]))
    assert all(n == 1 and edges[b, a] == 1 for (a, b), n in edges.items()), (name, 'seam')
    assert sum(dot(a, cross(b, c)) for a, b, c in skin) > 0, (name, 'inward shell')


def surface(name, points, normals, faces):
    for tri in faces:
        a, b, c = (points[i] for i in tri)
        axis = cross(sub(b, a), sub(c, a))
        area = hypot(*axis)
        assert area > 1.e-10, (name, 'zero area', tri)
        assert all(abs(dot(axis, normals[i])/area-1) < 1.e-5 for i in tri), (name, 'winding')
        yield a, b, c


def through(p, q, a, b, c):
    """Does segment pq cross the triangle abc?"""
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


def intersect(a, b):
    if apart(bounds(a[0]), bounds(b[0])):
        return False
    for src, dst in ((a, b), (b, a)):
        for p, q, r in src[1]:
            for x, y in ((p, q), (q, r), (r, p)):
                if x < y and any(through(x, y, *face) for face in dst[1]):
                    return True
    return False


def check_part(name, pivot, skin):
    assert pivot in ('table', 'wall', 'rail')
    axis = 1 if pivot == 'table' else 2
    assert min(p[axis] for tri in skin for p in tri) == 0, (name, 'mounting plane')
    pieces = []
    index = 0
    for spec in studies.BOOK['parts'][name]['pieces']:
        count = sum(len(pts)-2 for pts, _ in studies.piece(*spec))
        part = skin[index:index+count]
        closed(name, part)
        pieces.append(({p for tri in part for p in tri}, part))
        index += count
    assert index == len(skin)
    anchored = {i for i, (pts, _) in enumerate(pieces) if min(p[axis] for p in pts) == 0}
    free = set(range(len(pieces))) - anchored
    while free:
        found = {i for i in free if any(intersect(pieces[i], pieces[j]) for j in anchored)}
        assert found, (name, 'unseated solid', free)
        free -= found
        anchored.update(found)
    return len(pieces), 0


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
    placed, solids, sheets, count = [], 0, 0, 0
    for item, exhibit in zip(inventory['parts'], assembly):
        name = item['id']
        model, = read_glb((ROOT / item['file']).read_bytes())
        node, points, normals, colours, faces = model
        assert node == {'name': name, 'mesh': 0, 'extras': {'pivot': item['origin']}}
        assert exhibit[0]['name'] == name and exhibit[1:] == model[1:], name
        assert all(isfinite(v) for p in points for v in p)
        assert all(abs(hypot(*n)-1) < 1.e-6 for n in normals)
        assert all(c[3] == 65535 for c in colours) and len(set(colours)) > 1
        assert len(faces) == item['triangles'] and len(points) == item['vertices']
        assert all(abs((hi-lo)*1000-size) < .002 for (lo, hi), size in
                   zip(bounds(points), SIZES[name])), (name, 'dimensions')
        skin = list(surface(name, points, normals, faces))
        n, m = check_part(name, item['origin'], skin)
        solids += n
        sheets += m
        count += len(faces)
        offset = exhibit[0]['translation']
        assert set(exhibit[0]) == {'name', 'mesh', 'translation', 'extras'}
        placed.append([(a+t, b+t) for (a, b), t in zip(bounds(points), offset)])
    assert all(apart(u, v) for u, v in combinations(placed, 2)), 'display overlap'
    assert count == inventory['assembly']['triangles']
    print(f'PASS | {len(assembly)} parts, {solids} solids, {sheets} folds, {count} triangles')
    print('PASS | rebuild, dimensions, attachment, winding, normals and unscaled display')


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
    assert unpack_from('>2I5B', chunks[b'IHDR']) == (plate.WIDTH, plate.HEIGHT, 8, 2, 0, 0, 0)
    rows = zlib.decompress(chunks[b'IDAT'])
    stride = 3*plate.WIDTH + 1
    assert len(rows) == plate.HEIGHT*stride and not any(rows[::stride])
    return rows


def check_package():
    asset = json.loads((ROOT / 'asset.json').read_bytes())
    assert asset['id'] == 'brumere-workshop-keepsakes'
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
    svg = (ROOT / asset['files']['vectors']).read_bytes()
    assert svg.replace(b'\r\n', b'\n') == plate.shapes(ROOT, studies.PARTS)
    doc = ElementTree.fromstring(svg)
    assert [e.get('id') for e in doc.findall('{*}g')] == list(SIZES)
    ids = [e.get('id') for e in doc.iter() if e.get('id')]
    assert len(ids) == len(set(ids))
    for g in doc.findall('{*}g'):
        name = g.get('id')
        paths = g.findall('{*}path')
        assert all(p.get('id').startswith(name+'-') and p.get('d').endswith('Z') for p in paths)
        assert len(paths) == len(studies.BOOK['parts'][name]['pieces'])
    assert all(e.tag.split('}')[-1] in ('svg', 'title', 'g', 'path') for e in doc.iter())
    proof = png_rows((ROOT / asset['preview']).read_bytes())
    assert proof == png_rows(plate.png(plate.print_pixels(ROOT, studies.PARTS)))
    print('PASS | manifest, SVG groups, PNG checksum and pixel rebuild')


if __name__ == '__main__':
    check_models()
    check_package()
