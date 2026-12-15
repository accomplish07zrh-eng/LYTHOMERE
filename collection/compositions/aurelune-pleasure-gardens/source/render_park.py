"""Render actual loaded .blend via Blender. No placeholder/AI image substitution."""
import bpy,sys,argparse,math
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);ap.add_argument('--view',default='grand');ap.add_argument('--width',type=int,default=1600);ap.add_argument('--height',type=int,default=1150);ap.add_argument('--samples',type=int,default=24);ap.add_argument('--adaptive',type=float,default=.055);ap.add_argument('--night',action='store_true');ap.add_argument('--roof-cut',action='store_true');ap.add_argument('--camera',nargs=6,type=float);ap.add_argument('--lens',type=float,default=24);ap.add_argument('--ortho-scale',type=float);ap.add_argument('--frame',type=int,default=1);ap.add_argument('--interior-id');ap.add_argument('--show-hills',action='store_true');ap.add_argument('--keep-ids',nargs='*',default=[]);ap.add_argument('--dof',type=float);ap.add_argument('--exposure',type=float);ap.add_argument('--dusk',action='store_true');ap.add_argument('--storybook',action='store_true');ap.add_argument('--edge-fog',type=float,default=.48);ap.add_argument('--sea',action='store_true');ap.add_argument('--zone-mask',nargs='*');ap.add_argument('--overview-lod',type=float,default=0.0);ap.add_argument('--asset-mask',nargs='*')
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
scene=bpy.context.scene
if args.storybook:args.dusk=True
keys={'grand':'01 Grand panorama','main':'01A Main park panorama','annex':'11 Cloud Island','west':'12 Mist Island','sky':'02 Site overview','central':'03 Central Aurelune','thrills':'04 Thrill ridge','water':'05 Water harbor','fantasy':'06 Wonder gardens','interiors':'07 Theatre quarter','cutaway':'08 Indoor cutaway','arrival':'09 Arrival vista','twilight':'10 Twilight promenade'}
scene.camera=bpy.data.objects[keys[args.view]];scene.frame_set(args.frame)
if args.view=='main':
 for c in bpy.data.collections:
  if c.get('zone','').startswith(('east-island','island-north','island-south','cloud-island','west-island','west-north','west-south')) or (c.get('asset_id') and abs(c.get('anchor_x',0))>500):
   c.hide_render=True
if args.zone_mask or args.asset_mask:
 for c in bpy.data.collections:
  if c.get('asset_id') and not ((args.zone_mask and c.get('zone') in args.zone_mask) or (args.asset_mask and c.get('asset_id') in args.asset_mask)):
   c.hide_render=True
if args.show_hills:
 c=bpy.data.collections.get('asset__aurelune-distant-hills')
 if c:
  for o in list(c.all_objects):
   if o:o.hide_render=False
