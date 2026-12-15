"""雾栖岛 · 花信谷 / LYTHOMERE · The Valley of Flowering Letters.

+Y north, metres. Additive Blender builder. The camera-facing front of a
positive-depth hall is the south wall. ROOF_* are genuinely removable.
All props are individual assets, composed in situ but based at their actual
contact points. Moving meshes are under stationary asset-space datums; keyed
loops are illustrative only, not engineering designs or control systems.
"""
from park_common import *
from zone_interiors import _Kit as _Compound
from zone_landscape import rounded_rect
from math import tau as T, sqrt, hypot, atan2
from random import Random
from mathutils import Matrix
import bisect

ZONE='west-south'
PREFIX='flor-'
G=.225
rng=Random(72862)
_GUEST_BANDS=[]

def _a(slug,title,kind,x,y,desc):
    return asset(ZONE,PREFIX+slug,title,kind,(x,y,0.),desc)
def _prop(host,slug,title,xyz,desc,category='器材',mount='freestanding'):
    c=asset(ZONE,PREFIX+'prop-'+slug,title,'prop',xyz,desc)
    c['host_asset_id']=host['asset_id'];c['prop_type']=category;c['mount']=mount
    c['placement']='Metres; origin at contact plane. Remove or reuse independently.'
    return c
def _entry(c,x,y,d,w,camera,aim):
    c['entry_x']=float(x);c['entry_y']=float(y);c['entry_z']=float(G)
    c['entry_dir']=d;c['entry_width']=float(w)
    c['camera_xyz']=list(camera);c['look_at']=list(aim);c['cutaway']='Hide ROOF_*; retain separately catalogued host props.'
def _mat():
    for k,v in [('claret','#8C4453'),('anise','#618C71'),('liquorice','#243B3B'),('gilt','#DFB567'),
                ('quartz','#F6D5BE'),('fig','#9F6B9E'),('pond','#37676B'),('raspberry','#DC6D78'),
                ('citrine','#E8B65C'),('flax','#EFE3C1'),('blade','#64865F'),('sky','#669CA8'),('mulberry','#763C5F'),
                ('peacock','#1E7778'),('wheat','#DCBE77'),('apricot','#ECA779'),('russet','#994F35')]:
        mat('hv_'+k,v,roughness=.43)
    for k,v,a in [('glaze','#93BAB0',.27),('cloche','#A2D7C2',.18),('amber','#F09842',.58),('pink','#EFACAB',.48)]:
        m=mat('hv_'+k,v,roughness=.16)
        m.diffuse_color=(*rgb(v),a);m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=a
        if hasattr(m,'surface_render_method'):m.surface_render_method='DITHERED'
    mat('hv_sun','#FFE192',emission=1.1,roughness=.28)

def _spot(c,s,p,at,power,width,color=(1,.84,.64)):
    d=bpy.data.lights.new('INTERIOR_LIGHT_FLOR_'+s,'AREA');d.shape='DISK'
    d.size=width;d.energy=power;d.color=color
    o=link(d.name,d,c,p);o.rotation_euler=(Vector(at)-Vector(p)).to_track_quat('-Z','Y').to_euler()
def _I(c,n,x=0,y=0,z=0):
    return K(c,'FL | '+n,x,y,z)
def _local(c,name):
    return _I(c,name,*[c['anchor_'+v] for v in 'xyz'])
class K(_Compound):
    """One movable compound mesh per assembly. Multi-material islands remain separable."""
    def beam(self,a,b,w,h,m):
        a,b=Vector(a),Vector(b);d=b-a
        if d.length<1e-5:return
        d.normalize();u=d.cross(Vector((0,0,1)))
        if u.length<.0001:u=Vector((1,0,0))
        u.normalize();v=d.cross(u);u*=w*.5;v*=h*.5
        self.poly([p+s*u+t*v for p in (a,b) for s,t in ((-1,-1),(1,-1),(1,1),(-1,1))],
            [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def liner(self,pts,r,m,n=6,closed=False):
        # Continuous lightweight tubing with parallel-projected frames, no operator calls.
        pp=[Vector(p) for p in pts];N=len(pp);v=[];fs=[];u=None
        for i,p in enumerate(pp):
            d=(pp[(i+1)%N if closed else min(N-1,i+1)]-pp[(i-1)%N if closed else max(i-1,0)]).normalized()
            if u is None or abs(u.dot(d))>.97:
                u=d.cross(Vector((0,0,1)) if abs(d.z)<.97 else Vector((1,0,0)))
            u=(u-u.dot(d)*d).normalized();b=d.cross(u)
            v.extend(p+r*(u*cos(T*j/n)+b*sin(T*j/n)) for j in range(n))
        for i in range(N if closed else N-1):
            for j in range(n):
                a=i*n+j;b=i*n+(j+1)%n
                fs.append((a,b,(b+n)%(N*n),(a+n)%(N*n)))
        if not closed:fs.extend([tuple(reversed(range(n))),tuple(range((N-1)*n,N*n))])
        self.poly(v,fs,m)
    def stack(self,x,y,z,layers,m,n=20,caps=True):
        """Surface of revolution profile, from bottom to top; optional true return lip."""
        v=[(x+r*cos(T*i/n),y+r*sin(T*i/n),z+h) for h,r in layers for i in range(n)]
        f=[]
        if caps:f=[tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))]
        for j in range(len(layers)-1):
            for i in range(n):
                a=j*n+i;b=j*n+(i+1)%n;f.append((a,b,b+n,a+n))
        self.poly(v,f,m)
    def petal(self,x,y,z,a,w,l,h,m,sag=0):
        # Sculpted leaf or petal with a central rib and lateral folds.
        def p(t,v,d):
            return (x+l*t*cos(a)-w*v*sin(a),y+l*t*sin(a)+w*v*cos(a),z+h*t+sag*sin(pi*t)+d)
        self.poly([p(0,0,0),p(.34,-.8,-w*.15),p(.74,-1,-w*.21),p(1,0,0),p(.74,1,-w*.21),p(.34,.8,-w*.15),p(.54,0,w*.18)],
            [(6,i,(i+1)%6) for i in range(6)],m)
    def blossom(self,x,y,z,r,m,n=6):
        for j in range(n):self.petal(x,y,z,T*j/n,.38*r,r,.32*r,m,.16*r)
        self.ball(x,y,z+.32*r,(.31*r,.31*r,.25*r),'hv_citrine',7,3)
    def herb(self,x,y,z,h,co='leaf',bloom=None,n=6):
        for i in range(n):
            a=i*2.399;self.petal(x,y,z,a,h*.14,h*(.34+.26*abs(sin(a))),h*(.48+.23*cos(a)),co if i%2 else 'leaf_light',h*.22)
        if bloom:
            self.rod((x,y,z),(x,y,z+h),.026*h,'jade',5)
            self.blossom(x,y,z+h,h*.34,bloom)
    def jar(self,x,y,z,h,m,cap='brass'):
        self.stack(x,y,z,[(0,.24*h),(.075*h,.3*h),(.56*h,.3*h),(.7*h,.15*h),(.79*h,.15*h)],m,12)
        self.post(x,y,z+.78*h,.17*h,.22*h,cap,12)
        self.cube(x,y-.291*h,z+.35*h,.34*h,.025*h,.23*h,'cream')
        self.ball(x,y-.307*h,z+.35*h,(.058*h,.01*h,.058*h),cap,6,3)
    def stool(self,x,y,z=G,h=.48,m='jade'):
        for a in (0,T/3,2*T/3):
            self.rod((x+.204*cos(a),y+.204*sin(a),z),(x+.144*cos(a),y+.144*sin(a),z+h-.07),.023,'wood',7)
        self.hoop(x,y,z+h*.4,.183,.013,'brass',n=12,k=4)
        self.post(x,y,z+h-.084,.22,.062,'lightwood',16)
        self.post(x,y,z+h-.022,.212,.024,m,16)
    def table(self,x,y,z,w,d,h=.82,m='wood'):
        self.cube(x,y,z+h-.055,w,d,.11,m)
        self.cube(x,y,z+h-.126,w-.09,d-.09,.04,'brass')
        for s in (-1,1):
            for t in (-1,1):
                a=x+s*(w/2-.13);b=y+t*(d/2-.13)
                self.post(a,b,z,.052,h-.11,'darkwood',10,.072)
                self.post(a,b,z,.075,.085,'brass',10)
    def panel(self,p,w,h,d,a,m):
        self.cube(*p,w,d,h,m,a)

def _slab(c,n,x,y,w,d,r,z,m,base=.012):
    p=rounded_rect(w,d,r,n=6);N=len(p)
    return mesh('FL | '+n,[(a,b,k) for k in (base,z) for a,b in p],
        [tuple(reversed(range(N))),tuple(range(N,2*N))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)],c,m,(x,y,0))
def _run(c,x1,y1,x2,y2,w=6,z=.195,m='limestone'):
    _GUEST_BANDS.append(([(x1,y1),(x2,y2)],w*.5))
    L=hypot(x2-x1,y2-y1);a=atan2(y2-y1,x2-x1);b=_I(c,'Path | brass-bordered spur',(x1+x2)/2,(y1+y2)/2)
    b.cube(0,0,.5*z,L,w,z,m,a)
    for s in (-1,1):b.cube(-s*(w/2-.31)*sin(a),s*(w/2-.31)*cos(a),z+.007,L,.08,.014,'sandstone',a)
    b.done()
def _sign(c,text,x,y,z,w,side=-1):
    b=_I(c,'Enamel fascia',x,y,z)
    b.cube(0,0,0,w,.2,1.38,'brass');b.cube(0,side*.10,0,w-.13,.09,1.25,'deep_jade')
    for i in (-1,1):b.ball(i*(w/2-.42),side*.16,0,(.16,.05,.16),'gold',10,5)
    b.done()
    label('FL | Lettering',text,(x,y+side*.164,z),min(.95,(w-1.54)/(len(text)*.61)),'cream',c,(pi/2,0,0 if side<0 else pi))
def _datum(c,desc):
    o=link('FL | Fixed datum · '+c['asset_id'],None,c,(c['anchor_x'],c['anchor_y'],0))
    o.empty_display_size=.35;c['motion_note']=desc;c['motion_use']='Illustrative 20-second motif. No ride control or physical simulation.'
    return o
def _joint(c,name,parent,xyz=(0,0,0)):
    o=link('FL | '+name,None,c,xyz);o.parent=parent;o.empty_display_size=.3
    return o
def _f(o,field,i,values):
    vals=list(values);a=o.animation_data_create()
    if not a.action:a.action=bpy.data.actions.new('Florilège | '+o.name)
    fc=a.action.fcurves.new(data_path=field,index=i);k=fc.keyframe_points;k.add(len(vals))
    k.foreach_set('co',[v for j,b in enumerate(vals) for v in (1+480*j/(len(vals)-1),b)])
    for key in k:key.interpolation='LINEAR'
    fc.update()
def _keys(o,field,vecs):
    for i,vals in enumerate(zip(*vecs)):
        if max(vals)-min(vals)>1e-7:_f(o,field,i,vals)
        else:getattr(o,field)[i]=vals[0]
def _t(n=120):return [j/n for j in range(n+1)]
def _lane(c,name,points,w,z,m='limestone',variation=.08):
    data=_flow(points,12);b=_I(c,'Walk | '+name)
    for j in (0,-1):
        p0,q=data[j]
        if p0.y<-337 or p0.y>-57:data[j]=(p0,Vector((0,1 if q.y>0 else -1)))
        elif p0.x<-823 or p0.x>-532:data[j]=(p0,Vector((1 if q.x>0 else -1,0)))
    _GUEST_BANDS.append(([(p.x,p.y) for p,q in data],w*.5+.32))
    def p(i,s,dz=0):
        pt,q=data[i];f=w*.5*(1+variation*sin(i*pi/21.7))
        return (pt.x-q.y*f*s,pt.y+q.x*f*s,z+dz)
    for s1,s2,dz,ma in [(-1,1,-.006,m),(-1,-.909,.001,'sandstone'),(.909,1,.001,'sandstone'),(-.86,-.843,.003,'copper'),(.843,.86,.003,'copper')]:
        b.poly([p(j,s,dz) for j in range(len(data)) for s in (s1,s2)],[(2*j,2*j+2,2*j+3,2*j+1) for j in range(len(data)-1)],ma)
    for s in (-1,1):
        b.poly([p(j,s,dz) for j in range(len(data)) for dz in (-z+.01,.001)],[(2*j,2*j+2,2*j+3,2*j+1) for j in range(len(data)-1)],'stone')
    dist=0
    for i in range(1,len(data)-1):
        dist+=(data[i][0]-data[i-1][0]).length
        if dist>4.25:
            b.rod(p(i,-.842,-.002),p(i,.842,-.002),.014,'sand',5);dist=0.
    b.done()
    return data

WEST_SPINE=[(-824.7,-180),(-810,-180),(-791,-174),(-771,-178),(-742,-183),(-718,-179),(-702,-169),(-679,-171),(-651,-162),(-633,-166),(-617,-180),(-589,-181),(-561,-189),(-545,-181),(-530.25,-180)]
EAST_MEANDER=[(-824.7,-250),(-804,-250),(-788,-253),(-765,-246),(-742,-252),(-722,-245),(-702,-231),(-682,-226),(-665,-230),(-642,-242),(-621,-254),(-599,-255),(-580,-250),(-560,-254),(-544,-250),(-530.25,-250)]
IRIS_LANE=[(-755,-55.15),(-755,-66),(-732,-86),(-723,-114),(-726,-146),(-719,-179),(-727,-202),(-722,-225),(-731,-248),(-735,-270),(-728,-294),(-736,-318),(-751,-339.53)]
SILK_LANE=[(-600,-55.15),(-600,-66),(-621,-77),(-635,-94),(-634,-119),(-638,-144),(-632,-168),(-641,-194),(-636,-223),(-624,-254),(-629,-278),(-636,-298),(-631,-321),(-621,-339.43)]
def _road():
    c=_a('garden-lanes','花信谷 · 飞蝶石径','transport',-675,-180,'花信双曲路、斜向溪畔路、南北分叉游线；信纸铺地、路灯、花境与户外座椅。')
    roads=[]
    for name,pts,width,z,co in [
        ('Primula avenue',WEST_SPINE,10.5,.221,'limestone'),('Petal stream',EAST_MEANDER,8.34,.215,'pave'),
        ('Iris lane',IRIS_LANE,6.65,.203,'ivory'),('Silk lane',SILK_LANE,7.12,.209,'limestone'),
        ('North orchid grove',[(-755,-64),(-724,-62),(-699,-68),(-675,-63),(-645,-66),(-624,-63),(-600,-65)],6.1,.172,'sandstone'),
        ('Morpho walk',[(-824.73,-100),(-815,-100),(-807,-91),(-800,-74),(-787,-63),(-766,-65),(-754,-64)],6.69,.183,'pave'),
        ('March of petals',[(-815,-100),(-810,-117),(-814,-146),(-807,-162),(-799,-176)],6.52,.184,'pave'),
        ('Eastern sweep',[(-600,-64),(-577,-68),(-556,-64),(-543,-78),(-542,-100),(-536,-120),(-539,-154),(-545,-181)],6.4,.186,'pave'),
        ('Iris access',[(-542,-100),(-530.21,-100)],7,.196,'pave'),
        ('Bee line',[(-812,-180),(-819,-199),(-817,-224),(-811,-239),(-817,-250)],5.25,.188,'pave'),
        ('Fruit walk',[(-545,-181),(-541,-210),(-545,-225),(-542,-250)],6.1,.178,'pave'),
        ('Meadow turn',[(-817,-250),(-812,-268),(-817,-286),(-814,-315),(-803,-331),(-783,-334),(-763,-333),(-748,-334),(-735,-319)],5,.179,'pave'),
        ('Letter trail',[(-544,-250),(-539,-277),(-546,-307),(-563,-319),(-584,-315),(-609,-321),(-632,-317)],6.55,.182,'limestone'),
        ('Clock access',[(-625,-254),(-609,-264),(-598,-267),(-576,-264),(-558,-268),(-540,-275)],5.82,.173,'pave'),
        ('Stamp walk',[(-597,-267),(-604,-277),(-608,-291),(-602,-306),(-598,-314),(-587,-316)],5.24,.181,'ivory'),
        ('Town connection',[(-563,-319),(-551,-328),(-548,-339.48)],5.4,.18,'pave')]:
        roads.append((name,_lane(c,name,pts,width,z,co),width,z))
    joints=[(-771,-178),(-718,-179),(-633,-166),(-589,-181),(-742,-252),(-682,-226),(-624,-254),(-580,-250),(-755,-64),(-600,-64)]
    for i,(x,y) in enumerate(joints):
        b=_I(c,'Sealed correspondence | medallion',x,y,.229)
        r=4.26 if i<8 else 3.88
        b.post(0,0,0,r,.012,'ivory',28);b.hoop(0,0,.016,r-.21,.02,'copper',n=32,k=4)
        for j in range(8):
            a=T*j/8;r1=r*(.59 if j%2 else .87)
            b.poly([(.5*cos(a),.5*sin(a),.018),(1.81*cos(a)-.58*sin(a),1.81*sin(a)+.58*cos(a),.018),
                    (r1*cos(a),r1*sin(a),.018),(1.81*cos(a)+.58*sin(a),1.81*sin(a)-.58*cos(a),.018)],[(3,2,1,0)],'jade' if j%2==0 else 'sandstone')
        b.done()
    def conflict(p,index):
        for j,(n,data,width,z) in enumerate(roads):
            if index!=j and any((r-p).length<width/2+1.61 for r,q in data):return True
        for u,v in [(-767,-167),(-767,-79),(-675,-169),(-586,-171),(-775,-190),(-775,-243),(-680,-220),(-592,-191),(-776,-255),(-715,-236),(-670,-228),(-582,-315),(-735,-314),(-632,-317)]:
            if (p-Vector((u,v))).length<9.3:return True
        return False
    for index,(name,line,width,z) in enumerate(roads[:14]):
        distance=0.;n=0
        for i in range(1,len(line)-1):
            p,q=line[i];distance+=(p-line[i-1][0]).length
            if distance<17.8:continue
            distance=0.;n+=1
            side=-1 if (n+index)%2 else 1
            pos=p+Vector((-q.y,q.x))*side*(width*.5-.54)
            if conflict(pos,index):continue
            if hypot(pos.x+798.98,pos.y+77.81)<3.75 or hypot(pos.x+811.02,pos.y+232.55)<3.75:continue
            lamp('FL | lane lantern',pos.x,pos.y,z,c,3.92+.38*sin(i))
            if index%2==0:
                pos-=q*2.12;pos-=Vector((-q.y,q.x))*side*.249
                if not conflict(pos,index):bench('FL | quiet bench',pos.x,pos.y,z,c,atan2(q.y,q.x)+(pi if side<0 else 0))
    return c

def _grove(c,x,y,w,d,n,seed=1):
    rr=Random(seed)
    for j in range(n):
        a=x+rr.uniform(-w/2,w/2);b=y+rr.uniform(-d/2,d/2);h=rr.uniform(5.1,9.5)
        tree('FL | scalloped grove',a,b,.01,h,c,rr.choice([0,1,1,2,3,4]))

def _herbbank(c,x,y,w,d,seed=0,col='flower'):
    rr=Random(seed+818)
    b=_I(c,'Parterre | shaded beds',x,y)
    b.cube(0,0,.145,w,d,.29,'sandstone');b.cube(0,0,.305,w-.24,d-.24,.085,'grass_dark')
    for j in range(max(5,int(w*d/2.25))):
        u=rr.uniform(-w*.43,w*.43);v=rr.uniform(-d*.43,d*.43);r=rr.uniform(.4,.83)
        b.ball(u,v,.47,(r,.85*r,r*.78),rr.choice(['leaf','grass','leaf_light']),6,3,floor=.022)
        if j%2==0:b.blossom(u,v,.45+.68*r,r*.46,col,5)
    b.done()


