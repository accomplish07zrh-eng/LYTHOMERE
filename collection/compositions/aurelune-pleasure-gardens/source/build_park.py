"""Build LYTHOMERE · 浮光乐园 from authored procedural modules into an editable .blend.
Usage: blender -b -t 6 --python-exit-code 1 -P build_park.py -- --out out [--only landscape]"""
import sys, os, math, time, json, argparse, importlib, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
import bpy
from mathutils import Vector
from park_common import *
ap=argparse.ArgumentParser();ap.add_argument('--out',default=str(ROOT/'out'));ap.add_argument('--only',nargs='*');ap.add_argument('--quick',action='store_true');ap.add_argument('--infill',action='store_true');ap.add_argument('--details',nargs='*');ap.add_argument('--motions',nargs='*');args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
OUT=Path(args.out).resolve();OUT.mkdir(parents=True,exist_ok=True)

# Fresh blank scene with stable deterministic output; the full original modeling scripts form the procedural source.
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC';scene.unit_settings.length_unit='METERS';scene.unit_settings.scale_length=1
scene['title']='LYTHOMERE · Aurelune Pleasure Gardens / 璃境 · 浮光乐园'
scene['art_direction']='Detailed, coherent, poetic and gently veiled. Original large-scale theme park; model in meters, X east Y north Z up.'
scene['site_bounds_m']='Main 960×820m guest core, east and west 330×710m cores, two canals with six bridges; organically extended shoreline; actual area audited.'
scene['export_axis']='glTF +Y up, world +Z south; see asset index for per-facility pivots'
mods=['landscape','central','fantasy','thrills','water','interiors','promenade','social','annex','island_north','island_south','west_annex','west_north','west_south']
detail_modules=args.details if args.details is not None else (['central_detail','thrill_detail','water_detail','fantasy_detail','indoor_detail','park_details','park_transit_detail','island_north_detail','island_south_detail','park_micro_interiors','park_micro_outdoor','park_access_central','park_access_thrills','park_access_water','park_access_indoor','park_misty_street','park_coastline','park_guest_life'] if not args.only else [])
motion_modules=args.motions if args.motions is not None else (['motion_central','motion_thrills','motion_water','motion_fantasy','motion_interiors','motion_landscape','motion_annex','motion_island_north','motion_island_south','motion_west_north','motion_west_south'] if not args.only else [])
# Freeze the actual source dependency list before any modeling begins.
detail_modules=[n for n in detail_modules if (ROOT/(n+'.py')).exists()]
motion_modules=[n for n in motion_modules if (ROOT/(n+'.py')).exists()]
source_inputs=['park_common.py','surface_materials.py','textures.zip','build_park.py']+['zone_'+k+'.py' for k in (args.only or mods)]+[n+'.py' for n in detail_modules+motion_modules]
if args.infill or not args.only:source_inputs.append('park_infill.py')
source_hashes=lambda:{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in sorted(set(source_inputs))}
starting_source_hashes=source_hashes()

for key in (args.only or mods):
 print('BUILD START',key,flush=True);start=time.monotonic()
 mod=importlib.import_module('zone_'+key);mod.build()
 print('BUILD DONE',key,'objects',len(bpy.data.objects),'secs',round(time.monotonic()-start,2),flush=True)
# Stage optional polishing modules once validated by their authors.

if detail_modules:
 for name in detail_modules:
  if (ROOT/(name+'.py')).exists():
   print('DETAIL START',name,flush=True);t0=time.monotonic();importlib.import_module(name).build();print('DETAIL DONE',name,round(time.monotonic()-t0,2),flush=True)
if motion_modules:
 for name in motion_modules:
  if (ROOT/(name+'.py')).exists():
   print('MOTION START',name,flush=True);t0=time.monotonic();importlib.import_module(name).apply();print('MOTION DONE',name,round(time.monotonic()-t0,2),flush=True)
scene.render.fps=24;scene.frame_start=1;scene.frame_end=481;scene.frame_set(1)
if args.infill or not args.only:
 from park_infill import build as build_infill
 build_infill()
from surface_materials import apply as apply_surfaces
apply_surfaces()
# The optional surrounding ridge is an independently exportable scenery asset,
# not a distracting mass in the miniature exhibition's default composed render.
for o in list(bpy.data.collections['asset__aurelune-distant-hills'].all_objects) if bpy.data.collections.get('asset__aurelune-distant-hills') else []:
 if o is not None:o.hide_render=True
# Photographic exhibition stage, isolated from exportable assets.
stage=bpy.data.collections.new('PRESENTATION__LIGHTS_CAMERAS');scene.collection.children.link(stage)
plate=mat('display-stage','#E5DFD1',roughness=.80)
box('Pale atmospheric ground backdrop',(0,0,-14.6),(3600,3600,.6),plate,stage)
world=bpy.data.worlds.new('Aurelune atmospheric sky')
scene.world=world;world.use_nodes=True
bg=world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.48,.63,.73,1);bg.inputs['Strength'].default_value=.35
def light(name,typ,loc,target,energy,color,size=1):
 d=bpy.data.lights.new(name,typ);d.energy=energy;d.color=color
 if typ=='SUN':d.angle=size
 if typ=='AREA':d.shape='DISK';d.size=size
 o=bpy.data.objects.new(name,d);stage.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
