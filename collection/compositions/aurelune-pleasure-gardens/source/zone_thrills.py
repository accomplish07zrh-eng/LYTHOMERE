"""LYTHOMERE / 浮岚机械山

Original kinetic gardens, designed in metres, Z up. Main arrival is the
south promenade, x=272. All geometry is authored here, including the
loop, continuous rail frames, seats and roof panels. No imported models.

The small fabrication class batches identical material/part jobs within
one attraction. Named parts and independently pivoted ride assemblies
stay editable; no boolean unions or joins across different facilities.
"""
from park_common import *
import random
from math import atan2, hypot, sqrt, radians
from mathutils import Matrix

_ZONE='thrill-ridge'
_X=Vector((1,0,0)); _Y=Vector((0,1,0)); _Z=Vector((0,0,1))
_tau=2*pi

def _asset(slug,title,kind,x,y,desc):
    return asset(_ZONE,'ridge-'+slug,title,kind,(x,y,0),desc)

def _e(a): return Vector((cos(a),sin(a),0))
def _f(a): return Vector((-sin(a),cos(a),0))

def _arc(p,r,a,b,n,u=_X,v=_Y):
    return [Vector(p)+(u*cos(t)+v*sin(t))*r for t in (a+(b-a)*i/n for i in range(n+1))]

def _up(a): return Vector((a[0],a[1],a[2]))
def _unit(v,alt=_X): return v.normalized() if v.length>1e-7 else alt.copy()

class _Parts:
    """Per-material fabrication batches, localised about a useful pivot."""
    def __init__(self,c,title,pivot=None):
        self.c=c; self.title=title; self.chunks={}
        self.o=Vector(pivot or (c['anchor_x'],c['anchor_y'],c['anchor_z']))
    def put(self,s,m,vs,fs):
        V,F=self.chunks.setdefault((s,m),([],[])); k=len(V)
        V.extend(tuple(Vector(v)-self.o) for v in vs)
        F.extend(tuple(i+k for i in f) for f in fs)
    def bake(self):
        for (s,m),(v,f) in self.chunks.items():
            if f:mesh(self.title+' / '+s+' / '+(m if isinstance(m,str) else 'metal'),v,f,self.c,m,tuple(self.o))
        self.chunks.clear()
    def bar(self,s,a,b,r,m,n=8,r2=None):
        a=Vector(a); b=Vector(b); v=b-a
        if v.length<1e-5:return
        t=v.normalized(); u=_unit(t.cross(_Z if abs(t.z)<.93 else _Y)); w=t.cross(u)
        r2=r if r2 is None else r2
        vs=[q+(u*cos(i*_tau/n)+w*sin(i*_tau/n))*rad for q,rad in ((a,r),(b,r2)) for i in range(n)]
        fs=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        fs.extend([tuple(reversed(range(n))),tuple(range(n,2*n))])
        self.put(s,m,vs,fs)
    def box(self,s,p,d,m,x=_X,y=_Y,z=_Z):
        o=Vector(p); x=x*(d[0]*.5); y=y*(d[1]*.5); z=z*(d[2]*.5)
        self.put(s,m,[o-x-y-z,o+x-y-z,o+x+y-z,o-x+y-z,o-x-y+z,o+x-y+z,o+x+y+z,o-x+y+z],
                 [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    def facet(self,s,m,pts,thick=.12):
        """Constant-depth solid panel; pts in CCW order from above."""
        d=_Z*thick; n=len(pts); pts=[Vector(v) for v in pts]
        self.put(s,m,pts+[v-d for v in pts],
            [tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)])
    def disk(self,s,p,r,h,m,n=32,r2=None):
        o=Vector(p)
        self.bar(s,o-_Z*h*.5,o+_Z*h*.5,r,m,n,r2)
    def rail(self,s,ps,r,m,n=7):
        for a,b in zip(ps,ps[1:]):self.bar(s,a,b,r,m,n)
    def band(self,s,p,rin,rout,a,b,m,h=.12,n=24):
        this=_arc(p,rin,a,b,n); that=_arc(p,rout,a,b,n)
        for i in range(n):self.facet(s,m,[this[i],that[i],that[i+1],this[i+1]],h)
    def bal(self,s,pts,h=1.26,step=2.8,m='deep_jade'):
        """Rail following a floor or a sloping stair."""
        for i,(a,b) in enumerate(zip(pts,pts[1:])):
            a,b=Vector(a),Vector(b); t=b-a; n=max(1,math.ceil(t.length/step))
            for j in range(n+(1 if i==len(pts)-2 else 0)):
                p=a+t*(j/n)
                self.bar(s+' posts',p,p+_Z*h,.068,m,7)
            for k,mat in ((.37,m),(.69,m),(1,'brass')):
                self.bar(s+' rails',a+_Z*(h*k),b+_Z*(h*k),.073 if k==1 else .044,mat,8)

def _seat(b,p,x,y,z,color='coral',s=1):
    """One forward-facing bucket seat, crash bar and double shoulder hoop."""
    p=Vector(p)
    def v(a,w,h):return p+(x*a+y*w+z*h)*s
    b.box('seat pan',v(0,0,0),(.77*s,.75*s,.21*s),'ink',x,y,z)
    b.box('upholstery',v(0,0,.16),(.68*s,.67*s,.15*s),color,x,y,z)
    b.box('backrest',v(-.32,0,.63),(.18*s,.71*s,1.20*s),color,x,y,z)
    b.box('head cushion',v(-.22,0,1.04),(.12*s,.47*s,.29*s),'linen',x,y,z)
    for i in (-1,1):
        b.rail('shoulder restraints',[v(-.19,i*.255,.95),v(.21,i*.255,.84),v(.34,i*.255,.49)],.047*s,'brass',6)
    b.bar('lap bars',v(.34,-.31,.49),v(.34,.31,.49),.072*s,'rubber',8)

def _star(b,p,r,n=8,m='brass',o=0):
    """Compass needle inlays on paving."""
    p=Vector(p)
    for i in range(n):
        a=o+i*_tau/n
        b.facet('inlaid compass',m,[p+_e(a)*.10*r-_f(a)*.08*r,p+_e(a)*(r if i%2==0 else .73*r),p+_e(a)*.10*r+_f(a)*.08*r],.021)
    b.disk('inlaid compass',p+_Z*.004,.18*r,.025,'copper',20)

def _queue(b,xc,yc,w,d,rows,z=.21):
    # Serpentine passages open on alternate sides.
    for i in range(rows+1):
        y=yc-d/2+d*i/rows
        x0=xc-w/2+(2.3 if i%2 else 0);x1=xc+w/2-(2.3 if i%2==0 else 0)
        b.bal('switchback queue',[(x0,y,z),(x1,y,z)],1.05,3.5,'slate')
    b.bal('queue edge',[(xc-w/2,yc-d/2,z),(xc-w/2,yc+d/2,z)],1.05)
    b.bal('queue edge',[(xc+w/2,yc-d/2,z),(xc+w/2,yc+d/2,z)],1.05)

def _pad(b,x,y,r,rot=pi/2,m='jade'):
    # Radial mechanical foundation, stair-free queue exit on north edge.
    p=Vector((x,y,0))
    b.disk('outer hardstand',p+_Z*.095,r,.19,'sandstone',64)
    b.disk('terrazzo apron',p+_Z*.15,r-1.1,.16,'limestone',64)
    b.band('inlay',p+_Z*.245,r-2.05,r-1.6,0,_tau,m,.04,64)
    b.band('inlay',p+_Z*.248,r-3,r-2.84,0,_tau,'copper',.03,64)
    for i in range(24):
        a=i*_tau/24
        b.box('paving keys',p+_e(a)*(r-.58)+_Z*.198,(.63,.64,.032),'pave',_e(a),_f(a))
    b.bal('perimeter',_arc(p+_Z*.23,r-1.32,rot+.18,rot+_tau-.18,54),h=1.37,step=3.5)
    for t in (-.18,.18):
        q=p+_e(rot+t)*(r-1.32)
        b.disk('entry lantern',q+_Z*1.53,.33,2.94,'deep_jade',8,.21)
        b.disk('entry lantern',q+_Z*3.27,.39,.64,'light',8,.31)
        b.disk('entry lantern',q+_Z*3.68,.47,.21,'brass',8,.08)

# ---------------------------- THE SKY LOOM ----------------------------
def _track():
    # The fixed frames through the rising and falling halves are important:
    # a world-up left vector alone would abruptly reverse at both verticals.
    pts=[
      (223,219,6.2,0),(243,219,6.2,0),(255,219,6.35,0),
      (272,220,8.1,0),(293,224,16,0),(327,230,36,0),
      (365,237,58,0),(387,243,65,-12),(404,254,63,-35),
      (416,272,56,-46),(416,292,41,-44),(403,308,23,-35),
      (384,317,12,-14),(362,319,7.8,0),(349,319,7,0),(343,319,7,0)]
    start=len(pts)
    for i in range(33):
        a=i*_tau/32
        pts.append((338-25*sin(a),319-14*(a-sin(a))/_tau,7+25*(1-cos(a)),0))
    end=len(pts)-1
    pts.extend([(333,305,7,0),(326,305,7,0),(312,305,8,3),
        (293,306,12,0),(264,312,23,0),(232,319,32,-5),(199,320,34,-12),
        (165,313,28,-29),(140,300,18,-40),(127,280,12,-52),
        (135,259,8.5,-43),(158,249,11.5,-18),(187,255,21,-16),
        (216,273,24,16),(245,276,20,36),(262,262,15,49),
        (254,245,12,42),(231,237,9.4,18),(208,242,8.7,17),
        (180,263,9.2,21),(155,273,15,33),(134,264,25,39),
        (125,244,23,-30),(131,228,14,-34),(151,220,8.3,-12),
        (176,219,6.4,0),(201,219,6.2,0)])
    pts=[Vector(v) for v in pts]; dense=[]
    # Arc-length interpolation gives a regular sleeper pitch through the crest.
    for i in range(len(pts)):
        a,b,c,d=(pts[(i+j)%len(pts)] for j in (-1,0,1,2))
        n=max(10,int((c-b).length/.55))
        for j in range(n):
            t=j/n
            q=.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3)
            dense.append((Vector(q[:3]),radians(q[3]),i+t))
    acc=[0.]
    for p,q in zip(dense,dense[1:]+dense[:1]):acc.append(acc[-1]+(p[0]-q[0]).length)
    frames=[]; j=0;n=round(acc[-1]/1.08)
    for k in range(n):
        u=acc[-1]*k/n
        while acc[j+1]<u:j+=1
        f=(u-acc[j])/(acc[j+1]-acc[j]);a,b=dense[j],dense[(j+1)%len(dense)]
        frames.append([a[0].lerp(b[0],f),a[1]*(1-f)+b[1]*f,a[2]+(f*(b[2]-a[2]) if j+1<len(dense) else 0)])
    out=[]
    for i,(p,roll,q) in enumerate(frames):
        t=(frames[(i+1)%n][0]-frames[i-1][0]).normalized()
        if start-.6<=q<=end+.6:
            side=_unit(-_Y+t*t.y)
        else:side=_unit(_Z.cross(t))
        side=side*cos(roll)+t.cross(side)*sin(roll)
        up=t.cross(side).normalized()
        out.append((p,t,side,up,start<=q<=end,q))
    return out,acc[-1]

