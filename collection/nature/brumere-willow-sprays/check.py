"""Run from the work directory with python -B -I -S check.py."""
from collections import Counter
from itertools import combinations
import json
from math import isfinite, hypot, dist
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
    'willow-crown': (4062.6, 2465.6, 3233.6),
    'willow-fork': (2265.4, 2243.8, 1156.1),
    'willow-tassel': (204.9, 1650.7, 419.7),
    'lilac-spray': (446.9, 642.0, 472.8),
    'sage-mound': (450.2, 406.3, 513.8),
    'cattail': (422.7, 991.4, 88.6),
    'bank-rush': (484.1, 419.8, 88.7),
    'path-grass': (172.7, 178.4, 155.7),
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


def check_part(name, pivot, skin):
    drawing = json.loads((ROOT / 'source' / (name+'.json')).read_bytes())
    assert pivot in ('graft', 'pendant', 'root')
    if pivot == 'root':
        assert min(p[1] for tri in skin for p in tri) == 0
    if pivot == 'pendant':
        assert max(p[1] for tri in skin for p in tri) == 0
    joints = [(0, 0, 0)]
    index = wood = blades = 0
    for kind, swatch, *points in drawing['pieces']:
        pts = [tuple(v/10000 for v in p) for p in points]
        if kind == 'wood':
            rings = [tuple(sum(col)/5 for col in zip(*pts[i:i+5]))
                     for i in range(0, len(pts), 5)]
            start = rings[0]
            links = rings
            count = 10*(len(rings)-1)+6
            closed(name, skin[index:index+count])
            wood += 1
        else:
            start, left, right, end = pts
            # The vein splits the fold in the same ratio as the blade widths.
            middle = tuple((.84*a+b)/1.84 for a, b in zip(left, right))
            links = [end, middle]
            count = 2
            first, second = skin[index:index+count]
            assert first[1:] == second[1::-1] and len(set(first+second)) == 4
            blades += 1
        if not (pivot == 'root' and start[1] == 0):
            assert min(dist(start, q) for q in joints) < .00015, (name, 'loose stem', index)
        # Verify the exported surface uses the actual local drawing coordinates.
        corners = {tuple(round(v*10000) for v in p)
                   for tri in skin[index:index+count] for p in tri}
        assert corners == set(map(tuple, points)), (name, 'wrong drawing', index)
        joints.extend(links)
        index += count
    assert index == len(skin)
    return wood, blades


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
    assert asset['id'] == 'brumere-willow-sprays'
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
        rows = json.loads((ROOT / 'source' / (name+'.json')).read_bytes())['pieces']
        assert len(paths) == sum(1 if r[0] == 'blade' else 2*len(r)-8 for r in rows)
    assert all(e.tag.split('}')[-1] in ('svg', 'title', 'g', 'path') for e in doc.iter())
    proof = png_rows((ROOT / asset['preview']).read_bytes())
    assert proof == png_rows(plate.png(plate.print_pixels(ROOT, studies.PARTS)))
    print('PASS | manifest, SVG groups, PNG checksum and pixel rebuild')


if __name__ == '__main__':
    check_models()
    check_package()
