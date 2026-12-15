"""Whole-park connective landscape, public promenades and scenic railway."""
from park_common import *
import random
R=random.Random(729131)
def rounded_rect(w,d,r,n=16):
 pts=[]
 for cx,cy,a in [(w/2-r,d/2-r,0),(-w/2+r,d/2-r,90),(-w/2+r,-d/2+r,180),(w/2-r,-d/2+r,270)]:
  for i in range(n+1):
   th=(a+i*90/n)*pi/180
   pts.append((cx+r*cos(th),cy+r*sin(th)))
 return pts
def coast_outline(w,d,r,side=0):
 # The model remains metrically navigable, but the exposed perimeter follows
 # irregular natural bays rather than an architectural rectangular crop.
 src=rounded_rect(w,d,r,16);out=[]
 for a,b in zip(src,src[1:]+src[:1]):
  length=math.hypot(b[0]-a[0],b[1]-a[1]);steps=max(1,int(math.ceil(length/10)))
  for i in range(steps):
   u=i/steps;x=a[0]+(b[0]-a[0])*u;y=a[1]+(b[1]-a[1])*u
   # Coast displacement skips canal-facing edges. At corners blend with
   # a sine envelope, so the lip remains continuous and is not a new rectangle.
   nx=x/(w/2);ny=y/(d/2)
   blend=max(0,abs(ny)-.84)/.16*max(0,1-abs(nx)**7)
   if side:
    wave=12+9*sin(nx*2.8+side*.8+ny)+6*sin(nx*6.2+ny*1.4)+4*sin(nx*12.5+side)
    outer=max(0,side*nx-.78)/.22*max(0,1-abs(ny)**8)
    x+=side*outer*(16+10*sin(ny*3.7+side)+6*sin(ny*8.3))
   else:wave=17+10*sin(nx*3.1+ny*1.6)+7*sin(nx*7.5-ny*.4)+4*sin(nx*13.3+ny)
   y+=math.copysign(blend*max(1,wave),y)
   out.append((x,y))
 return out
def slab(name,w,d,r,top,bottom,coll,ma,edge):
 if name.startswith(('Lythomere sculpted site','Lower pale limestone strata','Dark foundation seam')):pts=coast_outline(w,d,r)
 elif name.startswith('East island'):pts=coast_outline(w,d,r,1)
 elif name.startswith('West island'):pts=coast_outline(w,d,r,-1)
 else:pts=rounded_rect(w,d,r)
 n=len(pts)
 vs=[(x,y,z) for z in (bottom,top) for x,y in pts]
 faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 o=mesh(name,vs,faces,coll,ma);o.data.materials.append(M(edge))
 for p in o.data.polygons:
  if p.index!=1:p.material_index=1
 return o
def road_rect(name,x,y,w,d,coll,matname='pave',z=.18):
 return box(name,(x,y,z-.035),(w,d,.07),matname,coll)
def edge_line(name,x1,y1,x2,y2,coll):
 beam(name,(x1,y1,.25),(x2,y2,.25),.12,'cream',coll,8)
def planting_bed(name,x,y,w,d,coll):
 box(name+' stone rim',(x,y,.26),(w,d,.48),'limestone',coll,bevel=.13)
 box(name+' earth',(x,y,.49),(w-.6,d-.6,.06),'grass_dark',coll)
 for i in range(max(3,int(w*d/45))):
  xx=x+R.uniform(-w*.38,w*.38);yy=y+R.uniform(-d*.38,d*.38)
  ico(name+' flowering shrub',(xx,yy,.9),(R.uniform(.6,1.4),R.uniform(.6,1.4),R.uniform(.55,.85)),R.choice(['leaf','flower','leaf_light','lavender']),coll,1)
def wayfinding(name,x,y,caption,coll,rot=0):
 cyl(name+' bronze upright',(x,y,2.2),.19,4.4,'brass',coll,12)
 box(name+' enamel panel',(x,y,3.5),(4.8,.24,1.35),'deep_jade',coll,bevel=.08,rot=rot)
 if rot==0:label(name+' lettering',caption,(x,y-.15,3.5),.53,'cream',coll)