if args.camera:
 from mathutils import Vector
 from mathutils import Quaternion
 cam=scene.camera;cam.location=args.camera[:3];cam.rotation_euler=(Vector(args.camera[3:])-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO' if args.ortho_scale else 'PERSP';cam.data.lens=args.lens;cam.data.clip_start=.002 if args.interior_id else .04
 if args.ortho_scale:cam.data.ortho_scale=args.ortho_scale
if args.interior_id:
 c=bpy.data.collections.get('asset__'+args.interior_id)
 if c is None:raise ValueError('Missing interior '+args.interior_id)
 for col in bpy.data.collections:
  if col.get('asset_id') and col!=c and col.get('asset_id') not in args.keep_ids and col.get('host_asset_id')!=args.interior_id:col.hide_render=True
 for n in ('Warm low sun','Sky blue soft fill','Diffuse peach rim'):
  ob=bpy.data.objects.get(n)
  if ob:ob.hide_render=True
 scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.18
 scene.cycles.diffuse_bounces=2;scene.cycles.glossy_bounces=2;scene.cycles.sample_clamp_indirect=2;scene.cycles.blur_glossy=1
 scene.use_nodes=False
if args.roof_cut or (args.view=='cutaway' and not args.interior_id):
 for obj in list(bpy.data.objects):
  if obj and obj.name.upper().startswith('ROOF_'):
   if args.roof_cut or any(c.get('zone') in ('indoor-quarter','social-quarter') for c in obj.users_collection):obj.hide_render=True
 # Keep only indoor quarter roofs cut where builder assigned prefix; all spaces maintain actual walls.
if args.view=='cutaway' and not args.interior_id:
 for ob in bpy.data.objects:
  if ob.type=='LIGHT' and ob.name.startswith('INTERIOR_LIGHT_'):ob.data.energy*=.21
 scene.cycles.sample_clamp_direct=7.5;scene.cycles.sample_clamp_indirect=2;scene.cycles.blur_glossy=.6
 for m in bpy.data.materials:
  try:m.cycles.emission_sampling='NONE'
  except Exception:pass
if args.night or args.dusk:
 sun=bpy.data.lights['Warm low sun'];sun.energy=.50 if args.night else 1.9;sun.color=(1,.68,.47)
 from mathutils import Vector
 s=bpy.data.objects['Warm low sun'];s.location=(-850,-360,130);s.rotation_euler=(Vector((0,0,0))-s.location).to_track_quat('-Z','Y').to_euler()
 bg=scene.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.28,.45,.68,1);bg.inputs['Strength'].default_value=.28 if args.night else .48
 bpy.data.lights['Sky blue soft fill'].energy=550000 if args.night else 850000
 bpy.data.lights['Diffuse peach rim'].energy=300000 if args.night else 620000
 scene.view_settings.exposure=.38 if args.night else .20
 scene.cycles.sample_clamp_indirect=2.5;scene.cycles.sample_clamp_direct=8;scene.cycles.blur_glossy=.65
 for ob in bpy.data.collections['PRESENTATION__LIGHTS_CAMERAS'].objects:
  if ob.name.startswith('NIGHT_'):
   if args.view=='main' and abs(ob.location.x)>500:continue
   ob.hide_render=False
   ob.hide_set(False)
   if args.dusk:ob.data.energy*=.5
 for n in scene.node_tree.nodes:
  if n.bl_idname=='CompositorNodeGlare':n.threshold=1.8;n.mix=-.85 if args.night else -.90
 stage_mat=bpy.data.materials.get('LYT_display-stage')
 if stage_mat:
  b=stage_mat.node_tree.nodes.get('Principled BSDF')
  if b:b.inputs['Base Color'].default_value=(.12,.16,.24,1) if args.night else (.35,.38,.43,1)