def _sky_train(c,F,lead,name,body):
    b=_Parts(c,name,F[lead][0])
    last=None
    for k in range(7):
        p,t,s,u,_,_=F[(lead-3*k)%len(F)]
        def q(a=0,w=0,z=0):return p+t*a+s*w+u*z
        b.box('articulated sled',q(0,0,.41),(2.93,2.62,.48),body,t,s,u)
        b.box('cream chest',q(.97,0,.88),(.47,2.58,.56),'cream',t,s,u)
        for side in (-1,1):
            b.box('stripes',q(0,side*1.29,.55),(2.86,.13,.12),'gold',t,s,u)
            for dx in (-.86,.86):
                b.bar('wheel pairs',q(dx,side*.81,.18),q(dx,side*1.21,.18),.25,'rubber',10)
                b.bar('wheel bosses',q(dx,side*1.20,.18),q(dx,side*1.26,.18),.14,'brass',10)
            _seat(b,q(-.27,side*.58,.72),t,s,u,'coral' if body=='deep_jade' else 'navy',1.24)
        if k==0:
            b.box('leading cowling',q(1.35,0,.58),(.66,2.33,.68),'brass',t,s,u)
            for side in (-1,1):b.bar('headlamps',q(1.63,.67*side,.74),q(1.77,.67*side,.74),.2,'light',12)
        if last is not None:b.bar('couplers',last,q(1.27,0,.35),.17,'ink')
        last=q(-1.27,0,.35)
    b.bake()

def _coaster():
    c=_asset('skyloom','织云环线 · 垂直翻环过山车','ride',223,219,
      '独立闭合双轨、桁架腹杆、升坡检修梯、跨谷钢架与两列可拆车组；立环向南渐移，避免进出轨重叠。')
    F,d=_track(); n=len(F); c['route_length_m']=round(d,2)
    c['rail_gauge_m']=2.; c['max_rail_elevation_m']=round(max(f[0].z for f in F),2)
    b=_Parts(c,'Skyloom | box truss')
    for side in (-1,1):
        tube('Skyloom | bronze running rail '+str(side),[p+s*side for p,t,s,u,_,q in F],.185,'copper',c,True,1)
        tube('Skyloom | light rim '+str(side),[p+s*(1.07*side)-u*.31 for p,t,s,u,_,q in F],.093,'cream',c,True,0)
    tube('Skyloom | continuous wave spine',[p-u*1.39 for p,t,s,u,_,q in F],.41,'deep_jade',c,True,2)
    for i in range(0,n,2):
        p,t,s,u,loop,q=F[i]
        pn,tn,sn,un,_,_=F[(i+2)%n]
        b.box('sleepers',p-u*.23,(.34,2.57,.25),'jade',t,s,u)
        for side in (-1,1):
            b.bar('Warren braces',p-u*1.39,p+s*side-u*.23,.133,'teal',7)
            b.bar('Warren web',p-u*1.39,pn+sn*side-un*.25,.104,'mint',6)
        if 3.2<q<6.65:
            for side in (-1,1):
                a=p+s*(side*1.8)-u*.24; end=pn+sn*(side*1.8)-un*.24
                b.box('lift catwalk',(a+end)*.5,((a-end).length+.065,1.19,.13),'slate',t,s,u)
                for jj in range(4):
                    pt=a.lerp(end,jj*.25)+u*.11
                    b.box('lift steps',pt,(.15,1,.09),'brass',t,s,u)
                a+=s*(side*.56);end+=sn*(side*.56)
                b.bar('lift guard',a,a+u*1.25,.061,'ink',6)
                b.bar('lift guard',a+u*1.25,end+un*1.25,.066,'brass',6)
                b.bar('lift guard',a+u*.64,end+un*.64,.047,'brass',6)
                b.bar('lift brackets',a,p-u*1.39,.116,'jade',6)
    b.bake()
    b=_Parts(c,'Skyloom | pylons')
    # Avoid placing columns through lower tracks in the interwoven knot.
    def hits(a,top,idx):
        for j in range(0,len(F),2):
            p=F[j][0]
            if abs(j-idx)<8 or abs(j-idx)>n-8 or p.z>top.z+1.1:continue
            cp=a.lerp(top,max(.0,min(1.,(p.z+1.23-a.z)/max(.1,top.z-a.z))))
            if hypot(cp.x-p.x,cp.y-p.y)<2.7:return True
        return False
    def leg(a,top,r):
        b.disk('octagon foot',a+_Z*.50,1.62*r+.58,.90,'limestone',8,1.28*r+.46)
        b.disk('cast foot',a+_Z*1.01,1.32*r+.31,.24,'brass',10)
        b.bar('tapered white strut',a+_Z,top,r,'ivory',10,r*.8)
        b.bar('strut collar',a.lerp(top,.90),a.lerp(top,.90)+_unit(top-a)*.38,r*.91,'copper',10)
    for i in range(0,n,13):
        p,t,s,u,loop,q=F[i]
        if loop or (192<p.x<253 and abs(p.y-219)<3):continue
        h=p-u*1.39; base=Vector((h.x,h.y,.08)); hr=_unit(_Z.cross(t))
        # A pair of splayed pylons for the high turns; one column low down.
        spread=min(7.9,max(2.8,h.z*.155))
        if h.z>=17:
            left=base+hr*spread; right=base-hr*spread
            if not (hits(left,h,i) or hits(right,h,i)):
                leg(left,h,.51+h.z*.006);leg(right,h,.51+h.z*.006)
                for zf in (.36,.67):
                    a=left.lerp(h,zf);q2=right.lerp(h,zf)
                    b.bar('yokes',a,q2,.24,'jade',9)
                b.bar('knee',left.lerp(h,.36),right.lerp(h,.67),.18,'jade',8)
                b.bar('knee',right.lerp(h,.36),left.lerp(h,.67),.18,'jade',8)
                continue
        for k in (0,4,-4,7,-7):
            a=base+hr*k
            if not hits(a,h,i):
                leg(a,h,.53+h.z*.006)
                for sign in (-1,1):b.bar('fork',a.lerp(h,.72),p+s*sign-u*.48,.24,'jade',9)
                break
    # External buttresses on the vertical loop, offset so that its interior reads as open sky.
    for side in (-1,1):
        target=min((f for f in F if f[4]),key=lambda a:abs(a[0].x-(338+side*24.5))+abs(a[0].z-36))
        h=target[0]-target[3]*1.39
        for dy in (-8.,8.):
            a=Vector((338+side*35,h.y+dy,.08))
            leg(a,h,.82)
        b.bar('loop yoke',h,Vector((h.x,h.y,h.z+2)),.42,'jade',12)
    b.bake()
    _sky_train(c,F,min(range(n),key=lambda i:(F[i][0]-Vector((403,254,63))).length),'Skyloom | Crest train','deep_jade')
    _sky_train(c,F,min(range(n),key=lambda i:(F[i][0]-Vector((238,219,6.2))).length),'Skyloom | Bay train','terra')
    return F

