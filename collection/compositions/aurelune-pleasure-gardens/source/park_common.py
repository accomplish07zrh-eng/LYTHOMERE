"""Shared procedural art kit for the original LYTHOMERE amusement park.
Blender world: meters, X east, Y north, Z up. Asset anchor = ground plane pivot.
All generated geometry is editable Blender data, no paid or external mesh sources.
"""
import bpy, math, bmesh
from mathutils import Vector
from functools import lru_cache
from math import sin,cos,pi
from contextlib import contextmanager
ZONE_ROOTS={}
MESH_CACHE={}
MATERIALS={}
PAL={
 'ivory':'#D8CDB6','cream':'#F1DFC3','sand':'#B5A386','limestone':'#D4C7AE',
 'jade':'#416E67','deep_jade':'#294C4C','mint':'#78A59B','teal':'#4E8E8F',
 'coral':'#CA8278','rose':'#BD797D','peach':'#E5AF87','terra':'#A75D54',
 'copper':'#B18257','brass':'#C6A46B','gold':'#D6BC75','ink':'#2C4045',
 'slate':'#52646B','roof':'#557481','wood':'#8B614A','lightwood':'#C39A70',
 'darkwood':'#4A3833','stone':'#AAA69A','pave':'#ADA99D','sandstone':'#BDA27C',
 'grass':'#789485','grass_dark':'#56796C','leaf':'#6C907B','leaf_light':'#94A68E',
 'flower':'#D7A3A2','lavender':'#8D8AA8','water':'#528D99','water_deep':'#397681',
 'glass':'#80AAB2','linen':'#E3D5B7','light':'#FFCB83','white':'#F8F3E6',
 'navy':'#345568','rubber':'#53585D','red':'#AF625A'
}

def _lin(c):return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
def rgb(v):
 if isinstance(v,str):
  v=PAL.get(v,v).lstrip('#');return tuple(_lin(int(v[i:i+2],16)/255) for i in (0,2,4))
 return tuple(v[:3])
def mat(key, color=None, metallic=0.0, roughness=.54, emission=0.0):
 if isinstance(key,bpy.types.Material):return key
 name='LYT_'+key
 if name in bpy.data.materials:return bpy.data.materials[name]
 v=rgb(color if color is not None else key)
 m=bpy.data.materials.new(name);m.diffuse_color=(*v,1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*v,1)
 p.inputs['Metallic'].default_value=metallic;p.inputs['Roughness'].default_value=roughness
 if emission:p.inputs['Emission Color'].default_value=(*v,1);p.inputs['Emission Strength'].default_value=emission
 return m
def M(key):
 if key in ('brass','gold','copper'):return mat(key,metallic=.7,roughness=.29)
 if key in ('ink','slate','navy'):return mat(key,metallic=.18,roughness=.45)
 if key in ('water','water_deep'):return mat(key,metallic=.12,roughness=.21)
 if key=='glass':return mat(key,metallic=.24,roughness=.19)
 if key=='light':return mat(key,metallic=0,roughness=.3,emission=2.7)
 return mat(key)
def zone(name):
 n='ZONE__'+name
 c=bpy.data.collections.get(n)
 if c is None:c=bpy.data.collections.new(n);bpy.context.scene.collection.children.link(c)
 c['zone']=name
 return c
def asset(zone_name,slug,title,kind,anchor=(0,0,0),description=''):
 n='asset__'+slug
 if bpy.data.collections.get(n):raise RuntimeError('Duplicate asset '+slug)
 c=bpy.data.collections.new(n);zone(zone_name).children.link(c)
 c['asset_id']=slug;c['title']=title;c['kind']=kind;c['zone']=zone_name;c['anchor_x']=float(anchor[0]);c['anchor_y']=float(anchor[1]);c['anchor_z']=float(anchor[2] if len(anchor)>2 else 0);c['description']=description
 return c
def link(name,mesh,coll,location=(0,0,0),rotation=None):
 o=bpy.data.objects.new(name,mesh);coll.objects.link(o);o.location=location
 if rotation is not None:o.rotation_euler=rotation
 return o
def _assign(mesh,m):
 if m:mesh.materials.append(M(m) if isinstance(m,str) else m)
def mesh(name,verts,faces,coll,m=None,location=(0,0,0),smooth=False):
 me=bpy.data.meshes.new(name+'M');me.from_pydata(verts,[],faces);me.update();_assign(me,m)
 if smooth:
  for p in me.polygons:p.use_smooth=True
 return link(name,me,coll,location)
