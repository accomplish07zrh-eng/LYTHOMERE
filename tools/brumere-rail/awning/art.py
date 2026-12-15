"""Recompute local edits from owner-supplied artwork. Column vectors, row-major matrices."""
import csv
import hashlib
import json
import math
from pathlib import Path
import struct

from .model import RECIPES, edit

ID = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
ZERO = (0, 0, 0)


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        while block := f.read(131072):
            h.update(block)
    return h.hexdigest()


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def add(a, b):
    return tuple(x+y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def scale(a, k):
    return tuple(x*k for x in a)


def dot(a, b):
    return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]


def cross(a, b):
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])


def unit(v):
    length = math.hypot(*v)
    need(math.isfinite(length) and length > 1e-10, 'singular vector')
    return scale(v, 1/length)


def transpose(m):
    return tuple(zip(*m))


def det(m):
    return dot(m[0], cross(m[1], m[2]))


def inverse_t(m):
    d = det(m)
    need(abs(d) > 1e-10, 'singular basis')
    return tuple(scale(cross(m[(k+1)%3], m[(k+2)%3]), 1/d) for k in range(3))


def mul(m, v):
    return tuple(dot(row, v) for row in m)


def mm(m, n):
    columns = transpose(n)
    return tuple(tuple(dot(row, col) for col in columns) for row in m)


def affine(nums):
    need(len(nums) == 16 and tuple(nums[3::4]) == (0, 0, 0, 1), 'expected 4x4 affine')
    return tuple(tuple(nums[k:12:4]) for k in range(3)), tuple(nums[12:15])


def compose(parent, child):
    a, t = parent
    b, v = child
    return mm(a, b), add(mul(a, v), t)


def f32(v):
    return struct.unpack('<3f', struct.pack('<3f', *v))


def frame(basis, jac):
    # Full linear derivative of the model-space operation in the batch coordinate system.
    change = mm(mm(basis, jac), transpose(inverse_t(basis)))
    need(det(change) > 0, 'reflected action')
    return change, inverse_t(change)


def directions(a, normal_matrix, n, t):
    v = unit(mul(normal_matrix, n))
    u = mul(a, t[:3])
    u = unit(sub(u, scale(v, dot(u, v))))
    return v, (*u, t[3])


class GLB:
    def __init__(self, path):
        self.buf = path.read_bytes()
        magic, version, total, size, tag = struct.unpack_from('<4sIII4s', self.buf)
        need((magic, version, total, tag) == (b'glTF', 2, len(self.buf), b'JSON'), 'bad GLB')
        self.d = json.loads(self.buf[20:20+size])
        self.base = 28 + size
        need(struct.unpack_from('<I4s', self.buf, 20+size) == (total-self.base, b'BIN\0'), 'bad BIN')
        self.nodes = {}
        def walk(idx, parent):
            node = self.d['nodes'][idx]
            need(not set(node).intersection(('scale', 'translation', 'rotation')), 'unexpected TRS in locked art')
            world = compose(parent, affine(node['matrix'])) if 'matrix' in node else parent
            need(idx not in self.nodes, 'multiple instance paths')
            self.nodes[idx] = world
            for c in node.get('children', []):
                walk(c, world)
        for i in self.d['scenes'][self.d.get('scene', 0)]['nodes']:
            walk(i, (ID, ZERO))

    def get(self, field, vertex):
        a = self.d['accessors'][field]
        view = self.d['bufferViews'][a['bufferView']]
        need(0 <= vertex < a['count'] and a['componentType'] == 5126 and 'sparse' not in a, 'invalid field')
        fmt = struct.Struct({'VEC3': '<3f', 'VEC4': '<4f'}[a['type']])
        start = self.base + view.get('byteOffset', 0) + a.get('byteOffset', 0) + view.get('byteStride', fmt.size)*vertex
        return fmt.unpack_from(self.buf, start)


def placements(path):
    text = path.read_text(encoding='utf-8').split('const MATRICES := [', 1)[1].split(']', 1)[0]
    out = {}
    for line in text.strip().splitlines():
        values, tag = line.split('#')
        index, name = tag.split()
        if name.startswith('buildings/'):
            need(name not in out, 'multiple lot placements')
            out[name] = (int(index), affine([float(t) for t in values.strip().rstrip(',').split(',')]))
    return out


