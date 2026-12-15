"""LYTHOMERE • 镜潮港 | procedural, metric, Z up. No external models.
Pale carved limestone, patinated copper, shell-shaped sails and the evening tide.
All deck furniture, removable roof pieces, ride structure and water are editable.
"""
from park_common import *
from math import atan2, hypot, sqrt
from random import Random

TAU=2*pi
ZONE='water-harbor'

def _a(slug,title,kind,x,y,desc):
    return asset(ZONE,'tide-'+slug,title,kind,(x,y,0),desc)

def _loop(x,y,r,z=0,n=48,ry=None):
    return [(x+r*cos(TAU*i/n),y+(ry or r)*sin(TAU*i/n),z) for i in range(n)]

def _wave(nodes,steps=8,closed=True):
    """Interpolating spline. Endpoint tangent preserved for connecting piers."""
    v=[Vector(p) for p in nodes]
    def p(i):return v[i%len(v)] if closed else v[max(0,min(i,len(v)-1))]
    out=[]
    for i in range(len(v)-(not closed)):
        a,b,c,d=(p(i+k) for k in (-1,0,1,2))
        for j in range(steps):
            t=j/steps
            out.append(tuple(b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*(b-c)+d-a)))))
    if not closed:out.append(tuple(v[-1]))
    return out

def _sweep(c,name,pts,profile,m,loop=True,seal=False):
    """Sweep a custom 2D side/elevation profile along a 3D channel."""
    verts=[];faces=[];n=len(pts);w=len(profile)
    for i,(x,y,z) in enumerate(pts):
        prev=pts[(i-1)%n] if loop or i>0 else pts[i]
        nxt=pts[(i+1)%n] if loop or i<n-1 else pts[i]
        a=atan2(nxt[1]-prev[1],nxt[0]-prev[0])
        verts.extend((x-sin(a)*u,y+cos(a)*u,z+v) for u,v in profile)
    for i in range(n-(not loop)):
        j=(i+1)%n
        for k in range(w-(not seal)):
            l=(k+1)%w;faces.append((i*w+k,j*w+k,j*w+l,i*w+l))
    if seal and not loop:
        faces.extend([tuple(range(w)),tuple(reversed(range((n-1)*w,n*w)))])
    return mesh(name,verts,faces,c,m)

def _tier(c,name,loc,layers,m,n=64,ripple=0,waves=8):
    """Ribbed, upturned eaves or lamp caps; radii may be elliptical."""
    x,y,z=loc;vs=[];fs=[]
    for j,(rx,ry,h) in enumerate(layers):
        for i in range(n):
            a=TAU*i/n
            vs.append((x+rx*cos(a),y+ry*sin(a),z+h+ripple*cos(a*waves)*rx/layers[0][0]))
            if j:
                v=(j-1)*n+i;w=(j-1)*n+(i+1)%n
                fs.append((v,w,w+n,v+n))
    fs.extend([tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))])
    return mesh(name,vs,fs,c,m)

def _parasol(c,x,y,z,r=2.5,m='coral'):
    cyl('Parasols | foot',(x,y,z+.1),.43,.2,'stone',c,12)
    cyl('Parasols | spindle',(x,y,z+1.55),.065,3.1,'brass',c,10)
    for i in range(8):
        a=i*pi/4;b=a+pi/4
        vs=[(x,y,z+3.4)]+[(x+r*t*cos(u),y+r*t*sin(u),z+h) for t,h in ((.65,3.09),(1.,2.72)) for u in (a,b)]
        mesh('Canvas sunshade | panel',vs,[(0,1,2),(1,3,4,2)],c,m if i%2 else 'cream')
    ico('Parasols | finial',(x,y,z+3.43),.12,'gold',c,1)

def _rocks(c,x,y,z,s,rng,n=4):
    for i in range(n):
        a=i*2.4;r=s*(.15+.2*i)
        v=rng.uniform(.35,.7)*s
        height=.5*(.29+rng.uniform(.65,1.15))*v
        o=ico('Slate outcrop',(x+r*cos(a),y+r*sin(a),height),(v,.76*v,height+min(z,.03)),('stone','slate','sandstone')[i%3],c,1)
        o.rotation_euler[2]=rng.random()*6

def _palm(c,x,y,z,s=8,angle=0):
    # Single sculpted mesh of folded palm fronds.
    a=angle;tip=(x+.12*s*cos(a),y+.12*s*sin(a),z+s*.78)
    beam('Date palm | leaning trunk',(x,y,z),tip,.037*s,'wood',c,9)
    for k in range(2):
        vs=[];fs=[]
        for j in range(5):
            a=angle+TAU*(j+.5*k)/5
            for i in range(6):
                t=i/5;u=s*t*(.38-.10*k);v=.082*s*sin(t*pi)
                h=s*((.29+.16*k)*t-.36*t*t)
                b=len(vs)
                for q in (-1,0,1):
                    vs.append((tip[0]+u*cos(a)-q*v*sin(a),tip[1]+u*sin(a)+q*v*cos(a),tip[2]+h-.022*s*abs(q)))
                if i:fs.extend([(b-3,b,b+1,b-2),(b-2,b+1,b+2,b-1)])
        mesh('Date palm | pleated fan',vs,fs,c,('grass_dark','leaf')[k])

def _jet(c,p,q,h,r=.09):
    tube('Foam | arching water jet',[(p[0]+(q[0]-p[0])*i/12,p[1]+(q[1]-p[1])*i/12,p[2]+(q[2]-p[2])*i/12+h*i*(12-i)/36) for i in range(13)],r,'glass',c,res=1)
    ico('Foam | splash',q,(r*3,r*2,r*1.45),'white',c,1)

def _flag(c,x,y,z,h=6,s=1,m='coral'):
    cyl('Signal mast',(x,y,z+h/2),.083*s,h,'brass',c,8)
    ico('Signal mast | ball',(x,y,z+h),.17*s,'gold',c,1)
    vs=[(x+u*s,y+v*s,z+h-w*s) for u,v,w in ((0,0,.2),(1.6,.42,.29),(3.9,0,.8),(1.6,.42,1.32),(0,0,1.7))]
    mesh('Silk flying pennant',vs,[(0,1,3,4),(1,2,3)],c,m)

def _stonepath(c,pts,width=7):
    path_strip('Promenade | curb',pts,width+.66,.124,'sandstone',c)
    path_strip('Promenade | pavers',pts,width,.143,'limestone',c)

def _boat(c,p,yaw,length,width,m='jade',name='Cutter',seats=3):
    """Sharp bow, canoe-section timber keel, contrasting gunwale, transverse seats."""
    x,y,z=p;cx=cos(yaw);sy=sin(yaw)
    def pt(u,v,w):return (x+u*cx-v*sy,y+u*sy+v*cx,z+w)
    cross=[(-.5,.10),(-.39,.43),(-.18,.5),(.21,.5),(.40,.33),(.53,.02)]
    hull=[];fs=[];height=width*.36
    for j,(t,r) in enumerate(cross):
        for side,h in ((-1,1),(-.75,.23),(0,-.20),(.75,.23),(1,1)):
            hull.append(pt(length*t,r*width*side,height*(h+1.45*t*t)))
        if j:
            b=j*5
            for i in range(4):fs.append((b+i-5,b+i,b+i+1,b+i-4))
    fs += [tuple(range(5)),tuple(range(29,24,-1))]
    mesh(name+' | shaped shell',hull,fs,c,m)
    for side in (0,4):tube(name+' | gunwale',hull[side::5],width*.035,'gold',c)
    for i in range(seats):
        u=length*(i-(seats-1)/2)*.62/seats
        box(name+' | seat',pt(u,0,height*.83),(length*.36/seats,width*.78,.14),'lightwood',c,rot=yaw)
        box(name+' | seat back',pt(u-.13*length/seats,0,height*1.13),(.12,width*.73,height*.64),'wood',c,rot=yaw)
    return pt