def _cached(name,key,builder,coll,loc,rot=None):
 me=MESH_CACHE.get(key)
 if me is None:me=builder();MESH_CACHE[key]=me
 return link(name,me,coll,loc,rot)
def box(name,loc,dim,m,coll,bevel=0,rot=0):
 x,y,z=[float(d)*.5 for d in dim];ma=M(m) if isinstance(m,str) else m;key=('box',tuple(round(d,5) for d in dim),ma.name if ma else '')
 def build():
  me=bpy.data.meshes.new(name+'M');me.from_pydata([(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)],[],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]);me.update();_assign(me,ma);return me
 o=_cached(name,key,build,coll,loc,(0,0,rot) if isinstance(rot,(int,float)) else rot)
 if bevel>0:
  b=o.modifiers.new('Soft architectural arris','BEVEL');b.width=min(bevel,min(dim)*.22);b.segments=2;b.limit_method='ANGLE'
  n=o.modifiers.new('Weighted normals','WEIGHTED_NORMAL');n.keep_sharp=True
 return o
def cyl(name,loc,r,depth,m,coll,n=24,r2=None,rotation=None,smooth=True):
 ma=M(m) if isinstance(m,str) else m;r2=r if r2 is None else r2
 key=('cyl',round(r,5),round(r2,5),round(depth,5),n,ma.name if ma else '',smooth)
 def build():
  verts=[(rad*cos(2*pi*i/n),rad*sin(2*pi*i/n),z) for rad,z in [(r,-depth/2),(r2,depth/2)] for i in range(n)]
  faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
  me=bpy.data.meshes.new(name+'M');me.from_pydata(verts,[],faces);me.update();_assign(me,ma)
  if smooth:
   for p in me.polygons:
    if len(p.vertices)==4:p.use_smooth=True
  return me
 return _cached(name,key,build,coll,loc,rotation)
def cone(name,loc,r1,r2,depth,m,coll,n=24):return cyl(name,loc,r1,depth,m,coll,n,r2)
def ico(name,loc,scale,m,coll,sub=2):
 ma=M(m) if isinstance(m,str) else m;key=('ico',sub,ma.name)
 def build():
  bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1.0);me=bpy.data.meshes.new(name+'M');bm.to_mesh(me);bm.free();_assign(me,ma)
  for p in me.polygons:p.use_smooth=True
  return me
 o=_cached(name,key,build,coll,loc);o.scale=(scale,scale,scale) if isinstance(scale,(float,int)) else scale
 return o
def beam(name,a,b,r,m,coll,n=12):
 a,b=Vector(a),Vector(b);d=b-a
 if d.length<1e-6:return None
 o=cyl(name,(a+b)/2,r,d.length,m,coll,n=n)
 o.rotation_euler=d.to_track_quat('Z','Y').to_euler();return o
def tube(name,points,r,m,coll,cyclic=False,res=1):
 ma=M(m) if isinstance(m,str) else m
 cr=bpy.data.curves.new(name+'Curve','CURVE');cr.dimensions='3D';cr.resolution_u=1;cr.bevel_depth=r;cr.bevel_resolution=res
 sp=cr.splines.new('POLY');sp.points.add(len(points)-1);sp.points.foreach_set('co',[v for p in points for v in (*p,1)]);sp.use_cyclic_u=cyclic
 if ma:cr.materials.append(ma)
 return link(name,cr,coll)
def ring(name,loc,major,minor,m,coll,axis='Z',n=64):
 x,y,z=loc;pts=[]
 for i in range(n):
  a=2*pi*i/n;u,v=major*cos(a),major*sin(a)
  pts.append((x+u,y+v,z) if axis=='Z' else ((x+u,y,z+v) if axis=='Y' else (x,y+u,z+v)))
 return tube(name,pts,minor,m,coll,True,2)
def roof_gable(name,loc,w,d,h,m,coll):
 x,y,z=loc
 vs=[(-w/2,-d/2,0),(w/2,-d/2,0),(0,-d/2,h),(-w/2,d/2,0),(w/2,d/2,0),(0,d/2,h)]
 return mesh(name,vs,[(0,2,1),(3,4,5),(0,3,5,2),(1,2,5,4),(0,1,4,3)],coll,m,loc)
def label(name,text,loc,size,m,coll,rotation=(pi/2,0,0),align='CENTER'):
 c=bpy.data.curves.new(name+'Text','FONT');c.body=text;c.size=size;c.align_x=align;c.align_y='CENTER';c.extrude=.012;c.materials.append(M(m) if isinstance(m,str) else m)
 return link(name,c,coll,loc,rotation)
