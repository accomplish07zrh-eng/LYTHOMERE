"""Export each actual asset collection as independently pivoted GLB.
Optional --ids list; by default exports all. No camera/light/scenery-stage in GLBs.
"""
import bpy,sys,argparse,json,os,time,math
from mathutils import Vector, Matrix
from pathlib import Path
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);ap.add_argument('--ids',nargs='*');ap.add_argument('--skip-existing',action='store_true');ap.add_argument('--report',default='export-report.json');args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
root=Path(args.out);out=root/'assets';out.mkdir(parents=True,exist_ok=True)
meta=json.loads((root/'asset-index.json').read_text())
scene=bpy.context.scene;view=bpy.context.view_layer
from surface_materials import swap_runtime_images
swap_runtime_images()
scene.frame_set(1)
# Procedural noise is render-only. Keep its original PBR solid base and normal
# in GLB instead of allowing an unsupported shader graph to export as white.
for key in ('grass','grass_dark','pave','stone','limestone','sandstone','water','water_deep'):
 m=bpy.data.materials.get('LYT_'+key)
 if m and m.use_nodes and not m.get('lythomere_surface_set'):
  bs=m.node_tree.nodes.get('Principled BSDF')
  if bs:
   for name in ('Base Color','Normal'):
    for link in list(bs.inputs[name].links):m.node_tree.links.remove(link)
   bs.inputs['Base Color'].default_value=m.diffuse_color

for a in bpy.data.objects:
 if a.select_get():a.select_set(False)
collections=[c for c in bpy.data.collections if c.get('asset_id') and (not args.ids or c['asset_id'] in args.ids)]
# Exclude off-batch collections from evaluated layer, without deleting their objects.
# This keeps the dependency graph and animation sampler lean for parallel zone exports.
chosen=set(collections)
asset_layers={}
def exclude_unselected(lc):
 for child in lc.children:
  if child.collection.get('asset_id'):
   asset_layers[child.collection]=child
   child.exclude=True
  else:exclude_unselected(child)
exclude_unselected(view.layer_collection)
view.update()
results=[];prior=None
report=root/args.report
entries={x['id']:x for x in json.loads(report.read_text())} if report.exists() else {}
def persist(row):
 entries[row['id']]=row;tmp=report.with_suffix('.tmp')
 tmp.write_text(json.dumps(sorted(entries.values(),key=lambda x:x['id']),ensure_ascii=False,indent=2));os.replace(tmp,report)
for c in sorted(collections,key=lambda c:c['asset_id']):
 slug=c['asset_id'];path=out/(slug+'.glb')
 if args.skip_existing and path.exists() and entries.get(slug,{}).get('bytes')==path.stat().st_size:
  with path.open('rb') as f:
   if f.read(4)==b'glTF':continue
 if prior is not None:asset_layers[prior].exclude=True
 asset_layers[c].exclude=False;prior=c;view.update()
 objects=[o for o in c.all_objects if o.type in {'MESH','CURVE','FONT','SURFACE','META','EMPTY','ARMATURE'}]
 if not objects:
  print('EMPTY',slug,flush=True);continue
 anchor=Vector([c.get('anchor_x',0),c.get('anchor_y',0),c.get('anchor_z',0)])
 selected=set(objects);parents=[]
 animated=any(o.animation_data and (o.animation_data.action or len(o.animation_data.nla_tracks) or len(o.animation_data.drivers)) for o in objects)
 # A single unanimated origin wrapper transforms absolute local tracks into
 # asset-local space without touching any F-curves or animation keys.
 pivot=bpy.data.objects.new('ASSET_LOCAL_ORIGIN_'+slug,None);scene.collection.objects.link(pivot);pivot.location=-anchor
 pivot['asset_id']=slug;pivot['anchor_blender_m']=list(anchor);pivot.select_set(True)
 for o in objects:
  if o.parent not in selected:
   parents.append((o,o.parent,o.matrix_parent_inverse.copy(),o.matrix_basis.copy()))
   o.parent=pivot;o.matrix_parent_inverse=Matrix.Identity(4)
  o.hide_set(False);o.select_set(True)
 view.objects.active=objects[0];view.update();started=time.monotonic()
 try:
  bpy.ops.export_scene.gltf(filepath=str(path.resolve()),export_format='GLB',use_selection=True,
    export_yup=True,export_apply=True,export_extras=True,export_materials='EXPORT',
    export_animations=animated,export_animation_mode='SCENE',export_frame_range=True,export_frame_step=2,export_anim_scene_split_object=False,export_anim_slide_to_zero=True,export_current_frame=True,export_optimize_animation_size=True,export_cameras=False,export_lights=False,
    export_image_format='AUTO')
  results.append({'id':slug,'file':str(path.relative_to(root)),'objects':len(objects),'animated':animated,'bytes':path.stat().st_size,'elapsed_seconds':round(time.monotonic()-started,3)})
  persist(results[-1])
  print('EXPORTED',slug,len(objects),path.stat().st_size,flush=True)
 finally:
  for o,parent,inv,basis in parents:
   o.parent=parent;o.matrix_parent_inverse=inv;o.matrix_basis=basis
  bpy.data.objects.remove(pivot,do_unlink=True)
  scene.frame_set(1)
  for o in objects:o.select_set(False)
  view.update()
# Merge with earlier successful batches or reruns, preserve exact file data.
print('EXPORT BATCH COMPLETE',len(entries),flush=True)
