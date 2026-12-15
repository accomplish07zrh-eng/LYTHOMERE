"""East extension: connected Cloud Memory Island, real meters, another 330 x 710 m.
A distinct land parcel and canal, joined by three low pedestrian bridges.
"""
from park_common import *
from zone_landscape import slab, rounded_rect, road_rect, planting_bed, wayfinding
import random, math
rng=random.Random(54873)
def bridge(c,yy,width):
 x0,x1=473,535;d=x1-x0
 # Wide level accessible deck on low arches and stone abutments.
 box('Bridge walking slab',((x0+x1)/2,yy,.11),(d,width,.24),'limestone',c,bevel=.06)
 for off in (-width/2+.4,width/2-.4):
  y=yy+off
  for i in range(7):
   x=480+i*7.5
   box('Stone pier plinth',(x,y,-2.3),(2.2,2.0,4.25),'stone',c,bevel=.12)
   box('Pier capital',(x,y,-.17),(2.75,2.45,.5),'limestone',c,bevel=.1)
  # Visible stone barrel vault curve beneath each deck section.
  for start in (480,495,510):
   pts=[(start+15*t/24,y,-2.42+2.22*sin(pi*t/24)) for t in range(25)]
   tube('Arch barrel outer rim',pts,.34,'ivory',c,False,2)
  for i in range(31):
   x=x0+i*d/30
   if yy>0 and off>0 and 488.1<x<501.9:continue
   cyl('Dressed stone parapet post',(x,y,.81),.23,1.39,'ivory',c,12)
   cyl('Bronze cap',(x,y,1.54),.33,.11,'brass',c,12)
  segs=[(x0,488.25),(501.75,x1)] if yy>0 and off>0 else [(x0,x1)]
  for aa,bb in segs:
   beam('Bronze top rail',(aa,y,1.43),(bb,y,1.43),.10,'brass',c,12)
   beam('Bronze lower rail',(aa,y,.59),(bb,y,.59),.075,'jade',c,12)
  for x in (477,497,517,532):
   ly=yy+width/2+3.6 if yy>0 and off>0 and x==497 else y+(1 if off<0 else -1)*.5
   lamp('Canal promenade lantern',x,ly,.24,c,4.2)
 for i in range(20):
  x=x0+1.55+i*d/20
  box('Bridge pavement joints',(x,yy,.243),(.11,width-.85,.018),'sandstone',c)
