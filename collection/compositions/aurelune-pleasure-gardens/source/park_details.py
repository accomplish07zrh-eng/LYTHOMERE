"""Human-scale public-realm details. Independent, reusable courts and visitor figures.
These are real geometry and optional props, not counted as major rides."""
from park_common import *
from zone_landscape import planting_bed
import random, math
R=random.Random(22140)
def arch(name,x,y,z,w,h,depth,matname,c):
 # Real opening: thick curved masonry voussoirs, each independently patterned.
 r=w/2;spring=h-r
 if spring<.5:spring=.5
 for s in (-1,1):
  box(name+' jamb',(x+s*(r+.24),y,z+spring/2),(.49,depth,spring),'limestone',c,bevel=.05)
 for j in range(20):
  th0=j*pi/20+.005;th1=(j+1)*pi/20-.005;rr=r+.5
  vs=[(x+rad*cos(t),y+yy,z+spring+rad*sin(t)) for yy in (-depth/2,depth/2) for rad,t in [(r,th0),(rr,th0),(rr,th1),(r,th1)]]
  mesh(name+' stone voussoir',vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],c,matname if j%3 else 'cream')
def court_base(c,x,y,w=24,d=17):
 box('Rounded stone court',(x,y,.14),(w,d,.24),'pave',c,bevel=.11)
 # geometric brass edge inlay, local paved connection to the 24 m boulevard
 for s in (-1,1):
  box('Edge stone course',(x+s*(w/2-.35),y,.29),(.58,d-.75,.10),'limestone',c)
  box('Edge stone course',(x,y+s*(d/2-.35),.29),(w-.75,.58,.10),'limestone',c)
 sign=1 if y>0 else -1
 box('Open pedestrian link',(x,sign*19.5,.12),(7,16.8,.18),'pave',c)
def stool(name,x,y,z,c,color='wood'):
 cyl(name+' padded seat',(x,y,z+.58),.38,.12,color,c,16)
 for j in range(3):
  t=2*pi*j/3
  beam(name+' tapered leg',(x+.25*cos(t),y+.25*sin(t),z+.03),(x+.15*cos(t),y+.15*sin(t),z+.53),.055,'wood',c,8)
def table(name,x,y,z,c,r=.8,m='lightwood'):
 cyl(name+' stone/wood top',(x,y,z+.9),r,.13,m,c,32)
 cyl(name+' brass pedestal',(x,y,z+.43),.12,.86,'brass',c,12)
 cyl(name+' weighted base',(x,y,z+.075),.4,.15,'darkwood',c,16)
def umbrella(name,x,y,z,c,color='coral'):
 cyl(name+' post',(x,y,z+1.65),.07,3.3,'ink',c,10)
 for i in range(8):
  a=i*pi/4;b=(i+1)*pi/4
  verts=[(x,y,z+3.37),(x+2.3*cos(a),y+2.3*sin(a),z+2.86),(x+2.3*cos(b),y+2.3*sin(b),z+2.86)]
  mesh(name+' canvas panel',verts,[(0,1,2)],c,color if i%2==0 else 'linen')
  beam(name+' umbrella rib',verts[0],verts[1],.025,'lightwood',c,6)
 ico(name+' finial',(x,y,z+3.48),.16,'brass',c,2)
