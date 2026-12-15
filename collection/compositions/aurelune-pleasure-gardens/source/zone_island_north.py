"""LYTHOMERE — Cloud Island North / 云镜岛北翼.

Architectural scale in metres; +Y north. Independent attraction modules share
the park fabrication vocabulary. No downloaded meshes, screen art or audio.
The northern district is bounded by x 530..825 and y 55..340.

build() is additive; call motion_island_north.apply() afterwards if desired.
The decorated stage, ride and motion assemblies are exhibition models only.
"""
from park_common import *
from zone_thrills import _Parts, _seat, _arc, _star, _e, _f, _X, _Y, _Z, _steps
from mathutils import Quaternion, Matrix
import math, random, bisect
from math import pi,sin,cos,sqrt,atan2,radians,hypot
T=2*pi
X,Y,Z=_X,_Y,_Z

def V(x,y,z=0):return Vector((x,y,z))
def _a(slug,title,kind,x,y,desc,entry=None):
    c=asset('island-north','cloud-'+slug,title,kind,(x,y,0),desc)
    if entry:c['entry_xyz_m']=list(entry)
    return c

class _Kit(_Parts):
    def slab(self,s,m,vs,d=.15):
        vs=[Vector(o) for o in vs]
        n=len(vs)
        normal=(vs[1]-vs[0]).cross(vs[2]-vs[0])
        if normal.length<1e-7:return
        off=normal.normalized()*d
        self.put(s,m,vs+[p-off for p in vs],[tuple(range(n)),tuple(reversed(range(n,2*n)))]+
                 [(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)])
    def arc(self,s,c,r,m,w,a=0,b=T,n=36,u=X,v=Y):
        self.rail(s,_arc(c,r,a,b,n,u,v),w,m,7)
    def orb(self,s,p,sc,m,n=10,l=5,x=X,y=Y,z=Z):
        if isinstance(sc,(float,int)):sc=(sc,)*3
        p=Vector(p);x=x*sc[0];y=y*sc[1];z=z*sc[2]
        vs=[p-z]
        for j in range(1,l):
            t=-pi/2+j*pi/l
            for i in range(n):
                a=i*T/n;vs.append(p+z*sin(t)+(x*cos(a)+y*sin(a))*cos(t))
        vs.append(p+z);fs=[]
        for i in range(n):
            k=(i+1)%n
            fs.append((0,1+k,1+i))
            for j in range(l-2):
                q=1+j*n;fs.append((q+i,q+k,q+k+n,q+i+n))
            q=1+(l-2)*n;fs.append((q+i,q+k,len(vs)-1))
        self.put(s,m,vs,fs)
    def tier(self,s,p,layers,n=32):
        for r0,r1,z0,z1,m in layers:self.disk(s,Vector(p)+Z*((z0+z1)/2),r0,z1-z0,m,n,r1)
    def joints(self,s,pts,m,sig=.06):
        for q in pts:self.orb(s,q,sig,m,8,4)
    def leaves(self,s,p,r,h,m0,m1,n=12):
        for i in range(n):
            a=T*i/n;q=Vector(p);u=_e(a);v=_f(a)
            self.slab(s,m0 if i%2 else m1,[q,q+u*.51*r-v*.13*r+Z*.58*h,q+u*r+Z*h,
                     q+u*.52*r+v*.18*r+Z*.63*h],.044)

def _glass():
    # Distinct translucent glazing; the shared solid cyan remains spandrel enamel.
    m=mat('island_cyan_glaze','#8FC7C6',metallic=.12,roughness=.22)
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Alpha'].default_value=.33
    if hasattr(m,'surface_render_method'):m.surface_render_method='DITHERED'
    return m

def _tile(s,b,x,y,w,d,z,step,m):
    for i in range(1,math.ceil(w/step)):
        b.box(s,(x-w/2+i*step,y,z),(.038,d,.015),m)
    for i in range(1,math.ceil(d/step)):
        b.box(s,(x,y-d/2+i*step,z),(w,.038,.015),m)

def _walk(b,x,y,w,rise=.21,depth=3.4):
    q=V(x,y,.186);a=q-X*w*.5;b0=q+X*w*.5
    c=b0+Y*depth+Z*rise;d=a+Y*depth+Z*rise
    b.facet('shallow stone landing','limestone',[a,b0,c,d],.12)
    for i in (-1,1):
        p=q+X*i*(w*.5-.17)
        b.bar('threshold trim',p+Z*.022,p+Y*depth+Z*(rise+.022),.049,'brass',7)

def _bench(b,p,angle=0,w=2.1):
    q=Vector(p);u=_e(angle);v=_f(angle)
    for s in (-1,1):
        b.box('bench feet',q+u*s*w*.38+Z*.28,(.14,.66,.56),'deep_jade',u,v)
        b.bar('bench braces',q+u*s*w*.38+v*.29+Z*.21,q+u*s*w*.38+v*.36+Z*1.09,.062,'copper',7)
    for j in range(4):
        b.box('slatted benches',q+v*(j-1.5)*.166+Z*.59,(w,.148,.076),'lightwood',u,v)
    for h in (.81,.99):
        b.box('slatted benches',q+v*.34+Z*h,(w,.082,.14),'wood',u,v)

def _post(b,p,h=4,m='jade'):
    p=Vector(p)
    b.tier('column',p,[(.42,.36,0,.41,'stone'),(.31,.29,.41,.58,'gold'),
                    (.228,.16,.58,h-.38,m),(.24,.34,h-.39,h-.11,'brass'),(.42,.42,h-.11,h,'cream')],10)
def _lamp(b,p,h=4.7):
    p=Vector(p);q=p+Z*h
    b.tier('lantern',p,[(.33,.28,0,.4,'stone'),(.17,.106,.4,h,'ink'),(.33,.27,h,h+.14,'gold'),
                    (.237,.31,h+.14,h+.78,'light'),(.41,.16,h+.78,h+1,'deep_jade'),(.12,.025,h+.96,h+1.26,'brass')],9)
    for a in (0,pi/2,pi,3*pi/2):
        b.bar('lamp cage',q+_e(a)*.253,q+_e(a)*.34+Z*.8,.026,'brass',6)

def _crest(b,p,r,m='brass',norm=-Y):
    p=Vector(p);v=Z.cross(norm)
    b.arc('enamel emblem',p,r,m,.043*r,0,T,36,v,Z)
    for i in range(8):
        u=v*cos(i*pi/4)+Z*sin(i*pi/4)
        b.bar('emblem ray',p+u*.13*r,p+u*(.84 if i%2==0 else .57)*r,.093*r,m,6,.018*r)
    b.bar('pearl',p-norm*.04*r,p+norm*.13*r,.163*r,'light',12)

def _boxhall(c,x,y,w,d,h,door,brand,tint,wall,ground='limestone',glass=True):
    """True hollow hall. South facade is built on either side of a portal."""
    b=_Kit(c,brand+' | exterior');x0=x-w/2;x1=x+w/2;y0=y-d/2;y1=y+d/2
    b.box('foundation',(x,y,.19),(w+.71,d+.72,.36),'stone')
    b.box('walking floor',(x,y,.377),(w+.23,d+.046,.045),ground)
    _walk(b,x,y0-3.45,door+.42,.215,3.46)
    b.box('solid rear',(x,y1-.24,(h+.39)/2),(w,.48,h-.39),wall)
    gl=_glass()
    for s in (-1,1):
        xx=x+s*(w*.5-.245)
        b.box('return plinth',(xx,y,1.35),(.49,d,1.9),wall)
        for i in range(8):
            yy=y0+d*(i+.5)/8
            b.box('side lights',(xx,yy,h*.54),(.22,d/8-.09,h*.64),
                  gl if glass and i%3!=0 else tint)
        b.box('side crown',(xx,y,h*.87),(.48,d,.26*h),wall)
        for i in range(9):
            yy=y0+d*i/8
            b.box('buttress',(xx,yy,h*.5),(.87,.78,h),'ivory')
            b.box('mullion',(xx+s*.46,yy,h*.58),(.087,.198,h*.72),'copper')
            b.box('shoe',(xx,yy,1.16),(1.16,1.11,2.06),'sandstone')
        span=(w-door)/2;mid=x+s*(w+door)/4
        b.box('front plinth',(mid,y0+.225,1.09),(span,.47,1.42),wall)
        b.box('front transom',(mid,y0+.225,h*.788),(span,.47,h*.425),wall)
        for j in range(5):
            a=x+s*(door*.5+span*(j+.5)/5)
            b.box('storefront',(a,y0+.224,(1.69+h*.60)/2),(span/5-.14,.24,h*.60-1.69),gl if glass else 'navy')
            b.box('storefront mullion',(a,y0+.052,h*.345),(.096,.117,h*.49),'brass')
            b.box('storefront belt',(a,y0+.047,h*.414),(span/5,.183,.154),'brass')
        for j in range(6):
            a=x+s*(door*.5+span*j/5)
            b.box('front piers',(a,y0+.068,h*.5),(.54,.81,h),'ivory')
            b.box('pilaster flute',(a,y0-.39,h*.563),(.214,.143,h*.802),tint)
        for a,dz in ((.32,0),(.62,.1),(.88,0)):
            b.box('lintel band',(mid,y0-.052,max(h*.6,a*h)+dz),(span,.28,.18),'gold' if a==.88 else tint)
    b.box('portal over',(x,y0+.205,(h+6.42)/2),(door,.49,h-6.42),tint)
    b.box('cornice',(x,y0-.08,h-.2),(w+.78,1.01,.42),tint)
    b.box('marquee canopy',(x,y0-1.63,5.93),(door+4.92,3.47,.47),tint)
    b.box('marquee gilt',(x,y0-3.42,5.94),(door+5.08,.13,.28),'brass')
    b.box('enamel logo',(x,y0-3.46,6.89),(door+2.92,.36,1.65),'deep_jade')
    label(brand+' | marquee',brand,(x,y0-3.66,6.89),min(1.08,1.56*(door+1)/len(brand)),'cream',c)
    for s in (-1,1):
        _post(b,(x+s*(door*.5+1.62),y0-2.88,.179),5.57,tint)
        _crest(b,(x+s*(w*.32),y0-.49,h*.745),min(1.79,h*.105),'brass')
    for i in range(11):
        q=V(x+(i-5)*(door+2)/10,y0-3.21,5.61)
        b.disk('entry lamps',q,.104,.21,'light',10)
    b.bake()

def _desk(b,p,w,accent):
    p=Vector(p)
    b.box('counter joinery',p+Z*.63,(w,1.43,1.26),accent)
    for i in range(int(w/.38)):
        b.box('counter reeding',p+X*(-w*.5+.19+i*.38)-Y*.736+Z*.65,(.09,.062,1.04),'brass')
    b.box('work surface',p+Z*1.361,(w+.25,1.62,.162),'cream')
    for s in (-1,1):
        q=p+X*s*w*.28+Z*1.53
        b.disk('terminal',q,.16,.26,'ink',10)
        b.box('monitor',q+Z*.41,(.96,.21,.64),'ink')
        b.box('display',q+Z*.42-Y*.116,(.81,.034,.51),'glass')

def _archroof(c,title,x,y,w,d,h,rise,base,other,periods=1,fold=False):
    """An extruded barrel / folded glazed crown. Every roof part uses ROOF_."""
    b=_Kit(c,'ROOF_'+title,(x,y,h));nx=periods*18;ny=12
    def q(i,j):
        u=i/nx;v=j/ny
        a=(u*periods)%1
        arch=sin(pi*a)
        if fold:arch=.24*sin(pi*u)+.76*arch
        return V(x+w*(u-.5),y+d*(v-.5),h+rise*(arch*(.79+.21*sin(pi*v))+.059*sin(2*pi*v)*sin(pi*u)))
    for i in range(nx):
        for j in range(ny):
            m=other if i%18 in (6,7,10,11) else base
            b.facet('roof panels',m,[q(i,j),q(i+1,j),q(i+1,j+1),q(i,j+1)],.213)
        if i%3==0:b.rail('rolled seams',[q(i,j)+Z*.025 for j in range(ny+1)],.111,'brass',7)
    for j in range(0,ny+1,2):
        b.rail('transverse ribs',[q(i,j)+Z*.09 for i in range(nx+1)],.156,'cream',8)
    for j in (0,ny):
        for i in range(nx):
            a=q(i,j);d1=q(i+1,j)
            if max(a.z,d1.z)<=h+.08:continue
            u=V(a.x,a.y,h-.32);v=V(d1.x,d1.y,h-.32)
            pts=[u,v,d1,a]
            b.slab('fan lights','glass',pts if not j else pts[::-1],.22)
            if i%2==0:b.bar('fanlight rays',u,a,.116,'copper',7)
        b.rail('cove trim',[q(i,j)+Z*.13 for i in range(nx+1)],.22,'deep_jade',8)
    for i in (0,nx):
        b.rail('gutter',[q(i,j) for j in range(ny+1)],.229,'jade',8)
    b.bake()

# --------------------------- Panoramic cinema ---------------------------
def _screen(c):
    """Original cel-layered landscape authored on the concave projection shell."""
    b=_Kit(c,'Orison | projection artwork')
    def pt(u,v,d=0):
        a=(u-.5)*1.995
        return V(580+(28-d)*sin(a),132+(28-d)*cos(a),1.07+v*17.72)
    def band(name,m,bottom,top,depth,n=90):
        for k in range(n):
            u=k/n;v=(k+1)/n
            b.slab(name,m,[pt(u,bottom(u),depth),pt(v,bottom(v),depth),pt(v,top(v),depth),pt(u,top(u),depth)],.021)
    def patch(name,m,u,v,w,h,d,n=32):
        for j in range(n):
            a=T*j/n;a1=T*(j+1)/n
            b.slab(name,m,[pt(u,v,d),pt(u+w*cos(a),v+h*sin(a),d),pt(u+w*cos(a1),v+h*sin(a1),d)],.017)
    colors=[mat('orison_horizon','#F6C490',roughness=.78,emission=.42),
            mat('orison_dawn','#E4A78A',roughness=.79,emission=.45),
            mat('orison_sky','#929EB5',roughness=.8,emission=.45),
            mat('orison_heights','#55718C',roughness=.8,emission=.48)]
    # Horizontal enamel strips are emitted as real geometry so the mural
    # survives a source-only rebuild or an offline glTF round-trip.
    for j in range(16):
        k=j//4;w=(j%4)/4
        c0=colors[k].diffuse_color;c1=colors[min(k+1,3)].diffuse_color
        col=tuple(c0[h]*(1-w)+c1[h]*w for h in range(3))
        m=mat('orison_strata_%02d'%j,col,emission=.78)
        band('sky %02d'%j,m,lambda u:j/16,lambda u:(j+1)/16+.001,0,58)
    patch('sun halo',mat('orison_halo','#FAD597',emission=.84),.639,.658,.055,.174,.086,56)
    patch('sun',mat('orison_sun','#FFE3AC',emission=2.1),.639,.658,.042,.132,.318,48)
    pale=mat('orison_cloud','#FFE5C9',emission=.74)
    for u,v,w in ((.205,.74,.127),(.844,.69,.08),(.43,.89,.08)):
        for j in range(4):
            patch('mist',pale,u+(.46-j*.29)*w,v+.026*sin(j*1.18),w*.492,.012+.022*sin(j*.97),.189+.021*j,18)
    def ridge(t,n):
        return .47-.087*n+.089*sin(7.97*t+1.93*n)+.074*sin(27.16*t+2.86*n)+.029*sin(82*t+1.91*n)+.015*cos(157*t)
    for j,(key,col) in enumerate((('far peaks','#9B8BA2'),('haze','#6B8391'),('headland','#417580'),('shore','#244B58'))):
        band(key,mat('orison_ridge_%d'%j,col,emission=.67),lambda u:0,lambda u:max(.05,ridge(u,j)),.46+.19*j,144)
    band('sea of cloud',mat('orison_sea','#71A7AD',emission=.65),lambda u:0,lambda u:.132+.011*cos(8*u),1.06,94)
    for i in range(15):
        hh=.014+.006*i
        patch('reflected light',pale,.639+.012*sin(i*3.35),hh,.009+.025*(i%5)/5,.0026,1.129+.013*i,12)
    for i in range(26):
        u=.017+i*.0381;qq=.08+.06*sin(17*u)
        for k in range(3):
            top=qq+.06+k*.035;r=.016-.003*k
            b.slab('forested edge','deep_jade',[pt(u-r,top-.082,1.51),pt(u+r,top-.082,1.51),pt(u,top,1.51)],.022)
    for i in range(8):
        u=.305+.026*i;v=.666+.051*sin(i*.47)
        b.rail('bird silhouettes',[pt(u-.01,v+.01,.497),pt(u,v,.497),pt(u+.009,v+.015,.497)],.044,'ink',6)
    for v in (0,1):
        b.rail('screen rolls',[pt(j/70,v,-.04) for j in range(71)],.22,'ink',8)
        b.rail('projection border',[pt(j/70,v,-.04)+Z*(.29 if v else -.29) for j in range(71)],.088,'gold',7)
    for s in (0,1):
        b.bar('screen end',pt(s,0),pt(s,1),.193,'copper',9)
    for i in range(9):
        q=pt(i/8,0,-.24)
        b.bar('screen mounts',q-Z*.66,q+Z*17.83,.168,'slate',8)
    b.bake()

def _cinema():
    c=_a('orison','云海飞越 · 弧幕飞行剧场','experience',580,139,
         '弧形多层远山银幕、九组悬挂观演席、检票前厅与两侧通道。屏幕是原创几何风景画；演示动效并非真实飞行模拟。',(580,113,.4))
    _boxhall(c,580,139,60,52,20.44,11.4,'O R I S O N','deep_jade','limestone','navy',False)
    _screen(c)
    b=_Kit(c,'Orison | auditorium')
    for j in range(3):
        y=125.2+5.9*j;z=15.44-j*1.2
        b.bar('steel beam',(555,y,z),(605,y,z),.38,'ink',12)
        for s in (-1,1):
            x=580+s*24.5
            b.disk('suspension pier',(x,y,z*.5),.39,z,'deep_jade',10,.27)
            b.disk('collar',(x,y,z),.57,.78,'gold',10)
            b.bar('cantilever knee',(x,y,z-2.6),(x-s*2.66,y,z),.213,'slate',8)
        for k in range(3):
            x=580+(k-1)*14.17
            q=V(x,y,z)
            g=_Kit(c,'CI_Pod_%02d'%(3*j+k+1),q)
            hh=5.62-j*1.69
            for si in (-1,1):
                x1=x+si*5.04
                g.bar('hanger',(x1,y,z),(x1,y,hh),.184,'teal',10,.127)
                g.bar('hanger trim',(x1+si*.17,y,z-.53),(x1+si*.17,y,hh+.49),.052,'gold',7)
                g.bar('stays',(x1,y,hh+3.3),(x1-si*2.02,y,hh),.102,'jade',8)
            g.box('suspended deck',(x,y,hh),(10.77,2.66,.41),'jade')
            g.box('gilt prow',(x,y+1.33,hh+.035),(10.88,.11,.25),'brass')
            g.box('rear running lights',(x,y-1.35,hh+.01),(10.81,.074,.09),'light')
            for si in range(6):
                p=V(x+(si-2.5)*1.536,y-.25,hh+.47)
                _seat(g,p,Y,-X,Z,'terra' if (j+k)%2 else 'navy',1.46)
                g.box('back shells',p-Y*.91+Z*.81,(1.09,.275,1.72),'ivory')
                g.box('head light',p-Y*1.056+Z*1.26,(.5,.038,.126),'gold')
                g.box('footplates',p+Y*.788-Z*.11,(1.17,.51,.095),'slate')
            g.bake()
    for s in (-1,1):
        _desk(b,V(580+s*15.42,117.65,.4),10.24,'teal')
        for i in range(6):
            q=V(580+s*28.09,119.4+7.7*i,.4)
            b.bar('aisle markers',q+Z*.14,q+Z*3.4,.111,'gold',8)
            b.disk('aisle lights',q+Z*2.47,.177,1.12,'light',10)
        b.box('luminous walkway',(580+s*26.48,138,.433),(.161,45.49,.046),'light')
    for x in (558,569,591,602):
        b.bal('entry queue',[(x,120.13,.4),(x,122.33,.4)],1.03)
    b.bake()
    # A fan of overlapping layered wings, pronounced at the prow.
    roof=_Kit(c,'ROOF_Orison_Conch')
    def pt(i,j):
        a=i/32;v=j/20;lift=sin(pi*a)
        return V(548.69+62.62*a,111.73+54.54*v,
                  20.71+lift*(6.1+5.1*sin(pi*v)+1.36*cos(6*pi*v))+.63*sin(pi*v))
    for i in range(32):
        for j in range(20):
            m='glass' if (i%8 in (3,4)) else ('jade' if i%4<2 else 'teal')
            roof.facet('swept panels',m,[pt(i,j),pt(i+1,j),pt(i+1,j+1),pt(i,j+1)],.32)
    for j in range(0,21,2):
        roof.rail('shell ribs',[pt(k,j)+Z*.16 for k in range(33)],.19,'cream' if j%4==0 else 'copper',8)
    for i in range(0,33,4):roof.rail('filigree ribs',[pt(i,k)+Z*.16 for k in range(21)],.133,'gold',7)
    for j in (0,20):
        for i in range(32):
            p=pt(i,j);q=pt(i+1,j)
            u=V(p.x,p.y,20.24);v=V(q.x,q.y,20.24)
            roof.slab('fanlights','navy',[u,v,q,p] if j==0 else [v,u,p,q],.18)
            if i%2==0:roof.bar('fan ribs',u,p,.107,'brass',7)
        roof.rail('eyebrow',[pt(i,j)+Z*.171 for i in range(33)],.243,'gold',8)
    _crest(roof,V(580,111.49,24.07),2.93)
    roof.bake()
    c['pod_count']=9;c['seat_count']=54;c['screen_arc_deg']=114.31

# ------------------------------ Ice palace ------------------------------
def _rounded(x,y,w,d,r,n=12,z=.48):
    pts=[]
    for xx,yy,a in ((w/2-r,d/2-r,0),(-w/2+r,d/2-r,pi/2),(-w/2+r,-d/2+r,pi),(w/2-r,-d/2+r,3*pi/2)):
        pts.extend(V(x+xx+r*cos(a+i*pi/(2*n)),y+yy+r*sin(a+i*pi/(2*n)),z) for i in range(n+1))
    return pts