def _butterfly(c,root,i,p,s,angle,palette,phase=0,animated=False):
    """Veined paired glass wings: visible skeletal ribs, insets, ocelli and antennae."""
    co,edge,tip=palette
    at=_joint(c,'Morpho %02d | thorax'%i,root,p);at.rotation_euler.z=angle
    k=_I(c,'Swallowtail | head and abdomen')
    k.ball(0,0,-.09*s,(.055*s,.047*s,.38*s),edge,10,6)
    k.ball(0,0,.239*s,.076*s,'brass',10,5)
    for q in (-1,1):
        k.liner([(0,0,.255*s),(.055*s*q,0,.384*s),(.181*s*q,0,.447*s)],.01*s,edge)
        k.ball(.181*s*q,0,.447*s,.02*s,tip,6,3)
    k.done().parent=at
    for side in (-1,1):
        b=_I(c,'Prismatic wing | %d'%side)
        def pp(u,v,h=0):return (side*u*s,(-.015-u*u*.096+h)*s,v*s)
        for center,pts in [((.415,.24),[(.026,.15),(.242,.425),(.552,.67),(.965,.81),(1.05,.75),(1.04,.535),(.973,.355),(.857,.178),(.652,.003),(.335,-.103),(.04,-.135)]),
                           ((.351,-.254),[(.041,-.13),(.285,-.104),(.637,.018),(.706,-.167),(.645,-.268),(.628,-.385),(.548,-.424),(.459,-.67),(.394,-.481),(.294,-.473),(.178,-.38)])]:
            u,v=center;w=len(pts)
            a=[pp(*center)]+[pp(*z) for z in pts]
            b.poly(a,[(0,1+j,1+(j+1)%w) for j in range(w)],edge)
            for j in range(w):
                v0=pts[j];v1=pts[(j+1)%w]
                def tint(k,q):
                    return pp(u+(v0[0]+q*(v1[0]-v0[0])-u)*k,v+(v0[1]+q*(v1[1]-v0[1])-v)*k,-.011)
                b.poly([tint(.12,.09),tint(.88,.08),tint(.88,.92),tint(.12,.91)],[(0,1,2,3)],co if j%4!=1 else tip)
            b.liner([pp(u1,v1,-.012) for u1,v1 in pts],s*.012,'brass',5,True)
        for u,v,r in [(.813,.52,.108),(.70,.256,.046),(.521,.145,.036),(.425,-.289,.09),(.525,-.211,.042)]:
            b.ball(*pp(u,v,-.021),(r*s,.019*s,r*s),edge,10,4)
            b.ball(*pp(u,v,-.037),(.66*r*s,.011*s,.66*r*s),tip,10,4)
            b.ball(*pp(u,v,-.047),(.23*r*s,.009*s,.23*r*s),'cream',8,3)
        wing=b.done();wing.parent=at
        if animated:_f(wing,'rotation_euler',2,[side*(.24+.62*sin(T*3*t+phase)) for t in _t(96)])
        else:wing.rotation_euler.z=side*(.31+.52*sin(phase))
    return at

def _areca(b,x,y,z,h,seed):
    rr=Random(seed);u=rr.uniform(-.082,.082)*h;v=rr.uniform(-.082,.082)*h
    pts=[(x+u*(j/5)**2,y+v*(j/5)**2,z+h*j/5) for j in range(6)]
    for i in range(5):b.rod(pts[i],pts[i+1],h*(.031-.0022*i),'wood' if i%2 else 'lightwood',9,h*(.028-.0022*i))
    x,y,z=pts[-1]
    for i in range(11):
        a=2.399*i+seed;L=rr.uniform(.29,.52)*h;H=h*(.24-(i%5)*.088)
        def leaf(t,s=0):
            return (x+L*t*cos(a)-s*sin(a),y+L*t*sin(a)+s*cos(a),z+H*t+.138*h*sin(pi*t)-abs(s)*.62)
        p=[leaf(j/6) for j in range(7)]
        b.liner(p,h*.008,'leaf_light',5)
        for j in range(1,6):
            t=j/6;w=L*.24*sin(t*pi)**.48
            for side in (-1,1):
                b.poly([leaf(t-.15),leaf(t+.06,side*w*.98),leaf(t+.145,side*w*.82),leaf(t+.004)],[(0,1,2,3)],
                       ('leaf','hv_anise','hv_blade','grass_dark')[(i+seed)%4])

def _dome():
    x,y=-767,-120;rx,ry=35.,39.;n=48;h=6.5
    c=_a('morpho','翅脉苍穹 · 玻璃蝶馆','experience',x,y,'椭圆透光穹顶、分瓣铜肋、可开敞式双门、四区蝶食花床与羽化柜；三只机械彩蝶分别振翅。')
    j=y-ry*cos(T/n)
    _entry(c,x,j,'N',8.72,(x+1,y-29,2.1),(x-2,y+2,10.3))
    _run(c,x,-180,x,j+1.5,12,.201);_run(c,x,y+ry-1,x,-64,10,.201)
    _slab(c,'Butterfly terrace',x,y,75,84,35,G-.015,'sandstone')
    for u in (-1,1):
        for v in (-1,1):_grove(c,x+u*31,y+v*39,9,12,7,18+u+v*4)
    b=_I(c,'Rotunda | mother-of-pearl pavement',x,y)
    def p(i,z,k=1):return (rx*k*cos(T*i/n),ry*k*sin(T*i/n),z)
    for u in (1,.895,.813,.32):
        F=[p(i,G+.005,u) for i in range(n)]
        b.liner(F,.025,'brass',6,True)
    b.poly([p(i,G,1.) for i in range(n)],[tuple(range(n))],'limestone')
    for i in range(20):
        a=T*i/20;r=(5.1 if i%2 else 9.2)
        b.poly([(1.5*cos(a-.15),1.5*sin(a-.15),G+.009),(r*cos(a),r*sin(a),G+.009),(1.5*cos(a+.15),1.5*sin(a+.15),G+.009)],
               [(0,1,2)],'copper' if i%2 else 'jade')
    b.post(0,0,G,1.61,.018,'gold',32)
    b.done()
    b=_I(c,'Butterfly hall | curtain wall and twin portals',x,y)
    for i in range(n):
        a=T*i/n;u,v,_=p(i,0)
        if i not in (12,36):
            b.post(u,v,G,.21,h-G,'deep_jade',12)
            b.post(u,v,G,.42,.87,'ivory',12,.36)
            b.post(u,v,h-.48,.29,.4,'brass',12,.47)
        if i in (11,12,35,36):continue
        b.beam(p(i,.62),p(i+1,.62),.55,.95,'ivory')
        for z,r,m in [(1.1,.13,'brass'),(4.65,.095,'deep_jade'),(h,.28,'jade')]:b.rod(p(i,z),p(i+1,z),r,m,8)
        b.poly([p(i,1.11),p(i+1,1.11),p(i+1,h),p(i,h)],[(0,1,2,3)],'hv_glaze')
        if i%2==0:
            a1=T*(i+.5)/n
            b.liner([p(i,4.65),p(i+.5,6.24,.998),p(i+1,4.65)],.064,'brass')
            b.ball(*p(i+.5,5.37,.998),.18,'hv_sun',8,4)
    for s in (-1,1):
        yy=s*ry*cos(T/n);w=rx*sin(T/n)
        for a in (-1,1):
            b.cube(a*(w+.13),yy+s*.42,3.34,.89,1.62,6.24,'ivory')
            b.cube(a*(w+.13),yy+s*.42,6.42,1.47,1.88,.54,'brass')
            for yy1 in (.84,4.9):b.post(a*(w+.14),yy+s*yy1,.21,.22,5.69,'jade',12,.18)
        b.cube(0,yy,6.12,2*w+.9,1.27,.85,'deep_jade')
        b.liner([((w+.31)*cos(pi*q/26),yy+s*.78,6.23+3.9*sin(pi*q/26)) for q in range(27)],.202,'gold',8)
        for a in range(-4,5):b.rod((a,yy+s*.78,6.23),(a,yy+s*.78,6.23+3.9*sqrt(1-(a/(w+.31))**2)),.055,'brass',6)
        _sign(c,'M O R P H O',x,y+yy+s*5.1,5.59,10.14,s)
        e=K(c,'ROOF_Morpho | marquise',x,y)
        for ii in range(14):
            x0=(ii-7)*.92
            e.cube(x0+.46,yy+s*2.45,6.03,.922,5.82,.15,'hv_peacock' if ii%2 else 'jade')
            e.cube(x0,yy+s*2.45,6.114,.06,5.82,.055,'gold')
        e.done()
    b.done()
    # Directed petal-shaped glazed roof: no central collapse/zero-area triangles.
    def cap(u,v):
        az=T*u/n;t=(pi*.5-.102)*v/15;k=cos(t)*(1+.013*sin(12*az)**2*sin(t*pi))
        return (rx*k*cos(az),ry*k*sin(az),h+27.2*sin(t)+1.35*sin(12*az)**2*sin(t*2))
    for index in range(12):
        b=K(c,'ROOF_Morpho | leaf %02d'%index,x,y)
        for i in range(index*4,index*4+4):
            b.liner([cap(i,v) for v in range(16)],.21 if i%4==0 else .081,'brass' if i%4==0 else 'jade')
            for v in range(15):
                pt=[cap(i,v),cap(i+1,v),cap(i+1,v+1),cap(i,v+1)]
                co='hv_glaze'
                if v==0 or v>=14 or v in (2,4) and i%4 in (0,3) or v==11 and i%4 in (1,2):co='jade' if index%2 else 'hv_peacock'
                b.poly(pt,[(0,1,2,3)],co)
                if v%2==0:b.rod(pt[0],pt[1],.085,'deep_jade',6)
        b.done()
    b=K(c,'ROOF_Morpho | oculus',x,y)
    b.stack(0,0,33.3,[(0,4.21),(.56,4.34),(.97,3.49),(2.0,3.33),(2.34,4.06),(2.84,3.7),(4.6,.94),(4.9,.48)],'jade',32)
    for j in range(12):b.petal(0,0,37.28,T*j/12,.73,4.66,-1.53,'brass',.22)
    b.post(0,0,37,.15,3.6,'brass',12)
    b.ball(0,0,39.28,.79,'hv_sun',12,7);b.done()
    # Four botanical beds leave walkable straight centre aisles and a full ring.
    for i,(sx,sy) in enumerate([(-1,-1),(1,-1),(-1,1),(1,1)]):
        cx=x+sx*13.2;cy=y+sy*15.8
        b=_I(c,'Botanical island | %d'%i,cx,cy)
        b.post(0,0,G,9.72,.46,'ivory',36,9.6)
        b.post(0,0,G+.47,9.53,.06,'grass_dark',36)
        b.hoop(0,0,.72,9.63,.066,'copper',n=40)
        rr=Random(5418+i)
        for j in range(57):
            a=T*j/57;r=6.81+rr.uniform(-2.29,2.1);s=rr.uniform(1.2,2.77)
            b.herb(r*cos(a),r*sin(a),.74,s,rr.choice(['hv_blade','jade','leaf','leaf_light']),
                ('hv_raspberry','hv_citrine','hv_apricot','flower')[i] if j%2 else None)
        for j in range(6):
            a=T*j/6;r=rr.uniform(1,5.9)
            _areca(b,r*cos(a),r*sin(a),.72,rr.uniform(7,14.5),2*i+j+20)
        b.done()
    swatches=[('hv_peacock','ink','hv_citrine'),('hv_raspberry','hv_mulberry','hv_quartz'),('hv_apricot','hv_claret','hv_citrine')]
    root=_datum(c,'Three pairs of glass wings on kinetic botanical sculptures, six separately animated hinges.')
    for i,(u,v,z,s,a) in enumerate([(-5,5,14,6.3,-.1),(6.2,-4.4,8.2,4.15,-.61),(-5.6,-11.4,6.13,2.3,.82)]):
        _butterfly(c,root,i,(u,v,z),s,a,swatches[i],i*2.1,True)
        b=_I(c,'Butterfly stalk | %d'%i,x+u,y+v)
        b.post(0,0,G,.105,z-.225,'brass',8)
        b.post(0,0,G,.89,.36,'stone',16,.78)
        b.done()
    # Butterfly nurseries sit on an annular path, not inside the beds.
    for side in (-1,1):
        u=x+side*23.7
        b=_I(c,'Gallery | nursery case',u,y)
        b.table(0,0,G,4,1.25,.82,'lightwood')
        b.cube(0,0,1.656,3.83,1.12,1.22,'hv_cloche')
        for t in (-1,1):
            for r in (-1,1):b.post(t*1.915,r*.56,1.0,.034,1.29,'brass',8)
        b.cube(0,0,2.28,3.95,1.22,.1,'jade')
        for i in range(11):
            b.herb((i-5)*.304,sin(2.39*i)*.32,1.044,.56+.16*cos(i),'hv_anise','hv_apricot' if i%3 else None)
            b.rod(((i-5)*.319,.2,2.24),((i-5)*.319,.2,2.09),.006,'wood',5)
            b.ball((i-5)*.319,.2,2.04,(.027,.025,.06),'hv_citrine' if i%3 else 'grass',7,4)
        b.done()
        for j in range(3):_butterfly(c,root,12+j,(side*23.7+j-.92,-.22,1.96+.12*sin(j)),.12,j*.26,swatches[j],j)
    for i in range(8):
        a=i*pi/4+pi/8
        bench('FL | Palm lounge',x+30.6*cos(a),y+33.82*sin(a),G,c,a-pi/2)
    _spot(c,'MORPHO',(x-3,y-5,22),(x+1,y+2,5),15400,20,(1,.93,.78))
    _spot(c,'LEAF',(x+15,y+10,16),(x-12,y-4,3),8000,17,(.65,.89,1))
    # Separate leaf-lens and nectar station props are modelled in actual metres.
    f=_prop(c,'sugar-plate','蜜蝶食盘与鲜切橙片',(x-23.7,y-1.62,G),'三脚落地喂食盘，带四枚带皮切片；可在场馆内另行摆放。')
    b=_local(f,'Nectar keeper')
    for i in range(3):
        a=T*i/3;b.rod((.32*cos(a),.32*sin(a),0),(.12*cos(a),.12*sin(a),.92),.02,'brass')
    b.stack(0,0,.89,[(0,.29),(.055,.4),(.13,.42),(.134,.395),(.061,.359)],'cream',24)
    for i in range(4):
        u=.21*cos(i*T/4);v=.21*sin(i*T/4)
        b.post(u,v,.952,.102,.018,'hv_apricot',16);b.post(u,v,.972,.093,.004,'cream',16)
        for j in range(8):
            a=T*j/8
            b.poly([(u+.011*cos(a),v+.011*sin(a),.977),(u+.084*cos(a-.33),v+.084*sin(a-.33),.977),(u+.084*cos(a+.33),v+.084*sin(a+.33),.977)],[(0,1,2)],'hv_citrine')
    b.done()
    f=_prop(c,'loupe','手持蝶纹放大镜',(x+23.7,y-1.86,G),'带折角镜托、铜螺丝、圆面玻璃和橡木手柄的观察镜，独立底座。')
    b=_local(f,'Standing magnifier');b.post(0,0,0,.265,.044,'deep_jade',18)
    b.stack(0,0,.044,[(0,.08),(.86,.035),(.89,.064)],'brass',12)
    b.hoop(0,0,1.125,.191,.016,'copper','Y',36)
    b.rod((0,-.005,1.125),(0,.005,1.125),.184,'hv_glaze',32)
    b.rod((.135,0,.99),(.29,0,.845),.024,'wood',12,.036);b.done()


def _balloon(c,root,u,v,k,color,star,lift,phase):
    # The low gondola touches its boarding deck at three different moments.
    pivot=_joint(c,'Balloon %d | ascent'%(k+1),root,(u,v,1.19))
    h=lambda t:1.19+lift*(.5-.5*cos(T*t+phase))
    _f(pivot,'location',2,[h(t) for t in _t()])
    b=_I(c,'Balloon %d | silk gores'%(k+1))
    layers=[(6.35,2.38),(7.36,2.72),(8.74,3.32),(10.62,4.73),(13.81,7.36),(17.55,9.72),
            (20.94,10.72),(24.64,10.95),(27,10.56),(29.8,9.51),(32.7,7.12),(34.11,4.65),(34.91,2.23),(35.12,.74)]
    def p(i,j,off=0):
        h,r=layers[j];a=T*i/48;r=r*(.983 if i%3==0 else 1)+off
        return (r*cos(a),r*sin(a),h)
    for i in range(48):
        if i%3==0:b.liner([p(i,j,.07) for j in range(len(layers))],.056,'brass')
        for j in range(len(layers)-1):
            q=i//3
            ma='hv_flax' if q%4==1 else color if q%2==0 else star
            if j in (0,3,8,11):ma='hv_gilt' if j in (0,11) else 'hv_flax'
            b.poly([p(i,j),p(i+1,j),p(i+1,j+1),p(i,j+1)],[(0,1,2,3)],ma)
    b.post(0,0,35.06,.84,.37,'brass',20,.72)
    b.ball(0,0,35.36,.27,'light',10,5)
    for i in range(16):
        a=(i+.5)*T/16
        def patch(t,j,r):return ((r+.25)*cos(a+t),(r+.25)*sin(a+t),j)
        b.poly([patch(0,20.94,10.72),patch(-.104,24.64,11.),patch(0,27,10.56),patch(.104,24.64,11.)],
               [(3,2,1,0)],'gold' if i%2==0 else color)
        b.ball(*patch(0,24.61,11.06),.235,'cream',8,4)
        b.liner([p(i*3,8,.096),p(i*3+1,7,.21),p(i*3+2,7,.21),p((i+1)*3,8,.096)],.055,'brass')
    b.hoop(0,0,6.39,2.39,.12,'copper',n=40)
    b.post(0,0,6.42,2.32,.12,'hv_liquorice',32)
    b.post(0,0,.16,3.61,.32,'darkwood',32,3.72)
    b.post(0,0,.343,3.7,.064,'lightwood',32)
    for i in range(24):
        a=T*i/24;d=T*(i+1)/24
        def rail(t,z,r=3.53):return (r*cos(t),r*sin(t),z)
        b.rod(rail(a,.35),rail(a,1.64),.062,'deep_jade',7)
        for j in range(6):
            b.rod(rail(a,.43+j*.189),rail(d,.43+j*.189),.069,'hv_wheat' if j%2 else 'lightwood',6)
        b.rod(rail(a,1.64),rail(d,1.64),.087,'brass',8)
        if i%3==0:
            b.rod(rail(a,1.6),rail(a,5.45,2.65),.056,'brass')
            b.rod(rail(a,5.45,2.65),rail(a,6.42,2.37),.055,'darkwood')
            b.ball(*rail(a,1.7),.102,'gold',8,4)
            b.ball(*rail(a,5.41,2.65),.138,'gold',8,4)
            b.rod(rail(a,5.38,2.65),(0,0,5.38),.047,'jade',6)
    b.hoop(0,0,5.39,2.65,.085,'jade',n=32)
    b.post(0,0,.36,.78,.22,'brass',16)
    b.post(0,0,.58,.64,.88,'ink',16,.49)
    b.post(0,0,1.46,.66,.14,'copper',16)
    b.hoop(0,0,1.14,1.14,.058,'brass',n=20)
    for i in range(4):
        a=T*i/4
        b.rod((0,0,1.14),(1.14*cos(a),1.14*sin(a),1.14),.047,'brass')
    b.post(0,0,5.18,.79,.5,'brass',16,.61)
    b.ball(0,0,6.0,(.34,.35,.48),'hv_sun',12,5)
    b.done().parent=pivot
    # Winding ropes are geometrically attached to the fixed winch housings.
    t=_joint(c,'Balloon %d | tethers'%(k+1),root,(u,v,.51))
    b=_I(c,'Balloon %d | three guy ropes'%(k+1))
    s=_I(c,'Launch field | apron and winch',c['anchor_x']+u,c['anchor_y']+v)
    s.post(0,0,.025,11.88,.205,'limestone',48)
    s.post(0,0,.24,5.27,.51,'stone',48,5.25)
    s.post(0,0,.75,5.25,.39,'lightwood',48)
    for r in (5.03,8.1,11.31):s.hoop(0,0,1.14 if r<6 else .247,r,.034,'brass',n=64)
    # A short broad stair on the guest-facing side meets the loading dais.
    for j in range(6):
        s.cube(0,-5.03-(5-j)*.41,.23+(j+1)*.076,3.24,.64,(j+1)*.152,'ivory')
        s.cube(0,-5.27-(5-j)*.41,.232+(j+1)*.152,3.16,.066,.017,'brass')
    for i in range(3):
        a=T*i/3+pi/2
        # Elliptical reference cylinders in a horizontal basis preserve rope width as the basket rises.
        b.poly([(r*cos(a)+.032*cos(T*j/6),r*sin(a)+.032*sin(T*j/6),z) for r,z in [(7.66,0),(2.73,1)] for j in range(6)],
               [(j,(j+1)%6,(j+1)%6+6,j+6) for j in range(6)],'ink')
        s.cube(7.66*cos(a),7.66*sin(a),.464,1.35,1.1,.517,'jade',a)
        s.rod((7.66*cos(a)+.5*sin(a),7.66*sin(a)-.5*cos(a),.633),(7.66*cos(a)-.5*sin(a),7.66*sin(a)+.5*cos(a),.633),.38,'brass',14)
    s.done()
    # Height changes leave both anchor-point XY values unchanged.
    rope=b.done();rope.parent=t
    _f(t,'scale',2,[h(f)-.51 for f in _t()])
    return pivot