def _steps(b,x,y,z,w,d,h,num,axis=_Y):
    cross=axis.cross(_Z).normalized();o=Vector((x,y,z))
    for i in range(num):
        p=o+axis*d*(i+.5)/num; t=h*(i+1)/num
        b.box('stair treads',p+_Z*t*.5,(w,d/num+.015,t),'sandstone',cross,axis)
        b.box('stair nosings',p-axis*d*.44/num+_Z*(t+.024),(w,.09,.05),'brass',cross,axis)
    for a in (-1,1):
        q=o+cross*(w*.5-.08)*a
        b.bal('stair rail',[q+_Z*h/num,q+axis*d+_Z*h],1.23,2.4)

def _barrel(b,x0,x1,y0,y1,z,h,colors,n=14,bays=8):
    """Ribbed barrel vault with individually closed curved panel strips."""
    def q(i,j):
        a=-pi/2+pi*j/n
        return Vector((x0+(x1-x0)*i/bays,(y0+y1)/2+(y1-y0)*.5*sin(a),z+h*cos(a)))
    for i in range(bays):
        for j in range(n):
            m=colors[0 if j in (0,1,n-2,n-1) else (1 if ((j//2)%2 or len(colors)<3) else 2)]
            b.facet('vault panels',m,[q(i,j),q(i+1,j),q(i+1,j+1),q(i,j+1)],.17)
    for i in range(bays+1):b.rail('vault ribs',[q(i,j)+_Z*.08 for j in range(n+1)],.145,'brass',7)
    for j in (0,2,n//2,n-2,n):
        b.bar('vault rails',q(0,j),q(bays,j),.19,'deep_jade',9)

def _station():
    c=_asset('switchyard','云梭站 · 候车栈厅','building',222,219,
      '过山车独立站房。拱形玻璃顶下设双侧月台、候车折栏、分批闸门与上下行楼梯。')
    b=_Parts(c,'Skyloom Terminal');z=6.81
    # Continuous gap between side platforms: the track passes right through the building.
    for side in (-1,1):
        yy=219+side*5.8
        b.box('loading platform',(222,yy,z-.55),(54,8.1,1.1),'ivory')
        b.box('platform soffit',(222,yy,z-1.1),(54.2,8.3,.33),'jade')
        b.box('safety edge',(222,219+side*1.91,z+.03),(53.9,.31,.052),'brass')
        b.box('tactile edging',(222,219+side*2.31,z+.03),(53.9,.24,.049),'terra')
        for x in range(196,249,4):
            for y in (219+side*3.08,219+side*8.92):
                b.disk('piers',(x,y,2.8),.43,5.6,'stone',9,.39)
            b.disk('canopy columns',(x,219+side*9.01,z+3.1),.24,6.2,'deep_jade',10)
            b.disk('brass capitals',(x,219+side*9.01,z+5.75),.33,.7,'brass',10,.53)
            for j in (-1,1):
                b.bar('brackets',(x,219+side*9.01,z+4.1),(x+1.8*j,219+side*9.01,z+6),.12,'copper')
        for x in range(202,244,3):
            q=Vector((x,219+side*3.71,z))
            b.bal('boarding gate',[q,q+_Y*side*1.42],1.06,1.6)
        if side>0:b.bal('edge',[(195,228.68,z),(249,228.68,z)])
        else:
            for a,d in ((195,198),(204,240),(246,249)):b.bal('edge',[(a,209.32,z),(d,209.32,z)])
    for x in range(196,250,6):
        b.disk('track pier',(x,219,2.4),.53,4.8,'stone',9)
        b.box('track pier',(x,219,4.61),(1.7,2.5,.47),'jade')
    canopy=_Parts(c,'ROOF_Skyloom')
    _barrel(canopy,193,251,208,230,z+6.18,5.55,['deep_jade','glass','teal'],18,14)
    canopy.bake()
    for x in (193.1,250.9):
        # Lacy gable truss, not a wall across the exit.
        for side in (-1,1):
            b.bar('portal',(x,219+side*10.44,z+6.14),(x,219,z+11.66),.20,'jade')
            b.bar('portal',(x,219+side*10.44,z+6.14),(x,219,z+6.14),.20,'ivory')
        b.disk('gable finial',(x,219,z+12.64),.47,2.4,'brass',12,.025)
    for x in (201,243):
        _steps(b,x,196.32,.18,5.75,12.9,z-.18,38)
    for x in range(204,241,6):
        b.disk('pendant stems',(x,214.5,z+6.31),.075,4.5,'brass',7)
        b.disk('pendant glass',(x,214.5,z+4.09),.44,.83,'light',8,.62)
    b.box('name fascia',(222,208.5,11.8),(25,.52,2.09),'deep_jade')
    for h in (10.79,12.80):b.box('name fascia rim',(222,208.19,h),(25.42,.17,.14),'gold')
    label('Skyloom Terminal | lettering','S K Y L O O M',(222,208.16,11.8),1.44,'cream',c)
    _queue(b,221.5,202,26,7.8,3)
    b.bake()

def _ribbon(b,center,r0,r1,z0,z1,m,n=24,rot=0):
    c=Vector(center)
    for i in range(n):
        a=i*_tau/n+rot;v=(i+1)*_tau/n+rot
        b.facet('radial crown',m[i%len(m)],[c+_e(a)*r0+_Z*z0,c+_e(a)*r1+_Z*z1,
                c+_e(v)*r1+_Z*z1,c+_e(v)*r0+_Z*z0],.13)

def _drop():
    c=_asset('needle','穿霄针 · 环抱跳楼机','ride',146,105,
        '八面桁架塔井、独立环形吊舱、座椅与肩压架，上端为镂空铜翼迎风冠。')
    P=Vector((146,105,0)); b=_Parts(c,'Needle | tower')
    _pad(b,146,105,21.75,m='terra')
    for z,r,d,m,r2 in ((.46,13,.45,'stone',12.4),(.82,10.5,.36,'deep_jade',10.4),
                      (1.12,8,.24,'lightwood',8),(2.44,4.1,3.22,'jade',3.5),
                      (40,1.95,77,'deep_jade',1.93),(79,4.5,2.5,'jade',4.9),
                      (80.63,5.16,.8,'brass',5.07),(82.2,4.8,2.9,'teal',3.8),
                      (84.6,3.85,2.5,'cream',1.31),(89.8,1.18,9,'copper',.11)):
        b.disk('shaft',P+_Z*z,r,d,m,12 if z>=2 else 48,r2)
    for i in range(8):
        a=i*pi/4;u=_e(a);v=_e(a+pi/4)
        b.bar('longitudinal rails',P+u*3+_Z*.9,P+u*3+_Z*78.7,.29,'cream',8)
        b.bar('vertical inlay',P+u*3.28+_Z*2,P+u*3.28+_Z*78.9,.086,'gold',6)
        for j in range(13):
            p=P+_Z*(1.64+j*5.88)
            b.bar('diagonal truss',p+u*2.76,p+v*2.76+_Z*5.88,.13,'mint',7)
            b.bar('tie ring',p+u*2.84,p+v*2.84,.17,'copper',7)
        # Architectural blades splay out above the travel envelope, then return.
        tip=P+u*5.2+_Z*(90.33 if i%2==0 else 87.7)
        a=P+u*4.75+_Z*80.75
        b.rail('finial ribs',[a,P+u*6.15+_Z*84.46,tip,P+u*1.02+_Z*85.69],.23,'brass',9)
        b.bar('aureole',P+u*4.77+_Z*81.3,P+v*4.77+_Z*81.3,.18,'light',7)
        for side in (-1,1):
            cp=P+u*4.4+_f(i*pi/4)*side*.6+_Z*3
            b.bar('landing dampers',cp-_Z*1.95,cp+_Z*.53,.22,'slate',9)
            b.bar('landing dampers',cp,cp+_Z*1.02,.144,'copper',9)
    b.bake()
    ico('Needle | beacon',P+_Z*94.62,.48,'light',c,2)
    anchor=P+_Z*56.5; b=_Parts(c,'Needle | drop gondola',anchor)
    for w1,w2,h,d,m in ((3.33,5.73,0,.42,'deep_jade'),(5.2,5.86,.22,.14,'brass'),
                        (3.3,4.2,1.95,.4,'jade'),(3.3,4.78,2.5,.29,'coral')):
        b.band('elevator ring',anchor+_Z*h,w1,w2,0,_tau,m,d,48)
    for i in range(24):
        u,v=_e(i*pi/12),_f(i*pi/12)
        q=anchor+u*4.95
        _seat(b,q+_Z*.22,u,v,_Z,'terra' if i%3==0 else 'coral',1.23)
        b.bar('chair mounts',anchor+u*3.76+_Z*2.46,q+_Z*.09,.138,'ivory',7)
        b.bar('foot bars',q+u*.65-_Z*.43,q+u*.65+_Z*.2,.08,'ink',7)
        b.box('footrest',q+u*.5-_Z*.43,(.33,.67,.11),'brass',u,v)
    b.bake()
    b=_Parts(c,'Needle | approach')
    _queue(b,146,135.6,23.5,8.4,3)
    b.bake()

def _pendulum():
    c=_asset('sundial','逐日摆 · 摇臂大摆锤','ride',218,108,
        '四足双面人字架托起翻转主轴，悬臂下带外向环座、太阳辐条和镶灯铜圈。')
    P=Vector((218,108,0));b=_Parts(c,'Sundial | outriggers')
    _pad(b,218,108,33)
    X=_e(radians(-13));Y=_f(radians(-13));Q=P+_Z*42
    for sy in (-1,1):
        H=Q+Y*(sy*11)
        for sx in (-1,1):
            f=P+X*(sx*20)+Y*(sy*14)
            b.disk('bolt block',f+_Z*.87,2.87,1.54,'limestone',10,2.66)
            b.disk('base shoe',f+_Z*1.83,2.31,.39,'copper',10)
            b.bar('arched A-frame',f+_Z*1.39,H,1.36,'ivory',12,.91)
            b.bar('gold stitch',f+Y*(sy*1.29)+_Z*1.39,H+Y*(sy*.86),.16,'brass',7)
            for i in range(1,8):
                p=(f+_Z*1.39).lerp(H,i/8); v=(H-f).normalized()
                b.bar('collars',p-v*.2,p+v*.2,1.52-i*.057,'jade',12)
        for height in (.11,.58,.84):
            q=(P+Y*(sy*14)).lerp(H,height)
            b.bar('lateral brace',q+X*(20-20*height),q-X*(20-20*height),.46,'jade',10)
        b.bar('trunnion',H-Y*1.6,H+Y*1.6,2.54,'deep_jade',28)
        b.bar('medallion',H+Y*sy*1.55,H+Y*sy*1.98,2.12,'gold',28)
        b.bar('medallion',H+Y*sy*1.95,H+Y*sy*2.18,1.12,'coral',20)
    b.bar('permanent axle',Q-Y*12,Q+Y*12,1.19,'slate',20)
    b.bake()
    b=_Parts(c,'Sundial | rotor',Q)
    a=radians(39);D=X*sin(a)-_Z*cos(a);U=-D;L=X*cos(a)+_Z*sin(a);W=Q+D*29.5
    b.bar('swing hub',Q-Y*4.6,Q+Y*4.6,2.66,'terra',24)
    for sy in (-1,1):
        top=Q+Y*(sy*3.14); bot=W+Y*(sy*1.41)
        b.bar('twin boom',top,bot,1.05,'jade',12,.78)
        b.bar('edge lights',top+L*.96,bot+L*.68,.16,'gold',8)
        for j in range(8):
            p=top.lerp(bot,j/8);q=(Q-Y*(sy*3.14)).lerp(W-Y*sy*1.41,(j+1)/8)
            b.bar('X-lacing',p,q,.19,'mint',8)
    b.bar('sun spindle',W-U*1.14,W+U*1.4,2.99,'copper',32)
    for r,m,d in ((2.86,'cream',.29),(6.7,'jade',.54),(8.13,'terra',.29),(8.56,'gold',.13)):
        b.rail('rotating hoops',_arc(W,r,0,_tau,48,L,Y),d,m,9)
    for i in range(32):
        a=_tau*i/32; u=L*cos(a)+Y*sin(a);v=-L*sin(a)+Y*cos(a)
        if i%2==0:
            b.bar('radiant spokes',W+u*2,W+u*8.44,.2,'ivory',8)
            b.bar('spoke fillet',W+u*2+U*.95,W+u*6.82,.14,'brass',7)
        q=W+u*7.46
        _seat(b,q+U*.31,u,v,U,'navy' if i%4<2 else 'coral',1.34)
        b.box('deck cleats',q,(1.55,1.46,.36),'deep_jade',u,v,U)
        b.bar('outer studs',q+u*1.06-U*.39,q+u*1.06+U*.24,.133,'light',8)
    b.bake()

def _flyer():
    c=_asset('kites','候风鸢 · 云冠飞椅','ride',393,108,
        '折面伞冠上垂下双索单椅，二十四只风鸢顺切线前飞；塔心与升降伞盘分设旋转中心。')
    P=Vector((393,108,0)); b=_Parts(c,'Kites | mast')
    _pad(b,393,108,32,m='navy')
    for z,r,d,m,r2 in [(.58,11,.68,'cream',10.7),(1.19,9,.63,'jade',9),(2.4,5,2,'brass',4.54),
                        (22.2,3.23,40,'teal',2),(43,2.4,5,'deep_jade',1.63)]:
        b.disk('fluted shaft',P+_Z*z,r,d,m,24,r2)
    for i in range(12):
        u=_e(i*pi/6)
        b.bar('staves',P+u*3.3+_Z*2.6,P+u*2.05+_Z*42,.17,'cream',9)
        for j in range(5):
            u2=_e((i+1)*pi/6)
            b.bar('spiral band',P+u*(3.31-j*.24)+_Z*(j*7.45+3.3),P+u2*(3.07-j*.24)+_Z*(j*7.45+10.75),.124,'brass',7)
    b.bake()
    R=P+_Z*41; b=_Parts(c,'Kites | flight',R)
    for r0,r1,z0,z1,colors in [
       (1.14,3.45,7.46,4.33,('brass','copper')),(3.45,7.27,4.33,2.42,('jade','teal')),
       (7.27,11,2.42,1.3,('teal','mint')),(11,13.6,1.3,1.82,('mint','cream')),
       (13.6,14.12,1.82,1.23,('gold','copper'))]:
        _ribbon(b,R,r0,r1,z0,z1,colors,24)
    for z,r,m in ((.04,13.06,'brass'),(1.68,13.56,'deep_jade'),(2.45,7.22,'copper')):
        b.rail('coronet rims',_arc(R+_Z*z,r,0,_tau,48),.24,m,9)
    b.disk('spire',R+_Z*9.75,1.51,5.69,'brass',16,.1)
    for i in range(24):
        a=i*_tau/24;u,v=_e(a),_f(a)
        r=R+u*13.05; q=R+_e(a-.15)*24.76-_Z*(15.87 if i%2 else 15.1)
        b.bar('vault truss',R-_Z*2,r,.19,'ivory',8)
        b.bar('folding rib',R+u*3.4+_Z*4.33,r+_Z*1.35,.19,'cream',8)
        b.bar('rim stanchion',r,r+_Z*1.7,.23,'copper',8)
        b.bar('eave lights',r-_Z*.76,r-_Z*.05,.246,'light',8)
        fwd=_f(a-.15);side=-_e(a-.15)
        for s in (-1,1):
            # Tangential stagger on the hanger heads keeps the chairs facing forward.
            b.bar('suspension chains',r+side*(s*.54),q+side*(s*.59)+_Z*.59,.063,'slate',6)
            b.bar('chair support',q+side*(s*.59)+_Z*.59,q+side*(s*.56),.074,'copper',6)
        _seat(b,q,fwd,side,_Z,'terra' if i%3==0 else 'navy',1.35)
        b.box('hanging seat',q-_Z*.12,(1.22,1.27,.23),'cream',fwd,side)
    b.bake()
    ico('Kites | finial beacon',R+_Z*12.64,.45,'light',c,2)

def _spinner():
    c=_asset('astrolabe','星纬仪 · 六臂自旋飞盘','ride',317,107,
        '六枚可拆小转盘高低错落，中心天球仪由三组不同倾角的黄铜圆环围合。')
    P=Vector((317,107,0));b=_Parts(c,'Astrolabe | axis')
    _pad(b,317,107,30.5,m='slate')
    for z,r,h,m,rt in ((.5,19,.46,'stone',18.5),(1,14,.55,'jade',13),(1.37,12,.22,'cream',12),
                       (3.66,5.8,4.5,'deep_jade',3.69),(6.5,5,.95,'copper',4.8),(8,3.6,3.2,'teal',2.16),
                       (11.2,1.5,4.9,'ivory',.76),(17,.44,9,'gold',.18)):
        b.disk('dais',P+_Z*z,r,h,m,36,rt)
    C=P+_Z*15.77
    for ax,angle in enumerate((15,65,120)):
        u=_e(radians(angle)); v=_f(radians(angle))*.27+_Z*.963
        b.rail('armillary rings',_arc(C,4.4-ax*.49,0,_tau,48,u,v),.16,'brass',8)
        q=C+u*(4.4-ax*.49)
        b.disk('armillary lights',q,.36,.57,'light',12)
    ico('Astrolabe | celestial orb',C,1.52,'coral',c,3)
    b.bake()
    for i in range(6):
        a=i*pi/3+.2;u,v=_e(a),_f(a)
        Q=P+u*17.31+_Z*(5.95+2.76*(i%2))
        b=_Parts(c,'Astrolabe | satellite %02d'%(i+1),Q)
        for j in (-1,1):
            q=P+u*2.76+v*j*1.24+_Z*5.5
            b.bar('radial beams',q,Q+v*j*.65-_Z*.47,.55,'ivory',9,.39)
            b.bar('piston',q-_Z*2.12,Q+v*j*.65-_Z*.79,.28,'brass',10)
        for z,r,h,m,rt in ((-1.03,2.2,1.84,'jade',3.47),(-.38,5.63,.64,'coral',6),
                            (.1,6,.35,'cream',5.94),(.34,4,.20,'teal',4),(.8,1.73,.91,'brass',1.35)):
            b.disk('discs',Q+_Z*z,r,h,m,32,rt)
        for j in range(6):
            aa=a+j*pi/3+i*.18;w=_e(aa);f=_f(aa)
            car=Q+w*4.46+_Z*.62
            # A broad running board under each inward-facing two-seat cabin.
            b.box('riding board',car,(1.65,2.48,.33),'jade',w,f)
            b.box('rear cowling',car+w*.77+_Z*.55,(.31,2.49,.99),'terra' if i%2 else 'navy',w,f)
            for s in (-1,1):
                _seat(b,car+f*s*.57+_Z*.33,-w,-f,_Z,'peach',1.12)
                b.bar('end light',car+w*.92+f*s*.89+_Z*.77,car+w*1.09+f*s*.89+_Z*.77,.135,'light',8)
            b.bar('nose rail',car-w*1.07+f*1.12+_Z*.83,car-w*1.07-f*1.12+_Z*.83,.09,'brass')
            for s in (-1,1):b.bar('nose rail',car-w*1.07+f*s*1.12+_Z*.83,car-w*.78+f*s*1.12,.09,'brass')
        b.bake()

# -------------------------- THE SOUTH ARCADE ---------------------------
def _motorhall():
    c=_asset('relay','雷光工坊 · 室内碰碰车','ride',219,182,
        '敞廊式电车馆，分离式肋拱顶下含行车场、橡胶护栏、检票口、取电网和十二辆独立小车。')
    b=_Parts(c,'Relay Hall');P=Vector((219,182,0))
    b.box('plinth',(219,182,.36),(43,23,.39),'stone')
    b.box('boardwalk',(219,182,.61),(42.45,22.48,.15),'lightwood')
    b.box('track',(219,182,.74),(36,16.5,.17),'slate')
    for x in range(203,236,2):b.box('plate seam',(x,182,.832),(.046,16.46,.015),'ink')
    for yy in (173.56,190.44):
        b.box('impact rail',(219,yy,1.18),(37,.52,.94),'rubber')
        b.box('impact cap',(219,yy,1.67),(37,.53,.09),'terra')
        for j in range(18):
            b.box('caution blocks',(202+j*2,yy,1.72),(.98,.53,.07),'peach')
    for xx in (200.7,237.3):
        b.box('impact rail',(xx,182,1.17),(.52,16.49,.91),'rubber')
        b.box('impact cap',(xx,182,1.64),(.53,16.48,.12),'brass')
    for j in range(9):
        xx=199.52+4.87*j
        for yy in (171.28,192.72):
            b.disk('pilaster',(xx,yy,4.52),.28,8.03,'deep_jade',8,.23)
            b.disk('shoe',(xx,yy,1.04),.46,1.07,'brass',8,.33)
            b.disk('capital',(xx,yy,8.16),.34,.88,'copper',8,.74)
        b.bar('roof tie',(xx,171.28,8.25),(xx,192.72,8.25),.17,'jade',8)
        for yy in (175,182,189):
            b.bar('ceiling lights',(xx-.85,yy,7.87),(xx+.85,yy,7.87),.17,'light',8)
    for j in range(37):b.bar('collector grid',(201+j,173.7,5.05),(201+j,190.3,5.05),.029,'copper',5)
    for j in range(17):b.bar('collector grid',(201,174+j,5.05),(237,174+j,5.05),.024,'brass',5)
    for xx in (201,237):
        for yy in (173.7,190.3):b.bar('grid hanger',(xx,yy,5.05),(xx,yy,8.25),.071,'slate',6)
    b.box('ticket counter',(201,172.29,1.33),(4.01,1.01,1.35),'jade')
    b.box('ticket counter',(201,172.29,2.07),(4.29,1.15,.16),'cream')
    for x in (202,236):b.bal('apron rail',[(x,170.66,.66),(x+2.86,170.66,.66)],1.2)
    _steps(b,219,169.04,.17,10.74,1.47,.49,3)
    b.box('enamel sign',(219,170.3,7.72),(17.04,.67,1.89),'terra')
    label('Relay Hall | lettering','R E L A Y',(219,169.94,7.72),1.52,'linen',c)
    b.bake()
    roof=_Parts(c,'ROOF_Relay')
    _barrel(roof,196.75,241.25,170,194,8.83,4.71,['jade','roof','glass'],16,9)
    roof.bake()
    for j in range(3):
        for i in range(4):
            a=(i*1.72+j*2.35+.1)%_tau;u=_e(a);v=_f(a)
            p=P+Vector((-13.1+i*8.62+sin(i*j)*.55,-5.2+j*5.1+.6*cos(a),.86))
            m=('coral','navy','jade','peach')[(i+j)%4]
            b=_Parts(c,'Relay car %02d'%(j*4+i+1),p)
            b.disk('rubber ring',p+_Z*.31,1.71,.54,'rubber',20)
            b.disk('bumper chrome',p+_Z*.62,1.55,.13,'brass',20)
            b.disk('enamel insert',p+_Z*.83,1.46,.34,m,20,1.28)
            for t in (-1,1):b.box('side body',p+v*t*1.02+_Z*1.16,(1.53,.46,.48),m,u,v)
            b.box('front bonnet',p+u*1.07+_Z*1.2,(.59,1.33,.51),'cream',u,v)
            b.bar('steering rod',p+u*.36+_Z,p+u*.44+_Z*1.74,.084,'ink',7)
            b.rail('wheel',_arc(p+u*.44+_Z*1.76,.3,0,_tau,12,_Z,v),.056,'ink',6)
            _seat(b,p-u*.51+_Z*1.08,u,v,_Z,'lightwood')
            b.bar('contact mast',p-u*1.11+_Z*.87,p-u*1.34+_Z*4.2,.049,'brass',6)
            b.bar('slipper',p-u*1.34-v*.29+_Z*4.19,p-u*1.34+v*.29+_Z*4.19,.074,'copper',6)
            b.bake()

def _lookout():
    c=_asset('windrose','风玫瑰 · 螺旋观景台','building',322,186,
        '环形观景台中部为有双侧栏杆的螺旋步梯，平台朝向织云环线，设望远镜和张弦遮阳顶。')
    P=Vector((322,186,0)); b=_Parts(c,'Windrose')
    b.disk('footing',P+_Z*.24,15.71,.19,'limestone',48)
    b.disk('fluted core',P+_Z*6.7,3.35,13.2,'deep_jade',20,2.43)
    b.disk('capital',P+_Z*12.14,2.53,2.11,'teal',20,4.7)
    for i in range(12):
        a=i*pi/6;u=_e(a)
        b.bar('mast fluting',P+u*3.36+_Z*.48,P+u*2.52+_Z*12.5,.144,'brass',8)
        b.bar('outer buttresses',P+u*10.21+_Z*.3,P+u*12.26+_Z*13.7,.365,'ivory',10,.51)
        b.bar('cap brace',P+u*11.65+_Z*9.57,P+u*14.51+_Z*13.75,.238,'copper',8)
    z=14.01;n=80;start=-pi/2;end=start+_tau
    for i in range(n):
        a=start+i*_tau/n;d=a+_tau/n
        h=.33+(i+1)*(z-.33)/n
        b.facet('helical stairs','sandstone',[P+_e(a)*4.51+_Z*h,P+_e(a)*8.35+_Z*h,
                    P+_e(d)*8.35+_Z*h,P+_e(d)*4.51+_Z*h],.25)
        b.bar('tread nose',P+_e(a)*4.61+_Z*h,P+_e(a)*8.26+_Z*h,.045,'brass',6)
    for r in (4.61,8.23):
        ps=[P+_e(start+i*_tau/n)*r+_Z*(.5+i*(z-.5)/n) for i in range(n+1)]
        b.bal('helical rail',ps,1.17)
        b.rail('stringer',[q-_Z*.28 for q in ps],.24,'teal',7)
    # Annular opening leaves a full clear height over the last stair flight.
    b.band('outer gallery',P+_Z*z,8.35,15.22,0,_tau,'lightwood',.67,72)
    b.band('landing',P+_Z*z,3.05,8.41,start,start+2.97,'lightwood',.48,34)
    b.band('rim cornice',P+_Z*(z-.46),14.5,15.36,0,_tau,'jade',.54,72)
    b.bal('lookout edge',_arc(P+_Z*z,15.12,0,_tau,60),1.4)
    b.bal('stair well',_arc(P+_Z*z,8.55,start+2.97,end,34),1.35)
    for i in range(6):
        a=pi/6+i*pi/3;u=_e(a);v=_f(a)
        q=P+u*13.44+_Z*z
        b.bar('telescope mounts',q,q+_Z*1.44,.14,'deep_jade',8)
        b.bar('telescope optics',q-u*.56+_Z*1.41,q+u*.64+_Z*1.65,.19,'brass',12,.24)
        b.bar('lenses',q+u*.64+_Z*1.65,q+u*.69+_Z*1.66,.21,'glass',12)
        b.bar('shade legs',P+u*10.6+_Z*z,P+u*10.6+_Z*(z+4.57),.16,'cream',9)
    b.bake()
    b=_Parts(c,'ROOF_Windrose')
    Q=P+_Z*z
    for i in range(12):
        a=i*pi/6;v=(i+1)*pi/6;u=(a+v)/2
        left=Q+_e(a)*11.61+_Z*4.5;right=Q+_e(v)*11.61+_Z*4.5
        tip=Q+_e(u)*12.91+_Z*5.86;center=Q+_Z*8.95
        b.facet('tension leaves','cream' if i%2 else 'mint',[center,left,tip],.12)
        b.facet('tension leaves','linen' if i%2 else 'teal',[center,tip,right],.12)
        b.bar('roof stays',left,center,.12,'brass',7)
        b.bar('tipped eave',left,tip,.155,'copper',8)
        b.bar('tipped eave',tip,right,.155,'copper',8)
    b.disk('vane',Q+_Z*10.56,.49,3.73,'gold',10,.058);b.bake()

def _pavilion(c,x,y,w,d,coffee=True):
    b=_Parts(c,'Mistral Cafe' if coffee else 'Ridge House')
    title='Mistral' if coffee else 'Infirmary'
    P=Vector((x,y,0));wx=w/2;dy=d/2;accent='terra' if coffee else 'jade'
    b.box('raised floor',P+_Z*.27,(w+.9,d+.8,.31),'stone')
    b.box('tile floor',P+_Z*.44,(w+.35,d+.29,.07),'linen')
    # Intentionally open front, not glass or a closed plane painted as a door.
    b.box('back wall',P+_Y*(dy-.16)+_Z*3.83,(w,.32,7.2),'ivory')
    for s in (-1,1):
        xx=x+s*(wx-.2)
        b.box('masonry returns',(xx,y,1.19),(.4,d,1.73),'cream')
        b.box('eave beam',(xx,y,6.87),(.47,d,.99),'jade')
        for j in range(5):
            yy=y-dy+j*d/4
            b.box('side pilasters',(xx,yy,3.98),(.52,.39,6.77),'ivory')
            if j<4:
                b.box('side windows',(xx,yy+d/8,4.24),(.15,d/4-.3,4.54),'glass')
                b.box('muntins',(xx+s*.14,yy+d/8,4.24),(.12,.1,4.44),'copper')
        for j in range(4):
            q=P+_X*(wx*s)+_Y*(-dy+d*j/3)+_Z*.48
            b.disk('porch column',q+_Z*3.49,.29,6.94,accent,8,.23)
    for j in range(7):
        xx=x-wx+w*j/6
        b.disk('terrace column',(xx,y-dy,3.81),.22,6.99,'ink',10)
        b.disk('column shoe',(xx,y-dy,.79),.4,.64,'brass',10,.32)
        b.bar('awning bracket',(xx,y-dy,4.65),(xx,y-dy-2.05,5.92),.105,'gold',7)
    b.box('name',(x,y-dy-.16,7.04),(w+.27,.53,1.67),accent)
    for j in range(18):
        lo=x-wx+w*j/18;hi=x-wx+w*(j+1)/18
        co='linen' if j%2 else ('coral' if coffee else 'mint')
        b.facet('awning',co,[(lo,y-dy-2.55,5.61),(hi,y-dy-2.55,5.61),
                       (hi,y-dy-.26,6.38),(lo,y-dy-.26,6.38)],.14)
        b.box('valance',((hi+lo)/2,y-dy-2.49,5.36),(hi-lo,.17,.49),co)
    label(title+' | name','M I S T R A L   /   C A F E' if coffee else 'F I R S T   A I D    /   I N F O',
          (x,y-dy-.46,7.03),1.12,'cream',c)
    for j in range(5):
        xx=x-wx*.79+j*wx*.395
        b.bar('pendants',(xx,y-1.54,5.22),(xx,y-1.54,7.54),.045,'brass',6)
        b.disk('pendants',(xx,y-1.54,5.06),.51,.67,'light',12,.26)
    if coffee:
        b.box('serving counter',(x,y-3.46,1.27),(w*.81,1.65,1.63),'darkwood')
        b.box('worktop',(x,y-3.46,2.11),(w*.84,1.89,.21),'cream')
        for j in range(26):b.box('fluting',(x-w*.39+j*w*.03,y-4.32,1.39),(.14,.11,1.36),'lightwood')
        for j in range(4):
            xx=x+(j-1.5)*w*.204
            b.box('wall menu',(xx,y+dy-.42,4.81),(w*.18,.12,2.38),'deep_jade')
            for k in range(4):
                b.box('gilded menu strokes',(xx,y+dy-.51,4.21+k*.39),(w*(.084+.045*sin(k+j)**2),.04,.057),'gold')
            b.box('espresso machine',(xx,y+.95,1.66),(2,1.58,2.35),'copper')
            b.box('espresso spout',(xx,y+.01,2.13),(1.21,.38,.26),'ink')
            for k in (-1,0,1):
                b.disk('cups',(xx+k*.39,y-3.59,2.42),.13,.36,'white',10,.19)
        for i in range(5):
            xx=x-11+i*5.44
            b.disk('cafe table',(xx,y-dy-5.7,1.43),1.22,.17,'lightwood',18)
            b.disk('cafe table',(xx,y-dy-5.7,.84),.15,1.16,'ink',9)
            for s in (-1,1):
                b.disk('cafe stool',(xx+s*1.72,y-dy-5.7,.54),.52,.68,accent,12,.41)
        for i in (-1,1):
            p=P+_X*(i*10.88)-_Y*(dy+5.7)
            b.bar('parasol staff',p,p+_Z*5.14,.11,'brass',9)
            _ribbon(b,p,.18,3.61,5.26,3.74,('linen','coral'),14)
    else:
        # Consultation cubicles have couches, privacy dividers and supply trolleys.
        for i in range(4):
            xx=x-wx*.77+i*wx*.51
            b.box('exam couch',(xx,y+2.66,.99),(2.23,4.46,1.16),'teal')
            b.box('exam mattress',(xx,y+2.66,1.65),(2.02,4.21,.2),'cream')
            b.box('pillow',(xx,y+4.19,1.88),(1.72,.96,.28),'white')
            b.box('side trolley',(xx+2.09,y+2.9,.99),(1.04,1.26,1.25),'ivory')
            b.box('monitor',(xx+2.09,y+2.9,2.04),(.94,.25,.75),'deep_jade')
            if i<3:b.box('privacy partitions',(xx+wx*.248,y+3.11,2.24),(.16,6.32,3.58),'mint')
        b.box('reception desk',(x-8.3,y-4.55,1.16),(8.11,1.72,1.57),'jade')
        b.box('reception worktop',(x-8.3,y-4.55,2.0),(8.34,1.94,.14),'cream')
        for i in range(5):bench('Infirmary waiting seat',x+1.4+2.75*i,y-3.34,.47,c)
        for w1,h1 in ((2.38,.71),(.71,2.38)):
            b.box('pharmacy cross',(x+wx*.73,y-dy-.51,7.04),(w1,.15,h1),'light')
    _steps(b,x,y-dy-1.38,.18,w*.45,1.12,.28,2)
    b.bake()
    b=_Parts(c,'ROOF_'+title)
    # A tiered hipped roof, with copper ridge and curved finials.
    for j in range(2):
        wx1=wx+1.17-j*2.7; dy1=dy+1.11-j*2.7
        z=7.81+j*2.01; z1=z+2.08
        for i in range(4):
            q=lambda ax,ay,h:[P+Vector((sx*ax,sy*ay,h)) for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
            qa=q(wx1,dy1,z);qb=q(wx1-3.26,dy1-3.26,z1)
            k=(i+1)%4
            b.facet('hipped canopy','roof' if coffee else 'deep_jade',[qa[i],qa[k],qb[k],qb[i]],.22)
            b.bar('roof rolls',qa[i],qb[i],.22,'copper',9)
            b.bar('brass eave',qa[i],qa[k],.156,'brass',9)
            for j2 in range(1,11):
                b.bar('roof seams',qa[i].lerp(qa[k],j2/11),qb[i].lerp(qb[k],j2/11),.056,'mint',6)
    b.box('ridge lantern',(x,y,11.9),(2*(wx1-3.12),2*(dy1-3.12),.49),'glass')
    b.box('ridge cap',(x,y,12.26),(2*(wx1-2.95),.44,.35),'brass')
    b.bake()

def _services():
    c=_asset('mistral','岚味咖啡 · 飞车主题餐亭','service',151,186,
        '敞口咖啡柜台、杯具、机器、价目板、吊灯和遮阳伞下的桌椅，分离式坡屋顶。')
    _pavilion(c,151,186,30,17,True)
    c=_asset('aid','松石驿 · 急救与咨询站','service',390,187,
        '急救接待、候诊椅、分隔诊床和器械台。独立屋面便于观察室内。')
    _pavilion(c,390,187,34,18,False)

# ------------------- THE WATERFALL AND PROMENADES ---------------------
def _falls():
    c=_asset('jade-falls','翡翠隘口 · 雾瀑与山池','scenery',337,266,
        '过山车升坡与翻环之间的断崖水帘，前方设临水观景栈桥。')
    P=Vector((337,266,0));b=_Parts(c,'Jade Falls')
    rng=random.Random(7721)
    # Gently irregular concentric shoreline. Each band is a separate surface.
    def edge(t):
        r=1+.058*cos(t*3+.16)+.043*sin(t*6+1)+.02*cos(9*t)
        return Vector((39*r*cos(t),23*r*sin(t),0))
    for j in range(72):
        a=edge(j*_tau/72);d=edge((j+1)*_tau/72)
        b.facet('pool','water_deep',[P+_Z*.24,P+a*.85+_Z*.24,P+d*.85+_Z*.24],.15)
        for r0,r1,m,h in ((.85,1.,'water',.24),(1.,1.03,'sand',.35),(1.03,1.09,'grass_dark',.21)):
            b.facet('shore',m,[P+a*r0+_Z*h,P+a*r1+_Z*h,P+d*r1+_Z*h,P+d*r0+_Z*h],.16)
        if j%2==0:
            p=P+a*1.035
            ico('Jade Falls | water-worn stone',p+_Z*.41,(rng.uniform(.7,2.1),rng.uniform(.8,1.8),rng.uniform(.63,1.31)),rng.choice(('slate','stone','limestone')),c,1)
    # Irregular, tapering, striated basalt shards keep recognisable angular silhouettes.
    for i in range(28):
        x=-21+i*1.65;y=12+3.9*cos(i*.79)+rng.uniform(-1,1)
        ht=(23+9*sin(i*.56)+rng.uniform(-4,4))*(1-.61*abs(x)/24)
        u=P+Vector((x,y,0))
        r=rng.uniform(2.4,4.8); off=Vector((rng.uniform(-1.7,1.7),1.44,ht))
        for j,(h0,h1) in enumerate(((0,.68),(.68,.93),(.93,1.0))):
            A=u+off*h0;B=u+off*h1
            b.bar('columnar cliff',A,B,r*(1-.48*h0),
                  (('slate','stone','grass_dark') if i%3 else ('deep_jade','slate','stone'))[j],
                  7,r*(1-.48*h1) if j<2 else .26*r)
        for k in range(2):
            ico('Jade Falls | cliff foliage',u+off*.67+Vector((rng.uniform(-1.6,1.6),-1.61,k*.73)),
                (1.7,1.48,1.51),'leaf_light' if i%2 else 'leaf',c,1)
    for i in range(14):
        x=-9.1+i*1.32;h=17+.49*sin(i*2.17)
        v=P+Vector((x,6.69,h))
        # Flowing sheets are not vertical planes; fan them forward towards the pond.
        left=[];right=[]
        for j in range(11):
            t=j/10
            q=v+Vector((.19*sin(t*8+i),-6.34*t-.13*cos(i+3*t),-h*t*t+.29))
            left.append(q-_X*.71);right.append(q+_X*.71)
        for j in range(10):
            b.facet('falling silk','glass' if i%3 else 'mint',[left[j],left[j+1],right[j+1],right[j]],.11)
        b.rail('water threads',left,.05 if i%2 else .09,'white',6)
        ico('Jade Falls | seafoam',left[-1]+_Z*.17,(1.51,1.49,.46),'cream' if i%3 else 'mint',c,2)
    for r in (4,7.8,11,15):
        b.rail('ripples',_arc(P+_Z*.27,r,-2.8,-.25,28),.049,'mint',6)
    # An independent pier entered from the peripheral path on the east side.
    b.box('jetty',(391.5,260,.98),(24.1,6.16,.51),'wood')
    for j in range(33):
        b.box('jetty planks',(379.75+j*.73,260,1.275),(.69,6,.1),'lightwood')
    for yy in (257.16,262.84):
        for x in range(380,404,4):b.disk('jetty piers',(x,yy,.66),.31,1.41,'deep_jade',9)
    b.bal('jetty parapet',[(403,257.04,1.32),(379.57,257.04,1.32),(379.57,262.96,1.32),(403,262.96,1.32)])
    _steps(b,406.13,260,.18,6.08,2.62,1.14,7,-_X)
    b.bake()

def _streets(F):
    c=_asset('boulevards','浮岚机械山 · 星针大道与林荫路','scenery',272,157,
        '南门对接浮光大道，西门接中央花园。主路宽十六米，外围十二米环路连接北岸步道与区内各入口。')
    b=_Parts(c,'Ridge Gardens');rng=random.Random(170331)
    def road(x1,x2,y1,y2,h=.18,m='pave'):
        b.box('promenades',((x1+x2)/2,(y1+y2)/2,h-.045),(x2-x1,y2-y1,.09),m)
    road(110,440,149,165,.196)
    road(264,280,65,211,.184)
    road(110,122,105,339.55,.164)
    road(110,126,99,111,.177);road(110,125,276,288,.173)
    road(110,440,205,217,.167)
    road(426,438,157,339.55,.17)
    road(110,438,327.55,339.55,.184)
    road(281,293,329,340,.177)
    road(405,427,254,266,.169)
    # Extra aprons and alleys between pavilions, all distinct from the rides' own decks.
    for x0,x1 in ((123,183),(188,255),(288,346),(357,418)):
        road(x0,x1,164.7,205,.151,'sandstone')
    for x0,x1 in ((132,160),(207,229),(305,329),(381,405)):
        road(x0,x1,124.9 if x0==132 else 137.2,149.3,.161,'limestone')
    for x in (180,251,347,418):road(x-6,x+6,164.8,205,.159)
    for x in (132,161,195,232,296,335,373,415):
        road(x-1.6,x+1.6,149.32,164.64,.201,'stone')
    for x in range(118,437,9):
        for y in (150.04,163.96):
            b.box('ceramic verge',(x,y,.213),(8.65,.46,.035),'cream')
    for y in range(70,206,9):
        for x in (265.04,278.96):
            b.box('ceramic verge',(x,y,.209),(.44,8.49,.035),'cream')
    for x,y,r in ((272,157,10.5),(272,80,6.1),(116,157,5.1),(432,157,5.1)):
        q=Vector((x,y,.236))
        b.disk('compass roundel',q,r,.045,'limestone',48)
        b.band('compass border',q+_Z*.031,r-.76,r-.23,0,_tau,'deep_jade',.029,48)
        _star(b,q+_Z*.049,r*.77,12,'copper')
    # An overhead astrolabe marks the southern approach while keeping the ground open.
    for x in (260,284):
        b.disk('gateway pier',(x,75,4.12),1.13,8.13,'ivory',12,.87)
        b.disk('gateway shoe',(x,75,.94),1.66,1.77,'jade',12,1.33)
        b.disk('gateway capital',(x,75,8.18),1.13,.91,'brass',12,1.52)
        b.disk('gateway flame',(x,75,9.54),.63,2.14,'light',8,.14)
    for yy in (74.1,75.9):
        pts=[Vector((272+12*cos(i*pi/30),yy,8.38+6.56*sin(i*pi/30))) for i in range(31)]
        b.rail('entry arch',pts,.29,'deep_jade',9)
        b.rail('entry edging',[p+_Z*.59 for p in pts],.14,'brass',8)
    for i in range(21):
        a=i*pi/20
        b.bar('entry ribs',(272+12*cos(a),74.06,8.38+6.56*sin(a)),(272+12*cos(a),75.94,8.38+6.56*sin(a)),.12,'brass')
    b.box('enamel sign',(272,75,12.78),(13.51,.57,1.73),'deep_jade')
    label('Ridge | entry lettering','T H R I L L   R I D G E',(272,74.69,12.76),.932,'cream',c)
    b.rail('entry dial',_arc((272,74.68,16.76),2.09,0,_tau,40,_X,_Z),.16,'brass',8)
    b.bar('entry needle',(270.66,74.68,15.23),(273.74,74.68,18.79),.17,'copper',8)
    # Some workaday details that reveal themselves on the pedestrian approach.
    for x in (127,165,187,241,295,346,365,419):
        for y in (148,166):
            lamp('Ridge | campus lantern',x,y,.12,c,5.36)
            bench('Ridge | resting bench',x+2.73,y,.12,c,0 if y==166 else pi)
    for x in (262,282):
        for y in range(89,144,14):
            lamp('Ridge | boulevard light',x,y,.12,c,5.93)
    for x in (113.5,435):
        for y in range(181,332,27):lamp('Ridge | perimeter light',x,y,.12,c,4.73)
    for i in range(4):
        x=(146,218,317,393)[i]
        for side in (-1,1):
            a=x+side*13.8
            b.disk('queue standards',(a,145.8,2.1),.17,4,'deep_jade',8)
            b.box('ticket plates',(a,145.8,3.79),(2.16,.25,1.57),'copper')
            b.box('ticket plates',(a,145.64,3.79),(1.97,.09,1.38),'jade')
            label('Ridge | number','0'+str(i+1),(a,145.57,3.79),.99,'cream',c)
    b.bake()
    # Exclusion zones keep the walkable avenues, the track and the entrances clear.
    for x in (129,160,176,192,241,258,284,305,343,361,410,421):
        for y in (146.29,167.36):
            if (x in (129,160) and y<157) or (x in (241,192) and y>157):continue
            tree('Ridge | avenue plane',154 if x==160 else x,y,.02,rng.uniform(6.44,9.45),c,rng.choice([1,0,0,3]))
    for x in (176,184,252,259,285,290,352,360,421,430):
        for y in range(72,144,13):
            xx=x+rng.uniform(-1.15,1.15);yy=y+rng.uniform(-2,2)
            if any(hypot(xx-cx,yy-cy)<r+2.8 for cx,cy,r in ((146,105,22),(218,108,33),(317,107,31),(393,108,32))):continue
            tree('Ridge | sculpted orchard',xx,yy,.03,rng.uniform(5.8,9.69),c,rng.choice([0,1,2,3]))
    for x in range(119,437,11):
        if 252<x<294:continue
        tree('Ridge | boundary willow',x,69.3+rng.uniform(-.6,.6),0,rng.uniform(6.1,8.45),c,rng.choice([0,1,2]))
    # A band of trees against the lower half of each support ties the engineering
    # to the landscape without obscuring the high loop or the two trains.
    for xx in range(127,424,8):
        for yy in range(226,323,8):
            x=xx+rng.uniform(-2.4,2.4);y=yy+rng.uniform(-2.2,2.2)
            if rng.random()<.24 or ((x-337)/45)**2+((y-266)/28)**2<1 or (x>372 and 251<y<269):continue
            if (190<x<254 and y<234) or (305<x<372 and y>293):continue
            h=rng.uniform(5.13,11.26)
            if any((p.x-x)**2+(p.y-y)**2<4.6**2 and p.z<h+4 for p,_,_,_,_,_ in F[::3]):continue
            if rng.random()<.28:
                for j in range(2):
                    ico('Ridge | bank shrubs',(x+j*1.56,y+j*.33,.87),(1.69,1.15,1.23),
                        rng.choice(['grass_dark','flower','leaf','leaf_light']),c,1)
            elif rng.random()<.24:
                cyl('Ridge | fir trunk',(x,y,h*.19),.28,h*.38,'wood',c,8)
                for j in range(3):
                    cone('Ridge | fir spire',(x,y,h*(.4+j*.21)),h*(.28-.048*j),.085,h*.52,
                        ('grass_dark','jade','leaf')[j],c,9)
            else:
                tree('Ridge | gorge orchard',x,y,0,h,c,rng.choice((0,0,0,1,1,2,3)))

def build():
    F=_coaster()
    _station()
    _drop()
    _pendulum()
    _flyer()
    _spinner()
    _motorhall()
    _lookout()
    _services()
    _falls()
    _streets(F)
