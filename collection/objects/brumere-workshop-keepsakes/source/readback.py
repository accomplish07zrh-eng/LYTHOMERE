"""Read back the exact GLB subset on these plates, independent of the mesh writer."""
import json
from struct import Struct, unpack_from


def read_glb(raw):
    assert unpack_from('<4sII', raw) == (b'glTF', 2, len(raw))
    size, tag = unpack_from('<I4s', raw, 12)
    assert tag == b'JSON' and size % 4 == 0
    doc = json.loads(raw[20:20+size])
    length, tag = unpack_from('<I4s', raw, 20+size)
    assert tag == b'BIN\0' and length % 4 == 0
    data = memoryview(raw)[28+size:]
    assert doc['buffers'] == [{'byteLength': length}] and len(data) == length
    assert doc['asset']['version'] == '2.0'
    assert set(doc) == {'asset', 'buffers', 'bufferViews', 'accessors', 'materials',
                        'scene', 'scenes', 'nodes', 'meshes'}
    count = len(doc['meshes'])
    assert doc['scene'] == 0 and doc['scenes'] == [{'nodes': list(range(count))}]
    assert len(doc['nodes']) == count and len(doc['accessors']) == 4 * count
    assert len(doc['bufferViews']) == 2 * count and len(doc['materials']) == 1

    assert doc['materials'][0]['doubleSided'] is False

    def accessor(index, kind, code, fmt):
        a = doc['accessors'][index]
        assert a['componentType'] == code and a['type'] == kind
        assert a.get('normalized', False) == (kind == 'VEC4')
        assert a['count'] > 0
        view = doc['bufferViews'][a['bufferView']]
        assert view['buffer'] == 0
        assert view['target'] == (34963 if kind == 'SCALAR' else 34962)
        start = view.get('byteOffset', 0)
        end = start + view['byteLength']
        at = start + a.get('byteOffset', 0)
        item = Struct('<'+fmt)
        step = view.get('byteStride', item.size)
        assert start % 4 == at % 4 == 0 and step >= item.size
        assert kind == 'SCALAR' or (step % 4 == 0 and step <= 252)
        assert 0 <= start <= at and at + (a['count']-1)*step + item.size <= end <= len(data)
        return [item.unpack_from(data, at+i*step) for i in range(a['count'])]

    for number, node in enumerate(doc['nodes']):
        mesh = doc['meshes'][node['mesh']]
        assert node['mesh'] == number and node['name'] == mesh['name']
        primitive, = mesh['primitives']
        assert primitive['mode'] == 4 and primitive['material'] == 0
        attrs = primitive['attributes']
        pos = accessor(attrs['POSITION'], 'VEC3', 5126, '3f')
        normals = accessor(attrs['NORMAL'], 'VEC3', 5126, '3f')
        colours = accessor(attrs['COLOR_0'], 'VEC4', 5123, '4H')
        ids = [i for i, in accessor(primitive['indices'], 'SCALAR', 5123, 'H')]
        assert len(pos) == len(normals) == len(colours)
        assert len(ids) % 3 == 0 and set(ids) == set(range(len(pos)))
        a = doc['accessors'][attrs['POSITION']]
        assert a['min'] == list(map(min, zip(*pos))) and a['max'] == list(map(max, zip(*pos)))
        yield node, pos, normals, colours, list(zip(ids[::3], ids[1::3], ids[2::3]))
