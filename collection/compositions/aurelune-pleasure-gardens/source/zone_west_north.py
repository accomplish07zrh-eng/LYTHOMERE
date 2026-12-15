"""雾栖岛 · 天工北街 / LYTHOMERE · The Makers of Wind and Glass.

Original geometry authored in metres. +Y north. Each room and prop has a distinct
asset-space datum. Hide ROOF_* to inspect five fitted interiors. Motion is
optional and installed separately by motion_west_north, without dependencies
on other collections or script execution during playback.
"""
from park_common import *
from zone_central import (_Part as P,_angles as ang,_xy as xy,_clock,_guard,_bench,
                          _lamp,_plant,_crown,_rosette,_table,_sign,_col)
from math import hypot,atan2,sqrt,exp
from random import Random
import json
T=2*pi
G=.30
Z='west-north'
def _palette():
    for k,v,met,rough,light in [('honey','#FF9A4C',.12,.23,3.1),('cranberry','#993F4A',.07,.43,0),
        ('petrol','#19636A',.39,.31,0),('azurite','#274860',.22,.36,0),('linen','#F3D292',.06,.54,0),
        ('silver','#CCD6DD',.985,.046,0),('syrup','#8C5140',.02,.51,0),('pearl','#C6F5F7',.2,.28,1.87),
        ('fern','#345954',.04,.67,0),('haze','#64A798',.14,.30,0),('plum','#564362',.08,.44,0)]:
        mat('wn_'+k,v,metallic=met,roughness=rough,emission=light)
    for k,v,a in [('ice','#8AC3C7',.24),('bottle','#377E7D',.57),('amber','#EA9A58',.6),('transom','#7DACB7',.47)]:
        m=mat('wn_'+k,v,metallic=.13,roughness=.19)
        m.diffuse_color=(*rgb(v),a)
        m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=a
        if hasattr(m,'surface_render_method'):m.surface_render_method='DITHERED'

class Site:
    def __init__(self,slug,title,kind,x,y,desc,a=0):
        self.x=x;self.y=y;self.a=a;self.id=slug
        self.c=asset(Z,'wisp-'+slug,title,kind,(x,y,0),desc)
        self.c['bearing_deg']=math.degrees(a)
    def W(self,u=0,v=0,z=0):
        return (self.x+u*cos(self.a)-v*sin(self.a),self.y+u*sin(self.a)+v*cos(self.a),z)
    def put(self,p,name,x=0,y=0,z=0,a=0,c=None):
        p.put(self.c if c is None else c,name,self.W(x,y,z),self.a+a)
    def prop(self,slug,title,xyz,desc):
        c=asset(Z,'wisp-prop-'+slug,title,'prop',self.W(*xyz),desc)
        c['host_asset_id']=self.c['asset_id'];c['mount']='contact plane / metres'
        c['bearing_deg']=math.degrees(self.a);c['prop_type']=slug
        c['prop_category']={'post':'postal','arcade':'food-service','diorama':'diorama','kiln':'glasscraft','mirrors':'admission','sky-cycles':'cycling','heron':'interpretation','cloud-lift':'observation'}[self.id]
        return c
    def front(self,d,w,eye,look,z=G):
        c=self.c
        c['entry_x'],c['entry_y'],c['entry_z']=self.W(0,-d,z)
        c['entry_dir']='N';c['entry_width']=float(w)
        c['camera_xyz']=list(self.W(*eye));c['look_at']=list(self.W(*look))
        c['lens_mm']=26.
        # A straight, level portal landing even where the street curves past a door.
        p=P()
        p.B('limestone',0,-d-5.5,.12,11.1,12.15,.224)
        for s in (-1,1):
            p.B('copper',s*4.88,-d-5.5,.236,.094,12,.012)
            p.B('jade',s*5.17,-d-5.5,.236,.31,12,.012)
        for i in range(1,9):p.B('sandstone',0,-d-1.27*i,.236,9.63,.04,.012)
        p.B('cream',0,-d-.4,.248,8.1,1.04,.05)
        self.put(p,'WN | Brass threshold landing')
    def sign(self,text,x,y,z,w,h=1.6,a=0):
        p=P();p.B('brass',0,0,0,w,.23,h)
        p.B('ink',0,-.125,0,w-.16,.083,h-.16)
        for s in (-1,1):p.star('gold',s*(w/2-.48),-.193,0,min(.29,h*.25),4,plane='Y',depth=.05)
        self.put(p,'WN | Faience marquee',x,y,z,a)
        _sign(self.c,text,*self.W(x+.176*sin(a),y-.176*cos(a),z),min(.74*h,(w-1.7)/(.794*len(text))),self.a+a)
    def light(self,name,x,y,z,w,power,colour=(1,.83,.63)):
        d=bpy.data.lights.new('INTERIOR_LIGHT_WN_'+self.id+'_'+name,'AREA');d.energy=power;d.size=w;d.color=colour
        d.shape='DISK';link(d.name,d,self.c,self.W(x,y,z))
    def hall(self,w,d,h,theme,through=False):
        """Braced brick-pier skeleton with true windows and a double-height portal."""
        p=P();q=P();W=w/2;D=d/2
        p.B('sandstone',0,0,.13,w+2.1,d+1.8,.24)
        p.B('cream',0,0,.26,w+.28,d+.32,.08)
        for j in range(-int(D/1.4),int(D/1.4)+1):p.B('sandstone',0,j*1.4,G+.004,w-.14,.028,.008)
        for s in (-1,1):
            for x in (s*(W-.94),s*(W-1.34)):p.B(theme,x,0,G+.004,.16,d-.45,.01)
            for v in (s*(D-.98),s*(D-1.41)):p.B(theme,0,v,G+.006,w-2,.14,.01)
        for k,(ww,dd,theta) in enumerate(((W,D,0),(D,W,pi/2),(W,D,pi),(D,W,1.5*pi))):
            wall=P();opening=(k==0 or (k==2 and through))
            spans=[(-ww,-3.35),(3.35,ww)] if opening else [(-ww,ww)]
            for A,B in spans:
                n=max(1,round((B-A)/4.68))
                for j in range(n):
                    x=A+(B-A)*(j+.5)/n;u=(B-A)/n
                    wall.B('ivory',x,-dd,.946,u,.4,1.3)
                    wall.B('stone',x,-dd,.558,u,.55,.49)
                    wall.B('wn_ice',x,-dd,(h+1.46)/2,u-.14,.05,h-1.46)
                    for dz,m,r in ((1.63,'brass',.18),(h*.61,'wood',.13),(h-1.15,theme,.18)):
                        wall.B(m,x,-dd,dz,u,.26,r)
                    for f in (-1,0,1):
                        wall.B(theme,x+f*.251*u,-dd,(h+1.58)/2,.087,.166,h-1.57)
                    wall.arch('brass',x,-dd-.143,h-1.16,u*.435,.96,.076,.103,9)
                for j in range(n+1):
                    x=A+(B-A)*j/n
                    if j==n and not(opening and B<0):continue
                    wall.B('ivory',x,-dd,(h+.29)/2,.52,.64,h-.29)
                    wall.B(theme,x,-dd-.336,h*.48,.203,.15,h*.72)
                    for dz,r in ((1,.58),(h-1.17,.78),(h-.3,.85)):wall.B('sandstone',x,-dd,dz,r,r,.21)
            wall.B(theme,0,-dd,h-.26,2*ww+.66,.88,.53)
            wall.B('brass',0,-dd,h-.57,2*ww+.87,1,.14)
            if opening:
                for s in (-1,1):
                    _col(wall,s*3.53,-dd-.44,.29,h-.37,.46)
                    wall.B('brass',s*3.04,-dd-.3,2.37,.2,.66,4.14)
                    wall.orb('light',s*3.62,-dd-1.04,3.75,.365,.345,.62)
                    _plant(wall,s*6.1,-dd-1.54,G,1.14,1 if s<0 else 0)
                wall.arch(theme,0,-dd-.34,4.38,2.93,1.57,.4,.62)
                for r in (2.94,3.328):wall.arch('gold',0,-dd-.67,4.39,r,r-1.36,.062,.14,17)
                wall.B('wn_transom',0,-dd,(h+6.08)*.5,6.61,.1,h-6.08)
            self.put(wall,'WN | Masonry reveals and mullions',a=theta)
        for s in (-1,1):
            for v in (-D*.54,D*.54):
                x=s*W*.56
                q.P('copper',(x,v,h+.44),(x,v,h-1.77),.064)
                q.prof('brass',x,v,[(h-2.31,.75),(h-2.18,.74),(h-1.94,.33),(h-1.73,.13)],12)
                q.orb('light',x,v,h-2.33,.44,.44,.26,9,4)
                self.light('pool',x,v,h-2.59,min(W,D)*.67,1030)
        self.put(p,'WN | Brass inlaid floor')
        self.put(q,'ROOF_WN | Pendant lamps')
        self.c['cutaway']='Hide ROOF_* overhead panels; preserve separate host props.'
    def hips(self,w,d,h,colour,mode=0):
        p=P()
        p.roof('brass',0,0,[(h-.12,w+2.1,d+2.1),(h+.26,w+2.52,d+2.52)])
        levels=[(h+.25,w+2.52,d+2.52),(h+.61,w+2.48,d+2.48),(h+1.24,w+.5,d+.5),(h+5.1,w*.68,d*.52),(h+5.5,w*.67,d*.5)]
        p.roof(colour,0,0,levels)
        for s in (-1,1):
            for i in range(13):
                u=-.5+i/12
                p.pipe('copper',[(u*W,s*D/2,z+.046) for z,W,D in levels[1:]],.055,5)
                if 0<i<12:p.pipe('copper',[(s*W/2,u*D,z+.047) for z,W,D in levels[1:]],.055,5)
        p.B('brass',0,0,h+5.62,w*.7,d*.53,.29)
        if mode==0:
            p.B('wn_transom',0,0,h+6.61,w*.66,d*.47,1.77)
            for s in (-1,1):
                for j in range(-5,6):p.B('cream',j*w*.065,s*d*.235,h+6.61,.178,.178,1.79)
            p.roof('deep_jade',0,0,[(h+7.38,w*.71,d*.53),(h+7.78,w*.73,d*.54),(h+10.9,w*.31,.25)])
            p.B('gold',0,0,h+10.95,w*.34,.31,.19)
        self.put(p,'ROOF_WN | Storm hips and copper battens')

def _desk(p,x,y,z,w,d,h,m='wood'):
    p.B(m,x,y,z+h-.066,w,d,.132)
    p.B('brass',x,y,z+h-.155,w-.06,d-.06,.048)
    for s in (-1,1):
        for t in (-1,1):
            u=x+s*(w/2-.136);v=y+t*(d/2-.136)
            p.B('darkwood',u,v,z+h*.45,.128,.128,h*.9)
            p.B('copper',u,v,z+.08,.16,.16,.16)
def _stool(p,x,y,z,m='jade'):
    p.C('ink',x,y,z+.079,.245,.158,10,.177)
    p.C('copper',x,y,z+.271,.061,.32,8)
    p.C(m,x,y,z+.48,.261,.116,12)
def _vase(p,x,y,z,r,m):
    p.prof(m,x,y,[(z,r*.63),(z+r*.3,r*.7),(z+r*.81,r),(z+r*1.39,r*.88),
                 (z+r*1.67,r*.49),(z+r*2.27,r*.41),(z+r*2.36,r*.56),(z+r*2.55,r*.54),
                 (z+r*2.56,r*.39),(z+r*1.73,r*.315)],12,caps=False)
    p.R('gold',x,y,z+r*1.42,r*.86,r*.05,12)