def kiosk(c,x,y,z,w,d,h,facing=1,tag='STALL',color='jade'):
 """Open front, side mullions, furniture and sloped canopy; no blocked entrance."""
 box(tag+' stone plinth',(x,y,z+.1),(w,d,.2),'stone',c,bevel=.08)
 for sx in (-1,1):
  for sy in (-1,1):box(tag+' timber post',(x+sx*(w/2-.25),y+sy*(d/2-.25),z+h/2),(.36,.36,h),'darkwood',c,bevel=.05)
 box(tag+' solid back wall',(x,y+facing*(d/2-.1),z+h/2),(w,.24,h),'ivory',c)
 for s in (-1,1):box(tag+' side panel',(x+s*(w/2-.15),y,z+.76),(.30,d,1.52),color,c,bevel=.08)
 box(tag+' counter',(x,y-facing*(d/2-.6),z+.68),(w-1.25,.92,1.36),color,c,bevel=.10)
 box(tag+' counter slab',(x,y-facing*(d/2-.6),z+1.42),(w-1.05,1.08,.16),'lightwood',c,bevel=.055)
 for s in (-1,1):
  cx=x+s*(w/2-1.1)
  box(tag+' shelf back panel',(cx,y+facing*1.32,z+1.5),(1.4,.10,2.8),'wood',c,bevel=.035)
  for dx in (-.67,.67):
   box(tag+' shelf upright',(cx+dx,y+facing*.78,z+1.5),(.09,1.2,2.8),'darkwood',c,bevel=.035)
  for j in range(3):
   box(tag+' shelf ledge',(cx,y+facing*.8,z+1.02+j*.7),(1.47,1.3,.1),'lightwood',c,bevel=.025)
   for k in range(4):
    xx=cx-.43+.29*k
    cyl(tag+' glass jar',(xx,y+facing*.55,z+1.23+j*.7),.12,.28,R.choice(['glass','cream','peach','mint']),c,12)
    cyl(tag+' glass jar stopper',(xx,y+facing*.55,z+1.39+j*.7),.13,.045,'brass',c,12)
 roof_gable('ROOF_'+tag,(x,y,z+h),w+.75,d+.75,h*.33,'roof',c)
 box(tag+' enamel fascia',(x,y-facing*(d/2+.1),z+h-.32),(w-.3,.18,.68),color,c,bevel=.06)
 if facing==1:label(tag+' fascia lettering',tag,(x,y-d/2-.22,z+h-.3),.58,'cream',c)
 # Architectural mouldings, roof standing seams, striped retractable awning and crafted lanterns.
 for s in (-1,1):
  for yy in [y-d/2+.4,y+d/2-.4]:
   box(tag+' pale plinth band',(x+s*(w/2-.25),yy,z+.36),(.66,.66,.28),'limestone',c,bevel=.06)
   box(tag+' brass capital',(x+s*(w/2-.25),yy,z+h-.18),(.57,.57,.22),'brass',c,bevel=.04)
  for j in range(11):
   yy=y-(d+.7)/2+j*(d+.7)/10
   beam(tag+' standing roof metal seam',(x+s*(w+.75)/2,yy,z+h+.02),(x,yy,z+h+h*.33+.025),.045,'jade',c,8)
 beam(tag+' copper roof ridge',(x,y-(d+.85)/2,z+h+h*.33+.07),(x,y+(d+.85)/2,z+h+h*.33+.07),.105,'copper',c,12)
 # Beaded panelling across guest-facing counter.
 for j in range(6):
  xx=x-(w-1.15)/2+(j+.5)*(w-1.15)/6;yy=y-facing*(d/2-.6+.48)
  box(tag+' front wainscot panel',(xx,yy,z+.69),((w-1.5)/6,.075,.96),color,c,bevel=.04)
  for sy in (-1,1):
   box(tag+' gilt panel border',(xx,yy-facing*.045,z+.69+sy*.43),((w-1.5)/6-.12,.045,.055),'brass',c)
  for sx in (-1,1):
   box(tag+' gilt panel border',(xx+sx*((w-1.5)/6-.15)/2,yy-facing*.045,z+.69),(.052,.045,.86),'brass',c)
 for j in range(12):
  xa=x-(w-.15)/2+j*(w-.15)/12;xb=xa+(w-.15)/12
  y0=y-facing*(d/2+.13);y1=y-facing*(d/2+1.85)
  mesh(tag+' awning stripe',[(xa,y0,z+h+.05),(xb,y0,z+h+.05),(xb,y1,z+h-.53),(xa,y1,z+h-.53)],[(0,1,2,3)],c,color if j%2==0 else 'linen')
  box(tag+' scalloped valance',((xa+xb)/2,y1,z+h-.63),(xb-xa,.12,.21),color if j%2==0 else 'linen',c,bevel=.06)
 for s in (-1,1):
  beam(tag+' awning side strut',(x+s*(w/2-.2),y-facing*(d/2-.2),z+h-.8),(x+s*(w/2-.2),y-facing*(d/2+1.85),z+h-.55),.055,'brass',c,8)
  xx=x+s*(w/2-1.3);yy=y-facing*(d/2-.25)
  cyl(tag+' copper pendant cap',(xx,yy,z+h-.15),.24,.10,'brass',c,16)
  ico(tag+' amber pendant glass',(xx,yy,z+h-.38),(.16,.16,.23),'light',c,2)
 # Menu plaque and boxed supplies along the back wall.
 box(tag+' chalkboard menu',(x,y+facing*(d/2-.27),z+2.12),(2.9,.10,1.7),'darkwood',c,bevel=.055)
 for i in range(4):
  box(tag+' chalk menu line',(x,y+facing*(d/2-.33),z+2.72-i*.31),(2.1-i*.2,.022,.055),'linen',c)
 for j in range(3):
  xx=x-(w-1)/2+(j+.5)*(w-1)/3
  box(tag+' display platter',(xx,y-facing*(d/2-.6),z+1.52),(1.16,.55,.06),'brass',c)
  if tag=='TEA':
   yy=y-facing*(d/2-.55)
   ico('Porcelain teapot body',(xx,yy,z+1.76),(.24,.19,.18),'cream',c,2)
   cyl('Porcelain teapot lid',(xx,yy,z+1.93),.16,.055,'cream',c,18)
   ico('Porcelain teapot knob',(xx,yy,z+1.99),.04,'brass',c,2)
   beam('Porcelain teapot spout',(xx-.16,yy,z+1.72),(xx-.42,yy,z+1.93),.055,'cream',c,10)
   ring('Porcelain teapot handle',(xx+.24,yy,z+1.78),.12,.025,'cream',c,'Y',24)
   for s in (-.37,.37):
    cyl('Tea bowl',(xx+s,yy-.21,z+1.64),.105,.11,'cream',c,20)
    cyl('Tea liquid',(xx+s,yy-.21,z+1.70),.079,.008,'wood',c,20)
    ring('Cupped rim',(xx+s,yy-.21,z+1.70),.086,.012,'brass',c,'Z',24)
  else:
   for k in range(4):
    ico(tag+' decorative pastry',(xx-.4+.28*k,y-facing*(d/2-.55),z+1.63),(.13,.19,.11),R.choice(['peach','terra','cream','coral']),c,2)