def terrain_hill(name,cx,cy,sx,sy,height,coll,color):
 n=38;vs=[(cx,cy,-11+height)];rings=6
 for i in range(1,rings+1):
  q=i/rings
  for j in range(n):
   a=2*pi*j/n;u=cx+sx*q*cos(a);v=cy+sy*q*sin(a)
   zz=-10+height*(1-q*q)**1.8 + (sin(a*3+i*.7)+cos(a*5))*height*.025*(1-q)*q
   vs.append((u,v,zz))
 faces=[(0,1+j,1+(j+1)%n) for j in range(n)]
 for i in range(1,rings):
  q=1+(i-1)*n;t=q+n
  faces.extend([(q+j,t+j,t+(j+1)%n,q+(j+1)%n) for j in range(n)])
 return mesh(name,vs,faces,coll,color,smooth=True)
def track_points(w,d,r,offset=0,n=20):
 pts=rounded_rect(w+offset*2,d+offset*2,r+offset,n)
 return pts
def loop_tangent_pts(w,d,r,offset,z):
 return [(x,y,z) for x,y in track_points(w,d,r,offset)]
def sample_loop(points,spacing):
 pts=list(points)+[points[0]];out=[];dist=0.;target=0.
 for p,q in zip(pts,pts[1:]):
  vx,vy=q[0]-p[0],q[1]-p[1];ln=math.hypot(vx,vy)
  if ln<.00001:continue
  while target<=dist+ln:
   t=(target-dist)/ln
   if t>=0:out.append((p[0]+t*vx,p[1]+t*vy,vx/ln,vy/ln))
   target+=spacing
  dist+=ln
 return out
def boulevard_y(x):
 u=max(0,min(1,(abs(x)-95)/358))
 return (8.7*sin(2*pi*u+(0 if x>0 else .55))+.8*sin(5*pi*u))*sin(pi*u)**.45
def boulevard_width(x):
 u=max(0,min(1,(abs(x)-95)/358))
 return 24+3.6*(.5+.5*sin(4*pi*u+(.2 if x>0 else 1)))
def boulevard_curve(sign,coll):
 coords=[sign*(97+354*i/118) for i in range(119)]
 v=[];f=[]
 for i,x in enumerate(coords):
  y=boulevard_y(x);w=boulevard_width(x)
  v.extend([(x,y-w/2,.181),(x,y+w/2,.181)])
  if i:f.append((2*i-2,2*i,2*i+1,2*i-1) if sign>0 else (2*i-2,2*i-1,2*i+1,2*i))
 mesh('Silk ribbon curved east-west boulevard',v,f,coll,'pave')
 for side in (-1,1):
  pts=[(x,boulevard_y(x)+side*(boulevard_width(x)/2+.64),.215) for x in coords]
  path_strip('Curving limestone garden verge',pts,1.30,.215,'limestone',coll)
  # Smaller connection aprons at established cross-streets ensure the
  # curve never breaks the guest routes authored by other districts.
 for x in [sign*abs(x) for x in (-404,-380,-350,-329,-286,-270,-226,-219,-192,-150,150,205,245,272,275,299,330,335,375,404) if (x>0)==(sign>0)]:
  y=boulevard_y(x)
  for sy in (-1,1):
   edge=y+sy*boulevard_width(x)/2
   target=sy*13.2
   d=abs(edge-target)+2.4
   road_rect('Boulevard curved junction apron',x,(edge+target)/2,8,d,coll,'pave',.19)
