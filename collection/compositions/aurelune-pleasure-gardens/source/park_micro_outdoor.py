"""Tiny but genuinely modeled objects used in the outdoor park. Each has local origin,
separate glTF, host placement and macro camera. Original procedural geometry."""
from park_common import *
from park_details import kiosk,figure
import math,random
HOST='mist-island-postal-court'
def prop(slug,title,pos,description,cam=None,lens=52):
 c=asset('outdoor-props','park-prop-'+slug,title,'prop',pos,description)
 c['host_asset_id']=HOST;c['prop_type']=slug
 c['prop_category']=('guest-furniture' if slug in ('guest-stroller','souvenir-trolley','direction-post','refill-fountain') else ('stationery' if slug in ('folded-map','ticket-punch','postcard-rack') else ('personal-item' if slug in ('refill-bottle','instant-camera','pocket-compass') else 'souvenir')))
 c['camera_xyz']=list(cam or (pos[0]+.85,pos[1]-1.1,pos[2]+.9))
 c['look_at']=[pos[0],pos[1],pos[2]+.22];c['lens_mm']=lens
 return c
def build():
 # Model a believable outdoor guest service courtyard with open-front canopy.
 c=asset('west-island-infrastructure',HOST,'雾栖岛·旅人补给与明信片驿','service',(-710,35,0),'Small original public service court with open canopy, actual shelves, benches, counter and staged detachable props')
 box('Postal terrace stone foundation',(-710,35,.12),(22,22,.24),'limestone',c,bevel=.11)
 box('Visitor approach',(-710,18,.09),(5.5,14,.18),'pave',c)
 for x in (-720,-700):
  for y in (25.5,44.5):cyl('Terrace stone corner urn plinth',(x,y,.5),.43,.6,'ivory',c,20)
 kiosk(c,-710,40,.24,15,8,4.1,tag='TRAVEL',color='jade')
 # Counter from separate display rack on guest side.
 box('Craft display timber table',(-710,31,.82),(6.8,1.1,1.1),'darkwood',c,bevel=.08)
 box('Craft display table top',(-710,31,1.43),(7.3,1.26,.13),'lightwood',c,bevel=.035)
 for x in (-718.4,-701.6):
  lamp('Court lantern',x,28,.24,c,4.2);bench('Porch guest bench',x,34,.24,c,rot=pi/2)
 for x in (-714.3,-705.7):
  figure(c,'Guest waiting',x,27,.24,1.67,pi/2,'mint',pose=2)
 z=1.495;y=31
 # Pocket chronometer. Tarnished brass, crystal, radial engravings and two hands.
 x,y=-712.70,31.13;c=prop('pocket-compass','黄铜旅人罗盘',(x,y,z),'8.5 cm diameter magnetic-style souvenir, bezel, compass rose, engraved markings and lanyard')
 cyl('Machined brass lower case',(x,y,z+.016),.0425,.032,'brass',c,48)
 cyl('Ivory instrument face',(x,y,z+.034),.036,.009,'linen',c,48)
 ring('Polished raised casing',(x,y,z+.041),.040,.004,'copper',c,'Z',48)
 for j in range(32):
  t=j*pi/16;u=(cos(t),sin(t))
  beam('Compass etched radial index',(x+u[0]*.027,y+u[1]*.027,z+.040),(x+u[0]*(.035 if j%4==0 else .032),y+u[1]*(.035 if j%4==0 else .032),z+.040),.00065,'ink',c,8)
 for s,m in ((1,'terra'),(-1,'navy')):
  pts=[(x,y+s*.027,z+.041),(x-.007,y,z+.041),(x+.007,y,z+.041)]
  mesh('Inlaid directional hand',pts,[(0,1,2)],c,m)
 ring('Lanyard brass eye',(x,y+.054,z+.013),.011,.003,'copper',c,'Z',24)
 c['camera_xyz']=[x+.09,y-.14,z+.19];c['look_at']=[x,y,z+.025];c['lens_mm']=54
 # Souvenir mechanical Ferris wheel, 26cm high.
 x,y=-712.43,30.99;c=prop('desk-wheel','铜制浮光天轮纪念摆件',(x,y,z),'26cm miniature wheel desk object with solid tiny cabins, rail and turned wood plinth')
 box('Wheel souvenir timber base',(x,y,z+.011),(.23,.11,.022),'darkwood',c,bevel=.004)
 for s in (-1,1):beam('Tiny support strut',(x+s*.067,y,z+.022),(x,y,z+.151),.005,'brass',c,10)
 for dy in (-.013,.013):
  ring('Tiny polished wheel rim',(x,y+dy,z+.151),.105,.0033,'copper',c,'Y',64)
  for j in range(12):
   t=j*pi/6;beam('Tiny tension spoke',(x,y+dy,z+.151),(x+.105*cos(t),y+dy,z+.151+.105*sin(t)),.0016,'brass',c,8)
 for j in range(12):
  t=j*pi/6;xx=x+.105*cos(t);zz=z+.151+.105*sin(t)
  box('Tiny Ferris cabin',(xx,y,zz-.009),(.026,.025,.022),('jade','coral','cream')[j%3],c,bevel=.004)
 c['camera_xyz']=[x+.32,y-.46,z+.38];c['look_at']=[x,y,z+.13];c['lens_mm']=49
 # Ticket punch and roll. A mechanical prop in realistic dimensions.
 x,y=-712.12,31.16;c=prop('ticket-punch','机械检票钳与纸票',(x,y,z),'Handheld metal ticket punch, return hinge and perforated roll, actual 14cm size')
 box('Lower steel punch handle',(x,y,z+.012),(.15,.025,.024),'ink',c,bevel=.003)
 box('Upper punch arm',(x+.014,y,z+.039),(.12,.023,.014),'brass',c,bevel=.003,rot=(0,-.15,0))
 cyl('Hinge pivot pin',(x-.051,y,z+.025),.009,.036,'brass',c,20,rotation=(pi/2,0,0))
 cyl('Steel punch point',(x+.068,y,z+.022),.004,.036,'slate',c,18)
 cyl('Rolled admission tickets',(x+.11,y+.06,z+.023),.023,.04,'cream',c,32,rotation=(pi/2,0,0))
 cyl('Roll cardboard core',(x+.11,y+.083,z+.023),.006,.006,'wood',c,20,rotation=(pi/2,0,0))
 for j in range(5):
  xx=x+.085+j*.028
  box('Perforated ticket slip',(xx,y+.105,z+.004),(.0278,.046,.004),'linen',c,bevel=.0007)
  for k in range(4):box('Printed tiny ticket line',(xx-.009,y+.091+k*.009,z+.006),(.013,.0008,.0005),'jade',c)
 c['camera_xyz']=[x+.15,y-.23,z+.27];c['look_at']=[x+.04,y+.04,z+.02];c['lens_mm']=49
 # Camera.
 x,y=-711.80,31.04;c=prop('instant-camera','雾栖即拍相机',(x,y,z),'Pocket camera lens stack with aperture, body leather, buttons and viewfinder')
 box('Rounded leather camera body',(x,y,z+.042),(.129,.051,.084),'darkwood',c,bevel=.008)
 box('Camera top brass trim',(x,y,z+.079),(.126,.052,.012),'brass',c,bevel=.003)
 for rad,depth,yy,m in [(.031,.018,y-.03,'ink'),(.027,.017,y-.045,'brass'),(.023,.012,y-.055,'navy'),(.020,.004,y-.063,'glass')]:
  cyl('Camera lens cylinder',(x,yy,z+.043),rad,depth,m,c,36,rotation=(pi/2,0,0))
 box('Camera viewfinder housing',(x+.045,y-.027,z+.067),(.022,.006,.016),'brass',c,bevel=.002)
 box('Dark optical viewfinder',(x+.045,y-.031,z+.067),(.015,.003,.010),'glass',c)
 for j in (-1,1):cyl('Camera knurled top dial',(x+j*.043,y,z+.088),.009,.009,'ink',c,24)
 c['camera_xyz']=[x+.15,y-.23,z+.16];c['look_at']=[x,y,z+.041];c['lens_mm']=55
 # Postcard rack with real printed face panels, individually constructed cards.
 x,y=-711.48,31.18;c=prop('postcard-rack','明信片与印章展示架',(x,y,z),'Handheld timber card holder with six distinct illustrated miniature cards, stamp and ink pad')
 box('Card rack footing',(x,y,z+.009),(.23,.16,.018),'wood',c,bevel=.003)
 for s in (-1,1):box('Card rack end',(x+s*.105,y,z+.066),(.018,.16,.12),'lightwood',c,bevel=.002)
 for j in range(6):
  xx=x+(j%3-1)*.069;yy=y+(j//3)*.047-.04;zz=z+.075+(j//3)*.035
  box('Individual postcard stiff paper',(xx,yy,zz),(.065,.004,.10),('cream','mint','linen','peach','lavender','ivory')[j],c,rot=(.11,0,0))
  box('Illustration sky panel',(xx,yy-.003,zz+.013),(.051,.001,.050),('glass','coral','teal','jade','peach','mint')[j],c)
  for q in range(3):box('Hand-drawn postcard caption',(xx,yy-.004,zz-.015-q*.007),(.042-q*.008,.001,.001),'ink',c)
 cyl('Rubber souvenir stamp handle',(x+.15,y,z+.035),.013,.067,'wood',c,20)
 cyl('Rubber stamp base',(x+.15,y,z+.008),.019,.016,'ink',c,20)
 box('Small ink pad tin',(x+.15,y-.055,z+.008),(.046,.035,.016),'brass',c,bevel=.003)
 # Folded map, small paper silhouette of 3-parcel design.
 x,y=-711.10,31.02;c=prop('folded-map','三岛游园折页地图',(x,y,z),'Folded pocket visitor map with creases, three terrain shapes, water, route, miniature labels')
 for j in range(4):
  xx=x+.046*j
  box('Folded paper sheet',(xx,y,z+.004+(.001 if j%2 else 0)),(.046,.11,.003),'linen',c,rot=(0,.035 if j%2 else -.035,0))
  box('Map fold engraved line',(xx-.021,y,z+.007),(.001,.105,.001),'sandstone',c)
 for i,s in enumerate((-.005,.06,.12)):
  xx=x+s;box('Map island illustration',(xx,y+.005,z+.009),(.035,.07,.001),('jade','leaf_light','mint')[i],c,bevel=.001)
  box('Map park path',(xx,y+.005,z+.010),(.031,.004,.001),'cream',c)
  for q in (-1,1):box('Map plus walkway',(xx,y+q*.012,z+.011),(.003,.027,.001),'cream',c)
 c['camera_xyz']=[x+.12,y-.24,z+.26];c['look_at']=[x+.06,y,z+.003];c['lens_mm']=56
 # Gift parcel with printed enamel ribbon.
 x,y=-710.75,31.17;c=prop('gift-box','浮光礼盒与缎带',(x,y,z),'Rectangular souvenir package, separate lid and wraparound ribbon, small bow')
 box('Gift box paperboard',(x,y,z+.056),(.16,.115,.112),'jade',c,bevel=.004)
 box('Lift-off ivory gift lid',(x,y,z+.115),(.164,.119,.024),'cream',c,bevel=.004)
 for xx in (-.013,.013):box('Ribbon ivory stripe',(x+xx,y,z+.129),(.023,.122,.002),'coral',c)
 for yy in (-.011,.011):box('Ribbon cross stripe',(x,y+yy,z+.130),(.165,.022,.002),'coral',c)
 for d in (-1,1):
  pts=[(x,y,z+.135),(x+d*.040,y-.014,z+.157),(x+d*.067,y,z+.147),(x+d*.040,y+.016,z+.155),(x,y,z+.135)]
  tube('Silk ribbon bow loop',pts,.006,'terra',c,True,2)
 ico('Ribbon center knot',(x,y,z+.144),(.012,.009,.009),'terra',c,2)
 # Water bottle and lidded cup.
 x,y=-710.46,31.01;c=prop('refill-bottle','可重复使用的水瓶与随行杯',(x,y,z),'25cm reusable enamel water bottle and ceramic travel mug with cap and handle')
 cyl('Bottle body',(x,y,z+.09),.032,.18,'mint',c,32)
 cone('Bottle shoulder',(x,y,z+.191),.032,.018,.026,'mint',c,32)
 cyl('Bottle threaded neck',(x,y,z+.216),.018,.025,'brass',c,24)
 cyl('Bottle cream lid',(x,y,z+.237),.022,.023,'cream',c,32)
 ring('Bottle carrying loop',(x,y,z+.255),.015,.004,'ink',c,'Y',28)
 xx=x+.09
 cone('Ceramic travel mug',(xx,y,z+.055),.032,.04,.11,'ivory',c,32)
 cyl('Travel mug lid',(xx,y,z+.115),.041,.013,'jade',c,32)
 ring('Ceramic handle',(xx+.040,y,z+.06),.026,.005,'ivory',c,'Y',28)
 # Windmill toy + spinner.
 x,y=-710.15,31.17;c=prop('pinwheel-toy','手工纸风车与木柄',(x,y,z),'Tiny four-fold paper pinwheel on a real wooden dowel, painted folded blades')
 cyl('Pinwheel wood stick',(x,y,z+.115),.006,.23,'lightwood',c,16)
 for j in range(4):
  t=j*pi/2;u=Vector((cos(t),0,sin(t)));v=Vector((-sin(t),0,cos(t)));p=Vector((x,y-.012,z+.236))
  mesh('Folded paper pinwheel blade',[p,p+u*.071+v*.05,p+u*.083-v*.026,p+u*.025+Vector((0,-.015,0))],[(0,1,3),(1,2,3)],c,('coral','cream','mint','lavender')[j])
 ico('Pinwheel fixing pin',(x,y-.023,z+.236),.009,'brass',c,2)
 # Enamel moon charm, its loose jump-ring chain and tiny clasp.
 x,y=-709.86,31.21;c=prop('moon-charm','月牙珐琅钥匙坠',(x,y,z),'4cm original enamel crescent charm, miniature brass border and chain')
 verts=[]
 for j in range(25):
  t=-1.35+j*2.70/24;verts.append((x+.026*cos(t),y+.026*sin(t),z+.008))
 for j in range(24,-1,-1):
  t=-1.35+j*2.70/24;verts.append((x+.010+.016*cos(t),y+.020*sin(t),z+.008))
 mesh('Enamel moon inset',verts,[tuple(range(len(verts)))],c,'jade')
 tube('Brass moon edging',verts,.0014,'brass',c,True,2)
 for j in range(5):ring('Fine linked jump chain',(x-.025-.008*j,y+.011,z+.0075),.005,.0011,'brass',c,'Z' if j%2 else 'Y',20)
 ring('Split key ring',(x-.079,y+.013,z+.008),.016,.0018,'brass',c,'Z',40)
 c['camera_xyz']=[x+.06,y-.12,z+.14];c['look_at']=[x-.025,y,z+.007];c['lens_mm']=62
 # Stamp passport with actual separate cover, paper leaves, hinges and tiny ink pattern.
 x,y=-709.56,31.05;c=prop('park-passport','浮光纪念盖章册',(x,y,z),'Open 9cm pocket travel passport with individually layered paper leaves and miniature stamp graphics')
 box('Left passport cover',(x-.047,y,z+.006),(.095,.129,.012),'deep_jade',c,bevel=.002)
 box('Right passport cover',(x+.047,y,z+.006),(.095,.129,.012),'deep_jade',c,bevel=.002)
 for j in range(7):
  for sy in (-1,1):box('Passport separate paper leaf',(x+sy*.046,y,z+.014+j*.0013),(.088,.122,.0012),'linen',c,bevel=.0004)
 beam('Book binding spine',(x,y-.062,z+.012),(x,y+.062,z+.012),.0026,'brass',c,8)
 for sy in (-1,1):
  for j in range(4):
   xx=x+sy*.046;yy=y+.043-j*.021
   ring('Circular park stamp impression',(xx,yy,z+.0235),.0087,.0007,('coral','jade','lavender')[j%3],c,'Z',24)
   for k in range(3):box('Stamp lettering strokes',(xx+.02,yy+.004-k*.003,z+.024),(.013,.0007,.0004),'ink',c)
 c['camera_xyz']=[x+.12,y-.20,z+.24];c['look_at']=[x,y,z+.015];c['lens_mm']=56
 # Tiny decorative LED-style lantern (geometry only, no functional electrical design).
 x,y=-709.23,31.13;c=prop('souvenir-lantern','掌上金丝纪念灯',(x,y,z),'11cm decorative miniature lantern: brass cage, enamel plinth, glass panels and carrying ring')
 cyl('Mini lantern brass foot',(x,y,z+.008),.032,.016,'brass',c,32)
 cyl('Mini lantern dome base',(x,y,z+.017),.028,.009,'jade',c,24)
 for j in range(8):
  a=j*pi/4;p0=(x+.027*cos(a),y+.027*sin(a),z+.021);p1=(x+.024*cos(a),y+.024*sin(a),z+.090)
  beam('Fine lantern corner post',p0,p1,.0025,'brass',c,8)
  b=(j+1)*pi/4;q=(x+.027*cos(b),y+.027*sin(b),z+.021);r=(x+.024*cos(b),y+.024*sin(b),z+.090)
  mesh('Milk glass lantern pane',[p0,q,r,p1],[(0,1,2,3)],c,'mint' if j%2 else 'glass')
 cone('Lantern flared brass eave',(x,y,z+.097),.032,.012,.016,'brass',c,24)
 ring('Mini carrying ring',(x,y,z+.115),.011,.0021,'brass',c,'Y',24)
 c['camera_xyz']=[x+.16,y-.20,z+.18];c['look_at']=[x,y,z+.06];c['lens_mm']=55
 # A usable actual life-size stroller with curved tubes and rubber wheels.
 x,y,z=-714.9,28.6,.24;c=prop('guest-stroller','折叠亲子童车',(x,y,z),'Original 95cm-high stroller, foldable X-frame silhouette, seat, fabric hood, strap and wheels',cam=(x+1.2,y-1.5,z+1.2),lens=37)
 for s in (-1,1):
  X=x+s*.23
  beam('Stroller cross frame',(X,y-.30,z+.14),(X,y+.27,z+.83),.022,'ink',c,12)
  beam('Stroller crossed lower frame',(X,y+.27,z+.14),(X,y-.20,z+.67),.022,'ink',c,12)
  for yy in (-.30,.27):
   cyl('Stroller rubber wheel',(X, y+yy,z+.117),.116,.045,'rubber',c,24,rotation=(0,pi/2,0))
   cyl('Stroller wheel hub',(X+s*.026,y+yy,z+.117),.048,.012,'brass',c,20,rotation=(0,pi/2,0))
 box('Stroller seat pad',(x,y,z+.49),(.45,.46,.06),'jade',c,bevel=.025)
 box('Stroller seat upright',(x,y+.19,z+.68),(.45,.055,.39),'jade',c,bevel=.025,rot=(.16,0,0))
 for j in range(8):
  a=j*pi/8;b=(j+1)*pi/8;v=[(x+s*.25,y+.10+.29*cos(t),z+.72+.29*sin(t)) for s,t in ((-1,a),(1,a),(1,b),(-1,b))]
  mesh('Stroller folded fabric canopy',v,[(0,1,2,3)],c,'linen' if j%2 else 'mint')
 beam('Padded stroller push handle',(x-.24,y+.27,z+.84),(x+.24,y+.27,z+.84),.04,'wood',c,12)
 for s in (-1,1):beam('Safety harness strap',(x+s*.08,y-.05,z+.54),(x+s*.17,y+.16,z+.78),.008,'ink',c,8)
 # Luggage and handcart by kiosk.
 x,y,z=-705.2,28.6,.24;c=prop('souvenir-trolley','游客手拉行李小车',(x,y,z),'Compact steel handcart, actual rubber wheels, leather trunks and tied baggage',cam=(x+1.35,y-1.4,z+1.18),lens=35)
 box('Handcart timber flatbed',(x,y,z+.18),(.62,.90,.10),'wood',c,bevel=.035)
 for s in (-1,1):
  cyl('Cart wheel',(x+s*.35,y+.14,z+.14),.14,.06,'rubber',c,28,rotation=(0,pi/2,0))
  cyl('Wheel hub cap',(x+s*.387,y+.14,z+.14),.06,.015,'brass',c,20,rotation=(0,pi/2,0))
 beam('Cart push handle stem',(x,y-.4,z+.20),(x,y-.65,z+.89),.035,'ink',c,12)
 beam('Cart push handle grip',(x-.21,y-.65,z+.89),(x+.21,y-.65,z+.89),.044,'darkwood',c,12)
 for j,dim in enumerate(((.43,.44,.29),(.45,.34,.24))):
  xx=x;yy=y-.17+j*.39;zz=z+.23+dim[2]/2
  box('Leather strapped suitcase',(xx,yy,zz),dim,'terra' if j else 'jade',c,bevel=.026)
  for dx in (-.13,.13):box('Suitcase leather strap',(xx+dx,yy,zz+dim[2]/2+.005),(.041,dim[1],.02),'darkwood',c,bevel=.005)
  beam('Suitcase small folded handle',(xx-.085,yy,zz+dim[2]/2+.035),(xx+.085,yy,zz+dim[2]/2+.035),.017,'brass',c,12)
 # Hand-painted guest route direction marker.
 x,y,z=-719.3,27,.24;c=prop('direction-post','黄铜路标与游园方向牌',(x,y,z),'Human-scale enamel signpost with direction arrow geometry and etched lettering',cam=(x+1.3,y-2.6,z+2.3),lens=34)
 cyl('Bronze signpost column',(x,y,z+1.33),.075,2.66,'brass',c,24)
 cyl('Directional post footing',(x,y,z+.1),.23,.2,'limestone',c,24)
 for i,(word,m) in enumerate((('NORTH','jade'),('GARDEN','coral'),('STUDIO','deep_jade'))):
  zz=z+2.13-i*.28
  box('Enamel rectangular arrow body',(x+.31,y,zz),(.63,.055,.22),m,c,bevel=.024)
  mesh('Embossed arrow tip',[(x+.62,y-.029,zz-.11),(x+.79,y-.029,zz),(x+.62,y-.029,zz+.11)],[(0,1,2)],c,m)
  label('Route marker lettering',word,(x+.31,y-.032,zz),.10,'cream',c)
 ico('Signpost finial',(x,y,z+2.71),.10,'brass',c,2)
 # Classic public drinking fountain, refill spout with real bowl.
 x,y,z=-700.8,27,.24;c=prop('refill-fountain','户外饮水台',(x,y,z),'Actual single sculptural drinking water fountain, valve, concave bowl, drain and refill spout',cam=(x+1.15,y-1.55,z+1.4),lens=40)
 cyl('Fountain limestone foot',(x,y,z+.10),.36,.2,'limestone',c,32)
 cone('Fountain sculpted body',(x,y,z+.53),.21,.15,.72,'stone',c,32)
 cyl('Fountain bowl shell',(x,y,z+.92),.30,.12,'brass',c,40,r2=.34)
 cyl('Fountain inner basin',(x,y,z+.978),.28,.027,'slate',c,40)
 ring('Bowl rolled rim',(x,y,z+1.006),.32,.018,'brass',c,'Z',48)
 cyl('Drain strainer',(x,y,z+1.002),.047,.013,'ink',c,24)
 tube('Brass arched water spout',[(x,y+.23,z+1.01),(x,y+.23,z+1.25),(x,y+.15,z+1.34),(x,y+.035,z+1.28)],.027,'brass',c,False,2)
 cyl('Refill valve',(x+.22,y+.13,z+1.012),.045,.055,'jade',c,16)