def figure(c,name,x,y,z,size=1.65,rot=0,coat='navy',skin='#D4AC92',pose=0):
 skinmat=mat('visitor-skin-'+skin.lstrip('#'),skin)
 def P(dx,dy,dz):return(x+dx*cos(rot)-dy*sin(rot),y+dx*sin(rot)+dy*cos(rot),z+dz)
 # Stylized life-size silhouettes with actual limbs, varied clothes, no identity.
 hip=size*.53;shoulder=size*.78
 for j in (-1,1):
  beam(name+' trouser leg',P(j*.12,0,hip),P(j*.11,(-.11 if j==1 and pose else .02),.14),size*.066,'darkwood',c,8)
  ico(name+' shoe',P(j*.11,(-.13 if j==1 and pose else -.04),.085),(.115,.18,.095),'ink',c,1)
 ico(name+' tailored coat',P(0,0,size*.62),(size*.18,size*.12,size*.23),coat,c,2)
 cyl(name+' neck',P(0,0,size*.855),size*.054,size*.13,skinmat,c,8)
 ico(name+' head',P(0,0,size*.91),(size*.103,size*.101,size*.125),skinmat,c,2)
 ico(name+' hair',P(0,.005,size*.962),(size*.106,size*.103,size*.07),'darkwood',c,2)
 for j in (-1,1):
  wrist=P(j*.25,.13 if pose and j==1 else -.02,size*.48 if not(pose and j==1) else size*.70)
  beam(name+' sleeve',P(j*.16,0,shoulder),wrist,size*.062,coat,c,8)
  ico(name+' hand',wrist,size*.052,skinmat,c,1)
 if pose==2:
  box(name+' satchel',P(.15,.15,size*.58),(.23,.17,.35),'copper',c,bevel=.04,rot=rot)