def _flume():
    c=_a('cloud-flume','云峡飞舟','ride',184,-171,'双坡水道、桥架斜撑、链式提升段与六艘原木舟，穿过峡谷落入浅滩。')
    rng=Random(41)
    nodes=[(185,-171,1.18),(155,-171,1.18),(133,-166,1.2),(126,-151,3.2),(126,-111,24.5),
           (130,-94,28),(145,-84,28),(163,-85,27.6),(174,-88,25.1),(201,-89,3.5),(216,-89,1.65),
           (242,-97,1.44),(247,-115,1.35),(235,-126,4.8),(214,-117,12.9),(196,-116,13.5),
           (177,-129,3.1),(170,-144,1.3),(189,-150,1.2),(222,-144,1.18),(242,-153,1.2),(226,-170,1.18)]
    pts=[(x,y,max(1.15,z)) for x,y,z in _wave(nodes,10)]
    c['channel_length_m']=round(sum((Vector(p)-Vector(pts[i-1])).length for i,p in enumerate(pts)),2)
    _sweep(c,'Flume | basalt bed',pts,[(-2.25,-.74),(2.25,-.74),(2.25,-.2),(-2.25,-.2)],'deep_jade',seal=True)
    _sweep(c,'Flume | continuous current',pts,[(-2,0),(2,0)],'water')
    for sign in (-1,1):
        _sweep(c,'Flume | retaining cheek',pts,[(sign*u,v) for u,v in ((1.95,-.28),(2.25,-.35),(2.48,.84),(2.12,.89))],'ivory',seal=True)
        _sweep(c,'Flume | brass coping',pts,[(2.09*sign,.90),(2.49*sign,.90)],'brass')
        _sweep(c,'Flume | foam tracery',pts,[(1.78*sign,.028),(1.88*sign,.028)],'mint')
    for i in range(0,len(pts),4):
        x,y,z=pts[i];vx,vy,_=pts[(i+1)%len(pts)];a=atan2(vy-y,vx-x)
        def pt(u,v,h):return (x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),h)
        h=z-.72
        box('Flume trestle | cap',pt(0,0,h-.17),(.6,5.5,.41),'copper',c,rot=a)
        for s in (-1,1):
            foot=pt(0,2.2*s,0)
            cyl('Flume trestle | footing',(foot[0],foot[1],.16),.66,.32,'stone',c,10)
            beam('Flume trestle | vertical',foot,pt(0,2.2*s,h),.24,'jade',c,10)
            if h>2:
                beam('Flume trestle | X brace',pt(0,2.2*s,.3),pt(0,-2.2*s,h-.18),.145,'mint',c,8)
                if pts[i-4][2]>3:beam('Flume trestle | connector',pt(0,2.18*s,h-.6),(*pts[i-4][:2],.55),.126,'deep_jade',c,8)
    for i in list(range(27,48))+list(range(128,145)):
        x,y,z=pts[i];xx,yy,_=pts[i+1]
        box('Lift | bronze dog',(x,y,z+.034),(.24,2.9,.085),'copper',c,rot=atan2(yy-y,xx-x))
    for i in (3,23,65,110,153,188):
        x,y,z=pts[i];u,v,_=pts[(i+1)%len(pts)]
        _boat(c,(x,y,z+.017),atan2(v-y,u-x),6.6,2.15,'wood','Flume log',4)
    for x,y,s in [(151,-114,13),(145,-139,12),(183,-101,7),(210,-102,7),(204,-131,8),(229,-113,6),(221,-161,6),(151,-96,6)]:
        _rocks(c,x,y,.15,s,rng,6)
    for x,y in [(146,-114),(158,-114),(150,-133),(154,-150),(192,-102),(221,-103),(236,-136),(208,-130),(170,-98),(195,-161)]:
        tree('Canyon juniper',x,y,.15,rng.uniform(6,11),c,rng.randrange(3))
    for i in range(26):
        x=rng.uniform(202,216);s=rng.uniform(.24,.69)
        ico('Landing | whitewater',(x,-89+rng.uniform(-1.62,1.62),1.95+(216-x)*.13),(s,s*.61,s*.56),'white',c,1)
    for s in (-1,1):
        for i in range(5):
            _jet(c,(207+i,-89+1.8*s,2.34),(214+i,-89+3.1*s,1.6),1.2+.23*i,.12)
    # Covered loading berth and public entry from the south.
    for y in (-176.38,-165.6):box('Flume dock | plank deck',(168,y,.67),(30,5.6,1.34),'lightwood',c,bevel=.1)
    for x in range(154,183,7):
        for y in (-178,-164):
            cyl('Flume dock | timber post',(x,y,3.8),.23,5.2,'wood',c,10)
            beam('Flume dock | knee',(x,y,4.9),(x+1.35,y,6.34),.14,'brass',c)
        beam('Flume dock | lintel',(x,-178,6.36),(x,-164,6.36),.19,'darkwood',c)
    _tier(c,'Flume dock | jade roof',(168,-171,6.36),[(19,11,0),(18,10,.4),(11.5,5,2.4),(10,3.8,3.65)],'jade',64,.32)
    _tier(c,'Flume dock | ridge vent',(168,-171,10),[(10,3.8,0),(10,3.8,.69),(6,.4,1.9)],'copper')
    for i in range(8):box('Flume dock | stair',(168,-179.38-.49*i,.75-.081*i),(8,.52,1.18-.15*i),'ivory',c)
    _stonepath(c,[(168,-183),(168,-205)],12)
    for x in (158,178):_flag(c,x,-182,.13,7,1.24,'coral')
    for x in (161.5,174.5):fence('Flume | queue rail',[(x,-182),(x,-195)],c,1.1,3,'brass')

def _rapids():
    c=_a('reef-rapids','环礁漂流','ride',397,-126,'弯曲环礁水道、六座圆筏、潮池、跌水和三道喷泉水门。')
    rng=Random(141)
    pts=[(397+((30+3.6*sin(3*a)+2*cos(6*a))*cos(a)), -126+(41+4*cos(4*a))*sin(a),.85+.19*sin(3*a)) for a in [i*TAU/144 for i in range(144)]]
    _sweep(c,'Rapids | foundation',pts,[(-5.4,-.85),(5.4,-.85),(5.4,-.15),(-5.4,-.15)],'stone',seal=True)
    _sweep(c,'Rapids | water',pts,[(-4.9,0),(4.9,0)],'water_deep')
    for sign in (-1,1):
        _sweep(c,'Rapids | scalloped bank',pts,[(sign*u,v) for u,v in ((4.68,-.23),(5.7,-.33),(5.64,.69),(5.13,.65))],'sandstone',seal=True)
        _sweep(c,'Rapids | breaker',pts,[(4.36*sign,.02),(4.59*sign,.02)],'mint')
    for i in (5,29,53,77,98,126):
        x,y,z=pts[i]
        cyl('Raft | tub',(x,y,z+.21),2.58,.43,'terra',c,24)
        ring('Raft | bumper',(x,y,z+.54),2.35,.42,'ink',c,n=24)
        ring('Raft | handrail',(x,y,z+1.1),.90,.088,'cream',c,n=20)
        cyl('Raft | central hub',(x,y,z+.7),.43,.74,'copper',c,10)
        for j in range(8):
            a=pi*j/4
            box('Raft | backrest',(x+1.87*cos(a),y+1.87*sin(a),z+1.15),(.35,1.12,1.04),'peach',c,.07,a)
            box('Raft | seat',(x+1.54*cos(a),y+1.54*sin(a),z+.74),(.84,.94,.18),'cream',c,.05,a)
    for i in (0,45,72):
        for j in range(3):
            k=i+j*2;x,y,z=pts[k];a=k*TAU/144
            _jet(c,(x-4.94*cos(a),y-4.94*sin(a),z+.61),(x+4.73*cos(a),y+4.73*sin(a),z+.38),5.3+.65*j,.18)
    for i in range(37):
        a=TAU*i/37;r=rng.uniform(.72,1.)
        x=397+18.2*r*cos(a);y=-126+29.5*r*sin(a)
        _rocks(c,x,y,.03,rng.uniform(2.4,5),rng,3)
        if i%2==0:_palm(c,x,y,.03,rng.uniform(6,12),a)
    for x,y,s in ((395,-118,11),(390,-130,12),(404,-126,9),(398,-139,6)):_rocks(c,x,y,.1,s,rng,6)
    for j in range(7):
        x=396+.46*j
        tube('Rapids | falling veil',_wave([(x,-125,10.2),(x,-130,9.8),(x,-133,5.),(x,-137,1.1)],8,False),.31,'water',c)
    box('Rapids | loading float',(397,-180.4,.62),(23,8.9,1.24),'wood',c,.09)
    for i in range(7):box('Rapids | steps',(397,-185-.45*i,.67-i*.079),(10,.48,1.15-i*.15),'limestone',c)
    _stonepath(c,[(397,-187),(397,-205)],11)
    for x in (389,405):
        _parasol(c,x,-181,1.24,3.7,'coral')
        _flag(c,x,-189,.16,6,1.1,'jade')

