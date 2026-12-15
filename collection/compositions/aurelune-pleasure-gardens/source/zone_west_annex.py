"""West Memory Garden: original third land parcel, 330x710 m, with three genuine crossings."""
from park_common import *
from zone_landscape import slab,road_rect,planting_bed,wayfinding
import random,math
R=random.Random(7212026)
def bridge(c,y,w,kind):
 x0,x1=-535,-473
 box('Bridge stone walking deck',(-504,y,.12),(62,w,.24),'limestone',c,bevel=.08)
 for i in range(23):
  x=x0+1.34+i*2.68
  box('Bridge dressed pavement seam',(x,y,.25),(.065,w-.68,.022),'sandstone',c)
 for s in (-1,1):
  yy=y+s*(w/2-.40)
  for x in (-529,-515,-501,-487,-477):
   box('Sandstone bridge springing pier',(x,yy,-2.35),(1.8,1.75,4.7),'stone',c,bevel=.14)
   box('Stone corbeled pier cap',(x,yy,-.2),(2.6,2.6,.65),'ivory',c,bevel=.11)
  for x in (-528,-514,-500,-486):
   pts=[(x+14*t/28,yy,-2.05+1.8*sin(pi*t/28)) for t in range(29)]
   tube('West bridge arcade curve',pts,.32,'sandstone',c,False,2)
  for x in range(-534,-473,3):
   cyl('West bridge ornamental baluster',(x,yy,.88),.18,1.26,'ivory',c,14,r2=.25)
   cyl('Brass rail cap',(x,yy,1.55),.24,.11,'brass',c,14)
   if kind==1:
    ico('Fleur-de-lune ornament',(x,yy,1.7),(.18,.18,.22),'brass',c,2)
  for z,r,ma in [(1.46,.085,'jade'),(.48,.075,'brass')]:
   beam('Continuous handrail',(x0,yy,z),(x1,yy,z),r,ma,c,12)
  for x in (-530,-509,-488,-476):
   if kind==2:
    lamp('West rose lantern',x,yy+s*.1,.27,c,5.2)
   else:lamp('West crossing lantern',x,yy+s*.1,.27,c,4.1)
  if kind==2 and s==1:
   for x in (-523,-503,-483):
    # Art nouveau arches with at least 4.6m clearance over axis.
    pts=[(x,y+(w/2-.5)*cos(t*pi/32),.35+5.8*sin(t*pi/32)) for t in range(33)]
    tube('West gallery bronze arch',pts,.14,'brass',c,False,2)
    for j in (5,9,13,16,19,23,27):
     p=Vector(pts[j]);p.z-=.18;ico('Arch pearl pendant',p,(.16,.16,.22),'light',c,2)
