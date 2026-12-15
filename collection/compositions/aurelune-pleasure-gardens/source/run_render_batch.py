"""Render reviewed camera presets from one original final Blender master."""
import json,subprocess,sys,argparse,time,concurrent.futures
from pathlib import Path
R=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--out',default=str(R/'out'));p.add_argument('--jobs',type=int,default=1);p.add_argument('--threads',type=int,default=4);p.add_argument('--names',nargs='*');p.add_argument('--preview',action='store_true');p.add_argument('--resume',action='store_true');a=p.parse_args()
O=Path(a.out).resolve();output=O/('test-renders' if a.preview else 'renders');output.mkdir(exist_ok=True);(O/'logs').mkdir(exist_ok=True)
presets=json.loads((R/'render_presets.json').read_text())
items=[x for x in presets if not a.names or x['name'] in a.names]
def render(rec):
 name=rec['name'];path=output/(name+'.png')
 if a.resume and path.exists():
  try:
   from PIL import Image
   with Image.open(path) as im:im.verify()
   return(name,0)
  except Exception:path.unlink()
 w,h,s=rec['width'],rec['height'],rec['samples']
 if a.preview:w,h,s=max(680,w//2),max(450,h//2),16
 cmd=['blender','-b',str(O/'aurelune.blend'),'-t',str(a.threads),'--python-exit-code','1','-P',str(R/'render_park.py'),'--','--view',rec['view'],'--width',str(w),'--height',str(h),'--samples',str(s),'--out',str(path),*rec['extra']]
 t=time.monotonic()
 with (O/'logs'/(name+('-preview' if a.preview else '')+'.log')).open('w') as log:rc=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT).returncode
 print('RENDER',name,rc,round(time.monotonic()-t,1),flush=True)
 return (name,rc)
with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs) as pool:results=list(pool.map(render,items))
failed=[n for n,rc in results if rc]
if failed:raise RuntimeError('Render failed: '+str(failed))
