"""Organic coastal promenade and landscape wings at the newly sculpted outer boundary."""
from park_common import *
from zone_landscape import coast_outline
from park_infill import organic_tree
import random,math
R=random.Random(9197)
# Use exact polygon envelope of the actual terrain, not an approximate rectangle.
def envelope(x,side,poly):
 vals=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  if min(a[0],b[0])<=x<=max(a[0],b[0]) and abs(a[0]-b[0])>1e-7:
   t=(x-a[0])/(b[0]-a[0]);y=a[1]+(b[1]-a[1])*t
   if y*side>0:vals.append(abs(y))
 return max(vals,default=0)
def build():
 poly=coast_outline(960,820,32)
 for side,name in ((1,'north'),(-1,'south')):
  c=asset('park-infrastructure','aurelune-'+name+'-shore-garden',('北岸·霁光漫游径' if side>0 else '南岸·晚钟花径'),'scenery',(0,side*410,0),'Curved coastal walking ribbon, individual organic planting drifts, benches, and vistas of the three island park.')
  points=[]
  for i in range(143):
   x=-390+i*780/142;edge=envelope(x,side,poly)
   y=side*(404+min(9,max(0,edge-413)*.43)+1.3*sin(x/36+side))
   # Keep full path footprint inside real land envelope.
   y=side*min(abs(y),edge-3.4);points.append((x,y,.195))
  path_strip('Shore winding stone walking path',points,4.5,.195,'sandstone',c)
  for sy in (-1,1):
   p=[(x,y+side*sy*2.05,.222) for x,y,z in points]
   path_strip('Shore trail winding paving border',p,.13,.222,'limestone',c)
  for x in (-287,287):
   edge=envelope(x,side,poly);ystop=side*min(404+min(9,max(0,edge-413)*.43)+1.3*sin(x/36+side),edge-3.4)
   path_strip('Shore access from ring footpath',[(x,side*371,.20),(x+side*1.4,side*387,.20),(x,ystop,.20)],5.0,.20,'pave',c)
  for i in range(28):
   x=-369+i*27.3+R.uniform(-3,3)
   edge=envelope(x,side,poly)
   ypath=side*min(404+min(9,max(0,edge-413)*.43)+1.3*sin(x/36+side),edge-3.4)
   room=edge-abs(ypath)-3
   if room<5:continue
   cy=side*(abs(ypath)+min(room*.55,8))
   # Long irregular leaf-shaped mound, crescent planting / park seat.
   if i%2==0 and room>9:
    length=R.uniform(5,8);width=min(room*.45,4.1);points2=[]
    for j in range(40):
     t=2*pi*j/40;f=1+.14*sin(3*t+i)
     points2.append((x+length*cos(t)*f,cy+width*sin(t)*f,.14))
    mesh('Shore iris drift earthen leaf',points2,[tuple(range(40))],c,'grass_dark')
    for j in range(9):
     xx=x+R.uniform(-length*.72,length*.72);yy=cy+R.uniform(-width*.6,width*.6)
     ico('Shore perennial flower mass',(xx,yy,.52),(.64,.56,.48),R.choice(['flower','leaf','lavender','leaf_light']),c,1)
   elif room>=8:
    organic_tree('Coast lantern-silhouette tree',x,cy,.0,R.uniform(5.8,8.1),c,R.choice([0,1,3]),R.uniform(0,2*pi))
   else:
    ico('Coastal low iris shrub',(x,cy,.44),(1.1,.85,.58),'flower',c,2)
   if i%4==1 and room>7:
    bench('Coastal overlook seat',x,side*(abs(ypath)+3.3),.1,c,rot=0 if side<0 else pi)
    lamp('Coastal glowing shoreline lantern',x+2,side*(abs(ypath)+3.3),.1,c,3.8)
