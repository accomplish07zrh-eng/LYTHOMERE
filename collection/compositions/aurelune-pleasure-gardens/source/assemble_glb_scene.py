"""Reassemble independently exported GLBs into editable Blender collections.
Use the repository reassemble.py first if the archive is split. No original
master/source is required. Can import only selected districts or individual props."""
import bpy,sys,argparse,json,tempfile,zipfile,hashlib
from pathlib import Path
from mathutils import Vector
ap=argparse.ArgumentParser()
ap.add_argument('--collection',required=True,help='Path to the work directory with asset-index.json and packs/')
ap.add_argument('--out',required=True);ap.add_argument('--zones',nargs='*');ap.add_argument('--ids',nargs='*');ap.add_argument('--loose-assets',help='Optional directory of directly exported .glb files for development')
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
R=Path(args.collection).resolve();O=Path(args.out).resolve();O.parent.mkdir(parents=True,exist_ok=True)
idx=json.loads((R/'asset-index.json').read_text());items=idx['assets']
bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene
scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1;scene.render.fps=24;scene.frame_start=0;scene.frame_end=480
selected=[a for a in items if (not args.zones or a['zone'] in args.zones) and (not args.ids or a['id'] in args.ids)]
if not selected:raise ValueError('No assets selected.')
zones={}
with tempfile.TemporaryDirectory() as temp:
 for a in selected:
  # Check immutable export hash whenever present.
  path=Path(temp)/f"{a['id']}.glb"
  if args.loose_assets:path=Path(args.loose_assets)/path.name
  else:
   with zipfile.ZipFile(R/a['pack']) as pack:path.write_bytes(pack.read(a['glb']))
  if a.get('sha256') and hashlib.sha256(path.read_bytes()).hexdigest()!=a['sha256']:raise ValueError('Asset checksum mismatch: '+a['id'])
  previous=set(bpy.data.objects)
  bpy.ops.import_scene.gltf(filepath=str(path))
  imported=set(bpy.data.objects)-previous
  if not imported:raise RuntimeError('No objects imported: '+a['id'])
  zone=zones.get(a['zone'])
  if zone is None:
   zone=bpy.data.collections.new('ZONE__'+a['zone']);scene.collection.children.link(zone);zones[a['zone']]=zone
  dest=bpy.data.collections.new('asset__'+a['id']);zone.children.link(dest)
  for k in ('id','title','kind','zone','host_asset_id'):
   if a.get(k) is not None:dest['asset_id' if k=='id' else k]=a[k]
  dest['anchor_blender_m']=a['anchor_blender_m'];dest.asset_mark()
  # Unanimated translation applied outside any GLB-local animation transform.
  anchor=bpy.data.objects.new('PLACEMENT_'+a['id'],None);dest.objects.link(anchor)
  anchor.location=Vector(a['anchor_blender_m']);anchor.empty_display_size=.25
  for o in imported:
   if o.parent not in imported:o.parent=anchor
   for col in list(o.users_collection):col.objects.unlink(o)
   dest.objects.link(o)
  print('ASSEMBLED',a['id'],len(imported),flush=True)
scene.frame_set(0);bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(O),compress=True)
print('ASSEMBLED SCENE',len(selected),'assets',len(bpy.data.objects),'objects')