def _slides():
    c=_a('spiral-slides','双潮螺湾','ride',323,-127,'双彩虹螺旋滑道；24 米高遮阳候滑台、折返楼梯、玻璃纤维导槽及双出口缓冲水池。')
    x,y=324,-124
    for r,m in ((16,'coral'),(22,'teal')):
        pts=[]
        for i in range(181):
            a=pi/2-4.5*pi*i/180
            pts.append((x+r*cos(a),y+r*sin(a),24-19.8*i/180))
        pts+=_wave([(x+r,y,4.2),(x+r,-139,3.2),(x+r,-152,1.55),(x+r,-162,1.)],6,False)[1:]
        prof=[(1.46*sin(a),1.46*(1-cos(a))) for a in [pi*(i/12-.5) for i in range(13)]]
        _sweep(c,'Waterslide | open chute',pts,prof+[(a*1.11,b-.14) for a,b in reversed(prof)],m,False,True)
        _sweep(c,'Waterslide | wet lane',pts,[(-.66,.163),(0,.052),(.66,.163)],'glass',False)
        for s in (-1,1):_sweep(c,'Waterslide | safety trim',pts,[(1.43*s,1.48),(1.65*s,1.48)],'cream',False)
        for i in range(0,181,10):
            xx,yy,z=pts[i];a=pi/2-4.5*pi*i/180
            if i<80:
                cyl('Waterslide | splayed base',(xx,yy,.34),.87,.67,'limestone',c,10)
                cyl('Waterslide | spine',(xx,yy,(z-.12)/2),.35,z-.12,'ivory',c,10)
            for s in (-1,1):beam('Waterslide | twin saddle',(xx,yy,z-1.64),(xx+s*1.36*cos(a),yy+s*1.36*sin(a),z+.51),.18,'copper',c,9)
        for i in (186,192):
            xx,yy,z=pts[i];cyl('Waterslide | runout brace',(xx,yy,z*.50),.32,z,'jade',c,10)
    # Launch platform and switchbacks. Each flight is independently editable.
    for xx in (310,321,330):
        for yy in (-101,-80):
            cyl('Launch | post',(xx,yy,12),.4,24,'deep_jade',c,12)
    for i in range(8):
        z=3*i;sign=1 if i%2==0 else -1
        xx=314.4 if sign==1 else 318.2
        yy=-94 if sign==1 else -85
        box('Launch | landing',(316.3,yy,z+.03),(8,3.35,.26),'ivory',c)
        for j in range(16):
            box('Launch | stair',(xx,yy+sign*(1.68+.354*j),z+.23+.1875*j),(3.72,.38,.23),'lightwood',c)
        for s in (-1,1):
            beam('Launch | handrail',(xx+s*1.79,yy+sign*1.51,z+1.15),(xx+s*1.79,yy+sign*7.29,z+4.12),.083,'brass',c,8)
            beam('Launch | stair stringer',(xx+s*1.79,yy+sign*1.51,z+.03),(xx+s*1.79,yy+sign*7.29,z+3.),.14,'jade',c,8)
            for j in (0,1):cyl('Launch | rail post',(xx+s*1.79,yy+sign*(1.51+5.78*j),z+.6+3*j),.064,1.12,'jade',c,8)
        beam('Launch | truss',(310,yy-7*sign,z),(310,yy+5*sign,z+3),.16,'copper',c,8)
    box('Launch | high deck',(320,-100,23.82),(21,16,.35),'wood',c)
    for xx in (311,329):
        for yy in (-105,-94):cyl('Launch | shaded column',(xx,yy,26.3),.21,4.64,'cream',c,8)
    _tier(c,'Launch | scalloped parasol',(320,-99,28.25),[(15,12,0),(14.8,11.8,.38),(8,6,2.4),(2,1.5,4.2)],'jade',64,.32)
    _flag(c,320,-99,32.44,5,1.2,'peach')
    for chain in [[(330,-98,24),(330,-92,24),(321,-92,24)],[(311,-92,24),(309.5,-92,24),(309.5,-108,24),(322,-108,24)]]:
        fence('Launch | platform rail',chain,c,1.2,3,'brass')
    _tier(c,'Splashdown | rim',(334,-166,.04),[(21,14,0),(20.8,13.8,.72)],'cream')
    _tier(c,'Splashdown | pool',(334,-166,.75),[(20,13,0),(20,13,.07)],'water')
    for xx in (340,346):
        for i in range(3):_jet(c,(xx+i*.4,-162,1.04),(xx+i*.35,-166,.84),.54+i*.34,.12)
    _stonepath(c,[(316,-95),(295,-95),(295,-177),(311,-189),(323,-205)],7)
    for xx,yy in ((309,-154),(307,-170),(325,-183),(343,-185)):
        _parasol(c,xx,yy,.04,3.8,'coral')
        for s in (-1,1):
            box('Pool | lounger',(xx+s*1.35,yy,.47),(1.25,3,.42),'lightwood',c,.08)
            box('Pool | recliner',(xx+s*1.35,yy+1.44,.96),(1.25,1.4,.18),'linen',c,.05,(.76,0,0))
    for k in range(8):
        a=k*TAU/8;_palm(c,324+9*cos(a),-124+9*sin(a),0,8+4*sin(3*a)**2,a)

def _plaza():
    c=_a('shell-fountain','潮生戏水庭','ride',275,-205,'六瓣贝壳水剧场，内外两组弧形水门环绕层叠珠泉。')
    x,y=275,-205
    for r,z,m in ((26,.17,'sandstone'),(25.3,.20,'ivory'),(20.5,.22,'lightwood'),(19.9,.24,'pave'),(15.5,.29,'cream'),(15,.31,'water')):
        cyl('Tide court | radial inlay',(x,y,z/2),r,z,m,c,72)
    for j in range(6):
        a=j*pi/3+.2
        b=[(x+(12+2.3*cos(6*t))*cos(t),y+(12+2.3*cos(6*t))*sin(t),.36) for t in [a-.55+i*pi/42 for i in range(15)]]
        tube('Tide court | shell line',b,.1,'mint',c)
        for da in (-.09,.09):
            t=a+da;p=(x+12.6*cos(t),y+12.6*sin(t),.42)
            _jet(c,p,(x+4.9*cos(t+.31),y+4.9*sin(t+.31),.43),4.3+.63*cos(3*a),.134)
            cyl('Jet | floater',p,.43,.27,'brass',c,12)
        _jet(c,(x+2.1*cos(a),y+2.1*sin(a),6.15),(x+8.1*cos(a),y+8.1*sin(a),.41),1.07,.17)
    for h,r in ((.31,4.0),(3.,2.94),(5.05,2.35)):
        _tier(c,'Tide court | shell bowl',(x,y,h),[(.4*r,.4*r,0),(.6*r,.6*r,.36),(r,r,1.05),(r,r,1.24)],'ivory',48,.15,6)
        cyl('Tide court | riser',(x,y,h+1.39),r*.25,2.72,'copper',c,16)
        ring('Tide court | bronze lip',(x,y,h+1.15),r,.091,'brass',c,n=36)
    ico('Tide court | pearl',(x,y,8.51),1.48,'light',c,3)
    for i in range(12):
        a=TAU*i/12+pi/12
        xx=x+22.6*cos(a);yy=y+22.6*sin(a)
        if min(abs(xx-x),abs(yy-y))<6:continue
        if i%2:lamp('Court | lamp',xx,yy,.20,c,4.7)
        else:bench('Court | seat',xx,yy,.20,c,a-pi/2)