def _rink():
    c=_a('rime','星雾冰场 · 冰上回廊','experience',757,139,
         '圆角冰面、球门、分段围板及开口、观众席、器材租赁和冰鞋架，外层折光天穹可分件隐藏。',(757,112.5,.4))
    _boxhall(c,757,139,82,53,14.55,10.73,'R I M E','teal','ivory','stone')
    b=_Kit(c,'Rime | ice deck')
    p=V(757,139,.492);ice=mat('rime_ice','#BDDDE1',metallic=.09,roughness=.226)
    blue=mat('rime_blue','#507DA0',roughness=.41);red=mat('rime_red','#AD5E58',roughness=.43)
    r=_rounded(757,139,57.2,29.1,6.3,13,.49)
    b.facet('ice sheet',ice,r,.11)
    # Dasher segments on all four sides. Leave a 4.8 m-wide gate in the south apron.
    for a,d in zip(r,r[1:]+r[:1]):
        span=d-a;L=span.length
        pairs=[(a,d)]
        if (a.y<125 and d.y<125 and L>35):pairs=[(a,V(754.59,a.y,a.z)),(V(759.41,d.y,d.z),d)]
        for q,u in pairs:
            f=(u-q).normalized();mid=(q+u)/2;l=(u-q).length
            b.box('boards',mid+Z*.585,(l+.019,.225,1.17),'ivory',f,Z.cross(f))
            b.box('kick plates',mid+Z*.11,(l+.016,.251,.21),'brass',f,Z.cross(f))
            b.box('upper rail',mid+Z*1.19,(l+.041,.288,.081),'jade',f,Z.cross(f))
            n=max(1,math.ceil(l/3))
            for i in range(n):
                pt=q.lerp(u,i/n)
                b.bar('glass posts',pt+Z*1.19,pt+Z*2.44,.054,'slate',7)
            b.box('clear guard',mid+Z*1.8,(l,.074,1.18),_glass(),f,Z.cross(f))
    for off in (-10,0,10):
        b.box('rink ruling',p+X*off+Z*.011,(.236,28.92,.015),blue if off else red)
    for s in (-1,1):
        b.box('goal line',p+X*s*24.31+Z*.014,(.099,24.64,.013),red)
        for j in (-1,1):
            q=p+X*s*16.52+Y*j*6.65+Z*.029
            b.arc('faceoff spot',q,3.33,red,.058)
            b.disk('faceoff spot',q,.221,.026,red,16)
        q=p+X*s*24.28+Z*.056
        for j in (-1,1):
            b.bar('goalposts',q+Y*j*1.13,q+Y*j*1.13+Z*1.42,.071,'terra',8)
            b.rail('goal frame',[q+Y*j*1.13+Z*1.42,q+X*s*1.19+Y*j*1.13+Z*.76,q+X*s*1.18+Y*j*1.13],.063,'terra',8)
        b.bar('crossbar',q-Y*1.13+Z*1.42,q+Y*1.13+Z*1.42,.064,'terra')
        for j in range(13):
            a=q+Y*((j-6)*.182)
            b.rail('net',[a+X*s*1.18,a+X*s*1.18+Z*.76,a+Z*1.42],.017,'linen',5)
        for j in range(8):
            a=q+X*s*1.18+Z*(.76*j/8)
            b.bar('net',a-Y*1.13,a+Y*1.13,.019,'linen',5)
    b.arc('centre circle',p+Z*.041,4.13,blue,.076,n=56)
    for i in range(6):
        u,v=_e(i*pi/3),_f(i*pi/3)
        q=p+Z*.045
        b.bar('ice crystal',q,q+u*2.93,.071,'white',6)
        for s in (-1,1):b.bar('ice crystal',q+u*1.45,q+u*2.31+v*s*.64,.068,'white',6)
    # Explicit bleacher rows and visible individual seats.
    for j in range(5):
        y=156.42+j*1.39;top=.63+j*.61
        for side in (-1,1):
            xc=757+side*13.21
            b.box('spectator steps',(xc,y,(top+.4)*.5),(23.3,1.39,top-.39),'stone')
            for k in range(17):
                q=V(xc+(k-8)*1.31,y,top)
                b.box('folding seat',q+Z*.294,(1.04,.85,.28),'navy' if (j+k)%3 else 'teal')
                b.box('seat back',q+Y*.38+Z*.71,(1.04,.18,.78),'jade' if j%2==0 else 'glass')
    _steps(b,757,155.81,.4,2.79,6.63,2.67,16)
    for s in (-1,1):
        q=V(757+s*17.16,118.51,.4)
        _desk(b,q,13.24,'jade')
        for j in range(10):
            for k in range(3):
                u=q+X*(j-4.5)*1.21+Y*2.34+Z*(k+.5)*.899
                b.box('hire locker',u,(1.16,1.07,.849),'lightwood')
                b.box('locker face',u-Y*.554,(.978,.057,.692),'teal' if (k+j)%2 else 'cream')
                b.box('label',u-Y*.599+Z*.177,(.31,.048,.116),'brass')
        for i in range(7):
            _bench(b,V(757+s*34.21,121.93+i*5.68,.4),-s*pi/2,3.51)
    _arena_details(b)
    b.bake()
    _archroof(c,'Rime_Crystal',757,139,84.06,54.86,14.8,9.77,'roof','glass',3,True)
    roof=_Kit(c,'ROOF_Rime_Rooflights')
    for x1 in (728,742,757,772,786):
        roof.bar('tie beam',(x1,113.08,14.64),(x1,164.85,14.64),.18,'jade',9)
        for yy in range(119,161,6):
            u=V(x1,yy,13.26)
            roof.bar('drop rods',u,u+Z*1.38,.062,'brass',7)
            roof.disk('floodlights',u,.461,.241,'ivory',10,.34)
            roof.disk('floodlights',u-Z*.135,.396,.058,'light',10)
    roof.bake()
    c['ice_footprint_m']='57.2 × 29.1';c['grandstand_seats']=170

# ------------------------- Aerial cable circuit -------------------------
class _Loop:
    def __init__(self,points):
        self.p=points
        self.lengths=[0.]
        for a,b in zip(points,points[1:]+points[:1]):self.lengths.append(self.lengths[-1]+(a-b).length)
        self.length=self.lengths[-1]
    def point(self,s):
        u=s%self.length;i=bisect.bisect_right(self.lengths,u)-1
        q=(u-self.lengths[i])/(self.lengths[i+1]-self.lengths[i])
        return self.p[i].lerp(self.p[(i+1)%len(self.p)],q)
    def pose(self,s):
        d=self.point(s+.34)-self.point(s-.34)
        return self.point(s),atan2(d.y,d.x)

def _cableline():
    controls=[(562,9.4),(584,9.4),(620,32.6),(694,43.3),(738,32.1),(768,9.4),(791,9.4)]
    pts=[]
    for i,((x,z),(u,h)) in enumerate(zip(controls,controls[1:])):
        n=int((u-x)*1.4)
        for j in range(n):
            t=j/n;k=t
            if i==1:k=t*t*(2-t)
            if i==4:k=t*(1+t-t*t)
            sag=0 if i in (0,5) else (.72 if i in (1,4) else 1.98)
            pts.append(V(x+(u-x)*t,70.85,z+(h-z)*k-sag*sin(pi*t)**2))
    pts.append(V(791,70.85,9.4))
    east=_arc(V(791,78,9.4),7.15,-pi/2,pi/2,40)
    west=_arc(V(562,78,9.4),7.15,pi/2,3*pi/2,40)
    return _Loop(pts+east[1:-1]+[p+Y*14.3 for p in pts[::-1]]+west[1:-1])

def _cabin(c,j,p,ang):
    b=_Kit(c,'CB_Cabin_%02d'%(j+1),p);u=_e(ang);v=_f(ang)
    m=('terra','teal','navy','jade')[j%4]
    def k(x,y,z):return p+u*x+v*y+Z*z
    b.bar('clamp',k(-.69,0,0),k(.69,0,0),.177,'slate',9)
    b.rail('hangers',[k(0,0,0),k(.35,0,-.73),k(0,0,-1.6)],.154,'ivory',8)
    b.box('cap',k(0,0,-1.63),(4.04,2.75,.33),m,u,v)
    b.box('brass flashing',k(0,0,-1.826),(4.17,2.82,.109),'gold',u,v)
    b.box('belly',k(0,0,-4.29),(3.94,2.68,.65),m,u,v)
    b.box('trim',k(0,0,-4.62),(3.87,2.61,.082),'cream',u,v)
    for side in (-1,1):
        for t in (-1.87,0,1.87):
            b.bar('window frames',k(t,side*1.26,-4.2),k(t,side*1.26,-1.85),.069,'cream',7)
        b.box('clear side',k(0,1.25*side,-2.91),(3.75,.069,2.24),_glass(),u,v)
        b.box('end window',k(side*1.856,0,-2.91),(.077,2.46,2.21),_glass(),u,v)
        b.box('bench',k(side*1.31,0,-3.65),(.68,2.11,.28),'lightwood',u,v)
        b.box('door sill',k(0,side*1.33,-3.91),(3.87,.122,.165),'ivory',u,v)
        b.bar('grab handle',k(.18,side*1.36,-3.68),k(.18,side*1.36,-3.18),.038,'copper',6)
        b.box('marker lights',k(side*2.004,0,-4.20),(.17,.65,.15),'light',u,v)
    b.bake()

def _rope_terminal(c,x,si):
    # End wheels reverse the single continuous cable; cabins hang below the rim.
    name='CB_West' if si==1 else 'CB_East'
    P=V(x,78,0);b=_Kit(c,name+' | platforms',P)
    for i in (-1,1):
        q=P+X*si*5.16+Y*i*10.944
        b.box('loading deck',q+Z*4.37,(29.52,4.12,.54),'wood')
        b.box('edge strip',q-Y*i*1.896+Z*4.682,(29.22,.208,.075),'gold')
        for j in range(7):
            u=x+si*(-8.5+j*4.62)
            b.disk('platform supports',(u,q.y,2.1),.313,4.2,'jade',10)
            b.disk('capital',(u,q.y,3.88),.363,.57,'brass',10,.606)
            b.disk('roof struts',(u,q.y+i*1.311,8.02),.174,6.96,'deep_jade',9)
        if i<0:b.bal('back deck edge',[(x-si*9.22,q.y-1.94,4.65),(x+si*19.53,q.y-1.94,4.65)])
        else:
            b.bal('front deck edge',[(x-si*9.22,q.y+1.94,4.65),(x+si*1.02,q.y+1.94,4.65)])
    b.box('wheel platform',(x-si*10.73,78,4.37),(3.33,25.56,.54),'wood')
    for k in range(5):b.disk('platform supports',(x-si*10.73,68+k*5,2.1),.31,4.2,'jade',9)
    b.bal('turnaround edge',[(x-si*12.21,65.82,4.65),(x-si*12.21,90.18,4.65)])
    b.disk('guide shaft',(x,78,5.47),.84,10.91,'ivory',12,.64)
    b.disk('sheave pedestal',(x,78,8.93),2.53,.76,'deep_jade',28)
    b.disk('sheave bearing',(x,78,9.53),1.46,.78,'gold',28)
    b.bake()
    b=_Kit(c,name+' | drive',P+Z*9.39)
    b.arc('capstan rim',P+Z*9.39,6.89,'brass',.293,n=56)
    b.arc('inner flange',P+Z*9.39,5.73,'jade',.183,n=48)
    for j in range(12):
        r=_e(T*j/12)
        b.bar('capstan spokes',P+Z*9.39+r*1.29,P+Z*9.39+r*6.95,.21,'jade',9)
    b.bake()
    b=_Kit(c,name+' | entrance',P)
    _steps(b,x+si*19.42,91.26,.18,3.51,10.42,4.46,26,-X*si)
    b.box('landing',(x+si*5.54,91.25,4.37),(7.16,3.72,.54),'lightwood')
    for k in (2.13,8.73):b.disk('landing pier',(x+si*k,91.43,2.06),.29,4.12,'deep_jade',9)
    b.bal('landing rail',[(x+si*2.05,93.046,4.64),(x+si*8.89,93.046,4.64)])
    # Glazed accessible lift at the northern edge of each boarding platform.
    b.box('lift core',(x-si*2.42,92.19,4.09),(3.83,3.33,8.08),'glass')
    for k in (-1,1):
        b.box('lift jamb',(x-si*2.42+1.61*k,93.94,4.01),(.24,.24,7.91),'cream')
    b.box('lift door',(x-si*2.42,93.94,1.78),(2.29,.199,3.33),'navy')
    b.box('lift lintel',(x-si*2.42,93.95,3.62),(2.61,.28,.22),'gold')
    b.box('lift canopy',(x-si*2.42,92.19,8.22),(4.12,3.69,.37),'deep_jade')
    b.box('north eaves',(x+si*5.16,90.28,11.28),(31.58,.41,1.37),'jade')
    label('Highline | terminal name','C L O U D   L I N E',(x+si*5.16,90.51,11.28),.91,'cream',c,rotation=(pi/2,0,pi))
    b.bake()
    _archroof(c,name,x+si*4.14,78,35.13,26.44,11.75,4.01,'teal','glass')

def _cable():
    c=_a('highline','云织空中缆车 · 双站索道','ride',675,78,
         '两个转向站、三座桁架索塔、连续往返缆索与十四只玻璃座舱，设站内登乘平台和独立屋顶。',(581.42,91.26,.18))
    path=_cableline();c['loop_length_m']=round(path.length,3);c['cabins']=14
    tube('Cloudline | closed haul rope',path.p,.112,'ink',c,True,1)
    _rope_terminal(c,562,1);_rope_terminal(c,791,-1)
    for i in range(14):
        q,ang=path.pose(i*path.length/14+3.6);_cabin(c,i,q,ang)
    b=_Kit(c,'Highline | towers')
    for x,h in ((620,32.6),(694,43.3),(738,32.1)):
        p=V(x,78,0)
        def nth(i,z):
            a=pi*.25+i*pi/2
            return p+_e(a)*(4.23-2.8*z/(h-1.3))+Z*z
        for i in range(4):
            q=nth(i,0);w=nth(i,h-.85)
            b.disk('footings',q+Z*.51,.98,.99,'limestone',10,.88)
            b.bar('pylon legs',q+Z*.94,w,.374,'cream',10,.236)
            for j in range(6):
                z=.91+(h-2.6)*j/6;zt=z+(h-2.6)/6
                b.bar('lacing',nth(i,z),nth((i+1)%4,zt),.137,'jade',7)
                b.bar('lacing',nth((i+1)%4,z),nth(i,zt),.124,'mint',7)
                b.bar('ties',nth(i,z),nth((i+1)%4,z),.169,'copper',7)
        b.box('tower head',p+Z*(h+.52),(2.44,3.71,2.2),'jade')
        b.box('head crossbeam',p+Z*(h+1.31),(1.61,16.47,1.08),'deep_jade')
        for side in (-1,1):
            q=p+Y*(7.15*side)+Z*h
            b.bar('stay',p+Z*(h-4),p+Y*side*5.18+Z*(h+.98),.226,'ivory',9)
            b.bar('head wheels',q-Y*.26+Z*.44,q+Y*.26+Z*.44,.43,'gold',16)
            b.bar('head wheels',q-Y*.31+Z*.44,q+Y*.31+Z*.44,.19,'slate',10)
            b.box('head cap',q+Z*1.81,(2.46,1.87,.221),'copper')
        b.disk('beacon',p+Z*(h+2.13),.332,.66,'light',10)
    b.bake()

# ----------------------------- Flying sails -----------------------------
def _windmill():
    c=_a('sailwing','青羽回风 · 风帆滑翔台','ride',664,139,
         '八架独立折翼双座滑翔艇，彩帆环抱扭转风塔。云纹铜骨、翼脊和导光灯均为三维构件。',(664,166,.23))
    P=V(664,139);b=_Kit(c,'Sailwing | dais')
    b.tier('pedestal',P,[(28.33,28.33,.022,.217,'sandstone'),(27.2,27.18,.2,.27,'limestone'),
         (20.8,20.3,.28,.58,'ivory'),(19.97,19.97,.47,.623,'water'),
         (8.07,7.13,.5,1.7,'deep_jade'),(6.17,4.21,1.65,3.48,'jade'),
         (3.13,1.88,3.11,23.26,'ivory'),(2.36,1.15,23.23,26.32,'copper')],56)
    b.arc('pool rim',P+Z*.67,20.22,'brass',.19,n=72)
    b.bal('ring fence',_arc(P+Z*.27,25.95,pi*.55,pi*2.45,60),1.31)
    for i in range(12):
        a=T*i/12
        b.rail('spiral filigree',[P+_e(a+.82*j/18)*(3.12-1.11*j/18)+Z*(3.57+j*1.02) for j in range(19)],
               .149,'gold' if i%3==0 else 'teal',7)
    # Emanating rays point the visitor to the amber opening.
    for i in range(24):
        u=_e(i*T/24)
        b.box('wind rose',P+u*23.12+Z*.304,(3.9,.16,.052),'cream',u,Z.cross(u))
    b.bake()
    # A filigree gilt-tipped spiral blade crown, independently poised above the hub.
    Q=P+Z*13.32
    crown=_Kit(c,'GL_Hub',Q)
    crown.tier('rotor',Q,[(4.18,4.12,-1.24,.36,'jade'),(4.27,4.14,.35,.95,'gold'),(4.02,3.76,.92,2.06,'teal')],40)
    for j in range(8):
        a=T*j/8
        points=[]
        for k in range(13):
            t=k/12;u=_e(a+t*1.04);v=_f(a+t*1.04)
            q=P+u*(1.86+3.29*sin(pi*t))+Z*(21.11+14.72*t)
            points.append((q-v*(.27+1.11*sin(pi*t)),q+v*(.27+1.11*sin(pi*t))))
        for k in range(12):
            l,r=points[k];ll,rr=points[k+1]
            crown.slab('wind vanes','mint' if j%2 else 'teal',[l,r,rr,ll],.103)
        crown.rail('blade glint',[p[1] for p in points],.117,'brass',7)
    crown.orb('keystone',P+Z*36.67,(1.64,1.64,1.86),'gold',18,8)
    crown.disk('needle',P+Z*39.1,.36,3.9,'brass',10,.03)
    crown.bake()
    for j in range(8):
        a=j*pi/4+.18;u=_e(a);v=_f(a)
        H=Q+u*3.11
        D=P+u*18.08+Z*(12.32+(j%2)*4.72)
        b=_Kit(c,'GL_Wing_%02d'%(j+1),H)
        for s in (-1,1):
            b.bar('sweep spar',H+v*s*.57,D+v*s*.364,.371,'ivory',10,.215)
            b.bar('sweep beam',H+Z*1.61+v*s*.57,D+v*s*.364,.196,'gold',8)
            b.bar('cross rods',H+v*s*.57,D-v*s*.364,.113,'jade',7)
        b.bar('hinge',H-v*1.02,H+v*1.02,.658,'copper',14)
        # The chair looks along travel, with its port and starboard membranes
        # made of doubly curved strips between raised wooden spars.
        m=('coral','mint','navy','teal')[j%4]
        b.orb('fuselage',D,(3.7,1.39,.83),m,18,7,v,-u,Z)
        b.orb('nose',D+v*3.28+Z*.09,(.594,.751,.574),'cream',12,6,v,-u,Z)
        b.box('floorboard',D+Z*.633,(3.97,2.89,.31),'ivory',v,-u)
        for s in (-1,1):
            _seat(b,D+u*s*.61+Z*.95,v,-u,Z,'jade' if j%2 else 'terra',1.34)
            b.bar('kingposts',D+u*s*.98+Z*.69,D+u*s*1.37+Z*3.78,.118,'copper',8)
            b.bar('wing brace',D+u*s*1.04+Z*.64,D+u*s*5.18+Z*4.25-v*.68,.121,'cream',7)
            def w(k,g):
                t=k/8;a0=g/5
                width=4.22*(1-.62*t)
                return D+u*(s*6.46*t)+v*((a0-.5)*width-1.24*t*t)+Z*(3.68+1.56*t*t+.47*sin(pi*a0)+.23*sin(pi*t))
            for k in range(8):
                for g in range(5):
                    q=[w(k,g),w(k+1,g),w(k+1,g+1),w(k,g+1)]
                    b.facet('aerofoil',m if k in (0,1,4,7) else 'linen',q if s>0 else q[::-1],.115)
                if k%2==0:b.rail('wing ribs',[w(k,g)+Z*.041 for g in range(6)],.064,'gold',6)
            for g in (0,5):b.rail('leading edges',[w(k,g) for k in range(9)],.105,'brass',7)
            b.orb('wingtip',w(8,3),.172,'light',8,4)
        b.box('tailplane',D-v*3.16+Z*.83,(.92,3.82,.166),m,v,-u)
        b.slab('stabiliser',m,[D-v*3.69+Z*.59,D-v*2.13+Z*.67,D-v*3.67+Z*2.29],.142)
        b.bake()

# -------------------- Reciprocating steam collection --------------------
def _gauge(b,p,r):
    p=Vector(p);b.bar('gauge case',p+Y*.16,p-Y*.07,r,'copper',28)
    b.bar('gauge face',p-Y*.069,p-Y*.109,r*.88,'linen',24)
    for j in range(13):
        a=pi*1.25-1.5*pi*j/12;k=X*cos(a)+Z*sin(a)
        b.bar('dial marks',p-Y*.12+k*r*.61,p-Y*.12+k*r*.793,r*.025,'ink',5)
    b.bar('dial needle',p-Y*.14,p-Y*.14+X*.47*r+Z*.36*r,.053*r,'terra',7)