sun=light('Warm low sun','SUN',(-800,-600,650),(0,0,0),3.5,(1.0,.80,.63),.060)
fill=light('Sky blue soft fill','AREA',(300,380,450),(0,0,15),1600000,(.72,.86,1.0),500)
rim=light('Diffuse peach rim','AREA',(-700,300,320),(0,0,0),800000,(1.0,.82,.68),500)
# Actual emissive fixture positions drive a supplementary presentation-only dusk rig.
# Exclude interior geometry; local authored venue lights remain inside the asset collections.
import random
fixture_candidates=[]
for c in bpy.data.collections:
 if not c.get('asset_id') or c.get('kind') in ('terrain','environment') or c.get('zone') in ('indoor-quarter','social-quarter','interior-props'):continue
 for o in c.all_objects:
  n=o.name.lower()
  if o.type=='MESH' and any(x in n for x in ('lamp','warm glass','lantern','globe','bulb','beacon')) and not n.startswith('roof_'):
   if any(m and m.name=='LYT_light' for m in o.data.materials):
    pos=o.matrix_world.translation.copy()
    if 1.2<pos.z<22:fixture_candidates.append((pos,o.name))
# Farthest-site selection rather than adding hundreds of near-coincident lamps.
fixture_candidates.sort(key=lambda a:a[1])
rr=random.Random(91225);rr.shuffle(fixture_candidates)
kept=[]
for p,n in fixture_candidates:
 if any((p.xy-q.xy).length<29 for q in kept):continue
 kept.append(p)
 o=light('NIGHT_%03d'%len(kept),'POINT',p+Vector((0,0,.3)),p+Vector((0,0,-1)),1200,(1,.67,.35))
 o.data.shadow_soft_size=1.35;o.hide_render=True;o.hide_set(True)
 if len(kept)>=150:break
scene['night_fixture_lights']=len(kept)
print('NIGHT FIXTURE LIGHTS',len(kept),flush=True)
def camera(name,loc,target,scale,lens=None):
 d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);stage.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.clip_end=10000;d.clip_start=.3
 if lens is None:d.type='ORTHO';d.ortho_scale=scale
 else:d.type='PERSP';d.lens=lens
 return o
cams={}
cams['grand']=camera('01 Grand panorama',(1220,-2000,1680),(0,5,20),2045)
cams['main']=camera('01A Main park panorama',(980,-1430,1180),(0,15,2),1340)
cams['annex']=camera('11 Cloud Island',(1180,-660,480),(675,0,15),820)
cams['sky']=camera('02 Site overview',(0,0,2100),(0,0,0),1900)
cams['west']=camera('12 Mist Island',(-1180,-660,480),(-675,0,15),820)
cams['central']=camera('03 Central Aurelune',(310,-550,400),(0,-10,15),740)
cams['thrills']=camera('04 Thrill ridge',(530,-240,270),(275,192,12),520)
cams['water']=camera('05 Water harbor',(520,-535,260),(275,-205,9),485)
cams['fantasy']=camera('06 Wonder gardens',(-590,-170,285),(-273,218,16),505)
cams['interiors']=camera('07 Theatre quarter',(-560,-530,285),(-270,-200,7),475)
cams['cutaway']=camera('08 Indoor cutaway',(-409,-445,180),(-270,-199,5),393)
cams['arrival']=camera('09 Arrival vista',(90,-580,95),(0,-260,9),355)
cams['twilight']=camera('10 Twilight promenade',(235,-575,175),(0,135,18),0,30)
scene.camera=cams['grand']
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=96 if not args.quick else 12
scene.cycles.use_adaptive_sampling=True;scene.cycles.adaptive_threshold=.055
scene.cycles.use_denoising=False;scene.cycles.max_bounces=6;scene.cycles.diffuse_bounces=3;scene.cycles.glossy_bounces=3;scene.cycles.transparent_max_bounces=4
scene.render.resolution_x=2000;scene.render.resolution_y=1450;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB';scene.render.film_transparent=False
scene.view_settings.view_transform='AgX'
try:scene.view_settings.look='AgX - Medium High Contrast'
except:pass
scene.view_settings.exposure=.0
# Depth-based distant haze, restrained enough to preserve the actual structural model.
scene.view_layers[0].use_pass_mist=True;world.mist_settings.start=1400;world.mist_settings.depth=1900;world.mist_settings.falloff='QUADRATIC'
scene.use_nodes=True;nt=scene.node_tree;nt.nodes.clear()
rl=nt.nodes.new('CompositorNodeRLayers');mult=nt.nodes.new('CompositorNodeMath');mult.operation='MULTIPLY';mult.inputs[1].default_value=.09;nt.links.new(rl.outputs['Mist'],mult.inputs[0])
mix=nt.nodes.new('CompositorNodeMixRGB');mix.blend_type='MIX';mix.inputs[2].default_value=(.54,.68,.74,1);nt.links.new(mult.outputs[0],mix.inputs[0]);nt.links.new(rl.outputs['Image'],mix.inputs[1])
glare=nt.nodes.new('CompositorNodeGlare');glare.glare_type='FOG_GLOW';glare.quality='MEDIUM';glare.threshold=2.5;glare.mix=-.90;nt.links.new(mix.outputs[0],glare.inputs['Image'])
out=nt.nodes.new('CompositorNodeComposite');nt.links.new(glare.outputs['Image'],out.inputs['Image'])
# Fit optional per-prop review cameras to 16:9 with a 5% border using
# actual world bounds (the artistic render presets remain independently chosen).
bpy.context.view_layer.update()
fit_count=0
for c in bpy.data.collections:
 if c.get('kind')!='prop' or not c.get('camera_xyz') or not c.get('look_at') or not c.get('lens_mm'):continue
 cam_pos=Vector(c['camera_xyz']);tgt=Vector(c['look_at'])
 if (tgt-cam_pos).length<1e-7:continue
 inv=(tgt-cam_pos).to_track_quat('-Z','Y').inverted()
 limit=0.;bad=False
 for ob in c.all_objects:
  if ob.type not in ('MESH','CURVE','FONT','SURFACE'):continue
  for corner in ob.bound_box:
   p=inv@(ob.matrix_world@Vector(corner)-cam_pos)
   if p.z>=-.001:bad=True;continue
   limit=max(limit,abs(p.x)/(-p.z),abs(p.y)*16/9/(-p.z))
 if limit>0 and not bad:
  new_lens=min(float(c['lens_mm']),16.0/limit)
  if new_lens<float(c['lens_mm'])-.005:
   c['lens_mm']=round(new_lens,2);fit_count+=1