def _galleon():
    x,y=335,-267
    c=_a('galleon','长风摆渡','ride',x,y,'铜木大摆船，两对三角塔架、黄铜摆轴与十五排座舱，带独立登船平台。')
    # Main vessel is posed 17 degrees up, pivot is 30m above its keel.
    plaza('Galleon | arrival deck',x,y,76,49,c,'pave')
    _tier(c,'Galleon | dry dock',(x,y,.13),[(34,13,0),(34,13,.48)],'stone')
    _tier(c,'Galleon | lagoon',(x,y,.61),[(33.2,12.3,0),(33.2,12.3,.11)],'water_deep')
    for s in (-1,1):
        yy=y+10*s
        for k in (-1,1):
            xx=x+24*k
            cyl('Galleon | footing',(xx,yy,.8),2.18,1.5,'ivory',c,12)
            beam('Galleon | A-frame',(xx,yy,1),(x,yy,34),.98,'jade',c,12)
            beam('Galleon | parallel rib',(xx,yy+1.55*s,1),(x,yy+1.55*s,34),.47,'copper',c,10)
            for j in range(1,10):
                t=j/10
                beam('Galleon | web',(xx-24*k*t,yy,1+33*t),(xx-24*k*(t+.06),yy+1.55*s,1+33*(t+.06)),.18,'brass',c,8)
        beam('Galleon | tie',(x-12,yy,17.5),(x+12,yy,17.5),.38,'brass',c,10)
        for r,m,d in ((3.17,'navy',1.66),(2.53,'gold',2.13),(1.36,'terra',2.39)):
            cyl('Galleon | axle hub',(x,yy+s*.92,34),r,d,m,c,32,rotation=(pi/2,0,0))
        _flag(c,x,yy,36.72,5,1.45,'coral')
    beam('Galleon | pendulum shaft',(x,y-11.8,34),(x,y+11.8,34),1.08,'brass',c,24)
    a=.29
    def p(u,v,w):return (x+u*cos(a)+(30-w)*sin(a),y+v,34+u*sin(a)+(w-30)*cos(a))
    def w(u):return 1.65+7*(abs(u)/20)**3
    # Keel and flare generated by transverse frames instead of cuboid hulls.
    vs=[];fs=[]
    for i in range(41):
        u=i-20;f=1-.89*(u/20)**4;h=w(u)
        for s,d in ((-1,0),(-.75,-1.15),(0,-2.55),(.75,-1.15),(1,0)):
            vs.append(p(u,s*5.36*f,h+d))
        if i:
            b=i*5
            for j in range(4):fs.append((b-5+j,b+j,b+j+1,b+j-4))
            fs.append((b-5,b-1,b+4,b))
    mesh('Galleon | flared planked hull',vs,fs,c,'wood')
    for s in (-1,1):
        for j,d in enumerate((0,.84,1.47)):
            tube('Galleon | rail', [p(u,s*5.36*(1-.89*(u/20)**4),w(u)+d) for u in range(-20,21)],.16,'brass' if j!=1 else 'cream',c)
        for u in range(-19,20,2):
            v=s*5.36*(1-.89*(u/20)**4)
            beam('Galleon | baluster',p(u,v,w(u)),p(u,v,w(u)+1.48),.106,'jade',c,8)
            ico('Galleon | rivet',p(u,v,w(u)+.82),.21,'light',c,1)
        for k in (-1,1):
            start=(x,y+s*5.1,34);end=p(k*11,s*5.1,w(11))
            beam('Galleon | stay',start,end,.44,'terra',c,12)
            beam('Galleon | shroud',start,p(k*17,s*3.11,w(17)),.13,'darkwood',c,9)
        for k in (-1,1):ico('Galleon | figurehead',p(20*k,.49*s,w(20)+.86),(.66,.54,1.24),'gold',c,2)
    for i in range(15):
        u=(i-7)*1.83;h=w(u)+.29;sign=1 if u<0 else -1
        box('Galleon | upholstered bench',p(u,0,h),(1.18,8.14,.53),'coral',c,.07,(0,-a,0))
        box('Galleon | backrest',p(u-.53*sign,0,h+.49),(.23,8.14,1.05),'navy',c,.06,(0,-a,0))
        beam('Galleon | lap bar',p(u+.57*sign,-4.1,h+.75),p(u+.57*sign,4.1,h+.75),.105,'gold',c)
    box('Galleon | boarding pier',(x,y+16.3,1.25),(41,6.8,2.5),'lightwood',c,.1)
    for i in range(14):box('Galleon | pier steps',(x,y+19.91+i*.48,1.19-i*.083),(11,.5,2.31-i*.165),'limestone',c)
    _stonepath(c,[(x,-240),(x,-205)],10)
    for xx in (323,347):
        _parasol(c,xx,y+16,2.5,4.,'teal')
        fence('Galleon | queue',[(xx-3,-239),(xx-3,-224),(xx+3,-224),(xx+3,-238)],c,1.16,4,'jade')
    fence('Galleon | enclosure',[(x-8,-243),(297,-243),(297,-291),(373,-291),(373,-243),(343,-243)],c,1.2,5,'deep_jade')

def _dining(c,x,y,z,chairs=4):
    cyl('Bistro | base',(x,y,z+.05),.39,.1,'brass',c,16)
    cyl('Bistro | pedestal',(x,y,z+.4),.089,.72,'deep_jade',c,10)
    cyl('Bistro | marble table',(x,y,z+.78),.93,.10,'ivory',c,24)
    ring('Bistro | rim',(x,y,z+.786),.92,.029,'brass',c,n=24)
    cyl('Bistro | vase',(x,y,z+.98),.119,.31,'jade',c,10,.075)
    for i in range(3):
        a=i*TAU/3
        p=(x+.14*cos(a),y+.14*sin(a),z+1.30+.09*i)
        beam('Bistro | stem',(x,y,z+1.08),p,.013,'grass_dark',c,6)
        ico('Bistro | flower',p,(.09,.07,.092),'peach' if i==2 else 'rose',c,1)
    for i in range(chairs):
        a=i*TAU/chairs+pi/4
        def p(r,v,h):return (x+r*cos(a)-v*sin(a),y+r*sin(a)+v*cos(a),z+h)
        cyl('Bistro | porcelain plate',p(.63,0,.854),.188,.043,'white',c,16)
        cyl('Bistro | water glass',p(.53,.27,.941),.073,.212,'glass',c,10,.096)
        box('Bistro | napkin',p(.68,-.25,.855),(.27,.108,.04),'coral',c,rot=a)
        for s in (-1,1):
            beam('Chair | forward leg',p(1.09,.25*s,0),p(1.16,.23*s,.46),.035,'wood',c,7)
            beam('Chair | back leg',p(1.63,.25*s,0),p(1.57,.23*s,1.02),.039,'wood',c,7)
        box('Chair | upholstered seat',p(1.33,0,.495),(.58,.61,.127),'terra',c,.05,a)
        box('Chair | cane back',p(1.58,0,.92),(.081,.58,.37),'lightwood',c,.025,a)

