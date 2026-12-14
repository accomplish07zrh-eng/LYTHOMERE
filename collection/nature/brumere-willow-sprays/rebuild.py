"""Rebuild the loose parts, same-scale study and plates. Python standard library."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'source'))
from gltf import encode, geometry, sampler
from studies import PARTS, ROWS, GAP, DOUBLE_SIDED, draw


def models():
    drawings = {}
    records = []
    for number, name in enumerate(PARTS, 1):
        pivot, faces = draw(name)
        data = geometry(faces)
        drawings[name] = pivot, data
        filename = f'exports/{name}.glb'
        raw = encode([(name, pivot, data, None)], DOUBLE_SIDED)
        vertices, indices, low, high = data
        records.append({'number': number, 'id': name, 'file': filename, 'origin': pivot,
                        'minMM': [round(v*1000, 3) for v in low],
                        'maxMM': [round(v*1000, 3) for v in high],
                        'sizeMM': [round((b-a)*1000, 3) for a, b in zip(low, high)],
                        'vertices': len(vertices)//32, 'triangles': len(indices)//6,
                        'sha256': hashlib.sha256(raw).hexdigest()})
        yield filename, raw
    group = encode(sampler(drawings, ROWS, GAP), DOUBLE_SIDED)
    yield 'exports/studies.glb', group
    index = {'parts': records, 'assembly': {
        'file': 'exports/studies.glb', 'sha256': hashlib.sha256(group).hexdigest(),
        'triangles': sum(p['triangles'] for p in records),
        'vertices': sum(p['vertices'] for p in records)}}
    yield 'exports/inventory.json', (json.dumps(index, indent=2)+'\n').encode('ascii')


def save(items):
    for filename, data in items:
        path = ROOT / filename
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(data)
        print(filename, len(data))


if __name__ == '__main__':
    save(models())
    if '--models-only' not in sys.argv:
        from plate import illustrations
        save(illustrations(ROOT, PARTS))