if args.sea and not args.interior_id:
 from mathutils import Vector
 stage=bpy.data.objects.get('Pale atmospheric ground backdrop')
 if stage:
  stage.location.z=-2.55;stage.scale.x=2.5;stage.scale.y=2.5
  mat=bpy.data.materials.get('LYT_display-stage')
  nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF')
  near=(.066,.23,.28,1) if not (args.night or args.dusk) else (.025,.07,.12,1)
  far=(.23,.39,.48,1) if not (args.night or args.dusk) else (.11,.16,.25,1)
  bs.inputs['Base Color'].default_value=near
  distance=nt.nodes.new('ShaderNodeCameraData');ramp=nt.nodes.new('ShaderNodeMapRange')
  ramp.inputs['From Min'].default_value=650;ramp.inputs['From Max'].default_value=3200;ramp.clamp=True
  nt.links.new(distance.outputs['View Distance'],ramp.inputs['Value'])
  fog=nt.nodes.new('ShaderNodeMixRGB');fog.blend_type='MIX';fog.inputs[1].default_value=near;fog.inputs[2].default_value=far
  nt.links.new(ramp.outputs['Result'],fog.inputs[0]);nt.links.new(fog.outputs[0],bs.inputs['Base Color'])
  bs.inputs['Roughness'].default_value=.29;bs.inputs['Metallic'].default_value=.18
  tc=nt.nodes.new('ShaderNodeTexCoord');n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=160;n.inputs['Detail'].default_value=2.4;n.inputs['Roughness'].default_value=.54
  nt.links.new(tc.outputs['Generated'],n.inputs['Vector'])
  bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.23;bump.inputs['Distance'].default_value=.16;nt.links.new(n.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
# Photographic background only: keep physically-authored ambient illumination
# unchanged while using a real radiance sky in camera / glossy rays.
if not args.interior_id and (args.camera or args.sea or args.view=='twilight'):
 w=scene.world;nt=w.node_tree;ambient=nt.nodes.get('Background')
 output=nt.nodes.get('World Output')
 skybg=nt.nodes.new('ShaderNodeBackground');skybg.name='Camera atmospheric sky'
 if args.night:
  tc=nt.nodes.new('ShaderNodeTexCoord');sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Normal'],sep.inputs[0])
  ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=0.;ramp.color_ramp.elements[0].color=(.020,.041,.10,1);ramp.color_ramp.elements[1].position=1.;ramp.color_ramp.elements[1].color=(.003,.011,.043,1)
  nt.links.new(sep.outputs['Z'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],skybg.inputs['Color']);skybg.inputs['Strength'].default_value=.55
 else:
  sky=nt.nodes.new('ShaderNodeTexSky');sky.sky_type='NISHITA'
  sky.sun_elevation=.055 if args.dusk else .55;sky.sun_rotation=math.radians(238)
  sky.sun_disc=False;sky.air_density=1.;sky.dust_density=1.6 if args.dusk else .65;sky.ozone_density=1.
  nt.links.new(sky.outputs['Color'],skybg.inputs['Color']);skybg.inputs['Strength'].default_value=.20 if args.dusk else .38
 lightpath=nt.nodes.new('ShaderNodeLightPath');mixw=nt.nodes.new('ShaderNodeMixShader')
 nt.links.new(lightpath.outputs['Is Camera Ray'],mixw.inputs[0]);nt.links.new(ambient.outputs[0],mixw.inputs[1]);nt.links.new(skybg.outputs[0],mixw.inputs[2]);nt.links.new(mixw.outputs[0],output.inputs['Surface'])
 if args.camera and not args.sea:
  floor=bpy.data.objects.get('Pale atmospheric ground backdrop')
  if floor:floor.scale.x=2;floor.scale.y=2
if args.view in ('main','grand','sky'):
 scene.world.mist_settings.start=1300;scene.world.mist_settings.depth=1950
elif args.view!='twilight':
 scene.world.mist_settings.start=450;scene.world.mist_settings.depth=1000
# Overview-only display LOD: meshes smaller than the requested projected
# pixel size cannot resolve at this distance. Omit their render visibility,
# never delete or change the actual Blender/GLB geometry. Close-ups use zero LOD.
if args.overview_lod>0 and scene.camera.data.type=='ORTHO':
 cutoff=scene.camera.data.ortho_scale/args.width*args.overview_lod
 hide=[];hide_collections=[]
 # Read all geometry bounds before modifying visibility, so we never provoke
 # hundreds of dependency graph updates while querying subsequent objects.
 for c in bpy.data.collections:
  if not c.get('asset_id') or c.hide_render:continue
  geo=[o for o in c.all_objects if o.type in ('MESH','CURVE','FONT','SURFACE','META')]
  if not geo:continue
  small=[]
  for o in geo:
   if o.hide_render:small.append(o);continue
   bb=o.bound_box;sc=o.matrix_world.to_scale()
   d=math.sqrt(sum(((max(p[i] for p in bb)-min(p[i] for p in bb))*sc[i])**2 for i in range(3)))
   if d<cutoff:small.append(o)
  if len(small)==len(geo):hide_collections.append(c)
  else:hide.extend(o for o in small if not o.hide_render)
 for c in hide_collections:c.hide_render=True
 for o in hide:o.hide_render=True
 print('OVERVIEW SUBPIXEL LOD',len(hide),'objects &',len(hide_collections),'whole collections under',round(cutoff,3),'m diagonal',flush=True)
scene.cycles.use_auto_tile=True;scene.cycles.tile_size=1024
# Drop masked asset layers from the evaluated depsgraph as well as render list.
# For indoor detail shots this avoids processing tens of thousands of off-camera objects.
def prune(layer):
 for child in layer.children:
  if child.collection.get('asset_id') and child.collection.hide_render:child.exclude=True
  else:prune(child)
prune(bpy.context.view_layer.layer_collection);bpy.context.view_layer.update()
if args.dof:
 scene.camera.data.dof.use_dof=True;scene.camera.data.dof.focus_distance=args.dof;scene.camera.data.dof.aperture_fstop=11
# near surfaces retain contrast, rather than a uniform grey veil
if not args.night and not args.dusk and not args.interior_id:
 try:scene.view_settings.look='AgX - High Contrast'
 except:pass
 scene.view_settings.exposure=.12
if args.storybook:
 # Cool evening ambient and warm local practical lamps. Day/dusk rig remains
 # separate from portable assets; selected scenery is genuinely rendered.
 scene.view_settings.exposure=.10
 scene.cycles.sample_clamp_direct=5;scene.cycles.sample_clamp_indirect=2;scene.cycles.blur_glossy=.7
 try:scene.view_settings.look='AgX - Medium High Contrast'
 except:pass
 sun=bpy.data.lights.get('Warm low sun')
 if sun:sun.energy=1.45;sun.color=(1,.78,.57)
 bg=scene.world.node_tree.nodes.get('Background')
 if bg:bg.inputs['Color'].default_value=(.28,.42,.67,1);bg.inputs['Strength'].default_value=.53
 bpy.data.lights['Sky blue soft fill'].energy=1050000
 bpy.data.lights['Diffuse peach rim'].energy=540000
 # Supplemental point lights correspond to actual visible modeled bulbs only.
 # Do not add virtual light where no fixture exists.
 from mathutils import Vector
 stage=bpy.data.collections['PRESENTATION__LIGHTS_CAMERAS']
 center=Vector(args.camera[3:]) if args.camera else Vector((0,0,0));nearby=[]
 key=bpy.data.lights.new('STORY_Amber soft key','AREA');key.shape='DISK';key.size=72;key.energy=125000;key.color=(1,.75,.48)
 ko=bpy.data.objects.new(key.name,key);stage.objects.link(ko);ko.location=center+Vector((-45,-76,82));ko.rotation_euler=(center-ko.location).to_track_quat('-Z','Y').to_euler()
 for c in bpy.data.collections:
  if not c.get('asset_id') or c.hide_render or c.get('kind')=='terrain':continue
  for ob in c.all_objects:
   if ob.type!='MESH' or ob.hide_render:continue
   name=ob.name.lower()
   if not any(k in name for k in ('lamp','globe','lantern','bulb','window','warm glass','beacon')):continue
   if not any(m and m.name=='LYT_light' for m in ob.data.materials):continue
   loc=ob.matrix_world.translation
   if (loc-center).length>75 or any((loc-q).length<5 for q in nearby):continue
   nearby.append(loc.copy())
   l=bpy.data.lights.new('STORY_PRACTICAL_%02d'%len(nearby),'POINT');l.energy=220;l.color=(1,.59,.29);l.shadow_soft_size=.65
   o=bpy.data.objects.new(l.name,l);stage.objects.link(o);o.location=loc+Vector((0,0,.1))
   if len(nearby)>=35:break
  if len(nearby)>=35:break
 print('STORY PRACTICAL LIGHTS',len(nearby),flush=True)
# Compositor: preserve actual render, add selective cool edge haze only,
# never a uniform layer over the modeled foreground.
if scene.use_nodes and not args.interior_id:
 nt=scene.node_tree
 for nd in nt.nodes:
  if nd.bl_idname=='CompositorNodeMath' and nd.operation=='MULTIPLY':nd.inputs[1].default_value=.025 if args.storybook else .04
  if args.storybook and nd.bl_idname=='CompositorNodeGlare':nd.threshold=1.6;nd.mix=-.83
 composite=next((n for n in nt.nodes if n.bl_idname=='CompositorNodeComposite'),None)
 if composite and composite.inputs['Image'].links:
  src=composite.inputs['Image'].links[0].from_socket
  sat=nt.nodes.new('CompositorNodeHueSat');sat.inputs['Saturation'].default_value=1.17 if not args.storybook else 1.11
  nt.links.new(src,sat.inputs['Image']);last=sat.outputs['Image']
  if args.storybook and args.edge_fog>0:
   # Explicit render-sized falloff: center is mathematically zero fog.
   # Blender 4.3 EllipseMask units varied with output size; an explicit mask
   # avoids a washed-out full frame. Only the outer edges are misted.
   import numpy as np
   yy,xx=np.mgrid[0:args.height,0:args.width];u=(xx/(args.width-1)-.5)*2;v=(yy/(args.height-1)-.53)*2
   radius=np.sqrt((u/1.02)**2+(v/.97)**2)
   t=np.clip((radius-.76)/.60,0,1);f=(t*t*(3-2*t)*args.edge_fog).astype('float32')
   rgba=np.empty((args.height,args.width,4),dtype='float32');rgba[:,:,:3]=f[:,:,None];rgba[:,:,3]=f
   im=bpy.data.images.new('STORY Edge mist mask',width=args.width,height=args.height,alpha=True,float_buffer=True);im.pixels.foreach_set(rgba.ravel());im.update()
   mask=nt.nodes.new('CompositorNodeImage');mask.image=im
   mix=nt.nodes.new('CompositorNodeMixRGB');mix.blend_type='MIX';mix.inputs[2].default_value=(.40,.50,.64,1)
   nt.links.new(mask.outputs['Alpha'],mix.inputs[0]);nt.links.new(last,mix.inputs[1]);last=mix.outputs[0]
  nt.links.new(last,composite.inputs['Image'])
if args.exposure is not None:scene.view_settings.exposure=args.exposure
scene.cycles.use_denoising=False;scene.cycles.adaptive_threshold=args.adaptive;scene.cycles.adaptive_min_samples=8;scene.cycles.samples=args.samples;scene.render.resolution_x=args.width;scene.render.resolution_y=args.height;scene.render.resolution_percentage=100
if hasattr(scene.cycles,'caustics_reflective'):scene.cycles.caustics_reflective=False;scene.cycles.caustics_refractive=False
scene.render.filepath=str(Path(args.out).resolve())
bpy.ops.render.render(write_still=True)
