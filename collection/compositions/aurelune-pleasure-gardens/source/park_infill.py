"""Geometry-aware landscape infill. Conservative AABB tests + merged exact polygon BVH.
No random buildings/roses placed on roads. Uses the actual evaluated Blender geometry."""
from park_common import *
import random,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from collections import defaultdict
def scaled_branch(name,a,b,r,m,c,n=10):
 a,b=Vector(a),Vector(b);d=b-a
 if d.length<1e-7:return
 ob=cyl(name,(a+b)/2,1.,1.,m,c,n)
 ob.scale=(r,r,d.length);ob.rotation_euler=d.to_track_quat('Z','Y').to_euler()
 return ob
def organic_tree(name,x,y,z,h,c,species=0,phase=0.):
 # Four botanically distinct stylized forms, readable from near and far.
 # All boughs stay within 0.43h of their center to preserve tested clearances.
 def P(a,b,d):return(x+a*h,y+b*h,z+d*h)
 trunk=[P(0,0,0),P(.012*sin(phase),.014*cos(phase),.23),P(.04*cos(phase),.026*sin(phase),.49),P(.025*cos(phase),.03*sin(phase),.72)]
 for i in range(3):scaled_branch(name+' tapered trunk '+str(i),trunk[i],trunk[i+1],h*(.050-.010*i),'darkwood' if species==2 else 'wood',c,10)
 if species==0:
  # Upright willow: layered sprays hang beneath the broad small crown.
  ico(name+' willow central canopy',P(0,0,.68),(h*.24,h*.23,h*.25),'leaf_light',c,2)
  for j in range(7):
   a=j*2*pi/7+phase;r=.20+.03*sin(j*2)
   center=P(r*cos(a),r*sin(a),.65+.035*sin(a*3))
   scaled_branch(name+' willow spreading branch',trunk[1],center,h*.015,'wood',c,8)
   ico(name+' willow hanging spray',center,(h*.12,h*.11,h*.23),'leaf' if j%2 else 'leaf_light',c,2)
   if j%2:ico(name+' low willow tip',P(r*cos(a),r*sin(a),.43),(h*.065,h*.07,h*.15),'leaf_light',c,1)
 elif species==1:
  # Blossom trees: irregular spreading clusters, not one spherical crown.
  for j in range(7):
   a=j*2*pi/7+phase;rr=.18+.06*sin(j*1.7);zz=.54+.095*cos(j*.97)
   center=P(rr*cos(a),rr*sin(a),zz)
   scaled_branch(name+' deciduous branching wood',trunk[1],center,h*.017,'wood',c,8)
   ico(name+' layered blossom crown',center,(h*.16,h*.15,h*.19),'flower' if j%3!=1 else 'cream',c,2)
   ico(name+' small blossom mass',P(rr*cos(a)+.035*sin(a),rr*sin(a)-.03*cos(a),zz+.11),(h*.09,h*.085,h*.095),'coral' if j%3==0 else 'flower',c,1)
  ico(name+' blossom canopy peak',P(.02,0,.77),(h*.17,h*.15,h*.21),'flower',c,2)
 elif species==2:
  # Oriental pine: strongly horizontal tiers and visible crooked branches.
  for j in range(5):
   a=j*2.21+phase;rr=.22*(1-.11*j);zz=.36+.105*j
   center=P(rr*cos(a),rr*sin(a),zz)
   scaled_branch(name+' sculptural pine limb',trunk[min(2,j//2)],center,h*.021,'darkwood',c,8)
   ico(name+' flattened emerald pine crown',center,(h*.22,h*.17,h*.086),'grass_dark' if j%2 else 'leaf',c,2)
   ico(name+' pine lighter top',P(rr*cos(a),rr*sin(a),zz+.047),(h*.18,h*.13,h*.068),'leaf',c,1)
  ico(name+' tall pine growing tip',P(0,0,.88),(h*.12,h*.11,h*.10),'grass_dark',c,2)
 else:
  # Maple / poplar: slim upright structure, asymmetrical visible branches.
  for j in range(6):
   a=j*2.4+phase;rr=.14+.03*cos(j);zz=.42+.07*j
   center=P(rr*cos(a),rr*sin(a),zz)
   scaled_branch(name+' maple branch',trunk[1+j//3],center,h*.014,'wood',c,8)
   ico(name+' maple crown bough',center,(h*.16,h*.15,h*.23),'leaf_light' if j%2 else 'leaf',c,2)
  ico(name+' tapered maple peak',P(.02,.01,.84),(h*.13,h*.12,h*.18),'leaf_light',c,2)
def build():
 print('INFILL START',flush=True)
 scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
 deps=bpy.context.evaluated_depsgraph_get();r=random.Random(509030)
 allowed=('Lythomere sculpted site','East island grass terrace','West island grass terrace')
 ignored=('Lower pale limestone strata','Dark foundation seam','East island limestone foundation','East island dark stratum','West island limestone foundation','West island dark stratum')
 cells=defaultdict(list);cell=14.;verts=[];polys=[];owners=[]
 hills=bpy.data.collections.get('asset__aurelune-distant-hills');hill_objs=set(hills.all_objects) if hills else set()
 for o in deps.objects:
  if o.type not in ('MESH','CURVE','FONT','SURFACE') or o.hide_render or o.name.startswith(ignored):continue
  if o.original in hill_objs:continue
  try:bb=[o.matrix_world@Vector(v) for v in o.bound_box]
  except:continue
  is_ground=o.name.startswith(allowed)
  if not is_ground and max(v.z for v in bb)<.075:continue
  x0,x1=min(v.x for v in bb),max(v.x for v in bb);y0,y1=min(v.y for v in bb),max(v.y for v in bb)
  # Exact mesh BVH for long paths / complex structures; smaller objects conservatively
  # represented by their evaluated footprint, avoiding a 30k-object scene ray per probe.
  if is_ground or (x1-x0)*(y1-y0)>14000 or max(x1-x0,y1-y0)>125:
   m=o.to_mesh() if o.type!='MESH' else o.data
   if m is None:continue
   offset=len(verts);M=o.matrix_world
   verts.extend(M@v.co for v in m.vertices)
   for p in m.polygons:
    polys.append(tuple(offset+i for i in p.vertices));owners.append(o.name)
   if o.type!='MESH':o.to_mesh_clear()
  else:
   for i in range(math.floor(x0/cell),math.floor(x1/cell)+1):
    for j in range(math.floor(y0/cell),math.floor(y1/cell)+1):cells[i,j].append((x0,x1,y0,y1))
 if not polys:raise RuntimeError('No ground geometry for infill')
 bvh=BVHTree.FromPolygons(verts,polys,all_triangles=False)
 print('INFILL BVH',len(verts),'vertices',len(polys),'polys',len(cells),'occupancy tiles',flush=True)
 def clear(x,y):
  loc,n,idx,d=bvh.ray_cast(Vector((x,y,180)),Vector((0,0,-1)),210)
  return loc is not None and owners[idx].startswith(allowed) and abs(loc.z)<.17
 def clear_disk(x,y,rad):
  if not clear(x,y):return False
  for i in range(12):
   t=2*pi*i/12
   if not clear(x+rad*cos(t),y+rad*sin(t)):return False
  return True
 def near_occupied(x,y,rad):
  for i in range(math.floor((x-rad)/cell),math.floor((x+rad)/cell)+1):
   for j in range(math.floor((y-rad)/cell),math.floor((y+rad)/cell)+1):
    for x0,x1,y0,y1 in cells.get((i,j),()):
     if x0-rad<x<x1+rad and y0-rad<y<y1+rad:return True
  return False
 # Create asymmetric garden pools and flower ribbons first, reserved from
 # the later grove scatter. Each is a real separable ornament of the terrain.
 reserved=[]
 def one_garden(cx,cy,radius,angle,style,num):
  key='aurelune-water-garden-%02d'%num
  zone='west-island-infrastructure' if cx<-500 else ('east-island-infrastructure' if cx>500 else 'park-infrastructure')
  c=asset(zone,key,'曲岸花池·%02d'%num,'scenery',(cx,cy,0),'Freeform planted oval with curved stone path, shallow mirror water or perennial flower beds; geometry-verified free lawn')
  ca,sa=cos(angle),sin(angle)
  def shape(s,z):
   out=[]
   for j in range(68):
    t=2*pi*j/68;wave=1+.105*sin(3*t+.37*num)+.065*cos(5*t+.52*num)
    u=radius*.93*s*wave*cos(t);v=radius*.55*s*wave*sin(t)
    out.append((cx+u*ca-v*sa,cy+u*sa+v*ca,z))
   return out
  outer=shape(.99,.14);inner=shape(.74,.153);n=len(outer)
  mesh('Curved stone garden walk',outer+inner,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],c,'sandstone')
  bank=shape(.73,.16);bottom=shape(.65,.22)
  mesh('Freeform low limestone bank',bank+bottom,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],c,'limestone')
  heart=shape(.642,.225)
  mesh('Luminous shallow reflecting pool' if style else 'Meadow perennial ground',heart,[tuple(range(n))],c,'water' if style else 'grass_dark')
  for j,t in enumerate([1.0,1.75,2.8,3.55,4.55,5.4]):
   u=radius*.48*cos(t);v=radius*.29*sin(t)
   x=cx+u*ca-v*sa;y=cy+u*sa+v*ca
   if style:
    cyl('Organic lotus leaf',(x,y,.254),.42+.11*(j%3),.035,'leaf_light',c,20)
    if j%2==0:ico('Water lily blossom',(x,y,.37),(.22,.22,.17),'flower',c,2)
   else:
    for k in range(4):
     t2=t+k*.7;xx=x+.62*cos(t2);yy=y+.62*sin(t2)
     ico('Perennial flower mound',(xx,yy,.43),(.44,.4,.30),('flower','leaf_light','lavender','leaf')[k],c,2)
  for q in range(3):
   t=(q*2.25+.4*num)% (2*pi)
   u=radius*.66*cos(t);v=radius*.37*sin(t)
   x=cx+u*ca-v*sa;y=cy+u*sa+v*ca
   ico('Rain-smoothed sculptural stone',(x,y,.40),(.63,.45,.42),'stone',c,2)
  c['clearance_probe_count']=13
 # Select the actual biggest usable lawn pockets across each parcel. Curved
 # grounds interrupt the rectangular visual grid and introduce negative space.
 candidates=[(-430,55,430,355,12),(-430,-355,430,-55,12),(536,-331,818,331,8),(-818,-331,-536,331,8)]
 for xmin,ymin,xmax,ymax,goal in candidates:
  count=0
  for k in range(goal*130):
   if count>=goal:break
   cx=r.uniform(xmin,xmax);cy=r.uniform(ymin,ymax);radius=r.uniform(9.3,14.3)
   if abs(cx)<100 or abs(cy)<28 or near_occupied(cx,cy,radius+1):continue
   if any(math.hypot(cx-x,cy-y)<radius+rr+7 for x,y,rr in reserved):continue
   if not clear_disk(cx,cy,radius+1):continue
   one_garden(cx,cy,radius,r.uniform(-pi,pi),len(reserved)%3!=1,len(reserved)+1);reserved.append((cx,cy,radius));count+=1
 print('INFILL ORGANIC GARDENS',len(reserved),flush=True)
 # Landscape swathes meander through unoccupied lawns. Arc-aligned drifts
 # provide natural irregular bands rather than a second gridded tree layout.
 pts=[]
 for name,bounds,count in [('main',(-438,-345,438,345),190),('east',(537,-330,818,330),72),('west',(-818,-330,-537,330),72)]:
  xmin,ymin,xmax,ymax=bounds;passed=0
  if name!='main' and not any(o.name.startswith(allowed[1 if name=='east' else 2]) for o in deps.objects):continue
  for _ in range(count*150):
   if passed>=count:break
   x=r.uniform(xmin,xmax);y=r.uniform(ymin,ymax)
   if abs(y)<25 or (name=='main' and abs(x)<96):continue
   rad=r.uniform(4.0,5.5)
   if any(math.hypot(x-a,y-b)<rad+rr+3 for a,b,rr,_ in pts) or any(math.hypot(x-a,y-b)<rad+rr+2 for a,b,rr in reserved):continue
   if near_occupied(x,y,rad+1.4):continue
   if clear_disk(x,y,rad+1.4):
    pts.append((x,y,rad,name));passed+=1
  print('INFILL REGION',name,passed,flush=True)
 groups={}
 for name,z,slug,title,anchor in [('main','park-infrastructure','aurelune-adaptive-garden-groves','浮光乐园·漫步花林',(0,0,0)),('east','east-island-infrastructure','cloud-island-adaptive-groves','云镜岛·疏影绿径',(675,0,0)),('west','west-island-infrastructure','mist-island-adaptive-groves','雾栖岛·曲径花林',(-675,0,0))]:
  if any(n==name for _,_,_,n in pts):groups[name]=asset(z,slug,title,'scenery',anchor,'Botanical groves selected by actual evaluated geometry BVH and conservative footprint tests')
 for i,(x,y,rad,name) in enumerate(pts):
  c=groups[name]
  theme=r.choices([0,1,2,3],weights=[.37,.29,.20,.14])[0];size=r.uniform(4.9,9.1)
  organic_tree('Garden grove main %03d'%i,x,y,0,size,c,theme,r.uniform(0,2*pi))
  a=r.uniform(0,2*pi)
  organic_tree('Garden grove companion %03d'%i,x+rad*.48*cos(a),y+rad*.48*sin(a),0,size*r.uniform(.59,.79),c,theme if i%4 else 3,r.uniform(0,2*pi))
  for j in range(5):
   b=2*pi*j/5+a;rr=rad*.64
   xx=x+rr*cos(b);yy=y+rr*sin(b)
   ico('Low flowering cluster',(xx,yy,.44),(r.uniform(.46,.98),r.uniform(.46,.92),r.uniform(.32,.72)),r.choice(['leaf','leaf_light','flower','lavender']),c,1)
  if i%3==0:
   b=a+1.4;xx=x+rad*.7*cos(b);yy=y+rad*.7*sin(b)
   ico('Garden weathered stone',(xx,yy,.27),(r.uniform(.55,1.05),r.uniform(.38,.7),.38),'stone',c,1)
 for name,c in groups.items():
  n=sum(ni==name for _,_,_,ni in pts);c['clearance_probe_count']=n*13;c['grove_sites']=n
 print('INFILL GARDEN SITES',len(pts),'verified clear ground samples',len(pts)*13,flush=True)