def build():
 g=asset('west-island-infrastructure','mist-island-ground','雾栖岛·西岸陆地基座','terrain',(-675,0,-.03),'Rounded land parcel 330x710 m with graded walkable top at zero and three bridge connections.')
 for n,w,d,r,z0,z1,ma,e in [('West island grass terrace',330,710,24,0,-9,'grass','slate'),('West island limestone foundation',328,708,23,-9,-13,'limestone','limestone'),('West island dark stratum',324,704,22,-13,-14.2,'deep_jade','deep_jade')]:
  ob=slab(n,w,d,r,z0,z1,g,ma,e);ob.location.x=-675
 c=asset('west-island-infrastructure','aurelune-west-canal','雾栖水巷','scenery',(-495,0,-2.2),'Quiet canal, brick embankments, planted lilypads and floating ornamental reeds')
 box('Canal water table',(-495,0,-2.15),(30,735,.22),'water_deep',c,bevel=.03)
 for xx in (-510.4,-479.6):
  box('Dressed wall', (xx,0,-1.2),(1.46,700,2.5),'stone',c,bevel=.1)
  box('Canal stone coping',(xx,0,.07),(1.65,701,.38),'ivory',c,bevel=.09)
 for i in range(35):
  y=-337+i*19.5;x=-495+R.uniform(-9,9)
  if min(abs(y-q) for q in (-180,0,180))<15:continue
  cyl('Lotus blade',(x,y,-1.98),R.uniform(.38,.85),.035,'leaf',c,18)
  if i%3==0:ico('Ivory water-lily',(x,y,-1.91),(.35,.35,.13),'cream',c,2)
 for yy,w,k,slug,title in [(-180,12,0,'south','鸢尾桥'),(0,18,1,'central','雾栖门桥'),(180,12,2,'north','珠光花桥')]:
  c=asset('west-island-infrastructure','mist-island-'+slug+'-bridge','雾栖岛·'+title,'transport',(-504,yy,0),'Stone pedestrian bridge with continuous level walking deck and carefully aligned approach, ornamental brass railing')
  bridge(c,yy,w,k)
 p=asset('west-island-infrastructure','mist-island-public-paths','雾栖岛·园路系统','transport',(-675,0,0),'Continuous axial pedestrian roads and six neighborhood connectors, from main park outer walkway to west waterfront')
 for yy,w in ((-180,12),(0,18),(180,12)):
  road_rect('Main west-island bridge approach',-460,yy,27,w,p,'pave',.19)
  road_rect('West island bridge apron',-532,yy,27,w,p,'pave',.19)
 road_rect('West island primary promenade',-680,0,300,24,p,'pave',.17)
 for xx in (-520,-829):road_rect('West isle waterfront and edge trail',xx,0,12,678,p,'sandstone',.17)
 for x in (-755,-675,-600):
  for sy in (-1,1):road_rect('West district entry connector',x,sy*40,14,70,p,'pave',.18)
 for sy in (-1,1):road_rect('West island outer edge walk',-675,sy*344,306,12,p,'sandstone',.16)
 for yy in (-250,-180,-100,100,180,250):
  for xx in (-528,-821):road_rect('West neighborhood path',xx,yy,24,10,p,'pave',.185)
 c=asset('west-island-infrastructure','mist-island-waterfront','雾栖岛·垂花沿岸','scenery',(-675,0,0),'Botanical tree groves, rest benches and canal lights arranged outside all mapped access corridors.')
 for y in range(-330,331,24):
  if min(abs(y-q) for q in (-250,-180,-100,0,100,180,250))<11:continue
  for x in (-516,-833):
   lamp('Western terrace streetlight',x,y,.06,c,4.8)
   tree('Western flowering tree',x,y+6,.05,R.uniform(6.7,9.8),c,R.choice([0,1,3]))
 for x in range(-805,-540,24):
  if min(abs(x-q) for q in (-755,-675,-600))<14:continue
  for s in (-1,1):
   planting_bed('Mist island iris garden',x,s*17.4,12,6,c)
   bench('Guest rest bench',x,s*22,.20,c,rot=0 if s<0 else pi)
   lamp('Warm island path lamp',x,s*14,.17,c,4.6)
 for s in (-1,1):
  for x in range(-824,-544,17):
   if abs(x+675)<9:continue
   tree('West headland maple',x,s*350,.04,R.uniform(6.5,11),c,R.choice([0,1,2,3]))
 wayfinding('West island entry direction',-545,14,'MIST ISLAND',c)
 # An original arrival plaza at the west axis, outside the three ride approach lanes.
 a=asset('west-island-infrastructure','mist-island-floral-compass','雾栖岛·花之罗盘','scenery',(-790,-32,0),'Small formal square with rose-compass paving, a flower column and ornamental water bowl')
 box('Floral compass terrace',(-790,-32,.13),(26,28,.26),'limestone',a,bevel=.10)
 road_rect('Compass southern axis approach',-790,-19,8,14,a,'pave',.18)
 for r in (3,5.3,8.6,11.2):ring('Compass bronze pave circle',(-790,-32,.28),r,.026,'brass',a,'Z',72)
 for i in range(16):
  t=i*pi/8;u=(cos(t),sin(t));v=(-sin(t),cos(t))
  r=8.2 if i%2==0 else 5.4
  pts=[(-790+u[0]*r,-32+u[1]*r,.282),(-790+v[0]*.9+u[0]*3.3,-32+v[1]*.9+u[1]*3.3,.282),(-790-v[0]*.9+u[0]*3.3,-32-v[1]*.9+u[1]*3.3,.282)]
  mesh('Compass radial stone inlay',pts,[(0,1,2)],a,'deep_jade' if i%2==0 else 'coral')
 cyl('Compass fountain limestone base',(-790,-32,.64),2.8,.72,'ivory',a,48)
 cyl('Compass water mirror',(-790,-32,1.02),2.42,.07,'water',a,48)
 cyl('Compass bronze pedestal',(-790,-32,1.85),.42,1.85,'brass',a,24,r2=.23)
 for i in range(12):
  t=i*pi/6;pts=[(-790+(0.1+j*.18)*cos(t),-32+(0.1+j*.18)*sin(t),2.65-.011*j*j) for j in range(11)]
  tube('Flower petal arcing stream',pts,.035,'glass',a,False,2)
 ico('Compass amber pearl',(-790,-32,2.94),(.26,.26,.29),'gold',a,2)
 for xx in (-799,-781):
  bench('Flower compass seat',xx,-39,.26,a,rot=pi/2)
  lamp('Floral square torch',xx,-25,.26,a,4.5)
