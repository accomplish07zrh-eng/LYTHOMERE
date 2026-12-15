"""Input layering, hashes and artifact paths. No path under an input root is a destination."""
from pathlib import Path
import csv
import io
import json
import re
from .art import need, reference, sha

LEVELS = ('path', 'lod1_path', 'lod2_path', 'lod3_path')
MANIFEST = 'baked/manifest.json'
RAIL = 'rail_clearance_map.gd'
LAYOUT = 'town_layout.gd'


def load(p):
    return json.loads(p.read_bytes())


def save(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    if not isinstance(data, bytes):
        data = (json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':'))+'\n').encode('utf8')
    with p.open('xb') as f:
        f.write(data)


def csv_bytes(records):
    tmp = io.StringIO(newline='')
    w = csv.DictWriter(tmp, list(records[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(records)
    return tmp.getvalue().encode('utf8')


def table(p, records, check=False):
    data = csv_bytes(records)
    if check:
        need(p.read_bytes()==data, 'evidence mismatch '+p.name)
    else:
        save(p,data)


def rail_table(text):
    return json.loads(re.sub(r',\s*([\]}])', r'\1', text.split('TABLE := ',1)[1]))


def res_file(path):
    m = re.fullmatch('res://assets/world/baked/([A-Za-z0-9_-]+[.]res)',path)
    need(m is not None, 'unexpected resource path '+path)
    return m[1]


def source(d, rel):
    return Path(d['world']) / rel


def artwork(d, emit=False):
    return reference(Path(d['art']), source(d, 'models/buildings'), source(d, LAYOUT), emit)


def prepare(run, world, art):
    need(not run.exists() and not art.exists(), 'use an empty workspace')
    d = dict(world=world.as_posix(), art=art.as_posix())
    art.mkdir(parents=True)
    refs, frames, versions = artwork(d, emit=True)
    manifest = load(source(d, MANIFEST))
    paths = {}
    for t in manifest['tiles']:
        for level,k in enumerate(LEVELS):
            if not t.get(k):
                continue
            name = res_file(t[k])
            if name in paths:
                need(t['key'] == paths[name]['key'], 'shared batch across different tiles')
                paths[name]['used_by'].append(level)
                continue
            p = source(d,'baked/'+name)
            if level==0:
                need(p.stat().st_size==t['bytes'], f'{name} bytes differ from base manifest, supply matching overlay')
            paths[name] = dict(key=t['key'], file=name, level=level, used_by=[level], families=t['surfaces'],
                               path=p.resolve().as_posix(), size=p.stat().st_size, sha=sha(p))
    # A tile may alias LOD2 to the LOD1 path. Always charge a real file once.
    names = set(re.findall(r'res://assets/world/baked/([A-Za-z0-9_-]+[.]res)',source(d,MANIFEST).read_text('utf8')))
    need(names.issuperset(paths), 'manifest resource inventory')
    baseline = []
    for rel in [MANIFEST,RAIL,LAYOUT] + ['baked/'+n for n in sorted(names)]:
        p = source(d,rel)
        baseline.append(dict(path=rel,
                             size=p.stat().st_size, sha256=sha(p)))
    d['inputs'] = baseline
    d['rail'] = rail_table(source(d,RAIL).read_text('utf8'))
    d['tiles'] = list(paths.values())
    d['seeds'] = sorted({r[k] for r in refs for k in ('old','new')})
    need(len(d['seeds']) == 1224, 'unexpected old / new collision')
    save(run/'job.json',d)
    table(run/'evidence/inputs.csv',baseline)
    table(run/'evidence/art.csv',versions)
    save(run/'evidence/frames.json',frames)
    print('Inputs locked:',len(names),'batches,',len(paths),'static files,',len(refs),'GLB rows,',len(frames),'node transforms')


def frozen(d):
    for row in d['inputs']:
        p = source(d,row['path'])
        need(p.stat().st_size == row['size'] and sha(p) == row['sha256'], 'source changed: '+row['path'])