def _restaurant():
    x,y=157,-245;z=1.04
    c=_a('glass-bistro','听澜玻璃餐厅','building',x,y,'面向灯塔的环形玻璃餐亭，北侧宽入口、吧台、餐具和临水露台。移动 ROOF_Tide 主屋面可整组揭顶。')
    c['entrance_xy']='157,-234';c['camera_eye']='157,-237.8,2.73';c['camera_target']='167,-252,2.68'
    c['camera_xyz']=(157.,-237.8,2.73);c['look_at']=(161.,-252.,2.68)
    c['entry_x']=157.;c['entry_y']=-233.68;c['entry_z']=1.04;c['entry_width']=3.2;c['entry_dir']='S'
    c['removable_roof']='ROOF_Tide | tide-bistro roof'
    glass=mat('brine-glazing','#7AB6C4',.09,.18)
    glass.diffuse_color=(*rgb('#7AB6C4'),.21)
    glass.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value=.21
    if hasattr(glass,'surface_render_method'):glass.surface_render_method='DITHERED'
    _tier(c,'Bistro | overwater terrace',(x,y,0),[(23,16.6,.12),(23,16.6,.84),(22.93,16.53,.99)],'wood')
    _tier(c,'Bistro | parquet',(x,y,.99),[(16.4,11.8,0),(16.4,11.8,.05)],'lightwood')
    for i in range(-11,12):
        w=16.32*sqrt(1-(i/11.71)**2)
        box('Bistro | plank seam',(x,y+i,1.042),(2*w,.027,.006),'wood',c)
    for i in range(28):
        a=(i-.5)*TAU/28;b=a+TAU/28
        def pt(t,h):return (x+16*cos(t),y+11.4*sin(t),z+h)
        xx,yy,_=pt(a,0);xx1,yy1,_=pt(b,0)
        theta=atan2(yy1-yy,xx1-xx);d=hypot(yy1-yy,xx1-xx)
        cyl('Bistro | gallery post',(xx,yy,z+3.14),.164,6.28,'jade',c,12)
        cyl('Bistro | brass foot',(xx,yy,z+.28),.224,.56,'brass',c,12)
        cyl('Bistro | capital',(xx,yy,z+6.06),.26,.49,'copper',c,12,.44)
        if i in (7,21,0,14):continue  # Four unobstructed terrace openings
        def pane(h,w,depth,height,m,name):
            return box(name,((xx+xx1)/2,(yy+yy1)/2,z+h),(w,depth,height),m,c,rot=theta)
        pane(.31,d-.14,.29,.62,'cream','Bistro | stone sill')
        pane(.655,d,.34,.071,'brass','Bistro | polished cap')
        pane(3.45,d-.15,.05,5.54,glass,'Bistro | glazed bay')
        for h in (5.15,5.43):pane(h,d,.117,.089,'deep_jade','Bistro | transom')
    # Dining ring. The central passage aligns with the entrance and balcony.
    for dx,dy in [(-5,-6),(5,-6),(-5,6),(5,6),(10.4,2.8),(10.4,-2.8)]:_dining(c,x+dx,y+dy,z)
    for dx in (-19,19):
        _dining(c,x+dx,y,.99,2)
        _parasol(c,x+dx,y+2.8,.99,2.85,'peach')
    for i in range(28):
        a=i*TAU/28;b=a+TAU/28
        def p(t,h):return (x+22.7*cos(t),y+16.36*sin(t),h)
        if i not in (6,7,13,14):
            for h in (1.52,2.09):beam('Terrace | rail',p(a,h),p(b,h),.063,'brass',c,8)
        cyl('Terrace | post',p(a,1.55),.081,1.16,'deep_jade',c,8)
        if i%2==0:cyl('Terrace | pier',p(a,.42),.48,.84,'stone',c,10)
    # Back bar has individually cut shelves, bottles and a serving gap.
    box('Bistro | curved-bar carcass',(x-8.9,y,z+.56),(1.54,8.8,1.12),'jade',c,.08)
    box('Bistro | bar top',(x-8.9,y,z+1.19),(1.81,9.15,.17),'ivory',c,.06)
    for i in range(25):box('Bistro | counter flute',(x-8.115,y-4.15+i*.346,z+.57),(.081,.067,1.02),'brass',c)
    for i in range(5):
        yy=y-3.4+i*1.7
        cyl('Bistro | stool base',(x-7.15,yy,z+.39),.075,.76,'brass',c,10)
        cyl('Bistro | stool foot',(x-7.15,yy,z+.046),.30,.09,'ink',c,12)
        cyl('Bistro | stool cushion',(x-7.15,yy,z+.81),.36,.17,'coral',c,16)
    for j in range(4):
        zz=z+.89+.68*j
        box('Bistro | bottle shelf',(x-12.1,y,zz),(.76,8.1,.12),'wood',c)
        for i in range(11):
            xx=x-12.01;yy=y-3.66+i*.71;h=.24+.034*((i+j)%4)
            m=['jade','coral','glass','gold'][(i+j)%4]
            cyl('Bistro | bottle',(xx,yy,zz+.06+h/2),.105,h,m,c,10)
            cyl('Bistro | bottle neck',(xx,yy,zz+.135+h),.054,.16,m,c,8)
    for yy in (-3.92,0,3.92):box('Bistro | étagère post',(x-12.26,y+yy,z+1.68),(.22,.2,3.37),'darkwood',c)
    # Gilded circular chandelier and six blown glass pendants.
    for i in range(8):
        a=TAU*i/8;xx=x+3.15*cos(a);yy=y+3.15*sin(a)
        beam('Bistro | chandelier chain',(xx,yy,z+3.7),(x,y,z+6.35),.032,'brass',c,8)
        cyl('Bistro | candle',(xx,yy,z+3.63),.12,.36,'brass',c,10)
        ico('Bistro | opal globe',(xx,yy,z+3.34),(.22,.22,.28),'light',c,2)
    ring('Bistro | chandelier hoop',(x,y,z+3.72),3.15,.083,'brass',c)
    for i in range(12):
        a=TAU*i/12;xx=x+12.6*cos(a);yy=y+8.7*sin(a)
        cyl('Bistro | pendant wire',(xx,yy,z+5.02),.023,2.58,'darkwood',c,8)
        cone('Bistro | pendant shade',(xx,yy,z+3.93),.43,.16,.38,'copper',c,16)
        ico('Bistro | pendant globe',(xx,yy,z+3.67),(.28,.28,.29),'light',c)
    roof=_tier(c,'ROOF_Tide | tide-bistro roof',(x,y,z+6.29),[(19.1,14.5,0),(19.,14.4,.46),(15,11.5,1.09),(9,6,3.67),(6.7,4.7,5.4)],'jade',84,.18,7)
    roof['removable_group']='tide-bistro roof'
    def cap(o):
        o.parent=roof;o['removable_group']='tide-bistro roof'
    cap(_tier(c,'ROOF_Tide | clerestory',(x,y,z+11.58),[(6.7,4.7,0),(6.7,4.7,1.25)],'glass'))
    cap(_tier(c,'ROOF_Tide | roof lantern',(x,y,z+12.78),[(8.15,5.26,0),(8,5.18,.42),(3.51,2.33,2.1),(.53,.49,3.56)],'copper'))
    cap(ico('ROOF_Tide | pearl finial',(x,y,z+16.39),.78,'gold',c,2))
    for i in range(28):
        a=TAU*i/28
        cap(tube('ROOF_Tide | standing seam',[(x+rx*cos(a),y+ry*sin(a),z+6.29+h+.18*cos(7*a)*rx/19.1+.045) for rx,ry,h in [(19,14.4,.46),(15,11.5,1.09),(9,6,3.67),(6.7,4.7,5.4)]],.069,'brass',c))
        cap(beam('ROOF_Tide | ceiling rib',(x,y,z+6.23),(x+16*cos(a),y+11.4*sin(a),z+6.23),.135,'wood',c))
        if i%2==0:cap(cyl('ROOF_Tide | lantern mullion',(x+6.7*cos(a),y+4.7*sin(a),z+12.18),.12,1.32,'gold',c,8))
    for i in range(6):
        box('Bistro | entry step',(x,-228.4+i*.56,.49-.078*i),(8.9,.57,.98-.15*i),'cream',c)
    _stonepath(c,[(x,-225),(x,-205)],10)
    box('Bistro | western gangway',(126.9,y,.49),(15.6,7,.98),'lightwood',c)
    for i in range(6):box('Bistro | west step',(119.-i*.55,y,.49-.078*i),(.56,7,.98-.15*i),'cream',c)
    _stonepath(c,[(110,y),(116.4,y)],7)

