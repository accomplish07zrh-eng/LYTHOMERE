"""Build loose workshop miniatures from millimetre drawings, looking toward -Z."""
import json
from math import cos, sin, pi
from pathlib import Path
from gltf import colour

BOOK = json.loads(Path(__file__).with_name('patterns.json').read_bytes())
PARTS = list(BOOK['parts'])
ROWS = [['route-board'], ['hill-print', 'sail-print'],
        ['sewn-section', 'cross-loaf', 'dough-board'],
        ['wet-brush', 'ink-brayer', 'red-ticket']]
GAP = .1
DOUBLE_SIDED = False


def turn(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def triangles(ring):
    """Clip ears, so a valley in a print remains an actual cut-out."""
    remaining = list(ring)
    while len(remaining) > 3:
        for i, b in enumerate(remaining):
            a, c = remaining[i-1], remaining[(i+1) % len(remaining)]
            if turn(a, b, c) <= 0:
                continue
            if any(min(turn(a, b, p), turn(b, c, p), turn(c, a, p)) >= 0
                   for p in remaining if p not in (a, b, c)):
                continue
            yield [a, b, c]
            remaining.pop(i)
            break
        else:
            raise ValueError('Check the outline for crossings')
    yield remaining


def prism(outline, back, front):
    if sum(turn((0, 0), a, b) for a, b in zip(outline, outline[1:]+outline[:1])) < 0:
        outline = outline[::-1]
    for cap in triangles(outline):
        yield [(x, y, front) for x, y in cap]
        yield [(x, y, back) for x, y in reversed(cap)]
    for a, b in zip(outline, outline[1:]+outline[:1]):
        yield [(*a, back), (*b, back), (*b, front), (*a, front)]


CIRCLE = [(cos(i*pi/6), sin(i*pi/6)) for i in range(12)]


def oval(x, y, z):
    # Latitude rings advance from the foot. Emit a single triangle per pole sector.
    rings = [[(x*cos(t)*u, y*sin(t), z*cos(t)*v) for u, v in CIRCLE]
             for t in (k*pi/6 for k in range(-2, 3))]
    for i in range(12):
        j = (i+1) % 12
        yield [(0, -y, 0), rings[0][i], rings[0][j]]
        for low, high in zip(rings, rings[1:]):
            yield [low[i], high[i], high[j]]
            yield [low[i], high[j], low[j]]
        yield [rings[-1][i], (0, y, 0), rings[-1][j]]


def solids(kind, size):
    if kind == 'box':
        x, y, z = (v/2 for v in size)
        yield from prism([(-x, -y), (x, -y), (x, y), (-x, y)], -z, z)
    elif kind == 'oval':
        yield from oval(*(v/2 for v in size))
    elif kind in ('disc-x', 'disc-y', 'disc-z'):
        r, t = (v/2 for v in size)
        for face in prism([(u*r, v*r) for u, v in CIRCLE], -t, t):
            if kind == 'disc-x':
                yield [(z, y, -x) for x, y, z in face]
            elif kind == 'disc-y':
                yield [(x, z, -y) for x, y, z in face]
            else:
                yield face
    else:
        raise ValueError(kind)


def piece(kind, pigment, centre, size, yaw=0):
    tone = colour(BOOK['swatches'][pigment])
    if kind == 'cut':
        for face in prism(size, *centre):
            yield face, [tone]*len(face)
        return
    # Remove trigonometric residue on axis-aligned edges.
    def clean(v):
        return round(v, 9) or 0.
    a, b, d = centre
    c, s = cos(yaw), sin(yaw)
    height = size[0] if kind in ('disc-x', 'disc-z') else size[1]
    for face in solids(kind, size):
        points = [(clean(a+c*x+s*z), clean(b+y), clean(d-s*x+c*z)) for x, y, z in face]
        paints = [tuple(v*(.92+.2*y/height) for v in tone) for _, y, _ in face]
        yield points, paints


def draw(name):
    data = BOOK['parts'][name]
    return data['origin'], [f for item in data['pieces'] for f in piece(*item)]
