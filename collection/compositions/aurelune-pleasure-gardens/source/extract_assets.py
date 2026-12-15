"""Extract verified independent GLB files by ID / zone / kind, without Blender.
Run from any directory; reconstruct only requested split packs in temporary storage."""
import argparse,json,hashlib,zipfile,tempfile,shutil
from pathlib import Path
R=Path(__file__).resolve().parent.parent
p=argparse.ArgumentParser();p.add_argument('--collection',default=str(R));p.add_argument('--out',default='extracted-assets');p.add_argument('--ids',nargs='*');p.add_argument('--zones',nargs='*');p.add_argument('--kinds',nargs='*');p.add_argument('--list',action='store_true')
a=p.parse_args();R=Path(a.collection).resolve()
idx=json.loads((R/'asset-index.json').read_text())['assets']
selected=[x for x in idx if (not a.ids or x['id'] in a.ids) and (not a.zones or x['zone'] in a.zones) and (not a.kinds or x['kind'] in a.kinds)]
if a.list:
 for x in selected:print(f'{x["id"]}\t{x["kind"]}\t{x["zone"]}\t{x["title"]}')
 raise SystemExit(0)
if not selected:raise ValueError('No matches')
parts=json.loads((R/'archive-parts.json').read_text()) if (R/'archive-parts.json').is_file() else {}
O=Path(a.out).resolve();O.mkdir(parents=True,exist_ok=True)
def digest(b):return hashlib.sha256(b).hexdigest()
with tempfile.TemporaryDirectory() as td:
 opened={}
 for x in selected:
  k=x['pack']
  if k not in opened:
   path=R/k
   if not path.exists():
    e=parts[k];path=Path(td)/Path(k).name;whole=hashlib.sha256();size=0
    with path.open('wb') as f:
     for rec in e['parts']:
      data=(R/rec['path']).read_bytes()
      if len(data)!=rec['bytes'] or digest(data)!=rec['sha256']:raise IOError('Part SHA mismatch '+rec['path'])
      f.write(data);whole.update(data);size+=len(data)
    if size!=e['bytes'] or whole.hexdigest()!=e['sha256']:raise IOError('Archive SHA mismatch '+k)
   opened[k]=zipfile.ZipFile(path)
  data=opened[k].read(x['glb'])
  if len(data)!=x['bytes'] or digest(data)!=x['sha256']:raise IOError('GLB SHA mismatch '+x['id'])
  dest=O/(x['id']+'.glb')
  if dest.exists() and digest(dest.read_bytes())!=x['sha256']:raise FileExistsError('Refusing to overwrite an edited asset '+str(dest))
  dest.write_bytes(data);print('EXTRACTED',x['id'],len(data))
 for pack in opened.values():pack.close()
(O/'asset-selection.json').write_text(json.dumps({'assets':selected},ensure_ascii=False,indent=2))