def _lighthouse():
    c=_a('moon-beacon','月汐灯塔','building',225,-300,'珊瑚色条纹灯塔、三圈露台、透镜灯室与顶部风向标，经拱桥登岛。')
    x,y=225,-300
    for r,h,d,m in ((20.2,.37,.72,'sandstone'),(18.9,.89,.38,'cream'),(11.3,1.39,.66,'stone'),(10.5,1.91,.43,'ivory'),(9.9,2.41,.61,'brass')):
        cyl('Beacon | island terrace',(x,y,h),r,d,m,c,48)
    for i in range(8):
        z=2.7+i*5.5;r=9.2-i*.57
        cone('Beacon | taper',(x,y,z+2.75),r,r-.57,5.5,'cream' if i%3 else 'terra',c,48)
        ring('Beacon | course',(x,y,z+.13),r,.14,'copper',c,n=48)
        for j in range(4):
            a=TAU*j/4+pi*(i%2)/4
            def pt(u,v,h):return (x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z+h)
            if i==0 and j==1:
                box('Beacon | entry surround',pt(r-.11,0,2.13),(.69,3.76,4.27),'ivory',c,rot=a)
                box('Beacon | gallery door',pt(r+.29,0,1.99),(.29,3.27,4.),'jade',c,rot=a)
                for s in (-1,1):
                    box('Beacon | door glazing',pt(r+.46,.75*s,2.72),(.08,1.24,1.88),'glass',c,rot=a)
                    ico('Beacon | handle',pt(r+.54,.22*s,1.79),.15,'gold',c,1)
                continue
            box('Beacon | porthole trim',pt(r-.28,0,2.92),(.48,1.49,2.6),'brass',c,rot=a)
            box('Beacon | porthole',pt(r+.02,0,2.92),(.17,1.12,2.22),'navy',c,rot=a)
            box('Beacon | mullion',pt(r+.13,0,2.92),(.08,1.17,.12),'cream',c,rot=a)
    for i in range(10):box('Beacon | entry steps',(x,y+9.73+i*.49,1.9-i*.083),(6,.52,1.65-i*.161),'ivory',c)
    for r,z in ((10.9,13.68),(8.66,35.69),(7.96,46.71)):
        cone('Beacon | corbel',(x,y,z-.81),r-2.7,r,1.54,'copper',c,36)
        cyl('Beacon | gallery',(x,y,z+.17),r,.44,'cream',c,48)
        for h in (1.02,1.92):ring('Beacon | guardrail',(x,y,z+h),r-.15,.096,'brass',c,n=48)
        for xx,yy,zz in _loop(x,y,r-.15,z+1.17,24):cyl('Beacon | baluster',(xx,yy,zz),.079,1.56,'deep_jade',c,8)
    cyl('Beacon | lens plinth',(x,y,47.7),4.37,1.42,'jade',c,32)
    for j in range(11):
        h=48.52+.48*j
        cone('Beacon | Fresnel rings',(x,y,h),3.12-.034*(j-5)**2,2.74-.036*(j-5)**2,.44,'light',c,36)
    for xx,yy,zz in _loop(x,y,4.03,51,12):cyl('Beacon | lantern cage',(xx,yy,zz),.16,5.59,'navy',c,8)
    _tier(c,'Beacon | domed cap',(x,y,53.62),[(5.52,5.52,0),(5.49,5.49,.55),(4.7,4.7,1),(4,4,2.37),(2.17,2.17,3.76),(.51,.51,4.82)],'jade')
    _flag(c,x,y,58.1,5.7,1.66,'coral')
    for i in (0,3,4,5,6,7,8,9,10,11):
        a=i*TAU/12
        if i==3:continue
        xx=x+16*cos(a);yy=y+16*sin(a)
        if i%2:lamp('Beacon | lamp',xx,yy,1.08,c,3.85)
        else:bench('Beacon | viewing bench',xx,yy,1.08,c,a+pi/2)

def _bridge():
    c=_a('pearl-bridge','拾珠拱桥','scenery',225,-252,'跨越潮湖的拱形步桥，木面、双侧吊杆、石桥墩和铜质栏杆。')
    x=225;start=-222;length=61
    def p(t,u=0,h=0):return (x+u,start-length*t,.63+.45*t+3.2*sin(pi*t)**2+h)
    pts=[p(i/60) for i in range(61)]
    _sweep(c,'Moon bridge | deck',pts,[(-4,0),(-4,-.5),(4,-.5),(4,0)],'wood',False,True)
    for j in range(61):
        t=j/60
        box('Moon bridge | planks',p(t,0,.046),(7.82,.97,.09),'lightwood' if j%5 else 'wood',c,rot=(-.163*sin(2*pi*t),0,0))
    for s in (-1,1):
        for h in (.54,1.39):tube('Moon bridge | railing',[p(t/60,3.79*s,h) for t in range(61)],.094,'brass',c)
        tube('Moon bridge | arch',[p(t/60,4.11*s,.28+3.98*sin(pi*t/60)**2) for t in range(61)],.286,'jade',c)
        for j in range(21):
            t=j/20
            beam('Moon bridge | post',p(t,s*3.78,0),p(t,s*3.78,1.4),.103,'jade',c,8)
            beam('Moon bridge | tie',p(t,s*4.11,-.14),p(t,s*4.11,.4+3.98*sin(pi*t)**2),.115,'copper',c,8)
            if j in (3,7,13,17):ico('Moon bridge | pearl',p(t,s*4.11,.43+3.98*sin(pi*t)**2),.43,'light',c)
            if j%5==0:
                xx,yy,zz=p(t,s*3.3);cyl('Moon bridge | pier',(xx,yy,zz/2),.61,zz,'stone',c,12)
    for i in range(4):box('Moon bridge | approach',(225,-221+i*.5,.32-.056*i),(8,.56,.64-.11*i),'ivory',c)
    _stonepath(c,[(225,-220),(225,-205)],9)

def _sail(c,pt,size,m):
    beam('Sail | mast',pt(0,0,.32*size),pt(0,0,1.14*size),.014*size,'wood',c,9)
    beam('Sail | boom',pt(0,0,.39*size),pt(-.46*size,0,.39*size),.009*size,'brass',c,8)
    for s in (-1,1):
        vs=[];fs=[]
        for i in range(7):
            t=i/6
            for j in range(6):
                u=j/5
                vs.append(pt(size*s*(.021+.42*(1-t)*u),size*.096*sin(u*pi)*(1-t),size*(.41+.70*t*(1 if s<0 else .75)+.054*u*(1-t))))
                if i and j:
                    k=i*6+j;fs.append((k-7,k-6,k,k-1))
        mesh('Sail | wind-filled canvas',vs,fs,c,m if s<0 else 'cream')
        beam('Sail | stay',pt(0,0,1.12*size),pt(s*.43*size,0,.24*size),.005*size,'lightwood',c,6)
    mesh('Sail | pennant',[pt(0,0,1.14*size),pt(-.26*size,.034*size,1.08*size),pt(0,0,1.036*size)],[(0,1,2)],c,'red')