def path_strip(name,points,width,z,m,coll):
 """Continuous road from XY centerline, bevel-free miter strip."""
 verts=[]
 for i,p in enumerate(points):
  a=Vector(points[max(0,i-1)][:2]);b=Vector(points[min(len(points)-1,i+1)][:2]);d=b-a
  if d.length<1e-8:d=Vector((1,0))
  d.normalize();n=Vector((-d.y,d.x))*width/2
  verts.extend([(p[0]+n.x,p[1]+n.y,z),(p[0]-n.x,p[1]-n.y,z)])
 faces=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(points)-1)]
 return mesh(name,verts,faces,coll,m)
def tree(name,x,y,z,size,coll,variant=0):
 """Compact layered sculptural tree: trunk plus irregular linked canopies."""
 cyl(name+' trunk',(x,y,z+size*.22),size*.045,size*.44,'wood',coll,n=9)
 cols=['leaf','leaf_light','grass_dark','flower','grass']
 c=cols[variant%len(cols)]
 ico(name+' crown',(x,y,z+size*.63),(size*.32,size*.31,size*.43),c,coll,2)
 ico(name+' bough L',(x-size*.16,y+size*.05,z+size*.51),(size*.24,size*.23,size*.30),c,coll,1)
 ico(name+' bough R',(x+size*.18,y-size*.06,z+size*.57),(size*.21,size*.22,size*.27),c,coll,1)
def lamp(name,x,y,z,coll,h=5):
 cyl(name+' post',(x,y,z+h/2),.14,h,'ink',coll,12)
 cyl(name+' base',(x,y,z+.2),.33,.4,'stone',coll,12)
 cyl(name+' shade',(x,y,z+h),.43,.16,'brass',coll,16)
 ico(name+' warm glass',(x,y,z+h-.28),(.29,.29,.39),'light',coll,2)
def bench(name,x,y,z,coll,rot=0):
 def point(dx,dy,dz):return(x+dx*cos(rot)-dy*sin(rot),y+dx*sin(rot)+dy*cos(rot),z+dz)
 for dx in (-.8,.8):box(name+' foot',point(dx,0,.24),(.14,.61,.48),'ink',coll,rot=rot)
 box(name+' seat',point(0,0,.48),(2.1,.65,.10),'wood',coll,bevel=.035,rot=rot)
 box(name+' back',point(0,.32,.83),(2.1,.10,.65),'wood',coll,bevel=.035,rot=rot)
def plaza(name,x,y,w,d,coll,m='pave'):
 box(name,(x,y,.075),(w,d,.15),m,coll,bevel=.035)
def fence(name,points,coll,h=1.4,step=4,material='ink'):
 for i,(a,b) in enumerate(zip(points,points[1:])):
  ax,ay=a[:2];bx,by=b[:2];zs=a[2] if len(a)==3 else .1;ze=b[2] if len(b)==3 else .1
  beam(name+' top',(ax,ay,zs+h),(bx,by,ze+h),.09,material,coll,8)
  beam(name+' lower',(ax,ay,zs+.4),(bx,by,ze+.4),.065,material,coll,8)
  k=max(1,int(math.hypot(bx-ax,by-ay)/step))
  for j in range(k+1):
   t=j/k;x=ax+(bx-ax)*t;y=ay+(by-ay)*t;z=zs+(ze-zs)*t
   cyl(name+' post',(x,y,z+h/2),.10,h,material,coll,8)
def building_shell(name,loc,w,d,h,coll,wall='ivory',roof='roof',floors=1):
 x,y,z=loc
 box(name+' body',(x,y,z+h/2),(w,d,h),wall,coll,bevel=.08)
 roof_gable(name+' gable',(x,y,z+h),w+1.1,d+1.1,h*.27,roof,coll)
 for yy in (y-d/2-.035,y+d/2+.035):
  side=-1 if yy<y else 1
  for i in range(1,max(2,int(w/3.2))):
   xx=x-w/2+w*i/max(2,int(w/3.2))
   for j in range(floors):
    zz=z+h*(j+.56)/floors
    box(name+' window frame',(xx,yy,zz),(1.65,.14,2.1),'cream',coll)
    box(name+' window glass',(xx,yy+side*.09,zz),(1.35,.06,1.8),'glass',coll)
    box(name+' mullion',(xx,yy+side*.15,zz),(.08,.06,1.8),'ink',coll)
 box(name+' base',(x,y,z+.24),(w+.25,d+.25,.48),'stone',coll)
def clear_scene():
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 for c in list(bpy.data.collections): 
  if c.name!='Collection' and c.users==0:bpy.data.collections.remove(c)
