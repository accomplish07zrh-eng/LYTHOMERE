"""Parallel exact GLB exports with independent logs and race-free report merge.
Run with the final source frozen and final .blend saved."""
import argparse,subprocess,json,os,time,shutil
from pathlib import Path
R=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--out',default=str(R/'out'));p.add_argument('--workers',type=int,default=2);p.add_argument('--threads',type=int,default=2);p.add_argument('--resume',action='store_true');p.add_argument('--reuse-root');a=p.parse_args();O=Path(a.out).resolve()
idx=json.loads((O/'asset-index.json').read_text())['assets'];(O/'logs').mkdir(exist_ok=True)
reused={}
if a.reuse_root:
 pre=Path(a.reuse_root).resolve()
 before=json.loads((pre/'build-manifest.json').read_text())['source_sha256']
 after=json.loads((O/'build-manifest.json').read_text())['source_sha256']
 specific={'island-north':['zone_island_north.py','motion_island_north.py'],'island-south':['zone_island_south.py','motion_island_south.py'],'west-north':['zone_west_north.py','motion_west_north.py'],'west-south':['zone_west_south.py'],'interior-props':['park_micro_interiors.py'],'outdoor-props':['park_micro_outdoor.py'],'wonder-gardens':['zone_fantasy.py','fantasy_detail.py','motion_fantasy.py'],'social-quarter':['zone_social.py','indoor_detail.py']}
 oldidx={x['id']:x for x in json.loads((pre/'asset-index.json').read_text())['assets']}
 entries={}
 for report in sorted(pre.glob('export-part-*.json')):
  entries.update({x['id']:x for x in json.loads(report.read_text())})
 for row in idx:
  slug=row['id'];old=oldidx.get(slug);entry=entries.get(slug);keys=specific.get(row['zone'])
  if not (old and entry and keys):continue
  if not all(before.get(k) and before[k]==after.get(k) for k in keys+['park_common.py','surface_materials.py','textures.zip']):continue
  if not all(old.get(k)==row.get(k) for k in ('anchor_blender_m','objects','animated_objects','roof_objects')):continue
  source=pre/'assets'/(slug+'.glb')
  if not source.is_file() or source.stat().st_size!=entry['bytes']:continue
  (O/'assets').mkdir(exist_ok=True);shutil.copy2(source,O/'assets'/source.name)
  reused[slug]=dict(entry,preexport_reused=True)
 print('SOURCE-CHECKED PREEXPORTS',len(reused),'(still require final pose + animation audit)',flush=True)

# Greedy balanced estimate based on actual object count and animated object count.
groups=[[] for _ in range(a.workers)];scores=[0]*a.workers
for rec in sorted([x for x in idx if x['id'] not in reused],key=lambda b:b['objects']+b.get('animated_objects',0)*70,reverse=True):
 i=min(range(a.workers),key=lambda n:scores[n]);groups[i].append(rec['id']);scores[i]+=rec['objects']+rec.get('animated_objects',0)*70
processes=[]
for i,ids in enumerate(groups):
 log=(O/'logs'/f'export-{i}.log').open('w');report=f'export-part-{i}.json'
 cmd=['blender','-b',str(O/'aurelune.blend'),'-t',str(a.threads),'--python-exit-code','1','-P',str(R/'export_assets.py'),'--','--out',str(O),'--report',report,'--ids',*ids]
 if a.resume:cmd+=['--skip-existing']
 processes.append((i,subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT),log,report))
 print('EXPORT BATCH',i,len(ids),scores[i],flush=True)
for i,p,log,report in processes:
 rc=p.wait();log.close()
 if rc:raise RuntimeError(f'Export batch {i} failed ({rc}); see logs')
merged=dict(reused)
for i,p,log,report in processes:
 for row in json.loads((O/report).read_text()):merged[row['id']]=row
missing=[a['id'] for a in idx if a['id'] not in merged or not (O/'assets'/(a['id']+'.glb')).is_file()]
if missing:raise RuntimeError(f'Incomplete export: {missing}')
(O/'export-report.json').write_text(json.dumps(sorted(merged.values(),key=lambda x:x['id']),indent=2))
print('EXPORT COMPLETE',len(merged),'GLB',sum(v['bytes'] for v in merged.values()),'bytes')
