"""Pack measured parts into self-contained, uncompressed glTF 2.0 binaries."""
import json
from math import hypot
from struct import Struct, pack

VERTEX = Struct('<6f4H')
INDEX = Struct('<H')


def normal(a, b, c):
    x, y, z = (u-v for u, v in zip(b, a))
    i, j, k = (u-v for u, v in zip(c, a))
    n = (y*k-z*j, z*i-x*k, x*j-y*i)
    size = hypot(*n)
    return tuple(v/size for v in n)


def geometry(form):
    """The glTF winding is CCW. Do not average normals over hard arrises."""
    vertices = bytearray()
    indices = bytearray()
    for points, colours in form.faces:
        axis = normal(*points[:3])
        base = len(vertices) // VERTEX.size
        for point, paint in zip(points, colours):
            vertices += VERTEX.pack(*(v/1000 for v in point), *axis,
                                    *(round(c*65535) for c in paint), 65535)
        for i in range(1, len(points)-1):
            indices += pack('<3H', base, base+i, base+i+1)
    # Use the encoded float32 positions themselves to compute bounds.
    coords = list(zip(*(v[:3] for v in VERTEX.iter_unpack(vertices))))
    return vertices, indices, list(map(min, coords)), list(map(max, coords))


def align(data, pad=b'\0'):
    return data + pad * (-len(data) % 4)


def chunk(tag, data):
    return pack('<I4s', len(data), tag) + data


def encode(parts):
    """A part is (name, pivot, geometry, translation in metres)."""
    doc = {
        'asset': {'version': '2.0', 'generator': 'Brumere Joinery'},
        'scene': 0, 'scenes': [{'nodes': list(range(len(parts)))}],
        'nodes': [], 'meshes': [], 'bufferViews': [], 'accessors': [],
        'materials': [{'name': 'River paint', 'pbrMetallicRoughness': {
            'metallicFactor': 0, 'roughnessFactor': .81}}],
    }
    binary = bytearray()
    for index, (name, pivot, data, placement) in enumerate(parts):
        vertices, indices, low, high = data
        count = len(vertices)//VERTEX.size
        iv = len(doc['bufferViews'])
        doc['bufferViews'].extend([
            {'buffer': 0, 'byteOffset': len(binary), 'byteLength': len(vertices),
             'byteStride': VERTEX.size, 'target': 34962},
            {'buffer': 0, 'byteOffset': len(binary)+len(vertices),
             'byteLength': len(indices), 'target': 34963}])
        binary.extend(vertices)
        binary.extend(align(indices))
        ia = len(doc['accessors'])
        doc['accessors'].extend([
            {'bufferView': iv, 'componentType': 5126, 'count': count,
             'type': 'VEC3', 'min': low, 'max': high},
            {'bufferView': iv, 'byteOffset': 12, 'componentType': 5126,
             'count': count, 'type': 'VEC3'},
            {'bufferView': iv, 'byteOffset': 24, 'componentType': 5123,
             'count': count, 'type': 'VEC4', 'normalized': True},
            {'bufferView': iv+1, 'componentType': 5123, 'type': 'SCALAR',
             'count': len(indices)//INDEX.size}])
        doc['meshes'].append({'name': name, 'primitives': [{
            'attributes': {'POSITION': ia, 'NORMAL': ia+1, 'COLOR_0': ia+2},
            'indices': ia+3, 'material': 0, 'mode': 4}]})
        node = {'name': name, 'mesh': index, 'extras': {'pivot': pivot}}
        if placement:
            node['translation'] = placement
        doc['nodes'].append(node)
    doc['buffers'] = [{'byteLength': len(binary)}]
    meta = json.dumps(doc, allow_nan=False, separators=(',', ':')).encode('ascii')
    payload = chunk(b'JSON', align(meta, b' ')) + chunk(b'BIN\0', binary)
    return pack('<4sII', b'glTF', 2, 12+len(payload)) + payload


def sampler(drawings):
    """Arrange the unscaled exhibit in four courses. Only the nodes move."""
    rows = [
        ('station-arch', 'clock-ring', 'ridge-finial'),
        ('shutter', 'casement', 'signal-window', 'gable-vent'),
        ('platform-sign', 'canopy-fan', 'enamel-star'),
        ('eave-stay', 'bridge-key', 'bridge-impost', 'portal-tablet',
         'girder-strap', 'sleeper-clip'),
    ]
    offsets = {}
    y = 0
    for row in reversed(rows):
        boxes = [drawings[name][1][2:] for name in row]
        span = sum(hi[0]-lo[0] for lo, hi in boxes) + .28*(len(row)-1)
        height = max(hi[1]-lo[1] for lo, hi in boxes)
        x = -span/2
        for name, (lo, hi) in zip(row, boxes):
            offsets[name] = [round(x-lo[0], 6),
                             round(y+(height-hi[1]-lo[1])/2, 6), 0]
            x += hi[0]-lo[0]+.28
        y += height+.28
    return [(name, pivot, data, offsets[name])
            for name, (pivot, data) in drawings.items()]
