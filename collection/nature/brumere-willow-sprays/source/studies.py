"""The drawings are local plant silhouettes. One integer step is 0.1 mm."""
from pathlib import Path
import json
from gltf import colour

PARTS = ['willow-crown', 'willow-fork', 'willow-tassel', 'lilac-spray',
         'sage-mound', 'cattail', 'bank-rush', 'path-grass']
ROWS = [PARTS[:2], PARTS[2:]]
GAP = .23
DOUBLE_SIDED = True


def draw(name):
    data = json.loads(Path(__file__).with_name(name+'.json').read_bytes())
    if data['part'] != name:
        raise ValueError(name)
    paints = [[colour(s) for s in group] for group in data['palette']]
    faces = []
    for kind, swatch, *drawing in data['pieces']:
        points = [tuple(v/10 for v in p) for p in drawing]
        tones = paints[swatch]
        if kind == 'blade':
            # The two triangles share the crease across the broadest part.
            base, left, right, tip = points
            foot, body, end = tones
            faces.append(([base, left, right], [foot, body, body]))
            faces.append(([right, left, tip], [body, body, end]))
        elif kind == 'wood':
            if len(points) not in (15, 20) or len(tones) != len(points):
                raise ValueError('Expected three or four pentagonal sections')
            def emit(*ids):
                faces.append(([points[i] for i in ids], [tones[i] for i in ids]))
            for row in range(0, len(points)-5, 5):
                for j in range(5):
                    a, b = row+j, row+(j+1) % 5
                    emit(a, b, a+5)
                    emit(a+5, b, b+5)
            # Cap both ends of the freestanding graft.
            for i in (1, 2, 3):
                emit(0, i+1, i)
                emit(-5, i-5, i-4)
        else:
            raise ValueError(kind)
    return data['origin'], faces