def _ascents():
    x,y=-675,-121
    c=_a('silk-sky','绮云升空 · 三色系留气球','ride',x,y,'三座分时升降丝绸球囊、编织观察篮、三点缆索、绞盘、候乘阶梯及整套地面花径。')
    root=_datum(c,'Offset ascents of three tethered viewing baskets; rope end heights follow each basket.')
    _islet(c,'Meadow | scalloped launch garden',x,y,35.18,47.15,-.26,.125,'grass','leaf',.016,15,.061)
    _lane(c,'Silk meadow',[(-675,-174),(-675,-157),(-672,-137),(-675,-121),(-666.5,-111),(-663.5,-98),(-665,-82),(-675,-64)],6.1,.196,'limestone')
    for i,(u,v,color,star,lift,phase) in enumerate([
         (-18.24,-18.36,'hv_raspberry','hv_apricot',23.3,1.21),
         (18.15,-10.22,'hv_citrine','hv_claret',29.4,0.),
         (-5.32,21.4,'hv_peacock','hv_sky',38.7,3.14)]):
        _balloon(c,root,u,v,i,color,star,lift,phase)
        if i<2:
            _run(c,x,y+v-9,x+u,y+v-9,5.45,.191)
            _run(c,x+u,y+v-12,x+u,y+v-7.4,4.96,.202)
        else:
            _lane(c,'Balloon lane | north stairs',[(x+u,y+v-7.35),(x+u,y+v-12.6),(-676,-114.8),(-669,-114.34)],4.74,.189,'pave')
    for i,(u,v) in enumerate([(-26,28),(20,31),(-28,9),(23,15),(-25,-38),(22,-34)]):
        _grove(c,x+u,y+v,12,8,6,330+i)
    for s in (-1,1):
        _herbbank(c,x+s*9.24,y-39,4,9,s+22,'hv_quartz')
        _herbbank(c,x+s*21.22,y+22,4.36,13,s+24,'hv_citrine')
        for v in (2,36):bench('FL | silk meadow seats',x+s*(9.4 if v==2 else 15.45),y+v,.176,c,-s*pi/2)
        b=_I(c,'Lift | ticket arch posts',x+s*5.15,y-46)
        b.post(0,0,.08,.36,5.65,'jade',12,.26)
        b.post(0,0,.08,.56,.58,'limestone',16,.45)
        b.ball(0,0,5.81,.42,'light',12,6);b.done()
    _sign(c,'S I L K   S K Y',x,y-46,4.76,11.12)
    c['camera_xyz']=[x-3,y-48,3.1];c['look_at']=[x+4,y-8,26.3]
    # Small removable windsock on a weather-vane post.
    f=_prop(c,'windsock','丝囊风向标',(x-8.85,y-30,.13),'4.2 米场地风向杆，条纹软筒、悬架、脚板和锚栓。')
    b=_local(f,'Windsock');b.post(0,0,0,.24,.08,'stone',12)
    for i in range(4):b.post(.187*cos(i*T/4),.187*sin(i*T/4),.08,.024,.039,'brass',6)
    b.post(0,0,.08,.055,4.13,'ink',10,.038);b.ball(0,0,4.2,.095,'gold',10,4)
    for d in (-1,1):b.rod((0,0,4.08),(.4,.214*d,3.9),.011,'brass')
    b.hoop(.406,0,3.9,.217,.016,'brass','X',20)
    for j in range(6):
        def p(i):return (.407+i*.252,0,3.9-.013*i*i)
        b.rod(p(j),p(j+1),.217-j*.021,'coral' if j%2==0 else 'cream',16,.217-(j+1)*.021)
    b.done()


class _Route:
    """A densely measured Catmull–Rom loop; position and bearing share one sampler."""
    def __init__(self,points):
        self.points=[];self.s=[0.];self.pp=[Vector(p) for p in points]
        n=len(points)
        for i in range(n):
            a,b,c,d=[self.pp[(i+j)%n] for j in (-1,0,1,2)]
            for j in range(48):
                t=j/48
                self.points.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
        self.points.append(self.points[0])
        for p,q in zip(self.points,self.points[1:]):self.s.append(self.s[-1]+(q-p).length)
        self.length=self.s[-1]
    def at(self,t):
        d=(t%1)*self.length;i=bisect.bisect_right(self.s,d)-1
        k=(d-self.s[i])/(self.s[i+1]-self.s[i])
        return self.points[i].lerp(self.points[i+1],k)
    def frame(self,t):
        p=self.at(t);q=(self.at(t+.002)-self.at(t-.002)).normalized()
        return p,q,Vector((-q.y,q.x))

def _roadster(c,datum,route,i,co):
    # Two matched liveries repeat every two vehicles along the eight-car loop.
    pivot=_joint(c,'Roadster %02d | carriage'%i,datum)
    frames=[route.frame(t*.25+i*.125) for t in _t(240)]
    _keys(pivot,'location',[(p.x,p.y,.247) for p,q,n in frames])
    angles=[]
    for p,q,n in frames:
        a=atan2(q.y,q.x)
        if angles:a=angles[-1]+(a-angles[-1]+pi)%T-pi
        angles.append(a)
    _f(pivot,'rotation_euler',2,angles)
    b=_I(c,'Touring car | enamel chassis')
    b.cube(0,0,.405,3.56,1.4,.19,'ink')
    b.cube(-.13,0,.536,3.22,1.29,.156,'darkwood')
    b.cube(.95,0,.785,1.145,1.12,.51,co)
    b.ball(1.06,0,1.007,(.562,.56,.136),co,14,6)
    b.cube(1.554,0,.79,.108,.99,.672,'brass')
    b.cube(1.622,0,.804,.058,.88,.54,'deep_jade')
    for j in range(13):b.cube(1.664,(j-6)*.065,.806,.032,.022,.503,'gold')
    b.hoop(1.679,0,.807,.131,.021,'cream','X',16)
    b.ball(1.693,0,.808,(.028,.086,.086),'coral',10,4)
    b.cube(-1.4,0,.736,.32,1.42,.504,co)
    b.cube(-1.485,0,.994,.195,1.42,.1,'brass')
    b.cube(.358,0,.882,.117,1.396,.568,'wood')
    b.cube(.32,0,1.427,.034,1.373,.524,'hv_glaze')
    for z in [1.163,1.68]:b.rod((.32,-.706,z),(.32,.706,z),.03,'brass',8)
    for i1 in (-1,1):
        v=i1*.695
        b.cube(-.43,v,.739,2.06,.09,.451,co)
        b.cube(-.43,v,.971,2.08,.1,.061,'lightwood')
        b.cube(-.1,v*1.062,.785,.508,.018,.251,'cream')
        b.rod((.319,v,1.17),(.319,v,1.731),.026,'gold',8)
        b.cube(0,i1*.838,.343,1.44,.28,.106,'deep_jade')
        b.rod((1.425,i1*.682,.926),(1.697,i1*.682,.926),.144,'brass',16,.134)
        b.rod((1.699,i1*.682,.926),(1.728,i1*.682,.926),.116,'hv_sun',16)
        b.rod((-1.659,i1*.556,.694),(-1.562,i1*.556,.694),.068,'coral',12)
        for u in (-1.122,1.164):
            b.liner([(u+.424*cos(.26+j*(pi-.52)/14),i1*.748,.314+.425*sin(.26+j*(pi-.52)/14)) for j in range(15)],.077,co,7)
        b.cube(1.732*i1,0,.391,.124,1.752,.093,'brass')
    for u in (-.914,-.09):
        b.cube(u,0,.651,.489,1.264,.11,'hv_claret')
        b.cube(u-.236,0,.833,.107,1.252,.452,'hv_claret')
        for j in range(11):
            b.ball(u-.209,.11*(j-5),.862,(.061,.064,.218),'hv_russet',7,4)
    b.rod((.28,-.359,.953),(.03,-.359,1.128),.024,'brass')
    b.hoop(.054,-.359,1.128,.174,.019,'darkwood','X',20)
    b.rod((.054,-.53,1.128),(.054,-.189,1.128),.015,'brass')
    b.rod((.054,-.359,.956),(.054,-.359,1.3),.015,'brass')
    b.hoop(-1.715,0,.774,.255,.065,'rubber','X',24)
    b.rod((-1.761,0,.774),(-1.61,0,.774),.19,'cream',18)
    b.ball(-1.784,0,.774,(.043,.085,.085),'brass',8,4)
    b.done().parent=pivot
    laps=round(route.length*.25/(T*.305))
    for ax,u in enumerate((-1.122,1.164)):
        b=_I(c,'Spoked axle | %02d-%d'%(i,ax),u,0,.305)
        b.rod((0,-.86,0),(0,.86,0),.052,'ink')
        for side in (-1,1):
            v=side*.794
            b.hoop(0,v,0,.244,.061,'rubber','Y',24,8)
            b.hoop(0,v+side*.039,0,.23,.023,'cream','Y',24,5)
            b.hoop(0,v,0,.188,.025,'brass','Y',20,5)
            b.rod((0,v-.063,0),(0,v+.063,0),.063,'copper',12)
            for j in range(8):
                a=T*j/8;b.rod((0,v,0),(.19*cos(a),v,.19*sin(a)),.012,'brass',5)
        o=b.done();o.parent=pivot;_f(o,'rotation_euler',1,[laps*T*j/120 for j in range(121)])

def _tour():
    x,y=-586,-119
    c=_a('roadster','香风巡游 · 花圃敞篷车','ride',x,y,'八辆双排花园敞篷车；白边轮、铜辐条、转向盘和珐琅车身。实测样条车道、站棚、花圃与停靠坪。')
    root=_datum(c,'Eight roadsters in alternating matching liveries advance exactly two berths in 20 seconds. Visual loop by pair permutation; individual lap 80 s.')
    route=_Route([(-15,-36),(0,-36),(15,-36),(27,-27),(25,-11),(16,5),(22,18),(21,31),(7,37),(-5,32),(-18,35),(-27,24),(-24,10),(-16,-2),(-27,-18),(-26,-29)])
    c['centerline_m']=route.length;c['cycle_permutation']='i -> (i+2) mod 8; identical body and tire livery'
    _islet(c,'Drive | meadow',x,y,36.6,46.12,-.217,.141,'grass','grass_dark',.024,22,.039)
    b=_I(c,'Drive | continuous inlaid garden lane',x,y)
    ps=[route.frame(j/288) for j in range(288)]
    for lo,hi,z,m in [(-2.72,2.72,.232,'sandstone'),(-2.32,2.32,.247,'pave'),(-2.12,-2.032,.253,'cream'),(2.032,2.12,.253,'cream')]:
        pts=[(*(p+v*r),z) for p,q,v in ps for r in (lo,hi)]
        b.poly(pts,[(2*i,2*i+2 if i<287 else 0,2*i+3 if i<287 else 1,2*i+1) for i in range(288)],m)
    for j in range(48):
        p,q,v=ps[j*6]
        for side in (-1,1):
            u=p+v*side*2.67
            if -38.98<u.y<-36.1 and abs(u.x)<14:continue
            b.post(u.x,u.y,.133,.085,.58,'jade',8);b.post(u.x,u.y,.69,.098,.086,'gold',8)
    b.done()
    _GUEST_BANDS.append(([(p.x+x,p.y+y) for p,q,n in ps],2.92))
    for i in range(8):_roadster(c,root,route,i,'hv_raspberry' if i%2==0 else 'hv_peacock')
    # Mounded floriferous islands trace the inner edge; keep the vehicle swept path clear.
    for i,(u,v,r,d) in enumerate([(-11,-21,5,7),(2,-23,8,6),(14,-18,4,9),(-2,-3,8,8),
                                  (1,14,10,9),(-13,20,6,6),(10,25,4.2,4)]):
        b=_I(c,'Drive | flower parterre %d'%i,x+u,y+v)
        rr=Random(542+i)
        for j in range(48):
            t=j/48*T;b.ball(.913*r*cos(t),.936*d*sin(t),.464,(.88,.78,.564),'grass_dark',6,3,floor=.013)
        for j in range(84):
            t=j*2.399963;a=.842*sqrt(j/84);dx=a*r*cos(t);dy=a*d*sin(t)
            m=('hv_raspberry','hv_apricot','flower','lavender','hv_citrine','cream','hv_fig')[(i+int(a*2))%7]
            b.ball(dx,dy,.48,(r*.135,d*.134,.69+.22*cos(t)),'leaf' if j%3 else 'hv_anise',6,3,floor=.013)
            if j%2:b.blossom(dx,dy,1.012+.18*cos(t),rr.uniform(.33,.62),m,5)
        b.done()
    for a,b0,h in [(-11,-21,7),(14,-17,8),(-2,-3,9),(-10,20,6),(2,14,9),(-33,-4,8),(32,20,7),(-31,35,8),(30,33,9),(-28,-39,7)]:
        tree('FL | Orchard cherry',x+a,y+b0,.13,h,c,3 if a>0 else 0)
    # Station's column line is entirely behind the side guide strip.
    _slab(c,'Boarding | oval platform',x,y-42.9,30.5,8.05,2.5,.39,'limestone',.129)
    _run(c,x,-179,x,y-46,9,.2)
    s=_I(c,'Station | brasswork',x,y-42.9)
    for u in (-12.1,-6,0,6,12.1):
        for v in (-2.96,2.96):
            if u==0 and v<0:continue
            s.post(u,v,.38,.14,3.89,'jade',10,.123)
            s.post(u,v,.38,.26,.565,'ivory',12,.21)
            s.post(u,v,3.93,.153,.38,'brass',12,.294)
            s.rod((u,v,3.4),(u+.94,v,4.3),.062,'brass');s.rod((u,v,3.4),(u-.94,v,4.3),.062,'brass')
    for v in (-2.96,2.96):s.cube(0,v,4.275,27,.3,.245,'wood')
    for i in (-10.,10.):
        s.cube(i,0,1.035,3.47,1.25,1.28,'deep_jade');s.cube(i,0,1.705,3.65,1.38,.123,'lightwood')
    s.done()
    s=K(c,'ROOF_Roadster | striped parasol',x,y-42.9)
    for i in range(30):
        u=(i-15)*.964
        for v in (-1,1):
            s.poly([(u,0,5.92),(u+.964,0,5.92),(u+.964,v*4,4.28),(u,v*4,4.28)],[(0,1,2,3)],'hv_quartz' if i%2 else 'hv_raspberry')
            s.cube(u+.482,v*4,4.13,.964,.088,.31,'cream' if i%2 else 'hv_claret')
            s.rod((u,0,5.91),(u,v*4,4.28),.033,'brass',5)
    s.rod((-14.7,0,5.92),(14.7,0,5.92),.101,'brass',10)
    s.done()
    _sign(c,'F L O R A   D R I V E',x,y-46.975,4.41,10.75)
    for sign in (-1,1):
        _herbbank(c,x+sign*24,y-44.92,10.4,4.8,sign+43,'flower')
        _grove(c,x+sign*34.41,y+4,2.8,46,8,229+sign)
    f=_prop(c,'charging-post','复古补能桩',(x+14.08,y-43.63,.39),'米白珐琅补能机，独立橡胶线缆、插头、指针仪表和电量条。','设备')
    b=_local(f,'Charging column')
    b.stack(0,0,0,[(0,.318),(.092,.345),(.165,.254),(.945,.235),(.98,.28)],'deep_jade',16)
    b.cube(0,0,1.319,.574,.442,.697,'hv_quartz')
    b.cube(0,0,1.68,.61,.46,.069,'brass')
    b.rod((0,-.22,1.403),(0,-.244,1.403),.176,'brass',24)
    b.rod((0,-.245,1.403),(0,-.255,1.403),.155,'white',24)
    for j in range(11):
        a=pi*j/10
        b.rod((.11*cos(a),-.26,1.403+.11*sin(a)),(.143*cos(a),-.26,1.403+.143*sin(a)),.005,'ink',5)
    b.rod((0,-.267,1.403),(.082,-.267,1.508),.009,'red',6)
    b.liner([(.286,0,1.42),(.414,0,1.31),(.491,0,.68),(.524,-.04,.18),(.47,-.232,.14),(.36,-.29,.205),(.32,-.28,.96)],.022,'rubber',8)
    b.rod((.324,-.274,.936),(.208,-.249,1.175),.042,'coral',8)
    for i in range(6):b.cube((i-2.5)*.046,-.23,1.11,.034,.019,.056,'jade' if i<4 else 'sand')
    b.done()
    f=_prop(c,'marshal-bell','花径发车铜铃',(x-10,y-42.9,1.7665),'黄铜呼叫铃，弧形钟罩、金属柱和按键。','器材','tabletop')
    b=_local(f,'Dispatch bell')
    b.stack(0,0,0,[(0,.097),(.019,.104),(.027,.081)],'wood')
    b.stack(0,0,.026,[(0,.081),(.014,.087),(.039,.081),(.062,.063),(.076,.019)],'brass')
    b.post(0,0,.101,.008,.018,'ink');b.post(0,0,.119,.025,.009,'gold');b.done()


def _honeycomb(b,x,y,z,r,cols,rows,theme):
    for p in range(cols):
        u=x+1.5*r*(p-(cols-1)*.5)
        for j in range(rows):
            v=z+sqrt(3)*r*(j-(rows-1)*.5+.5*(p%2))
            m=theme[(p*7+j*5)%len(theme)]
            b.rod((u,y-.18*r,v),(u,y+.18*r,v),r*.968,m,6)
            b.rod((u,y-.21*r,v),(u,y-.183*r,v),r*.757,'hv_wheat' if m=='hv_citrine' else 'hv_citrine',6)

def _bee(b,x,y,z,s):
    b.ball(x,y,z,(.93*s,.52*s,.56*s),'hv_citrine',18,9)
    for i in (-1,0,1):
        u=x+.338*s*i
        b.rod((u-.076*s,y,z),(u+.076*s,y,z),s*(.563 if i==0 else .525),'hv_liquorice',12)
    b.ball(x-.84*s,y,z+.11*s,(.436*s,.46*s,.473*s),'hv_liquorice',12,7)
    for sign in (-1,1):
        b.ball(x-1.112*s,y+sign*.254*s,z+.16*s,(.112*s,.113*s,.166*s),'cream',10,5)
        b.ball(x-1.145*s,y+sign*.302*s,z+.135*s,.082*s,'ink',10,5)
        b.liner([(x-.89*s,y+sign*.16*s,z+.51*s),(x-1.082*s,y+sign*.35*s,z+.858*s),
                 (x-1.342*s,y+sign*.39*s,z+.935*s)],.033*s,'ink',6)
        b.ball(x-1.342*s,y+sign*.39*s,z+.935*s,.083*s,'brass',8,4)
        for j in (-1,1):
            base=(x+(j*.223-.061)*s,y+sign*.153*s,z+.383*s)
            def wing(a,r=1):
                t=(1-cos(a))*.515
                return (base[0]+(.366*sin(a)*r+t*j*.521)*s,base[1]+sign*t*s*.916,base[2]+t*s*.829)
            pp=[wing(T*i/20) for i in range(20)]
            b.poly(pp,[tuple(range(20))],'hv_cloche')
            b.liner(pp,.022*s,'brass',5,True)
            b.rod(base,wing(pi),.018*s,'cream',5)
        for j in (-1,0,1):
            u=x+.361*j*s
            b.liner([(u,y+sign*.244*s,z-.356*s),(u+.062*s,y+sign*.45*s,z-.656*s),(u+.25*s,y+sign*.54*s,z-.722*s)],.038*s,'ink')
