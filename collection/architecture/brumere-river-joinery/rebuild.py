"""Build Brumère joinery with a stock Python interpreter, offline."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'source'))
from joinery import PARTS
from gltf import encode, geometry, sampler


def models():
    drawings = {name: (pivot, geometry(draw())) for name, pivot, draw in PARTS}
    ledger = []
    for number, (name, (pivot, data)) in enumerate(drawings.items(), 1):
        filename = f'exports/{name}.glb'
        raw = encode([(name, pivot, data, None)])
        vertices, indices, lo, hi = data
        ledger.append({'number': number, 'id': name, 'file': filename, 'pivot': pivot,
                       'minMM': [round(v*1000, 3) for v in lo],
                       'maxMM': [round(v*1000, 3) for v in hi],
                       'sizeMM': [round((b-a)*1000, 3) for a, b in zip(lo, hi)],
                       'vertices': len(vertices)//32, 'triangles': len(indices)//6,
                       'sha256': hashlib.sha256(raw).hexdigest()})
        yield filename, raw
    name = 'exports/joinery.glb'
    whole = encode(sampler(drawings))
    yield name, whole
    report = {'parts': ledger, 'assembly': {
        'file': name, 'sha256': hashlib.sha256(whole).hexdigest(),
        'triangles': sum(p['triangles'] for p in ledger),
        'vertices': sum(p['vertices'] for p in ledger)}}
    yield 'exports/inventory.json', (json.dumps(report, indent=2)+'\n').encode('ascii')


def write(items):
    for name, data in items:
        path = ROOT / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(data)
        print(name, len(data))



def proof():
    from plate import print_pixels, png
    return png(print_pixels(ROOT, [p[0] for p in PARTS]))


if __name__ == '__main__':
    write(models())
    write([('plates/joinery.png', proof())])
