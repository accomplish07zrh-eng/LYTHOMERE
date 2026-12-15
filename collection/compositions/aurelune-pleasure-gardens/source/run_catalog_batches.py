import argparse,subprocess,json
from pathlib import Path
R=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--out',default=str(R/'out'));p.add_argument('--workers',type=int,default=2);p.add_argument('--threads',type=int,default=2);p.add_argument('--samples',type=int,default=24);a=p.parse_args();O=Path(a.out).resolve();(O/'logs').mkdir(exist_ok=True)
idx=json.loads((O/'asset-index.json').read_text())['assets'];groups=[[] for _ in range(a.workers)];sizes=[0]*a.workers
for rec in sorted(idx,key=lambda x:x['objects'],reverse=True):
 i=min(range(a.workers),key=lambda n:sizes[n]);groups[i].append(rec['id']);sizes[i]+=1+rec['objects']*.003+(1 if rec['roof_objects'] else 0)
procs=[]
for i,ids in enumerate(groups):
 log=(O/'logs'/f'catalog-{i}.log').open('w')
 cmd=['blender','-b',str(O/'aurelune.blend'),'-t',str(a.threads),'--python-exit-code','1','-P',str(R/'render_catalog.py'),'--','--out',str(O/'asset-thumbs'),'--ids',*ids,'--samples',str(a.samples),'--width','390','--height','300','--cutaways','--resume']
 procs.append((i,subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT),log))
 for n in (i,):print('CATALOG BATCH',n,len(ids),flush=True)
for i,p,log in procs:
 rc=p.wait();log.close()
 if rc:raise RuntimeError(f'Catalog batch {i} failed')
print('THUMBNAILS COMPLETE')