def _docks():
    c=_a('regatta','珊瑚帆艇坞','ride',166,-296,'七艘带桅杆和鼓帆的小艇、两道浮桥、系泊桩及西岸登船阶梯。')
    # T-shaped marina on the western shore.
    for x,y,w,d in ((146,-320,58,7),(138,-300,4.6,34),(171,-300,4.6,34)):
        box('Marina | floating jetty',(x,y,.61),(w,d,.51),'wood',c)
        for i in range(int(max(w,d)/.76)):
            t=(i+.5)*.76-max(w,d)/2
            box('Marina | board',(x+(t if w>d else 0),y+(t if d>w else 0),.889),(.73,d,.067) if w>d else (w,.73,.067),'lightwood',c)
        for s in (-1,1):
            for i in range(6):
                t=(i/5-.5)*(max(w,d)-.6)
                xx=x+(t if w>d else s*(w/2-.23));yy=y+(s*(d/2-.23) if w>d else t)
                cyl('Marina | piling',(xx,yy,.77),.253,1.55,'wood',c,10)
                cyl('Marina | piling cap',(xx,yy,1.52),.28,.18,'ivory',c,10)
    for i in range(5):box('Marina | quay step',(116.7-.56*i,-320,.437-.077*i),(.58,7,.87-.15*i),'limestone',c)
    _stonepath(c,[(110,-320),(114.9,-320)],7)
    for j,(x,y,a,l) in enumerate([(129,-292,pi/2,10),(129,-307,pi/2,9),(146,-303,1.58,12),(162,-293,1.57,10),(179,-303,1.46,11),(187,-277,.55,13),(204,-263,2.18,12)]):
        p=_boat(c,(x,y,.39),a,l,l*.32,('jade','terra','navy')[j%3],'Regatta',3)
        _sail(c,p,l,('peach','white','coral','mint')[j%4])
        for s in (-1,1):tube('Marina | ripples',[p(t*l,s*l*(.22-.4*t*t),.015) for t in (-.48,-.19,.12,.27,.5)],.049,'mint',c)
    for x in (121,154,173):_flag(c,x,-321,.93,6,1.14,'coral')

def _lagoon():
    c=_a('mirror-lagoon','映月潮湖','scenery',186,-278,'潮汐湖面、逐层石岸、芦草、浮莲与细碎涟漪，承托灯塔、玻璃餐亭和船坞。')
    rng=Random(281)
    nodes=[(117,-240,.36),(130,-227,.36),(157,-222,.36),(186,-227,.36),(228,-221,.36),(248,-232,.36),(253,-251,.36),(249,-274,.36),(255,-302,.36),(244,-325,.36),(221,-332,.36),(189,-326,.36),(159,-332,.36),(126,-328,.36),(116,-317,.36),(119,-296,.36),(114,-267,.36)]
    pts=_wave(nodes[::-1],6)
    mesh('Lagoon | continuous reflective pool',pts,[tuple(range(len(pts)))],c,'water')
    _sweep(c,'Lagoon | sculpted edge',pts,[(-1.47,-.37),(-1.63,.13),(-.44,.24),(.08,.04),(.17,-.27)],'sandstone',seal=True)
    _sweep(c,'Lagoon | shallows',pts,[(0,.012),(2.94,.012)],'teal')
    for i in range(1,len(pts),2):
        x,y,z=pts[i];nxt=pts[(i+1)%len(pts)];a=atan2(nxt[1]-y,nxt[0]-x)
        if min(abs(x-225),abs(x-157))<6 or min(abs(y+245),abs(y+320))<5:continue
        if i%4==1:_rocks(c,x,y-2.5 if x<130 and -329<y<-323 else y,.13,rng.uniform(1.4,3.9),rng,4)
        else:_palm(c,max(116,x+3*sin(a)),y-3*cos(a),0,rng.uniform(5,10),a)
    for x,y in [(194,-241),(207,-236),(195,-310),(132,-271),(241,-256),(158,-275),(201,-288)]:
        for i in range(9):
            r=rng.uniform(.43,1.18);t=i*2.4;xx=x+sqrt(i)*2*cos(t);yy=y+sqrt(i)*1.7*sin(t)
            cyl('Lagoon | lily pad',(xx,yy,.4),r,.07,'leaf',c,10)
            if i%4==0:
                for j in range(5):
                    u=j*TAU/5
                    o=ico('Lagoon | water lily',(xx+.28*cos(u),yy+.28*sin(u),.62),(.34,.19,.25),'flower',c,1);o.rotation_euler[2]=u
                ico('Lagoon | pistil',(xx,yy,.74),.19,'peach',c,1)
    for i in range(58):
        x=rng.uniform(126,243);y=rng.uniform(-318,-232);l=rng.uniform(.8,3)
        tube('Lagoon | glint',[(x+l*q,y+.16*cos(q*pi),.377) for q in (-1,-.45,.1,.48,1)],.038,'mint',c,res=0)

def _carousel():
    x,y=406,-258
    c=_a('wind-rose','风玫瑰回旋帆','ride',x,y,'十艘小帆艇绕铜制风玫瑰回旋，双层旋盘与十瓣张拉顶篷。')
    for r,h,d,m in [(26,.15,.30,'stone'),(24,.39,.24,'cream'),(22,.59,.2,'jade'),(21,.72,.18,'water'),(8,1.25,1.1,'lightwood')]:
        cyl('Wind rose | ring deck',(x,y,h),r,d,m,c,64)
    ring('Wind rose | bronze curb',(x,y,.85),21.4,.17,'brass',c)
    cyl('Wind rose | spar',(x,y,9.72),1.46,17.1,'jade',c,20,.87)
    for h,r in ((2.15,4.1),(3.25,3.2),(10.06,2.04),(15.62,2.27)):
        cyl('Wind rose | boss',(x,y,h),r,.63,'copper',c,20)
    for i in range(10):
        a=i*pi/5
        def p(u,v,h):return (x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),h)
        xx,yy,zz=p(15.56,0,.89)
        boat=_boat(c,(xx,yy,zz),a+pi/2,7.48,3.46,'red' if i%2 else 'navy','Wind rose cabin',3)
        _sail(c,boat,6.4,'peach' if i%2 else 'mint')
        beam('Wind rose | spoke',p(0,0,2.12),p(14,0,1.37),.25,'gold',c,10)
        beam('Wind rose | stay',p(0,0,10.2),p(12.9,0,1.48),.117,'brass',c,10)
        beam('Wind rose | rib',p(0,0,16.35),p(10,0,11.94),.163,'darkwood',c,9)
        verts=[]
        for j in range(6):
            b=a+pi*j/25
            for r,h in ((1.,16.36),(6.,13.19),(10.,11.94)):
                verts.append((x+r*cos(b),y+r*sin(b),h-.7*sin(j*pi/5)))
        mesh('Wind rose | tensile awning',verts,[(j*3+k,j*3+k+1,j*3+k+4,j*3+k+3) for j in range(5) for k in range(2)],c,'ivory' if i%2 else 'coral')
        ico('Wind rose | globe',p(10,0,11.73),.38,'light',c,1)
    _flag(c,x,y,18.27,5.66,1.74,'terra')
    _stonepath(c,[(406,-233),(406,-205)],10)
    for xx in (398,414):lamp('Wind rose | entry',xx,-227,.04,c,6)

