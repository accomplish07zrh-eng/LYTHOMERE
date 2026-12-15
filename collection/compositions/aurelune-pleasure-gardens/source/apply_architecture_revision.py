"""Add modular architectural differentiation to a COPY of the verified baseline.
This does not overwrite baseline or publish a changed asset without re-audit."""
import bpy,sys,argparse,json,hashlib,importlib,math
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--modules',nargs='+',required=True);p.add_argument('--baseline-index');p.add_argument('--baseline-manifest');a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
O=Path(a.out);O.mkdir(parents=True,exist_ok=True);scene=bpy.context.scene
scene.frame_set(1);bpy.context.view_layer.update()
before_mesh=set(bpy.data.meshes)
before={c['asset_id']:{'objects':len(c.all_objects),'names':set(o.name for o in c.all_objects),'data':{o.name:o.data.name if o.data else '' for o in c.all_objects}} for c in bpy.data.collections if c.get('asset_id')}
for module in a.modules:
 print('REVISION START',module,flush=True);importlib.import_module(module).build();print('REVISION DONE',module,flush=True)
# New meshes can use the original packed PBR surfaces without replacing the
# existing node graph. Add only absent meter-scale UV layers.
from surface_materials import ensure_textures
specs=ensure_textures()
for me in list(bpy.data.meshes):
 if me in before_mesh or not len(me.loops) or me.uv_layers.get('LYT_Surface'):continue
 keys=[m.get('lythomere_surface_set') if m else None for m in me.materials]
 if not any(k in specs for k in keys):continue
 layer=me.uv_layers.new(name='LYT_Surface')
 for poly in me.polygons:
  key=keys[poly.material_index] if poly.material_index<len(keys) else None
  scale=specs.get(key,{}).get('repeat_m',1.0);normal=poly.normal
  axis=max(range(3),key=lambda i:abs(normal[i]))
  for li in poly.loop_indices:
   v=me.vertices[me.loops[li].vertex_index].co
   layer.data[li].uv=((v[1] if axis==0 else v[0])/scale,(v[1] if axis==2 else v[2])/scale)
bpy.context.view_layer.update();scene.frame_set(1)
changed=[]
for c in bpy.data.collections:
 if not c.get('asset_id'):continue
 aid=c['asset_id'];old=before.get(aid)
 names=set(o.name for o in c.all_objects);data={o.name:o.data.name if o.data else '' for o in c.all_objects}
 if old is None or old['names']!=names or old['data']!=data:
  changed.append({'id':aid,'before_objects':old['objects'] if old else 0,'after_objects':len(names)})
idx_path=Path(a.baseline_index) if a.baseline_index else (ROOT/'out'/'asset-index.json')
if not idx_path.exists():idx_path=ROOT/'baseline-index.json'
idx=json.loads(idx_path.read_text())
for x in idx['assets']:
 c=bpy.data.collections.get('asset__'+x['id'])
 if c:
  objs=list(c.all_objects);x['objects']=len(objs);x['roof_objects']=[o.name for o in objs if o.name.upper().startswith('ROOF_')]
  x['description']=c.get('description','');x['camera_xyz']=list(c.get('camera_xyz',[]));x['look_at']=list(c.get('look_at',[]));x['lens_mm']=c.get('lens_mm')
scene['revision_note']='Architectural variation pass; separate from fully validated baseline, modified assets need fresh final audit.'
bpy.ops.wm.save_as_mainfile(filepath=str(O/'aurelune.blend'),compress=True)
(O/'asset-index.json').write_text(json.dumps(idx,ensure_ascii=False,indent=2))
(O/'revision-manifest.json').write_text(json.dumps({'base_sha256':json.loads((Path(a.baseline_manifest) if a.baseline_manifest else (ROOT/'out'/'build-manifest.json' if (ROOT/'out'/'build-manifest.json').exists() else ROOT/'baseline-build-manifest.json')).read_text())['master_sha256'],'modules':{n:hashlib.sha256((ROOT/(n+'.py')).read_bytes()).hexdigest() for n in a.modules},'changed_collections':changed,'note':'Additive/structural architectural revision; not yet full baseline-equivalent audit.'},ensure_ascii=False,indent=2))
print('REVISION READY',len(changed),'modified collections',flush=True)
