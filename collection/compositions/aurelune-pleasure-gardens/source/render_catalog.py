"""Actual isolated asset thumbnails from the master .blend, with optional cutaway roofs.
No concept-image substitution. Safe to render by zone.
"""
import bpy,math,sys,argparse
from pathlib import Path
from mathutils import Vector
ap=argparse.ArgumentParser()
ap.add_argument('--out',required=True);ap.add_argument('--zone',nargs='*');ap.add_argument('--ids',nargs='*');ap.add_argument('--samples',type=int,default=18);ap.add_argument('--width',type=int,default=360);ap.add_argument('--height',type=int,default=290);ap.add_argument('--cutaways',action='store_true');ap.add_argument('--resume',action='store_true')
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene;scene.frame_set(1);scene.use_nodes=False;scene.cycles.use_denoising=False;scene.cycles.samples=args.samples;scene.cycles.adaptive_threshold=.06
scene.render.resolution_x=args.width;scene.render.resolution_y=args.height;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.30
sun=bpy.data.lights.get('Warm low sun')
if sun:sun.energy=2.5;sun.color=(1.0,.88,.74)
stage=bpy.data.collections['PRESENTATION__LIGHTS_CAMERAS']
cc=bpy.data.cameras.new('Catalogue Camera');cam=bpy.data.objects.new('Catalogue Camera',cc);stage.objects.link(cam);scene.camera=cam;cc.type='ORTHO';cc.clip_start=.001;cc.clip_end=14000
floor=bpy.data.objects.get('Pale atmospheric ground backdrop')
if floor:
 mat=floor.data.materials[0];bs=mat.node_tree.nodes.get('Principled BSDF')
 if bs:bs.inputs['Base Color'].default_value=(.225,.31,.31,1)
scene.view_settings.exposure=-.12
scene.cycles.sample_clamp_indirect=2.5;scene.cycles.blur_glossy=.65
colls=[c for c in bpy.data.collections if c.get('asset_id')]
layer={}
def register(lc):
 layer[lc.collection]=lc
 for child in lc.children:register(child)
register(bpy.context.view_layer.layer_collection)
selected=[c for c in colls if (not args.zone or c.get('zone') in args.zone) and (not args.ids or c['asset_id'] in args.ids)]
GEO={'MESH','CURVE','FONT','SURFACE','META'}
def bounds(objects,deps):
 pts=[]
 for o in objects:
  if o.type not in GEO or o.hide_render:continue
  ev=o.evaluated_get(deps)
  if ev.type=='EMPTY':continue
  if ev.type=='CURVE':
   tmp=ev.to_mesh()
   try:pts.extend(ev.matrix_world@v.co for v in tmp.vertices)
   finally:ev.to_mesh_clear()
   continue
  for p in ev.bound_box:pts.append(ev.matrix_world@Vector(p))
 if not pts:return None
 lo=Vector([min(v[i] for v in pts) for i in range(3)]);hi=Vector([max(v[i] for v in pts) for i in range(3)])
 return lo,hi
for c in sorted(selected,key=lambda c:(c.get('zone',''),c['asset_id'])):
 slug=c['asset_id'];folder=out/c.get('zone','other');folder.mkdir(exist_ok=True)
 for other in colls:
  other.hide_render=other!=c
  if other in layer:layer[other].exclude=other!=c
 objects=list(c.all_objects)
 saved={o:o.hide_render for o in objects if o is not None}
 for o in saved:o.hide_render=False
 modes=['exterior']
 if args.cutaways and any(o.name.upper().startswith('ROOF_') for o in objects if o):modes.append('cutaway')
 for mode in modes:
  path=folder/(slug+('-cutaway' if mode=='cutaway' else '')+'.png')
  if args.resume and path.exists():continue
  for o in saved:o.hide_render=(mode=='cutaway' and o.name.upper().startswith('ROOF_'))
  bpy.context.view_layer.update()
  deps=bpy.context.evaluated_depsgraph_get();bb=bounds(objects,deps)
  if bb is None:print('Skip empty',slug,flush=True);continue
  lo,hi=bb;center=(lo+hi)/2;dim=hi-lo;span=max(dim.x,dim.y,dim.z,.025)
  dz=2.15 if mode=='cutaway' or dim.z<span*.15 else 1.05
  direction=Vector((1.1,-1.65,dz)).normalized()
  cam.location=center+direction*(span*1.65+max(.15,span*.12))
  cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
  inv=cam.rotation_euler.to_matrix().transposed();coords=[inv@(Vector((x,y,z))-center) for x in (lo.x,hi.x) for y in (lo.y,hi.y) for z in (lo.z,hi.z)]
  width=max(t.x for t in coords)-min(t.x for t in coords);height=max(t.y for t in coords)-min(t.y for t in coords)
  cc.ortho_scale=max(width,height*args.width/args.height)*1.19+max(.008,span*.04)
  if floor:
   floor.location.x=center.x;floor.location.y=center.y;floor.location.z=lo.z-.3-max(.008,span*.009)
  # Stage lights scale with asset extents so small indoor models remain legible.
  for name,offset,mul,col in [('Sky blue soft fill',(.8,-.8,1.5),31,(.80,.88,1.0)),('Diffuse peach rim',(-.8,1.0,1.0),23,(1.0,.86,.72))]:
   ob=bpy.data.objects.get(name)
   if ob:
    ob.location=center+Vector(offset)*(span+max(.36,span*.15));ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler();ob.data.energy=mul*(span+max(.36,span*.15))**2;ob.data.size=(span+max(.36,span*.15))*.8;ob.data.color=col
  scene.render.filepath=str(path.resolve())
  bpy.ops.render.render(write_still=True);print('CATALOG_RENDER',slug,mode,path,flush=True)
 for o,v in saved.items():o.hide_render=v
print('CATALOGUE DONE',len(selected),flush=True)