def build():
 ground=asset('park-infrastructure','aurelune-ground','浮光乐园·场地基座','terrain',(0,0,-.03),'960×820 m rounded landscape base at grade; separable landscaped substrate')
 slab('Lythomere sculpted site',960,820,32,.0,-9.0,ground,'grass','slate')
 slab('Lower pale limestone strata',958,818,31,-9,-13,ground,'limestone','limestone')
 slab('Dark foundation seam',954,814,30,-13,-14.2,ground,'deep_jade','deep_jade')
 # Main clear pedestrian corridors and bridges between separately authored districts.
 spine=asset('park-infrastructure','aurelune-connective-promenades','浮光大道与五区通廊','transport',(0,0,0),'Main public pedestrian routes link five independently authored districts, 12–24 m clear paths')
 for sign in (-1,1):
  boulevard_curve(sign,spine)
  road_rect('Garden spine perimeter',sign*96,0,12,690,spine)
  # Distinct paving strips read clearly in distant render.
  for y in range(-330,331,22):
   road_rect('Spine cross-course',sign*96,y,12,.52,spine,'limestone',.25)
  for x in range(104,451,24):
   road_rect('Boulevard cross-course',sign*x,boulevard_y(sign*x),.38,boulevard_width(sign*x),spine,'limestone',.24)
 # South and north branches to actual quadrant entrances.
 for x in (-270,272):
  road_rect('Northern garden entry axis',x,39,15,64,spine)
 for x in (-329,-219,275):
  road_rect('Southern district approach',x,-39,14,64,spine)
 # Specific cross-connections between zones and spine.
 for sx,ys in [(1,[157,-205,105,211,282,-321,-245,-116]),(-1,[148,234,105,211,282,-168,-265,-321,-245,-116])]:
  for y in ys:road_rect('Lateral district connector',sx*101,y,24,12,spine)
 # Outer boundary walking loop: 8m landscape path near rail, interconnected.
 pts=rounded_rect(892,744,38,14)
 path_strip('Scenic perimeter walk',pts+[pts[0]],10,.19,'sandstone',spine)
 for x in (-287,287):
  road_rect('North perimeter connector',x,354,12,36,spine)
  road_rect('South perimeter connector',x,-354,12,36,spine)
 road_rect('North rail access apron',29,377,6,12,spine)
 road_rect('East rail access apron',451,29,12,6,spine)
 for x in (-404,-150,150,404):
  for sign in (-1,1):road_rect('Family arcade pedestrian link',x,sign*19.5,6.5,17,spine)
 for x,sign in [(-286,-1),(205,1),(335,-1)]:road_rect('Social hall pedestrian link',x,sign*19.5,8,19,spine)
 # Guest wayfinding with lettering as geometric Blender FONT objects.
 signs=[(-270,24,'WONDER GARDENS'),(272,24,'THRILL RIDGE'),(-278,-24,'THEATRE QUARTER'),(275,-24,'WATER HARBOR')]
 for i,(x,y,txt) in enumerate(signs): wayfinding('Destination directory '+str(i),x+9,y,txt,spine)
 # Paving intersections with soft flower islands and benches.
 commons=asset('park-infrastructure','aurelune-gardens-and-street-furniture','游园绿廊与街道器物','scenery',(0,0,0),'Lanterns, benches, botanical planting and paved gathering points; individually editable modules')
 for x in (-420,-360,-310,-226,-164,164,226,310,360,420):
  for y in (-20,20):
   if abs(x-272)<20 or abs(x+270)<19 or abs(x+219)<15 or abs(x+329)<15:continue
   yy=y
   # Move planting away from the curved edge, but not into the service courts.
   edge=boulevard_y(x)+(1 if y>0 else -1)*boulevard_width(x)/2
   if (y>0 and edge>y-4) or (y<0 and edge<y+4):continue
   planting_bed('Boulevard flower bed',x,yy,11,6,commons)
   tree('Blossom tree',x,yy,.55,R.uniform(6,8),commons,3 if (int(x+y)%3==0) else 1)
 for sx in (-1,1):
  for y in range(-340,341,24):
   x=sx*103
   if abs(y)<21:continue
   lamp('Promenade lantern',x,y,.15,commons,h=5.1)
   if (y+340)%48==0:bench('Promenade bench',x,y+5,.15,commons,rot=pi/2)
  for x in range(115,451,26):
   for sy in (-1,1):
    xx=sx*x;yy=boulevard_y(xx)+sy*(boulevard_width(xx)/2+1.6)
    if any(abs(xx-k)<6.5 for k in (-404,-380,-350,-329,-286,-270,-226,-219,-192,-150,150,205,245,272,275,299,330,335,375,404)):continue
    lamp('Axis lantern',xx,yy,.18,commons,h=5.8)
  for y in range(-320,321,28):
   x=sx*454
   if not(-42<=y<=45 or abs(y-180)<13 or abs(y+180)<13) and R.random()<.8:tree('Perimeter maple',x+R.uniform(-2,2),y,.05,R.uniform(6,10),commons,R.choice([0,1,2,3]))
 # Outer gardens mostly in the planted buffer, not occluding facility entrances.
 woodland=asset('park-infrastructure','aurelune-perimeter-woodland','远岸花林与缓冲绿地','scenery',(0,0,0),'Mixed groves outside the main guest core; separately removable vegetation')
 for x in range(-435,436,18):
  for y in (-400,400):
   if abs(x)<75 or min(abs(x-k) for k in (-287,287))<9:continue
   if y>0 and 331<x<347:continue
   tree('Windbreak',x+R.uniform(-3,3),y+R.uniform(-2,2),0,R.uniform(7.5,10.5),woodland,R.choice([0,0,1,2,3]))
 for y in range(-350,351,15):
  for x in (-473,473):
   if (-42<=y<=45 or abs(y-180)<13 or abs(y+180)<13):continue
   tree('Willow edge',x+R.uniform(-1,1),y+R.uniform(-3,3),0,R.uniform(8,13),woodland,R.choice([0,1,2,3]))
 # Raised railway runs around the entire park independent of the pedestrian network.
 rail=asset('park-infrastructure','aurelune-elevated-railway','环园空中观光铁路','transport',(0,0,0),'Continuous elevated scenic railway around the grounds, twin rails, sleepers, piers, parapets')
 W,D,r=922,774,45
 center=track_points(W,D,r,0,16)
 path_strip('Rail bed deck',center+[center[0]],4.6,6.15,'slate',rail)
 path_strip('Rail bed surface',center+[center[0]],4.05,6.42,'stone',rail)
 for off in (-2.3,2.3):
  edge=loop_tangent_pts(W,D,r,off,6.29)
  tube('Continuous viaduct edge beam',edge,.19,'slate',rail,True,1)
 for off in (-1.27,1.27):
  tube('Shining continuous steel rail',loop_tangent_pts(W,D,r,off,6.66),.09,'brass',rail,True,1)
 for x,y,tx,ty in sample_loop(center,3.6):
  box('Track crosstie',(x,y,6.48),(3.5,.32,.16),'darkwood',rail,rot=math.atan2(ty,tx)+pi/2)
 for x,y,tx,ty in sample_loop(center,24):
  if abs(x)>450:
   for bridge_y in (-180,0,180):
    if abs(y-bridge_y)<6:y=bridge_y+(8 if y>=bridge_y else -8)
  cyl('Viaduct limestone pier',(x,y,2.75),.75,5.5,'ivory',rail,12)
  box('Pier plinth',(x,y,.25),(2.6,2.6,.5),'stone',rail,bevel=.1)
  box('Pier capital',(x,y,5.91),(4.8,1.2,1.02),'slate',rail,rot=math.atan2(ty,tx)+pi/2)
 for off in (-2.1,2.1):
  tube('Rail edge safety handrail',loop_tangent_pts(W,D,r,off,6.98),.065,'ink',rail,True,1)
 # Two elevated stations with access stairs, roof, furniture and visible rail.
 for slug,title,x,y,rot in [('aurelune-north-rail-station','北岸观光车站',0,387,0),('aurelune-east-rail-station','东岸观光车站',461,0,pi/2)]:
  C=asset('park-infrastructure',slug,title,'transport',(x,y,0),'Elevated scenic railway station with roof, visible stair access and platforms')
  def P(dx,dy,dz):return(x+dx*cos(rot)-dy*sin(rot),y+dx*sin(rot)+dy*cos(rot),dz)
  for dy in (-5.2,5.2):
   box('Elevated passenger platform',P(0,dy,5.9),(35,6,0.75),'limestone',C,bevel=.12,rot=rot)
   for xx in (-15,-7.5,0,7.5,15):
    pier_x=4.1 if slug=='aurelune-east-rail-station' and xx==0 else xx
    loc=P(pier_x,dy,3.0);cyl('Station support pier',loc,.45,6,'ivory',C,14)
    cyl('Roof pillar',P(xx,dy+(1 if dy>0 else -1),9.0),.18,5.8,'ink',C,12)
   box('Copper platform canopy',P(0,dy,12.1),(36,7,.65),'deep_jade',C,bevel=.18,rot=rot)
   for xx in (-12,0,12):
    box('Station sign',P(xx,dy,10.5),(3.5,.25,1.1),'cream',C,rot=rot)
   for xx in (-10,0,10):
    b=bench('Platform bench',*P(xx,dy,6.32)[:2],6.32,C,rot=rot)
   for i in range(22):
    step_z=6.25-i*.28
    box('Stair tread',P(17.7+i*.52,dy,step_z/2),(0.55,3.0,step_z),'stone',C,rot=rot)
   beam('Stair top handrail',P(17.7,dy-1.6,7.2),P(29.2,dy-1.6,1.3),.1,'ink',C)
   beam('Stair top handrail',P(17.7,dy+1.6,7.2),P(29.2,dy+1.6,1.3),.1,'ink',C)
 # A distinct articulated vintage train with detailed carriage graphics and lit glazing.
 train=asset('park-infrastructure','aurelune-scenic-train','浮光号观光列车','transport',(112,387,6.66),'Three independent train carriages on the northern segment. Car roof, wheels, windows, body and connectors are editable.')
 for car_i in range(3):
  x=112+car_i*10.8;y=387;z=7.78
  body_col=['deep_jade','jade','terra'][car_i]
  box('Carriage underframe',(x,y,z-.3),(10,2.6,.45),'ink',train,bevel=.10)
  box('Enamel coach body',(x,y,z+1.05),(10,2.9,2.45),body_col,train,bevel=.22)
  box('Rounded roof',(x,y,z+2.48),(10.38,3.15,.68),'cream',train,bevel=.26)
  for side in (-1,1):
   yy=y+side*1.47
   for k in range(5):
    xx=x-3.8+k*1.9
    box('Brass window frame',(xx,yy,z+1.35),(1.63,.12,1.28),'brass',train,bevel=.075)
    box('Warm glazed pane',(xx,yy+side*.08,z+1.35),(1.42,.08,1.04),'light',train,bevel=.06)
   box('Coach brass lower lining',(x,yy,z+.32),(9.5,.07,.12),'brass',train)
  for dx in (-3.2,3.2):
   for side in (-1,1):
    cyl('Wheel',(x+dx,y+side*1.27,z-.50),.53,.26,'ink',train,20,rotation=(pi/2,0,0))
  if car_i<2:beam('Articulated coupler',(x+5,y,z-.17),(x+5.8,y,z-.17),.15,'ink',train,10)
 # A visual backdrop with soft distant hills, intentionally excluded from park facility count.
 backdrop=asset('presentation','aurelune-distant-hills','雾远山丘（展陈背景）','environment',(0,0,0),'Presentation-only, outside park grounds; original subdued miniature diorama scenery')
 # Continuous mountain backdrop (not detached ellipsoidal proxy hills).
 def height(x,y):
  qx=x/910; qy=(y-460)/600
  if abs(qx)>=1 or qy<=0 or qy>=1:return -14.2
  fade=(1-abs(qx)**3)**1.4 * sin(pi*qy)**1.45
  h=(33+29*(.5+.5*cos(x/168+y/90))+23*(.5+.5*sin(x/112-y/84))+8*sin(x/44)*cos(y/57))*fade
  return -14.2+h
 nx,ny=100,48
 verts=[(-910+1820*i/nx,460+600*j/ny,height(-910+1820*i/nx,460+600*j/ny)) for j in range(ny+1) for i in range(nx+1)]
 faces=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
 mesh('Continuous distant ridge',verts,faces,backdrop,'grass_dark',smooth=True)
 for j in range(490):
  x=R.uniform(-865,865);y=R.uniform(475,1000);z=height(x,y)
  if z<-8:continue
  # individual silhouettes and distant tree scale are deliberate.
  tree('Far forest canopy',x,y,z,R.uniform(6,13),backdrop,R.choice([0,1,2,4]))