def _gear(c,p,r,n,phase,k,m):
    # Side cases are visibly toothed rings with spokes rather than filled wheels.
    b=_Kit(c,'ST_Gear_%02d'%k,p)
    b.arc('cast ring',p,r*.86,m,.311,n=52,u=X,v=Z)
    b.arc('inlaid ring',p-Y*.152,r*.768,'gold',.088,n=52,u=X,v=Z)
    b.bar('hub',p-Y*.48,p+Y*.48,.71,'slate',16)
    b.bar('retaining nut',p-Y*.65,p-Y*.35,.43,'gold',8)
    for i in range(n):
        a=phase+T*i/n;u=X*cos(a)+Z*sin(a);v=-X*sin(a)+Z*cos(a)
        b.box('cast teeth',p+u*(r-.048),(.47,.57,r*.144+.16),m,v,Y,u)
        if i%(n//6)==0:b.bar('spokes',p+u*.56,p+u*r*.83,.216,m,8,.138)
    b.bake()

def _locomotive(b,p):
    q=Vector(p)
    for yy in (-.92,.92):b.bar('display rail',q-X*5.9+Y*yy,q+X*5.9+Y*yy,.109,'slate',8)
    for j in range(13):b.box('sleepers',q+X*(j-6)*.89-Z*.109,(.29,2.86,.193),'darkwood')
    b.box('locomotive frame',q+Z*1.03,(10.26,2.31,.49),'ink')
    b.bar('boiler shell',q-X*4.92+Z*2.57,q+X*1.87+Z*2.57,1.26,'jade',24)
    for k in range(5):
        q1=q+X*(-4.89+k*1.42)+Z*2.57
        b.bar('boiler straps',q1-X*.071,q1+X*.071,1.34,'brass',24)
    b.box('cab base',q+X*3.34+Z*2.46,(3.02,2.58,2.38),'terra')
    for i in (-1,1):
        for j in (-1,1):
            v=q+X*(3.34+i*1.37)+Y*j*1.19
            b.disk('cab pillars',v+Z*4.06,.104,2.11,'brass',8)
        for j in range(4):
            v=q+X*(-3.94+j*2.35)+Y*i*1.29+Z*.86
            b.bar('flanged wheels',v-Y*.166,v+Y*.166,.832,'ink',18)
            b.bar('copper wheel trim',v+Y*i*.172,v+Y*i*.244,.644,'copper',16)
            b.bar('journal',v+Y*i*.244,v+Y*i*.351,.218,'gold',10)
        b.bar('connecting rod',q-X*3.94+Y*i*1.61+Z*.85,q+X*3.11+Y*i*1.61+Z*.85,.093,'cream')
    b.box('locomotive roof',q+X*3.35+Z*5.12,(3.62,3.22,.239),'deep_jade')
    b.disk('stack',q-X*3.69+Z*4.36,.31,1.9,'darkwood',12,.49)
    b.disk('stack crown',q-X*3.69+Z*5.29,.71,.193,'brass',14)
    b.disk('steam dome',q+Z*4.13,.44,1.02,'gold',16,.38)
    b.orb('steam dome',q+Z*4.61,(.38,.38,.29),'gold',14,6)

def _works():
    c=_a('foundry','炉心奇械馆 · 蒸汽工房','experience',580,216,
         '玻璃锯齿天窗下展出飞轮与连杆、啮合齿轮、铜管压力排、蒸汽车头和讲解台。机械动画为视觉展示。',(580,194,.4))
    brick=mat('cloud_burntclay','#A86551',roughness=.69)
    _boxhall(c,580,216,60,44,13.85,9.68,'F O U N D R Y','deep_jade',brick,'sandstone')
    b=_Kit(c,'Foundry | plant')
    P=V(567.3,216.14,6.63);q=P-Z*6
    b.box('engine footing',q+X*9.88,(33.11,8.09,.454),'stone')
    for s in (-1,1):
        y=P.y+1.14*s
        for k in (-1,1):
            a=V(P.x+k*3.57,y,.86)
            b.bar('iron stands',a,V(P.x,y,6.57),.313,'jade',10,.264)
        b.box('trunnions',(P.x,y,6.61),(1.46,.69,1.29),'deep_jade')
    b.bar('flywheel axle',P-Y*1.941,P+Y*1.58,.513,'ink',16)
    # Fixed horizontal guides; connecting rod slides between the ways.
    for j in (-1,1):
        u=P-Y*2.01+Z*(j*.83)
        b.bar('cylinder ways',u+X*6.18,u+X*14.8,.11,'brass',8)
        b.bar('brackets',u+X*6.69-Z*5.59,u+X*6.69,.138,'jade',8)
    b.bar('engine cylinder',P+X*14.62-Y*2.79,P+X*20.47-Y*2.79,1.11,'copper',24)
    for x in (14.69,15.57,19.72,20.39):
        p=P+X*x-Y*2.79
        b.bar('engine hoops',p-X*.12,p+X*.12,1.23,'jade',24)
        b.box('column',(p.x,p.y,3.15),(.46,.83,5.18),'slate')
    b.rail('return pipe',[P+X*20.48-Y*2.79,P+X*21.88-Y*2.79,P+X*21.88+Y*2,
        P+X*21.88+Y*2+Z*3.34,P+X*16.55+Y*2+Z*3.34,P+X*16.55+Y*2+Z*1.66],.207,'brass',10)
    b.bal('engine cordon',[(560.52,221,.4),(560.52,211.38,.4),(591,211.38,.4),(591,221,.4),(560.52,221,.4)],1.13)
    for i in range(3):
        e=V(579.43+3.26*i,218.27,.85)
        b.tier('pressure tanks',e,[(1.49,1.46,0,1,'ink'),(1.44,1.44,1,7.3,'deep_jade'),(1.46,.81,7.29,7.99,'copper')],24)
        for h in (1.367,4.39,7.12):b.disk('barrel bands',e+Z*h,1.53,.19,'brass',24)
        _gauge(b,e+Z*6.87-Y*1.39,.63)
    b.box('gear wall',(570,235.47,5.8),(28.72,1.29,10.86),'deep_jade')
    for j in range(23):
        x=556.6+j*1.21
        b.bar('wall ribs',(x,234.77,1.04),(x,234.77,10.54),.093,'copper',7)
    for p,r,n,ph,k,m in ((V(562,233.86,6),3.6,24,0,1,'coral'),
        (V(568.3,233.86,6),2.7,18,pi/18,2,'brass'),(V(572.8,233.86,6),1.8,12,0,3,'mint')):
        _gear(c,p,r,n,ph,k,m)
        b.bar('wall shaft',p+Y*.33,p+Y*1.53,.35,'slate',9)
    _locomotive(b,V(597.42,222.91,.91))
    b.bal('rail exhibit',[(590.97,225.63,.4),(590.97,220.09,.4),(603.86,220.09,.4),(603.86,225.63,.4)],1.04)
    _desk(b,V(562.29,201.64,.4),10,'jade')
    for j in range(3):
        u=V(590.61+j*5.47,202.47,.4)
        b.box('exhibit stand',u+Z*.58,(3.86,2.46,1.16),'teal')
        b.box('case rim',u+Z*1.23,(4.02,2.67,.15),'ivory')
        b.box('glass case',u+Z*2.11,(3.89,2.51,1.69),_glass())
        _gauge(b,u+Z*2,.55+.058*j)
        b.bar('gauge base',u+Z*1.28,u+Z*1.91,.115,'copper')
    for k in range(2):_bench(b,V(602.64,210.3+k*4.72,.4),-pi/2,3.1)
    b.bake()
    b=_Kit(c,'ST_Flywheel',P)
    for r,m,w in ((5.08,'terra',.43),(5.49,'brass',.127),(4.38,'copper',.19)):
        b.arc('spoked rims',P,r,m,w,n=64,u=X,v=Z)
    for j in range(12):
        u=X*cos(j*T/12)+Z*sin(j*T/12)
        b.bar('web spokes',P+u*.63,P+u*4.93,.313,'coral',8,.176)
        b.bar('gilt bolts',P+u*5.07-Y*.39,P+u*5.07-Y*.55,.114,'brass',8)
    b.bar('hub',P-Y*.85,P+Y*.85,1.1,'copper',24)
    b.bar('eccentric arm',P-Y*1.904,P-Y*1.904+X*2.57,.29,'jade',9)
    b.bar('crank pin',P+X*2.57-Y*1.86,P+X*2.57-Y*3.153,.279,'gold',12)
    b.bake()
    A=P+X*2.57-Y*2.79;B=A+X*10.03
    b=_Kit(c,'ST_Rod',A);b.bar('link',A,B,.228,'ivory',10)
    for t in (A,B):b.bar('big end',t-Y*.298,t+Y*.298,.424,'brass',16)
    b.bake()
    b=_Kit(c,'ST_Slider',B);b.box('slide block',B,(1.16,.91,1.22),'jade')
    b.bar('piston shaft',B,B+X*7.31,.258,'slate',12);b.bake()
    # Saw-tooth skylights and three fluted chimneys, grouped with the removable lid.
    b=_Kit(c,'ROOF_Foundry')
    for j in range(4):
        x=549.2+j*15.4
        def pt(i,k):return V(x+(0,11.69,15.4)[i],193.26+k*45.48/10,(14.12,19.26,14.12)[i])
        for k in range(10):
            for i in range(2):
                b.facet('sawtooth trusses','roof' if not i else 'glass',[pt(i,k),pt(i+1,k),pt(i+1,k+1),pt(i,k+1)],.224)
            b.rail('cross ribs',[pt(i,k)+Z*.14 for i in range(3)],.169,'copper',7)
        for k in (0,10):
            b.slab('factory gables',brick,[pt(0,k),pt(2,k),pt(1,k)],.21)
            b.rail('pediment',[pt(i,k)+Z*.097 for i in range(3)],.23,'ivory',8)
        b.bar('cap flashing',pt(1,0)+Z*.157,pt(1,10)+Z*.157,.233,'brass')
    for j in range(3):
        p=V(581.4+8.65*j,232.44);h=30.62-j*3.61
        b.tier('chimneys',p,[(1.99,1.85,14.11,19.03,'deep_jade'),(1.91,1.27,19,h,brick),
                            (1.56,1.56,h,h+.48,'brass'),(1.11,1.07,h+.46,h+.54,'ink')],18)
        for k in range(3):
            z=19.12+k*(h-19)/3
            b.disk('flue bands',p+Z*z,2.01-k*.19,.28,'copper',18)
    b.bake()

# ---------------------------- Light laboratory ----------------------------
def _spectrum():
    c=_a('spectrum','星轨探知馆 · 光与摆的实验室','experience',664,216,
         '铜球摆阵、棱镜分光、圆盘波纹台及环形折射展架。半球屋面可拆，展项为三维视觉演示。',(664,193.28,.4))
    p=V(664,216);r=22.94
    b=_Kit(c,'Spectrum | rotunda');g=_glass()
    b.disk('base',p+Z*.192,r+.6,.37,'stone',64)
    b.disk('marble floor',p+Z*.382,r+.16,.038,'ivory',64)
    b.band('gallery stripe',p+Z*.43,18.8,19.41,0,T,'teal',.054,64)
    _walk(b,664,189.89,7.33,.219,4.21)
    def ringpt(i):return p+_e(-pi/2+i*T/40)*r
    for i in range(1,40):
        q=ringpt(i)
        _post(b,q+Z*.418,10.65,'teal')
        if i==39:continue
        t=ringpt(i+1);u=(t-q).normalized();v=Z.cross(u);l=(t-q).length;w=(q+t)*.5
        for z,h,m,d in ((1.11,1.43,'limestone',.46),(5.46,7.29,g if i%4 else 'glass',.182),
                         (10.12,2.18,'deep_jade',.447)):
            b.box('curved wall',w+Z*z,(l+.026,d,h),m,u,v)
        b.box('mullion',w+Z*5.42,(.139,.31,7.39),'copper',u,v)
        for z in (2.01,6.99,9.06):b.box('window trim',w+Z*z,(l,.32,.146),'brass',u,v)
    b.arc('lintel',p+Z*11.14,r,'brass',.34,n=80)
    b.box('canopy',(664,192.64,6.31),(10.38,3.29,.47),'deep_jade')
    b.box('letter board',(664,191.0,7.28),(10.04,.34,1.61),'jade')
    label('Spectrum | marquee','S P E C T R U M',(664,190.803,7.28),.99,'cream',c)
    for j in (-1,1):_post(b,(664+4.74*j,191.51,.14),6.04)
    # Mechanical wave: a row of free-hanging pendulum pairs at one pivot height.
    b.box('wave tray',(664,220,1.01),(23.93,6.91,1.17),'navy')
    for x in (652.28,675.72):
        for dy in (-2.93,2.93):
            b.bar('wave cradle',(x,220+dy,1.31),(x,220,9.35),.239,'copper',9)
    b.bar('bearing shaft',(651.81,220,9.38),(676.19,220,9.38),.287,'deep_jade',10)
    for j in range(13):
        P=V(654.04+j*1.66,220,9.38);D=P-Z*(6.22-.175*j)
        q=_Kit(c,'SP_Bob_%02d'%(j+1),P)
        for side in (-1,1):
            q.bar('braided wire',P+X*side*.53,D+Z*.34,.044,'copper',6)
            q.bar('pivot',P+X*side*.41,P+X*side*.68,.322,'brass',9)
        q.orb('pendulum',D,.656,'gold' if j%2 else 'copper',16,8)
        q.arc('equator',D,.651,'cream',.037,n=24)
        q.bake()
    for y in (216.07,224.03):b.bal('wave rail',[(652,y,.412),(676,y,.412)],1.16)
    # Real light-path geometry through a triangular prism, mounted at table height.
    q=V(651.19,210.31,.4)
    b.disk('prism plinth',q+Z*.64,4.19,1.28,'deep_jade',36,3.72)
    b.disk('instrument table',q+Z*1.36,4.17,.26,'lightwood',36)
    b.disk('prism',q+Z*2.82,1.67,2.57,_glass(),3)
    b.box('light source',q+Z*2.23-X*3.12,(1.12,.82,.92),'navy')
    b.bar('incident ray',q+Z*2.23-X*2.77,q+Z*2.23,.072,'light',8)
    for j,m in enumerate(('coral','peach','gold','mint','teal','navy','lavender')):
        b.bar('dispersion',q+Z*2.23,q+_e(-.84+j*.28)*3.63+Z*(2.23+(j-3)*.138),.079,m,7)
    # A second table exhibits a real radial standing-wave surface.
    q=V(677.06,210.28,.4)
    b.disk('wave stand',q+Z*.66,4.3,1.31,'jade',36,3.78)
    b.disk('resonator',q+Z*1.35,4.16,.22,'navy',36)
    for j in range(18):
        r0=.21+j*.198
        pts=[q+_e(k*T/48)*r0+Z*(2.04+.381*cos(r0*2.14)*sin(k*T/48*4)) for k in range(49)]
        b.rail('standing waves',pts,.053,'gold' if j%4==0 else 'mint',6)
        if j%3==0:
            for k in range(0,48,12):b.bar('wave supports',q+_e(k*T/48)*r0+Z*1.45,pts[k],.038,'teal',5)
    for i in range(7):
        q=V(664,201.31,.4)+X*((i-3)*1.62)
        b.box('hands-on console',q+Z*.699,(1.44,1.55,1.39),'jade' if i%2 else 'navy')
        b.box('control panel',q+Z*1.44,(1.36,1.43,.134),'ivory')
        b.disk('prism keys',q+Z*1.57,.33,.188,('coral','peach','gold','leaf','teal','navy','lavender')[i],14)
    for k in range(9):
        q=V(664,229.19,.4);u=_e(k*pi/9)
        b.arc('optics tunnel',q+X*(k-4)*1.86+Z*3.51,3.24,'brass' if k%3==0 else 'mint',.136,n=32,u=Y,v=Z)
        b.box('optics feet',q+X*(k-4)*1.86+Z*.27,(.73,3.4,.54),'slate')
    b.bake()
    b=_Kit(c,'ROOF_Spectrum_Dome',p)
    def dome(i,j):
        a=T*i/40;v=j*pi*.465/10
        return p+_e(a)*(23.49*cos(v)*(1+.026*cos(20*a)*sin(v*2)))+Z*(11.45+15.91*sin(v))
    for i in range(40):
        m=('jade','teal','glass','glass','mint')[i%5]
        for j in range(10):
            b.facet('crown facets',m,[dome(i,j),dome(i+1,j),dome(i+1,j+1),dome(i,j+1)],.221)
        b.rail('meridian ribs',[dome(i,j)+Z*.096 for j in range(11)],.163,'gold' if i%4==0 else 'cream',7)
    for j in (0,1,5,9,10):b.rail('parallels',[dome(i,j)+Z*.086 for i in range(41)],.174,'copper',7)
    b.tier('cupola',p,[(2.81,2.71,27.23,27.92,'brass'),(2.42,2.07,27.91,30.54,'glass'),
                     (2.68,.62,30.46,32.64,'deep_jade'),(.44,.021,32.41,35.62,'gold')],20)
    for j in range(10):
        b.bar('cupola staves',p+_e(j*T/10)*2.42+Z*27.76,p+_e(j*T/10)*2.09+Z*30.31,.093,'ivory',7)
    b.bake()

# ----------------------------- Rope arboretum ------------------------------
def _pine(b,p,h,tint='leaf'):
    p=Vector(p)
    b.disk('forest trunk',p+Z*h*.28,h*.039,h*.56,'wood',8,h*.025)
    for j in range(4):
        b.disk('pine boughs',p+Z*h*(.34+.174*j),h*(.27-.041*j),h*(.446-.036*j),
               ('grass_dark',tint,tint,'leaf_light')[j],10,h*.014)

def _gazebo(b,p,r,shade):
    p=Vector(p)
    for j in range(12):
        u=_e(j*pi/6);v=_e((j+1)*pi/6)
        q=p+u*r;t=p+v*r
        a=p+u*r*.38+Z*r*.28;c=p+v*r*.38+Z*r*.28
        m=shade if j%3 else 'linen'
        b.facet('bicolor valance',m,[q,t,c,a],.153)
        b.facet('bicolor peak',m,[a,c,p+Z*r*.91],.147)
        b.rail('ribs',[q+Z*.078,a+Z*.08,p+Z*r*.93],.078,'brass',6)
        b.bar('gutter',q,t,.119,'jade',7)
    b.disk('gilt pommel',p+Z*(r*.93+.33),.17,.94,'gold',9,.021)

def _ropebridge(b,P,Q,kind):
    vec=Q-P;u=V(vec.x,vec.y).normalized();v=Z.cross(u)
    p=P+u*3.27;q=Q-u*3.27
    L=hypot(q.x-p.x,q.y-p.y)
    sag=min(1.9,L*.085);n=max(12,math.ceil(L/.511))
    def pt(t):return p.lerp(q,t)-Z*(sag*sin(pi*t))
    for k in range(n):
        t=(k+.5)/n;a=pt(k/n);d=pt((k+1)/n);f=(d-a).normalized();g=f.cross(v).normalized()
        shift=(.38*sin(k*1.97) if kind==1 else 0.)
        width=1.51 if kind==1 else 2.19
        b.box('suspended plank',pt(t)+v*shift-Z*.085,((d-a).length*.86,width,.158),'lightwood' if k%3 else 'wood',f,v,g)
    for side in (-1,1):
        for w,h,r,m in ((.57,-.18,.089,'darkwood'),(1.13,.21,.05,'linen'),(1.13,.77,.046,'linen'),(1.13,1.45,.084,'copper')):
            b.rail('tension ropes',[pt(j/n)+v*w*side+Z*h for j in range(n+1)],r,m,6)
        for j in range(0,n,2):
            t=j/n;a=pt(t)+v*side*1.13;d=pt(min((j+2)/n,1))+v*side*1.13
            b.bar('net lacing',a,d+Z*1.45,.039,'linen',5)
            b.bar('net lacing',d,a+Z*1.45,.039,'linen',5)
            if j%6==0:b.bar('bridge posts',a-Z*.14,a+Z*1.61,.071,'wood',7)
    if kind==2:
        # True enclosed ring tunnel. Spans the catenary instead of a flat screen.
        for j in range(0,n+1,3):
            b.arc('hoops',pt(j/n)+Z*1.41,1.37,'teal',.093,0,T,18,v,Z)
        for j in range(9):
            a=j*pi/8
            b.rail('overhead nets',[pt(k/n)+Z*1.41+(v*cos(a)+Z*sin(a))*1.37 for k in range(n+1)],.034,'linen',5)
    if kind==3:
        for side in (-1,1):
            b.bar('suspension cable',p+v*1.13*side+Z*3.41,q+v*1.13*side+Z*3.41,.069,'copper',8)
            for k in range(13):
                t=k/12
                b.bar('vertical web',p.lerp(q,t)+v*side*1.13+Z*3.41,pt(t)+v*side*1.13+Z*.05,.041,'linen',6)
        for k in range(7):
            w=p.lerp(q,(k+.5)/7)+Z*3.41
            b.bar('overhead rungs',w-v*1.13,w+v*1.13,.084,'lightwood',7)

def _canopywalk():
    c=_a('canopy','梢间秘径 · 高空绳网探险园','experience',757,216,
         '九座木构平台与十跨绳桥：吊板、网筒、织索桥、攀岩板与地面林间步道。',(724,190.71,.18))
    nodes=[V(724,202,5.32),V(742,202,7.04),V(760,202,8.1),V(786,202,7.67),V(792,230,11.1),
           V(769,230,13.5),V(746,230,11.25),V(724,230,7.56),V(757,216,10.72)]
    links=[(0,1,0),(1,2,2),(2,3,1),(3,4,3),(4,5,2),(5,6,1),(6,7,0),(7,0,3),(1,8,1),(8,5,0)]
    b=_Kit(c,'Canopy | arboretum')
    for i,p in enumerate(nodes):
        q=V(p.x,p.y,0)
        b.disk('tower apron',q+Z*.178,4.78,.31,'sandstone',18)
        b.disk('deck drum',p-Z*.41,3.72,.69,'darkwood',16,3.96)
        b.disk('deck boards',p-Z*.106,4.01,.216,'lightwood',16)
        b.arc('platform belt',p-Z*.35,3.93,'brass',.15,n=24)
        for j in range(4):
            a=j*pi/2+pi/4;u=_e(a);v=_e(a+pi/2)
            b.disk('cast iron shoe',q+u*2.58+Z*.626,.63,.86,'deep_jade',9,.476)
            b.bar('raking column',q+u*2.58+Z*.82,p+u*2.99,.342,'wood',9,.21)
            b.bar('tower X-bracing',q+u*2.621+Z*.95,p+v*2.91-Z*.62,.178,'darkwood',7)
            b.bar('tower X-bracing',q+v*2.621+Z*.95,p+u*2.91-Z*.62,.178,'lightwood',7)
            b.bar('canopy spars',p+u*3.06,p+u*3.66+Z*4.23,.154,'jade',8)
            b.disk('pole badge',p+u*3.26+Z*1.61,.23,.27,'brass',8)
        # Rail strips are omitted only at the actual bridge or stair openings.
        dirs=[]
        for j,k,t in links:
            if i in (j,k):
                d=nodes[(k if i==j else j)]-p;dirs.append(V(d.x,d.y).normalized())
        if i in (0,3):dirs.append(-Y)
        for j in range(24):
            a=(j+.5)*T/24
            if any(_e(a).dot(u)>.903 for u in dirs):continue
            s=p+_e(j*T/24)*3.82;v=p+_e((j+1)*T/24)*3.82
            b.bal('deck guard',[s,v],1.33,1.9,'wood')
        _gazebo(b,p+Z*4.28,4.88,('teal','terra','navy')[i%3])
    for j,k,t in links:_ropebridge(b,nodes[j],nodes[k],t)
    _steps(b,724,188.89,.185,3.49,9.43,5.135,29)
    # Slanted climbing wall with real raised holds, its top meets the southern deck.
    a=V(786,194.68,.57);u=V(0,3.65,7.1).normalized();n=X.cross(u)
    b.box('scramble face',a+u*4,(5.53,8.03,.34),'jade',X,u,n)
    for j in range(9):
        for i in range(4):
            q=a+X*((i-1.5)*1.12+.22*sin(j+i))+u*(j*.812+.37)+n*.28
            b.orb('climbing hold',q,(.19,.15,.107),('terra','gold','mint')[j%3],7,4,X,u,n)
    b.box('landing mat',(786,192.48,.366),(7.71,4.91,.37),'teal')
    for x,y,h in ((731,210,8),(733,221,9.2),(741,215,6.6),(770,216,8.01),(777,218,9.4),
                  (779,209,5.86),(782,223,5.12),(799,211,9.46),(716.66,224,7.7),(714.92,210,6.71),
                  (734,237.56,7.37),(749,237.86,6.08),(780,238.4,7.41),(798,237.63,6.88)):
        _pine(b,V(x,y),h)
    b.bake()
    c['tower_count']=len(nodes);c['bridge_count']=len(links)

# ---------------------------- Cloud skippers -----------------------------
def _skippers():
    c=_a('skippers','云朵邮船 · 儿童升降体验','ride',580,295,
        '六只缎带热气球吊篮沿独立导向架轻缓升降，内圈为星针航标和候乘岛。',(580,268.7,.19))
    P=V(580,295)
    b=_Kit(c,'Skippers | cloud island')
    b.tier('launch terrace',P,[(26.86,26.86,.01,.187,'stone'),(25.91,25.91,.18,.226,'ivory'),
            (24.06,23.99,.22,.296,'lightwood'),(8.37,7.62,.31,1.5,'deep_jade'),
            (4.43,2.3,1.51,12.22,'teal'),(2.75,3.59,12.22,13.21,'gold'),
            (3.1,2.91,13.2,16.77,'glass'),(3.28,.37,16.77,20.02,'jade'),(.21,.04,19.73,21.91,'gold')],48)
    b.bal('ticket boundary',_arc(P+Z*.248,25.31,-pi/2+.177,3*pi/2-.177,54),1.22)
    for i in range(16):
        a=i*T/16
        q=P+_e(a)*6.1+Z*(3.45+.63*sin(i*1.57))
        b.orb('cloud bank',q,(3.55,3.22,2+sin(i*.6)*.46),'linen' if i%3 else 'white',12,6)
        b.bar('lantern room',P+_e(a)*3.05+Z*13.12,P+_e(a)*3.05+Z*16.72,.099,'cream',7)
    for i in range(6):
        a=i*T/6;u=_e(a);v=_f(a)
        p=P+u*16.87;H=6.23+2.69*sin(a+.42)
        for s in (-1,1):
            q=p-u*4.59+v*s*2.11
            b.disk('guide footing',q+Z*.81,.81,1.01,'cream',9,.62)
            b.bar('guide shaft',q+Z*.98,q+Z*14.74,.282,'jade',9,.23)
            b.bar('guide strip',q+Z*.98+u*.307,q+Z*14.74+u*.307,.094,'copper',7)
            b.bar('wing brace',q+Z*1.03-u*3.06,q+Z*13.49,.193,'ivory',8)
        b.bar('overhead tie',p-u*4.59+v*2.48+Z*14.51,p-u*4.59-v*2.48+Z*14.51,.322,'brass',10)
        b.disk('basket mat',p+Z*.334,3.95,.107,'teal' if i%2 else 'coral',24)
        Q=p+Z*H;g=_Kit(c,'SK_Basket_%02d'%(i+1),Q)
        for s in (-1,1):
            g.bar('guide yokes',Q+v*s*1.89,Q-u*4.55+v*s*2.11,.21,'jade',8)
            g.disk('guide eyes',Q-u*4.59+v*s*2.11,.536,.94,'gold',10)
        g.tier('basket weave',Q,[(2.23,2.66,-.39,.08,'wood'),(2.63,2.69,.076,.28,'brass')],24)
        for k in range(24):
            w=_e(k*T/24)
            g.bar('canework',Q+w*2.61+Z*.27,Q+w*2.73+Z*1.21,.066,'lightwood',6)
        g.arc('handrail',Q+Z*1.24,2.72,'copper',.123,n=32)
        for j in range(3):
            _seat(g,Q+v*(j-1)*1.23+Z*.48,u,v,Z,'coral' if i%2 else 'navy',1.19)
        for j in range(8):
            w=_e(j*pi/4)
            g.bar('silk ropes',Q+w*2.59+Z*.19,Q+w*1.53+Z*5.78,.049,'brass',6)
        # Curved gore panels, not a sphere: a narrow tied throat and a pleated crown.
        def pt(k,j):
            a=k*T/32
            r,h=((1.32,4.85),(1.68,5.62),(2.41,6.73),(3.37,8.28),(3.78,9.82),
                 (3.73,11.44),(3.3,12.68),(2.51,13.58),(1.31,14.16),(.37,14.33))[j]
            return Q+_e(a)*(r*(1.035 if k%2 else .998))+Z*h
        for k in range(32):
            color=('coral','mint','navy','peach','teal','lavender')[i] if (k//2)%2==0 else 'cream'
            for j in range(9):
                g.slab('balloon gores','gold' if j in (0,6) else color,[pt(k,j),pt(k+1,j),pt(k+1,j+1),pt(k,j+1)],.063)
            if k%4==0:g.rail('braided piping',[pt(k,j) for j in range(10)],.056,'gold',6)
        g.disk('balloon cap',Q+Z*14.38,.52,.263,'brass',12,.194)
        g.disk('balloon throat',Q+Z*4.96,1.41,.37,'copper',18,1.52)
        g.disk('firebox lamp',Q+Z*4.63,.5,.63,'light',10)
        g.bake()
    for s in (-1,1):
        _lamp(b,V(580+s*4.43,269.16,.18))
    b.bake()

# --------------------------- Electric kart track --------------------------
def _kartline():
    keys=[(746,270),(768,270),(786,270),(793.17,278),(791.14,289.03),
          (782,295.21),(777.47,302),(784,309),(791.22,316),
          (786.73,323.53),(769.03,324.35),(756.45,317.85),(759.37,308),
          (761.53,299.34),(752.03,292.39),(742.3,296.8),(740,306.26),(742.17,315.43),
          (736.66,323.31),(725.32,320.48),(720.64,310.19),(722.14,297.57),(727.8,286.98),
          (721.31,279.03),(727.52,271.36),(737.88,270.05)]
    P=[V(x,y,.336) for x,y in keys];pts=[]
    for k in range(len(P)):
        a,b,c,d=[P[(k+j)%len(P)] for j in (-1,0,1,2)]
        for j in range(14):
            t=j/14
            pts.append(.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    return _Loop(pts)

def _kart(c,i,q,a):
    b=_Kit(c,'KT_Car_%02d'%(i+1),q);u=_e(a);v=_f(a)
    def p(x,y,z):return q+u*x+v*y+Z*z
    m=('terra','navy','teal','coral','jade')[i%5]
    b.box('ground tray',p(0,0,.28),(2.733,1.49,.194),'ink',u,v)
    b.box('cowling',p(.951,0,.61),(.883,1.28,.561),m,u,v)
    b.box('racing stripe',p(.951,0,.901),(.801,.201,.051),'cream',u,v)
    b.box('nose bumper',p(1.51,0,.39),(.323,1.89,.316),'rubber',u,v)
    b.box('electric motor',p(-1.187,0,.633),(.539,1.12,.64),'deep_jade',u,v)
    b.box('rear aerofoil',p(-1.343,0,1.112),(.54,1.931,.14),m,u,v)
    for s in (-1,1):
        for x in (-.988,.963):
            b.bar('tyre',p(x,s*.731,.32),p(x,s*1.092,.32),.311,'rubber',14)
            b.bar('wheel centre',p(x,s*1.087,.32),p(x,s*1.126,.32),.178,'brass',12)
        b.box('nerf bars',p(0,s*.872,.411),(1.17,.21,.46),m,u,v)
        b.box('front light',p(1.405,.39*s,.742),(.037,.25,.111),'light',u,v)
        b.bar('wing strut',p(-1.24,s*.493,.76),p(-1.28,s*.493,1.07),.047,'brass',6)
    _seat(b,p(-.32,0,.556),u,v,Z,'terra' if i%2 else 'navy')
    b.bar('column',p(.42,0,.43),p(.29,0,1.05),.071,'ink',7)
    b.arc('wheel',p(.34,0,1.072),.305,'ink',.037,n=14,u=v,v=Z)
    b.arc('roll hoop',p(-.79,0,1.34),.566,'cream',.066,0,pi,14,v,Z)
    for s in (-1,1):b.bar('roll hoop',p(-.79,s*.566,1.34),p(-.79,s*.566,.435),.06,'cream',7)
    b.bake()

def _kartway():
    c=_a('ribbon','流线风谷 · 电动卡丁车场','ride',756,295,
         '专属闭合弯道、内外路肩、轮胎防护、计时门架、看台与维修棚，十台电动小车独立沿线运动。',(752,260,.18))
    path=_kartline();c['loop_length_m']=round(path.length,2);c['kart_count']=10
    b=_Kit(c,'Ribbon | circuit')
    def cross(s,w):
        p,a=path.pose(s)
        return p+_f(a)*w
    n=max(100,int(path.length/.91))
    for i in range(n):
        s=i*path.length/n;t=(i+1)*path.length/n
        a=cross(s,-2.89);v=cross(s,2.89);q=cross(t,-2.89);w=cross(t,2.89)
        b.facet('asphalt','slate',[a,q,w,v],.195)
        for side in (-1,1):
            x0=2.89*side;x1=3.41*side
            verts=[cross(s,x0),cross(t,x0),cross(t,x1),cross(s,x1)]
            b.facet('curbing','cream' if (i//2)%2 else 'terra',[p+Z*.021 for p in (verts if side>0 else verts[::-1])],.15)
            b.bar('edge lettering',cross(s,x0*.927)+Z*.018,cross(t,x0*.927)+Z*.018,.044,'white',6)
            # A continuous, double-height energy-absorber silhouette.
            for h,m in ((.273,'rubber'),(.594,'mint' if (i//9)%2 else 'jade')):
                b.bar('barrier',cross(s,3.638*side)+Z*h,cross(t,3.638*side)+Z*h,.208,m,7)
            if i%7==0:
                p,a=path.pose(s)
                p=p+_f(a)*3.64*side
                b.disk('bumper shoes',p+Z*.39,.241,.82,'ink',8)
    for j in range(10):
        q,a=path.pose(path.length*(j+.32)/10)
        _kart(c,j,q,a)
    for j in range(10):
        for i in range(2):
            b.box('finish line',(745.73+i*.531,267.57+j*.54,.368),(.539,.533,.048),'ink' if (i+j)%2 else 'white')
    for side in (-1,1):
        p=V(746,270+side*4.64,.17)
        for j in (-1,1):b.bar('timing gate',p+X*j*.55,p+X*j*.55+Z*5.31,.124,'jade',8)
        for j in range(7):
            b.bar('gantry webs',p+X*(.55 if j%2 else -.55)+Z*(j*.72),p+X*(-.55 if j%2 else .55)+Z*((j+1)*.72),.086,'brass',7)
    b.box('gantry',(746,270,5.41),(1.34,9.88,1.14),'navy')
    for i in range(16):
        for j in range(2):b.box('flag marks',(746.697,265.86+i*.55,5.16+j*.51),(.11,.55,.51),'cream' if (i+j)%2 else 'deep_jade')
    for j in range(5):
        p=V(745.84,268.48+j*.76,4.51)
        b.bar('signal lenses',p-X*.47,p+X*.47,.224,'light' if j>=2 else 'coral',10)
    # Visible service bay in the central island. Its lid has its own cutaway grouping.
    for x in (747.68,756.24,764.80,773.36):
        for y in (277.71,284.03):_post(b,V(x,y,.15),4.34)
    for i in range(4):
        q=V(750.74+i*6.77,282.47,.21)
        b.box('tool chest',q+Z*.84,(3.24,1.39,1.51),'terra' if i%2 else 'teal')
        for j in range(4):b.box('drawer pulls',q+Z*(.46+j*.29)-Y*.711,(1.75,.096,.069),'gold')
        for k in range(4):b.disk('stacked tyres',q+X*2.39+Z*(.221+k*.408),.691,.39,'rubber',14)
    # At-grade viewing apron and benches, outside the track limits.
    b.box('spectator paving',(756,262.01,.114),(53.15,5.38,.15),'limestone')
    for i in range(10):
        _bench(b,V(734.4+i*4.83,262.24,.19),pi,3.03)
    b.bake()
    roof=_Kit(c,'ROOF_RibbonPit')
    roof.facet('canopy','jade',[V(746.19,276.89,4.48),V(774.48,276.89,4.48),V(774.48,284.77,5.57),V(746.19,284.77,5.57)],.227)
    for x in range(747,775,3):roof.bar('gilt seam',(x,276.89,4.52),(x,284.77,5.61),.094,'copper',7)
    roof.bake()

# ----------------------- The water garden teahouse -----------------------
def _teahouse():
    c=_a('teahouse','拾香汀 · 睡莲茶室','service',664,294,
       '一座设在浅水花园里的开放茶室。弧桥连到明堂，屋内有座席、茶柜、制作台和茶具，重檐可隐藏。',(664,277.25,.73))
    P=V(664,294);b=_Kit(c,'Lotus | water garden')
    L=V(664,285)
    def shore(a,r):
        return L+V(32*r*cos(a),25.85*r*sin(a),.183)
    for i in range(72):
        a=T*i/72;k=T*(i+1)/72
        b.facet('reflecting pool','water',[L+Z*.183,shore(a,1),shore(k,1)],.147)
        b.facet('pond coping','stone',[shore(a,1)+Z*.064,shore(a,1.037)+Z*.064,shore(k,1.037)+Z*.064,shore(k,1)+Z*.064],.124)
    for s in (-1,1):
        for j in range(14):
            a=pi*.13+j*.044*pi
            q=L+V(s*(22.45+2.68*sin(j*.92)),14.43*cos(a+pi*.18),.226)
            b.disk('lotus pads',q,.74+.28*sin(j*.89),.046,'leaf_light' if j%3 else 'leaf',12)
            if j%2==0:
                for k in range(8):
                    u=_e(k*pi/4)
                    b.orb('porcelain petals',q+u*.288+Z*.212,(.258,.128,.16),'flower' if k%2 else 'cream',7,4,u,Z.cross(u),Z)
                b.orb('lotus heart',q+Z*.254,(.151,.151,.223),'gold',8,5)
    # Gently cambered bridge with continuous pavers over the shallow pond.
    def bridge(i):return V(664,256.04+21.26*i/30,.189+.544*i/30+.48*sin(i*pi/30))
    for i in range(30):
        q=bridge(i);r=bridge(i+1)
        b.facet('bridge boards','wood' if i%5 else 'lightwood',[q-X*3.77,q+X*3.77,r+X*3.77,r-X*3.77],.163)
    for s in (-1,1):
        pts=[bridge(i)+X*s*3.63 for i in range(0,31,2)]
        b.bal('garden rail',pts,1.13)
        for i in (2,10,18,26):
            q=bridge(i)+X*3.63*s
            b.disk('pile shoe',V(q.x,q.y,q.z/2),.29,q.z,'deep_jade',9)
            b.disk('bridge lantern',q+Z*1.34,.176,.431,'light',8)
            b.disk('bridge lantern cap',q+Z*1.633,.248,.178,'copper',8,.075)
    # Raised floor with a clearly defined and unobstructed central doorway.
    b.box('stone terrace',P+Z*.354,(39.32,33.5,.686),'sandstone')
    b.box('matting',P+Z*.703,(38.43,33.41,.071),'lightwood')
    for i in range(23):
        b.box('mat seams',P+X*(-17.6+i*1.6)+Z*.75,(.043,33.28,.021),'wood')
    for sy in (-1,1):
        yy=294+sy*15.68
        for i in range(7):
            xx=646.14+i*5.95
            if sy==-1 and i==3:continue
            _post(b,V(xx,yy,.739),7.18,'deep_jade')
        if sy==1:
            b.box('rear screen',(664,yy,4.31),(36.55,.38,7.16),'linen')
        else:
            for s in (-1,1):
                b.box('threshold wings',(664+s*11.69,yy,1.49),(12.91,.391,1.488),'jade')
                for j in range(10):
                    xx=664+s*(5.5+j*1.37)
                    b.box('cedar lattice',(xx,yy,4.53),(.119,.202,4.99),'wood')
                b.box('lintel',(664+s*11.68,yy,7.19),(12.91,.341,1.444),'jade')
            b.box('tea sign',(664,yy-.31,6.91),(9.51,.37,1.82),'deep_jade')
            label('Lotus | name','L O T U S   T E A',(664,yy-.51,6.91),.896,'cream',c)
    for s in (-1,1):
        xx=664+s*17.84
        for j in range(1,6):_post(b,V(xx,278.23+j*5.26,.739),7.18)
        b.bal('lake edge',[(xx,278.89,.74),(xx,308.93,.74)],1.14,2.5)
        for j in range(3):
            for i in (0,1):
                q=V(664+s*(6.23+i*7.17),283.18+j*6.97,.747)
                b.tier('tea table',q,[(.73,.44,0,.13,'deep_jade'),(.245,.229,.13,.99,'wood'),(1.34,1.34,.98,1.149,'lightwood')],20)
                b.disk('serving plate',q+Z*1.184,.567,.062,'gold',14)
                b.orb('teapot',q+Z*1.427,(.253,.251,.23),'navy',10,5)
                b.bar('teapot spout',q+X*.18+Z*1.38,q+X*.418+Z*1.55,.079,'navy',6,.041)
                b.arc('pot handle',q-X*.208+Z*1.43,.158,'navy',.036,pi/2,1.5*pi,10,X,Z)
                for k in range(4):
                    u=_e(pi*k/2)
                    b.disk('tea cup',q+u*.776+Z*1.244,.113,.194,'cream',9,.159)
                    p1=q+u*2.07
                    b.disk('tea stool',p1+Z*.31,.429,.62,'wood',9,.38)
                    b.disk('fabric cushion',p1+Z*.648,.48,.152,'teal' if i==0 else 'coral',12)
    _desk(b,V(664,302.4,.74),19.79,'deep_jade')
    for j in range(4):
        y=308.41;z=1.03+j*1.29
        b.box('tea shelf',(664,y,z),(19.91,1.27,.173),'wood')
        for k in range(13):
            q=V(655.2+k*1.46,y,z+.49)
            b.disk('tea jars',q,.39,.771,('jade','cream','terra')[(k+j)%3],10,.333)
            b.disk('tea jar gilt',q+Z*.416,.347,.087,'brass',10)
    b.bake()
    b=_Kit(c,'ROOF_Lotus_Pavilion')
    for j in (0,1):
        w=21.04-4.42*j;d=18.1-4.42*j;z=8.13+3.64*j
        corners=[V(664+s*w,294+t*d,z) for s,t in ((-1,-1),(1,-1),(1,1),(-1,1))]
        inner=[V(664+s*(w*.665),294+t*d*.59,z+4.06) for s,t in ((-1,-1),(1,-1),(1,1),(-1,1))]
        for i in range(4):
            def q(k,t):
                key=k/16
                a=corners[i].lerp(corners[(i+1)%4],key)
                a.z+=.89*(2*key-1)**6
                b1=inner[i].lerp(inner[(i+1)%4],key)
                return a.lerp(b1,t)+Z*(-.571*sin(pi*t))
            for k in range(16):
                for l in range(4):
                    b.facet('ceramic folds','jade' if (j+k)%2==0 else 'deep_jade',[q(k,l/4),q(k+1,l/4),q(k+1,(l+1)/4),q(k,(l+1)/4)],.17)
                b.rail('tile ribs',[q(k,l/4) for l in range(5)],.087,'mint',6)
            b.rail('rising eaves',[q(k,0) for k in range(17)],.176,'brass',8)
            b.rail('hip rolls',[q(0,l/4)+Z*.1 for l in range(5)],.25,'copper',8)
            if j:
                b.facet('lantern cover','teal',[inner[i],inner[(i+1)%4],P+Z*18.56],.24)
                b.bar('lantern ribs',inner[i],P+Z*18.58,.188,'gold',7)
    b.disk('ridgeline',P+Z*19.09,.41,1.66,'gold',10,.038);b.bake()

# ----------------------------- Public gardens ----------------------------
def _streets():
    c=_a('north-allee','北翼园路 · 星盘大道与花廊','scenery',664,180,
         '南端三条步道、东西三横廊、北岸环路及四条纵道相连，街口以黄铜星盘、风叶门廊和折叠花园辨向。')
    b=_Kit(c,'Cloud Island | north allée')
    def road(x0,x1,y0,y1,z,m='pave'):
        b.box('pedestrian paving',((x0+x1)*.5,(y0+y1)*.5,z-.063),(x1-x0,y1-y0,.126),m)
    for y,w,z in ((100,11.86,.199),(180,14.93,.209),(250,12.02,.198),(334.5,11,.187)):
        lo=530 if y<330 else 531;hi=825 if y<330 else 819
        _promenade(b,lo,hi,y,w,z,False,int(y))
    for x in (600,675,755):
        _promenade(b,55,100,x,13.86,.186,True,int(x))
    for x,w in ((537,12.7),(622,13.46),(705,12.54),(813,12.11)):
        _promenade(b,99.8,339.77,x,w,.168,True,int(x))
    for a,d,q,w in [(545,586,90.7,96),(768,807.72,90.74,96),(568,592,105.71,113),(744,770,105.71,112.6),
                     (654,674,105.66,113.01),(653,675,164.8,174.17),(566,594,186.82,194.24),(652,676,186.91,193.69),
                     (716,732,187.17,191.27),(781,794,187.11,193),(562,598,255.67,269.1),
                     (724,786,255.83,260.21),(652,676,255.83,259.72)]:
        road(a,d,q,w,.157,'sandstone')
    # A feather-like gate frames the northwest bridge, while the crossing stays open.
    for s in (-1,1):
        _post(b,V(542,180+s*10.9,.18),8.17)
        b.disk('doorpost',(542,180+s*10.9,3.52),.68,7.01,'ivory',10,.55)
        b.disk('fluting',(542,180+s*10.9,7.31),.89,.87,'gold',10,.77)
    for x in (541.42,542.58):
        for z,m in ((8.04,'jade'),(8.99,'brass')):
            b.rail('winged arch',[V(x,180+10.9*cos(pi*j/32),z+6.55*sin(pi*j/32)) for j in range(33)],.217,m,8)
    for j in range(17):
        q=V(542,180+10.9*cos(pi*j/16),8.32+6.55*sin(pi*j/16))
        b.bar('arch webs',q-X*.67,q+X*.67+Z*.51,.116,'cream',7)
    _crest(b,V(541.41,180,15.86),2.03,'gold',-X)
    b.box('gate plaque',(542,180,12.11),(1.28,13.2,1.94),'deep_jade')
    label('Cloud Island | welcome','C L O U D   N O R T H',(541.32,180,12.13),1.04,'cream',c,rotation=(pi/2,0,-pi/2))
    # Planting is placed around a measured clear footprint for each building.
    rng=random.Random(700142)
    for y in (107.14,171.16,188.93,242.89,257.61,327.5):
        for x in (547,565,607,631,648,687,715,736,778,802):
            if y==107.14 and x==736 or y==188.93 and x==547:continue
            if y==327.5 and x>620:continue
            _lamp(b,V(x,y,.089),4.02)
    for x in (615.74,628.33,699.07,710.84,806.83):
        for y in (119,145,197,227,272,305):_lamp(b,V(x,y,.184),4.41)
    for x in (558,582,601,728,755,789):
        _bench(b,V(x,171.98,.15),pi,3.37)
    # Soft, asymmetric orchard edges rather than a clone row of identical trees.
    for x in (546.17,613.14,631.57,696.13,713.6,802.44):
        for y in (115,127,140,154,164,198,217,233,268,283,305,318):
            if (x==631.57 and y==318) or (x==713.6 and y<240) or ((int(x)+int(y))%7 in (1,3,6)) or (x==546.17 and y<120) or (x in (631.57,696.13) and y==283):continue
            q=V(x+rng.uniform(-.41,.41),y+rng.uniform(-1.3,1.3),.02)
            _pine(b,q,rng.uniform(6.12,10.13),'leaf' if rng.random()<.55 else 'grass_dark')
    for x,y in ((554,259),(563,260),(597,261),(604,264),(607,275),(604,318),(595,322),(554,320),(565,324),
                (639,263),(647,261),(684,262),(691,264),(639,309),(687,308),(641,239),(688,239),(641,192),(687,192),
                (588,62),(610,61),(628,60),(660,61),(687,59),(730,62),(765,59),(801,59)):
        tree('Cloud Island | spring blossom',x,y,.033,rng.uniform(5.72,8.44),c,rng.choice((1,3,3,0)))
    b.bake();_breathegarden(c)

def _access():
    for slug,y,w,eye,target in (
        ('orison',113.,11.4,(580,127.12,8.42),(580,156.27,8.41)),
        ('rime',112.5,10.73,(726.46,122.05,5.71),(760,143,1.69)),
        ('foundry',194.,9.68,(579.52,202.82,3.71),(570.82,216.91,5.69)),
        ('spectrum',193.28,7.03,(652.38,207.44,5.43),(665,220,5.13)),
        ('teahouse',278.3,10.13,(664,280.67,2.81),(666,303.77,2.58))):
        c=bpy.data.collections.get('asset__cloud-'+slug)
        if not c:continue
        c['entry_x']=float(c['anchor_x']);c['entry_y']=y;c['entry_z']=.74 if slug=='teahouse' else .4
        c['entry_dir']='N';c['entry_width']=float(w)
        c['camera_xyz']=[float(v) for v in eye];c['look_at']=[float(v) for v in target]

def _basebuild():
    _cinema();_rink();_cable();_windmill();_works();_spectrum()
    _canopywalk();_skippers();_kartway();_teahouse();_streets();_access()

# ------------------------------------------------------------------------
# Three further, original small-footprint venues. All are authored in place.
# The tramway still passes WELL ABOVE both of the southern pavilions.
# ------------------------------------------------------------------------
def _leaf_path(b,name,fn,width,start=.167,end=.18,n=23,shade='limestone',trim='copper'):
    """Spline-drawn walk: two continuous edge lines and stone inlaid leaves."""
    run=[]
    for i in range(n+1):
        t=i/n
        q=fn(t)+Z*(start+(end-start)*t)
        u=(fn(t+.0008)-fn(t-.0008)).normalized()
        v=Z.cross(u).normalized()
        s=width(t) if callable(width) else width
        run.append((q,u,v,s))
    for (p,u,v,w),(q,a,d,z) in zip(run,run[1:]):
        b.facet(name,shade,[p-v*w,q-d*z,q+d*z,p+v*w],.115)
        for side in (-1,1):
            b.facet(name+' inlay',trim,[p+v*(side*w-.071)+Z*.014,q+d*(side*z-.071)+Z*.014,
                    q+d*(side*z+.071)+Z*.014,p+v*(side*w+.071)+Z*.014],.048)
    for index,(p,u,v,w) in enumerate(run[2:-2:5]):
        s=(-1,1)[index%2]
        q=p+v*(w-.64)*s+Z*.017
        b.facet(name+' leaves','jade',[q-.39*u,q-.211*v,q+.39*u,q+.113*v],.034)

def _new_access(c,x,y,w,eye,target):
    c['entry_dir']='S';c['entry_x']=float(x);c['entry_y']=float(y)
    c['entry_z']=.37;c['entry_width']=float(w)
    c['entry_xyz_m']=[float(x),float(y),.37]
    c['camera_xyz']=[float(v) for v in eye];c['look_at']=[float(v) for v in target]
    c['cutaway_prefix']='ROOF_'

def _wing(b,p,u,v,r,tint='coral',colour='mint',tail=True):
    """A double swallow kite, from translucent silk gores and real bamboo spars."""
    u,v=u*r,v*r;n=u.cross(v).normalized()*r
    q=p+n*.073
    for s in (-1,1):
        pts=[p+v*.705,p+u*s*.34+v*.42,p+u*s*.98+v*.53,p+u*s*.78+v*.06,
             p+u*s*.33-v*.199,p+u*s*.64-v*.66,p-v*.322]
        for i in range(len(pts)-1):
            b.slab('silk wings',(tint,colour,'cream',tint,colour,tint)[i],[q,pts[i],pts[i+1]],.009*r)
        b.rail('bamboo ribs',pts,.013*r,'gold',6)
        for i in (1,2,4,5):b.bar('bamboo ribs',q+n*.009,pts[i],.011*r,'lightwood',5)
        b.orb('plum eyes',q+u*s*.243+v*.182+n*.014,(.1*r,.098*r,.02*r),'navy',9,4,u.normalized(),v.normalized(),n.normalized())
        if tail:
            line=[]
            for i in range(14):
                t=i/13
                a=pts[5]-v*(t*1.56)+u*s*(.122*sin(9*t)+.12*t)+n*.16*sin(7*t)
                line.append(a)
                if i%4==2:
                    for sign in (-1,1):b.slab('silk bows',('cream',colour)[i%3==0],[a,a+u*sign*.139-v*.079,a+u*sign*.106+v*.058],.008*r)
            b.rail('silk streamer',line,.017*r,tint,6)
    b.rail('kite keel',[p+v*.699,q+n*.026,p-v*.34],.018*r,'gold',7)

def _petal_ground(b,base,outline,stem,n=40):
    for j in range(n):
        a=T*j/n;t=T*(j+1)/n
        for r,R,h,m in ((0,.83,.37,'sandstone'),(.83,.986,.37,'limestone'),(.986,1.04,.371,'stone')):
            pts=[outline(a,r),outline(a,R),outline(t,R),outline(t,r)]
            if not r:pts=pts[:-1]
            b.facet('petal terrazzo',m,[p+Z*h for p in pts],.36)
        for k in (.795,.981):
            b.bar('dark inlay',outline(a,k)+Z*.372,outline(t,k)+Z*.372,.041,'jade',6)
        u,v=outline(a),outline(t)
        h=stem(a);g=stem(t)
        front=min(a,t)<pi*.61 and max(a,t)>pi*.39
        if not front:
            def pane(low,high,name,m,d):
                lo=low if type(low)==tuple else (low,low)
                hi=high if type(high)==tuple else (high,high)
                b.slab(name,m,[u+Z*lo[0],v+Z*lo[1],v+Z*hi[1],u+Z*hi[0]],d)
            pane(.35,1.36,'fan plinth','jade',.235)
            pane(1.363,(h-.32,g-.32),'hand blown glazing',_glass() if j%8 not in (3,4) else 'mint',.11)
            b.bar('chair rail',u+Z*1.37,v+Z*1.37,.097,'brass',7)
            b.bar('belt',u+Z*2.78,v+Z*2.78,.054,'gold',6)
            b.bar('lattice',u+Z*.15,u+Z*h,.082,'deep_jade',8)
            if j%2==0:
                b.bar('raking frame',u+Z*1.35,v+Z*(g-.18),.078,'ivory',7)
                b.bar('raking frame',v+Z*1.35,u+Z*(h-.18),.078,'ivory',7)
        if not front and j%4==0:
            _post(b,u+Z*.37,h-.21,'teal')
        b.bar('window crown',u+Z*(h-.19),v+Z*(g-.19),.241,'jade',8)
    q=outline(pi/2)
    return q

def _craft():
    c=_a('swallow','归燕纸鸢社 · 风筝手作坊','experience',644,75.2,
         '折纸蝉翼屋、弧形风筝陈列墙、六桌竹篾与染纸操作区、墙边卷轴架和工具台。桌面小物另存可移动资产。')
    p=V(644,75.2);b=_Kit(c,'Swallow | fan pavilion')
    def outline(a,r=1):
        return p+V((12.87*cos(a)+1.91*cos(2*a)+1.91)*r,(11.73*sin(a)+1.18*sin(2*a))*r)
    def stem(a):return 7.11+1.21*cos(a+.32)+.66*sin(3*a+.4)
    q=_petal_ground(b,p,outline,stem)
    _new_access(c,q.x,q.y,7.06,(643.7,84.15,3.25),(644.33,70.49,2.83))
    _leaf_path(b,'petal entry',lambda t:V(644+3.59*(1-cos(pi*t))-1.78*sin(T*t),86.62+8.23*t),
               lambda t:3.53+.77*t,.37,.157,28,'limestone','teal')
    b.box('entrance enamel',(644,q.y-.13,5.19),(8.37,.33,1.38),'deep_jade')
    label('Swallow | name','S W A L L O W',(644,q.y+.048,5.19),.82,'cream',c,rotation=(pi/2,0,pi))
    for s in (-1,1):
        xx=644+s*4.16;a=pi/2-s*.312
        b.bar('gate ties',V(xx,q.y-.129,5.24),outline(a)+Z*(stem(a)-.15),.096,'gold')
        b.disk('tassel',(xx,q.y-.122,4.14),.223,.976,'terra',10,.082)
    # Individual round desks are offset in two unequal arcs. Three stools per desk.
    for j,(x,y,a,r) in enumerate(((638.15,75.67,.48,1.69),(640.75,80.79,1.4,1.47),
        (644.33,74.52,-1.29,1.71),(650.53,71.91,.71,1.57),(650.23,79.81,-.24,1.76),(654.58,75.89,1.07,1.35))):
        q1=V(x,y,.37)
        b.tier('work islands',q1,[(.69,.54,0,.13,'jade'),(.258,.233,.14,.91,'wood'),
            (.91,1,.91,1,'brass'),(r,r,1,1.115,'lightwood')],20)
        b.arc('rattan lip',q1+Z*1.11,r-.044,'gold',.029,n=21)
        for i in range(3):
            u=_e(a+i*T/3);v=_f(a+i*T/3)
            w=q1+u*(r+.39)
            b.disk('bamboo seats',w+Z*.509,.345,.133,'wood',10)
            b.disk('seat pads',w+Z*.608,.32,.065,'coral' if j%2 else 'jade',10)
            for k in range(3):
                e=_e(a+k*T/3)
                b.bar('legs',w+e*.25,w+e*.21+Z*.48,.049,'darkwood',6)
        if j in (1,3,5):
            g=q1+Z*1.12
            for m,col in enumerate(('terra','mint','linen')):
                b.box('folded silk',g+Z*(.021+m*.047)-Y*.35,(1.19,.509,.044),col,_e(.32),_f(.32))
            for k in range(9):b.bar('bamboo strips',g+V(-.87,.25+k*.054,.022),g+V(.823,.31+k*.049,.022),.026,'lightwood',6)
    # Paper rolls, dye rack and hanging silhouettes.
    for j in range(7):
        a=pi*(1.014+j*.153)
        u=_f(a);v=-_e(a);q1=outline(a,.879)+Z*.37
        b.box('paper shelf',q1+Z*.779,(2.82,.81,1.501),'wood',u,v)
        b.box('ledge',q1+Z*1.55,(2.98,.91,.14),'lightwood',u,v)
        for k in range(8):
            pt=q1+u*(k-3.5)*.31+v*.122+Z*1.612
            h=.58+.32*cos(.67*k+.209*j)
            b.disk('pigment rolls',pt+Z*h/2,.137,h,('terra','cream','mint','lavender','flower')[(j+k)%5],9)
            b.disk('hollow core',pt+Z*(h+.013),.051,.029,'darkwood',7)
        _wing(b,outline(a,.853)+Z*(stem(a)-1.44),u,Z,1.035,
              ('coral','navy','jade')[j%3],('gold','cream','mint')[j%3],False)
    b.bake()
    roof=_Kit(c,'ROOF_Swallow_Folds')
    # A hand-folded, off-axis pleated roof: alternating flutes terminate at
    # an open clerestory with a second, glazed shell above it.
    peak=p+V(-2.38,-1.87,13.69)
    def wingpt(j,k):
        a=T*j/40;q1=outline(a,1.139+.046*sin(5*a+.74))+Z*(stem(a)+(.37 if j%2 else .04))
        f=(0,.257,.61,.92)[k]
        return q1.lerp(peak,f)+Z*((-.391 if j%2 else .46)*sin(pi*f)+.32*f*sin(2*a))
    for i in range(40):
        for k in range(3):
            m=('teal','jade','mint','roof','jade','glass','teal','mint')[i%8]
            if i in (4,5,20,21,34,35):m='cream' if i%2==0 else 'coral'
            roof.facet('moth wings',m,[wingpt(i,k),wingpt(i+1,k),wingpt(i+1,k+1),wingpt(i,k+1)],.163)
        roof.rail('pleated seams',[wingpt(i,k)+Z*.07 for k in range(4)],.066,'brass',7)
        roof.bar('knife edge',wingpt(i,0),wingpt(i+1,0),.138,'gold',7)
        roof.bar('ridge flashing',wingpt(i,3),wingpt(i+1,3),.123,'gold',7)
        roof.facet('opal roof light','glass',[wingpt(i,3),wingpt(i+1,3),peak+Z*.734],.132)
        if i%2==0:
            q1=outline(i*T/40,.82)+Z*(stem(i*T/40)-.08)
            roof.bar('raft',q1,peak-Z*.31,.154,'wood',8)
            roof.disk('pendant lights',q1-Z*.46,.219,.604,'light',9)
    roof.bar('wind staff',peak,peak+Z*4.62,.102,'copper',8,.052)
    _wing(roof,peak+Z*4.21,_e(-.48),Z,2.06,'terra','gold')
    roof.bake()

def _passage():
    c=_a('tidepost','回澜驿 · 索道票务与失物站','service',716,75.47,
         '螺壳弧面玻璃驿亭。北向开放入口通到弧形售票柜台、挂失咨询席、失物编号柜、纸票打印与打戳工位。')
    p=V(716,75.47);b=_Kit(c,'Tidepost | guest hall')
    def outline(a,r=1):
        return p+V((11.68*cos(a)-1.33*sin(2*a))*r,(10.61*sin(a)+1.39*cos(2*a)+1.39)*r)
    def stem(a):return 6.78+1.3*sin(a-.7)+.42*cos(2*a)
    q=_petal_ground(b,p,outline,stem)
    _new_access(c,q.x,q.y,6.07,(715.17,84.20,2.13),(714.44,74.62,1.61))
    _leaf_path(b,'shell path',lambda t:V(716-4.74*sin(pi*.69*t)**2,85.65+9.13*t),
               lambda t:3.43+.43*sin(pi*t),.377,.172,23,'ivory','teal')
    b.box('nameplate',q+Z*5.19,(7.93,.344,1.38),'navy')
    label('Tidepost | sign','T I C K E T S',q+Z*5.19+Y*.19,.86,'cream',c,rotation=(pi/2,0,pi))
    for s in (-1,1):
        a=pi/2+s*.342
        b.rail('hoops',[q+X*(-s*3.29)+Z*5.19,outline(a)+Z*5.94,outline(a)+Z*stem(a)],.141,'brass',8)
    # Curved customer desk, service hatches and two separate stanchion lanes.
    D=V(716,68,.37)
    for i in range(32):
        a=.57+i*2.0/32
        u=_e(a);v=_f(a)
        b.band('steam bent counter',D+Z*1.01,6.19,7.56,a,a+2./32,'deep_jade',1.013,1)
        b.band('desk rail',D+Z*.19,6.09,7.66,a,a+2./32,'brass',.106,1)
        b.band('marble top',D+Z*1.19,6.04,7.71,a,a+2./32,'cream',.18,1)
        b.bar('ridged counter',D+u*7.564,D+u*7.564+Z*1.04,.068,'copper',6)
    for j in (-1,1):
        a=pi/2+.664*j;u=_e(a);v=_f(a);p1=D+u*6.69+Z*1.19
        b.bar('screen base',p1,p1+Z*.423,.092,'brass',8)
        b.box('display',p1+Z*.625,(.804,.117,.586),'navy',v,-u)
        b.box('display',p1+Z*.625+u*.065,(.694,.034,.493),'glass',v,-u)
        b.bal('queue guide',[V(716+s*j,77.4+i*1.12,.37) for i,s in enumerate((2.36,2.74,3.019,3.10))],.981,1.21)
        # Curved walls of return cubbies face north-east / north-west.
        for i in range(6):
            a=-pi/2+j*(.14+.184*i)
            p1=outline(a,.817)+Z*.37
            u=_f(a);v=-_e(a)
            for k in range(3):
                h=.632+1.28*k;pt=p1+Z*h
                b.box('deposit lockers',pt,(1.946,1.026,1.221),'lightwood',u,v)
                b.box('locker doors',pt+v*.53,(1.781,.046,1.064),'jade' if (i+k)%3 else 'linen',u,v)
                b.box('slot',pt+v*.571+Z*.167,(.55,.021,.179),'brass',u,v)
                b.bar('locks',pt+v*.539+u*.676,pt+v*.626+u*.676,.077,'gold',8)
    # Visitor map: a hand-drawn elliptical cable route, two terminals, three pylons.
    pt=V(708.39,76.44,.37);u=V(.349,-.937).normalized();v=Z.cross(u)
    for s in (-1,1):b.bar('map legs',pt+u*s*1.42,pt+u*s*1.42+Z*3.71,.086,'brass',8)
    b.box('route relief',pt+Z*2.51,(4.16,.184,2.61),'teal',u,v)
    route=[pt+Z*(2.523+.69*sin(T*i/42))+u*(1.67*cos(T*i/42))+v*.135 for i in range(43)]
    b.rail('route',route,.063,'gold')
    for i in (0,6,11,16,21):b.orb('stops',route[i],.149,'light',9,4)
    for a in (.646,1.26):
        q1=V(722.79,78.57,.37)+_e(a)*1.5
        _bench(b,q1,a+pi/2,2.16)
    b.bake()
    b=_Kit(c,'ROOF_Tidepost_Nautilus')
    # Archimedean visual sweep, made of curved nested gores and an oculus.
    eye=p+V(2.29,-2.11,12.791);n=48
    def rp(i,j):
        a=i*T/n;t=j/9
        rim=outline(a,1.132+.058*cos(a-.48))+Z*(stem(a)+.27)
        ang=t*1.006
        return eye+(Quaternion(Z,ang)@(rim-eye))*((1-t)**1.13)+Z*(2.02*sin(t*pi)+.289*sin(6*a+1.8*t))
    for i in range(n):
        for j in range(8):
            ps=[rp(i,j),rp(i+1,j),rp(i+1,j+1),rp(i,j+1)]
            m=('ivory','cream','glass','teal','jade','mint')[(i//2)%6]
            b.facet('mother of pearl',m,ps,.176)
        if i%2==0:b.rail('helix ribs',[rp(i,j)+Z*.087 for j in range(9)],.092,'gold',7)
        b.bar('rim',rp(i,0),rp(i+1,0),.139,'gold',8)
        b.facet('sky eye','glass',[rp(i,8),rp(i+1,8),eye+Z*1.07],.166)
    b.tier('copper beacon',eye,[(.58,.54,.71,1.38,'navy'),(.36,.47,1.28,2.68,'light'),
                                (.66,.07,2.66,3.499,'copper')],12)
    for i in range(7):
        u=_e(i*T/7);b.bar('beacon cage',eye+u*.372+Z*1.29,eye+u*.451+Z*2.71,.043,'brass',6)
    b.bake()

def _chimes():
    c=_a('carillon','风琴花谷 · 林间钟乐园','experience',662,320,
         '两道弧形管钟和低音铜鼓围绕蜿蜒听音步道。十九只共鸣管均有独立摆槌与脚踏键，供场景演示；不含录音。',(663.81,329.59,.173))
    c['camera_xyz']=[688.3,326.11,5.63];c['look_at']=[660.31,316.11,3.32]
    c['resonators']=19
    b=_Kit(c,'Carillon | musical garden')
    def course(t):return V(633.3+60.33*t,316.58+1.79*sin(T*t+.11)+.635*cos(2.23*T*t))
    def path(t):return V(630.25+68.41*t,323.48+1.71*sin(T*t+.12)+.49*cos(2.24*T*t))
    _leaf_path(b,'orchard lane',path,lambda t:2.77+.37*sin(3*pi*t),.188,.186,57,'sandstone','cream')
    for t0,x in ((.14,633.08),(.49,664.53),(.817,689.43)):
        q=path(t0)
        _leaf_path(b,'trumpet paths',lambda t:q.lerp(V(x,329.37),t)+X*1.26*sin(pi*t),
                   lambda t:2.06+.24*sin(pi*t),.174,.162,13,'limestone','jade')
    _leaf_path(b,'watercourse',course,lambda t:1.68+.177*cos(7*T*t),.428,.419,78,'grass_dark','jade')
    for layer in (0,1):
        pts=[]
        for i in range(85):
            t=i/84;a=course(t)
            h=6.18+3.26*sin(2*T*t+.75)+2.02*cos(3*T*t)+1.38*sin(T*t+.21)
            q=a+Z*(7.29+h*.516)+Y*(-.285 if layer else 0)
            pts.append(q+Z*(.594 if layer else 0))
            if layer==0 and i%4==0:
                p1=a-Y*.77
                b.disk('bell footing',p1+Z*.486,.513,.967,'stone',9,.43)
                b.bar('trellis',p1+Z*.917,q,.182,'teal',9,.114)
                b.bar('brass joints',q-Z*.31,q+Z*.29,.214,'brass',8,.269)
                b.orb('amber light',q+Z*.421,.26,'light',9,5)
                if i%8==0:
                    for side in (-1,1):
                        b.bar('fork arms',q-Z*2.31,q+X*side*1.09-Z*.18,.103,'jade')
        b.rail('organ case',pts,.187 if layer else .241,'gold' if layer else 'deep_jade',8)
    # Nineteen distinct tuned-looking cylindrical resonators with stepped flares.
    for i in range(19):
        t=(5+4*i)/84
        q=course(t);h=6.18+3.26*sin(2*T*t+.75)+2.02*cos(3*T*t)+1.38*sin(T*t+.21)
        top=7.29+h*.516
        r=.207+(18-i)*.004
        z0=1.63+.394*(i%5)*.61
        m=('copper','brass','teal','gold','rose')[i%5]
        b.tier('resonators',q,[(r*1.18,r,z0,z0+.27,m),(r,r,z0+.25,top-.993,m),
                           (r,r*1.96,top-.998,top-.43,m),(r*1.96,r*2.03,top-.44,top-.358,'gold'),
                           (r*1.84,r*1.79,top-.356,top-.35,'ink')],16)
        b.disk('hollow bells',q+Z*z0,r*.96,.03,'ink',13)
        for s in (-1,1):b.bar('ties',q+X*r*s+Z*(top-1.18),q+X*s*.91+Z*(top+.026),.053,'brass',6)
        for z in (z0+.33,top-1.36,3.6):b.disk('engraved rings',q+Z*z,r+.057,.14,'gold',13)
        # Head held off the tube at all poses. Each one has a separate rocker.
        pt=q+Y*.987+Z*1.32
        b.bar('pivot post',pt-Z*.92,pt,.105,'deep_jade',7)
        b.bar('trunnion',pt-X*.304,pt+X*.304,.168,'gold',9)
        b.box('key',pt+Y*.74-Z*.89,(.89,1.9,.18),'deep_jade')
        b.box('touch plate',pt+Y*.99-Z*.726,(.711,1.04,.14),'cream' if i%5 not in (0,2) else 'navy')
        b.orb('key light',pt+Y*1.314-Z*.646,(.105,.105,.038),'light',7,4)
        r1=_Kit(c,'CH_Mallet_%02d'%(i+1),pt)
        r1.bar('handle',pt,pt+Z*1.874,.087,'lightwood',7,.055)
        r1.bar('counterweight',pt-Z*.46,pt-Z*.14,.144,'brass',9,.104)
        r1.orb('felt striker',pt+Z*1.88,(.231,.232,.214),'coral' if i%2 else 'linen',11,6)
        r1.bake()
    for x,y,z in ((644.86,322.1,1.04),(649.18,322.66,.96),(673.41,320.05,1.19),(677.46,319.89,.92)):
        q=V(x,y,.18)
        b.tier('hand drums',q,[(.65,.78,0,z*.64,'deep_jade'),(.78,.68,z*.64,z,'coral'),
                               (.68,.738,z,z+.098,'gold'),(.63,.641,z+.096,z+.142,'cream')],14)
        for k in range(7):
            u=_e(k*T/7);b.bar('drum laces',q+u*.68+Z*.14,q+u*.803+Z*z*.63,.032,'gold',5)
    for x,y,a in ((657.6,327.18,0),(669.65,326.89,-.13),(679.06,326.4,.1)):
        _bench(b,V(x,y,.14),a,3.14)
    b.bake()

def build():
    _basebuild()
    _craft();_passage();_chimes();_rink_props();_metalwork();_silktools();_ticket_tools()
    _tea_things();_tableoptics();_racekit()

# ----------------------------- Groundscape -------------------------------
def _promenade(b,lo,hi,fixed,width,height,vertical=False,sd=0):
    """Paver courses on an irregular spine. The end pads always join the
    original gates; the centerlines, channels and widening verge bow apart."""
    length=hi-lo;N=int(length/2.32)+1
    def edge(t,f):
        x=lo+length*t
        bell=sin(pi*t)**2
        w=.5*width
        if not vertical:
            if fixed==334.5:
                bend=-.18*bell*(1-cos(12.36*t));w+=bend
            else:
                bend=(.84*sin(T*t*3.17+.62*sd)+.74*sin(T*t*1.61-.74*sd))*bell**.41
                w+=.36*bell*(1.03+cos(T*t*5.38+sd))
            return V(x,fixed+bend+f*w,height)
        if fixed in (600,675,755):
            bend=(2.86 if fixed!=675 else -3.27)*bell*sin(4.23*t+.36)
        else:
            a=4.86*t+sd
            bend=(2.02*sin(3.29*a)-1.31*cos(1.56*a))*bell**.51
            if fixed==537:bend=abs(bend)
            if fixed==813:bend=-abs(bend)
        w+=.34*bell*(1.19+sin(T*t*2.46+sd))
        return V(fixed+bend-f*w,x,height)
    for j in range(N):
        t=j/N;v=(j+1)/N
        def band(f0,f1,d,m):
            pts=[edge(t,f0),edge(v,f0),edge(v,f1),edge(t,f1)]
            b.facet('pedestrian paving',m,[p+Z*d for p in pts],.137)
        band(-1,1,0,'pave')
        for s in (-1,1):
            band(.948*s-.038,.948*s+.038,.015,'cream')
            if (j+sd)%6 in (0,1,2,3):band(.86*s-.012,.86*s+.012,.017,'brass')
        if j%4==0:
            d=.013
            pts=[edge(t,-.84),edge(t+.187/length,-.84),edge(t+.187/length,.84),edge(t,.84)]
            b.facet('pedestrian paving','limestone',[q+Z*d for q in pts],.09)

def _orchard(b,p,h,kind=0,key=0):
    rng=random.Random(3113+key*16457)
    colours=(('leaf_light','leaf','grass_dark'),('flower','peach','rose'),('mint','leaf_light','leaf'),
             ('peach','flower','coral'),('leaf','grass_dark','teal'),('jade','grass_dark','leaf'))
    a,b1,c=colours[kind]
    tilt=_e(rng.uniform(0,T))
    elbow=p+tilt*h*.033+Z*h*.331
    b.bar('birch trunk',p,elbow,.036*h,'wood',7,.024*h)
    tip=elbow-tilt*.062*h+Z*.477*h
    b.bar('birch trunk',elbow,tip,.027*h,'wood',7,.014*h)
    for i in range(5):
        u=_e(1.27*i+key*.71)
        d=(.102+.09*rng.random())*h if i<4 else 0.
        q=tip+u*d+Z*h*(.032 if i==4 else -.19+.041*i)
        v=elbow.lerp(tip,.19*i)
        b.bar('birch limbs',v,q,.021*h,'wood',6,.009*h)
        g=h*rng.uniform(.14,.195)
        b.orb('pollarded branches',q,(g*1.114,g,g*.871),(c,b1,b1,a,a)[i],8,4)
        if kind in (1,3):
            b.orb('flowering tips',q+u*.34*g+Z*g*.48,(.71*g,.617*g,.568*g),'flower' if i%3 else 'peach',7,4)
    # Roots and the tiny dark flush of ground at each tree are one terrace.
    for k in range(3):b.bar('buttress roots',p+_e(2.11*k+key)*h*.059,p+Z*h*.142,.015*h,'darkwood',5,.022*h)

def _petal_bed(b,p,a,w,d,bend,seed):
    # Unequal freeform flowerbeds, edged but not rectangular.
    u,v=_e(a),_f(a);n=12
    def q(t,s):
        return p+u*(w*(t-.5))+v*(d*(.57*(sin(pi*t)**.64)*s*(1+.13*cos(T*t+seed)))+bend*sin(T*t+.21*seed))
    for i in range(n):
        for f,h,m in ((1,.398,'limestone'),(.904,.476,'grass_dark')):
            pts=[q(i/n,-f),q((i+1)/n,-f),q((i+1)/n,f),q(i/n,f)]
            if i==0:pts=pts[:3]
            if i==n-1:pts=pts[:2]+pts[3:]
            b.facet('ribbon beds',m,[v1+Z*h for v1 in pts],h)
    rng=random.Random(seed*571+177)
    for j in range(int(w/.97)):
        t=(j+.81)/(int(w/.97)+.72)
        e=q(t,.37*sin(j*1.21+seed*.2))+Z*.598
        r=rng.uniform(.46,.89)
        b.orb('windblown hedges',e,(1.22*r,1.04*r,.791*r),('leaf','leaf_light','grass_dark')[int(rng.random()*3)],7,4,u,v)
        for k in range(2):
            f=e+u*((rng.random()-.5)*r)+v*(rng.random()-.5)*r+Z*.66*r
            b.orb('clusters',f,(.204,.162,.19),('peach','flower','coral','cream','lavender')[(j//2+seed)%5],6,3)

def _corner(b,p,r,skew,phi,kind=0):
    """Trace a pinwheel, an astrolabe or wave mosaics rather than repeating pads."""
    u,v=_e(phi),_f(phi)
    n=48
    def q(t,s,dz=0):
        g=T*t
        rad=r*(1+.086*cos(3*g+phi)+.108*sin(2*g+phi))*s
        return p+v*rad*skew*sin(g)+u*rad*cos(g)+Z*dz
    for j in range(n):
        a=j/n;t=(j+1)/n
        for r1,r2,off,m in ((0,.685,.003,'limestone'),(.685,.818,.004,'sandstone'),(.818,.86,.004,'ivory'),
                    (.86,1,.002,'sandstone' if (j+kind)%8 not in (0,1) else 'limestone')):
            pts=[q(a,r1,off),q(a,r2,off),q(t,r2,off),q(t,r1,off)]
            if not r1:pts=pts[:-1]
            b.facet('pedestrian paving',m,pts,.101)
    if kind==0:
        b.arc('pedestrian paving',p+Z*.018,r*.437,'jade',.061,n=42)
        b.arc('pedestrian paving',p+Z*.019,r*.40,'gold',.054,n=42)
        _star(b,p+Z*.024,r*.382,12,'copper',pi/4+phi)
    elif kind==1:
        for j in range(8):
            a=j/8
            b.facet('pedestrian paving','teal' if j%2 else 'copper',
                    [q(a,.043,.018),q(a,.26,.018),q(a+.087,.58,.018),q(a+.066,.23,.018)],.042)
        b.disk('pedestrian paving',p+Z*.017,r*.094,.038,'jade',19)
    else:
        for i in range(3):
            run=[p+u*(r*.97*(j/18-.5))+v*(r*.121*(sin(T*j/18+phi)+(i-1)*.96))+Z*.028 for j in range(19)]
            b.rail('pedestrian paving',run,.051,'teal' if i%2 else 'copper',6)

def _breathegarden(c):
    b=_Kit(c,'Cloud Island | sloping terraces')
    # Corner gardens and natural hollows. The rings around the gliders and
    # the launch island have intentionally different rises and rhythms.
    rng=random.Random(175944)
    for x,y,r,skew,angle,m in ((622,100,11.71,.89,-.81,1),(705,100,10.01,.76,.43,2),
            (622,180,15.18,.707,.85,0),(705,180,13.12,.889,.26,1),
            (622,250,12.14,.84,-.528,2),(705,250,10.08,.786,.66,0),
            (600,95,8.95,.91,.145,2),(673.37,99.13,9.51,.73,.931,1),(755,101,8.38,.786,-.27,0)):
        _corner(b,V(x,y,.263),r,skew,angle,m)
    # No two sweeping beds are parallel, even in the narrow facade strips.
    specs=[(553.19,168.96,-.032,14.72,3.48,.52),(574.67,169.04,.048,21.86,3.93,.26),
           (602.3,168.88,-.067,15.95,3.41,.32),(729.63,169.13,.014,17.24,3.77,.48),
           (758.85,168.96,.012,24.23,3.42,.51),(790.21,169.19,-.064,14.34,3.57,.47),
           (553.13,190.81,.21,12.97,3.53,.47),(601.46,190.83,-.081,18.32,3.72,.51),
           (554.47,241.35,.056,14.84,3.54,.33),(579.98,241.36,-.025,24.58,3.31,.33),
           (601.63,241.31,.051,13.73,3.08,.43),(718.83,260.16,.146,9.12,4.28,.45),
           (794.73,260.83,-.237,12.45,4.62,.71),(552.1,277.78,-1.009,12.07,3.65,.7),
           (607.23,279.18,1.322,13.93,4.07,.81),(600.01,319.59,-.61,13.27,4.55,.62),
           (554.71,312.36,.877,17.62,3.68,.62),(644.18,112.03,-.56,19.01,4.32,1.36),
           (687.11,113.87,.657,18.22,4.73,.62),(642.01,163.63,.74,21.06,4.88,.82),
           (686.62,164.92,-.767,19.73,4.13,.73),(685.74,260.69,.397,15.41,3.52,.53),
           (640.03,260.41,-.446,17.38,3.41,.44),(636.43,199.47,-1.046,11.52,3.94,.87),
           (688.62,237.98,-.832,14.69,3.96,.74),(638.68,235.69,.978,13.37,3.55,.65),
           (690.21,198.06,.991,14.93,4.1,.55),(545.39,66.91,1.12,16.47,3.04,.76),
           (577.22,59.39,.14,22.48,4.36,.82),(627.52,73.78,1.638,19.21,3.1,.62),
           (648.06,59.12,-.03,23.23,3.48,.52),(664.73,84.63,1.29,14.81,3.42,.39),
           (729.61,60.84,.18,17.33,3.36,.59),(769.49,61.37,-.156,15.19,3.1,.48),
           (809.52,84.45,1.178,21.64,4.09,.56),(809.08,64.53,-1.074,12.22,4.22,.66)]
    for j,(x,y,a,w,d,e) in enumerate(specs):_petal_bed(b,V(x,y,.023),a,w,d,e,j+3)
    # Two paths skirt the canopy's lower court and two wrap existing plazas.
    _leaf_path(b,'pedestrian paving',lambda t:V(719.07+75.99*t,191.32+2.28*sin(2.08*pi*t)),
             lambda t:1.57+.3*cos(2*T*t),.152,.151,46,'sandstone','cream')
    _leaf_path(b,'pedestrian paving',lambda t:V(792.91+7.51*sin(.97*pi*t),191.84+50.09*t),
             lambda t:1.32+.32*sin(3*T*t),.13,.126,40,'limestone','cream')
    for i,(x,y,r,a0,a1) in enumerate(((580,295,29.2,4.712,7.89),(664,139,30.68,1.57,4.713),
               (664,216,27.56,-1.7,1.62),(580,295,29.82,1.608,4.64))):
        _leaf_path(b,'pedestrian paving',lambda t:V(x,y)+_e(a0*(1-t)+a1*t)*(r+.63*sin(4*pi*t)),
             lambda t:1.57+.31*cos(2*T*t+i),.136,.142,48,'sandstone','limestone')
    # Clumps of mixed ornamental blossom, silver linden and hornbeam break up
    # the gridded rooflines. Avoid both road centers and tramway clearances.
    trees=[(544.01,71.2,7,0),(546.13,62.74,7.3,3),(551,59.33,9.2,2),
           (586,86.27,5.27,4),(589.3,83.71,6.4,0),(590.91,61.23,8.18,2),
           (611.12,68.09,9.4,0),(611.65,73.71,8.6,1),(630.42,84.24,10.36,4),
           (629.18,68.38,11.07,2),(635.61,60.09,6.24,1),(658.93,60.16,8.56,2),
           (662.43,88.69,7.6,3),(665.14,84.96,8.2,0),(687.32,65.75,9.36,4),
           (698.57,61.39,7.98,3),(703.67,64.22,5.4,2),(730.54,63.07,6.6,0),
           (730.26,87.03,6.89,1),(742.22,90.12,9.1,2),(742.72,67.28,7.1,0),
           (766.22,62.17,7.74,4),(785.98,59.31,8.21,3),(793.91,59.41,7.13,2),
           (808.92,79.97,10.73,4),(813.17,70.02,8.16,2),(808.73,63.71,8.24,1),
           (547.27,158.31,7,0),(546.74,167.39,7.22,1),(559.74,169.47,7.3,2),
           (592.03,169.26,7.1,3),(635.4,115.96,9.63,3),(638.57,112.17,10.3,2),
           (646.64,108.59,7.86,1),(641.42,161.73,6.2,0),(645.57,166.92,6.3,1),
           (688.22,108.73,8.23,0),(692.48,112.44,9.31,3),(693.12,161.56,7.44,2),
           (687.62,165.12,6.01,4),(685.24,169.35,6.71,2),(721.91,168.98,6.02,0),
           (751.64,169.26,7.16,2),(781.46,168.77,7.04,1),(799.86,168.71,8.2,0),
           (801.23,111.05,7,1),(801.8,137.98,6.66,4),(548,199.18,5.31,1),
           (546.41,233.77,6,2),(553.12,190.42,6.88,3),(601.36,190.89,7.04,0),
           (595.06,241.22,6.51,0),(645.12,192.17,7.72,2),(638,198.56,9.21,3),
           (693.07,206.11,8.65,0),(691.96,199.25,8.36,2),(686.18,192.39,6.81,1),
           (637.46,233.46,8.79,1),(647.16,238.13,6.02,0),(689.49,236.67,7.04,4),
           (693.11,229.84,8.71,2),(741.47,193.15,8.64,0),(773.2,194.32,8.44,3),
           (766.06,193.77,9.51,4),(795.71,195.34,8.92,0),
           (548.89,266.39,9.89,4),(551.47,261.87,8.21,2),(567.45,261.38,10.16,1),
           (549.66,283.03,12.36,0),(552.16,280.72,8.61,1),(550.27,310.11,8.64,4),
           (555.71,315.56,8.74,2),(561.54,321.54,10.01,3),(584.1,325.08,6.11,1),
           (589.79,324.89,9.74,4),(610,318.43,11.6,2),(606.78,310.43,7.55,0),
           (611.06,304.2,10.08,1),(608.03,277.83,8.89,3),(608.51,269.38,11.42,2),
           (599.66,263.08,10.2,2),(634.67,266.44,11.31,4),(630.53,271.81,10.87,0),
           (688.44,263.26,9.32,1),(692.37,267.83,8.3,2),(691.46,306.55,9,4),
           (637.71,305.33,10.05,1),(644.12,329.04,5.99,3),(679.84,328.05,7.35,2),
           (716.84,263.36,7.31,3),(800.38,262.01,10.12,0),(796.39,274.47,6.53,1),
           (798.18,293.18,7.19,4),(799.54,320.64,10.41,2),(799.84,310.98,7.21,1)]
    for i,(x,y,h,k) in enumerate(trees):
        _orchard(b,V(x,y,.02),h,k,i)
    # The high diagonal strings and hand-cut silk pennants connect both
    # sides of a lane without ever depending on the moving overhead rope.
    for j,(a,d,h1,h2) in enumerate(((V(610.85,86.53),V(615.06,108.62),11.43,9.72),
                        (V(631.61,89.73),V(635.28,107.16),10.04,11.14),
                        (V(687.1,88.42),V(697.02,108.48),12.28,10.73),
                        (V(552.3,171.13),V(562.76,188.91),9.4,10.27),
                        (V(677.48,170.29),V(684.41,190.77),9.88,9.04))):
        for q,h in ((a,h1),(d,h2)):
            b.tier('painted masts',q,[(.363,.286,.01,.721,'stone'),(.18,.103,.72,h,'jade'),(.236,.079,h,h+.57,'gold')],9)
            b.orb('mast lamp',q+Z*(h+.61),.186,'light',8,4)
        def q1(t):return a.lerp(d,t)+Z*(h1*(1-t)+h2*t-1.97*sin(pi*t))
        b.rail('banner cord',[q1(i/27) for i in range(28)],.038,'copper',6)
        for i in range(2,25):
            f=q1((i+.5)/27);p0=q1(i/27);p1=q1((i+1)/27)
            low=f-Z*(.847+.34*sin(i*2.36))+.18*X
            b.slab('silk pennants',('coral','mint','cream','gold','navy')[(i+j)%5],[p0,low,p1],.027)
            if i%4==0:b.orb('light seed',low,.098,'light',7,4)
    b.bake()

# ---------------------------- Inside the arena ---------------------------
def _arena_details(b):
    # An origami mountain frieze cut from chalk, enamel and navy felt.
    p=V(757,164.96,5.89)
    rng=random.Random(1279)
    for layer,(m,z) in enumerate((('glass',4.54),('roof',2.29),('navy',.29))):
        path=[p+V(-39.23+i*78.46/34,-layer*.16,z+rng.uniform(.18,2.68)) for i in range(35)]
        for j,(q,r) in enumerate(zip(path,path[1:])):
            b.slab('enamel peaks',m,[V(q.x,q.y,4.41),V(r.x,r.y,4.41),r,q],.091)
            b.bar('peaks silver trim',q-Y*.072,r-Y*.072,.038,'ivory',6)
    # Medal panels with two-tone applied stars; sightline behind the seats.
    for j,dx in enumerate((-29.4,-20.31,-11.48,11.48,20.31,29.4)):
        pt=p+X*dx-Y*.67+Z*4.29
        b.slab('championship ribbons',('teal','terra','navy')[j%3],
          [pt-X*2.26-Z*2.34,pt-Z*3.97,pt+X*2.26-Z*2.34,pt+X*2.26+Z*3.18,pt-X*2.26+Z*3.18],.089)
        b.bar('ribbon rods',pt-X*2.78+Z*3.11,pt+X*2.78+Z*3.11,.131,'gold',9)
        _crest(b,pt-Y*.127,1.49,'gold')
    b.box('arena roundel',p-Y*.69+Z*4.29,(15.76,.13,3.8),'deep_jade')
    label('Rime | end zone relief','R I M E   I C E',p-Y*.783+Z*4.29,1.78,'ivory',b.c)
    for i in (-1,1):
        n=-X*i;u=Z.cross(n);q=V(757+i*32.77,139,9.43)
        b.box('scoreboard chassis',q,(.52,10.51,5.18),'jade')
        b.box('board screen',q+n*.29,(9.94,.116,4.63),'ink',u,-n)
        for s in (-1,1):
            b.bar('braces',q+u*s*3.67-X*i*.03,q+u*s*3.67+X*i*7.75+Z*1.39,.169,'brass',8)
            b.bar('braces',q+u*s*3.67-Z*1.87,q+u*s*3.67+X*i*7.75-Z*.1,.124,'brass',8)
        for j,d in enumerate((0,2,1,4)):
            k=q+u*(j-1.5)*2.19+n*.394+Z*.216
            segs=((0,1.184,1.083,.139),(.598,.619,.137,.999),(.598,-.619,.137,.999),
                  (0,-1.184,1.083,.139),(-.598,-.619,.137,.999),(-.598,.619,.137,.999),(0,0,1.05,.143))
            for l,(a,z,w,h) in enumerate(segs):
                b.box('time segments',k+u*a+Z*z,(w,.084,h),'light' if l in ((0,1,2,3,4,5),(1,2),(0,1,6,4,3),(),(5,6,1,2))[d] else 'slate',u,-n)
        for s in (-1,1):
            pt=q+Z*(.232+s*.516)+n*.39
            b.bar('interval pair',pt,pt+n*.095,.101,'light',8)
            for k in range(5):
                b.box('score lights',q+n*.392+u*s*(1.01+k*.637)-Z*1.69,(.417,.08,.153),
                      'mint' if k<(2 if s==1 else 3) else 'slate',u,-n)
    # Edge walls, precision artwork on the two rental desks and pad gates.
    for s in (-1,1):
        ctr=V(757+s*17.16,118.51,.4)
        b.box('hire enamel',ctr-Y*.81+Z*.69,(4.74,.105,.72),'navy')
        label('Rime | rental station','H I R E' if s<0 else 'R E T U R N',ctr-Y*.878+Z*.69,.438,'cream',b.c)
        for j in range(10):
            for k in range(3):
                a=ctr+X*(j-4.5)*1.21+Y*1.731+Z*(k+.5)*.899
                for l in range(3):
                    b.box('locker vents',a+Z*(.031-l*.074),(.404,.033,.035),'slate')
                b.bar('lockers',a+X*.331,a+X*.331-Y*.076,.059,'brass',9)
        for k in range(7):
            q=V(757+s*34.21,121.93+k*5.68,.4)
            b.box('bench mat',q-X*s*.925+Z*.026,(1.782,3.71,.052),'deep_jade')
        q=V(757+s*2.33,124.4,.49)
        b.disk('gate column',q+Z*1.22,.129,2.44,'jade',11)
        b.disk('gate lamp',q+Z*2.56,.147,.29,'light',8)
        b.box('rubber tile',q+X*s*1.08-Y*1.69-Z*.041,(2.36,3.06,.064),'rubber')
        for j in range(8) if s==1 else ():
            p=V(757+(-18+5.18*j),153.31,1.24)
            b.box('dasher emblems',p,(2.04,.08,.52),'teal' if j%2 else 'terra')
            for u in (-1,1):
                b.bar('dasher motif',p-Y*.063+X*u*.638,p-Y*.063+X*u*.176+Z*.14,.043,'cream',6)

# ------------------------------- Small objects ---------------------------
class _Mini(_Kit):
    """Precise separately detachable items, modelled in their OWN local frame.
    Sub-mm authored markings are kept local until the object receives its pose."""
    def __init__(self,slug,title,kind,host,station,loc,angle,span,desc):
        c=asset('island-north','cloud-mini-'+slug,title,'prop',loc,desc)
        c['host_asset_id']='cloud-'+host;c['prop_type']=slug;c['prop_category']=kind
        c['mount']=station;c['placement']=station
        super().__init__(c,'North | '+slug)
        self.o=V(0,0,0);self.loc=Vector(loc);self.angle=angle;self.span=span
        self.shot((span*1.18,-span*1.57,span*1.11),(0,0,span*.284),51)
    def shot(self,eye,watch,lens=51):
        R=Quaternion(Z,self.angle)
        self.c['camera_xyz']=[float(q) for q in (self.loc+R@Vector(eye))]
        self.c['look_at']=[float(q) for q in (self.loc+R@Vector(watch))]
        self.c['lens_mm']=float(lens)
    def bake(self):
        # Preserve the hand-picked view, but don't clip the tallest silhouettes:
        # 36 mm sensor, 16:9 with 4.8% safe area along each edge, Blender -Z axis.
        eye=Vector(self.c['camera_xyz'])
        view=(Vector(self.c['look_at'])-eye).to_track_quat('-Z','Y').inverted()
        orient=view@Quaternion(Z,self.angle)
        origin=view@(self.loc-eye)
        slope=0.
        for (part,m),(v,f) in self.chunks.items():
            if not f:continue
            o=mesh(self.title+' / '+part+' / '+(m if isinstance(m,str) else 'enamel'),v,f,self.c,m,self.loc)
            o.rotation_euler[2]=self.angle
            for coord in v:
                p=origin+orient@Vector(coord)
                if p.z<-.001:
                    slope=max(slope,max(abs(p.x),abs(p.y)*16/9)/-p.z)
        if slope>0:
            self.c['lens_mm']=min(self.c['lens_mm'],round(18*.904/slope,2))
        self.chunks.clear()
    def turn(self,name,layers,material,n=20,x=X,y=Y,z=Z):
        """Loft successive offset elliptical sections incl. inner returns."""
        vv=[];fs=[]
        for p,a,b in layers:
            vv.extend([p+x*(a*cos(j*T/n))+y*(b*sin(j*T/n)) for j in range(n)])
        for k in range(len(layers)-1):
            for i in range(n):
                a=k*n+i;b=k*n+(i+1)%n
                fs.append((a,b,b+n,a+n))
        fs.extend([tuple(reversed(range(n))),tuple(range(len(vv)-n,len(vv)))])
        self.put(name,material,vv,fs)
    def lathe(self,name,p,profile,m,n=24):
        self.turn(name,[(p+Z*h,r,r) for r,h in profile],m,n)

def _silver():return mat('north_polished_steel','#BACCD0',metallic=.82,roughness=.233)

def _rink_props():
    # 1. Two shaped hire boots. The hollow shells are lofted from 12 rings;
    #    the chrome runners, sole welt, grommets and laces are real geometry.
    b=_Mini('laced-skates','霜环 · 双人字系带冰鞋','rink-equipment','rime','hire counter',
            (739.84,118.22,1.843),.028,.51,'可租冰鞋一双，有空心鞋口、复合鞋底、弧形冰刀、铜扣和交叉编带。')
    steel=_silver()
    for s in (-1,1):
        theta=s*.128;u,v=_e(theta),_f(theta)
        def pt(x,y,z):return V(s*.106,s*.022)+u*x+v*y+Z*z
        # Toe faces -Y in the camera. Pointed runner with a gently raised end.
        line=[(-.183,.035),(-.161,.016),(-.13,.004),(-.093,0),(.069,0),(.119,.004),(.172,.009),
              (.179,.025),(.097,.022),(.021,.022),(-.112,.023),(-.151,.035),(-.167,.047)]
        b.slab('silver runners',steel,[pt(.0028,y,z) for y,z in line],.0056)
        for yd in (-.098,.088):
            b.turn('stanchions',[(pt(0,yd,z),r,r*1.28) for z,r in ((.016,.014),(.037,.011),(.052,.021),(.059,.024))],
                     steel,10,u,v)
            b.box('skate plate',pt(0,yd,.059),(.056,.069,.008),steel,u,v)
            for side in (-1,1):b.disk('rivets',pt(.021*side,yd,.06),.0043,.007,'gold',8)
        b.turn('heel',[(pt(0,.091,.063),.041,.056),(pt(0,.091,.076),.046,.059)],
                     'rubber',18,u,v)
        b.turn('leather',[(pt(0,y,z),r,t) for z,y,r,t in (
             (.063,-.008,.049,.144),(.072,-.008,.058,.151),(.087,-.008,.057,.151),
             (.116,-.007,.057,.145),(.138,.008,.056,.131),(.159,.035,.053,.101),
             (.201,.06,.049,.072),(.238,.064,.052,.069),(.252,.064,.056,.072),
             (.258,.064,.056,.072),(.257,.064,.044,.064),(.212,.063,.044,.059))],'ivory',20,u,v)
        b.turn('sole trim',[(pt(0,-.007,z),r,t) for z,r,t in ((.062,.054,.147),(.067,.061,.155),(.079,.062,.155),(.081,.058,.153))],
               'navy',20,u,v)
        b.turn('ankle liner',[(pt(0,.064,z),r,t) for z,r,t in ((.241,.055,.071),(.254,.06,.076),(.264,.057,.073),
                (.267,.041,.062),(.224,.041,.057))],'teal' if s<0 else 'coral',19,u,v)
        b.turn('inside',[(pt(0,.063,.218),.044,.06),(pt(0,.063,.22),.044,.06)],'ink',16,u,v)
        for sign in (-1,1):
            b.rail('swept heel trim',[pt(sign*x,y,z) for x,y,z in ((.044,.089,.184),(.052,.058,.152),
                      (.047,.021,.129),(.048,-.039,.112),(.037,-.112,.108))],.0039,'brass',6)
            b.bar('shoe crest',pt(sign*.049,.067,.206),pt(sign*.054,.067,.206),.018,'gold',10)
            b.bar('shoe jewel',pt(sign*.054,.067,.206),pt(sign*.057,.067,.206),.011,'jade',9)
        eye=[(-.101,.142),(-.074,.151),(-.046,.164),(-.021,.178),(-.009,.198),(-.006,.22),(-.009,.239)]
        for k,(y,z) in enumerate(eye):
            for sign in (-1,1):
                q=pt(.023*sign,y,z)
                b.orb('lace holes',q,(.0061,.0051,.0063),'brass',8,4)
                if k:
                    w,t=eye[k-1];end=pt(-.023*sign,w,t)
                    b.rail('crossed laces',[q,(q+end)*.5-.013*v+.007*Z+Z*.0014*sign,end],.0028,'navy',6)
        knot=pt(0,-.022,.242)
        b.orb('knot',knot,.0071,'coral',8,4)
        for sign in (-1,1):
            b.rail('lace bow',[knot+u*sign*(.021+.021*cos(j*T/15))+Z*.01*sin(j*T/15)-v*.004 for j in range(16)],.0029,'navy',6)
            b.bar('loose end',knot,pt(.028*sign,-.038,.195),.0027,'navy',6)
    b.shot((.405,-.691,.412),(0,0,.113),42);b.bake()
    # 2. Safety helmet on a shaped wooden rest with visor, straps and vent slots.
    b=_Mini('hire-helmet','星雾 · 冰场租用头盔','rink-equipment','rime','hire counter',
            (741.17,118.41,1.843),-.13,.383,'冰面头盔和木质帽托；内衬、扣带、透明挡风片与分色通风槽。')
    b.lathe('wooden rest',V(0,0),[(.102,0),(.103,.018),(.038,.029),(.024,.16),(.089,.193)],'lightwood')
    b.turn('shell',[(V(0,y,z),a,d) for y,z,a,d in ((.006,.131,.139,.144),(-.012,.157,.151,.166),(-.021,.21,.153,.17),
        (-.007,.254,.132,.15),(.001,.277,.102,.119),(.011,.293,.061,.077),(.016,.3,.015,.014))],'navy',24)
    b.turn('band',[(V(0,-.001,.139),.145,.16),(V(0,-.014,.157),.153,.171)],'coral',24)
    for i in range(17):
        def at(j,z):return V(sin(j*pi/21)*.17,-cos(j*pi/21)*.184-.023,z)
        b.slab('visor',_glass(),[at(i-8,.097),at(i-7,.097),at(i-7,.192),at(i-8,.192)],.005)
        b.bar('visor trim',at(i-8,.097),at(i-7,.097),.0037,steel,7)
    for sign in (-1,1):
        b.bar('hinge',V(sign*.143,-.076,.174),V(sign*.161,-.076,.174),.017,'brass',9)
        b.rail('chin strap',[V(sign*.137,.007,.143),V(sign*.083,-.03,.033),V(0,-.05,.029)],.011,'ink',6)
        for i in range(4):
            q=V(sign*(.038+i*.018),-.046+.029*i,.293-.008*i)
            b.orb('vents',q,(.008,.026,.003),'ink',8,4)
    b.box('buckle',(0,-.052,.029),(.052,.02,.021),'gold');b.shot((.493,-.649,.468),(0,0,.144),44)
    b.bake()
    # 3. Elastic wrist tag with a split ring and a numbered locker key.
    b=_Mini('cloak-key','雪花寄存号牌与腕带','rink-equipment','rime','return counter',
            (774.16,118.23,1.843),-.305,.208,'蓝绿硅胶腕环、钥匙圈、黄铜钥匙与雪花印记的寄存牌。')
    b.band('wrist band',V(-.04,0,.016),.037,.044,0,T,'teal',.016,32)
    b.arc('split ring',V(.009,0,.005),.014,'gold',.0024,n=22)
    b.arc('grip',V(.026,0,.004),.011,steel,.004,n=18)
    b.box('shank',(.052,0,.003),(.041,.009,.006),steel)
    for k in range(3):b.box('teeth',(.068-k*.006,-.005,.003),(.004,.009+.002*k,.006),steel)
    b.disk('enamel badge',(.022,.024,.004),.021,.006,'gold',20)
    b.disk('inlay',(.022,.024,.007),.018,.003,'navy',20)
    for i in range(6):
        q=V(.022,.024,.009);u=_e(i*T/6);v=Z.cross(u)
        b.bar('snowflake',q,q+u*.015,.0008,'ivory',5)
        for s in (-1,1):b.bar('snowflake',q+u*.006,q+u*.011+v*.003*s,.00065,'cream',5)
    b.shot((.133,-.162,.241),(0,0,.009),56);b.bake()
    # 4. Compact resurfacing hand brush, ridged grip and bristle lines.
    b=_Mini('skate-brush','榉木冰屑刷','rink-equipment','rime','return counter',
            (774.84,118.41,1.843),.271,.291,'租赁台保养用的黄铜封箍、小孔木柄和交错纤维刷毛。')
    b.box('beech',(0,0,.056),(.199,.063,.022),'lightwood')
    b.arc('hanger',(.113,0,.054),.014,'brass',.004,n=15)
    for i in range(9):
        for j in range(3):
            p=V((i-4)*.021,.018*(j-1),0)
            b.bar('bristles',p,p+Z*.049,.009,'linen' if i%2 else 'cream',7,.006)
    for i in (-1,1):b.box('ferrule',(i*.081,0,.049),(.016,.071,.011),'brass')
    b.bake()

def _metalwork():
    # Permanent reclaimed oak workbench and its small demonstration plinth.
    c=bpy.data.collections['asset__cloud-foundry']
    b=_Kit(c,'Foundry | watchmaker school')
    p=V(596.72,211.21,.4)
    b.facet('rounded oak slab','lightwood',_rounded(p.x,p.y,7.86,1.93,.32,5,1.436),.136)
    b.facet('bench apron','wood',_rounded(p.x,p.y,7.72,1.85,.27,5,1.314),.186)
    for i in (-1,1):
        for j in (-1,1):
            pt=p+X*i*3.42+Y*j*.695
            b.disk('bench legs',pt+Z*.411,.123,.824,'jade',8,.108)
            b.disk('bench feet',pt+Z*.089,.179,.171,'gold',8)
    for k in range(5):
        q=p+X*(k-2)*1.404+Z*.657
        b.box('drawer panels',q-Y*.93,(1.292,.083,.29),'wood')
        b.bar('pulls',q-X*.201-Y*1.021,q+X*.201-Y*1.021,.041,'brass',7)
        for j in (-1,1):b.bar('fastening',q+X*j*.146-Y*.941,q+X*j*.146-Y*1.018,.035,'brass',6)
        q1=p+X*(k-2)*1.42+Y*1.63
        b.tier('stools',q1,[(.342,.24,0,.098,'deep_jade'),(.089,.089,.074,.59,'copper'),
                           (.32,.33,.577,.659,'lightwood')],14)
        b.arc('foot rests',q1+Z*.237,.195,'copper',.021,n=13)
        for j in range(3):b.bar('brackets',q1+Z*.19,q1+_e(j*T/3)*.199+Z*.237,.021,'brass',6)
    for i in range(3):
        q=p+X*(i-1)*3.11+Y*.773+Z*1.036
        arm=q-Y*.19+Z*.944
        light=arm-Y*.697+Z*.292
        b.disk('task lamp',q+Z*.029,.122,.062,'deep_jade',12)
        b.rail('task lamp arm',[q,arm,light],.035,'copper')
        b.orb('pivots',arm,.061,'brass')
        b.disk('task lamp hood',light-Z*.083,.213,.188,'jade',12,.069)
        b.disk('task lamp light',light-Z*.181,.169,.024,'light',12)
    b.bake()
    steel=_silver()
    # 1. Open desk-sized brass caliper: 100 hairline indices, extra vernier
    #    and two jaws. This is a model of a museum tool, not a measuring device.
    b=_Mini('brass-vernier','铜游标尺','workshop','foundry','demonstration workbench',
          (595.66,210.76,1.437),.174,.277,'长约二十四厘米的展示量具，游标、主刻度、副刻度、双层量爪及锁定滚花。')
    b.box('rule',(0,0,.005),(.233,.018,.006),steel)
    for i in range(101):
        h=.0081 if i%10==0 else (.0059 if i%5==0 else .0035)
        b.box('engraved marks',(-.106+i*.0021,.00835-h*.5,.0081),(.00039,h,.00042),'ink')
    for dx,j in ((-.107,1),(-.0177,-1)):
        pts=[V(dx,-.005,.009),V(dx+.012*j,-.004,.009),V(dx+.012*j,-.043,.009),
             V(dx+.009*j,-.061,.009),V(dx,-.038,.009)]
        b.facet('inside jaws','brass',pts,.009)
        b.facet('outside jaws',steel,[V(dx,.007,.009),V(dx,.031,.009),V(dx+.009*j,.033,.009),
                  V(dx+.012*j,.007,.009)],.009)
    b.box('vernier',(-.0076,-.004,.009),(.044,.018,.009),'gold')
    for i in range(11):b.box('fine graduations',(-.023+i*.003,-.009,.014),(.00056,.0052 if i%5 else .008,.001),'ink')
    b.disk('thumbscrew',(.009,-.002,.016),.0049,.013,'copper',12)
    b.bar('rollette',V(-.023,-.016,.006),V(-.009,-.016,.006),.006,'brass',13)
    for i in range(5):b.bar('knurl',V(-.022+i*.0028,-.016,.006),V(-.021+i*.0028,-.016,.006),.0061,'copper',13)
    b.shot((.124,-.198,.362),(0,-.008,.006),50);b.bake()
    # 2. Scooped oil can, brass kinked spout and a hinged pinky lever.
    b=_Mini('oilcan','滴油壶','workshop','foundry','demonstration workbench',
          (593.83,211.02,1.437),.185,.371,'铜壶嘴、卷边搪瓷罐、弧形提手与压杆分件。')
    p=V(0,0)
    b.lathe('rolled shell',p,[(.059,0),(.066,.006),(.071,.062),(.067,.102),(.052,.124),(.027,.133)],'terra')
    for z,r in ((.006,.066),(.103,.067),(.129,.034)):b.arc('rim',p+Z*z,r,'brass',.004,n=21)
    b.disk('cap',p+Z*.141,.028,.02,'jade',14)
    q=V(-.022,0,.143)
    b.bar('spout',q,V(-.186,0,.228),.009,'copper',9,.0041)
    b.bar('tip',V(-.186,0,.228),V(-.211,0,.228),.0042,'brass',9)
    b.arc('handle',V(.065,0,.079),.053,'brass',.008,-1.41,1.81,16,X,Z)
    b.rail('trigger',[V(.011,0,.151),V(.034,0,.183),V(.102,0,.177)],.006,'jade',7)
    b.box('pad',(.091,0,.179),(.038,.026,.009),'wood')
    b.shot((.208,-.592,.312),(-.049,0,.109),52);b.bake()
    # 3. A folded engineering sheet: inked wheel, spoke sections and two
    #    miniature draughting pencils resting in parallel on the margin.
    b=_Mini('drafting-sheet','工房蓝图与绘图铅笔','workshop','foundry','demonstration workbench',
          (596.41,210.91,1.437),-.114,.462,'A3 蓝图上绘制的轮辐投影、尺寸界线、图签、折缝与两支削尖铅笔。')
    b.box('paper',(0,0,.0013),(.42,.297,.0026),'navy')
    q=V(-.065,.013,.003)
    for r in (.014,.03,.088,.097,.102):b.arc('projection',q,r,'mint',.00079,n=31)
    for i in range(10):
        a=T*i/10;u=_e(a)
        for s in (-1,1):b.bar('web details',q+_e(a+.105*s)*.03,q+_e(a+.055*s)*.088,.00074,'cream',5)
        b.disk('bolt diagram',q+u*.093,.00198,.00082,'white',7)
    for v in (-1,1):
        b.box('leader',q+V(.051,v*.104,0),(.171,.00088,.001),'cream')
        b.box('border',(v*.201,0,.003),(.001,.277,.0009),'mint')
        b.box('border',(0,v*.139,.003),(.401,.00094,.0009),'mint')
    p=q+X*.124
    b.bar('measurement',p-Y*.108,p+Y*.108,.00062,'cream',5)
    for s in (-1,1):b.facet('dimension point','cream',[p+Y*s*.104,p+Y*s*.092-X*.003,p+Y*s*.092+X*.003],.0008)
    for i in range(6):b.box('notation',(.139,-.124+.01*i,.003),(.088+.002*(i%3),.0014,.00086),'mint')
    for j in range(2):
        p=V(.111+.024*j,-.042,.008)
        b.bar('lacquer pencil',p,p+Y*.143,.005,'gold' if j else 'coral',6)
        b.bar('wood point',p+Y*.143,p+Y*.159,.005,'lightwood',6,.0017)
        b.bar('graphite',p+Y*.159,p+Y*.164,.0018,'darkwood',5,.0002)
        b.bar('pencil ferrule',p-Y*.01,p,.0051,steel,7)
        b.bar('rubber',p-Y*.017,p-Y*.01,.005,'peach',7)
    b.shot((.146,-.447,.575),(0,0,.002),48);b.bake()
    # 4. Mechanical dial on an elbow stand. 60 separate embossed divisions.
    b=_Mini('bench-dial','袖珍铜盘压力表','workshop','foundry','demonstration workbench',
          (594.61,211.27,1.437),.15,.33,'指针仪表模型，铆钉、两圈压边、细分刻度、红色提示区、弯管和底座。')
    p=V(0,0,.19)
    b.disk('pedestal',(0,0,.016),.086,.032,'darkwood',16,.074)
    b.disk('shoe',(0,0,.039),.036,.024,'brass',10)
    b.bar('stem',V(0,0,.049),p,.017,'copper',10)
    b.bar('housing',p+Y*.036,p-Y*.031,.101,'deep_jade',28)
    b.bar('face',p-Y*.03,p-Y*.038,.096,'cream',28)
    b.arc('bezel',p-Y*.041,.096,'brass',.007,n=32,u=X,v=Z)
    p-=Y*.04
    b.arc('red zone',p,.078,'terra',.004,-.37,.435,13,X,Z)
    for j in range(61):
        a=3.67-j*.069
        u=X*cos(a)+Z*sin(a)
        b.bar('scale',p+u*.077,p+u*(.06 if j%5==0 else .069),.00096,'ink',5)
    b.slab('pointer','coral',[p-Y*.003+X*.047+Z*.054,p-Y*.003-X*.009-Z*.016,p-Y*.003-X*.019-Z*.012],.002)
    b.bar('boss',p,p-Y*.011,.0083,'gold',10)
    for s in (-1,1):b.bar('bolts',p+X*s*.037-Z*.033,p+X*s*.037-Z*.033-Y*.002,.004,'copper',9)
    b.shot((.203,-.621,.264),(0,0,.149),54);b.bake()
    # 5. A polished, hollow jewelers' vise and its handwheel.
    b=_Mini('bench-vice','蓝釉小台钳','workshop','foundry','demonstration workbench',
          (598.46,211.02,1.437),-.27,.34,'缩尺钳体，包括安装脚、两块夹板、可见螺纹与滑动横杆。')
    b.disk('base',(0,0,.011),.079,.022,'jade',18)
    for i in range(4):
        q=V(0,0,.025)+_e(pi/4+i*pi/2)*.063
        b.disk('bolts',q,.0081,.009,steel,6)
    b.box('fixed body',(-.028,0,.069),(.116,.087,.099),'teal')
    b.box('moveable jaw',(.074,0,.089),(.045,.084,.119),'navy')
    b.box('fixed jaw',(-.048,0,.129),(.046,.084,.044),'teal')
    for x in (-.025,.051):
        b.box('checkered grip',(x,0,.139),(.009,.099,.032),steel)
        for j in range(9):b.box('jaw teeth',(x+.004*(1 if x<0 else -1),-.038+j*.009,.138),(.0036,.0033,.027),'slate')
    b.bar('tail screw',V(-.089,0,.066),V(.139,0,.066),.011,steel,12)
    for i in range(9):
        q=V(.03+i*.003,0,.066);b.bar('thread',q,q+X*.0014,.0123,'brass',9)
    b.bar('sleeve',V(.118,0,.066),V(.147,0,.066),.022,'brass',10)
    q=V(.133,0,.066);u=V(0,.064,.041)
    b.bar('handle',q-u,q+u,.0057,steel,8)
    for s in (-1,1):b.orb('end balls',q+u*s,.0125,'gold')
    b.bake()
    # 6. The same workshop's cutaway brass escapement, displayed on velvet.
    b=_Mini('escapement','黄铜齿轮展盘','workshop','foundry','demonstration workbench',
          (597.49,210.93,1.437),.091,.385,'带木框、内衬、轮毂、轴肩和五辐轮的齿轮陈列盘。')
    b.facet('tray','wood',_rounded(0,0,.334,.22,.024,4,.016),.016)
    b.facet('felt','navy',_rounded(0,0,.318,.204,.021,4,.019),.005)
    for k,(x,y,r,n) in enumerate(((-.061,-.004,.076,27),(.066,-.004,.051,18),(.119,.053,.023,9))):
        p=V(x,y,.037);m=('gold','copper','brass')[k]
        b.band('rim',p,r*.78,r*.945,0,T,m,.016,n+7)
        b.disk('hub',p-Z*.008,r*.266,.017,m,15)
        b.disk('bearing cap',p+Z*.003,r*.121,.026,steel,9)
        for i in range(6):
            u=_e(T*i/6);v=Z.cross(u)
            b.box('spokes',p+u*r*.487-Z*.007,(r*.634,.137*r,.0132),m,u,v)
        for i in range(n):
            u=_e(T*(i+.49*k)/n);v=Z.cross(u)
            b.box('teeth',p+u*r*.989-Z*.008,(.0095,.0071,.016),m,u,v)
    b.shot((.17,-.334,.524),(0,0,.017),51);b.bake()

def _silktools():
    # 1. A functional-looking hand reel, shown with winding knobs and two
    #    independent legs. It resembles the large roof's fan ribs at 1:100.
    b=_Mini('silk-reel','风筝轮 · 螺钿蓝线','paper-craft','swallow','west atelier table',
            (638.14,75.61,1.486),-.146,.297,'手摇线轮、桃木摇柄、卷线、三脚撑与黄铜导线环。')
    b.facet('base','wood',_rounded(0,0,.213,.132,.019,4,.017),.017)
    p=V(0,0,.128)
    for s in (-1,1):
        for k in (-1,1):
            b.bar('legs',V(.073*k,.049*s,.013),p+Y*.049*s,.006,'brass',7)
        q=p+Y*.034*s
        b.arc('reel flanges',q,.092,'brass',.0063,n=24,u=X,v=Z)
        for j in range(8):
            u=X*cos(j*T/8)+Z*sin(j*T/8)
            b.bar('spokes',q+u*.01,q+u*.092,.0041,'teal',7)
        b.bar('axle',q-Y*s*.035,q+Y*s*.047,.011,'gold',10)
    b.bar('thread',p-Y*.031,p+Y*.031,.064,'navy',21)
    for j in range(12):
        y=-.03+j*.0051
        b.bar('thread ridges',p+Y*y,p+Y*(y+.0017),.0654,'glass' if j%3 else 'cream',20)
    b.bar('crank arm',p-Y*.074,p-Y*.074+X*.067,.0061,'brass')
    b.bar('crank handle',p-Y*.074+X*.066,p-Y*.107+X*.066,.0088,'lightwood',9)
    b.shot((.196,-.481,.31),(0,0,.106),49);b.bake()
    # 2. Four hand-tipped brushes in a faceted celadon cup and an inkstone.
    b=_Mini('silk-brushes','青瓷笔筒与描金画笔','paper-craft','swallow','west atelier table',
            (637.56,75.13,1.486),.296,.307,'四种笔锋、铜箍、带云纹的陶瓷笔筒与凹面颜料碟。')
    p=V(-.029,0);b.lathe('celadon',p,[(.036,0),(.041,.004),(.043,.079),(.046,.106),(.041,.111),(.037,.099),(.034,.015)],'teal',18)
    for z,r in ((.009,.042),(.082,.044),(.107,.046)):b.arc('gold thread',p+Z*z,r,'gold',.0019,n=19)
    for i in range(4):
        a=i*1.68;q=p+_e(a)*.014+Z*.017;h=V(cos(a)*.066,sin(a)*.068,.185+.032*(i%3))
        d=(h-q).normalized();u=d.cross(Y).normalized();v=d.cross(u)
        b.bar('brush handle',q,h,.0047,'lightwood' if i%2 else 'wood',8,.0059)
        b.bar('ferrule',h,h+d*.021,.0061,'gold',8)
        b.turn('pigments',[(h+d*k,r,r) for k,r in ((.018,.0048),(.023,.0071),(.032,.006),(.046,.0005))],
               ('terra','navy','gold','jade')[i],9,u,v,d)
    q=V(.088,-.018)
    b.lathe('inkstone',q,[(.037,0),(.047,.011),(.049,.018),(.042,.019),(.03,.008)],'slate',16)
    b.disk('sumi',q+Z*.011,.031,.005,'ink',15);b.bake()
    # 3. Porcelain flower palette with a dozen geometrically inlaid colours.
    b=_Mini('dye-palette','十二色莲瓣调色盘','paper-craft','swallow','central atelier table',
            (644.91,74.23,1.486),-.049,.329,'十二只釉色颜料池和一只中心调色碟。')
    b.disk('slab',(0,0,.008),.116,.016,'ivory',36)
    paints=('terra','peach','gold','cream','mint','teal','jade','deep_jade','navy','lavender','flower','coral')
    for i,m in enumerate(paints):
        p=_e(i*T/12)*.113
        b.lathe('wells',p,[(.024,0),(.033,.014),(.032,.026),(.027,.026),(.022,.016)],'white',13)
        b.disk('dyes',p+Z*.019,.024,.006,m,13)
    b.lathe('mixing bowl',V(0,0,.016),[(.046,0),(.065,.015),(.061,.021),(.049,.005)],'cream',24)
    b.shot((.217,-.254,.351),(0,0,.012),46);b.bake()
    # 4. An actual tea-bamboo miniature, with two thread-tied tail bows.
    b=_Mini('swallow-kite','燕子小风筝 · 完工作品','paper-craft','swallow','central atelier table',
            (644.14,74.73,1.486),-.071,.737,'六片丝绢覆面、金线尾穗、竹骨与眼纹，插放在桌面展示架上。')
    b.lathe('oak stand',V(0,0),[(.137,0),(.141,.016),(.112,.032)],'wood')
    b.bar('thin mounting staff',V(0,.031,.032),V(0,.12,.574),.008,'brass',7)
    b.bar('cradle',V(0,.121,.551),V(0,-.01,.551),.011,'gold',7)
    _wing(b,V(0,0,.545),X,Z,.241,'coral','mint')
    b.shot((.43,-1.27,.842),(0,0,.346),39);b.bake()
    # 5. A collapsible bamboo rule opened to a deliberately uneven angle.
    b=_Mini('folding-rule','三节折叠竹尺','paper-craft','swallow','west atelier table',
            (638.76,75.21,1.486),.16,.562,'短竹片、三铆钉和逐段线刻。')
    p=V(-.216,-.058,0)
    for i,a in enumerate((.03,1.283,-.36)):
        u,v=_e(a),_f(a)
        h=.005+.008*i
        b.box('bamboo strip',p+u*.11+Z*h,(.244,.034,.009),'lightwood',u,v)
        b.disk('brass hinge',p+Z*(h+.005),.009,.011,'brass',10)
        for j in range(22):
            tick=.005 if j%5 else .012
            b.box('ruler ticks',p+u*(j*.01+.005)+v*(.016-tick*.5)+Z*(h+.0048),(.0009,tick,.00075),'navy',u,v)
        p+=u*.22
    b.shot((.168,-.453,.523),(.03,.021,.01),41);b.bake()
    # 6. A hand-assembled balsa-wing glider, small brass display pin, fabric
    #    control surfaces and laminated spar details.
    b=_Mini('balsa-sail','青羽滑翔机桌面纪念模型','souvenir','swallow','east atelier table',
            (650.28,79.77,1.486),.241,.67,'双翼肋条和蒙布、水平尾翼、立尾、铜质陈列杆与木托。')
    b.facet('show stand','darkwood',_rounded(0,0,.214,.147,.047,6,.023),.023)
    b.bar('brass post',V(0,0,.02),V(0,0,.184),.009,'brass',10,.006)
    p=V(0,0,.183)
    b.turn('fuselage',[(p+Y*t,a,h) for t,a,h in ((-.232,.004,.005),(-.198,.019,.018),(-.121,.029,.031),(-.028,.027,.028),
           (.047,.017,.019),(.207,.006,.009),(.25,.004,.007))],'lightwood',13,X,-Z,Y)
    b.orb('cockpit',p-Y*.089+Z*.021,(.025,.058,.026),'glass',13,6)
    for s in (-1,1):
        b.slab('wing skins','cream',[p+V(0,-.104,.007),p+V(s*.307,-.012,.039),p+V(s*.289,.026,.035),p+V(0,.009,.007)],.006)
        for k in range(10):
            a=(k+.4)/10
            q=p+V(s*.299*a,-.104+.093*a,.013+.031*a)
            b.bar('wing ribs',q,q+Y*(.104-.064*a),.0019,'gold',6)
        b.slab('tailplane','teal',[p+Y*.17,p+V(s*.101,.215,0),p+V(s*.102,.241,0),p+Y*.239],.005)
        b.rail('wingtip trim',[p+V(0,-.107,.007),p+V(s*.308,-.012,.04),p+V(s*.29,.027,.033)],.004,'terra',6)
    b.slab('fin','coral',[p+Y*.174,p+Y*.234,p+Y*.24+Z*.083,p+Y*.216+Z*.083],.006)
    b.shot((.619,-.719,.548),(0,0,.143),47);b.bake()

def _ticket_tools():
    # The counter curves north; each device sits tangentially at its own azimuth.
    def station(x):
        return (716+x,68+sqrt(6.982**2-x**2),1.561)
    # 1. Small ticket-roll printer with individual feed rolls and a curved
    #    perforated paper strip, barcode marks and a simple printed motif.
    b=_Mini('ticket-press','回澜驿 · 卷票打印机','ticketing','tidepost','arc ticket desk',
            station(0),pi,.416,'纸卷轴、斜面机壳、按钮、弧形出纸口与实物票券上的排列孔和墨迹。')
    p=V(0,0)
    b.facet('machine plinth','jade',_rounded(0,0,.266,.288,.021,4,.02),.02)
    b.box('housing',(0,.027,.089),(.244,.185,.152),'teal')
    b.box('paper well',(0,-.092,.051),(.243,.068,.062),'navy')
    b.box('receipt slot',(0,-.065,.104),(.186,.041,.036),'ink')
    q=V(0,.056,.171)
    b.bar('paper roll',q-X*.089,q+X*.089,.062,'cream',24)
    for s in (-1,1):
        b.bar('spool cup',q+X*s*.091,q+X*s*.124,.066,'jade',18)
        b.bar('hub',q+X*s*.123,q+X*s*.131,.027,'gold',12)
        for k in range(3):b.disk('backlit keys',(s*.103,-.117+.019*k,.086),.007,.008,'light' if k==0 else 'coral',8)
    def at(t):return V(0,-.063-t*.189,.129+.012*sin(5*t)-.076*t*t)
    for i in range(20):
        q=at(i/20);r=at((i+1)/20)
        b.facet('ticket stock','ivory',[q-X*.076,r-X*.076,r+X*.076,q+X*.076],.002)
        for s in (-1,1):b.disk('perforations',q+X*.069*s+Z*.0005,.0018,.0017,'slate',7)
        if 1<i<6:
            b.bar('ink ruling',q-X*.058+Z*.0012,q+X*(.024+.005*(i%3))+Z*.0012,.0016,'navy',5)
    for i in range(22):
        d=X*(i-10)*.005
        b.bar('ticket bars',at(.628)+d+Z*.002,at(.871)+d+Z*.0015,(.0007,.0011,.0018)[i%3],'jade',5)
    b.shot((.364,-.726,.414),(0,-.042,.103),48);b.bake()
    # 2. Date stamp, leather case and vermilion pad.
    b=_Mini('date-stamp','朱砂纪念印与印泥','ticketing','tidepost','arc ticket desk',
            station(.621),pi+.041,.272,'桃木葫芦柄、铜制印面座、翻盖和朱红色印泥盒。')
    p=V(-.057,0)
    b.lathe('pad',p,[(.053,0),(.055,.011),(.057,.019),(.049,.019),(.049,.013)],'navy',19)
    b.disk('vermilion',p+Z*.016,.048,.005,'terra',20)
    b.bar('hinged lid',p+V(0,.048,.061),p+V(0,.058,.061),.057,'teal',20)
    b.arc('lid ornament',p+V(0,.046,.061),.034,'brass',.0027,n=19,u=X,v=Z)
    p=V(.064,-.03)
    b.facet('seal face','brass',_rounded(p.x,p.y,.071,.063,.008,3,.019),.019)
    b.lathe('cherrywood handle',p,[(.029,.018),(.031,.026),(.016,.044),(.012,.061),(.021,.073),(.029,.089),(.022,.112),(.012,.116)],'wood',18)
    b.disk('gilt sleeve',p+Z*.038,.021,.008,'gold',13)
    b.shot((.154,-.39,.201),(0,0,.057),51);b.bake()
    # 3. Compact handheld radio, knurled tuning knob, molded keys and grille.
    b=_Mini('desk-radio','值班手台','guest-service','tidepost','arc ticket desk',
            station(-.764),pi-.16,.295,'对讲手台模型，带座充、天线、通话键、旋钮和声孔。')
    b.facet('charging stand','rubber',_rounded(0,0,.118,.097,.013,3,.041),.041)
    b.box('speaker body',(0,.006,.104),(.084,.046,.153),'navy')
    for x in (-.033,.033):
        b.box('rubber keel',(x,.006,.109),(.011,.051,.163),'rubber')
    b.box('lcd',(0,-.018,.146),(.051,.006,.024),'glass')
    for j in range(5):b.box('speaker slits',(0,-.018,.101+.006*j),(.047,.007,.0029),'ink')
    for j in range(3):
        for k in range(3):
            b.box('keys',(.018*(j-1),-.019,.062+.014*k),(.013,.006,.009),'coral' if k==2 and j>1 else 'mint')
    b.box('call button',(-.043,.003,.117),(.011,.026,.048),'terra')
    b.disk('dial',(.02,.011,.187),.012,.024,'rubber',11)
    b.disk('antenna',(-.022,.01,.242),.0059,.132,'ink',10,.0033)
    b.disk('light',(.034,-.042,.024),.0032,.013,'light',8)
    b.shot((.246,-.548,.352),(0,0,.144),49);b.bake()
    # 4. An enamel set commemorates the cable circuit: three tasteful pins
    #    mounted to the same paper backing; no external logo or typeface.
    b=_Mini('cabin-pins','云织索道 · 三色珐琅胸针','souvenir','tidepost','arc ticket desk',
            station(-1.32),pi-.126,.186,'卡纸上的三只铜边珐琅缆车和分栏线路纹样。')
    b.facet('paperboard','linen',_rounded(0,0,.156,.096,.008,4,.002),.002)
    for i,x in enumerate((-.048,0,.048)):
        q=V(x,-.004,.004)
        b.facet('pin edge','gold',_rounded(x,q.y,.042,.04,.011,3,.006),.004)
        b.facet('enamel',('terra','jade','navy')[i],_rounded(x,q.y,.039,.037,.01,3,.007),.0022)
        for s in (-1,1):b.box('glazing',(x+.0086*s,.001,.0079),(.014,.017,.002),'glass')
        b.rail('hanger',[V(x,.014,.006),V(x-.005,.019,.006),V(x-.005,.028,.006)],.0016,'gold',6)
        b.bar('cable',V(x-.018,.029,.006),V(x+.019,.029,.006),.0016,'brass',6)
        for j in range(4):b.box('route legend',(x+(j-1.5)*.007,-.033,.003),(.004,.002,.001),'deep_jade')
    b.shot((.094,-.157,.215),(0,0,.005),44);b.bake()
    # 5. Lost luggage on the staffed side, with tiny wheels, pull-out bars,
    #    stitched straps, a tag and brass buckles. Preserves the entry corridor.
    b=_Mini('lost-case','失物陈列 · 带签旅行箱','guest-service','tidepost','return shelf floor',
            (720.37,76.57,.371),pi-.37,1.072,'寄存区的复古旅行箱；四枚轮、两道合页、伸缩拉杆、行李标签、铜扣与软提手。')
    p=V(0,0)
    for i in (-1,1):
        for j in (-1,1):
            pt=V(i*.169,j*.081,.0274)
            b.bar('castors',pt-X*.019,pt+X*.019,.0274,'rubber',12)
            b.disk('stems',pt+Z*.034,.014,.051,'gold',8)
    b.facet('leather','wood',_rounded(0,0,.447,.255,.04,5,.648),.57)
    b.facet('lid','terra',_rounded(0,0,.459,.266,.04,5,.656),.037)
    for s in (-1,1):
        for j in (-1,1):
            b.box('leather bands',(s*.137,.128*j,.369),(.041,.012,.571),'darkwood')
        b.box('leather bands',(s*.137,0,.656),(.042,.263,.019),'darkwood')
        b.box('buckles',(s*.137,-.143,.477),(.059,.024,.062),'gold')
        b.box('loops',(s*.137,-.162,.477),(.033,.018,.035),'wood')
        b.bar('telescoping bars',V(s*.096,.111,.618),V(s*.096,.111,.971),.011,_silver(),9)
        b.bar('casings',V(s*.096,.111,.651),V(s*.096,.111,.811),.016,'ink',9)
        b.bar('luggage studs',V(s*.192,-.117,.124),V(s*.192,-.136,.124),.014,'brass',7)
    b.bar('handle',V(-.11,.111,.963),V(.11,.111,.963),.021,'navy',10)
    b.rail('handle',[V(-.071,-.061,.656),V(-.064,-.061,.716),V(.064,-.061,.716),V(.071,-.061,.656)],.014,'darkwood')
    b.rail('ticket string',[V(-.061,-.061,.699),V(-.044,-.144,.637),V(-.078,-.16,.539)],.004,'gold')
    b.box('paper tag',(-.077,-.159,.51),(.061,.006,.099),'cream')
    for j in range(4):b.box('pencil marks',(-.078,-.163,.491+.009*j),(.046-j*.006,.002,.003),'ink')
    b.shot((.764,-1.51,.94),(0,0,.484),35);b.bake()
    # 6. Cloakroom umbrella and a ribbed ceramic drip stand.
    b=_Mini('parasol','归还架 · 折伞与伞筒','guest-service','tidepost','return shelf floor',
            (721.42,76.29,.371),pi-.2,.976,'伞筒底座、束拢的伞布折缝、束带、伞骨和弯柄。')
    b.lathe('drip tube',V(0,0),[(.119,0),(.126,.013),(.113,.04),(.109,.368),(.12,.392),(.094,.394),(.092,.031)],'teal')
    for z,r in ((.061,.112),(.327,.11),(.387,.12)):b.arc('brass hoops',V(0,0,z),r,'gold',.008,n=21)
    b.disk('oak shaft',(0,0,.464),.011,.883,'lightwood',9)
    for i in range(12):
        a,b1=T*i/12,T*(i+1)/12
        pts=[_e(a)*.052+Z*.321,_e(b1)*.052+Z*.321,_e(b1)*(.074 if i%2 else .094)+Z*.746,_e(a)*(.094 if i%2 else .074)+Z*.732]
        b.slab('pleated fabric','coral' if i%2 else 'terra',pts,.006)
        b.bar('fold seams',pts[0],pts[-1],.0028,'gold',6)
    b.disk('umbrella strap',(0,0,.607),.085,.039,'brass',12)
    b.arc('curved handle',V(.064,0,.889),.066,'lightwood',.016,-.21,pi,15,X,Z)
    b.shot((.681,-1.58,.869),(0,0,.477),34);b.bake()

def _tea_things():
    # All porcelain returns inwards at the rim; cups are hollow, not cylinders.
    glaze=mat('cloud_celadon','#9DBBAA',roughness=.23)
    porcelain=mat('cloud_porcelain','#F0E9D2',roughness=.268)
    b=_Mini('gaiwan','玉荷盖碗','tea-ware','teahouse','dry tea counter',
            (663.49,302.19,2.183),.14,.187,'茶托、空心盖碗、钮盖、描金与墨绿莲瓣。')
    p=V(0,0)
    b.lathe('saucer',p,[(.031,0),(.033,.004),(.063,.009),(.074,.016),(.071,.019),(.048,.012),(.024,.009)],glaze,28)
    b.lathe('porcelain',p,[(.023,.009),(.024,.018),(.034,.024),(.047,.057),(.059,.074),(.062,.077),(.057,.077),(.051,.071),(.041,.053),(.022,.02)],porcelain,28)
    b.lathe('inverted lid',p,[(.051,.072),(.052,.079),(.031,.094),(.011,.097),(.008,.108),(.016,.114),(.013,.118),(.009,.114)],glaze,25)
    for z,r in ((.014,.073),(.077,.061),(.081,.048),(.114,.015)):
        b.arc('leaf gilding',p+Z*z,r,'gold',.0016,n=27)
    for j in range(12):
        u,v=_e(j*T/12),_f(j*T/12)
        b.slab('lotus applique','jade',[u*.032+Z*.021,u*.045-v*.006+Z*.045,u*.053+Z*.064,u*.045+v*.006+Z*.045],.001)
    b.shot((.151,-.228,.193),(0,0,.056),45);b.bake()
    # A tiny spouted pot, thrown in six piers, entirely separate from the tray.
    b=_Mini('clay-pot','老朱泥侧把壶','tea-ware','teahouse','dry tea counter',
            (664.04,302.28,2.183),.23,.263,'卷曲壶把、渐细弧嘴、半球壶身、独立壶盖与小透气孔。')
    p=V(0,0)
    b.lathe('unglazed clay',p,[(.038,0),(.04,.006),(.051,.013),(.064,.036),(.065,.049),(.057,.073),(.037,.09),(.039,.095),(.033,.095),(.031,.085)],'terra',26)
    b.lathe('lid',p,[(.041,.095),(.04,.099),(.027,.107),(.009,.111),(.006,.115),(.011,.122),(.009,.127),(.002,.129)],'coral',23)
    b.disk('vent',(.018,0,.11),.0017,.0019,'ink',8)
    sp=[V(-.047,0,.033),V(-.069,0,.047),V(-.087,0,.062),V(-.094,0,.081),V(-.106,0,.089),V(-.118,0,.094)]
    for j,(q,r) in enumerate(zip(sp,sp[1:])):
        b.bar('pouring lip',q,r,.022-j*.003,'terra',12,.019-j*.003)
        b.orb('pouring lip',q,.022-j*.003,'terra',10,5)
    end=sp[-1];u=(sp[-1]-sp[-2]).normalized();b.bar('spout hollow',end,end+u*.001,.005,'darkwood',9)
    b.arc('ear handle',V(.062,0,.058),.041,'terra',.0087,-1.71,1.86,19,X,Z)
    b.arc('braid',V(0,0,.095),.039,'brass',.0015,n=21)
    b.shot((-.247,-.371,.214),(0,0,.063),49);b.bake()
    b=_Mini('tea-box','龙井茶样 · 开盒','tea-ware','teahouse','dry tea counter',
            (664.54,302.19,2.183),-.18,.263,'竹皮茶罐、虚掩铜盖、铜环和逐片成形的茶样。')
    p=V(-.047,0)
    b.lathe('caddy',p,[(.051,0),(.056,.005),(.056,.099),(.05,.108),(.044,.103),(.044,.07)],'lightwood',25)
    for z in (.011,.097):b.arc('gilt bands',p+Z*z,.056,'gold',.003,n=24)
    b.disk('loose tea',p+Z*.086,.044,.011,'grass_dark',19)
    rng=random.Random(3532)
    for i in range(49):
        u=_e(i*1.362);q=p+u*rng.uniform(.002,.033)+Z*(.091+rng.random()*.004);v=_e(rng.random()*T);w=Z.cross(v)
        b.slab('leaves',('jade','grass_dark','leaf_light')[i%3],
               [q-v*.008,q-w*.0027+Z*.002,q+v*.009,q+w*.0027+Z*.002],.0008)
    b.lathe('lid',V(.076,0),[(.057,0),(.059,.016),(.049,.021),(.015,.027)],'jade',23)
    b.arc('gold ring',V(.076,0,.021),.041,'gold',.0017,n=21)
    b.shot((.186,-.293,.283),(0,0,.046),47);b.bake()
    b=_Mini('tea-basket','沥水竹盘与茶匙','tea-ware','teahouse','dry tea counter',
            (665.33,302.31,2.183),-.071,.438,'排水条缝、集水盘、榉木量匙与两只青瓷闻香杯。')
    b.facet('collection tray','darkwood',_rounded(0,0,.413,.227,.029,4,.018),.018)
    for j in range(12):
        b.box('slatted drainage',(0,(j-5.5)*.017,.026),(.389,.013,.017),'lightwood')
    for s in (-1,1):
        p=V(.089*s,.014,.0345)
        b.lathe('aroma cups',p,[(.019,0),(.023,.004),(.031,.041),(.034,.058),(.029,.059),(.024,.042),(.018,.012)],glaze,17)
        b.arc('gilt edge',p+Z*.058,.033,'gold',.0016,n=18)
    b.bar('spoon',V(-.076,-.065,.04),V(.08,-.065,.04),.0048,'wood',9,.007)
    b.orb('scoop',V(-.079,-.065,.041),(.029,.017,.006),'wood')
    b.shot((.306,-.502,.412),(0,0,.048),44);b.bake()

def _tableoptics():
    c=bpy.data.collections['asset__cloud-spectrum']
    b=_Kit(c,'Spectrum | exploration desk')
    # Two separate elliptical stands set between the large interactive pieces.
    for i in (-1,1):
        p=V(664+i*3.003,210.72,.4)
        b.tier('demo plinth',p,[(.649,.617,0,.133,'jade'),(.327,.204,.133,.834,'copper'),
                 (.263,.829,.833,.941,'teal'),(1.609,1.609,.94,1.047,'navy')],28)
        b.arc('rims',p+Z*1.05,1.56,'gold',.025,n=27)
        for j in range(8):
            u=_e(j*T/8)
            b.bar('sunburst',p+u*.738+Z*.873,p+u*1.286+Z*.95,.038,'gold',6)
    b.bake()
    b=_Mini('desk-cradle','五球碰摆','science','spectrum','bronze optics stand',
            (660.59,210.32,1.448),.21,.345,'胡桃木台、绷线、五只铜球、镜面框和四组固定件。')
    b.facet('wood base','wood',_rounded(0,0,.309,.157,.02,5,.022),.022)
    b.facet('felt','jade',_rounded(0,0,.286,.141,.019,5,.024),.003)
    for j in (-1,1):
        y=.054*j
        b.rail('mirror support',[V(-.119,y,.024),V(-.119,y,.193),V(-.107,y,.205),V(.107,y,.205),
                  V(.119,y,.193),V(.119,y,.024)],.005,_silver(),8)
        for s in (-1,1):b.disk('feet',(s*.119,y,.029),.013,.014,'gold',9)
    for j in range(5):
        p=V((j-2)*.041,0,.066)
        b.orb('pendulum balls',p,.0202,'gold',14,7)
        for s in (-1,1):
            b.bar('filament',p+Z*.019,p+V(0,s*.054,.14),.00096,'cream',6)
            b.bar('fixings',p+V(-.007,s*.054,.139),p+V(.007,s*.054,.139),.0061,'copper',8)
    b.shot((.317,-.529,.311),(0,0,.096),52);b.bake()
    # A three-ring armillary demonstration, visible in the spectrum hall.
    b=_Mini('armillary','星轨仪 · 微缩浑仪','science','spectrum','bronze optics stand',
            (661.71,210.37,1.448),-.32,.393,'小巧黄铜浑仪，三圈黄道、分度线、首尾极轴和孔雀绿地球。')
    b.lathe('stand',V(0,0),[(.078,0),(.082,.01),(.053,.019),(.029,.036),(.021,.074),(.041,.089)],'wood',21)
    p=V(0,0,.225)
    b.arc('meridian',p,.146,'gold',.006,n=39,u=X,v=Z)
    b.arc('ecliptic',p,.132,'copper',.005,n=39,u=V(.916,0,.401),v=Y)
    b.arc('hour axis',p,.129,'brass',.0037,n=39,u=V(.413,0,-.911),v=Y)
    u=V(.413,0,-.911)
    b.bar('axle',p-u*.166,p+u*.166,.0047,'gold',9)
    b.orb('globe',p,.054,'teal',18,9)
    b.arc('equator',p,.054,'ivory',.0015,n=19,u=V(.916,0,.401),v=Y)
    for j in range(36):
        v=X*cos(j*T/36)+Z*sin(j*T/36)
        b.bar('graduations',p+v*.143,p+v*(.13 if j%3 else .122),.0019,'brass',6)
    b.shot((.384,-.69,.436),(0,0,.187),47);b.bake()
    b=_Mini('brass-telescope','黄铜折射镜','science','spectrum','bronze optics stand',
            (666.71,210.61,1.448),.14,.54,'光学展台上的小型折射镜，三脚架、目镜筒、物镜圈和调焦轮。')
    p=V(0,0,.272);u=V(-.78,-.46,.418).normalized()
    for k in range(3):
        pt=_e(k*T/3)*.165
        b.bar('tripod',pt+Z*.009,p,.011,'wood',8,.016)
        b.disk('feet',pt+Z*.006,.015,.012,'brass',8)
    b.disk('mount',(0,0,.284),.048,.043,'jade',13)
    p+=Z*.076
    b.bar('pivot',p-Z*.067,p,.022,'gold',10)
    for a,d,r,m in ((-.211,-.184,.023,'navy'),(-.187,-.139,.017,'brass'),(-.142,.214,.046,'copper'),(.141,.229,.052,'brass'),(.228,.239,.044,'glass')):
        b.bar('optical tube',p+u*a,p+u*d,r,m,16)
    for k in (-.106,-.04,.05,.114):b.bar('gold bands',p+u*k,p+u*(k+.009),.049,'gold',14)
    q=p-u*.103
    b.bar('adjustment',q,q-Y*.071,.014,'brass',9)
    b.bar('focusing wheel',q-Y*.064,q-Y*.081,.023,'jade',12)
    b.shot((.552,-.85,.621),(0,0,.221),42);b.bake()
    b=_Mini('colour-wheel','七色旋盘','science','spectrum','bronze optics stand',
            (667.88,210.71,1.448),.096,.329,'分色圆盘、七块搪瓷扇面、支撑轴与手动摇柄。')
    b.facet('block','jade',_rounded(0,0,.193,.123,.017,4,.016),.016)
    b.box('stipe',(0,.039,.112),(.033,.038,.201),'brass')
    p=V(0,0,.188)
    b.bar('disc',p,p-Y*.011,.128,'ivory',27)
    for i,m in enumerate(('terra','peach','gold','leaf_light','glass','navy','lavender')):
        q=p-Y*.012
        b.slab('painted sectors',m,[q]+_arc(q,.121,i*T/7,(i+1)*T/7,6,X,Z),.0017)
    b.bar('axle',p-Y*.029,p+Y*.086,.012,'gold',11)
    b.bar('handle',p+Y*.084,p+Y*.084+X*.069,.006,'copper',8)
    b.bar('knob',p+Y*.084+X*.069,p+Y*.124+X*.069,.0091,'wood',8)
    b.shot((.269,-.574,.273),(0,0,.166),41);b.bake()

def _racekit():
    steel=_silver()
    b=_Mini('socket-rack','机修扳手与套筒盘','kart-service','ribbon','pit bench',
            (750.74,282.41,1.806),-.09,.511,'九个内六角套筒和棘轮扳手，机修台的独立抽换附件。')
    b.facet('tray','deep_jade',_rounded(0,0,.466,.173,.027,4,.026),.026)
    b.facet('tray lining','rubber',_rounded(0,0,.449,.151,.021,4,.031),.005)
    for j in range(9):
        p=V(-.182+j*.043,.029,.031)
        r=.011+.0011*j;h=.033+.0031*j
        b.disk('sockets',p+Z*h*.5,r,h,steel,13)
        b.disk('hexes',p+Z*h,r*.761,.0012,'ink',6)
        b.arc('knurl',p+Z*h*.36,r,'brass',.0013,n=10)
    b.bar('ratchet grip',V(-.193,-.037,.046),V(-.033,-.037,.046),.015,'terra',11)
    b.bar('shank',V(-.036,-.037,.046),V(.136,-.037,.046),.009,steel,9)
    b.disk('head',(.139,-.037,.043),.024,.024,steel,16)
    b.disk('reversing switch',(.139,-.037,.057),.012,.008,'gold',9)
    b.shot((.219,-.547,.458),(0,0,.036),45);b.bake()
    b=_Mini('grid-timer','发车计时器','kart-service','ribbon','pit bench',
            (757.51,282.41,1.806),.06,.192,'掌上计时器、两枚按键、指针和多段柔绳。')
    p=V(.014,0)
    b.disk('case',p+Z*.014,.047,.028,'navy',23)
    b.disk('face',p+Z*.029,.043,.004,'cream',23)
    b.arc('frame',p+Z*.032,.044,'gold',.0029,n=25)
    for k in range(45):
        u=_e(k*T/45)
        b.bar('indices',p+u*.039+Z*.032,p+u*(.034 if k%5 else .029)+Z*.032,.00069,'ink',5)
    for a,r,m in ((1.28,.031,'terra'),(.13,.019,'teal')):
        b.bar('pointer',p+Z*.034,p+_e(a)*r+Z*.034,.0013,m,5)
    for i in (-1,1):
        u=_e(pi/2+.31*i)
        b.bar('push knob',p+u*.044+Z*.016,p+u*.057+Z*.016,.0068,'coral' if i==1 else 'teal',8)
    b.rail('lanyard',[p+V(-.042-.039*sin(j*pi/22),.034*cos(j*T/22),.005) for j in range(23)],.0028,'darkwood',6)
    b.shot((.114,-.147,.217),(0,0,.027),48);b.bake()
    b=_Mini('team-headset','维修站联络耳机','kart-service','ribbon','pit bench',
            (764.28,282.42,1.806),.139,.342,'两枚皮质耳罩、绕头软垫、可调节金属弓与弧形麦克风。')
    p=V(0,0,.077)
    for s in (-1,1):
        b.bar('foam pad',p+X*s*.057,p+X*s*.081,.077,'rubber',17)
        b.bar('earmuff',p+X*s*.081,p+X*s*.113,.073,'coral' if s<0 else 'teal',17,.057)
        b.bar('badge',p+X*s*.111,p+X*s*.119,.036,'brass',13)
        b.rail('yoke',[p+X*s*.091+Y*.051,p+X*s*.128+Z*.068,p+X*s*.091-Y*.051],.006,'gold',7)
    b.arc('foam headband',p+Z*.055,.124,'navy',.013,0,pi,19,X,Z)
    b.arc('headstrap',p+Z*.057,.132,steel,.006,0,pi,19,X,Z)
    tip=V(-.024,-.139,.055)
    b.rail('microphone',[p-X*.112,V(-.119,-.071,.054),V(-.088,-.128,.051),tip],.005,'ink',7)
    b.orb('windscreen',tip,(.024,.016,.014),'ink',10,5)
    b.shot((.271,-.469,.294),(0,0,.139),41);b.bake()
    # Marshalling flag model on a timber shoe, each square follows the cloth.
    b=_Mini('finish-flag','格纹发车旗','kart-service','ribbon','pit bench',
            (770.53,282.44,1.806),-.13,.801,'桌面计时站的小旗，曲面棋盘格布、压边、绳扣和铜座。')
    p=V(-.204,0)
    b.lathe('brass base',p,[(.111,0),(.117,.016),(.069,.028),(.037,.043)],'brass',16)
    b.bar('mast',p+Z*.031,p+Z*.747,.011,'wood',9)
    b.orb('finial',p+Z*.752,.023,'gold',10,5)
    def at(x,y):return p+V(.068*x,.038*sin(x*1.05+.31*y),.674-.068*y-.019*x+.018*sin(x*.87))
    for i in range(7):
        for k in range(4):
            b.slab('silk checks','cream' if (k+i)%2 else 'ink',[at(i,k),at(i+1,k),at(i+1,k+1),at(i,k+1)],.002)
    b.rail('red piping',[at(i,4) for i in range(8)],.004,'terra',6)
    for k in (0,4):b.bar('ties',p+Z*at(0,k).z,at(0,k),.006,'gold',7)
    b.shot((.517,-1.48,.639),(0,0,.389),38);b.bake()