def _apiary():
    x,y=-775,-216
    c=_a('apiary','琥珀蜂房 · 授粉课堂','experience',x,y,'六角蜂巢馆、双侧蜂箱庭院、花粉图谱、摇蜜示范、蜂蜡手作及拱形观察窗。')
    r=19.2;d=r*sqrt(3)*.5
    _entry(c,x,y+d,'S',6.2,(x+.4,y+13.65,1.95),(x-1.4,y-4,3.4))
    _run(c,x,-180,x,y+d-1,9,.19);_run(c,x,-250,x,y-d+1,9,.192)
    _islet(c,'Apiary | honey terraces',x,y,38.6,22.62,-.019,.17,'sandstone',jitter=.031)
    b=_I(c,'Six-sided hive | wall frame',x,y)
    b.post(0,0,.02,r+.18,G-.02,'limestone',6)
    b.hoop(0,0,G+.02,6.3,.028,'brass',n=36)
    for i in range(6):
        a=(i+.5)*T/6;v=Vector((cos(a),sin(a)));u=Vector((sin(a),-cos(a)))
        def loc(s,z,t=0):return (*(v*(d+t)+s*u),z)
        b.post(*loc(-r/2,G),.49,6.7,'ivory',12,.393)
        b.post(*loc(-r/2,G),.78,.77,'copper',12,.69)
        b.rod(loc(-r/2,6.74),loc(r/2,6.74),.39,'deep_jade',10)
        for j in range(6):
            k=-r/2+(j+.5)*3.2
            if i%3==1 and j in (2,3):continue
            b.cube(*loc(k,.69),3.22,.52,.93,'ivory',a-pi/2)
            b.cube(*loc(k,3.88),3.15,.036,5.44,'hv_glaze',a-pi/2)
            b.cube(*loc(k,5.5),3.23,.18,.135,'jade',a-pi/2)
            for sd in (-1,1):b.post(*loc(k+sd*1.56,1.15),.084,5.59,'jade',8)
            b.liner([loc(k+1.52*cos(pi*q/10),4.18+1.38*sin(pi*q/10),.101) for q in range(11)],.067,'brass')
            b.ball(*loc(k,5.998,.13),.18,'hv_sun',8,4)
        if i%3==1:
            b.cube(*loc(0,5.76),7.17,.46,1.955,'ivory',a-pi/2)
            _sign(c,'A P I A R Y',x,y+d*(1 if i==1 else -1)+(.28 if i==1 else -.28),5.65,7.79,1 if i==1 else -1)
        b.poly([loc(-r/2,6.31),loc(r/2,6.31),loc(r/2,6.77),loc(-r/2,6.77)],[(0,1,2,3)],'ivory')
    b.done()
    b=K(c,'ROOF_Apiary | honeycomb lantern',x,y)
    for i in range(6):
        a=T*(i+.5)/6
        def p(j,f,h):return (f*cos(j*T/6),f*sin(j*T/6),h)
        for z1,z2,w1,w2,m in [(6.65,7.03,20.34,20.5,'brass'),(7.03,11.7,20.5,10.22,'hv_peacock' if i%2 else 'jade'),(11.7,12.12,10.22,10.32,'copper'),(12.12,14.32,10.32,10.12,'hv_glaze'),(14.32,14.68,10.12,10.84,'brass'),(14.68,17.81,10.84,2.3,'hv_citrine' if i%2 else 'hv_wheat')]:
            pts=[p(i,w1,z1),p(i+1,w1,z1),p(i+1,w2,z2),p(i,w2,z2)]
            b.poly(pts,[(0,1,2,3)],m)
            b.rod(pts[0],pts[3],.154,'brass',7)
            if z1==7.03 or z1==12.12:
                for j in range(1,8):
                    t=j/8;b.rod(Vector(pts[0]).lerp(Vector(pts[1]),t),Vector(pts[3]).lerp(Vector(pts[2]),t),.057,'hv_wheat' if z1==7.03 else 'jade',6)
        b.rod((0,0,14.5),p(i,10.32,12.07),.161,'wood')
    b.post(0,0,17.81,2.31,.32,'jade',6,2.17)
    b.ball(0,0,18.62,(.89,.89,1.2),'gold',12,7)
    b.done()
    for side in (-1,1):
        a=x+side*27;b=_I(c,'Keeper pavilion | shade trellis',a,y)
        b.post(0,0,.17,8.8,.061,'ivory',6)
        for j in range(6):
            t=T*j/6;u=7.3*cos(t);v=7.3*sin(t)
            b.post(u,v,.23,.17,4.45,'wood',10,.145)
            b.rod((u,v,4.6),(0,0,8.2),.116,'brass')
        b.done()
        b=K(c,'ROOF_Apiary | outdoor shade',a,y)
        b.post(0,0,4.42,8.276,.29,'deep_jade',6)
        b.post(0,0,4.71,8.17,3.72,'jade',6,.52)
        b.ball(0,0,8.62,.46,'brass',10,5);b.done()
        for sy in (-1,1):
            _herbbank(c,a,y+sy*13.11,13.7,5.4,550+sy+side,'hv_citrine')
            _grove(c,x+side*32.5,y+sy*19.6,8,5.2,6,383+side+sy*15)
        for i in range(5):
            u=a+(i-2)*2.18
            b=_I(c,'Brood teaching box',u,y+1.3,.231)
            for s in (-1,1):b.cube(0,s*.298,.184,1.09,.068,.366,'jade')
            for j in range(4):
                b.cube(0,0,.49+j*.233,.991,.788,.23,'hv_wheat' if j%2 else 'cream')
                b.cube(0,-.405,.47+j*.233,.22,.075,.038,'brass')
            b.cube(0,-.481,.413,.629,.21,.028,'wood')
            b.cube(0,-.396,.432,.5,.021,.032,'ink')
            b.cube(0,0,1.351,1.11,.899,.138,'jade')
            b.done()
    # Two honey sample bars, a large observation model and extraction workstations.
    b=_I(c,'Hexagonal comb | teaching installation',x,y-7.72)
    b.cube(0,0,2.24,11.32,.36,4.077,'wood')
    for s in (-1,1):_honeycomb(b,0,s*.282,2.01,.42,17,5,['hv_citrine','hv_wheat','hv_apricot','hv_russet'])
    b.cube(0,0,.42,12,.954,.41,'jade')
    b.cube(0,0,4.32,11.81,.86,.18,'brass');b.done()
    b=_I(c,'Nectar pavilion | hanging bee',x,y-7.72)
    _bee(b,0,0,6.09,1.66)
    for sign in (-1,1):b.rod((sign*.58,0,4.31),(sign*.58,0,5.41),.052,'brass')
    b.done()
    for side in (-1,1):
        for j in range(3):
            u=x+side*(8.21 if j<2 else 6.65);v=y+(j-1)*7.17
            b=_I(c,'Workshop | twelve-seat benches',u,v)
            b.table(0,0,G,5.1,1.43,.82,'lightwood')
            for n in range(4):
                uu=(n-1.5)*1.17;b.stool(uu,1.21,G,.524,'hv_claret')
                b.cube(uu,.286,G+.833,.767,.58,.026,'cream')
                b.cube(uu-.128,.302,G+.852,.371,.299,.024,'hv_wheat')
                for jj in range(3):b.post(uu+.153+jj*.067,.27,G+.848,.025,.093+jj*.028,'hv_citrine' if jj%2==0 else 'hv_quartz',8)
            if j!=2:
                for n in range(10):b.jar((n-4.5)*.444,-.422,G+.82,.256+sin(n)*.028,'hv_citrine' if n%2 else 'hv_russet')
            b.done()
    b=_I(c,'Honey extractor | cylinder and feet',x,y)
    b.post(0,0,G,2.68,.244,'jade',32)
    for i in range(6):
        a=i*T/6
        b.rod((2.1*cos(a),2.1*sin(a),.46),(1.78*cos(a),1.78*sin(a),1.08),.068,'brass')
    b.post(0,0,.998,1.903,.31,'copper',32)
    b.stack(0,0,1.3,[(0,1.846),(2.26,1.846)],'hv_cloche',36,False)
    for h in (1.31,3.562):b.hoop(0,0,h,1.855,.074,'brass',n=36)
    b.cube(0,0,3.623,3.78,.278,.209,'brass')
    b.post(0,0,3.69,.26,.179,'hv_claret')
    b.done()
    root=_datum(c,'Transparent teaching extractor, slowly rotating radial sample rack and six model honey frames.')
    b=_I(c,'Honey extractor | specimen spindle')
    b.post(0,0,1.26,.089,2.49,'ink',12)
    for i in range(6):
        a=T*i/6;u=1.21*cos(a);v=1.21*sin(a)
        b.cube(u,v,2.4,.183,1.056,1.666,'hv_citrine',a)
        for s in (-1,1):
            b.cube(u-s*.55*sin(a),v+s*.55*cos(a),2.4,.202,.088,1.94,'lightwood',a)
            b.cube(u,v,2.4+s*.887,.219,1.171,.129,'wood',a)
            b.rod((0,0,2.4+s*.887),(u,v,2.4+s*.887),.035,'brass')
    o=b.done();o.parent=root;_f(o,'rotation_euler',2,[T*2*t for t in _t(60)])
    _spot(c,'HONEY',(x,y+2,11.6),(x,y-3,2),7000,10)
    _spot(c,'POLLEN',(x-8,y+7,5.9),(x+3,y+2,2),1900,5)
    # Scale props: veil, brush, observation frame and wax sample set.
    f=_prop(c,'veil','蜂农面纱帽',(x-6.65+1.95,y+6.764,G+.82),'宽檐藤帽、透光护面、细边箍和下摆。','穿戴','tabletop')
    b=_local(f,'Apiarist veil')
    b.stack(0,0,0,[(0,.174),(.19,.202),(.298,.21)],'hv_glaze',24,False)
    for z,r in ((.009,.18),(.205,.205),(.289,.21)):b.hoop(0,0,z,r,.008,'wood',n=24)
    b.stack(0,0,.283,[(0,.247),(.014,.249),(.049,.125),(.134,.111),(.166,.052)],'hv_wheat',24)
    for j in range(14):
        a=T*j/14
        b.rod((.175*cos(a),.175*sin(a),.007),(.21*cos(a),.21*sin(a),.298),.0016,'ink',5)
    b.hoop(0,0,.349,.119,.011,'darkwood',n=24);b.done()
    f=_prop(c,'bee-brush','柔毛扫蜂刷',(x-6.65+.944,y+6.747,G+.82),'36 厘米木柄扁刷，三行错排刷束和挂孔铜箍。','工具','tabletop')
    b=_local(f,'Brush')
    b.cube(0,0,.014,.338,.033,.028,'lightwood')
    b.hoop(-.176,0,.013,.014,.004,'brass',n=14)
    for j in range(22):
        for i in range(3):
            b.rod((-.035+.0091*j+i*.0016,.012,.005+i*.009),(-.039+.0096*j,.068+.002*cos(i),.005+i*.009),.0032,'hv_flax',5,.00442)
    b.done()
    f=_prop(c,'comb-frame','巢框观察架',(x+6.65,y+6.74,G+.82),'榫接小木架、可视巢脾、公制框与封盖单元。','陈列','tabletop')
    b=_local(f,'Comb frame')
    b.cube(0,0,.019,.696,.225,.038,'wood')
    for s in (-1,1):b.cube(s*.26,0,.174,.021,.043,.304,'lightwood')
    for z in (.053,.323):b.cube(0,0,z,.596,.051,.028,'lightwood')
    _honeycomb(b,0,0,.175,.01478,22,9,['hv_wheat','hv_citrine','hv_apricot'])
    b.done()
    f=_prop(c,'wax-pillar','蜂蜡烛试样',(x+6.65+1.232,y+6.755,G+.82),'木托盘、三支蜂蜡柱烛、棉芯和棉绳。','陈列','tabletop')
    b=_local(f,'Rolled beeswax samples');b.post(0,0,0,.198,.018,'wood',16)
    for j in range(3):
        u=.094*cos(j*T/3);v=.094*sin(j*T/3);h=.102+.046*j
        b.post(u,v,.018,.061,h,'hv_citrine' if j!=1 else 'cream',12)
        b.hoop(u,v,.018+.54*h,.062,.004,'hv_claret',n=16)
        b.rod((u,v,h+.018),(u+.005,v,h+.036),.0021,'ink',6)
    b.done()


def _atelier_shell(c,x,y,w,d,key,title,co='hv_peacock',gap=6.8,post=False):
    """Walk-through, south-facing atelier. Compound split walls + removable shaped vault."""
    h=5.34 if post else 6.39
    ww=w*.5;dd=d*.5
    _slab(c,'Gallery | stone threshold',x,y,w+2.66,d+2.54,1.25,G-.043,'sandstone')
    _slab(c,'Gallery | parquet field',x,y,w+.62,d+.5,.2,G,'lightwood' if post else 'hv_flax')
    b=_I(c,key+' | floor and structural trim',x,y)
    for sx in (-1,1):
        b.cube(sx*(ww-1.02),0,G+.008,.27,d-2.07,.015,co)
        b.cube(0,sx*(dd-1.04),G+.008,w-2.14,.27,.016,co)
        for sy in (-1,1):
            b.cube(sx*ww,sy*dd,h*.5,.58,.58,h,'ivory')
            b.cube(sx*ww,sy*dd,.6,.78,.78,.87,'stone')
            b.cube(sx*ww,sy*dd,h-.2,.83,.83,.52,'brass')
    for j in range(8):
        a=T*j/8;b.petal(0,0,G+.019,a,1.09,3.51,0,'hv_claret' if j%2 else 'copper')
    # Flat inlays; petal fold is flattened on the floor plane.
    for j,pt in enumerate(b.v):
        if j>=len(b.v)-56:b.v[j]=(pt[0],pt[1],G+.014)
    b.hoop(0,0,G+.023,3.9,.018,'brass',n=56,k=4)
    b.done()
    def bay(o,u,v,a,L,N):
        st=L/N
        def p(k,z,depth=0):return (u+k*cos(a)-depth*sin(a),v+k*sin(a)+depth*cos(a),z)
        o.cube(*p(0,.69),L,.386,.931,'ivory',a)
        o.cube(*p(0,1.17),L,.493,.14,co,a)
        o.cube(*p(0,h-.59),L,.38,1.18,'ivory',a)
        o.cube(*p(0,h-.094),L,.555,.16,'brass',a)
        for i in range(N):
            k=(i+.5)*st-L*.5
            o.cube(*p(k,(h+.026)*.5),st-.05,.05,h-2.39,'hv_glaze',a)
            for s in (-1,1):o.cube(*p(k+st*.5*s,h*.5),.123,.248,h-.182,co,a)
            o.cube(*p(k,h*.5),.079,.13,h-2.42,'brass',a)
            o.cube(*p(k,h-2.298),st,.14,.091,co,a)
            o.liner([p(k+st*.463*cos(j*pi/10),h-2.29+.968*sin(j*pi/10),-.085) for j in range(11)],.049,'brass')
            if i%2==0:
                o.ball(*p(k,h-.609,-.231),.119,'hv_sun',8,4)
                o.cube(*p(k,h-.62,-.2),.68,.052,.08,'brass',a)
    b=_I(c,key+' | windows and frame',x,y)
    bay(b,0,dd,pi,w,8 if post else 11)
    for sign in (-1,1):
        bay(b,sign*ww,0,sign*pi/2,d,6 if post else 8)
        bay(b,sign*(ww+gap/2)*.5,-dd,0,ww-gap/2,3 if post else 5)
        b.cube(sign*(gap/2+.162),-dd,h/2,.52,.76,h,'ivory')
        b.cube(sign*(gap/2+.162),-dd,.565,.726,.893,.736,'stone')
        b.cube(sign*(gap/2+.162),-dd,h-.4,.79,.972,.5,'brass')
    b.cube(0,-dd,h-.829,gap+.16,.51,1.66,'ivory')
    for s in (-1,1):
        b.post(s*(gap/2+.71),-dd-2.75,.176,.185,4.26,'deep_jade',10,.146)
        b.post(s*(gap/2+.71),-dd-2.75,.176,.348,.643,'ivory',12,.265)
        b.rod((s*(gap/2+.71),-dd-2.75,3.71),(s*(gap/2-.22),-dd-2.75,4.47),.062,'brass')
        b.ball(s*(gap/2+.71),-dd-2.75,4.51,.32,'light',10,5)
    b.done()
    _sign(c,title,x,y-dd-3.06,4.43,gap+1.18)
    b=K(c,'ROOF_'+key+' | scalloped canopy',x,y)
    for k in range(16):
        u=(k-7.5)*(gap+3.24)/16
        b.beam((u,-dd+.01,4.937),(u,-dd-3.29,4.366),(gap+3.24)/16+.002,.112,co if k%2 else 'cream')
        b.cube(u,-dd-3.29,4.262,(gap+3.24)/16,.086,.183,co if k%2 else 'hv_flax')
    b.done()
    spans=2 if post else 3;a0=ww/spans
    for i in range(spans):
        center=-ww+a0+i*2*a0;rise=(5.13 if i==0 else 3.01) if post else (7.96 if i==1 else 4.59)
        b=K(c,'ROOF_'+key+' | shell %d'%i,x+center,y)
        def q(j,v):
            t=j/20
            k=1-abs(t*2-1)
            return (-a0*cos(t*pi),v,h+rise*(sin(t*pi)**1.35 if post else sin(t*pi))+.028)
        for j in range(20):
            u=dd+.934
            p=[q(j,-u),q(j+1,-u),q(j+1,u),q(j,u)]
            m=co if j%2 else 'hv_claret' if post else 'jade'
            if 7<j<12 and not post:m='hv_glaze'
            b.poly(p,[(0,1,2,3)],m)
            if j%2==0:b.rod(p[0],p[3],.079,'brass',6)
            for s in (-1,1):
                a1=q(j,s*dd);a2=q(j+1,s*dd)
                b.poly([(0,s*dd,h-.015),a1,a2],[(0,1,2)],'hv_glaze' if not post else 'hv_quartz')
                if j%2==0:b.rod((0,s*dd,h),a1,.079,'copper',6)
        for v in [-(dd+.936),dd+.936,0]:
            b.liner([q(j,v) for j in range(21)],.167,'brass' if v else 'deep_jade',7)
        b.cube(0,-dd,h,2*a0,.37,.312,'jade')
        b.cube(0,dd,h,2*a0,.37,.312,'jade')
        # Small clerestory and a central finial; no floating decorative items.
        for v in (-dd,dd):
            b.post(0,v,h+rise-.164,.086,1.38,'brass',8)
            b.ball(0,v,h+rise+1.22,.232,'gold',10,5)
        b.done()
    b=K(c,'ROOF_'+key+' | main cross tie',x,y)
    b.rod((-ww,0,h+.003),(ww,0,h+.003),.119,'deep_jade',10)
    for i in range(spans):
        u=-ww+a0+i*2*a0
        for s in (-1,1):b.rod((u+s*a0,0,h),(u+s*a0*.63,0,h+2.15),.059,'copper',7)
    b.done()
    for u in (-ww*.54,ww*.54):
        b=K(c,'ROOF_'+key+' | hanging shade',x+u,y)
        b.rod((0,0,h+.05),(0,0,3.93),.023,'brass')
        b.post(0,0,3.78,.88,.6,co,20,.312)
        b.ball(0,0,3.77,(.47,.47,.289),'light',12,5)
        b.hoop(0,0,3.765,.887,.042,'gold',n=24)
        b.done()
    _spot(c,key+'_FRONT',(x+5,y-4,5.08),(x-3,y,1.05),2400 if post else 3500,7.8,(1,.83,.61))
    _spot(c,key+'_BACK',(x-6.5,y+6,5.15),(x-1,y+3,1.04),2100 if post else 3300,5.51,(1,.88,.67))