def build():
 # Leisure courts placed only in the unused promenade pockets.
 c=asset('promenade-public-realm','aurelune-pastry-market','薄雾风物市集','service',(-350,36,0),'Open shaded market, small tea/pastry stalls, display counters and seating')
 court_base(c,-350,36,29,18)
 for x,tag,color in ((-357.3,'TEA','jade'),(-342.7,'BREAD','coral')):kiosk(c,x,39,.26,10.5,7.9,3.6,tag=tag,color=color)
 for q,tx in enumerate((-357.3,-342.7)):
  figure(c,'Cafe server '+str(q),tx,39,.46,1.68,0,'cream',pose=1)
 for x in (-359,-350,-341):
  table('Cafe terrace table',x,30,.25,c,.66);umbrella('Striped sunshade',x,30,.25,c,'terra')
  for a in (0,pi/2,pi,3*pi/2):stool('Cafe terrace stool',x+1.05*cos(a),30+1.05*sin(a),.25,c)
 for xx in (-363,-337):
  cyl('Stone planter',(xx,33,.55),.85,.76,'limestone',c,20)
  ico('Delicate clipped blossom',(xx,33,1.18),(.79,.72,.85),'flower',c,2)
 # Postcard workshop: open arrival porch and detailed display emplacements.
 c=asset('promenade-public-realm','aurelune-postcard-workshop','旅人明信片坊','experience',(-380,-36,0),'Stamp-your-journey and postcard craft display, open gallery, seating and miniature mail counter')
 court_base(c,-380,-36,20,18)
 for s in (-1,1):
  x=-380+s*7.6
  for y in (-43,-30):cyl('Gallery limestone column',(x,y,2.7),.27,5.15,'cream',c,20)
 arch('Open gallery arch',-380,-27.8,.25,7.8,4.8,.6,'ivory',c)
 roof_gable('ROOF_Postcard gallery',(-380,-36,5.5),21,16,2.6,'jade',c)
 box('Crafting counter',(-380,-42,1.0),(14,1.25,1.5),'wood',c,bevel=.09)
 for i in range(7):
  x=-386+i*2
  box('Framed postcard panel',(x,-42.65,2.15),(1.6,.12,1.75),'brass',c)
  box('Printed illustration board',(x,-42.56,2.15),(1.42,.1,1.55),R.choice(['linen','mint','peach','lavender']),c)
  for j in range(3):ico('Landscape print motif',(x-.35+j*.33,-42.48,1.92+j*.16),(.17,.035,.22),'jade',c,1)
 for x in (-385,-380,-375):
  table('Handcraft display table',x,-35,.25,c,.9);stool('Workshop seat',x-1.3,-35,.25,c);stool('Workshop seat',x+1.3,-35,.25,c)
 # Open stone chess pavilion is a fourth social games setting.
 c=asset('promenade-public-realm','aurelune-open-chess-garden','石弈亭','experience',(-192,36,0),'Outdoor sheltered public chess and Go tables with carved empty seats, quiet garden')
 court_base(c,-192,36,26,18)
 for x in (-201,-183):
  for y in (29,43):
   cyl('Stone pavilion column',(x,y,2.28),.36,4.16,'ivory',c,20)
   cyl('Bronze bracket',(x,y,4.36),.61,.26,'brass',c,16)
 roof_gable('ROOF_Open chess pavilion',(-192,36,4.54),22,17,3.25,'roof',c)
 for q in (-199,-192,-185):
  box('Carved square games table',(q,36,1.05),(2.4,2.4,.19),'lightwood',c,bevel=.07)
  box('Stone pedestal',(q,36,.52),(.78,.78,.93),'stone',c,bevel=.09)
  for i in range(9):
   v=-1+i*.25
   box('Board engraved line',(q+v,36,1.155),(.018,2,.009),'ink',c)
   box('Board engraved line',(q,36+v,1.155),(2,.018,.009),'ink',c)
  for j,(ii,jj) in enumerate(R.sample([(ii,jj) for ii in range(-3,4) for jj in range(-3,4)],12)):
   xx=q+ii*.25;yy=36+jj*.25
   cyl('Black and cream chess piece',(xx,yy,1.19),.095,.063,'ink' if j%2 else 'cream',c,12)
  for s in (-1,1):stool('Chess garden stone stool',q,36+s*1.75,.25,c,'stone')
 for x in (-203,-181):planting_bed('Chess pavilion flower box',x,44,3.5,2.4,c)
 # Small open-air acoustic stage has real instruments and seating, not a facade.
 c=asset('promenade-public-realm','aurelune-lantern-music-court','花灯音乐庭','experience',(330,36,0),'Open acoustic stage, upright piano, string instruments and audience seats; no performance logic')
 court_base(c,330,36,28,18)
 box('Raised circular performance platform',(330,40,.42),(18,8,.55),'lightwood',c,bevel=.18)
 for x in (321.5,338.5):
  for y in (36.5,43.5):cyl('Canopy pillar',(x,y,2.55),.29,4.6,'stone',c,18)
 roof_gable('ROOF_Music pavilion',(330,40,4.95),19.5,10.5,2.3,'copper',c)
 box('Upright piano case',(328.5,42,1.42),(1.84,.72,1.35),'darkwood',c,bevel=.10)
 box('Piano key bed',(328.5,41.48,1.10),(1.7,.54,.20),'wood',c,bevel=.04)
 for i in range(26):box('Ivory piano key',(327.7+i*.061,41.40,1.21),(.054,.38,.025),'cream',c)
 for i in range(18):box('Black piano key',(327.74+i*.082,41.48,1.255),(.044,.18,.039),'ink',c)
 stool('Piano stool',328.5,40.4,.68,c,'wood')
 for x in (333,335):
  ico('Acoustic instrument body',(x,42.25,1.24),(.37,.16,.51),'wood',c,2)
  beam('Instrument neck',(x,42.25,1.5),(x-.2,42.25,2.12),.07,'darkwood',c,8)
  beam('Instrument music stand',(x,41.1,.68),(x,41.1,1.9),.055,'ink',c,8)
  box('Music sheet rack',(x,41.1,1.92),(.65,.12,.45),'wood',c,rot=(.32,0,0))
 for y in (29,32.2):
  for x in (323,326.5,330,333.5,337):bench('Audience seat',x,y,.25,c,rot=pi)
 # Quiet family rest and water point, with accessible ramp & roofed seating.
 c=asset('promenade-public-realm','aurelune-quiet-family-court','暖风亲子休息庭','service',(245,-36,0),'Open family shelter with shaded seats, refill area and stroller parking')
 court_base(c,245,-36,26,17.8)
 for sx in (-1,1):
  for sy in (-1,1):
   x=245+sx*10;y=-36+sy*6
   cyl('Corinthian-inspired stone column',(x,y,2.37),.37,4.4,'ivory',c,20)
   cyl('Column brass collar',(x,y,4.34),.48,.31,'brass',c,16)
 roof_gable('ROOF_Family rest shelter',(245,-36,4.82),23,16,2.55,'jade',c)
 for x in (239,245,251):
  for y in (-39,-33):bench('Family rest bench',x,y,.25,c,rot=0 if y< -36 else pi)
 box('Water refill cabinet',(255,-40,.98),(2.4,1.25,1.48),'cream',c,bevel=.13)
 cyl('Stainless water basin',(255,-40,1.76),.46,.12,'brass',c,24)
 for i in range(3):
  box('Recycling bins',(254+i*.78,-32,.75),(.68,.8,1.0),['jade','ink','coral'][i],c,bevel=.09)
 # Real stroller rack, tactile ramp surface.
 for x in (236,238,240):
  tube('Stroller parking U rack',[(x-.55,-42,.26),(x-.55,-42,1.1),(x+.55,-42,1.1),(x+.55,-42,.26)],.075,'jade',c)
 for i in range(5):box('Ramp tactile paving',(245,-27.9+i*.25,.267),(5.8,.18,.025),'gold',c)
 # Utility cart repair kiosk preserves park operations.
 c=asset('promenade-public-realm','aurelune-guest-services-kiosk','风帆补给驿','service',(375,36,0),'Small practical guest support stand, refill counter, information & stroller/cart service')
 court_base(c,375,36,20,18)
 kiosk(c,375,39,.26,13,9,4.1,tag='SERVICE',color='deep_jade')
 for x in (370,375,380):
  bench('Resting timber seat',x,29,.25,c,rot=pi)
 for x in (371,379):lamp('Service point lantern',x,31,.25,c,4.3)
 # Optional visitors are a separate scene prop collection, never counted as rides.
 c=asset('promenade-public-realm','aurelune-visitor-silhouettes','浮光游客·微缩生活人群','scenery',(0,0,0),'Optional life-size non-identifiable stylized visitors distributed along public promenades, independent group')
 pts=[]
 for i in range(100):
  side=-1 if i%2 else 1
  x=side*R.uniform(119,439);y=R.choice((-6.4,-3.2,3.2,6.4))+R.uniform(-1,1)
  for _ in range(100):
   if all(math.hypot(x-a,y-b)>1.65 for a,b in pts):break
   x=side*R.uniform(119,439);y=R.choice((-6.4,-3.2,3.2,6.4))+R.uniform(-1,1)
  if i==0:y-=2.5
  pts.append((x,y))
  size=R.uniform(1.42,1.85) if i%9 else R.uniform(.95,1.25)
  figure(c,'Visitor %03d'%i,x,y,.19,size,R.uniform(-pi,pi),R.choice(['navy','rose','mint','terra','cream','ink','lavender']),pose=i%3)