def reference(art, buildings, layout, emit=False):
    """Never load an external vertex dump. Re-derive the two states for each corner."""
    placement = placements(layout)
    settings = json.loads(RECIPES.read_bytes())
    refs, frames, versions = [], {}, []
    for spec in settings['buildings']:
        name, lot = spec['file'], spec['lot']
        instance, root = placement['buildings/' + name[:-4]]
        source = GLB(buildings / name)
        data, plan = edit(source.buf, spec, settings)
        need(hashlib.sha256(data).hexdigest() == spec['target_sha256'], 'GLB target SHA ' + name)
        dst = art / name
        if emit:
            with dst.open('xb') as f:
                f.write(data)
        target = GLB(dst)
        need(target.buf == data and source.nodes == target.nodes, 'GLB changed ' + name)
        initial = len(refs)
        for operation, mesh, indices, (jac, offset, normal) in plan:
            action = f'{lot}/{operation}'
            node, = [i for i in source.nodes if source.d['nodes'][i].get('mesh') == mesh]
            prim, = source.d['meshes'][mesh]['primitives']
            attrs = prim['attributes']
            material = source.d['materials'][prim['material']]['name']
            basis, translation = compose(root, source.nodes[node])
            change, covariant = frame(basis, jac)
            need(max(math.dist(x, y) for x, y in zip(inverse_t(jac), normal)) < 1e-10, 'normal matrix')
            fr = dict(action=action, node=node, instance=instance, B=basis, t=translation,
                      J=jac, b=offset, A=change, normal=covariant, determinant=det(change),
                      rotate=tuple(map(tuple, jac)) != ID)
            frames[action, node] = fr
            for vertex in indices:
                p0, p1 = [g.get(attrs['POSITION'], vertex) for g in (source, target)]
                n0, n1 = [g.get(attrs['NORMAL'], vertex) for g in (source, target)]
                need(f32(add(mul(jac, p0), offset)) == p1 and p0 != p1, 'position rule ' + action)
                need(math.dist(unit(mul(normal, n0)), n1) < 2e-7, 'normal rule ' + action)
                wp0, wp1 = (add(mul(basis, pt), translation) for pt in (p0, p1))
                wn0, wn1 = (unit(mul(inverse_t(basis), n)) for n in (n0, n1))
                need(math.dist(unit(mul(covariant, wn0)), wn1) < 2e-7, 'world normal ' + action)
                refs.append(dict(lot=lot, mesh=mesh, prim=0, vertex=vertex, node=node,
                                 material=material, action=action, old=wp0, new=wp1,
                                 n0=wn0, n1=wn1, frame=fr))
        versions.append(dict(file=name, placement=instance, input_sha256=spec['source_sha256'],
                             target_sha256=spec['target_sha256'], rows=len(refs)-initial))
    need(len(refs) == 1388 and len({r['action'] for r in refs}) == 28, 'GLB coverage')
    return refs, list(frames.values()), versions


def triangle_index(art, refs):
    """Index the target triangles even when two shade-split corners share a normal."""
    from collections import defaultdict
    owners = defaultdict(dict)
    for j,r in enumerate(refs):
        owners[r['lot'],r['node'],r['mesh'],r['prim']][r['vertex']] = j
    paths = {int(r['lot']): art/r['file'] for r in json.loads(RECIPES.read_bytes())['buildings']}
    adj = defaultdict(list)
    file_lot = None
    for (lot, node, mesh, prim), ids in owners.items():
        if file_lot != lot:
            model = GLB(paths[lot])
            file_lot = lot
        p = model.d['meshes'][mesh]['primitives'][prim]
        a = model.d['accessors'][p['indices']]
        view = model.d['bufferViews'][a['bufferView']]
        fmt = struct.Struct({5123:'<3H',5125:'<3I'}[a['componentType']])
        need(a['type']=='SCALAR' and a['count']%3==0 and 'byteStride' not in view, 'triangle indices')
        start = model.base + view.get('byteOffset',0) + a.get('byteOffset',0)
        for tri in range(a['count']//3):
            idx = fmt.unpack_from(model.buf, start+tri*fmt.size)
            if not any(i in ids for i in idx):
                continue
            frame_data = refs[next(ids[i] for i in idx if i in ids)]['frame']
            verts = [add(mul(frame_data['B'],model.get(p['attributes']['POSITION'],i)),frame_data['t']) for i in idx]
            for k,i in enumerate(idx):
                if i in ids:
                    adj[ids[i]].append((tri, tuple(ids.get(idx[(k-h)%3]) for h in range(3)),
                                        tuple(verts[(k-h)%3] for h in range(3))))
    need(len(adj)==len(refs),'GLB orphan')
    return adj