def build():
 ground=asset('east-island-infrastructure','cloud-island-ground','云镜岛·东岸拓展场地','terrain',(675,0,-.03),'A separate rounded 330×710 m land parcel connected to the main park by three bridges')
 for n,w,d,r,z0,z1,m,e in [('East island grass terrace',330,710,24,.0,-9,'grass','slate'),('East island limestone foundation',328,708,23,-9,-13,'limestone','limestone'),('East island dark stratum',324,704,22,-13,-14.2,'deep_jade','deep_jade')]:
  o=slab(n,w,d,r,z0,z1,ground,m,e);o.location.x=675
 canal=asset('east-island-infrastructure','aurelune-canal','两岸微澜水道','scenery',(495,0,-2.2),'30m-wide canal separating the two sculpted park islands with accessible bridge connections')
 box('Quiet connecting canal',(495,0,-2.15),(30,735,.22),'water_deep',canal,bevel=.025)
 for xx in (479.6,510.4):
  box('Dressed masonry embankment',(xx,0,-1.25),(1.4,700,2.6),'stone',canal,bevel=.12)
  box('Pale embankment cap',(xx,0,.07),(1.65,701,.38),'ivory',canal,bevel=.10)
 for i in range(44):
  y=-340+15.5*i;x=495+rng.uniform(-9,9)
  if min(abs(y-v) for v in (-180,0,180))<14:continue
  # Subtle floating lily foliage; no collision with guest paths.
  cyl('Water lily round leaf',(x,y,-1.98),rng.uniform(.35,.8),.035,'leaf',canal,16)
  if i%3==0:ico('Water lily pale blossom',(x,y,-1.90),(.31,.3,.17),'flower',canal,1)
 for yy,slug,title,w in [(-180,'cloud-island-south-bridge','云镜岛·南虹桥',12),(0,'cloud-island-central-bridge','云镜岛·中天桥',18),(180,'cloud-island-north-bridge','云镜岛·北星桥',12)]:
  c=asset('east-island-infrastructure',slug,title,'transport',(495,yy,0),'Granite and brass pedestrian bridge crossing the 30m canal, wide level accessible deck')
  bridge(c,yy,w)
  # Distinct variants share the structurally legible bridge family.
  if yy>0:
   box('North viewing balcony',(495,yy+w/2+2.0,.16),(13.5,4.8,.30),'limestone',c,bevel=.2)
   fence('North viewing balcony rail',[(488.25,yy+w/2,.3),(488.25,yy+w/2+4.4,.3),(501.75,yy+w/2+4.4,.3),(501.75,yy+w/2,.3)],c,1.35,2,'brass')
   for xx in (490,500):bench('North balcony seat',xx,yy+w/2+2.5,.34,c,rot=pi)
   # stone balcony brackets physically meet the underside
   for xx in (490,500):beam('North balcony bracket',(xx,yy+w/2,-2.1),(xx,yy+w/2+3.7,.12),.22,'stone',c,12)
  elif yy<0:
   for xx in (487,503,519):
    points=[(xx,yy+(w/2-.55)*cos(pi*i/20),.3+3.75*sin(pi*i/20)) for i in range(21)]
    tube('South bronze lantern arch',points,.11,'copper',c,False,2)
    for i in (4,8,12,16):ico('Amber south arch globe',(points[i][0],points[i][1],points[i][2]-.12),.16,'light',c,2)
  else:
   for x in (477,532):
    for sy in (-1,1):
     yy0=yy+sy*(w/2-.6);cyl('Central bridge ornamental plinth',(x,yy0,.51),.65,.9,'limestone',c,20)
     cyl('Central bridge brass pedestal',(x,yy0,1.11),.44,.35,'brass',c,20)
     ico('Central pearl lantern',(x,yy0,1.65),(.47,.47,.49),'light',c,2)

 paths=asset('east-island-infrastructure','cloud-island-public-paths','云镜岛·星河步道','transport',(675,0,0),'Connected broad cross-axis, edge trails and entry connections to both island districts')
 # Physical main-wheel connection from the existing outer guest loop to bridge.
 for yy,w in ((-180,12),(0,18),(180,12)):
  road_rect('Main-island bridge approach',460,yy,27,w,paths,'pave',.19)
  road_rect('Island western bridge apron',532,yy,27,w,paths,'pave',.19)
 road_rect('East islet primary east-west axis',680,0,300,24,paths,'pave',.17)
 road_rect('West islet waterfront walk',520,0,12,678,paths,'sandstone',.17)
 road_rect('East islet promenade',829,0,12,678,paths,'sandstone',.17)
 for x in (600,675,755):
  for s in (-1,1):road_rect('District entry connector',x,s*40,14,70,paths,'pave',.18)
 for s in (-1,1):
  road_rect('Outer north/south visitor walk',675,s*344,306,12,paths,'sandstone',.16)
 for y in (-250,-180,-100,100,180,250):
  road_rect('West neighborhood connector',528,y,24,10,paths,'pave',.185)
  road_rect('East neighborhood connector',821,y,24,10,paths,'pave',.185)
 furniture=asset('east-island-infrastructure','cloud-island-waterfront-park','云镜岛·沿水庭园','scenery',(523,0,0),'Waterfront shade trees, terrace planting, promenades, rest seats, lighting and wayfinding')
 for y in range(-330,331,24):
  if min(abs(y-s) for s in [-250,-180,-100,0,100,180,250])<9:continue
  for xx in (516,833):
   lamp('Island pathway lantern',xx,y,.07,furniture,4.8)
   tree('Willow promenade tree',xx,y+6,.04,rng.uniform(5.7,8.6),furniture,rng.choice([0,1,3]))
 for x in range(548,826,24):
  for s in (-1,1):
   y=s*17.4
   if min(abs(x-i) for i in (600,675,755))<13:continue
   planting_bed('Pearlescent garden island',x,y,11,6,furniture)
   bench('Canal rest bench',x,y+s*4,.16,furniture,rot=0)
   lamp('Art deco lantern',x,y-s*4,.16,furniture,5.)
 for s in (-1,1):
  for x in range(544,824,17):
   if x%68==0:continue
   tree('Island outer flowering grove',x,s*350,.04,rng.uniform(6,10),furniture,rng.choice([0,1,2,3]))
 wayfinding('Cloud Island district mark',545,13,'CLOUD ISLAND',furniture)
 # Two accessible small public shelters on the central promenade away from ride footprints.
 for sign in (-1,1):
  x=790;y=sign*35
  c=asset('east-island-infrastructure','cloud-island-rest-north' if sign>0 else 'cloud-island-rest-south','云镜岛·北岸休息驿' if sign>0 else '云镜岛·南岸休息驿','service',(x,y,0),'Open roofed public rest shelter, tactile ramp, seating, drinking fountain and recycling station')
  box('Shelter limestone foundation',(x,y,.1),(24,18,.2),'ivory',c,bevel=.1)
  for i in (-1,1):
   for j in (-1,1):
    cyl('Shelter carved pillars',(x+i*10,y+j*7,2.9),.32,5.6,'limestone',c,20)
    cyl('Pillar base',(x+i*10,y+j*7,.36),.73,.72,'stone',c,16)
    cyl('Pillar capital',(x+i*10,y+j*7,5.39),.64,.55,'brass',c,16)
  roof_gable('ROOF_Shelter jade hipped roof',(x,y,5.6),26,19,3.1,'jade',c)
  for xx in (-7,0,7):
   for yy in (-4,4):bench('Shelter wood bench',x+xx,y+yy,.2,c,rot=0 if yy<0 else pi)
  box('Drinking station',(x+9,y,1),(2.1,1.3,1.65),'cream',c,bevel=.15)
  cyl('Drinking basin',(x+9,y,1.92),.4,.1,'brass',c,24)
  for i,m in enumerate(('jade','ink','coral')):
   box('Recycling bin',(x-9,y-1.6+1.6*i,.8),(1.12,.85,1.4),m,c,bevel=.13)
  for xx in (-8,8):lamp('Warm shelter globe',x+xx,y,.21,c,4.8)
  if sign>0:
   box('Island visitor map frame',(x,y-6,1.75),(4.1,.35,2.25),'brass',c,bevel=.07)
   box('Island visitor map face',(x,y-6.22,1.75),(3.82,.12,2.0),'linen',c)
   for i in range(3):
    box('Map themed district',(x-1.1+i*1.1,y-6.31,1.88),(.9,.03,.69),('jade','rose','teal')[i],c,bevel=.025)
   label('North rest shelter map title','CLOUD ISLAND',(x,y-6.33,2.57),.28,'ink',c)
  else:
   for dx in (-4,-2,0,2):
    tube('Parent stroller rail',[(x+dx-.54,y-6,.19),(x+dx-.54,y-6,1.0),(x+dx+.54,y-6,1.0),(x+dx+.54,y-6,.19)],.07,'jade',c)