print('FITTED MICRO REVIEW CAMERAS',fit_count,flush=True)
# Asset-index is actual collection inventory, not predicted scope.
assets=[]
for c in sorted(bpy.data.collections,key=lambda c:c.name):
 if 'asset_id' not in c:continue
 c.asset_mark()
 try:c.asset_data.description=c.get('description','')
 except Exception:pass
 objs=list(c.all_objects)
 assets.append(dict(id=c['asset_id'],title=c.get('title',c.name),kind=c.get('kind'),zone=c.get('zone'),description=c.get('description',''),collection=c.name,
        anchor_blender_m=[c.get('anchor_x',0),c.get('anchor_y',0),c.get('anchor_z',0)],
        anchor_gltf_m=[c.get('anchor_x',0),c.get('anchor_z',0),-c.get('anchor_y',0)],
        objects=len(objs),host_asset_id=c.get('host_asset_id'),prop_type=c.get('prop_type'),prop_category=c.get('prop_category'),bearing_deg=c.get('bearing_deg'),mount=c.get('mount'),placement=c.get('placement'),camera_xyz=list(c.get('camera_xyz',[])),look_at=list(c.get('look_at',[])),lens_mm=c.get('lens_mm'),motion_notes=c.get('motion_notes',c.get('animation_notes',c.get('animation',''))),animated_objects=sum(bool(o.animation_data and (o.animation_data.action or len(o.animation_data.nla_tracks))) for o in objs),roof_objects=[o.name for o in objs if o.name.upper().startswith('ROOF_')]))
(OUT/'asset-index.json').write_text(json.dumps({'title':scene['title'],'main_land_parcel_m':[960,820],'east_land_parcel_m':[330,710],'west_land_parcel_m':[330,710],'site_note':'Three organically shaped parcels connected by six bridges over two 30 m canals; actual area in audit.','animation_fps':24,'blender_frame_range':[1,481],'gltf_clip_seconds':[0,20],'assets':assets},ensure_ascii=False,indent=2))
# Exact reproducibility record for the scene-building inputs.
if source_hashes()!=starting_source_hashes:raise RuntimeError('Build inputs changed during scene construction')
build_record={'blender':bpy.app.version_string,'complete_scope':not bool(args.only) and args.details is None and args.motions is None and not args.quick,'zones':args.only or mods,'detail_modules':detail_modules,'motion_modules':motion_modules,'source_sha256':starting_source_hashes}
# Set default Blender viewport at master composition, not a close zoom.
for screen in bpy.data.screens:
 for a in screen.areas:
  if a.type=='VIEW_3D':
   a.spaces.active.region_3d.view_location=(0,0,25);a.spaces.active.region_3d.view_distance=1200
scene.render.filepath=str(OUT/'hero.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'aurelune.blend'),compress=True)
h=hashlib.sha256()
with (OUT/'aurelune.blend').open('rb') as f:
 for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
build_record['master_sha256']=h.hexdigest()
(OUT/'build-manifest.json').write_text(json.dumps(build_record,indent=2)+'\n')
print('MASTER READY',len(assets),'assets',len(bpy.data.objects),'objects',flush=True)