def _still(b,x,y,z,s):
    b.post(x,y,z,1.46*s,.3*s,'slate',24)
    b.stack(x,y,z,[(.3*s,1.19*s),(.6*s,1.3*s),(.96*s,1.3*s),(1.04*s,1.19*s)],'wood',24)
    b.stack(x,y,z,[(1*s,1.11*s),(1.21*s,1.39*s),(1.99*s,1.46*s),(2.45*s,1.22*s),
             (2.79*s,.83*s),(2.98*s,.73*s),(3.26*s,.99*s),(3.74*s,.913*s),(4.31*s,.334*s),(4.62*s,.224*s)],'copper',28)
    for h,r in [(1.11,1.33),(2.97,.797),(3.24,1.01),(4.56,.277)]:b.hoop(x,y,z+h*s,r*s,.065*s,'gold',n=32)
    b.liner([(x,y,z+4.61*s),(x,y,z+5.11*s),(x+.28*s,y,z+5.3*s),(x+2.91*s,y,z+4.87*s),
              (x+3.21*s,y,z+4.6*s),(x+3.21*s,y,z+3.58*s)],.132*s,'copper',9)
    cx=x+3.96*s
    b.post(cx,y,z,.905*s,.365*s,'jade',22)
    b.stack(cx,y,z,[(.36*s,.869*s),(3.804*s,.869*s)],'hv_cloche',24,False)
    for a in range(6):
        u=cx+.877*s*cos(a*T/6);v=y+.877*s*sin(a*T/6)
        b.post(u,v,z+.283*s,.026*s,3.44*s,'brass',8)
    for h in (.38,.64,3.71):b.hoop(cx,y,z+s*h,s*.893,.073*s,'brass',n=24)
    points=[(cx-.745*s*cos(T*6*i/108),y+.745*s*sin(T*6*i/108),z+s*(3.574-2.63*i/108)) for i in range(109)]
    b.liner(points,.08*s,'copper',7)
    b.liner([points[-1],(cx-.74*s,y-.754*s,z+.86*s),(cx-.74*s,y-1.214*s,z+.86*s),(cx-.74*s,y-1.214*s,z+.708*s)],
             .072*s,'brass',8)
    b.stack(cx-.74*s,y-1.214*s,z,[(0,.19*s),(.25*s,.284*s),(.413*s,.236*s),(.49*s,.126*s),(.61*s,.152*s)],'hv_amber',18)
    b.rod((x,y-1.351*s,z+1.94*s),(x,y-1.539*s,z+1.94*s),.268*s,'brass',18)
    b.rod((x,y-1.548*s,z+1.94*s),(x,y-1.564*s,z+1.94*s),.216*s,'cream',18)
    b.rod((x,y-1.586*s,z+1.94*s),(x+.108*s,y-1.586*s,z+2.071*s),.015*s,'ink',7)
    for i in range(12):
        a=pi*i/11
        b.rod((x+.154*s*cos(a),y-1.584*s,z+1.94*s+.154*s*sin(a)),(x+.19*s*cos(a),y-1.585*s,z+1.94*s+.19*s*sin(a)),.006*s,'ink',5)
def _apothecary(b,x,y,z,w,rows=4):
    b.cube(x,y+.289,z+1.43,w,.083,2.86,'deep_jade')
    for side in (-1,1):b.cube(x+side*w*.5,y,z+1.455,.12,.76,2.91,'wood')
    b.cube(x,y,z+.328,w,.72,.656,'wood')
    b.cube(x,y,z+2.86,w+.238,.851,.113,'brass')
    for j in range(rows+1):
        h=z+.697+j*.51;b.cube(x,y,h,w,.797,.083,'lightwood')
        if j==rows:break
        for i in range(9):
            m=['hv_apricot','hv_fig','hv_amber','hv_anise','hv_raspberry'][(i+2*j)%5]
            b.jar(x+(i-4)*w*.098,y-.132,h+.043,.248+.088*abs(cos(i*38.71+j)),m)
def _perfume():
    x,y=-680,-199
    c=_a('essence','雨露调香所 · 香氛工坊','experience',x,y,'三跨采光穹顶、铜制蒸馏釜、蛇管冷凝器、六席调香桌、分层香料柜、二次灌装台与手作微件。')
    _entry(c,x,y-14,'N',6.4,(x+1.6,y-11.85,2.04),(x-2,y+5,2.38))
    _run(c,x,-228,x,y-13.9,8.36,.188)
    _atelier_shell(c,x,y,42,28,'ESSENCE','E S S E N C E')
    for side in (-1,1):
        b=_I(c,'Stills | teaching demonstration',x,y)
        _still(b,-7.92 if side<0 else 3.92,6.18,G,1.01);b.done()
        for u in (4.7,10.16,15.62):
            b=_I(c,'Olfactory archive | oak display',x+u*side,y+12);_apothecary(b,0,0,G,4.73);b.done()
        for j in range(3):
            u=x+(8.3 if j==0 else 15.02)*side;v=y+(-6.53 if j<=1 else 1.82)
            b=_I(c,'Essence workshop | scent bar',u,v)
            b.table(0,0,G,5.14,1.661,.864,'wood')
            for i in range(4):b.stool((i-1.5)*1.18,-1.325,G,.559,'hv_raspberry')
            if j!=0 or side<0:
                for i in range(4):
                    xx=(i-1.5)*1.187
                    b.cube(xx,-.343,G+.871,.844,.524,.014,'hv_flax')
                    for j1 in range(4):b.jar(xx+(j1-1.5)*.166,.324,G+.864,.168+.037*j1,['hv_amber','hv_peacock','hv_fig','hv_apricot'][j1])
                    b.post(xx-.137,-.324,G+.879,.128,.021,'cream',14)
                    b.hoop(xx-.137,-.324,G+.905,.109,.008,'gold',n=16)
                    for j1 in range(3):
                        b.cube(xx+.122+j1*.043,-.327,G+.887,.026,.294,.008,'white',.12*j1)
            b.done()
        for j in range(3):
            b=_I(c,'Still room | lemon shrub',x+side*18.81,y-9.17+j*9)
            b.stack(0,0,G,[(0,.414),(.833,.62),(.88,.684),(.956,.684)],'hv_russet',16)
            b.herb(0,0,G+.944,2.03,'hv_anise','hv_apricot',9);b.done()
        _grove(c,x+side*29.89,y+1.92,6,23,7,563+side)
        _herbbank(c,x+side*13.42,y-19.121,14.44,3.62,56+side,'hv_fig')
        for jj in range(3):
            n=_I(c,'Basil | round garden bed',x+side*(24.8+2*sin(jj)),y-11.66+jj*9.35)
            n.post(0,0,.09,2.54,.327,'ivory',20)
            n.hoop(0,0,.427,2.416,.094,'copper',n=20)
            for i in range(14):
                t=T*i/14;r=(1.85 if i%2 else 1.12)
                n.herb(r*cos(t),r*sin(t),.411,1.4+.35*cos(i*2.3),'leaf','hv_raspberry' if i%2 else None)
            n.done()
    # A bowed tester display stands in the centre, beyond the entry sightline.
    b=_I(c,'Essence | sampling island',x,y+1.42)
    b.post(0,0,G,1.77,.162,'deep_jade',28)
    b.stack(0,0,G,[(.16,1.58),(.891,1.38),(.97,1.73)],'jade',28)
    b.post(0,0,G+.971,1.804,.148,'hv_flax',28)
    b.stack(0,0,G+1.119,[(0,.681),(.55,.845),(.65,.779)],'gold',22)
    b.herb(0,0,G+1.76,1.204,'leaf','hv_raspberry',12)
    for i in range(16):
        a=T*i/16;b.jar(1.378*cos(a),1.378*sin(a),G+1.117,.274+.073*abs(sin(a*4)),['hv_amber','hv_anise','hv_fig','hv_raspberry'][i%4])
    b.done()
    # Completely separable 1:1 scale tabletop props. Staging mat and jars are not welded.
    px=x+8.3;py=y-6.53;pz=G+.864
    _spot(c,'ATOMISER',(px-.2,py-1.16,2.86),(px-.5,py+.2,1.12),197,2.34,(1,.9,.806))
    f=_prop(c,'balance','黄铜游码天平',(px-1.649,py+.162,pz),'双吊盘、三绳悬架、指针、弧形刻度窗和锁止旋钮。','量具','tabletop')
    b=_local(f,'Brass scales')
    b.cube(0,0,.027,.694,.282,.054,'darkwood');b.cube(0,0,.057,.678,.275,.01,'brass')
    b.stack(0,0,.062,[(0,.093),(.031,.101),(.058,.039),(.364,.02),(.387,.032)],'brass',14)
    b.cube(0,0,.425,.572,.027,.022,'gold')
    b.rod((0,-.023,.425),(0,-.06,.425),.028,'darkwood',12)
    b.hoop(0,0,.421,.137,.007,'brass','Y',18,5,pi,0)
    b.rod((0,-.031,.418),(.018,-.031,.543),.005,'ink',5)
    for s in (-1,1):
        b.ball(.27*s,0,.428,.012,'gold',8,3)
        b.stack(.27*s,0,.146,[(0,.061),(.036,.114),(.04,.111),(.009,.06)],'gold',20)
        for i in range(3):b.rod((.27*s,0,.419),(.27*s+.111*cos(i*T/3),.111*sin(i*T/3),.186),.0028,'brass',5)
    b.done()
    f=_prop(c,'brass-weights','黄铜砝码匣',(px-1.529,py-.394,pz),'胡桃木匣内六枚递减砝码及取物镊；最长边 32 厘米。','量具','tabletop')
    b=_local(f,'Weight set');b.cube(0,0,.021,.32,.158,.042,'wood');b.cube(0,0,.045,.312,.15,.008,'deep_jade')
    for j in range(6):
        q=.022-.002*j;u=-.119+j*.046
        b.post(u,0,.049,q,.042-j*.003,'brass',14);b.post(u,0,.091-j*.003,q*.55,.009,'gold',10)
    for s in (-1,1):b.rod((-.114,-.052,.053),(.127,-.051+s*.008,.053),.003,'brass',5)
    b.done()
    f=_prop(c,'vials','八味香原液架',(px-.608,py+.356,pz),'单列八瓶原液，编号式封签、瓶托和着色磨口塞。','陈列','tabletop')
    b=_local(f,'Oil vial caddy');b.cube(0,0,.018,.861,.177,.036,'lightwood')
    for j in range(8):
        u=(j-3.5)*.096
        b.jar(u,-.008,.036,.127,['hv_amber','hv_fig','hv_peacock','hv_claret'][j%4])
        b.ball(u,-.007,.168,.017,'gold',8,4)
    for s in (-1,1):
        b.cube(s*.422,0,.064,.017,.185,.128,'wood');b.cube(0,s*.084,.074,.845,.015,.036,'brass')
    b.done()
    f=_prop(c,'scent-bottle','蔷薇香水喷瓶',(px+.321,py-.194,pz),'切面粉晶瓶体、珐琅花戳、黄铜瓶颈、弯曲气管和压气球。','器物','tabletop')
    b=_local(f,'Rose atomiser')
    b.stack(0,0,0,[(0,.057),(.019,.081),(.107,.081),(.141,.056),(.153,.023)],'hv_pink',12)
    b.stack(0,0,.005,[(0,.048),(.018,.073),(.099,.073)],'hv_raspberry',12)
    b.post(0,0,.149,.024,.039,'brass',16);b.post(0,0,.185,.017,.014,'gold',16)
    b.rod((0,0,.177),(-.054,0,.177),.008,'brass',12,.005)
    b.liner([(.014,0,.18),(.052,0,.201),(.094,-.013,.17),(.108,-.034,.065),(.15,-.038,.04)],.007,'hv_mulberry',6)
    b.ball(.214,-.038,.042,(.077,.043,.042),'hv_claret',16,7)
    for j in range(3):b.hoop(.213+.019*(j-1),-.038,.042,.042-.002*(j-1)**2,.0027,'copper','X',16)
    b.hoop(0,-.078,.067,.027,.0027,'gold','Y',18);b.ball(0,-.08,.068,(.018,.003,.017),'cream',12,5)
    b.done()
    f=_prop(c,'blotters','闻香试纸与托碟',(px-.474,py-.236,pz),'扇形试香纸、釉面托碟及金边，单根试纸长约 17 厘米。','耗材','tabletop')
    b=_local(f,'Blotter dish')
    b.stack(0,0,0,[(0,.107),(.018,.137),(.025,.137),(.015,.105)],'cream',24);b.hoop(0,0,.024,.136,.003,'gold',n=24,k=4)
    for j in range(7):
        a=-.6+.2*j;b.cube(-.074*sin(a),.074*cos(a)-.061,.028+j*.0013,.013,.173,.0012,'white',a)
        b.cube(-.138*sin(a),.138*cos(a)-.061,.029+j*.0013,.013,.017,.001,['hv_citrine','hv_raspberry','hv_fig'][j%3],a)
    b.done()
    f=_prop(c,'pipette','玻璃滴管与搁架',(px+.101,py+.324,pz),'两支异色胶帽玻璃滴管、滴头与白瓷搁架。','工具','tabletop')
    b=_local(f,'Transfer pipettes')
    for j in (-1,1):
        b.cube(j*.056,0,.013,.027,.148,.026,'cream')
        b.rod((-.084,j*.024,.033),(.071,j*.024,.033),.007,'hv_cloche',10)
        b.rod((-.119,j*.024,.033),(-.084,j*.024,.033),.002,'hv_glaze',8,.007)
        b.ball(.097,j*.024,.033,(.034,.014,.014),'coral' if j<0 else 'ink',12,5)
    b.done()
    f=_prop(c,'rose-caddy','玫瑰花瓣筛',(px+1.34,py+.218,pz),'交错编织浅筛、绕口藤圈与 24 片独立折边花瓣。','器物','tabletop')
    b=_local(f,'Rose petals')
    b.stack(0,0,0,[(0,.217),(.091,.27),(.093,.257),(.013,.211)],'hv_wheat',28)
    for j in range(5):b.hoop(0,0,.014+j*.017,.226+.01*j,.006,'wood',n=24,k=4)
    for j in range(24):
        r=.159*sqrt(j/24);a=j*2.399
        b.petal(r*cos(a),r*sin(a),.023+j*.00064,a+.61,.026,.073,.038,'hv_raspberry' if j%3 else 'flower',.01)
    b.done()
    f=_prop(c,'scent-notes','香氛配方手札',(px+1.187,py-.395,pz),'亚麻封面、活页纸、七行配方注记、叶片印记和镶金钢笔。','文具','tabletop')
    b=_local(f,'Notebook and fountain pen')
    b.cube(0,0,.013,.422,.281,.026,'hv_claret')
    for s in (-1,1):
        b.cube(s*.103,0,.029,.197,.268,.015,'hv_flax')
        for j in range(7):b.cube(s*.103,.089-.029*j,.037,.112+.033*cos(j),.002,.001,'slate')
    b.rod((.224,-.066,.008),(.224,.101,.008),.008,'ink',10)
    b.rod((.224,.101,.008),(.224,.119,.008),.008,'gold',8,.001)
    b.rod((.224,-.061,.014),(.224,-.009,.014),.003,'gold',6);b.done()


def _islet(c,n,x,y,rx,ry,rotation,top,m,side='sandstone',low=.025,seed=1,jitter=.095):
    """C2-like irregular shoreline profile, with authored bank and raised rim."""
    N=72
    def p(i,s,z):
        a=T*i/N;r=s*(1+jitter*(.67*cos(3*a+seed)+.38*cos(5*a-seed)+.29*sin(7*a)))
        u,v=r*rx*cos(a),r*ry*sin(a)
        return (u*cos(rotation)-v*sin(rotation),v*cos(rotation)+u*sin(rotation),z)
    b=_I(c,n,x,y)
    for j,(r0,r1,z0,z1,co) in enumerate([(1.047,1.012,low,top+.016,side),(1.012,.971,top+.016,top+.026,side),(.971,.96,top+.026,top,m)]):
        b.poly([p(i,r,z) for i in range(N) for r,z in [(r0,z0),(r1,z1)]],
               [(i*2,(i*2+2)%(2*N),(i*2+3)%(2*N),i*2+1) for i in range(N)],co)
    b.poly([(0,0,top)]+[p(i,.96,top) for i in range(N)],[(0,i+1,(i+1)%N+1) for i in range(N)],m)
    return b.done()
def _parasol(b,x,y,z,r,h,co):
    b.stack(x,y,z,[(0,.43),(.096,.45),(.238,.161),(.342,.114)],'stone',12)
    b.post(x,y,z+.23,.069,h-.11,'brass',10)
    for j in range(12):
        a=T*j/12
        def p(i,t):return (x+r*t*cos(i),y+r*t*sin(i),z+h-.349*r*t*t-.052*r*t)
        b.poly([p(a,0),p(a,.65),p(a+T/12,.65)],[(0,1,2)],co if j%2 else 'hv_flax')
        b.poly([p(a,.65),p(a,1),p(a+T/12,1),p(a+T/12,.65)],[(0,1,2,3)],co if j%2 else 'hv_flax')
        b.liner([p(a,0),p(a,.65),p(a,1)],.021,'gold',5)
    b.ball(x,y,z+h+.067,.1,'brass',8,3)