def _mech(p,x,y,z,r,teeth,m='brass'):
    p.R(m,x,y,z,r*.93,r*.075,teeth,'Y')
    p.P('brass',(x,y-.21*r,z),(x,y+.21*r,z),.18*r,10)
    for j,t in enumerate(ang(teeth)):
        u=cos(t);v=sin(t)
        if j%(teeth//6)==0:p.P(m,(x,y,z),(x+.92*r*u,y,z+.92*r*v),.064*r,5)
        p.P(m,(x+.93*r*u,y,z+.93*r*v),(x+1.052*r*u,y,z+1.052*r*v),.078*r,6)



def _maze():
    """Every traversable edge is recovered from a seeded spanning tree.
    The removable roof is a cluster of mirror prisms, not a closed box.
    """
    s=Site('mirrors','万花寻径 · 七曜镜宫','experience',-778,137,
           '49 格光学镜迷宫；双面银镜、切面玻璃屋顶、黄铜星点引路，南入北出。')
    s.front(21,5.82,(0,-19.8,1.62),(1.45,-13.6,2.3))
    N=7;D=6;W=N*D/2
    def graph(seed):
        r=Random(seed);n=(3,0);q=[n];seen={n:None};openings=set()
        while q:
            x,y=m=q[-1]
            opts=[k for k in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)) if 0<=k[0]<N and 0<=k[1]<N and k not in seen]
            if not opts:q.pop();continue
            n=r.choice(opts);seen[n]=m;openings.add(frozenset((m,n)));q.append(n)
        k=(3,N-1);solution=[]
        while k is not None:solution.append(k);k=seen[k]
        return openings,solution[::-1]
    openings,solution=max((graph(i) for i in range(54,88)),key=lambda g:len(g[1]))
    path=[(0,-W)]+[((i+.5)*D-W,(j+.5)*D-W) for i,j in solution]+[(0,W)]
    s.c['solution_world_xy']=json.dumps([s.W(x,y)[:2] for x,y in path])
    s.c['maze_size']='7x7';s.c['cell_m']=6.;s.c['solution_cells']=len(solution)
    p=P();q=P();m=P()
    p.B('slate',0,0,.134,43.65,43.65,.248)
    p.B('wn_azurite',0,0,.276,42.72,42.72,.048)
    for j in range(N):
        for i in range(N):
            x=(i+.5)*D-W;y=(j+.5)*D-W
            p.B('ink' if (i+j)%2 else 'deep_jade',x,y,G+.004,5.82,5.82,.008)
            p.star('brass',x,y,G+.014,.54,6,pi/6,depth=.005)
    for (x,y),(u,v) in zip(path,path[1:]):
        for i in range(int(hypot(x-u,y-v)/.75)):
            t=i*.75/hypot(x-u,y-v)
            p.C('light' if i%4==0 else 'copper',x+(u-x)*t,y+(v-y)*t,.325,.062,.016,6)
    for side in (0,1):
        for i in range(N):
            for j in range(N+1):
                edge=((i,j-1),(i,j)) if not side else ((j-1,i),(j,i))
                if frozenset(edge) in openings or (not side and i==N//2 and j in (0,N)):continue
                x=(i+.5)*D-W;y=j*D-W
                if side:x,y=y,x
                a=side*pi/2;dx=cos(a);dy=sin(a)
                perimeter=j in (0,N)
                for z,h,w,d,M in [(.66,.72,6,.38,'wn_plum'),(2.79,3.56,5.82,.143,'wn_silver'),
                      (4.615,.134,6,.27,'brass'),(5.25,1.15,5.78,.137,'wn_transom'),
                      (5.87,.15,6,.33,'gold'),(6.32,.8,6,.34,'wn_azurite')]:
                    p.B(M,x,y,z,w,d,h,a)
                for t in (-1.5,0,1.5):
                    p.B('gold',x+t*dx,y+t*dy,2.84,.037,.169,3.79,a)
                    p.B('wn_pearl',x+t*dx,y+t*dy,5.21,.064,.171,1.13,a)
                if perimeter:
                    co=-1 if ((j==0)^bool(side)) else 1
                    X=x-dy*.19*co;Y=y+dx*.19*co
                    p.B('wn_azurite',X,Y,2.75,5.86,.128,3.75,a)
                    # Jewel-cut gilded diamonds outside, mirrored glass inside.
                    for f in (-1,1):
                        p.pipe('brass',[(X-dy*.1*co,Y+dx*.1*co,1.22),(X+dx*2.22*f-dy*.1*co,Y+dy*2.22*f+dx*.1*co,2.81),
                                        (X-dy*.1*co,Y+dx*.1*co,4.42)],.075,5)
                    p.orb('wn_pearl',X-dy*.21*co,Y+dx*.21*co,2.84,.401,.401,.72,8,4)
    for j in range(N+1):
        for i in range(N+1):
            x=i*D-W;y=j*D-W
            p.C('wn_plum',x,y,3.49,.213,6.45,8)
            for zz in (.73,4.59,6.55):p.C('brass',x,y,zz,.29,.17,8)
            if i in (0,7) and j in (0,7):
                p.C('ivory',x,y,4.3,.873,8.07,8,.76)
                _crown(q,x,y,8.21,1.585,5.55,'wn_plum',8)
    for yy in (-21.,21.):
        p.arch('cream',0,yy,4.2,2.81,1.99,.48,.72,19)
        p.arch('brass',0,yy,4.2,2.96,2.14,.14,.86,19)
        for x in (-3.1,3.1):_col(p,x,yy,.3,4.,.247)
    # Staggered crystalline lantern pavilions, highest over the central rose.
    for j in range(N):
        for i in range(N):
            x=(i+.5)*D-W;y=(j+.5)*D-W
            h=8.4+max(0,5.2-hypot(x,y)*.34)+.65*((i+j)%2)
            q.roof(['wn_transom','wn_plum','wn_azurite','wn_petrol'][(i+j*3)%4],x,y,
                   [(6.58,6.04,6.04),(6.93,5.94,5.94),(h,.31,.31)])
            for u in (-1,1):
                for v in (-1,1):q.P('brass',(x+u*3,y+v*3,6.97),(x,y,h+.12),.058,5)
            q.orb('light',x,y,h+.13,.173,.173,.27,7,4)
            q.C('wn_pearl',x,y,6.515,.68,.14,6)
    for i in (-12,0,12):
        for j in (-12,0,12):s.light('prisms',i,j,5.8,6,345,(.61,.9,1.0))
    s.put(p,'WN | Kaleidoscope turns and true reflections')
    s.put(q,'ROOF_WN | Forty-nine jewel caps')
    s.sign('MIRRORS',0,-21.42,6.92,10.51)
    s.c['cutaway']='Hide ROOF_* to reveal the 49-cell solution.'
    footing=P();footing.C('wn_plum',7.5,-23.71,.126,1.53,.252,6)
    footing.C('brass',7.5,-23.71,.264,1.48,.024,6)
    s.put(footing,'WN | Ticket kiosk pedestal')
    prop=s.prop('prism-ticket','镜宫 · 三棱验票台',(7.5,-23.71,.276),'三棱折光台、分格票槽与双列彩券。')
    m.C('wn_plum',0,0,.44,1.01,.88,6,1.17)
    m.C('gold',0,0,.931,1.2,.11,6);m.C('cream',0,0,1,1.129,.06,6)
    for i in range(4):
        for j in range(8):m.B(('jade','rose','gold','lavender')[i],-.49+.314*i,-.378,1.041+j*.016,.233,.32,.016)
    m.C('wn_ice',0,.229,1.304,.39,.554,3,.32)
    s.put(m,'WN | Ticket prism',7.5,-23.71,.276,c=prop)
    return s

def _vessel(p,x,y,z,m='copper'):
    p.prof(m,x,y,[(z,.28),(z+.06,.43),(z+.45,.45),(z+.62,.28),(z+.665,.26)],12)
    p.prof('brass',x,y,[(z+.64,.289),(z+.7,.242),(z+.79,.055)],12)
    p.orb('darkwood',x,y,z+.84,.065,n=7,rings=4)
    p.pipe('brass',[(x+.31,y,z+.14),(x+.666,y,z+.344),(x+.774,y,z+.577),(x+.877,y,z+.629)],.064,6)
    p.pipe('darkwood',[(x-.34,y,z+.2),(x-.621,y,z+.25),(x-.667,y,z+.54),(x-.33,y,z+.57)],.063,6)

def _market():
    s=Site('arcade','云沸长廊 · 铜壶蒸汽街市','service',-690,126,
           '三联拱铸铁街市，南北通廊。糖果、果茶与热汤档口，铜壶压力管排、餐桌和廊下花槽。',-.106)
    s.front(17,5.85,(.91,-13.21,2.72),(4.16,4.3,3.23))
    s.hall(60,34,8.6,'wn_petrol',True)
    p=P();q=P()
    for x0,w,h in ((-21,18,4.8),(0,24,7.4),(21,18,4.8)):
        for j in range(10):
            y=-18.18+j*4.04
            q.arch('wn_petrol',x0,y,8.62,w/2-.22,h-.2,.39,.33,24)
            if j in (0,9):
                q.arch('gold',x0,y-.16 if not j else y+.16,8.62,w/2-.55,h-.5,.092,.24,24)
                q.raw('wn_transom',[(x0+(w/2-.18)*cos(a),y,8.61+(h-.2)*sin(a)) for a in (pi*k/24 for k in range(25))],[tuple(range(25))])
                for k in range(1,12):
                    t=k*pi/12
                    q.P('brass',(x0,y-.08,8.72),(x0+(w/2-.18)*cos(t),y-.08,8.61+(h-.2)*sin(t)),.08)
        for k in range(24):
            t=k*pi/24;b=(k+1)*pi/24
            def point(t,y):return (x0+(w/2)*cos(t),y,8.64+h*sin(t))
            q.raw('wn_transom' if (k%6 not in (0,5)) else 'wn_petrol',
                [point(t,-18.2),point(t,18.2),point(b,18.2),point(b,-18.2)],[(0,1,2,3)])
            if k%2==0:q.P('brass',point(t,-18.2),point(t,18.2),.07,6)
        q.B('gold',x0,0,8.68+h,.38,37.4,.26)
        for y in (-18.22,18.22):
            q.C('brass',x0,y,h+9.1,.116,1.77,8,.07)
            q.orb('light',x0,y,h+10.04,.295,.295,.388,9,4)
    for a in (-1,1):
        for y in range(-16,17,8):
            x=12*a;_col(p,x,y,G,8.37,.271,'wn_petrol')
            for dz in (7.63,8.54):p.B('copper',x,y,dz,.654,1.157,.14)
        q.B('wn_petrol',12*a,0,8.43,.74,36.79,.57)
        for j in range(4):
            y=-12+j*8
            _bench(p,26.58*a,y,G,a*pi/2)
            _plant(p,26.58*a,y+2.91,G,.915,j)
            for dx in (17.31,22.01):
                _table(p,a*dx,y-1.532,G,a*pi/6,'cream' if (j+(dx>20))%2 else 'coral')
                _table(p,a*dx,y+1.696,G,a*pi/6,'linen' if (j+(dx>20))%2 else 'mint',False)
    s.put(p,'WN | Dining gallery, cast columns')
    s.put(q,'ROOF_WN | Triple train-shed glass vault')
    s.sign('STEAM MARKET',0,-18.58,8.57,18.1,2.02)
    # Six reusable market kiosks, each with its own worktop and merchandise.
    shopNames=['CITRUS','CONFIT','COCOA','BROTH','CIDER','TEA']
    for i in range(6):
        row=i%3;t=i//3;a=-pi/2 if t else pi/2
        x0=(1 if t else -1)*7.72;y0=-10+10*row
        p=P();cloth=('coral','wn_petrol','wn_azurite','terra','jade','gold')[i]
        p.B('wood',0,0,.062,7.82,5.55,.124)
        for j in (-1,1):
            for k in (-1,1):
                p.C('darkwood',j*3.64,k*2.32,1.88,.102,3.71,8)
                p.C('gold',j*3.64,k*2.32,1.32,.135,.13,8)
        for j in range(12):
            X=(j-5.5)*.675
            p.roof(cloth if j%2 else 'linen',X,0,[(3.62,.675,5.93),(3.75,.675,5.92),(4.87,.675,.24)])
            p.P(cloth if j%2 else 'linen',(X,-3,3.55),(X,-2.83,3.55),.328,12)
        p.B('wn_petrol',0,-1.81,.615,7.22,1.21,1.025)
        p.B('lightwood',0,-1.81,1.18,7.48,1.38,.105)
        for j in (-2.62,-.87,.87,2.62):p.B('brass',j,-2.431,.66,1.53,.04,.63);p.B(cloth,j,-2.461,.66,1.42,.04,.52)
        _desk(p,0,1.74,.13,7,.98,.886)
        if i<3:
            for k in range(4):
                X=(k-1.5)*1.7
                p.B('cream',X,-1.797,1.266,1.54,.902,.08)
                for j in range(10):
                    u=X+(j%5-2)*.256;v=-2.03+(j//5)*.388
                    p.orb(['peach','wn_cranberry','wn_syrup','gold','leaf_light','rose'][(k+i*2)%6],
                          u,v,1.436,.126,.153,.146,7,4)
            for j in range(8):_vase(p,-2.99+j*.84,1.77,1.017,.229,('wn_amber','wn_bottle')[j%2])
        else:
            for k in range(4):_vessel(p,(k-1.5)*1.7,-1.84,1.231,'copper' if k%2 else 'wn_petrol')
            for j in range(3):
                X=(j-1)*2.17
                p.prof('copper',X,1.76,[(1.01,.41),(1.24,.48),(1.97,.48),(2.38,.381),(2.48,.14)],14)
                p.C('brass',X,1.76,1.388,.5,.13,14)
                p.pipe('brass',[(X,1.76,2.39),(X,1.76,3.27),(X+.18,1.76,3.49),(X+.4,1.76,3.49)],.079)
            p.P('brass',(-2.17,1.76,3.49),(2.61,1.76,3.49),.095)
        p.B('ink',0,-2.975,2.986,4.825,.133,.74)
        s.put(p,'WN | Open kiosk '+shopNames[i],x0,y0,G,a)
        _sign(s.c,shopNames[i],*s.W(x0+3.067*sin(a),y0,3.292),.568,s.a+a)
    # Independent, reusable boiler and a separate rack of enamel cups.
    for i,(X,m) in enumerate(((-12,'copper'),(12,'wn_petrol'))):
        y=11.85
        p=P()
        if i==0:
            host=s.prop('samovar','蒸汽街市 · 铜壶茶炉',(X,y,G),'竖式铜茶炉、烧水胆、泄汽弯管、两只表盘和三只接茶杯。')
            p.C('darkwood',0,0,.26,1.24,.52,16,.973)
            p.prof(m,0,0,[(.52,.84),(.7,1.01),(1.37,1.12),(2.54,.95),(3.04,.66),(3.16,.45)],24)
            for zz,r in ((.73,1.036),(1.44,1.122),(2.49,1),(3.105,.568)):p.R('brass',0,0,zz,r,.062,24)
            p.pipe('brass',[(0,0,3.12),(0,0,3.77),(.12,0,3.96),(.34,0,4.01),(1.07,0,4),(1.22,0,3.91),(1.27,0,3.65)],.109,9)
            for j in (-1,1):
                _clock(p,j*.348,-.824,2.39,.219)
                p.pipe('darkwood',[(j*.95,0,1.45),(j*1.46,0,1.64),(j*1.51,0,2.23),(j*.95,0,2.44)],.089,8)
            p.B('brass',0,-1.26,.74,1.35,.54,.11)
            for j in (-.4,0,.4):
                p.P('brass',(j,-.93,1.32),(j,-1.453,1.32),.069)
                p.C('brass',j,-1.42,1.226,.073,.18,8)
                p.C('white',j,-1.35,.899,.128,.211,12,.144)
                p.C('wn_syrup',j,-1.35,1.009,.12,.012,12)
        else:
            host=s.prop('cup-rack','蒸汽街市 · 红茶搪瓷杯架',(X,y,G),'杉木榫架、36 只三色带耳搪瓷马克杯和黄铜托盘。')
            for v in (-1,1):p.B('wood',v*1.257,0,1.1,.13,.74,2.2)
            for j in range(6):
                z=.242+.355*j;p.B('wood',0,0,z,2.55,.717,.09)
                for k in range(6):
                    u=(k-2.5)*.377
                    p.C(('white','wn_petrol','coral')[(k+j)%3],u,0,z+.158,.111,.229,12,.116)
                    p.R('brass',u,0,z+.27,.116,.015,12)
                    p.R('brass',u+.123,0,z+.162,.068,.014,9,'Y')
        s.put(p,'WN | Market cabinet',X,y,G,c=host)
    return s


def _post():
    s=Site('post','风笺驿 · 气动邮局','service',-580,128,
           '邮政钟塔、环形送信气道、红铜投递筒、128 格信箱、称量台、写信桌、封蜡印和羽毛笔。',-.237)
    s.front(13,5.85,(2.46,-9.36,1.86),(-1.15,5.79,2.58))
    s.hall(33,26,8.15,'wn_cranberry')
    s.hips(33,26,8.15,'terra',1)
    s.sign('AERIAL POST',0,-13.76,7.23,13.4)
    p=P();q=P()
    # Independent copper clock lantern with an illuminated envelope weather vane.
    p.C('wn_cranberry',0,0,14.21,5.5,1.4,8,a=pi/8)
    p.C('cream',0,0,17.21,4.72,5.6,8,a=pi/8)
    p.C('brass',0,0,19.91,5.09,.49,8,a=pi/8)
    for t in ang(8,pi/8):
        _col(p,*xy(0,0,4.82,t,14.85),4.97,.21,'wn_cranberry')
    for t in ang(4):
        u=P();_clock(u,0,-4.42,17.322,1.593)
        s.put(u,'ROOF_WN | Postal tower clock',a=t)
    _crown(p,0,0,20.2,5.53,8.28,'wn_petrol',8)
    p.C('brass',0,0,29.33,.061,2.18,7)
    p.B('cream',0,-.02,30.21,3.478,.151,1.83)
    p.pipe('wn_cranberry',[(-1.71,-.153,31.1),(0,-.153,30.11),(1.71,-.153,31.1)],.096,6)
    p.orb('wn_cranberry',0,-.22,30.11,.191,.07,.191)
    s.put(p,'ROOF_WN | Air-mail weather vane')
    p=P()
    # The circular glass track carries a capsule in a true horizontal loop.
    R=7.82
    p.R('wn_ice',0,0,5.26,R,.378,96)
    for i,t in enumerate(ang(32)):
        u,v,_=xy(0,0,R,t)
        w=P();w.R('copper',0,0,0,.409,.054,10,'Y')
        s.put(w,'WN | Pressure tube collar',u,v,5.26,t)
        if i%4==0:
            p.P('brass',(u,v,5.65),(u,v,8.17),.054,6)
            p.C('copper',u,v,8.26,.287,.21,8)
    p.R('wn_cranberry',0,0,8.09,R,.18,64)
    for sign in (-1,1):
        x=sign*11.43
        # Mechanical feeder joins the loop from beyond its moving envelope.
        p.pipe('copper',[(x,0,1.4),(x,0,4.34),(x-.08*sign,0,4.82),(x-.46*sign,0,5.19),(x-.82*sign,0,5.26),(sign*8.17,0,5.26)],.312,12)
        p.prof('wn_cranberry',x,0,[(G,.87),(.52,.91),(.611,.794),(1.86,.736),(2.4,.51),(2.52,.34)],16)
        for z,r in ((.64,.823),(1.89,.791),(2.32,.584),(3.81,.336),(4.34,.336)):
            p.C('brass',x,0,z,r,.088,16)
        p.B('ink',x,-.774,1.57,.981,.091,.278)
        p.B('brass',x,-.853,1.39,1.08,.331,.079)
        for j in range(4):p.orb('light' if j==1 else 'jade',x+(j-1.5)*.178,-.767,1.044,.057,.041,.057,6,4)
    # Eight by eight individual drawers on either side. Each gets its own
    # porcelain name card, brass tab and dark finger recess.
    for side in (-1,1):
        x=8.17*side;y=11.49
        p.B('darkwood',x,y,2.639,10.51,1.364,4.679)
        for j in range(8):
            for i in range(8):
                X=x+(i-3.5)*1.248;z=.831+j*.538
                p.B('wood' if j%2 else 'lightwood',X,y-.689,z,1.19,.163,.493)
                p.B('brass',X-.172,y-.782,z,.542,.036,.229)
                p.B('white',X-.172,y-.808,z,.454,.034,.138)
                p.P('ink',(X+.319,y-.779,z),(X+.319,y-.876,z),.073,8)
                p.P('gold',(X+.319,y-.875,z),(X+.319,y-.908,z),.049,8)
        p.B('brass',x,y,4.99,10.74,1.53,.19)
        p.B('wn_cranberry',x,y,5.25,10.57,1.433,.36)
        for j in range(5):
            u=x+side*(j-2)*1.79
            p.B('sandstone',u,y,5.747,1.361,1.09,.647)
            p.B('linen',u+.066,y,5.75,.138,1.095,.662)
        p.B('wn_petrol',x,6.63,.836,8.762,1.711,1.077)
        p.B('wood',x,6.63,1.431,9,1.928,.151)
        for j in range(6):
            u=x+side*(j-2.5)*1.392
            p.B('brass',u,5.753,.881,1.29,.08,.798)
            p.B('wn_petrol',u,5.702,.881,1.18,.056,.72)
        for xx in (-2.1,2.1):
            _stool(p,x+xx,8.29,G,'wn_cranberry')
            _stool(p,x+xx,4.87,G,'linen')
        for k in range(3): # polished brass queue stands with velvet drapes
            u=x+2.66*(k-1)
            p.prof('brass',u,3.002,[(G,.233),(.39,.287),(.49,.061),(1.31,.059),(1.4,.113)],10)
            p.orb('gold',u,3,1.462,.111,n=8,rings=4)
            if k:p.pipe('wn_cranberry',[(u-2.66*j/8,3,1.39-.28*sin(pi*j/8)) for j in range(9)],.039,6)
    _rosette(p,0,0,G+.012,4.46,.19)
    s.put(p,'WN | Brass mail slots and pneumatic ring')
    capsule=P()
    for j,m in enumerate(('wn_cranberry','gold','cream','gold','wn_cranberry')):
        a=(-.555,-.438,-.322,.322,.438,.555)
        capsule.P(m,(R,a[j],0),(R,a[j+1],0),.237 if j not in (0,4) else .191,10)
    s.put(capsule,'WN_PostCarrier',0,0,5.26)
    s.c['capsule_radius']=R
    for j,x in enumerate((-8.44,8.44)):
        for i in range(2):
            y=-8.97+4.4*i
            p=P();_desk(p,x,y,G,6.35,1.69,.919)
            for k in (-1,0,1):
                u=x+k*1.98
                _stool(p,u,y-1.394,G,'wn_cranberry')
                p.B('wn_petrol',u,y,1.233,1.645,1.01,.023)
                p.B('cream',u-.182,y,1.251,.622,.773,.01,.061)
                for ii in range(5):p.B('navy',u-.21,y+.217-.098*ii,1.259,.361-.023*ii,.012,.006,.061)
                p.C('brass',u+.54,y+.18,1.287,.117,.088,8)
                p.C('ink',u+.54,y+.18,1.35,.087,.06,8)
                p.P('cream',(u+.54,y+.18,1.37),(u+.87,y+.14,1.94),.019,5)
                p.raw('white',[(u+.622,y+.164,1.523),(u+.651,y+.164,1.791),(u+.93,y+.144,2.03),
                    (u+.847,y+.164,1.728)],[(0,3,2,1)])
            s.put(p,'WN | Letter-writing station')
    # Centimetre scale service details have their own pivots and metadata.
    for kind,x in [('scale',-6.23),('seal',6.23),('parcels',10.59)]:
        p=P()
        if kind=='scale':
            title='风笺驿 · 铜制台秤';desc='压铸底座、圆刻度盘、回转指针与秤盘。'
            p.B('wn_petrol',0,0,.064,1.01,.724,.128)
            p.C('copper',0,0,.334,.244,.46,12)
            _clock(p,0,-.237,.483,.33)
            p.C('brass',0,0,.81,.071,.54,8)
            p.prof('copper',0,0,[(1.01,.13),(1.082,.634),(1.18,.702),(1.18,.671),(1.091,.13)],16)
        elif kind=='seal':
            title='风笺驿 · 封蜡与信笺';desc='三封独立褶线信笺、红蜡、黄铜印章与木柄。'
            for j,m in enumerate(('cream','linen','white')):
                X=j*.444-.505
                p.B(m,X,0,.014,.393,.688,.028)
                p.pipe('brass',[(X-.184,.327,.033),(X,.046,.033),(X+.184,.327,.033)],.01,5)
                p.C('wn_cranberry',X,.076,.044,.068,.023,9)
            p.C('brass',.82,.023,.044,.133,.088,16)
            p.prof('darkwood',.82,.023,[(.088,.081),(.168,.049),(.276,.094),(.399,.121),(.435,.058)],10)
        else:
            title='风笺驿 · 束线邮包';desc='四只包装盒、十字麻线和独立邮票。'
            for i in range(4):
                u=(i%2-.5)*.91;v=(i//2-.5)*.69;h=.413+.19*sin(i)
                p.B('sandstone',u,v,h*.5,.77,.636,h)
                p.B('cream',u,v,h*.5,.782,.059,h+.011)
                p.B('cream',u,v,h*.5,.053,.647,h+.014)
                p.B('coral',u+.241,v+.143,h+.006,.146,.106,.012)
        prop=s.prop('post-'+kind,title,(x,6.45,1.507),desc)
        s.put(p,'WN | Mail room '+kind,x,6.45,1.507,c=prop)
    for i,(u,v) in enumerate(((-8,-14.73),(8,-14.73))):
        p=P();p.C('ink',0,0,.138,.683,.276,14)
        p.prof('wn_cranberry',0,0,[(.25,.624),(1.762,.578),(1.82,.746),(1.874,.74),(2.012,.558),(2.219,.091)],14)
        p.B('brass',0,-.622,1.487,.876,.139,.285)
        p.B('ink',0,-.696,1.474,.71,.021,.151)
        p.B('cream',0,-.599,.936,.474,.071,.399)
        pedestal=P();pedestal.C('stone',u,v,.137,.96,.274,14)
        s.put(pedestal,'WN | Street box foundation')
        prop=s.prop('street-box','风笺驿 · 街头邮筒',(u,v,.274),'朱红铸铁邮筒、黄铜投递口与浮雕名牌。') if i==0 else s.c
        s.put(p,'WN | Postal dropbox',u,v,.274,c=prop)
    return s

def _kiln():
    s=Site('kiln','融霞作坊 · 玻璃吹制馆','experience',-574,217,
           '双炉、拱形火口、火焰集气烟罩、吹制台、转色样架、成品长柜、玻璃料盘与课桌。',.169)
    s.front(18,5.8,(-1.67,-9.3,2.15),(-5.46,6.11,2.56))
    s.hall(42,36,9.6,'terra')
    s.sign('GLASSWORKS',0,-18.78,8.33,13.79)
    # Sawtooth skylights run across the glass room and leave independent
    # exhaust shafts above the two furnace positions.
    p=P();q=P()
    for j in range(5):
        x=-22.25+8.9*j
        q.raw('wn_petrol',[(x,-19.28,9.58),(x+7.1,-19.28,13.83),(x+7.1,19.28,13.83),(x,19.28,9.58)],[(0,1,2,3)])
        q.raw('wn_transom',[(x+7.1,-19.28,13.83),(x+8.91,-19.28,9.58),(x+8.91,19.28,9.58),(x+7.1,19.28,13.83)],[(0,1,2,3)])
        for k in range(9):
            y=-19.28+38.56*k/8
            q.pipe('brass',[(x,y,9.63),(x+7.1,y,13.92),(x+8.91,y,9.63)],.087,7)
        for y in (-19.28,19.28):
            q.raw('terra',[(x,y,9.58),(x+7.1,y,13.83),(x+8.91,y,9.58)],[(0,2,1) if y<0 else (0,1,2)])
            for k in (-1,1):q.P('gold',(x+7.1,y+.09*k,13.61),(x+7.1,y+.09*k,9.65),.073)
        q.P('gold',(x+7.1,-19.45,13.87),(x+7.1,19.45,13.87),.146,8)
    q.B('brass',0,0,9.53,44.5,38.56,.25)
    for i,xx in enumerate((-8.3,8.3)):
        t=P()
        # Lower fired brick shell, drawn as two jambs and a vaulted arch.
        t.C('stone',0,0,.5,4.08,.40,32)
        t.C('ink',0,0,.749,3.69,.115,24)
        t.B('terra',0,.35,2.04,6.11,4.08,2.55)
        t.B('wn_honey',0,-1.75,1.97,2.94,.15,2.45)
        for a in (-1,1):
            t.B('terra',a*2.186,-2.39,2.06,1.76,1.602,2.62)
            for k in range(5):t.B('sandstone',a*2.186,-3.206,1.024+.512*k,1.77,.046,.049)
        t.B('wn_honey',0,-2.29,.853,2.56,1.46,.102)
        t.B('ink',0,-2.68,.776,2.93,2.41,.131)
        t.arch('terra',0,-2.476,2.265,1.296,1.222,1.74,1.443,24)
        t.arch('brass',0,-3.223,2.276,1.32,1.222,.21,.152,18)
        for a in (-1,1):
            t.B('brass',a*1.42,-3.211,1.558,.177,.126,1.422)
            t.C('ink',a*2.589,-2.14,3.71,.29,2.68,10)
        t.prof('copper',0,-.24,[(3.31,3.406),(4.11,3.331),(4.75,3.11),(5.413,2.01),(5.79,1.14),(9.62,1.04)],20)
        for h,r in ((3.59,3.443),(4.68,3.172),(5.95,1.136),(7.81,1.115)):
            t.C('brass',0,-.24,h,r,.183,20)
        for k in range(8):
            x=(k-3.5)*.306
            t.orb('wn_honey',x,-2.16,1.26,.281,.21,.614+.183*sin(k),9,5)
            t.orb('light',x,-2.34,1.15,.183,.104,.36+.119*cos(k),8,4)
        s.put(t,'WN | Firebrick open kiln',xx,9.29)
        top=24.4+i*3.48
        q.prof('terra',xx,9.05,[(9.56,1.339),(11.49,1.404),(top-1.24,.857),(top-1.13,1.073),(top,1.052),(top,.837),(top-2,.774)],18,caps=False)
        q.C('ink',xx,9.05,top-2.05,.82,.18,18)
        for k in range(6):q.C('brass',xx,9.05,top-1.19-k*2.199,1.14+k*.044,.16,18)
        for j in (-1,1):
            x=xx+j*3.26
            _col(p,x,4.41,G,1.09,.081,'ink')
        _guard(p,[(xx+k*1.179,4.282,G) for k in range(-3,4)],1.16,.068)
        _desk(p,xx,-.25,G,6.84,2.51,.9,'darkwood')
        for k in range(4):
            _stool(p,xx+1.54*(k-1.5),-2.14,G,'terra')
            p.B('ink',xx+1.54*(k-1.5),-.257,1.217,1.37,2.092,.034)
        for j in range(3):
            _desk(p,xx,-11.8+j*3.256,G,7.92,1.37,.83)
            for k in range(4):
                x=xx+(k-1.5)*1.82;y=-11.8+j*3.256
                _stool(p,x,y-.982,G,'wn_petrol')
                p.B('cream',x,y,1.151,1.53,.874,.045)
                _vase(p,x-.39,y,1.177,.128+.086*abs(cos(k+j)),('wn_bottle','wn_amber','wn_transom')[(k+j)%3])
                for r in range(3):p.P('copper',(x+.09,y+.086*r,1.21),(x+.621,y+.086*r,1.21),.017,6)
        for j in range(5):
            x=18.69*(-1 if i==0 else 1);y=-12+6*j
            p.B('wood',x,y,.556,1.49,5.15,.51)
            for k in (-1,1):p.B('copper',x,y+k*2.46,2.067,1.29,.095,3.48)
            for k in range(3):
                z=.838+1.041*k;p.B('lightwood',x,y,z,1.303,4.976,.129)
                for n in range(5):
                    _vase(p,x,y+(n-2)*.918,z+.066,.207+.089*abs(cos(n+k+j)),
                          ('wn_bottle','wn_amber','wn_transom','coral','jade')[(j+n+2*k)%5])
        # Arc of hand blown pendant colours.
        for j in range(9):
            x=(j-4)*1.22+xx;y=1.95;z=4.721+.72*cos(.679*j)
            q.P('brass',(x,y,9.51),(x,y,z+.419),.033,5)
            q.orb(('wn_amber','wn_bottle','wn_pearl','wn_honey','wn_transom')[(i+j)%5],x,y,z,.387,.388,.652,10,6)
            q.C('brass',x,y,z+.58,.178,.161,10)
    s.put(p,'WN | Kiln classroom and gallery')
    s.put(q,'ROOF_WN | Northlight monitors and flues')
    for ii,(type_,title,desc,x) in enumerate([
        ('blowpipe','融霞作坊 · 吹管与玻璃泡','三根有色热玻璃吹管、圆形吹嘴和小支架。',-9.866),
        ('pincers','融霞作坊 · 修型工具','玻璃剪、镊钳、滚杆与木制压板。',-6.742),
        ('frit','融霞作坊 · 玻璃色料盘','十二格托盘，分装四种彩色碎玻璃料。',6.74),
        ('flacons','融霞作坊 · 渐色花器','七件袋口、缩颈、波边与描金口沿的小花器。',9.81)]):
        p=P();prop=s.prop(type_,title,(x,-.254,1.237),desc)
        if ii==0:
            for k in range(3):
                u=(k-1)*.59;p.B('darkwood',u,-.36,.092,.325,.213,.184)
                p.B('darkwood',u,.241,.092,.325,.213,.184)
                p.P('slate',(u,-.999,.225),(u,.72,.225),.052,8)
                p.P('brass',(u,-1.07,.225),(u,-.91,.225),.082,10)
                p.orb(('wn_bottle','wn_amber','wn_honey')[k],u,.784,.225,.154,.284,.164,n=10,rings=6)
        elif ii==1:
            for k in (-1,1):
                p.P('ink',(k*.102,-.455,.048),(k*-.125,.562,.048),.033)
                p.R('copper',k*.139,-.62,.047,.148,.029,12)
                p.pipe('slate',[(.597+k*.117,-.69,.046),(.597+k*.164,.21,.046),(.597+k*.046,.67,.046)],.029)
            p.C('gold',0,.002,.077,.061,.088,8)
            p.B('lightwood',-.58,0,.041,.477,1.26,.082)
            p.P('copper',(-.58,-.93,.145),(-.58,.93,.145),.061)
        elif ii==2:
            p.B('copper',0,0,.036,1.86,1.69,.072)
            for i in range(5):p.B('darkwood',(i-2)*.447,0,.129,.036,1.685,.124)
            for i in range(4):p.B('darkwood',0,(i-1.5)*.536,.129,1.861,.036,.124)
            for i in range(4):
                for j in range(3):
                    for k in range(12):
                        p.B(('wn_bottle','coral','wn_amber','glass')[i],(i-1.5)*.447+.087*(k%4-1.5),(j-1)*.536+(k//4-1)*.13,
                            .106,.084,.102,.072,.3*sin(k+j))
        else:
            for k in range(7):
                _vase(p,.62*cos(k*T/7),.661*sin(k*T/7),0,.182+.041*cos(k),
                      ('wn_bottle','wn_amber','coral','wn_transom')[k%4])
        s.put(p,'WN | Glass studio '+type_,x,-.254,1.237,c=prop)
    return s


def _mini_house(p,x,y,z,w,d,h,m,a=0):
    # A tiny inhabited model; roofs pitched along the front elevation.
    p.B('limestone',x,y,z+.07,w+.13,d+.13,.14)
    p.B('cream',x,y,z+.129+h*.5,w,d,h)
    p.roof(m,x,y,[(z+h+.129,w+.157,d+.21),(z+h+.212,w+.19,d+.21),
                  (z+h+.211+d*.481,w*.74,.075)])
    p.B('brass',x,y,z+h+.238+d*.481,.76*w,.071,.067)
    p.B('terra',x+w*.302,y+d*.216,z+h+.411,.162,.19,.62)
    for s in (-1,1):
        p.B('darkwood',x,y+s*(d/2+.014),z+.139+h*.267,w*.169,.048,h*.534)
        for j in (-1,1):
            u=x+j*w*.318
            p.B('wn_petrol',u,y+s*(d/2+.014),z+.139+h*.55,w*.248,.051,h*.51)
            p.B('light',u,y+s*(d/2+.048),z+.139+h*.55,w*.188,.022,h*.42)
            p.B('darkwood',u,y+s*(d/2+.061),z+.139+h*.55,.036,.012,h*.43)
            p.B('light',x+s*(w/2+.014),y+j*d*.213,z+h*.612,.038,d*.219,h*.37)

def _pinus(p,x,y,z,h,m='wn_fern'):
    p.C('darkwood',x,y,z+.27*h,.056*h,.54*h,6)
    for j in range(3):p.C(m if j!=1 else 'leaf',x,y,z+h*(.443+j*.177),h*(.213-.03*j),h*.405,7,.012)

def _diorama():
    s=Site('diorama','掌心群山 · 微缩列车大展厅','experience',-605,293,
           '列车绕行的山城、潮湾海岬与积雪山居三处独立大比例沙盘，双轨铁路、车辆、街屋和码头均为三维模型。',-.153)
    s.front(24,5.8,(7.43,-7.16,2.49),(-2.94,5.229,2.9))
    s.hall(64,48,10.03,'wn_azurite')
    s.sign('VALLEY IN A LANTERN',0,-24.96,8.8,21.77,1.89)
    p=P();q=P()
    # A folded butterfly roof rises at the wings; a separate ribbed lantern
    # sits above the central miniature town. Its roof can be stripped off as one family.
    for side in (-1,1):
        sections=[]
        for j in range(17):
            x=side*j*34/16;h=10.22+3.8*(j/16)**2
            sections.append([(x,-25.7,h),(x,25.7,h),(x,25.7,h-.41),(x,-25.7,h-.41),(x,-25.7,h)])
        if side<0:sections.reverse()
        q.strip('wn_azurite',sections)
        for k in (-1,1):
            q.pipe('gold',[(v[0 if k<0 else 1]) for v in sections],.15,7)
            q.raw('wn_transom',[(v[0][0],k*24,10.05) for v in sections]+[(v[0][0],k*24,v[0][2]) for v in sections[::-1]],
                  [tuple(range(34)) if k<0 else tuple(reversed(range(34)))])
        q.B('wn_transom',32*side,0,11.617,.14,48,3.191)
        for j in range(-6,7):
            y=3.941*j
            q.pipe('brass',[(v[0][0],y,v[0][2]+.052) for v in sections],.072)
            q.B('ivory',32*side,y,11.61,.28,.24,3.221)
            _bench(p,30*side,y,G,-side*pi/2)
    q.C('brass',0,2,10.99,15.35,1.47,40,15.08)
    dome=[(11.38+10.3*sin(t*pi/2/16),15.18*cos(t*pi/2/16)+.078) for t in range(17)]
    q.prof('wn_transom',0,2,dome,48)
    for t in ang(24):
        q.pipe('copper',[xy(0,2,r+.08,t,z+.063) for z,r in dome],.115,6)
    q.R('gold',0,2,15.33,14.071,.146,48)
    _crown(q,0,2,21.22,3.43,5.95,'wn_petrol',12)
    s.put(q,'ROOF_WN | Folded wings and ribbed lantern')
    # Curved crowd barriers break at the viewing bays.
    for j in range(8):
        t=j*pi/4
        _guard(p,[xy(0,2,11.93,t+.071+k*.051,G) for k in range(12)],.87,.034)
        u,v,_=xy(0,2,12.01,t+.354)
        p.B('wn_azurite',u,v,1.257,1.641,.81,.081,t+.354+pi/2)
        for k in (-1,1):
            a=t+.354;p.B('cream',u+k*.37*sin(a),v-k*.37*cos(a),1.307,.63,.612,.02,a+pi/2)
    for u in (-23.3,23.3):
        for v in (-19.43,19.43):_plant(p,u,v,G,1.534,2)
        for k in range(4):
            _bench(p,u,14+k*1.55,G)
            _bench(p,u,-13-k*1.66,G,pi)
    s.put(p,'WN | Miniature viewing rails and benches')
    s.light('main lantern',0,2,8.86,14,2670,(1,.926,.83))
    # Central model railway. All dimensions are model-space, not full scale.
    p=P();p.prof('wood',0,0,[(G,8.6),(.413,9.16),(.672,9.15),(.909,9.765),(1.04,10.01)],56)
    p.C('grass',0,0,1.108,9.94,.157,64)
    for r in (8.29,8.647):
        p.R('slate',0,0,1.261,r,.051,112)
    for k,t in enumerate(ang(142)):
        x,y,_=xy(0,0,8.46,t)
        p.B('darkwood',x,y,1.207,.85,.117,.056,t)
        if k%8==0:
            u,v,_=xy(0,0,9.348,t)
            p.C('ink',u,v,1.58,.052,.79,7)
            p.orb('light',u,v,2.003,.103,.103,.139,7,4)
    p.C('water',0,0,1.2,7.456,.05,48)
    for x,y,r in ((-2.93,1,3.51),(2.843,2.212,3.1),(0,-3.371,3.25)):
        p.C('leaf_light',x,y,1.285,r,.126,23,r*.933)
    for i,(x,y) in enumerate(((-4,0),(-1.943,.553),(-3.114,1.93),(1.84,1.173),(3.91,1.763),(2.333,3.123),
                            (1.287,-3.286),(-1.025,-4.432),(-1.389,-2.362))):
        _mini_house(p,x,y,1.343,1.6,1.284,.82+.116*(i%4),('wn_petrol','terra','wn_azurite')[i%3])
    for k in range(4):
        z=1.331+k*.888
        p.C('cream',-4.256,2.289,z+.411,.69-k*.079,.887,8)
        p.C('wn_petrol',-4.256,2.289,z+.912,.91-k*.059,.29,8,.604-k*.079)
        for t in ang(8):
            u,v,_=xy(-4.256,2.289,.69-k*.079,t+pi/8)
            p.B('light',u,v,z+.489,.201,.058,.316,t+pi/2+pi/8)
    _crown(p,-4.256,2.289,4.98,.879,1.727,'terra',8)
    p.C('lightwood',0,-.636,1.431,.762,.14,8)
    for t,L in ((.102,2.14),(pi-.102,1.99),(-pi/2,1.932)):
        dx,dy=cos(t),sin(t)
        p.B('lightwood',dx*L*.5,-.636+dy*L*.5,1.397,L,.66,.115,t)
        for j in (-.297,.297):
            p.P('darkwood',(.559*dx-j*dy,-.636+.559*dy+j*dx,1.622),
                           (L*dx-j*dy,-.636+L*dy+j*dx,1.622),.031,5)
            for V in (.63,L):p.C('wood',V*dx-j*dy,-.636+V*dy+j*dx,1.556,.037,.325,6)
    for i,t in enumerate(ang(31,.118)):
        u,v,_=xy(0,0,6.55+.412*sin(i),t)
        _pinus(p,u,v,1.193,1.169+.274*sin(2.448*i),'leaf' if i%3 else 'wn_fern')
    s.put(p,'WN | Model of the three hill communities',0,2)
    # Real wheelsets, viewing windows and an engine chimney.
    p=P();R=8.47
    for i in range(5):
        x=R;y=0;t=-i*.247
        car=P()
        car.B('ink',0,0,.244,.843,1.878,.168)
        for u in (-.232,.232):
            for v in (-.63,.63):car.P('copper',(u-.103,v,.115),(u+.103,v,.115),.117,10)
        if i==0:
            car.P('wn_petrol',(0,-.487,.607),(0,.83,.607),.351,16)
            for v in (-.34,.31,.77):car.R('brass',0,v,.608,.361,.026,12,'Y')
            car.C('ink',0,.55,1.062,.111,.55,10,.163)
            car.B('wn_cranberry',0,-.642,.714,.804,.639,.853)
            car.B('wn_azurite',0,-.642,1.186,.991,.811,.122)
            car.orb('light',0,.889,.612,.111,n=7,rings=4)
        else:
            car.B('wn_cranberry' if i%2 else 'wn_petrol',0,0,.658,.811,1.857,.748)
            for v in (-.629,-.214,.214,.629):
                for u in (-.41,.41):car.B('light',u,v,.797,.033,.301,.336)
            car.roof('linen',0,0,[(1.026,.942,1.966),(1.121,.898,1.913),(1.231,.493,1.84)])
        car.B('ink',0,-1.011,.244,.217,.26,.108)
        for m,(vs,fs,sm) in car.d.items():
            p.raw(m,[((X+R)*cos(t)-Y*sin(t),(X+R)*sin(t)+Y*cos(t),z) for X,Y,z in vs],fs)
    s.put(p,'WN_ModelTrain',0,2,1.319)
    for side in (-1,1):
        X=side*21.02
        slug,title,desc=('headland','掌心群山 · 灯塔半岛盘','塔身、栈桥、灯室和十艘微型小帆。') if side<0 else (
            'snowline','掌心群山 · 雪线木屋盘','十二座独立山居、三叠雪峰与雪林。')
        prop=s.prop(slug,title,(X,0,G),desc)
        p=P();p.C('wn_azurite',0,0,.434,5.78,.866,24,a=.12,ys=1.58)
        p.C('gold',0,0,.826,6.083,.15,32,a=.12,ys=1.597)
        p.C('water' if side<0 else 'white',0,0,.917,5.929,.055,32,a=.12,ys=1.6)
        if side<0:
            p.C('stone',-1.16,0,1.127,2.91,.372,18,2.34,ys=1.434)
            for j in range(8):
                p.C('cream' if j%2 else 'terra',-1.43,.469,1.601+.484*j,.931-.054*j,.485,12,.932-.054*(j+1))
            p.C('ink',-1.43,.469,5.299,.815,.17,12)
            p.C('light',-1.43,.469,5.778,.476,.849,12)
            _crown(p,-1.43,.469,6.191,.764,1.041,'wn_petrol',8)
            p.B('lightwood',-1,-4.348,1.37,.711,4.842,.114)
            for j in range(9):
                for t in (-.29,.29):p.C('wood',-1+t,-2.205-j*.529,1.216,.056,.547,6)
            for j,t in enumerate(ang(10)):
                u,v,_=xy(0,0,4.69,t);v*=1.49
                p.orb('darkwood',u,v,1.038,.229,.61,.187,8,4)
                p.C('brass',u,v,1.598,.026,1.054,6)
                p.raw('cream' if j%2 else 'coral',[(u,v,2.089),(u+.054,v-.51,1.29),(u,v,1.157)],[(0,1,2)])
        else:
            for x,y,h,r in ((-.63,4.26,4.963,2.61),(2.714,3.755,3.049,1.611),(-2.79,3.026,3.612,1.7)):
                p.C('slate',x,y,.938+h*.399,r,h*.804,9,r*.211)
                p.C('white',x,y,.938+h*.833,r*.341,h*.337,9,.014)
            for j in range(3):
                for k in range(4):_mini_house(p,(k-1.5)*1.956,-5.46+j*2.18,.943,1.27,1.21,.734,'terra' if (k+j)%2 else 'wn_azurite')
            for j in range(22):
                a=j*T/22;_pinus(p,4.882*cos(a),7.728*sin(a),.945,1.2+.286*sin(3*a))
        s.put(p,'WN | Diorama '+slug,X,0,G,c=prop)
    return s


LIFT=(-742,211)
HERON=(-658,198)
CYCLE=(-738,297)
LIFT_Z=29.6
def _lift():
    s=Site('cloud-lift','凌霄观云 · 琥珀环舱','ride',*LIFT,
           '观景环舱沿鎏金塔芯升降回转；十二羽状撑架托起高处的风向宝珠和航标冠，地面为候乘花廊。')
    s.front(24.3,6.52,(-37,-49,23),(0,0,37),.246)
    p=P();q=P()
    p.C('sandstone',0,0,.129,25.07,.238,64)
    p.C('cream',0,0,.261,23.81,.033,64)
    for r in (12.64,13.23,18.67,23.05):p.arc('brass',0,0,.289,r,.147,0,T,72)
    for i,t in enumerate(ang(28,pi/28)):
        if abs(cos(t))<.14:continue
        p.arc('jade' if i%2 else 'terra',0,0,.296,21.26,3.387,t-.098,t+.098,7)
        p.star('gold',*xy(0,0,21.26,t,.307),.839,5,t,depth=.007)
    # A stepped boarding ring is outside the skirt envelope (r <= 10.752).
    # At the lower turnaround the moving floor is 0.870 m above grade.
    for j in range(4):
        inner=10.941+j*.333;outer=inner+.336;h=.869-j*.149
        p.annulus('limestone',[(.279,inner),(.279,outer),(h,outer),(h,inner)],80)
        p.R('brass',0,0,h+.009,outer-.055,.018,80)
    # This annular waiting garden is outside the sweep of the viewing cabin.
    for j in range(12):
        if j in (3,9):continue
        a=j*pi/6
        _guard(p,[xy(0,0,12.25,a-.237+k*.059,.294) for k in range(9)],1.26,.049)
        _guard(p,[xy(0,0,18.39,a-.216+k*.054,.294) for k in range(9)],1.09,.053)
        for t in (a-.192,a+.192):
            u,v,_=xy(0,0,18.12,t)
            _col(p,u,v,.3,5.87,.215,'wn_petrol')
        _bench(p,*xy(0,0,17.64,a,.29),a-pi/2)
        u,v,_=xy(0,0,21.311,a)
        _plant(p,u,v,.311,1.36,j)
        for r in (13.52,18.968):
            u,v,_=xy(0,0,r,a-.204)
            _col(p,u,v,.3,5.831,.194)
        q.strip('wn_petrol' if j%2 else 'coral',[[xy(0,0,r,a-.263+k*.526/10,z) for r,z in
            ((12.39,5.94),(12.58,6.14),(14.81,6.873),(16,7.163),(18.22,6.631),(19.79,6.11))] for k in range(11)])
        for r,h in ((12.38,5.99),(16,7.211),(19.775,6.099)):
            q.pipe('gold',[xy(0,0,r,a-.263+k*.526/10,h) for k in range(11)],.116,6)
        q.orb('light',*xy(0,0,16.047,a,7.239),.254,n=8,rings=5)
    # The spine and its braided light lines remain below r3.90 until z68.
    p.prof('wn_azurite',0,0,[(.1,3.44),(4.26,3.31),(7.41,3.064),(63.6,3.064),
        (68.24,3.32),(70,4.42),(72,5.15),(74,4.88),(76.79,3.99)],32)
    for j,t in enumerate(ang(12)):
        p.P('brass',xy(0,0,3.28,t,.34),xy(0,0,3.28,t,68.524),.186,8)
        p.pipe('wn_pearl' if j%3==0 else 'wn_petrol',[xy(0,0,3.173,t+z*.073,z) for z in range(5,68)],.074,5)
    for z in (3.88,15.03,26.18,37.33,48.48,59.63,66.83):
        p.C('brass',0,0,z,3.61,.53,24)
        p.C('wn_petrol',0,0,z,3.654,.307,24)
    # Twelve curved fronds make a three-dimensional crown, not a scaled cylinder.
    curve=[(69.02,3.531),(71.43,5.444),(73.44,7.688),(75.24,9.91),(76.91,12.2),(78.8,13.74),
           (81.049,14.68),(83.24,14.944),(85.61,14.495),(88.07,12.96),(90.29,10.58),
           (92.386,7.17),(94.82,4.71),(98,2.627)]
    for j,t in enumerate(ang(12)):
        p.pipe('cream',[xy(0,0,r,t,z) for z,r in curve],.43,9)
        for sign in (-1,1):
            p.pipe('brass',[xy(0,0,r+.32,t+.039*sign,z) for z,r in curve],.12,6)
            p.pipe('wn_petrol',[xy(0,0,r+2.78*sin(k*pi/12),t+.139*sign*sin(k*pi/12),z+.85*sin(k*pi/12))
                                  for k,(z,r) in enumerate(curve[:13])],.274,7)
        p.orb('light',*xy(0,0,17.54,t,83.362),.46,.463,.982,9,5)
        p.P('brass',xy(0,0,14.943,t,83.24),xy(0,0,17.64,t,83.42),.33,7)
        for d in (-1,1):
            p.P('gold',xy(0,0,14.943,t,83.26),xy(0,0,7.17,t+d*pi/6,92.38),.216,7)
    for z,r in ((73.46,7.86),(83.2,14.94),(92.37,7.28),(97.92,2.718)):
        p.R('gold',0,0,z,r,.346,48)
    p.C('copper',0,0,88,1.503,23.34,20,.857)
    p.orb('wn_honey',0,0,83.42,6.351,6.351,7.339,24,16)
    for t in ang(8):
        p.pipe('brass',[xy(0,0,6.45*cos(pi*k/20),t,83.42+7.51*sin(pi*k/20)) for k in range(-9,10)],.116,6)
    _crown(p,0,0,98.24,4.29,11.52,'wn_petrol',12)
    p.C('brass',0,0,111,.126,4.59,10,.041)
    p.orb('wn_pearl',0,0,112.83,.424,.424,.576,10,6)
    for j,x in enumerate((-5.82,5.82)):
        _col(p,x,-20.31,G,6.474,.422)
        _crown(p,x,-20.31,6.57,1.17,3.11,'wn_petrol',10)
        for k in range(3):
            u=(1 if j else -1)*(7.47+k*1.5)
            _guard(p,[(u,-19.3+1.27*t,.28) for t in range(5)],.961,.033)
    p.B('brass',0,-20.31,5.67,12.33,.478,1.615)
    s.sign('CLOUD LIFT',0,-20.684,5.72,10.821,1.376)
    s.put(p,'WN | Cloud beacon and garden station')
    s.put(q,'WN | Telescoped station awnings')
    # A glazable ring with clear lift core, copper belt, bench backs, 4 doors
    # and a fluted petal cornice. The cabin is a single transform assembly.
    p=P()
    p.annulus('wn_petrol',[(-.21,3.947),(-.251,10.189),(-.168,10.724),(.124,10.752),
                           (.252,10.492),(.252,3.947)],80)
    p.annulus('lightwood',[(.252,4.03),(.252,10.424),(.29,10.44),(.29,4.031)],80)
    p.annulus('cream',[(4.365,3.976),(4.365,10.145),(4.501,10.888),(4.727,11.022),
                (5.134,9.622),(5.751,7.97),(6.379,6.37),(6.53,4.79),(6.341,3.97)],80)
    for r,h,w,m in ((4.084,.15,.158,'gold'),(10.497,.25,.186,'brass'),(10.327,1.301,.11,'copper'),
                    (10.34,4.27,.172,'brass'),(11,4.731,.145,'gold'),(9.557,5.131,.118,'copper'),
                    (4.1,6.564,.131,'gold'),(4.112,1.382,.094,'brass')):
        p.R(m,0,0,h,r,w,80)
    for i,t in enumerate(ang(40,pi/40)):
        for r in (4.133,10.288):
            p.C('brass',*xy(0,0,r,t,2.41),.081,4.34,8)
        a=t-pi/40;u=t-pi/20
        p.strip('wn_ice',[[xy(0,0,10.32,k,z) for z in (1.28,4.371)] for k in (u,t)])
        p.strip('wn_cranberry' if (i%10 in (0,1,9)) else 'wn_petrol',[[xy(0,0,10.327,k,z) for z in (.278,1.311)] for k in (u,t)])
        p.strip('wn_petrol',[[xy(0,0,4.124,k,z) for z in (.167,4.432)] for k in (u,t)])
        x,y,_=xy(0,0,10.401,a)
        p.orb('wn_pearl' if i%5==0 else 'gold',x,y,.799,.147,n=7,rings=4)
        p.pipe('copper',[xy(0,0,r,t,z) for r,z in ((4.077,6.48),(5.819,6.571),(7.967,5.83),(9.523,5.248),(11.028,4.757))],.072,5)
        if i%2==0:
            x,y,_=xy(0,0,6.016,a)
            p.B('wood',x,y,.712,.77,1.707,.204,a)
            for f in (-.568,.568):
                p.B('ink',x-f*sin(a),y+f*cos(a),.519,.562,.14,.465,a)
                xx,yy,_=xy(0,0,5.624,a)
                p.B('ink',xx-f*sin(a),yy+f*cos(a),1.038,.11,.115,.988,a)
            p.B('coral' if i%4 else 'terra',x,y,.839,.679,1.64,.104,a)
            p.B('linen',*xy(0,0,5.71,a,1.23),.133,1.57,.628,a)
    s.put(p,'WN_LiftCabin',0,0,LIFT_Z)
    s.c['seat_pairs']=20;s.c['moving_ring_clear_radius_m']=3.94;s.c['crown_height_m']=113.41
    return s

def _heron():
    s=Site('heron','鸣汀 · 展翼水舞场','experience',*HERON,
           '浮水机械白鹭：双翼由铰轴联结，二十八片叠羽独立造型，环池水弧与两侧分层观众席。')
    s.front(27.2,6.08,(22,-42,11),(0,0,10),.253)
    p=P();q=P()
    p.C('cream',0,0,.137,27.111,.245,72)
    p.C('wn_petrol',0,0,.291,21.411,.079,72)
    p.C('sandstone',0,0,.378,20.441,.155,72)
    p.C('water_deep',0,0,.479,19.751,.054,72)
    p.R('cream',0,0,.522,19.996,.24,72)
    for j in range(3):
        p.R('brass',0,0,.516,4.201+j*.809,.041,48)
    p.prof('wn_azurite',0,0,[(.25,3.63),(.798,3.42),(1.225,3.11),(1.394,2.217),(1.783,1.908)],24)
    for t in ang(14):
        p.pipe('gold',[xy(0,0,1.056+2.69*k/8,t,1.392+.81*sin(pi*k/8)-.714*(k/8)) for k in range(9)],.124,6)
    # Stamped rails outside the waterline; full openings at the promenade.
    for i in range(10):
        a=i*T/10
        _guard(p,[xy(0,0,20.976,a+.031+.0709*j,.331) for j in range(9)],.873,.043)
        if i in (0,1,3,4,5,9):
            for j in range(3):
                r=22.71+j*1.076;h=.58+.266*j
                for k in range(6):
                    t=a+.089+k*.087
                    x,y,_=xy(0,0,r,t)
                    p.B('stone',x,y,.274+h/2,.901,1.922,h,t)
                    p.B('wood',x,y,.324+h,.86,1.939,.116,t)
        if i in (2,6,7,8):
            for j in (0,1):
                t=a+.194+j*.199
                if abs(cos(t))>.197:
                    _bench(p,*xy(0,0,24.84,t,.26),t-pi/2)
    # Fans of arcs, set lower than the swept surface of the hand-shaped wings.
    for k in range(38):
        t=k*T/38
        r=18.49-.48*cos(5*t)
        p.C('brass',*xy(0,0,r,t,.643),.182,.31,7)
        p.pipe('wn_pearl' if k%3==0 else 'glass',[xy(0,0,r-5.29*j/15,t+.06*j/15,.788+(.918+.344*sin(5*t))*4*j/15*(1-j/15)-.274*j/15) for j in range(16)],.063,5)
        p.orb('light',*xy(0,0,r+.36,t,.539),.116,n=7,rings=4)
    # A sculpted bird in repoussé copper, with long neck, beak, tail and legs.
    for sign in (-1,1):
        p.pipe('brass',[(sign*.94,.47,1.31),(sign*.82,-1.34,5.71),(sign*.81,.22,9.21)],.164,8)
        p.orb('copper',sign*.82,-1.34,5.71,.276,n=8,rings=5)
        p.P('cream',(sign*.81,.22,8.69),(sign*.81,.22,10.79),.411,9)
        # Central axle passes through the *void* of the rotating bushing.
        p.P('copper',(sign*2.653,-2.63,11.815),(sign*2.653,2.63,11.815),.164,12)
        for y in (-2.63,2.63):
            p.P('gold',(sign*.96,y,11.429),(sign*2.653,y,11.815),.184,9)
            p.orb('copper',sign*2.653,y,11.815,.25,.189,.25,10,5)
    p.orb('ivory',0,.12,10.69,2.176,4.162,1.935,18,11)
    p.orb('cream',0,-2.48,11.336,1.635,2.266,1.539,16,9)
    sp=[(0,-2.51,11.53),(0,-4.1,12.07),(0,-4.99,13.38),(0,-4.977,14.24),(0,-3.941,15.566),
        (0,-2.45,16.79),(0,-2.004,17.77),(0,-2.43,19.088),(0,-3.409,19.912),(0,-4.487,20.316)]
    p.pipe('cream',sp,.71,12,axis=(1,0,0))
    p.pipe('gold',[(x,y+.593,z+.118) for x,y,z in sp],.092,6)
    p.orb('cream',0,-4.792,20.387,.938,1.682,.902,18,9)
    p.orb('wn_cranberry',0,-4.64,21.046,.741,.892,.32,12,6)
    for sign in (-1,1):
        p.orb('ink',sign*.779,-5.226,20.537,.239,n=10,rings=6)
        p.orb('light',sign*.932,-5.398,20.637,.086,n=6,rings=4)
        p.pipe('wn_petrol',[(sign*.367,-3.89,20.72),(sign*.57,-2.28,21.023),(sign*.671,-.455,20.593),(sign*.679,1.32,19.728)],.192,7)
    p.raw('gold',[(-.37,-5.662,20.581),(.37,-5.662,20.581),(0,-5.662,19.986),(0,-10.61,20.113)],[(0,1,2),(0,3,1),(1,3,2),(2,3,0)])
    for j in range(-3,4):
        p.pipe('wn_azurite' if j%2 else 'wn_petrol',[(j*.339,2.28,10.381),(j*.519,4.47,10.169),(j*.861,6.938,9.198),(j*.944,10.11-.792*abs(j),8.588)],.528,8)
    s.put(p,'WN | White heron and sheeted rain pond')
    for sign in (-1,1):
        p=P()
        # Feathered wing meshes use local bearing positions; animate about +Y.
        p.strip('wn_azurite',[[(r*cos(a),y,r*sin(a)) for y,r in ((-2.312,.244),(-2.312,.423),
                       (2.312,.423),(2.312,.244),(-2.312,.244))] for a in ang(24)],True)
        for y in (-2.194,2.194):
            p.R('gold',0,y,0,.428,.064,18,'Y')
        p.pipe('brass',[(sign*.36,0,.13),(sign*3.32,-1.31,1.404),(sign*6.2,-2.14,2.17),
                         (sign*8.862,-2.38,2.774),(sign*11.466,-2.135,3.072),(sign*13.38,-1.287,3.29)],.189,8)
        for i in range(14):
            f=i/13
            x=sign*(1.004+11.022*f);y=-2.288*sin(pi*f*.82);z=.047+3.16*f**.77
            xx=sign*(1.772+13.887*f);yy=4.282+4.05*sin(pi*f)-4.857*f;zz=-1.705+6.449*f-.731*sin(pi*f)
            points=[]
            for j in range(13):
                k=j/12
                X=x+(xx-x)*k;Y=y+(yy-y)*k;h=z+(zz-z)*k+1.053*sin(k*pi)
                r=.051+.873*max(0,sin((.096+.904*k)*pi))**.73
                points.append([(X-sign*r,Y,h-.063),(X,Y,h+.207),(X+sign*r,Y,h-.063)])
            if sign<0:points=[l[::-1] for l in points]
            p.strip(('cream','ivory','white','cream','wn_petrol','cream','ivory')[i%7],points[::-1])
            p.pipe('brass',[v[1] for v in points],.041,5)
            if i%3==2:p.orb('wn_pearl',xx,yy,zz,.189,.286,.19,8,4)
        s.put(p,'WN_HeronL' if sign<0 else 'WN_HeronR',sign*2.653,0,11.815)
    s.c['wing_feathers']=28
    return s


# Station section is a 44 m tangent, followed by two distinct headlands,
# a concave northern bay and an outward-drifting return curve.
class SkyCurve:
    key=[(-22,-22),(-11,-22),(0,-22),(11,-22),(22,-22),(38,-22),(50,-19),(60,-10),
         (62.9,2),(57.6,13),(44,20),(29.5,18.5),(13.1,12.5),(-2.6,10.9),(-21,18),
         (-37.5,25.2),(-51.7,24.4),(-63.2,17),(-68,5.2),(-64.1,-8.7),(-53,-17.8),(-39,-22)]
    Z=6.32
    @staticmethod
    def _k(A,B,C,D,t):
        return .5*(2*B+(-A+C)*t+(2*A-5*B+4*C-D)*t*t+(-A+3*B-3*C+D)*t*t*t)
    def __init__(self):
        import bisect
        self.search=bisect.bisect_right
        src=[Vector(k) for k in self.key];n=len(src)
        self.p=[self._k(src[i-1],src[i],src[(i+1)%n],src[(i+2)%n],j/24) for i in range(n) for j in range(24)]
        self.p.append(self.p[0]);self.ss=[0.]
        for a,b in zip(self.p,self.p[1:]):self.ss.append(self.ss[-1]+(b-a).length)
        self.L=self.ss[-1]
    def pos(self,s):
        s=s%self.L
        i=min(len(self.ss)-2,max(0,self.search(self.ss,s)-1))
        t=(s-self.ss[i])/(self.ss[i+1]-self.ss[i])
        return self.p[i].lerp(self.p[i+1],t)
    def pose(self,s,z=0,d=0):
        a=self.pos(s-.51);b=self.pos(s+.51)
        v=(b-a).normalized();p=self.pos(s)+d*Vector((-v.y,v.x))
        return (p.x,p.y,self.Z+z),atan2(v.y,v.x)
    def slot(self,i):return self.ss[48]+i*self.L/12
def _bike(k):
    p=P();q=P()
    m=['wn_cranberry','wn_petrol','wn_azurite','terra'][k%4]
    p.B('ink',0,0,.281,2.34,1.48,.223)
    p.B('brass',0,0,.427,2.61,1.82,.113)
    p.B(m,0,0,.541,2.52,1.77,.182)
    for j in (-1,1):
        for u in (-.795,.795):
            p.P('rubber',(u,j*.513,.186),(u,j*.681,.186),.176,12)
            p.P('brass',(u,j*.599,.174),(u,j*.721,.174),.098,10)
            # Paired guide rollers beneath the flange.
            p.P('ink',(u,j*.396,.14),(u,j*.396,-.187),.058,7)
            p.P('ink',(u,j*.391,-.192),(u,j*.588,-.192),.051,7)
            p.P('brass',(u,j*.551,-.192),(u,j*.631,-.192),.073,10)
        y=j*.469
        p.P('copper',(-.542,y,.528),(-.413,y,.978),.084,8)
        p.B('linen',-.577,y,1.014,.747,.644,.167)
        p.B(m,-.947,y,1.393,.134,.652,.842)
        p.B('cream',-.875,y,1.506,.143,.564,.435)
        p.P('brass',(.926,y,.647),(.731,y,1.421),.047)
        p.P('darkwood',(.731,y-.291,1.422),(.731,y+.29,1.422),.053)
        for t in ((-1,1) if j<0 else ()):
            p.P('copper',(-.91,t*.831,.569),(-.91,t*.831,2.065),.036)
            p.P('copper',(.94,t*.831,.569),(.94,t*.831,2.065),.036)
        p.pipe('brass',[(-.943,j*.819,1.407),(-.45,j*.818,1.262),(.642,j*.82,1.262),(.995,j*.82,1.049),(.99,j*.82,.65)],.049)
        p.P('ink',(.491,y,.621),(.491,y,.948),.092)
        p.orb('light',1.269,y,.672,.101,.114,.114,8,4)
        # Pedals and sprockets have their own moving spindle.
        q.R('brass',0,y,0,.146,.036,10,'Y')
        for t in (-1,1):
            q.P('brass',(0,y,0),(.173*t,y,.062*t),.029)
            q.B('darkwood',.173*t,y+t*.071,.062*t,.094,.224,.061)
    q.P('slate',(0,-.777,0),(0,.777,0),.035,8)
    p.P('copper',(-1,0,.659),(-1,0,1.661),.033,7)
    p.roof(m,0,0,[(2.048,2.58,1.983),(2.164,2.594,2.012),(2.391,1.69,.67)])
    p.B('brass',0,0,2.42,1.771,.69,.082)
    p.B('linen',0,0,2.228,.488,1.328,.033)
    return p,q
def _cycles():
    s=Site('sky-cycles','逐风车径 · 双人空骑','ride',*CYCLE,
           '两座式脚踏空骑沿曲线双轨穿过两处林湾；压轮、曲柄、曲线高架、铆接站亭及双向楼梯。')
    s.front(35.75,6.66,(3.6,-25.66,8.31),(12.67,-22,7.25),.207)
    curve=SkyCurve();p=P();q=P();r=P();L=curve.L
    s.c['route_length_m']=L;s.c['rail_gauge_m']=1.18;s.c['max_rail_elevation_m']=6.317
    s.c['cycle_count']=12
    for d,z,m,w in ((-.59,-.051,'slate',.053),(.59,-.051,'slate',.053),(-.59,-.431,'jade',.111),(.59,-.431,'jade',.111),(0,-.738,'cream',.226)):
        p.pipe(m,[curve.pose(i*L/352,z,d)[0] for i in range(352)],w,8,True,(0,0,1))
    # Truss beams stay under the wheel catchers, leaving both railheads free.
    for i in range(160):
        u=i*L/160;pos,aa=curve.pose(u,-.463)
        p.B('wn_petrol',*pos,.147,1.58,.155,aa)
        for d in (-.58,.58):
            p.P('copper',curve.pose(u,-.463,d)[0],curve.pose(u+L/320,-.725)[0],.061)
            p.P('ivory',curve.pose(u,-.463,d)[0],curve.pose(u-L/320,-.725)[0],.066)
    for i in range(24):
        u=i*L/24;((x,y,z),a)=curve.pose(u,-.75)
        _col(p,x,y,.018,5.492,.51,'ivory')
        for k in (-1,1):
            p.P('wn_petrol',(x,y,3.101),curve.pose(u+2.6*k,-.831)[0],.172,8)
        p.C('brass',x,y,4.303,.544,.235,12)
    s.put(p,'WN | Scalloped aerial railway and trestles')
    # South platform and 34 treads; there is a landing between two flights.
    p=P()
    p.B('sandstone',0,-29.111,.111,66.13,17.941,.199)
    p.B('cream',0,-26.713,6.29,40.064,7.286,.781)
    p.B('lightwood',0,-26.74,6.711,40.281,7.187,.09)
    for j in range(-18,19,4):
        _col(p,j,-29.39,.2,5.81,.313)
        _col(p,j,-24.37,.2,5.81,.27)
        for u in (-1,1):
            p.P('jade',(j,-29.31,4.51),(j+.822*u,-29.31,5.967),.12)
        _col(p,j,-29.39,6.751,4.441,.184,'wn_petrol')
    p.B('brass',0,-23.336,6.791,39.926,.18,.068)
    for j in (-1,1):
        _guard(p,[(j*(5.24+i*1.452),-29.841,6.767) for i in range(8)],1.246,.05)
        _guard(p,[(j*19.921,-29.86+1.42*i,6.767) for i in range(5)],1.232,.051)
        # Stairs climb west and east from the centre. The landings overlap the
        # platform only after reaching its height, not through the lower steps.
        for i in range(34):
            xx=j*(2.721+i*.351+(1.286 if i>=17 else 0))
            h=.211+(6.748-.211)*(i+1)/34
            p.B('limestone',xx,-32.432,.207+(h-.207)*.5,.354,4.311,h-.207)
            p.B('brass',xx-j*.154,-32.432,h+.012,.043,4.31,.023)
            if i==16:p.B('limestone',xx+j*.818,-32.432,.207+(h-.207)*.5,1.294,4.309,h-.207)
        p.B('lightwood',j*17.653,-32.432,6.559,3.753,4.338,.394)
        for sx in (-1,1):_col(p,j*(17.32+sx),-33.547,.211,6.154,.31)
        for line in (-1,1):
            yy=-32.432+line*2.087
            for flight in (0,1):
                _guard(p,[(j*(2.56+(k*17/8+flight*17)*.351+flight*1.286),yy,.213+(k*17/8+flight*17)*6.537/34) for k in range(9)],1.129,.05)
            _guard(p,[(j*8.53,yy,3.491),(j*9.827,yy,3.491)])
        _guard(p,[(j*15.841,-34.532,6.744),(j*17.67,-34.532,6.744),(j*19.464,-34.532,6.744),(j*19.464,-30.292,6.744)])
        for k in (3.99,9.931,15.839):
            _bench(p,j*k,-28.491,6.755)
    for i in range(-5,6):
        x=i*3.614
        q.P('wn_petrol',(x,-29.422,10.74),(x,-19.869,11.931),.127,7)
        q.P('brass',(x,-29.436,9.281),(x,-21.11,11.733),.112,7)
        q.orb('light',x,-25.393,10.377,.19,.21,.276,7,4)
    q.raw('wn_petrol',[(-20.6,-30.1,10.91),(20.6,-30.1,10.91),(20.6,-19.39,12.24),(-20.6,-19.39,12.24)],[(0,1,2,3)])
    for k in (-1,1):
        q.P('brass',(20.6*k,-30.1,10.93),(20.6*k,-19.39,12.25),.18)
        q.P('brass',(-20.61,-24.738+k*5.352,11.58+k*.666),(20.61,-24.738+k*5.352,11.58+k*.666),.17)
    s.put(p,'WN | Two-flight stair and boarding walk')
    s.put(q,'WN | Sky-bike station canvas')
    s.sign('WIND CYCLES',0,-30.37,10.588,16.299,1.739)
    for i in range(12):
        p,q=_bike(i)
        (x,y,z),a=curve.pose(curve.slot(i))
        s.put(p,'WN_Bike_%02d'%(i+1),x,y,z,a)
        s.put(q,'WN_Crank_%02d'%(i+1),x+.491*cos(a),y+.491*sin(a),z+.939,a)
    # Groomed, terraced woodland inside the curve, not random track-side trees.
    p=P()
    for u,v,rx,ry in ((-38,1,19,10),(33,-1,14,9),(-3,-2,10,6)):
        p.C('stone',u,v,.328,rx,.62,23,rx-.6,ys=ry/rx)
        p.C('grass_dark',u,v,.709,rx-.64,.21,23,rx-1,ys=ry/rx)
        for i,a in enumerate(ang(18,.32)):
            x=u+(.71-.19*cos(i*2.3))*rx*cos(a);y=v+(.67-.19*cos(i*2.3))*ry*sin(a)
            _pinus(p,x,y,.806,5.39+3.719*sin(i*2.411),'wn_fern' if i%3 else 'jade')
        for i,a in enumerate(ang(22,.233)):
            x=u+rx*.819*cos(a);y=v+ry*.796*sin(a)
            p.orb('leaf' if i%3 else 'flower',x,y,.957,1.112,1.049,.623,7,4)
    s.put(p,'WN | Sky-cycle woodland')
    return s


def _marsh():
    """Behind the lift, a timber walk crosses a planted crescent of open water."""
    s=Site('willow-marsh','月梳浅泽 · 柳堤木桥','scenery',-792,209,
           '曲缘雨水花园、曲顶木桥、鸢尾、蒲苇和低垂的柳树。')
    p=P()
    def shore(a,t=1):
        return (t*(10.9*cos(a)+1.6*cos(2*a)-1.46),t*(20.75*sin(a)+1.8*sin(3*a)))
    for scale,z,m in ((1.1,.105,'stone'),(1.05,.135,'sandstone'),(1,.156,'water')):
        vs=[(0,0,z)]+[(*shore(a,scale),z) for a in ang(56)]
        p.raw(m,vs,[(0,i+1,(i+1)%56+1) for i in range(56)])
    p.pipe('cream',[(*shore(a,1.043),.17) for a in ang(56)],.163,6,True)
    for i in range(55):
        t=i*T/55
        x,y=shore(t,.721+.144*sin(i*2.13))
        if abs(y)<3.12:continue
        p.C('leaf' if i%2 else 'leaf_light',x,y,.186,.517+.129*sin(i),.037,9)
        if i%3==0:
            for a in ang(7):p.orb('flower',*xy(x,y,.164,a,.301),.133,.145,.156,6,3)
            p.orb('wn_linen',x,y,.351,.138,n=6,rings=3)
        if i%2==0:
            x,y=shore(t,.966)
            for j in range(7):
                u=x+.177*(j-3);v=y+.29*sin(j)
                p.P('wn_fern',(u,v,.153),(u+.33*cos(j),v+.14*sin(j),.969+.31*sin(j)),.038,5)
                if j<3:p.P('wood',(u+.33*cos(j),v+.14*sin(j),.94+.31*sin(j)),(u+.39*cos(j),v+.177*sin(j),1.239+.31*sin(j)),.073,6)
    def deck(x):return .233+.91*max(0,1-(x/14)**2)
    for j in range(65):
        x=-15.681+j*.49
        p.B('lightwood' if j%6 else 'wood',x,0,deck(x)-.098,.483,4.516,.19)
    for sign in (-1,1):
        p.B('stone',sign*15.66,0,.117,3.382,5.112,.218)
        _guard(p,[(x,sign*2.144,deck(x)) for x in range(-14,15,2)],1.124,.046)
        for x in (-12,-7,-2,2,7,12):p.C('darkwood',x,sign*1.912,deck(x)/2,.206,deck(x),8)
        p.pipe('wood',[(x,sign*1.91,deck(x)-.166) for x in range(-15,16)],.163,7)
    # Distinct weeping habit; narrow copper-coloured seed catkins.
    for u,v in ((-8.91,13.77),(9.166,-11.077)):
        p.pipe('wood',[(u,v,.082),(u+.13,v,3.24),(u-.227,v+.78,5.577),(u+1.16,v,7.22)],.31,8)
        for j,a in enumerate(ang(14)):
            x,y,_=xy(u,v,3.881+.37*sin(j),a)
            z=6.846+1.059*cos(j*2.67)
            p.pipe('wood',[(u,v,4.68),(u+cos(a)*1.615,v+sin(a)*1.618,z),(x,y,z-.46)],.102,5)
            p.orb('leaf_light' if j%3 else 'leaf',x,y,z-.39,1.54,1.72,1.684,8,4)
            for k in range(3):
                uu=x+.601*(k-1);vv=y+.57*sin(j+k)
                p.pipe('leaf' if k==0 else 'leaf_light',[(x,y,z),(uu,vv,z-1.481),(uu+.17,vv-.28,z-2.739),(uu+.316,vv,z-3.839-.674*sin(k+j))],.131,5)
    s.put(p,'WN | Dipping willow fronds and iris beds')
    return s

def _roads():
    s=Site('trails','星历市 · 飞鸟曲街','transport',-675,194,
           '三条波形街道、弧形旁路、观景台阶与南北短巷，连接主轴三条引路及东西两岸六处接口。')
    p=P();r=P()
    # World-coordinate Catmull-Rom centre lines. Every ribbon is paved all the
    # way to the adjoining walk; there are no gaps hidden by a decorative kerb.
    roads=[
        (13.8,[(-817,100),(-798,96),(-778,104),(-753,94),(-725,87),(-692,95),(-665,91),(-641,82),(-608,89),(-584,103),(-556,104),(-534,100)]),
        (13.5,[(-817,180),(-792,174),(-778,169),(-751,170),(-729,175),(-705,164),(-682,157),(-655,159),(-630,166),(-604,182),(-576,184),(-551,179),(-534,180)]),
        (12.4,[(-817,250),(-791,244),(-759,251),(-737,251),(-713,246),(-689,241),(-664,244),(-644,250),(-612,256),(-591,253),(-561,246),(-534,250)]),
        (8.8,[(-815,100),(-812,123),(-817,153),(-815,180),(-810,211),(-811,250),(-817,284),(-811,309),(-790,329),(-761,332),(-721,327),
           (-696,323),(-670,329),(-650,333),(-617,331),(-591,333),(-561,331),(-541,316),(-543,283),(-538,250),(-537,213),(-539,180),(-544,161),(-549,135),(-539,100)]),
        (12,[(-755,64),(-755,74),(-751,91),(-742,105),(-738,125),(-741,144),(-737,172)]),
        (12,[(-675,64),(-675,74),(-681,91),(-691,101)]),
        (12,[(-600,64),(-600,75),(-595,86),(-585,104)]),
        (10.3,[(-643,83),(-634,101),(-630,117),(-620,135),(-627,150),(-631,166)]),
        (10.8,[(-778,168),(-771,182),(-775,202),(-774,220),(-769,234),(-753,251)]),
        (11.2,[(-705,164),(-700,184),(-701,207),(-706,223),(-702,242)]),
        (10.3,[(-612,178),(-615,194),(-609,211),(-614,233),(-627,252)]),
        (9.3,[(-659,222),(-667,238),(-660,266),(-656,280),(-663,301),(-658,322),(-654,336)]),
        (9,[(-790,328),(-790,338.7)]),(9,[(-686,325),(-686,338.7)]),(9,[(-572,330),(-572,338.7)]),
        (9.1,[(-778,156.9),(-778,169.3)]),(8.9,[(-688,142.8),(-684,158.1)]),
        (4.36,[(-810,209),(-805,209)]),(4.36,[(-779,209),(-774,209)]),
        (7.8,[(-658,221),(-655,231),(-647,234),(-626,230),(-614,218)]),
        (6.4,[(-791,244),(-796,260),(-781,267),(-770.64,267)]),
    ]
    # A local bucket index allows placement to use actual curved path limits.
    bins={}
    def mark(x,y,r):
        bins.setdefault((int(x//10),int(y//10)),[]).append((x,y,r))
    def gap(x,y,r):
        def sep(i,j):return bins.get((int(x//10)+i,int(y//10)+j),())
        for i in range(-2,3):
            for j in range(-2,3):
                for u,v,w in sep(i,j):
                    if (x-u)**2+(y-v)**2<(r+w)**2:return False
        return True
    samples=[]
    for i,(w,keys) in enumerate(roads):
        points=[Vector(t) for t in keys]
        vs=[]
        for j in range(len(points)-1):
            A=points[max(0,j-1)];B=points[j];C=points[j+1];D=points[min(len(points)-1,j+2)]
            n=max(2,round((C-B).length/1.86))
            vs.extend(SkyCurve._k(A,B,C,D,k/n) for k in range(n))
        vs.append(points[-1])
        defs=[]
        h=.174+i*.00085
        for k,v in enumerate(vs):
            U=(vs[min(len(vs)-1,k+1)]-vs[max(0,k-1)]).normalized();N=Vector((-U.y,U.x))
            defs.append((v,N))
            mark(v.x,v.y,w*.5+.15)
            if k%9==4 and i<11:samples.append((v,N,w))
        for k,u in ((0,-1),(-1,1)):
            v,N=defs[k];d=Vector((N.y,-N.x))
            tail=(v+u*.223*d,N)
            if u>0:defs.append(tail)
            else:defs.insert(0,tail)
        def strip(a,b,z,m):
            p.strip(m,[[(*(v+N*d),z) for d in (a,b)] for v,N in defs])
        strip(-w/2,w/2,h,'pave' if i<3 or i%2==0 else 'sandstone')
        for sign in (-1,1):
            p.strip('stone',[[(*(v+N*sign*(w/2)),z) for z in ((h,.005) if sign>0 else (.005,h))] for v,N in defs])
            mid=sign*w*.455
            strip(mid-.35,mid+.35,h+.005,'limestone')
            strip(mid-.046,mid+.046,h+.008,'copper')
        for k,(v,N) in enumerate(defs):
            if not k%4 and i<11:
                U=atan2(N.y,N.x)
                p.B('limestone',v.x,v.y,h+.002,w*.825,.045,.004,U)
    # Forecourts are real raised slabs, including under independent props.
    pads=[
        (-778,107,28.8,17,0),(-778,161,20.9,9,0),(-692,103.6,38,13,-.106),(-688,148.7,30,13,-.106),
        (-584.35,110.33,32.8,12,-.237),(-570,193.78,30.9,12,.169),(-609.42,264.34,35.74,12,-.153),
        (-742,180.17,27,13,0),(-658,165,20.4,12,0),(-738,255,26.9,14,0)]
    for i,(x,y,w,d,a) in enumerate(pads):
        h=.206+i*.00037
        p.B('limestone',x,y,h/2,w,d,h,a)
        for j in (-1,1):
            p.B('brass',x-j*.43*d*sin(a),y+j*.43*d*cos(a),h+.003,w-.7,.106,.006,a)
        for xx in range(-int(w*.46),int(w*.46)+1,3):
            for yy in range(-int(d*.44),int(d*.44)+1,3):mark(x+xx*cos(a)-yy*sin(a),y+xx*sin(a)+yy*cos(a),2.15)
    # Flower-of-wind roundels at junctions, placed flush with the walking plane.
    for i,(x,y,rad) in enumerate(((-754,92,8),(-678,88,7.6),(-638,84,7.7),(-592,99,7.6),(-779,169,8.42),
        (-705,164,9),(-630,166,8.43),(-606,181,7.3),(-792,244,8.03),(-698,244,8.8),(-657,246,8),(-660,325,6))):
        p.C('limestone',x,y,.111,rad,.199,36)
        for rad1,m in ((rad*.97,'brass'),(rad*.91,'jade'),(rad*.69,'brass')):
            p.arc(m,x,y,.217,rad1,.112,0,T,36)
        for j,t in enumerate(ang(12,.127*i)):
            u,v,_=xy(x,y,rad*.469,t);a=rad*.26
            p.raw('jade' if j%2 else 'terra',[(u+cos(t)*a,v+sin(t)*a,.219),
                (u+cos(t+pi/2)*a*.31,v+sin(t+pi/2)*a*.31,.219),(u-cos(t)*a,v-sin(t)*a,.219),
                (u+cos(t-pi/2)*a*.287,v+sin(t-pi/2)*a*.287,.219)],[(0,1,2,3)])
        p.star('gold',x,y,.221,rad*.221,8,.127*i,depth=.004)
        mark(x,y,rad)
    s.put(p,'WN | Scalloped promenades and rose plazas',-s.x,-s.y)
    # Planting envelopes use each venue's own heading and an independent radius.
    rects=[(-778,137,22.1,22.1,0),(-690,126,31.21,19.71,-.106),(-580,128,17.991,14.771,-.237),
           (-574,217,22.59,19.72,.169),(-605,293,34.54,26.2,-.153),
           (-738,297,69.822,27.79,0),(-738,266,33.1,7.96,0),(-792,209,13.81,20,0)]
    def clear(x,y,r):
        if x-r<-824.8 or x+r>-530.2 or y-r<55.3 or y+r>339.7:return False
        for a,b,u,v,t in rects:
            if abs((x-a)*cos(t)+(y-b)*sin(t))<u+r and abs((y-b)*cos(t)-(x-a)*sin(t))<v+r:return False
        if any(hypot(x-a,y-b)<R+r for a,b,R in ((*LIFT,25.2),(*HERON,27.12))):return False
        return gap(x,y,r)
    rnd=Random(18711);lamps=0;seats=0
    for j,(v,N,w) in enumerate(samples):
        sign=-1 if j%2 else 1
        x,y=v+N*sign*(w/2+1.064)
        if clear(x,y,.843):
            _lamp(r,x,y,.016,4.613+rnd.random()*.792);mark(x,y,.87);lamps+=1
        if j%3==0:
            x,y=v-N*sign*(w/2+1.72)
            if clear(x,y,1.361):
                a=atan2(sign*N.x,-sign*N.y)
                r.B('stone',x,y,.119,3.482,2.091,.212,a)
                _bench(r,x,y,.226,a);mark(x,y,1.75);seats+=1
    s.put(r,'WN | Bronze lamps and cedar benches',-s.x,-s.y)
    r=P();trees=flowers=0
    # Deliberately irregular groves; 2D clearance is checked before each root.
    for i in range(3100):
        x=rnd.uniform(-819,-533);y=rnd.uniform(57.6,338.1)
        h=rnd.uniform(5.19,11.71)
        v=h*.321
        if not clear(x,y,v+.321):continue
        mark(x,y,v*.96)
        if i%8==0:_pinus(r,x,y,.04,h,'wn_fern')
        else:
            r.C('wood',x,y,.285*h,.026*h,.57*h,7,.014*h)
            m=rnd.choice(('wn_fern','grass_dark','leaf','leaf','jade','leaf_light','leaf_light','flower'))
            for k in range(5):
                a=2.39996*k+.811*i
                u,vv,_=xy(x,y,h*(.091+.059*sin(k*2.39)),a)
                b=h*(.524+.071*k)
                if k<3:r.P('wood',(x,y,.354*h),(u,vv,b),.012*h,5)
                r.orb(m if k!=3 else 'leaf_light',u,vv,b,.157*h,.162*h,.183*h,6,3)
            r.orb('leaf',x,y,.197,.861,.852,.428,6,3)
        trees+=1
        if trees>=202:break
    for i in range(2400):
        x=rnd.uniform(-822.64,-533.1);y=rnd.uniform(56.8,337.4)
        h=rnd.uniform(.7,1.47)
        if not clear(x,y,h+.04):continue
        mark(x,y,h*.94)
        r.orb(rnd.choice(('leaf','grass_dark','leaf_light','wn_fern')),x,y,.317*h,h,.853*h,.567*h,7,4)
        if i%3==0:
            col=rnd.choice(('wn_linen','rose','peach','lavender'))
            for k in range(3):
                r.orb(col,x+cos(2.1*k)*.481*h,y+sin(2.1*k)*.418*h,h*.741,h*.241,h*.239,h*.218,6,3)
        flowers+=1
        if flowers>=415:break
    s.put(r,'WN | Acer grove and underplanting',-s.x,-s.y)
    s.c['street_lanterns']=lamps;s.c['planted_trees']=trees;s.c['shrub_group_count']=flowers;s.c['street_benches']=seats
    return s


def _glyph(p,letters,text,x,y,z,size,material='light',vertical=False):
    for k,ch in enumerate(text):
        v,f=letters._letter(ch)
        if not v or not f:continue
        off=1.14*(k-(len(text)-1)/2)
        coords=[(x+size*(u+(0 if vertical else off)),y,z+size*(w-(off if vertical else 0))) for u,w in v]
        p.raw(material,coords,f)

def _blades(s,letters):
    # Distinct wayfinding. Paired enamel signboards carry the two halves of
    # a short Chinese name; the main Latin marquee remains visible obliquely.
    spec={
     'mirrors':('七曜镜宫',6.14,-21.88,3.19,.94,'wn_plum'),
     'arcade':('云沸长廊',12.02,-18.04,4.91,1.12,'wn_petrol'),
     'post':('风笺驿站',10.61,-13.9,4.43,1.05,'wn_cranberry'),
     'kiln':('融霞作坊',10.46,-18.86,4.68,1.07,'terra'),
     'diorama':('掌心群山',13.06,-24.91,5.11,1.16,'wn_azurite'),
     'cloud-lift':('凌霄观云',5.818,-20.97,3.54,.825,'wn_petrol'),
     'sky-cycles':('逐风空骑',13.99,-29.961,8.881,.766,'wn_azurite')}
    if s.id not in spec or not letters:return
    text,ux,y,z,h,colour=spec[s.id]
    if not letters._letter(text[0])[1]:return
    p=P()
    for i,t in enumerate((-1,1)):
        x=t*ux
        p.B('brass',x,y,z,1.44*h,.192,2.99*h)
        p.B(colour,x,y-.104,z,1.317*h,.056,2.861*h)
        p.B('ink',x,y-.147,z,1.164*h,.038,2.504*h)
        for k in (-1,1):
            p.orb('gold',x,y-.186,z+k*h*1.363,.087,.069,.087,8,4)
            p.P('copper',(x,y+.089,z+k*h*1.28),(x,y+1.034,z+k*h*1.28),.082,6)
            p.B('gold',x,y,z+k*1.493*h,1.59*h,.291,.049*h)
        for k in (-1,1):
            p.orb('light',x+k*.624*h,y-.173,z+.132*h,.041,.033,.119,7,4)
        _glyph(p,letters,text[2*i:2*i+2],x,y-.178,z,h,'light',True)
    s.put(p,'WN | Twin enamel legends')
    s.c['cn_legend']=text

def _spray(p,x,y,z,w,shade,seed):
    r=Random(seed);p.B('wn_petrol',x,y,z+.28,w,1.066,.56)
    p.B('gold',x,y,z+.567,w+.1,1.162,.065)
    p.B('grass_dark',x,y,z+.614,w-.13,.989,.067)
    for j in range(9):
        u=x+(j/8-.5)*(w-.38);v=y+r.uniform(-.226,.226)
        p.orb('leaf' if j%2 else 'leaf_light',u,v,z+.735,.39,.4,.327,6,4)
        for k in range(3):
            h=z+r.uniform(1.056,1.424);dx,dy=r.uniform(-.17,.17),r.uniform(-.24,.23)
            p.P('wn_fern',(u,v,z+.72),(u+dx,v+dy,h),.018,5)
            p.orb(shade if k else 'cream',u+dx,v+dy,h,.132,.127,.185,6,3)

def _portico(s):
    """Different gateways give each fitted interior its own street silhouette."""
    p=P()
    if s.id=='mirrors':
        for sign in (-1,1):
            _spray(p,sign*11.18,-22.48,.206,4.49,'lavender',311+sign)
            for j in (-1,1):
                u=sign*21.013;v=j*21.01
                p.C('wn_plum',u,v,.648,1.157,.704,8,1.02)
                for h in (1.17,6.377,7.259):p.C('gold',u,v,h,.95,.153,8)
            for z in (.932,4.512):
                p.B('wn_pearl',sign*12.09,-21.209,z,17.994,.063,.039)
        for j in range(8):
            for i in range(8):
                x=i*6-21;y=j*6-21
                # Illuminated pilasters outline split paths without occupying
                # a cell centre or disclosing the solution.
                if i not in (0,7) and j not in (0,7):
                    for a in (pi/4,5*pi/4):
                        u,v,_=xy(x,y,.204,a)
                        p.B('wn_pearl',u,v,2.724,.07,.057,3.512,a)
                    p.C('wn_pearl',x,y,4.841,.268,.071,8)
                if i<7 and j<7:
                    p.arc('wn_pearl' if (i+j)%3==0 else 'brass',x+3,y+3,.324,.974,.046,0,T,18)
                    for q in range(4):
                        u,v,_=xy(x+3,y+3,1.052,q*pi/2)
                        p.C('gold',u,v,.328,.116,.028,4)
        for x in (-19.333,19.333):
            for j in range(7):
                y=(j-3)*6
                p.B('wn_pearl',x,y,.337,.062,4.688,.031)
    elif s.id=='post':
        # Short cantilever canopy below the narrow clock, with filigreed rims.
        for j in range(8):
            t=j/7
            y=-13.3-3.169*t
            p.arch('brass' if j in (0,7) else 'wn_cranberry',0,y,4.493,4.388,1.518,.125,.098,20)
        for j in range(16):
            a=j*pi/16;b=(j+1)*pi/16
            def pt(t,y):return (4.398*cos(t),y,4.584+1.558*sin(t))
            p.raw('wn_transom' if j%3 else 'wn_cranberry',[pt(a,-16.465),pt(a,-13.275),pt(b,-13.275),pt(b,-16.465)],[(0,1,2,3)])
            if j%2==0:p.orb('light',*pt(a,-16.51),.1,n=7,rings=4)
        for sign in (-1,1):
            x=4.398*sign
            p.P('brass',(x,-16.624,4.514),(x,-13.16,4.514),.084)
            p.pipe('wn_cranberry',[(x,-13.235,2.631),(x,-14.241,3.753),(x,-15.031,4.282),(x,-16.48,4.514)],.112)
            _spray(p,sign*12.36,-14.776,.207,5.19,'coral',448+sign)
        # Painted brass postage-motif inlay on the floor under the canopy.
        p.B('brass',0,-15.939,.242,4.662,2.523,.015)
        p.B('cream',0,-15.939,.253,4.496,2.359,.015)
        p.pipe('wn_cranberry',[(-2.18,-14.837,.27),(0,-16.17,.27),(2.18,-14.837,.27)],.033)
        p.C('wn_cranberry',0,-16.108,.279,.326,.066,12)
        p.star('gold',0,-16.108,.318,.241,5,depth=.013)
        for x in (-8.174,8.174):s.light('counter',x,5.931,4.58,3.36,222,(1,.717,.396))
    elif s.id=='arcade':
        for j in (-1,1):
            _spray(p,j*14.619,-18.61,.209,5.67,'peach',599+j)
            # Two small café tables as sheltered pavement seating.
            _table(p,j*10.64,-21.16,.211,j*.097,'linen')
            for u in (20,26):
                x=j*u
                p.B('wn_petrol',x,-17.424,2.109,4.11,.737,.351)
                for k in range(8):
                    r=.313+.08*cos(k*2.37)
                    p.orb('leaf_light' if k%3 else 'flower',x+(k-3.5)*.441,-17.528,2.419,r,r,.318,7,4)
        for yy in (-10,0,10):
            s.light('market arcade',0,yy,7.63,6.5,1040,(1.,.79,.544))
            for u in (-1,1):
                for k in range(3):
                    p.pipe('brass',[(4.292*u,yy+(k-1)*1.482,3.533),(4.292*u,yy+(k-1)*1.482,3.883),(4.481*u,yy+(k-1)*1.482,3.995),(5.36*u,yy+(k-1)*1.482,3.85)],.041)
                    p.orb('light',4.292*u,yy+(k-1)*1.482,3.333,.18,.18,.262,8,4)
    elif s.id=='kiln':
        for j in (-1,1):
            _spray(p,j*12.478,-19.65,.209,4.317,'peach',423+j)
            for k in range(4):
                x=j*(4.776+2.33*k)
                p.P('brass',(x,-18.265,6.57),(x,-20.076,6.164),.062)
                p.P('brass',(x,-20.076,6.164),(x,-20.076,5.72-.135*k),.063)
                p.orb(('wn_amber','wn_transom','wn_honey','wn_bottle')[k],x,-20.076,5.077-.135*k,.495,.456,.601,12,7)
                p.C('gold',x,-20.076,5.641-.135*k,.168,.114,9)
            s.light('glass bench',j*8.3,-1.67,5.546,4.046,515,(1,.651,.424))
    elif s.id=='diorama':
        for j in (-1,1):
            _spray(p,j*13.69,-25.531,.21,5.775,'lavender',691+j)
            for k in range(4):
                X=j*(5.08+k*1.796);yy=-25.319
                h=2.073+1.264*(.5+.5*cos(k*2.17))
                p.B('sandstone',X,yy,h*.5+.225,1.482,1.3,h)
                p.B('wn_petrol',X,yy,h+.178,1.625,1.381,.195)
                p.C('gold',X,yy,h+.366,.634,.279,10)
                p.orb('wn_pearl' if k%2 else 'glass',X,yy,h+.823,.589,n=9,rings=4)
                p.B('gold',X,yy-.682,h*.539,1.014,.05,.222)
        for z,mat_name in ((6.711,'brass'),(7.761,'wn_petrol')):
            for a in (-1,1):p.B(mat_name,a*17.64,-24.45,z,27,.185,.129)
        for x in (-20.98,20.98):s.light('side model',x,0,7.814,10.34,1858,(.93,.952,1.0))
    if p.d:s.put(p,'WN | Street window fittings and bronze trim')

def _bike_station(s):
    p=P()
    # At street level the open waiting room contains marked helmet lockers,
    # luggage shelves, an information window and a small repair bench.
    for side in (-1,1):
        x=side*24.54
        p.B('limestone',x,-30.49,.254,7.917,10.61,.075)
        for u in (-1,1):
            for v in (-1,1):
                _col(p,x+u*3.078,-30.5+v*4.508,.286,4.815,.276,'wn_petrol')
        p.roof('wn_azurite',x,-30.5,[(4.949,7.637,10.318),(5.291,7.744,10.344),(6.461,3.319,8.05)])
        p.B('brass',x,-30.5,6.532,3.502,8.125,.164)
        p.B('wood',x,-26.539,1.815,6.013,.937,3.045)
        for i in range(5):
            for j in range(8):
                X=x+(j-3.5)*.708;z=.719+i*.579
                p.B('jade' if (i+j)%2 else 'wn_azurite',X,-27.066,z,.66,.114,.548)
                p.B('brass',X,-27.135,z+.081,.201,.041,.118)
                p.B('cream',X,-27.159,z+.081,.153,.019,.071)
                p.P('darkwood',(X-.186,-27.115,z-.042),(X-.186,-27.2,z-.042),.051,7)
        _desk(p,x,-32.527,.296,5.331,1.407,.988)
        _stool(p,x-1.46,-31.11,.296,'wn_petrol')
        _stool(p,x+1.46,-31.11,.296,'coral')
        s.sign('HELMETS' if side<0 else 'WORKSHOP',x,-35.797,4.641,6.119,1.062)
        for j in (-1,1):
            p.P('brass',(x+j*2.847,-35.702,4.792),(x+j*2.847,-34.96,4.793),.068)
        _lamp(p,x+side*4.642,-34.871,.211,4.416)
    for z,r,m in ((10.181,.157,'brass'),(10.432,.139,'wn_petrol')):
        p.P(m,(-19.756,-29.32,z),(19.756,-29.32,z),r)
    for j in range(-5,6):
        x=j*3.614
        p.P('brass',(x,-25.393,10.522),(x,-25.393,11.425),.039)
        p.pipe('gold',[(x,-30.1,10.966),(x,-27.04,11.331),(x,-22.47,11.888),(x,-19.399,12.319)],.061)
    for j in (-1,1):
        for k in range(2):
            _bench(p,j*(5.431+5.429*k),-26.791,.212,-j*.067)
        x=j*15.516
        p.B('wn_petrol',x,-26.82,1.411,3.259,.354,2.399)
        p.B('ivory',x,-27.021,1.411,3.055,.11,2.202)
        curve=SkyCurve()
        p.pipe('wn_cranberry',[(x+v.x*.0199,-27.111,1.494+v.y*.0267) for v in curve.p[:-1:6]],.034,5,True)
        for i in range(5):
            v=curve.pos(curve.L*i*.2)
            p.orb('gold',x+v.x*.0199,-27.139,1.494+v.y*.0267,.075,.041,.075,8,4)
        p.B('brass',x,-26.82,2.647,3.478,.533,.141)
        _sign(s.c,'ROUTE',*s.W(x,-27.155,2.322),.263)
    # Two-stop glass lift between the descending stairs. Its upper landing
    # reaches the gap in the station rail; the lower door opens toward the plaza.
    x=0.;y=-31.587
    p.B('stone',x,y,.317,3.432,2.517,.22)
    p.B('wn_petrol',x,y,9.347,3.513,2.599,.303)
    p.B('brass',x,y,9.525,3.612,2.679,.083)
    p.B('brass',x,y,6.652,3.393,2.506,.191)
    for a in (-1,1):
        p.B('wn_transom',a*1.574,y,4.821,.068,2.293,8.792)
        for j in (-1,1):
            p.B('wn_petrol',a*1.586,y+1.158*j,4.794,.205,.205,9.11)
        p.B('brass',a*1.417,y,4.641,.049,.223,8.838)
        p.B('cream',a*1.519,y,3.417,.155,2.275,.082)
    for sign,dz in ((-1,.244),(1,6.748)):
        V=y+sign*1.199
        for j in (-1,1):
            p.B('copper',j*1.13,V,dz+1.11,.129,.179,2.253)
            p.B('wn_ice',j*.534,V,dz+1.122,1.038,.119,2.222)
            p.B('brass',j*.579,V+sign*.071,dz+.974,1.004,.036,.067)
            p.B('wn_petrol',j*1.38,V,dz+1.116,.342,.169,2.234)
        p.B('ink',0,V,dz+2.334,3.306,.182,.233)
        p.B('brass',0,V,dz+.035,2.624,.366,.064)
        p.B('ink',1.36,V+sign*.105,dz+1.086,.171,.069,.358)
        for j in (-1,1):p.orb('light',1.36,V+sign*.155,dz+1.076+.082*j,.041,n=6,rings=3)
    for yy,zz,hh in ((y+1.19,3.57,6.199),(y-1.19,5.941,6.421)):
        p.B('wn_transom',0,yy,zz,3.033,.081,hh)
    for zz in (3.51,4.76,5.98,8.996):
        p.B('wn_petrol',0,y-1.271,zz,3.151,.065,.108)
    s.sign('LIFT',0,y-1.342,3.067,2.788,.656)
    s.put(p,'WN | Boarding furniture and route boards')
    for side in (-1,1):
        x=24.54*side;y=-32.527;h=1.284
        p=P()
        if side<0:
            c=s.prop('cycle-helmets','逐风车径 · 三色风帽',(x,y,h),'三只披风式头盔、金属边、软衬、皮革带扣和木托。')
            p.B('lightwood',0,0,.05,3.389,.932,.1)
            for k in range(3):
                u=(k-1)*1.03
                p.C('ink',u,0,.171,.261,.142,14)
                p.prof(('wn_petrol','wn_cranberry','cream')[k],u,0,
                       [(.208,.318),(.271,.366),(.414,.344),(.49,.301),(.56,.187),(.585,.049)],14,ys=1.115)
                p.orb('brass',u,-.267,.266,.344,.239,.042,9,4)
                for d in (-1,1):
                    p.orb('copper',u+d*.31,-.107,.286,.059,n=7,rings=4)
                    p.P('darkwood',(u+d*.308,-.118,.269),(u+d*.206,-.231,.102),.027)
        else:
            c=s.prop('cycle-service','逐风车径 · 气筒与轮圈',(x,y,h),'检修展示台的铜气筒、辐条轮组、折尺和机油瓶。')
            p.B('wn_petrol',0,0,.049,3.594,1.061,.098)
            p.R('rubber',-.816,0,.614,.486,.063,24,'Y')
            p.R('brass',-.816,0,.614,.425,.019,24,'Y')
            for a in ang(16):
                p.P('copper',(-.816,0,.614),(-.816+.421*cos(a),0,.614+.421*sin(a)),.012,5)
            p.P('slate',(-.816,-.084,.614),(-.816,.083,.614),.077,10)
            p.C('copper',.41,.06,.456,.121,.716,12)
            p.C('brass',.41,.06,.95,.036,.271,8)
            p.P('darkwood',(.154,.06,1.084),(.666,.06,1.084),.043,7)
            p.pipe('rubber',[(.41,.06,.196),(.227,-.218,.263),(.153,-.281,.829),(-.179,-.253,.958),(-.417,-.094,.816)],.023,6)
            for j in range(4):
                p.B('lightwood',.931,-.212+.115*j,.137,.827,.071,.077)
                p.C('gold',.931+.363*(-1)**j,-.212+.115*j,.181,.04,.02,6)
            _vase(p,1.267,.255,.099,.183,'wn_amber')
        s.put(p,'WN | Cycling counter service set',x,y,h,c=c)

def _pool_catalogue(s,letters):
    p=P()
    # The engraved score plate describes the rhythm of the mechanical wings.
    for side in (-1,1):
        x=8.015*side;y=-24.159
        p.B('wn_petrol',x,y,.786,2.553,.591,1.054)
        p.B('brass',x,y,1.357,2.726,.722,.122)
        p.B('wn_azurite',x,y,1.989,3.412,.197,1.183)
        p.B('gold',x,y,2.647,3.643,.391,.138)
        if letters and letters._letter('鸣')[1]:
            _glyph(p,letters,'鸣汀水舞',x,y-.129,2.231,.491,'wn_pearl')
        _sign(s.c,'WHITE HERON',*s.W(x,y-.133,1.711),.272)
        for i in range(8):
            x0=x+(i-3.5)*.284
            p.B('brass',x0,y-.306,.937,.143,.046,.142+.117*(i%5))
        for j in (-1,1):
            p.orb('light',x+j*1.579,y,2.77,.105,n=7,rings=4)
    s.put(p,'WN | Mechanical heron programme')


def build():
    _palette()
    try:
        import indoor_detail as letters
    except ImportError:
        letters=None
    if letters:letters._font()
    try:
        for method in (_maze,_market,_post,_lift,_heron,_kiln,_cycles,_diorama,_marsh,_roads):
            site=method()
            _blades(site,letters)
            _portico(site)
            if site.id=='sky-cycles':_bike_station(site)
            if site.id=='heron':_pool_catalogue(site,letters)
    finally:
        if letters:
            letters._letter.cache_clear()
            if letters._fontfile is not None:letters._fontfile.close()

