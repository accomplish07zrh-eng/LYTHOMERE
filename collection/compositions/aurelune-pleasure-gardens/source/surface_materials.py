"""Bake authored seamless surface images into editable Blender materials + UVs.
Works on arbitrary generated meshes without UVs, based on local planar face frames.
Textures are original procedural PBR maps. High-res .blend packs the images; GLBs use a separate runtime tier.
"""
from pathlib import Path
import json, zipfile, numpy as np, bpy

ROOT=Path(__file__).resolve().parent
def ensure_textures():
 if not (ROOT/'textures'/'texture-index.json').exists():
  with zipfile.ZipFile(ROOT/'textures.zip') as z:z.extractall(ROOT)
 return json.loads((ROOT/'textures'/'texture-index.json').read_text())
def apply():
 specs=ensure_textures();chosen={}
 for key,v in specs.items():
  m=bpy.data.materials.get('LYT_'+key)
  if m:chosen[m.name]=(key,v)
 # UVs on actual mesh datablocks. Multiple object instances retain consistent local scale.
 nmesh=0;npofs=0
 for me in list(bpy.data.meshes):
  if not len(me.polygons) or not len(me.loops):continue
  names=[ma.name if ma else '' for ma in me.materials]
  if not any(n in chosen for n in names):continue
  n=len(me.polygons);nl=len(me.loops)
  co=np.empty(len(me.vertices)*3,dtype=np.float32)
  me.vertices.foreach_get('co',co);co=co.reshape(-1,3)
  idx=np.empty(nl,dtype=np.int32);me.loops.foreach_get('vertex_index',idx);p=co[idx]
  loops=np.empty(n,dtype=np.int32);norm=np.empty(n*3,dtype=np.float32);mi=np.empty(n,dtype=np.int32)
  me.polygons.foreach_get('loop_total',loops);me.polygons.foreach_get('normal',norm);me.polygons.foreach_get('material_index',mi)
  dom=np.argmax(np.abs(norm.reshape(-1,3)),axis=1)
  axis=np.repeat(dom,loops);matidx=np.repeat(mi,loops)
  scale=np.array([chosen[name][1]['repeat_m'] if name in chosen else 1. for name in names] or [1.], dtype=np.float32)
  matidx=np.clip(matidx,0,len(scale)-1);s=scale[matidx]
  # Face-local box projection, axis dependent. Textured geometry remains true-meter scale.
  uv=np.empty((nl,2),dtype=np.float32)
  uv[:,0]=np.where(axis==0,p[:,1],p[:,0])/s
  uv[:,1]=np.where(axis==2,p[:,1],p[:,2])/s
  layer=me.uv_layers.get('LYT_Surface')
  if layer is None:layer=me.uv_layers.new(name='LYT_Surface',do_init=False)
  layer.data.foreach_set('uv',uv.ravel());me.uv_layers.active=layer
  try:layer.active_render=True
  except:pass
  nmesh+=1;npofs+=n
 # UV-mapped PBR graph known to be portable through Blender's glTF exporter.
 for mname,(key,v) in chosen.items():
  m=bpy.data.materials[mname];m.use_nodes=True;nt=m.node_tree;bs=nt.nodes.get('Principled BSDF')
  if bs is None:continue
  for nm in ('Base Color','Roughness','Normal'):
   for link in list(bs.inputs[nm].links):nt.links.remove(link)
  uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map='LYT_Surface';uv.label='Original meter-scale surface UV'
  uv.location=(-900,0)
  for i,(kind,socket) in enumerate([('base','Base Color'),('roughness','Roughness'),('normal','Normal')]):
   f=ROOT/'textures'/v[kind]
   img=bpy.data.images.load(str(f),check_existing=True);img.name='LYT_TEX_'+key+'_'+kind
   img.colorspace_settings.name='sRGB' if kind=='base' else 'Non-Color'
   if not img.packed_file:img.pack()
   tex=nt.nodes.new('ShaderNodeTexImage');tex.image=img;tex.extension='REPEAT';tex.interpolation='Linear';tex.label='LYTHOMERE '+key+' '+kind
   tex.location=(-650,280-310*i);nt.links.new(uv.outputs['UV'],tex.inputs['Vector'])
   if kind=='normal':
    normal=nt.nodes.new('ShaderNodeNormalMap');normal.uv_map='LYT_Surface';normal.inputs['Strength'].default_value=.55 if key.startswith('water') else .28
    normal.location=(-300,-360);nt.links.new(tex.outputs['Color'],normal.inputs['Color']);nt.links.new(normal.outputs['Normal'],bs.inputs[socket])
   else:nt.links.new(tex.outputs['Color'],bs.inputs[socket])
  m['lythomere_surface_set']=key
 print('TEXTURED',len(chosen),'materials',nmesh,'mesh datablocks',npofs,'faces',flush=True)
def swap_runtime_images():
 """Use portable 160px PBR maps for GLB while preserving the high-res .blend."""
 specs=ensure_textures()
 for m in bpy.data.materials:
  key=m.get('lythomere_surface_set')
  if not key or key not in specs or not m.use_nodes:continue
  for node in m.node_tree.nodes:
   if node.type!='TEX_IMAGE' or not node.image or not node.image.name.startswith('LYT_TEX_'):continue
   kind=node.image.name.removeprefix('LYT_TEX_'+key+'_')
   if kind not in specs[key]:continue
   p=ROOT/'textures_runtime'/specs[key][kind]
   if not p.exists():continue
   im=bpy.data.images.load(str(p),check_existing=True)
   im.name='LYT_RUNTIME_'+key+'_'+kind;im.colorspace_settings.name='sRGB' if kind=='base' else 'Non-Color'
   node.image=im