def _market():
    c=_a('sorbet-arcade','海盐冰铺','service',406,-317,'临街冰铺、饮品台、编织凉篷、双人外摆桌、冰品罐和暖光灯。')
    plaza('Sorbet stalls | forecourt',406,-315,53,35,c,'limestone')
    for j,x in enumerate((390,406,422)):
        m=('coral','jade','terra')[j]
        box('Sorbet | stage',(x,-323,.33),(12,9,.39),'wood',c)
        box('Sorbet | back panel',(x,-327,2.85),(11.6,.33,4.67),'cream',c)
        for s in (-1,1):
            for y in (-326.74,-319.22):cyl('Sorbet | post',(x+5.46*s,y,2.96),.18,5.06,'jade',c,10)
        box('Sorbet | counter',(x,-319.6,1.23),(10,1.4,1.41),m,c,.13)
        box('Sorbet | counter slab',(x,-319.6,1.98),(10.4,1.54,.14),'white',c,.054)
        for i in range(9):
            xx=x+(i-4)*1.44
            box('Sorbet | striped awning',(xx,-323,5.73),(1.44,10.86,.26),m if i%2 else 'linen',c,rot=(.08,0,0))
            box('Sorbet | fabric fringe',(xx,-317.59,5.79),(1.44,.18,.79),m if i%2 else 'linen',c)
            h=.49+.24*(i%3)
            cyl('Sorbet | gelato jar',(x+i-4,-319.6,2.05+h/2),.315,h,['rose','mint','peach','cream'][i%4],c,12)
            cyl('Sorbet | lid',(x+i-4,-319.6,2.08+h),.341,.087,'brass',c,12)
        label('Sorbet | handpainted sign',('SORBET','SODA','GELATO')[j],(x,-326.77,3.83),1.46,'deep_jade',c,rotation=(pi/2,0,pi))
        for s in (-1,1):
            _parasol(c,x+3.15*s,-306,.15,2.91,m)
            _dining(c,x+3.15*s,-308,.15,2)
    _stonepath(c,[(406,-298),(406,-284)],8)

def _service():
    c=_a('pool-house','青贝更衣舍','service',333,-320,'珊瑚和青瓷两色更衣间、置物锁柜、户外淋浴柱及连续遮阳步廊。')
    plaza('Bathhouse | terrace',332,-320,70,28,c,'sandstone')
    for i in range(12):
        x=302.3+i*5.36
        box('Bathhouse | floor',(x,-324,.34),(5.08,9,.42),'cream',c)
        box('Bathhouse | back wall',(x,-328.3,2.53),(5.08,.25,4.2),'ivory',c)
        m='jade' if i%2 else 'coral'
        for s in (-1,1):box('Bathhouse | divider',(x+2.4*s,-324,2.55),(.22,8.57,4.2),'cream',c)
        box('Bathhouse | louvered door',(x,-319.76,2.17),(3.54,.18,3.32),m,c,.04)
        for j in range(5):box('Bathhouse | louvre',(x,-319.63,2.53+j*.25),(2.79,.156,.11),'lightwood',c,rot=(.17,0,0))
        ico('Bathhouse | knob',(x-1.34,-319.57,2.01),.108,'brass',c,1)
        roof_gable('Bathhouse | copper gable',(x,-324,4.6),5.38,10.55,2.2,m,c)
        beam('Bathhouse | ridge',(x,-329.36,6.79),(x,-318.64,6.79),.122,'gold',c,8)
        cyl('Bathhouse | shower',(x,-311.2,1.72),.112,3.18,'brass',c,9)
        beam('Bathhouse | arm',(x,-311.2,3.23),(x+.8,-311.2,3.23),.1,'brass',c,8)
        cone('Bathhouse | shower rose',(x+.8,-311.2,3.15),.32,.15,.19,'jade',c,10)
    for x in (299,363):
        for i in range(5):
            for j in range(2):
                yy=-311.64-i*1.13;z=.86+1.26*j
                box('Bathhouse | locker',(x,yy,z),(1.13,1.08,1.22),'teal' if (i+j)%2 else 'ivory',c)
                ico('Bathhouse | lock',(x+(.63 if x<333 else -.63),yy+.32,z),.082,'brass',c,1)
    for x in (317,336,349):_stonepath(c,[(x,-306),(x,-298)],6)

def _streets():
    c=_a('harbor-walk','镜潮滨水长街','scenery',275,-205,'十字步行街、环湖小径、引路灯柱、树岛和休息席，接入园区西、北与南侧主路。')
    rng=Random(192)
    # Road elevations stepped 8 mm to prevent coplanar faces at intersections.
    roads=[([(110,-205),(440,-205)],12),([(275,-65),(275,-313),(287,-333),(287,-340)],12),
           ([(275,-298),(366,-298),(385,-291),(406,-291),(435,-286)],7),
           ([(385,-298),(380,-275),(380,-222),(376,-205)],6),
           ([(113.5,-321),(113.5,-267),(114,-245),(115,-205),(115,-116),(115,-77),(234,-73),(275,-74)],6),
           ([(274,-75),(337,-75),(368,-75),(424,-75),(435,-88),(435,-205),(435,-282),(434,-316),(432,-335),(294,-336),(285,-328)],6),
           ([(357,-74),(357,-205)],5.7),
           ([(256,-74),(259,-123),(258,-179),(243,-205)],6),
           ([(275,-253),(260,-255),(261,-304),(256,-324),(243,-336),(162,-336),(113.5,-333),(113.5,-320)],6)]
    for i,(pts,width) in enumerate(roads):
        z=.151+.0035*i
        path_strip('Embankment | paving border',pts,width+.8,z-.003,'sandstone',c)
        path_strip('Embankment | dressed stone',pts,width,z,'limestone' if i<2 else 'pave',c)
    for x in (128,143,184,195,211,238,303,316,353,371,389,423):
        for s in (-1,1):
            yy=-205+s*7.61
            lamp('Boulevard | lacquer lantern',x,yy,.02,c,5.6)
            if x in (143,195,353,423):bench('Boulevard | waterfront seat',x+3,yy,.02,c,0 if s>0 else pi)
    for y in (-85,-107,-130,-153,-168,-241,-271,-285,-309):
        for sign in (-1,1):
            x=275+sign*8.6
            if y not in (-241,-309):lamp('Avenue | lamp',x,y,.04,c,5.34)
            if y!=-309:_palm(c,x+sign*1.14,y+4.92,.03,7+rng.random()*3,rng.random()*TAU)
    for x,y in ((134,-187),(193,-186),(209,-186),(222,-186),(242,-183),(248,-218),(187,-216),(131,-217),(302,-230),(363,-226),(426,-222),(311,-218),(368,-314),(347,-191),(329,-85),(377,-82),(418,-83)):
        cyl('Garden | planter',(x,y,.36),4.28,.72,'ivory',c,20)
        cyl('Garden | earth',(x,y,.77),3.98,.11,'grass_dark',c,20)
        tree('Harbor | flowering tree',x,y,.82,8+rng.random()*5,c,rng.choice([0,1,2,3]))
        for j in range(9):
            a=TAU*j/9
            ico('Garden | flowering border',(x+3.1*cos(a),y+3.1*sin(a),1.24),(.98,.95,.83),rng.choice(('flower','leaf','grass','lavender')),c,1)
    for k in range(28):
        x=rng.uniform(127,239);y=-78+rng.uniform(-.98,1.)
        if min(abs(x-139),abs(x-155))<4:continue
        tree('Harbor | north windbreak',x,y,.02,rng.uniform(5.2,9.6),c,k%3)
    for xx in (295,375,390,420):
        for yy in (-224,-279,-310):
            if (xx,yy) not in ((390,-279),(390,-310),(420,-279),(420,-310)):
                _palm(c,xx,yy,0,rng.uniform(7,10),rng.random()*TAU)

def build():
    _streets()
    _lagoon()
    _docks()
    _bridge()
    _lighthouse()
    _restaurant()
    _flume()
    _slides()
    _rapids()
    _plaza()
    _galleon()
    _carousel()
    _service()
    _market()