def _jump():
    x,y=-588,-218
    c=_a('pip-hills','果壳弹跳丘 · 软垫乐野','experience',x,y,'三组错落果形软坡、分色弹跳面、遮阳休息角、换鞋柜、送风机和引导图标。')
    root=_datum(c,'Three soft garden hills rise and settle independently in a subtle illustrative pulse.')
    _run(c,x-4,-181,x-4,-202,7.9,.181)
    _islet(c,'Soft play | changing court',x-1.22,y+16.6,18.55,7.17,.097,.204,'limestone',seed=23)
    for i,(u,v,rx,ry,rot,co,tone,h) in enumerate([
            (-1.4,-2.5,12.54,9.42,-.16,'hv_raspberry','hv_apricot',2.82),
            (-24.64,3.96,7.21,9.6,.53,'hv_anise','leaf_light',1.84),
            (22.47,-9.73,7.47,9.47,-.72,'hv_citrine','hv_apricot',2.12)]):
        _islet(c,'Fruit orchard | flecked fall mat',x+u,y+v,rx+1.75,ry+1.75,rot,.234+i*.003,'hv_quartz','hv_wheat',.041,i+1,.04)
        b=_I(c,'Cushion | inflatable fruit %d'%i,u,v,.239)
        def p(k,j):
            t=k/14;a=T*j/64;rr=cos(t*pi*.5)*.967
            u1=rx*rr*cos(a);v1=ry*rr*sin(a)
            return (u1*cos(rot)-v1*sin(rot),u1*sin(rot)+v1*cos(rot),h*sin(t*pi*.5)**.87*(1-.061*cos(8*a)*rr**1.2))
        for j in range(64):
            for k in range(13):
                b.poly([p(k,j),p(k,j+1),p(k+1,j+1),p(k+1,j)],[(0,1,2,3)],co if (j//8)%2 else tone)
            b.poly([p(13,j),p(13,j+1),(0,0,h)],[(0,1,2)],'hv_flax')
            if j%8==0:b.liner([p(k,j) for k in range(14)],.027,'hv_quartz',5)
        o=b.done();o.parent=root
        _f(o,'scale',2,[1+.046*sin(T*(4+i)*t+i*.62) for t in _t(120)])
    for i,(u,v) in enumerate([(-21,-16),(16.9,9.4),(25.2,8.16)]):
        _islet(c,'Waiting | circular rest pad',x+u,y+v,4.81,4.53,.19,.221,'ivory',seed=12+i)
        b=_I(c,'Waiting | garden parasol and seat',x+u,y+v)
        _parasol(b,0,0,.222,4.39,4.47,['hv_raspberry','hv_citrine','hv_peacock'][i])
        b.post(0,0,.23,.76,.675,'wood',18)
        b.post(0,0,.91,.94,.09,'hv_flax',18)
        for j in range(5):
            a=T*j/5;b.stool(1.526*cos(a),1.526*sin(a),.222,.54,'jade')
        b.done()
    for side in (-1,1):
        u=x-3.67+side*5.53
        b=_I(c,'Cloak bench | open cubbies',u,y+17.48,.204)
        b.cube(0,-.252,.793,3.16,.058,1.561,'jade')
        for j in range(7):b.cube((j-3)*.514,0,.79,.043,.533,1.58,'wood')
        for j in range(5):b.cube(0,0,.044+j*.377,3.18,.561,.056,'lightwood')
        for j in range(6):
            b.cube((j-2.5)*.514,.304,1.552,.177,.045,.074,'brass')
            if j%2:
                for i in (-1,1):b.ball((j-2.5)*.514+.091*i,0,.504,(.082,.167,.066),'hv_raspberry' if j==1 else 'hv_peacock',9,4)
        b.post(-side*1.677,0,0,.081,3.28,'jade',10)
        b.ball(-side*1.677,0,3.3,.22,'light',10,5)
        b.done()
        bench('FL | changing seat',u,y+19.013,.204,c)
    _sign(c,'P I P    H I L L S',x-3.67,y+17.48,3.027,8.19,1)
    _grove(c,-556,-209,11.56,16.67,9,152)
    _grove(c,-614,-241,13.27,9.12,6,479)
    box('FL | Utility pad',(x+5.47,y-15.75,.031),(.947,.881,.062),'stone',c,.012)
    f=_prop(c,'blower','软丘送风机',(x+5.47,y-15.75,.062),'弯接风管、网罩、叶轮、橡胶脚和侧置开关盒。','设备')
    b=_local(f,'Turf blower')
    for s in (-1,1):b.cube(s*.197,0,.042,.085,.49,.084,'rubber')
    b.cube(0,0,.109,.613,.56,.06,'jade')
    b.rod((0,-.225,.438),(0,.27,.438),.318,'hv_citrine',22)
    b.rod((0,-.238,.438),(0,-.226,.438),.275,'ink',22)
    for i in range(6):
        a=T*i/6;b.ball(.157*cos(a),-.246,.438+.157*sin(a),(.092,.01,.054),'slate',9,4)
        b.rod((0,-.263,.438),(.259*cos(a),-.263,.438+.259*sin(a)),.007,'brass',5)
    for j in range(4):b.hoop(0,-.264,.438,.063*(j+1),.005,'gold','Y',18,4)
    b.cube(.337,0,.432,.114,.243,.179,'jade');b.ball(.341,-.131,.44,.03,'red',7,4)
    b.liner([(0,.23,.465),(0,.54,.464),(-.18,1.01,.233),(-.498,1.92,.16),(-1,3.2,.161),(-1.69,4.86,.19)],.133,'rubber',10)
    b.done()
    f=_prop(c,'water-break','休息台饮水壶组',(x+16.9+.479,y+9.4,1.0),'带扶手的保温壶、壶嘴、带盖水杯和软把手；圆托盘。','器物','tabletop')
    b=_I(f,'Break | insulated flask',x+16.9,y+9.4,1.0);b.post(.479,0,0,.32,.027,'darkwood',20)
    b.stack(.42,0,.027,[(0,.085),(.252,.094),(.307,.068),(.336,.063)],'hv_peacock',16)
    b.post(.42,0,.363,.066,.032,'brass',16)
    b.liner([(.478,0,.313),(.531,0,.331),(.57,0,.3),(.579,0,.133),(.497,0,.103)],.016,'wood',6)
    b.rod((.367,0,.296),(.301,0,.34),.023,'brass',8,.014)
    for j in (-1,1):
        b.stack(.57,.127*j,.027,[(0,.048),(.106,.053),(.113,.051)],'cream',12)
        b.post(.57,.127*j,.14,.054,.012,'gold',12)
        b.hoop(.623,.127*j,.087,.032,.006,'wood','Y',14,5)
    b.done()


def _flow(points,per=12):
    """Open cardinal centreline for paths, microgreens and stream banks."""
    pts=[Vector(p) for p in points];pp=[2*pts[0]-pts[1]]+pts+[2*pts[-1]-pts[-2]];out=[]
    for j in range(len(pts)-1):
        a,b,c,d=pp[j:j+4]
        for i in range(per):
            t=i/per
            out.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
    out.append(pts[-1])
    return [(p,(out[min(len(out)-1,i+1)]-out[max(i-1,0)]).normalized()) for i,p in enumerate(out)]
def _golf_lane(c,datum,x,y,index,pp):
    data=_flow(pp);b=_I(c,'Links | hole %02d'%index,x,y)
    def k(j,r,z):
        p,q=data[j];return (p.x-q.y*r,p.y+q.x*r,z)
    for w,z,m in [(2.51,.232,'sandstone'),(2.15,.247,'hv_blade'),(1.436,.27,'grass')]:
        b.poly([k(j,r,z) for j in range(len(data)) for r in (-w,w)],
               [(2*i,2*i+2,2*i+3,2*i+1) for i in range(len(data)-1)],m)
    for j in (-1,1):
        b.liner([k(i,j*1.62,.311) for i in range(len(data))],.164,'lightwood',7)
        b.liner([k(i,j*2.17,.256) for i in range(len(data))],.077,'ivory',6)
    p,q=data[-1];qang=atan2(q.y,q.x)
    # The green is annular, not a dark disk painted on an unbroken solid.
    p=p+q*1.642
    def ringp(i,r,z):return (p.x+cos(T*i/48+qang)*r,p.y+sin(T*i/48+qang)*r,z)
    for r0,z0,r1,z1,m in [(.112,.142,.112,.283,'cream'),(.112,.283,.149,.283,'ivory'),(.149,.283,2.23,.283,'grass'),(2.23,.283,2.44,.29,'hv_blade')]:
        b.poly([ringp(i,r,z) for i in range(48) for r,z in [(r0,z0),(r1,z1)]],[(i*2,i*2+1,(i*2+3)%96,(i*2+2)%96) for i in range(48)],m)
    b.post(p.x,p.y,.126,.113,.016,'ink',16)
    b.liner([ringp(j,2.412,.346) for j in range(-17,18)],.121,'lightwood',7)
    b.post(p.x,p.y,.139,.021,1.59,'cream',7,.014)
    b.ball(p.x,p.y,1.732,.049,'gold',8,4)
    b.poly([(p.x,p.y,1.691),(p.x-.601,p.y+.072,1.474),(p.x,p.y,1.264)],[(0,1,2)],'hv_raspberry' if index%2 else 'hv_citrine')
    p0,q0=data[0];a0=atan2(q0.y,q0.x)
    b.cube(*k(1,0,.286),.73,2.35,.031,'deep_jade',a0)
    b.ball(*k(1,0,.337),.034,'cream',8,4)
    u,v,_=k(0,2.16,.1)
    b.post(u,v,.2,.046,1.14,'wood',8)
    b.rod((u,v+.042,1.355),(u,v-.042,1.355),.287,'deep_jade',20)
    b.hoop(u,v-.05,1.355,.257,.018,'brass','Y',20,5)
    label('FL | Hole number',('I','II','III','IV','V','VI')[index-1],(x+u,y+v-.059,1.354),.287,'cream',c)
    # Six physically different obstacles; none is a wall spanning the lane.
    m=len(data)//2;u,v,_=k(m,0,.25);a=atan2(data[m][1].y,data[m][1].x)
    if index==1:
        for s in (-1,1):
            b.cube(*k(m,s*1.092,.663),1.01,.742,.786,'ivory',a)
            b.cube(*k(m,s*1.092,1.014),1.141,.819,.128,'brass',a)
        b.liner([k(m,1.112*cos(j*pi/18),1.06+sin(j*pi/18)*.69) for j in range(19)],.283,'jade',8)
        b.blossom(u,v,1.978,.521,'hv_raspberry')
    elif index==2:
        for j in range(4):
            px,py,_=k(m-7+5*j,.807*(-1)**j,.25)
            b.post(px,py,.269,.279,.539,'hv_flax',10,.195)
            b.post(px,py,.814,.542,.217,'hv_raspberry',14,.326)
            b.ball(px,py,1.016,(.364,.364,.173),'hv_apricot',9,4)
    elif index==3:
        for s in (-1,1):
            b.cube(*k(m+4*s,.686*s,.476),1.87,.231,.41,'jade',a+.55*s)
            b.cube(*k(m+4*s,.686*s,.706),1.91,.271,.055,'brass',a+.55*s)
    elif index==4:
        for j in range(3):
            b.liner([k(m+4*(j-1),1.4*cos(t*pi/16),.27+1.36*sin(t*pi/16)) for t in range(17)],.097,['hv_raspberry','hv_citrine','jade'][j])
    elif index==5:
        px,py,_=k(m,1.149,.27)
        b.post(px,py,.27,.514,2.61,'cream',10,.38)
        b.post(px,py,2.87,.614,.806,'hv_claret',10,.04)
        b.rod((px,py,2.22),(px,py-.692,2.22),.077,'brass')
        rotor=_I(c,'Putt | wind rotor',px,py-.707,2.22)
        for i in range(4):
            t=i*T/4
            def pt(r,s):return (r*cos(t)-s*sin(t),0,r*sin(t)+s*cos(t))
            rotor.rod((0,0,0),pt(1.694,0),.032,'wood')
            rotor.poly([pt(.369,0),pt(1.612,0),pt(1.548,.398),pt(.432,.219)],[(0,1,2,3)],'hv_raspberry' if i%2 else 'hv_wheat')
        rotor.ball(0,-.04,0,.172,'brass',10,5)
        o=rotor.done();o.parent=datum;_f(o,'rotation_euler',1,[T*2*t for t in _t(36)])
    else:
        for r,rr in [(0,.412),(-1.143,.288),(1.143,.288)]:
            px,py,_=k(m,r,.296)
            b.post(px,py,.273,rr,.336,'lightwood',14)
            b.ball(px,py,.623,(rr*1.06,rr*1.06,rr*.297),'hv_citrine' if r else 'jade',10,5)
    b.done()

def _putt():
    x,y=-776,-294
    c=_a('putt','六瓣山涧 · 花谷迷你高尔夫','experience',x,y,'六条独立曲线球道围绕莲池。配真实杯口、发球垫、球旗、编号、轮障、蘑菇绕桩与三重拱圈。')
    datum=_datum(c,'Clockwise wind rotor at hole 5; the axis remains fixed to its tower.')
    _islet(c,'Garden links | meadow',x,y,35.87,34.61,-.4,.121,'grass_dark','grass',.022,67,.039)
    _islet(c,'Lakeside trail | ribbon',x,y-1,19.7,19.93,.35,.145,'sandstone','ivory',.084,2,.146)
    _islet(c,'Garden links | lily pond',x-2.54,y-1.36,14.14,11.39,.85,.327,'water','limestone',.114,8,.118)
    b=_I(c,'Links | little koi lilies',x-2.54,y-1.36)
    for i in range(29):
        a=i*2.3999;r=8.116-2.614*cos(i*1.12);xx=r*cos(a);yy=r*.721*sin(a)
        b.post(xx,yy,.331,.443+.26*abs(sin(a)),.041,'leaf' if i%2 else 'hv_anise',11)
        if i%3==0:b.blossom(xx,yy,.38,.318,'hv_quartz',7)
    b.done()
    for i,p in enumerate([
      [(-7,26),(-14,25),(-18,19),(-23,17),(-26,12)],
      [(-28,5),(-26,-1),(-28,-7),(-24,-14)],
      [(-19,-19),(-13,-24),(-8,-23.4),(-.5,-27)],
      [(7,-25),(12,-21),(18,-20),(22.5,-16)],
      [(25,-9),(27,-3),(24,2),(23,8)],
      [(20,15),(17.31,19),(13,20.51),(10.84,23.71),(8.1,22.54)]
    ]):_golf_lane(c,datum,x,y,i+1,p)
    _run(c,x,-249,x,y+16,7.04,.181)
    for s in (-1,1):
        for j in range(4):
            q=s*27.76+(j%2)*5.34
            tree('FL | poplar',x+q,y+(-30 if j<2 else 28)+(j%2)*5,.01,6+j,c,j)
    for u,v,a in [(10,-9,-2.24),(-17,6,.8),(4,14,.35)]:
        b=_I(c,'Fairway | seat and sunshade',x+u,y+v)
        _parasol(b,0,0,.15,2.23,3.22,'hv_claret');b.done()
        bench('FL | cool rest',x+u+1.29*sin(a),y+v-1.29*cos(a),.18,c,a)
    # Club counter and detachable equipment.
    b=_I(c,'Links | club desk',x-6.91,y+32.04,.13)
    b.cube(0,0,.52,5.64,1.755,1.04,'deep_jade');b.cube(0,0,1.11,5.86,1.914,.146,'lightwood')
    for s in (-1,1):b.post(s*2.657,0,1.14,.088,2.154,'brass',9)
    b.done()
    b=K(c,'ROOF_Putt | kiosk cap',x-6.91,y+32.04)
    b.cube(0,0,3.24,6.68,2.77,.225,'jade');b.done()
    _sign(c,'S I X    L E A V E S',x-6.91,y+33.47,3.29,6.85,1)
    f=_prop(c,'putters','短推杆与挂架',(x-2.51,y+31.72,.181),'木制立架、五支带胶握把的迷你推杆和金属杆头。','器材')
    b=_local(f,'Putter rack')
    b.cube(0,0,.044,1.14,.481,.088,'wood')
    for s in (-1,1):b.post(s*.5,.11,.084,.026,.655,'brass',8)
    b.cube(0,.088,.723,1.09,.113,.056,'jade')
    for j in range(5):
        a=(j-2)*.191
        b.cube(a+.026,-.06,.117,.151,.045,.057,'slate')
        b.rod((a,-.06,.129),(a,.065,.897),.013,'brass',8)
        b.rod((a,.044,.739),(a,.084,.963),.021,'hv_claret' if j%2 else 'deep_jade',8)
    b.done()
    f=_prop(c,'golf-caddy','迷你高尔夫彩球筐',(x-6.2,y+32.36,1.313),'24 颗直径 43 毫米的双色练习球、鱼骨编织小球筐和弧形提把。','器材','tabletop')
    b=_local(f,'Practice ball caddy');b.post(0,0,0,.123,.013,'deep_jade',20)
    for j in range(4):b.hoop(0,0,.014+j*.037,.119+j*.006,.005,'brass',n=20,k=4)
    for j in range(15):b.rod((.119*cos(T*j/15),.119*sin(T*j/15),.006),(.137*cos(T*j/15+.21),.137*sin(T*j/15+.21),.127),.004,'brass',5)
    for j in range(2):
        for i in range(12):
            u=((i%4)-1.5)*.045;v=(i//4-1)*.045
            b.ball(u,v,.0345+j*.043,.0215,'hv_citrine' if (i+j)%2 else 'cream',10,5)
    b.hoop(0,0,.122,.137,.006,'wood','Y',18,5,pi,0);b.done()
    f=_prop(c,'scorecard','六洞记分夹与短铅笔',(x-7.41,y+32.381,1.313),'六行划线卡、弹簧夹、软木写字底板与 12 厘米铅笔。','文具','tabletop')
    b=_local(f,'Scoreboard')
    b.cube(0,0,.006,.181,.266,.012,'wood');b.cube(0,0,.013,.167,.227,.002,'white')
    for i in range(7):b.cube(0,(i-3)*.027,.0145,.141,.0013,.0008,'jade')
    for i in range(5):b.cube((i-2)*.035,.0,.0146,.0013,.163,.0007,'jade')
    b.cube(0,.113,.019,.084,.027,.014,'brass')
    b.rod((.106,.073,.006),(.106,-.048,.006),.0055,'hv_citrine',6)
    b.rod((.106,-.048,.006),(.106,-.057,.006),.0055,'ink',6,.0007)
    b.done()


def _halfpipe():
    x,y=-680,-276;theta=.431
    c=_a('crescent','弦月飞梭 · 半管旋盘','ride',x,y,'斜置双轨月弧、斜撑桁架、四组轮架和二十四席旋盘；候乘桥台、双边楼梯、侧门与观景花座。')
    c['site_heading_rad']=theta
    ground=_datum(c,'A tangent-aligned carriage follows the actual circular rail section. A nested bearing rotates 24 outward-facing seats.')
    base=_joint(c,'Crescent | site orientation',ground);base.rotation_euler.z=theta
    def world(u,v):return (x+u*cos(theta)-v*sin(theta),y+u*sin(theta)+v*cos(theta))
    r=34.5;z0=1.42;end=1.139
    def sec(a,v=0,off=0):
        return ((r-off)*sin(a),v,z0+r-(r-off)*cos(a))
    _islet(c,'Crescent | raised sculptural garden',x,y,39.54,15.8,theta,.176,'grass_dark','limestone',.036,53,.05)
    b=_I(c,'Crescent | paired ribbons')
    for side in (-1,1):
        for j,(v,off,ma) in enumerate([(2.64,0,'brass'),(2.64,-.62,'hv_claret'),(2.08,-.64,'jade')]):
            b.liner([sec(-end+end*2*i/96,v*side,off) for i in range(97)],.148 if j==0 else .183,ma,9)
        b.liner([sec(-end+end*2*i/72,side*3.12,-.517) for i in range(73)],.086,'hv_sun')
        for j in range(48):
            a=-end+end*2*j/48
            b.rod(sec(a,2.64*side),sec(a,2.64*side,-.62),.084,'ink',7)
            b.rod(sec(a,2.64*side,-.62),sec(a+end/24,2.64*side),.066,'copper',6)
            if j%2==0:
                b.rod(sec(a,side*2.09,-.64),sec(a,side*3.53,-.72),.13,'hv_claret',7)
                b.ball(*sec(a,side*3.56,-.72),.17,'light',8,4)
    for j in range(25):
        a=-end+end*2*j/24
        b.rod(sec(a,-2.74,-.64),sec(a,2.74,-.64),.14,'jade',7)
        if j%2:continue
        for s in (-1,1):
            u,v,z=sec(a,2.64*s,-.66);footY=s*(3.68+.06*z)
            b.post(u,footY,.124,.624,.322,'ivory',10,.58)
            b.rod((u,footY,.427),(u,v,z),.209,'deep_jade',8,.184)
            b.rod((u,footY,.427),(u,-v,z),.123,'copper',7)
            if j<24:
                un,vn,zn=sec(a+end/6,2.64*s,-.66)
                if max(z,zn)>2.0:
                    b.rod((u,footY,.461),(un,vn,zn),.137,'jade')
                    b.rod((un,s*(3.68+.06*zn),.461),(u,v,z),.096,'brass',6)
    for side in (-1,1):
        for v in (-2.64,2.64):
            u1,v1,z1=sec(side*end,v)
            b.rod((u1,v1,z1),sec(side*(end+.027),v),.317,'rubber',12)
        u,v,z=sec(side*end,0)
        b.rod((u,-3.76,z),(u,3.76,z),.223,'copper',10)
        for s in (-1,1):
            b.post(u,3.7*s,z,.202,3.36,'brass',12,.13)
            b.ball(u,3.7*s,z+3.61,.437,'light',12,6)
            for j in range(5):b.petal(u,3.7*s,z+.06,T*j/5,.443,1.426,2+.61*cos(j),'hv_gilt' if j%2 else 'hv_raspberry',.38)
    b.done().parent=base
    # Nested roll bearing, chassis and rail-following bogies.
    carriage=_joint(c,'Crescent | tangent carriage',base)
    ang=[.934*sin(T*2*t)*(.953+.047*cos(T*t)) for t in _t(240)]
    _keys(carriage,'location',[sec(a) for a in ang]);_f(carriage,'rotation_euler',1,[-a for a in ang])
    b=_I(c,'Crescent | chassis')
    b.cube(0,0,.864,3.742,5.884,.432,'ink')
    b.post(0,0,1.047,1.843,.328,'copper',24,1.62)
    for s in (-1,1):
        for t in (-1,1):
            b.rod((s*1.331,t*2.303,.462),(s*1.331,t*2.972,.462),.316,'rubber',16)
            b.rod((s*1.331,t*2.93,.462),(s*1.331,t*3.02,.462),.19,'brass',12)
            b.cube(s*1.331,t*2.119,.629,.643,.188,.527,'jade')
    b.done().parent=carriage
    disk=_joint(c,'Crescent | independent axial bearing',carriage)
    _f(disk,'rotation_euler',2,[T*3*t+.18*sin(T*4*t) for t in _t(120)])
    b=_I(c,'Crescent | petal rim')
    b.stack(0,0,0,[(1.267,2.076),(1.38,5.12),(1.482,6.732),(1.84,6.821),(1.98,6.594)],'deep_jade',48)
    b.hoop(0,0,1.845,6.82,.117,'brass',n=64)
    for j in range(24):
        a=j*T/24
        b.ball(6.82*cos(a),6.82*sin(a),1.652,.136,'light',8,4)
        b.petal(0,0,2.014,a,.532,6.32,.018,'hv_apricot' if j%2 else 'hv_claret')
    b.stack(0,0,2.05,[(0,2.18),(.383,2.051),(1.183,.765),(1.63,.89),(1.948,.569)],'copper',24)
    b.ball(0,0,4.13,(.72,.72,.819),'hv_sun',14,6)
    for j in range(8):
        a=j*T/8;b.petal(0,0,3.051,a,.613,2.375,1.424,'hv_raspberry' if j%2 else 'hv_citrine',-.57)
    b.done().parent=disk
    for k in range(24):
        a=k*T/24
        b=_I(c,'Crescent | seat %02d'%k,5.428*cos(a),5.428*sin(a),1.98)
        m=('hv_raspberry','hv_wheat','hv_apricot','cream')[k//3%4]
        b.cube(0,0,.4,.665,.744,.792,'jade')
        b.cube(.083,0,.847,.742,.842,.161,m)
        b.cube(-.329,0,1.222,.17,.846,1.134,m)
        b.ball(-.297,0,1.819,(.126,.303,.184),'hv_claret',10,5)
        for s in (-1,1):
            b.rod((-.338,s*.414,.839),(-.338,s*.414,1.615),.037,'ink',8)
            b.liner([(-.332,s*.372,1.556),(.038,s*.387,1.657),(.286,s*.379,1.522),(.381,s*.328,1.186)],.051,'rubber',7)
        b.rod((.374,-.345,1.186),(.374,.345,1.186),.047,'gold')
        b.cube(.627,0,.205,.334,.743,.09,'slate')
        o=b.done();o.parent=disk;o.rotation_euler.z=a
    b=_I(c,'Crescent | landing and stepped access')
    deck=z0+1.98
    b.cube(0,10.81,deck-.195,15.683,6.982,.39,'ivory')
    for s in (-1,1):
        for v in (7.64,13.835):
            b.post(s*6.83,v,.129,.286,deck-.423,'jade',12)
            b.post(s*6.83,v,.12,.473,.46,'limestone',12)
        for v in (8.63,12.89):
            b.rod((s*7.743,v,deck+1.121),(s*15.424,v,1.35),.059,'brass',8)
        for i in range(20):
            u=7.84+.378*(i+.5)
            hh=deck-(i+1)*(deck-.204)/20
            b.cube(s*u,10.76,hh/2,.379,4.213,hh,'sandstone')
            b.cube(s*u,10.76,hh+.009,.379,4.214,.018,'ivory')
            if i%4==0:
                for v in (8.63,12.89):b.post(s*u,v,hh,.042,1.21,'jade',7)
        for v in (7.63,13.945):
            b.post(s*7.13,v,deck,.124,3.18,'deep_jade',10)
    for u in range(-7,8):
        for v in (7.372,14.07):
            if abs(u)<3 and v<8:continue
            b.post(u,v,deck,.041,1.165,'jade',7)
            if u<7 and not (u==-3 and v<8):b.rod((u,v,deck+1.13),(u+1,v,deck+1.13),.054,'brass',7)
    b.done().parent=base
    b=K(c,'ROOF_Crescent | open shade')
    for j in range(16):
        u=(j-8)*.991
        b.poly([(u,7.156,6.62),(u+.991,7.156,6.62),(u+.991,10.782,7.79),(u,10.782,7.79)],[(0,1,2,3)],'jade' if j%2 else 'cream')
        b.poly([(u,10.782,7.79),(u+.991,10.782,7.79),(u+.991,14.437,6.62),(u,14.437,6.62)],[(0,1,2,3)],'jade' if j%2 else 'cream')
    for v in (7.156,14.437):b.rod((-7.99,v,6.62),(7.99,v,6.62),.112,'brass',8)
    b.done().parent=base
    for side,(x1,y1) in zip((-1,1),[(-715,-236),(-670,-228)]):
        p=world(15.9*side,10.74)
        _run(c,*p,x1,y1,4.614,.186 if side==1 else .184)
        _islet(c,'Landing | service court',*p,4.15,3.811,theta,.195,'limestone')
    _islet(c,'Crescent | test chair court',x+5.42,y+28.35,5.12,3.48,.45,.198,'sandstone',jitter=.03)
    f=_prop(c,'seat-sample','试坐椅',(x+7.726,y+28.31,.198),'一比一试坐展示，弧形软包、双肩压杆、定位手柄和防滑脚垫。','设备')
    b=_local(f,'Test seat')
    b.cube(0,0,.044,1.15,1.459,.088,'rubber')
    b.cube(0,-.116,.348,.71,.556,.542,'jade')
    b.cube(0,-.067,.624,.77,.685,.146,'hv_raspberry')
    b.cube(0,-.38,1.059,.76,.164,1.062,'hv_claret')
    for s in (-1,1):
        b.liner([(s*.312,-.383,1.267),(s*.312,-.124,1.432),(s*.327,.203,1.197),(s*.32,.264,.903)],.048,'ink',8)
    b.rod((-.33,.27,.908),(.33,.27,.908),.046,'rubber')
    b.cube(0,.471,.123,.761,.362,.086,'slate')
    b.done()


def _letter(b,u,v,z,w,d,ink='hv_raspberry',a=0):
    b.cube(u,v,z+.002,w,d,.004,'hv_flax',a)
    def f(p,q):return (u+p*w*cos(a)-q*d*sin(a),v+p*w*sin(a)+q*d*cos(a),z+.005)
    b.poly([f(-.5,.5),f(0,-.035),f(.5,.5)],[(0,1,2)],'hv_quartz')
    b.post(u,v,z+.005,.074*w,.0023,ink,10)
    for t in (-1,1):b.rod(f(t*.48,-.47),f(t*.068,-.036),.0014,'sandstone',5)
def _mailbike(c,x,y,z):
    f=_prop(c,'mail-cycle','花房投递车',(x,y,z),'双轮邮务单车，辐条、花鼓、车架、刹柄、踏板、包裹架、藤筐和信封。','器材')
    b=_local(f,'Couriers bicycle')
    for xx in (-.582,.567):
        b.hoop(xx,0,.338,.309,.029,'rubber','Y',36,7)
        b.hoop(xx,0,.338,.285,.014,'cream','Y',36,5)
        b.rod((xx,-.056,.338),(xx,.056,.338),.034,'brass',10)
        for k in range(16):
            a=T*k/16
            b.rod((xx,(-1)**k*.045,.338),(xx+.282*cos(a),0,.338+.282*sin(a)),.003,'slate',5)
    for side in (-1,1):
        b.rod((.567,side*.048,.338),(.416,side*.036,.829),.014,'jade')
        b.rod((-.582,side*.051,.338),(-.106,side*.038,.295),.015,'jade')
        b.rod((-.582,side*.051,.338),(-.256,side*.023,.799),.014,'jade')
        b.rod((-.582,side*.05,.338),(-.677,side*.123,.708),.01,'wood')
        b.rod((-.083,side*.019,.276),(-.238,side*.184,.005),.007,'ink')
    for a,q in [((-.112,0,.278),(.439,0,.731)),((-.112,0,.278),(-.264,0,.868)),((-.229,0,.744),(.419,0,.788))]:b.rod(a,q,.023,'hv_peacock',10)
    b.liner([(.428,0,.777),(.398,0,.917),(.461,0,.957)],.018,'brass')
    b.rod((.461,-.257,.957),(.461,.257,.957),.016,'brass')
    for side in (-1,1):b.rod((.461,side*.217,.957),(.378,side*.311,.946),.023,'darkwood',8)
    b.ball(-.254,0,.872,(.135,.092,.039),'wood',12,5)
    b.hoop(-.112,0,.279,.094,.013,'copper','Y',16)
    for side in (-1,1):
        b.rod((-.112,side*.029,.279),(-.112,side*.058,.279+side*.152),.011,'brass')
        b.cube(-.112,.116*side,.279+side*.152,.072,.11,.028,'ink')
    b.cube(-.639,0,.731,.43,.311,.041,'wood');b.cube(-.635,0,.861,.396,.292,.218,'hv_claret')
    b.cube(-.635,0,.972,.414,.32,.032,'hv_russet')
    for side in (-1,1):b.cube(-.639+.127*side,0,.976,.03,.323,.043,'brass')
    b.post(.646,0,.72,.154,.087,'wood',16,.189)
    for j in range(6):b.hoop(.646,0,.808+j*.024,.19+.003*j,.011,'lightwood',n=16,k=4)
    for j in range(4):_letter(b,.644,0,.871+j*.014,.215,.141,'coral',.15*j)
    b.done()
def _post():
    x,y=-582,-292
    c=_a('post','鸢尾邮政局 · 压花邮戳','experience',x,y,'西式小邮局、山墙时钟、手写明信片长桌、分拣箱、烫金柜台、旋转卡片架、邮筒和自行车。')
    _entry(c,x,y-11,'N',5.62,(x-1.27,y-8.41,1.84),(x+1.67,y+4.32,1.43))
    _atelier_shell(c,x,y,31.32,22,'LETTER','I R I S   M A I L','hv_russet',5.98,True)
    _islet(c,'Forecourt | post plaza',x+2.76,y-15.21,19.53,8.36,-.061,.166,'ivory','stone',.006,21,.049)
    _run(c,x,y-13.51,x,y-23.34,7.46,.184)
    b=K(c,'ROOF_Letter | enameled clock',x-7.83,y-11.241,7.82)
    b.rod((0,.287,0),(0,-.277,0),1.964,'deep_jade',32)
    b.rod((0,-.282,0),(0,-.318,0),1.745,'hv_flax',32)
    b.hoop(0,-.341,0,1.782,.072,'brass','Y',40)
    for i in range(12):
        a=T*i/12
        b.rod((1.423*cos(a),-.363,1.423*sin(a)),(1.615*cos(a),-.363,1.615*sin(a)),.047,'ink')
    b.rod((0,-.371,0),(.83,-.371,.558),.069,'jade')
    b.rod((0,-.412,0),(-.647,-.412,1.206),.05,'jade')
    b.ball(0,-.416,0,.142,'brass',12,5);b.done()
    # Real head-height workstations, no obstructing backdrop box.
    for i in range(5):
        b=_I(c,'Mail pigeonholes | bank %d'%i,x+(i-2)*4.56,y+9.86)
        b.cube(0,.37,1.77,4.44,.116,3.082,'deep_jade')
        b.cube(0,0,.646,4.433,.905,.842,'wood');b.cube(0,-.067,3.294,4.53,.867,.132,'brass')
        for j in range(9):b.cube((j-4)*.547,-.017,2.161,.041,.763,2.25,'lightwood')
        for j in range(7):b.cube(0,-.02,1.062+j*.365,4.47,.795,.041,'lightwood')
        for j in range(8):
            for k in range(6):
                u=(j-3.5)*.547
                b.cube(u,-.451,1.057+k*.365,.142,.028,.057,'brass')
                if (j*7+k+i*4)%3:
                    h=.069+((i+j*2+k)%5)*.044
                    b.cube(u,-.149,1.085+k*.365+h*.5,.388,.341,h,'hv_quartz' if k%3==1 else 'cream')
                    b.cube(u,-.15,1.084+k*.365+h,.064,.344,.008,'hv_raspberry' if j%2 else 'hv_anise')
        b.done()
    b=_I(c,'Counter | postal scales and transaction windows',x,y+5.91)
    b.cube(0,0,.768,18.249,1.08,1.086,'jade');b.cube(0,-.046,1.363,18.526,1.307,.112,'wood')
    for j in range(5):
        u=(j-2)*3.486
        b.cube(u,-.55,.782,3.37,.073,.841,'lightwood');b.cube(u,-.59,.782,3.24,.028,.733,'deep_jade')
        b.rod((u,-.621,.781),(u,-.646,.781),.194,'brass',6)
        b.post(u,0,1.412,.169,.133,'jade',16)
        b.cube(u,0,1.567,.41,.327,.056,'brass')
        for i in range(4):_letter(b,u+1.14-.033*i,-.127,1.421+i*.009,.25,.158,'red',.163*i)
    b.done()
    for s in (-1,1):
        for v in (-4.23,1.39):
            u=x+s*8.38
            b=_I(c,'Public writing table',u,y+v)
            b.table(0,0,G,5.43,1.598,.826,'lightwood')
            for i in range(4):
                xx=(i-1.5)*1.257;b.stool(xx,-1.182,G,.515,'hv_claret')
                if s<0 and v<0:continue
                b.cube(xx,-.201,G+.832,.946,.667,.012,'hv_anise')
                for j in range(3):_letter(b,xx-.211+.06*j,-.223+.023*j,G+.839+.009*j,.241,.139,'hv_claret',.28*j)
                b.rod((xx+.187,-.208,G+.85),(xx+.238,-.066,G+.85),.007,'slate',7)
                b.post(xx+.309,.122,G+.837,.031,.068,'ink',12)
            for k in (-1,1):
                b.post(k*2.013,.467,G+.825,.103,.026,'copper',12)
                b.liner([(k*2.013,.467,1.075),(k*2.013,.467,1.562),(k*2.013,.214,1.617)],.016,'brass')
                b.post(k*2.013,.214,1.469,.183,.147,'deep_jade',14,.07)
                b.ball(k*2.013,.214,1.467,(.073,.073,.051),'light',10,5)
            b.done()
    datum=_datum(c,'Spinning handmade postcard display at the north-west reading booth.')
    for s in (-1,1):
        b=_I(c,'Postcard turnstile | rack footing',x+s*12.83,y-7.33)
        b.post(0,0,G,.41,.125,'wood',16,.326)
        b.post(0,0,G+.122,.055,2.166,'brass',9);b.done()
        b=_I(c,'Postcard turnstile | four faces',s*12.83,-7.33)
        for side in range(4):
            a=T*side/4
            b.cube(.346*cos(a),.346*sin(a),1.456,.073,.675,1.711,'jade',a)
            for i in range(4):
                z=.892+i*.396
                b.cube(.418*cos(a),.418*sin(a),z-.123,.186,.751,.072,'brass',a)
                for j in (-1,1):
                    u=.397*cos(a)-j*.17*sin(a);v=.397*sin(a)+j*.17*cos(a)
                    b.cube(u,v,z,.022,.289,.227,'cream',a)
                    b.cube(u+.013*cos(a),v+.013*sin(a),z+.013,.011,.241,.161,['hv_raspberry','hv_anise','hv_citrine','hv_sky'][(i+j+side)%4],a)
                    b.ball(u+.023*cos(a),v+.023*sin(a),z,.039,'gold',7,3)
        b.ball(0,0,2.382,.149,'gold',12,5)
        o=b.done();o.parent=datum;_f(o,'rotation_euler',2,[T*s*t for t in _t(40)])
    xx,yy,zz=x-8.38,y-4.23,G+.826
    _spot(c,'STAMPS',(xx,yy-1.05,2.73),(xx,yy,1.14),127,2.4)
    f=_prop(c,'flower-press','便携压花器',(xx-1.394,yy-.042,zz),'上下榉木压板、衬纸、四角螺杆、蝶形螺母和金色花纹。','工具','tabletop')
    b=_local(f,'Petal press')
    for h in (.018,.129):b.cube(0,0,h,.447,.327,.036,'wood')
    for i in range(8):b.cube(.004*sin(i*1.69),0,.041+i*.009,.393,.275,.008,'cream' if i%2 else 'lightwood')
    for s in (-1,1):
        for t in (-1,1):
            u=s*.184;v=t*.123
            b.post(u,v,.012,.007,.183,'brass',8)
            b.post(u,v,.147,.018,.012,'gold',10)
            for q in (-1,1):b.rod((u,v,.159),(u+.023*q,v,.178),.006,'brass')
    for i in range(6):b.petal(0,0,.151,i*T/6,.016,.087,.004,'gold')
    b.done()
    f=_prop(c,'sealing-set','邮戳及印泥盒',(xx-.449,yy-.24,zz),'两个木柄黄铜日戳、敞开的印泥盒和嵌线金属盖。','文具','tabletop')
    b=_local(f,'Rubber hand stamps')
    for i in (-1,1):
        b.stack(i*.056,0,0,[(0,.033),(.017,.034),(.031,.014)],'gold',16)
        b.stack(i*.056,0,.03,[(0,.018),(.042,.014),(.069,.03),(.082,.026),(.089,.01)],'hv_russet' if i<0 else 'ink',12)
    b.cube(0,.132,.013,.194,.126,.026,'ink');b.cube(0,.132,.028,.184,.116,.007,'hv_claret')
    b.cube(0,.195,.067,.194,.011,.112,'brass');b.done()
    f=_prop(c,'letters','手写花笺与羽毛笔',(xx+.781,yy-.179,zz),'叠放的封蜡信封、羽毛笔、墨水瓶、邮票和花笺。','文具','tabletop')
    b=_local(f,'Violet correspondence')
    for j in range(4):_letter(b,j*.024,0,j*.008,.291,.174,'red',.14*j)
    b.jar(.243,.119,0,.103,'hv_peacock','brass')
    b.rod((.24,.119,.084),(.342,.158,.341),.003,'wood',7)
    for j in range(11):
        a=j/10
        for s in (-1,1):b.rod((.285+.053*a,.133+.023*a,.19+.137*a),(.286+.055*a+s*.025*sin(a*pi),.138+.021*a,.218+.127*a),.004,'cream' if s>0 else 'hv_raspberry',5)
    b.done()
    f=_prop(c,'sack','邮差挎包',(xx+1.708,yy-.107,zz),'皮革翻盖、背带、黄铜搭扣、口袋和封口线，包宽 36 厘米。','穿戴','tabletop')
    b=_local(f,'Leather mail bag')
    b.cube(0,0,.126,.36,.141,.252,'hv_russet');b.cube(0,-.074,.178,.353,.022,.157,'wood')
    for s in (-1,1):
        b.cube(s*.091,-.086,.126,.032,.019,.158,'darkwood');b.cube(s*.091,-.1,.126,.038,.011,.045,'brass')
    b.liner([(.181*cos(pi*i/18),.012,.129+.29*sin(pi*i/18)) for i in range(19)],.012,'darkwood',6)
    b.done()
    f=_prop(c,'postbox','花信圆筒邮筒',(x+4.23,y-15.5,.166),'圆筒邮筒、凸檐、深色投递口、取件细门和时间牌。','陈设')
    b=_local(f,'Enamel postbox')
    b.stack(0,0,0,[(0,.389),(.089,.402),(.19,.32)],'deep_jade',26)
    b.stack(0,0,.19,[(0,.313),(1.065,.313),(1.154,.389),(1.224,.39),(1.307,.218),(1.339,.069)],'hv_claret',26)
    for h in (.26,1.22,1.376):b.hoop(0,0,h,.316 if h<1.3 else .384,.017,'gold',n=26)
    b.cube(0,-.313,1.084,.394,.117,.105,'brass');b.cube(0,-.379,1.084,.334,.024,.063,'ink')
    b.cube(0,-.304,.836,.216,.081,.222,'hv_flax')
    for j in range(4):b.cube(0,-.349,.793+.026*j,.143,.007,.006,'ink')
    b.cube(0,-.294,.501,.255,.08,.286,'hv_russet');b.ball(.078,-.343,.523,.025,'brass',8,4)
    b.done()
    _mailbike(c,x-6.571,y-16.91,.166)
    for s in (-1,1):
        _grove(c,x+s*24.67,y+7.18,8.38,20.28,7,166+s)
        _herbbank(c,x+s*10.32,y-13.071,9.32,1.87,86+s,'hv_fig')
        b=_I(c,'Letter plaza | rest arbor',x+s*12.17,y-17.38,.166)
        _parasol(b,0,0,0,3,3.72,'hv_claret')
        b.done()
        bench('FL | rose garden seat',x+s*12.17,y-16.18,.17,c)


def build():
    rng.seed(72862)
    _GUEST_BANDS.clear()
    _mat()
    _road()
    _dome()
    _ascents()
    _tour()
    _apiary()
    _perfume()
    _jump()
    _putt()
    _halfpipe()
    _post()
    _finishing_table(bpy.data.collections['asset__flor-essence'],-671.7,-205.53,G+.864)
    _wetland()
    _wilding()


# Southern edge: crossing the wetland, the visitor's level stays above the lily pads.
def _heron(c,x,y,s,a):
    b=_I(c,'Lagoon | origami heron',x,y,.304)
    for sign in (-1,1):
        b.liner([(0,.111*sign*s,0),(-.153*s,.11*sign*s,.715*s),(.051*s,.111*sign*s,1.46*s)],.029*s,'brass',7)
    b.ball(0,0,s*1.518,(.713*s,.294*s,.313*s),'white',14,6)
    b.liner([(.366*s,0,1.487*s),(.624*s,0,1.655*s),(.528*s,0,1.877*s),(.222*s,0,2.226*s),
             (.191*s,0,2.453*s),(.35*s,0,2.606*s),(.52*s,0,2.685*s)],.086*s,'cream',9)
    b.ball(.579*s,0,2.669*s,(.239*s,.119*s,.131*s),'white',12,6)
    b.rod((.744*s,0,2.659*s),(1.332*s,0,2.618*s),.065*s,'hv_citrine',8,.007*s)
    for sd in (-1,1):
        b.ball(.615*s,.105*s*sd,2.718*s,.028*s,'ink',8,4)
        b.rod((.589*s,.09*s*sd,2.734*s),(.105*s,.122*s*sd,2.85*s),.031*s,'deep_jade',6,.004*s)
        for i in range(7):
            top=(.315*s,sd*s*.109,1.78*s)
            q=[top,(s*(-.886-.224*i/6),sd*s*(.235-.15*i/6),s*(1.292+i*.065)),(s*(-.221+.046*i),sd*s*.309,s*(1.396+i*.047))]
            b.poly(q,[(0,1,2)],'ivory' if i%2 else 'white')
            b.rod(top,q[1],.0072*s,'brass',5)
    o=b.done();o.rotation_euler.z=a

def _wetland():
    x,y=-682,-315.8
    c=_a('lotus-moor','白羽湿地 · 莲心栈道','experience',x,y,'青鹭剪影、睡莲花带、湿生芦苇和弧形观鸟栈道；中段有可拆双筒观景仪。')
    _islet(c,'Wetland | reflecting pool',x,y,39.98,15.76,.201,.306,'water','grass_dark',.012,18,.117)
    line=_flow([(-735,-318),(-722,-316),(-705,-319),(-691,-323),(-676,-319),(-658,-313.1),(-643,-313),(-632,-317)],24)
    _GUEST_BANDS.append(([(p.x,p.y) for p,q in line],3.6))
    L=len(line)-1
    def w(i):return 2.43+1.983*math.exp(-((i/L-.501)*8.9)**2)
    def h(i):return .21+.707*min(1,i/25,(L-i)/25)
    def left(i,dx,dz=0):
        p,q=line[i]
        return (p.x-q.y*dx,p.y+q.x*dx,h(i)+dz)
    b=_I(c,'Wetland | jointed timber crossing')
    for j in range(L):
        top=[left(j,-w(j)),left(j+1,-w(j+1)),left(j+1,w(j+1)),left(j,w(j))]
        low=[(px,py,pz-.131) for px,py,pz in top]
        b.poly(top+low,[(0,1,2,3),(7,6,5,4),(4,5,1,0),(5,6,2,1),(6,7,3,2),(7,4,0,3)],
               'lightwood' if j%8 else 'wood')
        b.rod(left(j,-w(j),-.004),left(j,w(j),-.004),.012,'wood',5)
    for s in (-1,1):
        for j in range(12,L-10,4):
            u,v,z=left(j,s*(w(j)-.09))
            b.post(u,v,.02,.071,z+1.07,'deep_jade',8)
            b.post(u,v,z+1.08,.123,.079,'brass',8)
            if (j-12)%16==0:
                b.ball(u,v,z+1.225,.119,'light',8,4)
                b.post(u,v,.021,.198,z-.086,'wood',10)
        for z in (.493,1.061):
            b.liner([left(j,s*(w(j)-.09),z) for j in range(12,L-11)],.057 if z>1 else .043,'brass' if z>1 else 'jade')
    b.done()
    idx=L//2+1
    pos=left(idx,w(idx)-1.082);q=line[idx][1]
    f=_prop(c,'birdscope','湿地双筒望远镜',pos,'落地观鸟镜、水平盘、可见镜片、双目橡胶圈、手柄和指示铜牌。','器材')
    b=_local(f,'Wetland | field binoculars')
    b.stack(0,0,0,[(0,.194),(.058,.221),(.171,.113),(.237,.079),(.975,.061),(1.017,.104),(1.112,.111)],'deep_jade',18)
    b.post(0,0,1.109,.162,.049,'gold',18)
    b.post(0,0,1.16,.136,.069,'jade',18)
    for sd in (-1,1):
        b.cube(sd*.172,0,1.342,.041,.12,.31,'brass')
        b.rod((sd*.084,-.171,1.476),(sd*.097,.246,1.497),.063,'deep_jade',16,.085)
        b.rod((sd*.097,.234,1.497),(sd*.097,.258,1.499),.088,'brass',16)
        b.rod((sd*.097,.256,1.499),(sd*.097,.266,1.499),.073,'glass',16)
        b.rod((sd*.082,-.216,1.476),(sd*.082,-.166,1.476),.049,'rubber',14,.059)
        b.rod((sd*.082,-.224,1.476),(sd*.082,-.216,1.476),.031,'glass',14)
        b.rod((sd*.208,.061,1.478),(sd*.208,-.246,1.306),.023,'darkwood')
    b.rod((-.218,.061,1.478),(.218,.061,1.478),.03,'brass',12)
    b.cube(0,-.084,1.006,.117,.042,.081,'brass')
    b.cube(0,-.107,1.006,.084,.007,.039,'ink');b.done().rotation_euler.z=atan2(q.y,q.x)
    # Arcs of floating blossoms and folded-brass-footed herons, away from the walk.
    for i,(u,v,s,a) in enumerate([(-13.5,3.5,1.45,-.759),(-9.3,5.11,.84,2.71),(-7.21,3.17,.96,-1.83),(14.86,10.75,.85,-2.27),(17.112,10.13,1.26,-1.414)]):
        _heron(c,x+u,y+v,s,a)
    b=_I(c,'Wetland | scattered lily drifts',x,y);rr=Random(18188)
    lilies=[]
    for j in range(204):
        a=rr.uniform(0,T);r=sqrt(rr.uniform(.08,.95))
        u=32.24*r*cos(a);v=11.211*r*sin(a)+u*.158;r0=rr.uniform(.38,1.039)
        if any(hypot(p.x-(x+u),p.y-(y+v))<w(i)+r0 for i,(p,q) in enumerate(line)):continue
        if any(hypot(u-p,v-q)<r0+sr+.09 for p,q,sr in lilies):continue
        lilies.append((u,v,r0));b.post(u,v,.316,r0,.043,'hv_anise' if j%2 else 'leaf',10)
        if j%3==0:
            b.blossom(u,v,.368,r0*.613,'hv_raspberry' if j%2 else 'hv_flax',7)
    b.done()
    b=_I(c,'Wetland | reed rushes',x,y)
    for j in range(42):
        a=j*2.398;u=34.52*cos(a);v=13.61*sin(a)+u*.155
        if min(hypot(p.x-(x+u),p.y-(y+v)) for p,q in line)<4.12:continue
        for i in range(10):
            x0=u+rr.uniform(-1,1);y0=v+rr.uniform(-.93,.93);z=rr.uniform(1.1,2.47)
            b.petal(x0,y0,.048,2.37*i,.142,.951,z*.66,'hv_blade' if i%2 else 'leaf_light',.32)
            if i%3==0:
                b.rod((x0,y0,.027),(x0+.041,y0,z),.026,'jade',5)
                b.ball(x0+.041,y0,z,(.075,.071,.284),'hv_russet',6,4)
    b.done()
    c['camera_xyz']=list(left(L//2-4,.3,1.66));c['look_at']=[x-13.5,y+3.5,2.1]


def _wilding():
    """Free-form groves are clipped against actual sampled walkway centrelines and
    the authored clear zones of each venue. Only the botanical collection owns them."""
    c=_a('bosquets','花信谷 · 海棠与杉林','scenery',-675,-195,'沿真实弯道分布的层状花木、穗状杉林、石楠地被、绣球与海棠花丛；保留门厅、桥头及车道净空。')
    solids=set()
    def mark(u,v,r):
        x0=int(u-r)-1;x1=int(u+r)+1;y0=int(v-r)-1;y1=int(v+r)+1;rr=r*r
        for a in range(x0,x1+1):
            for q in range(y0,y1+1):
                if (a-u)**2+(q-v)**2<=rr:solids.add((a,q))
    def ellipse(u,v,w,d,a=0,rect=False):
        ct,st=cos(a),sin(a);lim=int(max(w,d)*1.414)+2
        for xx in range(int(u)-lim,int(u)+lim+1):
            for yy in range(int(v)-lim,int(v)+lim+1):
                q=(xx-u)*ct+(yy-v)*st;p=(yy-v)*ct-(xx-u)*st
                if ((abs(q)<w and abs(p)<d) if rect else (q/w)**2+(p/d)**2<1):solids.add((xx,yy))
    for pts,w in _GUEST_BANDS:
        for (ax,ay),(bx,by) in zip(pts,pts[1:]):
            n=max(1,round(hypot(bx-ax,by-ay)/1.39))
            for j in range(n+1):
                t=j/n;mark(ax+(bx-ax)*t,ay+(by-ay)*t,w+.61)
    for u,v,w,d,a in [
        (-767,-120,37.82,42.81,0),(-693.24,-139.36,13,13,0),(-656.85,-131.22,13,13,0),
        (-680.32,-99.6,13,13,0),(-586,-119,28.66,36.15,0),(-775,-216,39.36,23,0),
        (-589,-200,18.14,8.8,.073),(-589.4,-220.5,15.31,12,-.16),(-612.64,-214.04,10.02,12.27,.53),
        (-565.53,-227.73,10.49,12.32,-.72),(-609,-234,5.51,5.51,0),(-568,-209,10.9,5.8,0),
        (-776,-294,32.07,33.28,-.4),(-680,-276,39.6,11.3,.431),(-694,-267,11.75,9,.431),
        (-671,-247,7.88,5.01,.405),(-580,-308,21.85,10.6,-.1),(-682,-315.8,44.62,17.05,.19)]:
        ellipse(u,v,w,d,a)
    for u,v,w,d,a in [
        (-767,-120,7.9,45.45,0),(-675,-165,11.8,5.5,0),(-586,-162,16.08,5.6,0),
        (-586,-145,19.5,10,0),(-586,-91,18,10,0),(-680,-199,23.5,16.33,0),
        (-775,-216,8.3,20.1,0),(-582,-292,17.35,13,0),(-586,-235,9,2.5,0),
        (-781,-262,7.17,3.24,0),(-684.53,-266.2,17.74,5,.431),
        (-675,-54,9,13,0),(-755,-54,8.1,19,0),(-600,-54,8.1,19,0),
        (-530,-180,17.14,6.4,0),(-825,-180,16.45,6.6,0)]:
        ellipse(u,v,w,d,a,True)
    # Existing street furniture, work props and manually placed trees are also obstacles.
    for col in list(zone(ZONE).children):
        if col.get('kind')=='prop':mark(col['anchor_x'],col['anchor_y'],2.05)
        for obj in col.objects:
            name=obj.name
            if 'trunk' in name or 'lantern post' in name or 'lamp post' in name:mark(obj.location.x,obj.location.y,2.7)
            elif 'shaded beds' in name:
                we=max(v.co.x for v in obj.data.vertices);de=max(v.co.y for v in obj.data.vertices)
                ellipse(obj.location.x,obj.location.y,we+.23,de+.23,0,True)
            elif 'Basil | round' in name:mark(obj.location.x,obj.location.y,3.34)
    def free(x,y,r):
        if not (-822.3+r<x<-532-r and -337.8+r<y<-57.232-r):return False
        return all((round(x+r*cos(a)),round(y+r*sin(a))) not in solids for a in [j*T/8 for j in range(8)]) and (round(x),round(y)) not in solids
    rr=Random(335449);n=0;ns=0
    # Lofted tree silhouettes are edited by small grove; no thousands of tiny objects.
    for group in range(26):
        b=_I(c,'Wild orchard | grove %02d'%group)
        for i in range(178):
            if n>370:break
            u=rr.uniform(-819,-534);v=rr.uniform(-337,-58)
            h=rr.uniform(5.14,12.31);species=rr.randrange(11)
            radius=h*(.147 if species<4 else .248)
            if not free(u,v,radius+.7):continue
            mark(u,v,radius*.66+.113);n+=1
            b.post(u,v,.026,h*.032,h*.488,'wood',7,h*.018)
            if species<4:
                tint=['deep_jade','hv_anise','jade','grass_dark'][species]
                for j in range(3):
                    b.post(u,v,h*(.24+.176*j),radius*(1-.174*j),h*(.367+.018*j),tint if j!=1 else 'leaf',9,.056*radius)
            else:
                hue=['leaf','hv_anise','grass_dark','leaf_light','leaf','flower','leaf_light'][species-4]
                for j in range(3):
                    a=j*T/3+2.398*u
                    u1=u+.365*radius*cos(a);v1=v+.365*radius*sin(a);z=(.61+.043*j)*h
                    b.rod((u,v,.344*h),(u1,v1,z),.016*h,'wood',6,.064)
                    b.ball(u1,v1,z,(radius*.762,radius*.737,h*.237),hue,7,4)
                b.ball(u,v,h*.834,(radius*.672,radius*.67,h*.196),hue,7,4)
            if rr.random()<.73:b.ball(u,v,.3,(radius,radius*.69,.713),rr.choice(['grass','grass_dark','leaf']),7,4,floor=.018)
        b.done()
    # Lower plantings are small enough to line the drive without covering signs.
    for bend in range(24):
        b=_I(c,'Wild orchard | peony group %02d'%bend)
        for i in range(293):
            if ns>=593:break
            u=rr.uniform(-819,-534);v=rr.uniform(-337,-58);r=rr.uniform(.62,1.873)
            if not free(u,v,r+.2):continue
            mark(u,v,r*.57);ns+=1
            m=rr.choice(['hv_raspberry','hv_wheat','flower','hv_quartz','hv_fig','hv_citrine'])
            for j in range(3):
                a=j*T/3+rr.uniform(-.41,.41);k=rr.uniform(.249,.5)*r
                dx=u+k*cos(a);dy=v+k*sin(a);h=r*rr.uniform(.427,.791)
                b.ball(dx,dy,.31*h,(.623*r,.571*r,.715*h),['leaf','grass_dark','hv_anise'][j],6,3,floor=.013)
                if j==1:
                    b.blossom(dx,dy,h*.876,.352*r,m,5)
        b.done()
    c['grove_trees']=n;c['low_plant_clusters']=ns


def _finishing_table(c,x,y,z):
    # Detail tier: the tiny artwork remains controlled geometry, not a pasted texture.
    f=_prop(c,'rose-stems','蔷薇瓶插',(x+.736,y+.363,z),'单株口釉面瓶、三枝渐开的重瓣蔷薇、叶脉和瓶颈金线。','陈列','tabletop')
    b=_local(f,'Garden roses | crackle-glaze vase')
    b.stack(0,0,0,[(0,.073),(.014,.094),(.042,.104),(.129,.109),(.167,.084),
                   (.209,.037),(.246,.033),(.259,.044),(.268,.041),(.266,.032),(.178,.025)],'jade',24)
    for h,r in [(.015,.094),(.168,.084),(.243,.034),(.265,.041)]:b.hoop(0,0,h,r,.0037,'brass',n=24,k=5)
    for j in range(12):
        a=T*j/12
        b.liner([(.095*cos(a),.095*sin(a),.021),(.108*cos(a),.108*sin(a),.055),
                 (.111*cos(a),.111*sin(a),.121),(.081*cos(a),.081*sin(a),.173)],.00161,'hv_wheat',5)
    b.done()
    for i,(u,v,h,r,m) in enumerate([(-.133,-.075,.523,.107,'hv_raspberry'),(.064,.038,.644,.116,'hv_quartz'),(.167,-.063,.455,.081,'flower')]):
        b=_local(f,'Garden roses | stem %d'%i)
        a=T*i/3;xx=.011*cos(a);yy=.011*sin(a)
        b.liner([(xx,yy,.181),(xx,yy,.261),(u*.53,v*.49,.271+.377*(h-.268)),(u,v,h)],.005,'hv_blade',6)
        for j in range(3):
            t=.4+.185*j
            b.petal(u*t,v*t,.261+t*(h-.261),a+j*2.2,.031,.126,.051,'hv_blade' if j%2 else 'hv_anise',.02)
        for k in range(3):
            count=10-2*k
            rr=r*(1-.23*k)
            for j in range(count):
                a=T*j/count+k*.518+i
                b.petal(u,v,h+.019*k,a,.327*rr,rr,r*(.36+.103*k+.157*sin(j*2.31)),m if j%3 else 'hv_apricot' if i==1 else 'flower',.018)
        b.ball(u,v,h+r*.714,(.267*r,.249*r,.34*r),m,12,6)
        b.done()
    f=_prop(c,'adjustable-lamp','黄铜折臂台灯',(x-1.328,y+.566,z),'双连杆、铜轴、瓷制拨钮、下照型珐琅灯罩、球泡及底盘。','灯具','tabletop')
    b=_local(f,'Spring-balanced table lamp | foot')
    b.stack(0,0,0,[(0,.109),(.009,.132),(.024,.134),(.045,.092),(.057,.042),(.114,.027)],'deep_jade',24)
    b.hoop(0,0,.024,.133,.004,'gold',n=24)
    b.ball(.062,-.054,.051,(.014,.012,.019),'cream',9,4)
    points=[(0,0,.098),(-.19,.002,.472),(.087,-.057,.695)]
    for j,pt in enumerate(points):
        u,v,h=pt
        b.rod((u,v-.033,h),(u,v+.035,h),.029,'brass',12)
        b.rod((u,v-.04,h),(u,v-.035,h),.014,'ink',10)
        if not j:continue
        for s in (-1,1):
            b.rod((u,v+s*.023,h),(points[j-1][0],points[j-1][1]+s*.023,points[j-1][2]),.01,'gold',8)
    b.liner([points[-1],(.138,-.056,.735),(.218,-.094,.713),(.218,-.106,.681)],.014,'copper',8)
    b.done()
    b=_local(f,'Spring-balanced table lamp | green porcelain shade')
    b.stack(.218,-.106,.508,[(0,.157),(.012,.16),(.018,.147),(.084,.112),(.123,.066),(.146,.037),(.183,.031)],'deep_jade',24)
    b.hoop(.218,-.106,.518,.158,.006,'brass',n=26)
    b.ball(.218,-.106,.512,(.056,.056,.064),'light',12,6)
    b.post(.218,-.106,.683,.034,.013,'gold',12)
    b.done()
    _spot(c,'DESK',(x-1.112,y+.449,z+.451),(x-1.2,y+.02,z+.021),3.5,.319,(1,.74,.39))
    # A floral marquetry frame and engraving on the counter; all clear of the props.
    b=_I(c,'Essence | inlaid measure and floral corners',x,y,z)
    for s in (-1,1):
        b.cube(0,s*.784,.00092,5.04,.011,.0018,'brass')
        b.cube(s*2.509,0,.00092,.011,1.587,.0018,'brass')
        for t in (-1,1):
            cx=2.337*s;cy=.606*t
            for j in range(7):
                a=T*j/7
                b.poly([(cx,cy,.0014),(cx+.066*cos(a)-.019*sin(a),cy+.066*sin(a)+.019*cos(a),.0014),
                        (cx+.124*cos(a),cy+.124*sin(a),.0014),(cx+.066*cos(a)+.019*sin(a),cy+.066*sin(a)-.019*cos(a),.0014)],[(3,2,1,0)],'hv_wheat')
            b.post(cx,cy,.0009,.022,.0012,'brass',12)
    for j in range(151):
        b.cube((j-75)*.026,-.763+.016*(j%10==0),.00081,.0027,.047 if j%10==0 else .024,.0015,'hv_flax' if j%5==0 else 'brass')
    b.done()
    f=bpy.data.collections['asset__flor-prop-scent-bottle']
    b=_local(f,'Rose atomiser | guilloche and fluted edges')
    for j in range(12):
        a=T*j/12
        b.rod((.081*cos(a),.081*sin(a),.022),(.081*cos(a),.081*sin(a),.105),.00068,'gold',5)
    for j in range(6):
        a=T*j/6
        b.rod((0,-.0836,.067),(.013*cos(a),-.0836,.067+.013*sin(a)),.00152,'hv_claret',5)
    b.hoop(0,0,.153,.025,.0026,'brass',n=16)
    b.done()
    f=bpy.data.collections['asset__flor-prop-balance']
    b=_local(f,'Instrument | engraved arc')
    for j in range(15):
        a=pi*j/14
        b.rod((.121*cos(a),-.004,.421+.121*sin(a)),(.137*cos(a),-.004,.421+.137*sin(a)),.00187,'ink',5)
    b.done()

