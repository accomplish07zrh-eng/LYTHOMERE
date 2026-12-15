"""The Meridian Walk / 璃境 · 昼夜长廊.

Original metre-scale architectural kit for the central park. No imports of stock
meshes or paid APIs. Each material part of each assembly remains editable; repeated
modules share mesh data, including the 48 cabins and all the clock-gate lanterns.
Plan coordinates: east = +X; north = +Y; datum at garden grade, entrance faces -Y.
"""
from park_common import *
from math import sqrt, atan2
from random import Random

T=2*pi
Z=.17

def _asset(slug,title,kind,x,y,desc):
    return asset('central-spine',slug,title,kind,(x,y,0),desc)

def _xy(x,y,r,a,z=0):
    return x+r*cos(a),y+r*sin(a),z

def _angles(n,d=0):
    return (d+i*T/n for i in range(n))

class _Part:
    """Accumulate indexed shell details per finish; instance as linked data."""
    def __init__(self):
        self.d={};self.parts=None
    def raw(self,m,v,f,s=False):
        vs,fs,ss=self.d.setdefault(m,([],[],[])); b=len(vs)
        vs.extend(v)
        for p in f:
            fs.append(tuple(i+b for i in p))
        if s:ss.extend(range(len(fs)-len(f),len(fs)))
    def put(self,c,name,xyz=(0,0,0),rot=0):
        if self.parts is None:
            self.parts=[]
            for m,(v,f,s) in self.d.items():
                n=name+' | '+m
                o=mesh(n,v,f,c,m,xyz);o.rotation_euler[2]=rot
                for idx in s:o.data.polygons[idx].use_smooth=True
                self.parts.append((m,o.data))
            self.d={}
        else:
            for m,me in self.parts:link(name+' | '+m,me,c,xyz,(0,0,rot))
    def B(self,m,x,y,z,w,d,h,a=0):
        ca=cos(a);sa=sin(a)
        v=[(x+i*w*ca/2-j*d*sa/2,y+i*w*sa/2+j*d*ca/2,z+k*h/2)
           for k in [-1,1] for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        self.raw(m,v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    def prof(self,m,x,y,pr,n=24,a=0,ys=1,smooth=False,caps=True):
        # Revolved contiguous contour from the bottom up; base and cap close.
        v=[(x+r*cos(t),y+r*sin(t)*ys,z) for z,r in pr for t in _angles(n,a)]
        k=len(pr)-1
        f=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(k) for i in range(n)]
        if caps:f+=[tuple(reversed(range(n))),tuple(range(n*k,n*k+n))]
        self.raw(m,v,f,smooth)
    def annulus(self,m,pr,n=64):
        # Closed contour revolved about +Z; no duplicate seam vertices or fan caps.
        vertices=[(r*cos(t),r*sin(t),z) for z,r in pr for t in _angles(n)]
        corners=len(pr)
        self.raw(m,vertices,[(j*n+i,j*n+(i+1)%n,((j+1)%corners)*n+(i+1)%n,((j+1)%corners)*n+i)
                             for j in range(corners) for i in range(n)])
    def C(self,m,x,y,z,r,h,n=20,r2=None,a=0,ys=1):
        self.prof(m,x,y,[(z-h/2,r),(z+h/2,r if r2 is None else r2)],n,a,ys)
    def orb(self,m,x,y,z,r,ry=None,rz=None,n=10,rings=5):
        """Faceted at the silhouette; smoothly shaded between points."""
        ry=r if ry is None else ry;rz=r if rz is None else rz
        v=[(x,y,z-rz)]
        for j in range(1,rings):
            t=pi*j/rings
            v.extend((x+r*sin(t)*cos(b),y+ry*sin(t)*sin(b),z-rz*cos(t)) for b in _angles(n))
        top=len(v);v.append((x,y,z+rz))
        f=[(0,1+(i+1)%n,1+i) for i in range(n)]
        for j in range(rings-2):
            k=1+n*j;f.extend((k+i,k+(i+1)%n,k+n+(i+1)%n,k+n+i) for i in range(n))
        f.extend((top,top-n+i,top-n+(i+1)%n) for i in range(n))
        self.raw(m,v,f,True)
    def pipe(self,m,pts,r,n=6,loop=False,axis=None):
        pts=[Vector(p) for p in pts];L=len(pts)
        if L<2:return
        vs=[];last=None
        for i,p in enumerate(pts):
            v=pts[(i+1)%L if loop else min(i+1,L-1)]-pts[(i-1)%L if loop else max(i-1,0)]
            if v.length<1e-6:return
            v.normalize()
            ref=Vector(axis) if axis is not None else last
            if ref is None or abs(v.dot(ref))>.9999:
                ref=Vector((1,0,0) if abs(v.x)<.8 else (0,1,0))
            U=(ref-ref.dot(v)*v).normalized();V=v.cross(U);last=U
            vs.extend(tuple(p+r*(cos(t)*U+sin(t)*V)) for t in _angles(n))
        f=[]
        for i in range(L if loop else L-1):
            a=i*n;b=(i+1)%L*n
            f.extend((a+j,a+(j+1)%n,b+(j+1)%n,b+j) for j in range(n))
        if not loop:f+=[tuple(reversed(range(n))),tuple(range(n*L-n,n*L))]
        self.raw(m,vs,f,True)
    def P(self,m,p,q,r,n=7):
        self.pipe(m,[p,q],r,n)
    def R(self,m,x,y,z,r,g,n=48,plane='Z',ys=1):
        if plane=='Y':pts=[(x+r*cos(t),y,z+r*ys*sin(t)) for t in _angles(n)];axis=(0,1,0)
        elif plane=='X':pts=[(x,y+r*cos(t),z+r*ys*sin(t)) for t in _angles(n)];axis=(1,0,0)
        else:pts=[(x+r*cos(t),y+r*ys*sin(t),z) for t in _angles(n)];axis=(0,0,1)
        self.pipe(m,pts,g,6,True,axis)
    def strip(self,m,paths,closed=False):
        # Cross sections in sweep order. One quad per adjacent pair.
        n=len(paths);k=len(paths[0])
        self.raw(m,[p for row in paths for p in row],[(i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+j+1,i*k+j+1) for i in range(n if closed else n-1) for j in range(k-1)])
    def arc(self,m,x,y,z,r,w,a,b,n=32,ys=1):
        self.strip(m,[[(x+(r+d)*cos(t),y+(r+d)*ys*sin(t),z) for d in (w/2,-w/2)] for t in [a+(b-a)*i/n for i in range(n+1)]])
    def roof(self,m,x,y,rings):
        v=[(x+i*w/2,y+j*d/2,z) for z,w,d in rings for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        f=[(4*l+i,4*l+(i+1)%4,4*l+(i+1)%4+4,4*l+i+4) for l in range(len(rings)-1) for i in range(4)]
        f+=[(3,2,1,0),tuple(range(len(v)-4,len(v)))]
        self.raw(m,v,f)
    def arch(self,m,x,y,z,rx,rz,w,d,n=24):
        # Free-standing arch rib with reveal, flat endpoints sitting on the piers.
        v=[]
        for i in range(n+1):
            t=pi*i/n
            v.extend((x+(rx+rad)*cos(t),y+sy*d/2,z+(rz+rad)*sin(t))
                     for rad,sy in [(0,-1),(w,-1),(w,1),(0,1)])
        f=[(4*i+j,4*i+j+4,4*i+4+(j+1)%4,4*i+(j+1)%4) for i in range(n) for j in range(4)]
        f+=[(0,1,2,3),(4*n+3,4*n+2,4*n+1,4*n)]
        self.raw(m,v,[tuple(reversed(face)) for face in f])
    def star(self,m,x,y,z,r,pts=8,phase=0,plane='Z',ratio=.35,depth=.12):
        vv=[]
        for i in range(pts*2):
            t=phase+pi*i/pts;R=r*(ratio if i%2 else (1 if i%4==0 else .76))
            if plane=='Z':vv.append((x+R*cos(t),y+R*sin(t),z))
            else:vv.append((x+R*cos(t),y,z+R*sin(t)))
        n=len(vv);vv.extend([(x,y,z+depth),(x,y,z-depth)] if plane=='Z' else [(x,y-depth,z),(x,y+depth,z)])
        self.raw(m,vv,[(i,(i+1)%n,n) for i in range(n)]+[((i+1)%n,i,n+1) for i in range(n)])

def _crown(p,x,y,z,r,h,m='deep_jade',N=12):
    """Patinated copper lantern roof, raised seams, ridge jewel, turned finial."""
    levels=[(z-.15,r*.88),(z,r),(z+h*.08,r*.98),(z+h*.27,r*.80),
            (z+h*.48,r*.52),(z+h*.62,r*.27),(z+h*.8,r*.115)]
    p.prof(m,x,y,levels,N)
    for a in _angles(N):
        p.pipe('brass',[_xy(x,y,b,a,q) for q,b in levels[1:]],max(.045,r*.014),5)
    p.R('copper',x,y,z,r,.045+r*.02,N)
    p.prof('brass',x,y,[(z+h*.79,r*.15),(z+h*.84,r*.125),(z+h*.88,r*.05),(z+h*1.095,r*.012)],10)
    p.orb('gold',x,y,z+h*.88,r*.088,n=10,rings=6)

def _col(p,x,y,z,h,r=.38,m='cream'):
    p.C('stone',x,y,z+.14,r*1.5,.28,10)
    p.prof(m,x,y,[(z+.2,1.35*r),(z+.55,1.35*r),(z+.72,r),(z+h*.84,r*.82),
                  (z+h*.90,1.02*r),(z+h-.17,r*1.40),(z+h,r*1.40)],10)
    p.C('brass',x,y,z+.59,r*1.38,.095,10)
    p.C('brass',x,y,z+h-.2,r*1.44,.11,10)

def _clock(p,x,y,z,r):
    """A sculpted, readable 10:10 clock with minute studs and two hands."""
    p.P('ink',(x,y+.25,z),(x,y-.18,z),r*1.08,48)
    p.P('cream',(x,y-.18,z),(x,y-.23,z),r,48)
    p.R('gold',x,y-.26,z,r,.072*r,48,'Y')
    p.R('copper',x,y-.257,z,.73*r,.016*r,48,'Y')
    for j,t in enumerate(_angles(60)):
        p.P('ink' if j%5==0 else 'copper',(x+r*(.74 if j%5==0 else .86)*cos(t),y-.26,z+r*(.74 if j%5==0 else .86)*sin(t)),(x+r*.932*cos(t),y-.26,z+r*.932*sin(t)),r*(.028 if j%5==0 else .008),5)
    for a,k in [(pi*5/6,.58),(pi/6,.79)]:
        p.P('deep_jade',(x-.14*r*cos(a),y-.31,z-.14*r*sin(a)),(x+k*r*cos(a),y-.31,z+k*r*sin(a)),.035*r,8)
    p.orb('brass',x,y-.37,z,.09*r)

def _plant(p,x,y,z,s,v=0):
    p.prof('sandstone',x,y,[(z,s*.49),(z+s*.63,s*.64),(z+s*.76,s*.71)],10)
    p.C('jade',x,y,z+.78*s,s*.69,.085*s,10)
    for a in _angles(6):
        xx,yy,_=_xy(x,y,.385*s,a)
        p.orb('leaf_light' if v!=2 else 'leaf',xx,yy,z+s,s*.36,s*.34,s*.32,n=6,rings=3)
        p.orb(['rose','peach','lavender'][v%3],xx,yy,z+1.22*s,s*.21,s*.21,s*.18,n=6,rings=3)
    p.orb('flower',x,y,z+1.23*s,.325*s,.32*s,.29*s,n=7,rings=4)

def _lamp(p,x,y,z,h=5):
    p.prof('ink',x,y,[(z,.34),(z+.2,.34),(z+.78,.22),(z+.9,.12),(z+h-.65,.09),(z+h-.55,.38)],8)
    p.C('brass',x,y,z+.8,.25,.095,8)
    p.prof('light',x,y,[(z+h-.53,.27),(z+h-.05,.385),(z+h+.12,.33)],8)
    p.prof('copper',x,y,[(z+h+.1,.505),(z+h+.2,.43),(z+h+.51,.064)],8)
    for a in _angles(4):p.P('ink',_xy(x,y,.289,a,z+h-.55),_xy(x,y,.405,a,z+h+.11),.031,5)
    p.orb('gold',x,y,z+h+.54,.085,n=7,rings=4)

def _bench(p,x,y,z,a=0):
    """Locally faces -Y; back rest is +Y."""
    def xy(dx,dy):return x+dx*cos(a)-dy*sin(a),y+dx*sin(a)+dy*cos(a)
    for i in [-.88,.88]:
        p.B('ink',*xy(i,.0),z+.23,.145,.57,.46,a)
        p.B('ink',*xy(i,.32),z+.69,.11,.115,.77,a)
    for i in (-1,0,1):
        p.B('lightwood',*xy(0,.218*i),z+.478,2.47,.201,.09,a)
        p.B('wood',*xy(0,.31),z+.68+i*.155+.157,2.47,.105,.135,a)
    for i in (-1.08,1.08):
        p.B('ink',*xy(i,0),z+.732,.091,.605,.085,a)
        p.B('ink',*xy(i,-.21),z+.601,.087,.087,.22,a)

def _guard(p,pts,h=1.12,r=.055):
    for H,m in [(.33,'jade'),(h,'brass')]:
        p.pipe(m,[(x,y,z+H) for x,y,z in pts],r,6)
    for x,y,z in pts:
        p.C('deep_jade',x,y,z+h/2,r*1.44,h,7)
        p.C('gold',x,y,z+h,r*1.66,.098,7)

def _rosette(p,x,y,z,r,a=0):
    p.arc('sandstone',x,y,z,r*.91,r*.15,0,T,64)
    p.arc('jade',x,y,z+.002,r*.78,r*.018,0,T,64)
    p.star('navy',x,y,z+.012,r*.81,8,a,depth=.009)
    p.star('cream',x,y,z+.025,r*.71,8,a,ratio=.245,depth=.01)
    p.star('copper',x,y,z+.038,r*.51,8,a,ratio=.28,depth=.01)
    p.C('deep_jade',x,y,z+.05,r*.13,.015,12)

def _table(p,x,y,z,a=0,cloth='ivory',setmeal=True):
    p.C('ink',x,y,z+.05,.34,.10,10);p.C('brass',x,y,z+.415,.069,.75,8)
    p.C('wood',x,y,z+.8,.73,.08,18);p.C(cloth,x,y,z+.852,.72,.039,18)
    for j,t in enumerate([a,a+pi]):
        u,v,_=_xy(x,y,1.07,t)
        for i in (-1,1):
            p.B('ink',u+i*.205*sin(t),v-i*.205*cos(t),z+.226,.44,.065,.45,t)
        p.B('wood',u,v,z+.466,.53,.57,.07,t)
        p.B('coral' if cloth=='cream' else 'jade',u+.247*cos(t),v+.247*sin(t),z+.732,.08,.55,.54,t)
        if setmeal:
            jx,jy,_=_xy(x,y,.44,t)
            p.C('white',jx,jy,z+.891,.166,.033,12);p.C('peach',jx,jy,z+.961,.09,.12,10,.1)
            p.C('darkwood',jx,jy,z+1.024,.083,.012,10)
    if setmeal:
        p.C('teal',x,y,z+.99,.11,.28,9,.064)
        p.orb('flower',x,y,z+1.17,.146,.128,.117,8,4)

def _sign(c,text,x,y,z,size=1.0,rot=0):
    ob=label('Enamel lettering / '+text,text,(x,y,z),size,'light',c,rotation=(pi/2,0,rot))
    ob.data.space_character=1.17
    ob.data.extrude=.026;ob.data.resolution_u=4

def _entrance():
    c=_asset('meridian-gate','双晷星门','building',0,-360,
             '中央 20 米净跨，双钟楼与两侧翼廊；主入口双面可穿行，铜制星晷与拱券逐层收边。')
    c['entry_x']=0.;c['entry_y']=-360.;c['entry_z']=.171;c['entry_width']=19.82;c['entry_dir']='N'
    c['camera_xyz']=[22.,-434.,26.];c['look_at']=[0.,-360.,11.]
    p=_Part()
    # Main portal intentionally open: two flanking clock towers, not a wall.
    p.arch('limestone',0,0,7.6,10.15,7.85,2.23,5.42,42)
    for d in (-1,1):
        yy=d*2.76
        for r,g,m in [(10.18,.18,'cream'),(10.59,.10,'brass'),(11.93,.16,'brass'),(12.33,.194,'cream')]:
            p.arch(m,0,yy,7.59,r,r-2.3,g,.38,42)
        for t in _angles(56):
            if t<=pi:
                p.orb('light',11.21*cos(t),d*2.85,7.59+8.91*sin(t),.118,n=8,rings=4)
        p.B('jade',0,yy+d*.285,16.45,16.6,.71,2.34)
        for z in (15.31,17.59):p.B('brass',0,yy+d*.305,z,16.91,.79,.126)
        for sx in (-1,1):
            p.star('gold',sx*7.67,yy+d*.684,16.45,.57,4,plane='Y')
            p.P('brass',(sx*7.8,yy,16.34),(sx*10.65,yy,13.52),.146,8)
    for y in (-1.85,1.85):
        p.arch('jade',0,y,7.6,10.02,7.71,.2,.46,36)
    for d in (-1,1):
        x=13.02*d
        p.B('stone',x,0,.7,6.32,8.05,1.4)
        p.B('ivory',x,0,8.22,5.74,7.5,14.04)
        for z,w,m,h in [(1.51,6.15,'sandstone',.34),(7.51,6.34,'brass',.35),(14.55,6.33,'sandstone',.65),(14.95,7.25,'deep_jade',.26),(20.98,7.05,'cream',.62),(21.36,7.57,'copper',.244)]:
            p.B(m,x,0,z,w,w+1.41,h)
        for s in (-1,1):
            for f in (-1,1):
                _col(p,x+s*2.68,f*3.63,1.58,12.93,.376)
                p.B('jade',x+s*2.72,0,15.94,.21,7.12,1.7)
            p.B('deep_jade',x,s*3.78,8.07,2.7,.153,11.99)
            p.B('teal',x,s*3.88,8.07,1.97,.13,11.45)
            for z in (4.12,11.54):p.star('gold',x,s*3.97,z,1.32,4,pi/2,'Y',.25)
            p.B('brass',x,s*3.987,7.78,.125,.125,6.56)
        p.B('cream',x,0,18.04,5.81,7.09,5.9)
        _clock(p,x,-3.67,18.08,2.26)
        p.C('deep_jade',x,0,21.89,3.55,1.24,8,3.15,pi/8)
        _crown(p,x,0,22.24,4.59,8.88,'deep_jade',12)
        # Open secondary lanes, with a broad uninterrupted splayed cornice.
        for i in range(2):
            ax=d*(21.35+10.8*i)
            p.arch('cream',ax,0,4.65,4.83,3.29,.93,4.09)
            p.arch('gold',ax,-2.105,4.65,5.042,3.5,.13,.142)
            p.B('jade',ax,0,8.84,10.95,4.23,.53)
            p.roof('roof',ax,0,[(9.09,11.34,5.88),(9.31,11.28,5.82),(10.62,10.78,2.37)])
            p.B('brass',ax,0,10.63,10.8,2.44,.17)
            for u in (-1,1):
                bx=ax+u*2.12
                p.B('deep_jade',bx,0,.65,.69,1.91,1.06)
                p.B('brass',bx,0,1.22,.74,1.95,.14)
                p.B('mint',bx,-.45,1.33,.47,.49,.08)
        for i in (0,1):
            xx=d*(26.75+10.8*i)
            p.B('ivory',xx,0,4.51,1.7,4.67,8.92)
            for s in (-1,1):
                _col(p,xx,2.31*s,.16,8.62,.48)
            if i:_crown(p,xx,0,9.32,2.12,4.17,'teal',8)
        for x0 in (18.5,24.2,29.3,34.9):
            p.C('ink',x0*d,-2.2,6.56,.06,1.54,6)
            p.orb('light',x0*d,-2.2,5.67,.286,.286,.41,8,5)
    p.C('brass',0,0,16.3,.37,3.04)
    for d in (-1,1):
        p.R('gold',0,d*.5,20.04,3.4,.193,56,'Y')
        p.R('copper',0,d*.5,20.04,2.7,.081,48,'Y')
    p.star('gold',0,-.63,20.04,3.91,8,0,'Y',.35,.46)
    p.orb('light',0,-1.07,20.04,.64,.32,.64,16,8)
    for d in (-1,1):
        p.pipe('brass',[(d*(2.76+6.86*i/20),0,18.79-5.55*(i/20)**.68) for i in range(21)],.25,9)
        for i in range(6):
            p.P('copper',(d*(3.81+i*1.1),0,17.03-.66*i),(d*(3.81+i*1.1),0,18.62-.74*i),.12)
        for j in range(5):
            x=d*(16.95+4.85*j)
            p.orb('gold',x,0,11.02,.36,n=8,rings=4)
    p.put(c,'Open arches and clock towers',(0,-360,0))
    _sign(c,'LYTHOMERE',0,-363.44,16.48,1.78)
    _sign(c,'LYTHOMERE',0,-356.56,16.48,1.78,pi)

    c=_asset('daybreak-ticket-courts','晨光票亭','service',0,-361,'左右双列四座售票亭，带实开售票窗、票台、遮篷、窗口灯、排队栏与导视。')
    p=_Part()
    p.C('stone',0,0,.23,5.55,.43,8,a=pi/8)
    p.prof('jade',0,0,[(.4,4.57),(.72,4.56),(.85,4.21),(1.59,4.21)],8,pi/8)
    p.C('brass',0,0,1.63,4.66,.19,8,a=pi/8)
    for t in _angles(8,pi/8):
        _col(p,4.04*cos(t),4.04*sin(t),1.64,2.48,.173)
    p.B('darkwood',0,1.53,2.64,5.41,.29,2.07)
    for x in (-1,1):
        p.B('ink',x,-3.32,1.91,.76,.44,.34)
        p.B('glass',x,-3.55,1.935,.61,.045,.231)
    p.C('cream',0,0,4.24,4.74,.55,8,a=pi/8)
    _crown(p,0,0,4.49,5.42,4.98,'terra',8)
    for x in (-2,2):
        _guard(p,[(x,-4.75-2.38*i,.15) for i in range(5)])
    for x in (-3,3):_plant(p,x,-4.1,.16,.8)
    for x in (-68,-48,48,68):
        p.put(c,'Daybreak box office',(x,-361,0))
        _sign(c,'TICKETS',x,-365.409,4.265,.524)

def _cab(color):
    """Gondola local origin is the bearing centre; paired doors face south."""
    p=_Part()
    p.P('ink',(0,-2.96,0),(0,2.96,0),.136,12)
    for d in (-1,1):
        p.P('brass',(0,d*2.42,0),(0,d*2.9,0),.29,12)
        for u in (-1,1):
            p.P('copper',(0,d*.98,0),(u*.77,d*.89,-1.144),.064)
        p.P('ink',(0,d*.82,0),(0,d*.82,-.899),.073,8)
    p.prof(color,0,0,[(-4.43,.96),(-4.26,1.463),(-3.96,1.688),(-3.42,1.739)],10,0,.873)
    p.prof('glass',0,0,[(-3.43,1.734),(-2.03,1.73),(-1.691,1.56)],10,0,.873)
    for t in _angles(10):
        p.P('cream',(1.765*cos(t),1.54*sin(t),-4.05),(1.747*cos(t),1.528*sin(t),-1.81),.046,6)
        p.P('brass',(1.747*cos(t),1.528*sin(t),-1.81),(1.216*cos(t),1.06*sin(t),-1.25),.043,6)
        if cos(t)>.28 or cos(t)<-.28:
            p.orb('light',1.706*cos(t),1.489*sin(t),-3.852,.09,n=6,rings=3)
    p.prof(color,0,0,[(-1.85,1.887),(-1.632,1.883),(-1.265,1.43),(-1.038,.87),(-.976,.49)],10,0,.873)
    for z,r,g,m in [(-4.122,1.612,.079,'copper'),(-3.41,1.763,.062,'cream'),(-1.766,1.888,.074,'brass')]:
        p.R(m,0,0,z,r,g,10,ys=.873)
    for s in (-1,1):
        p.B('ink',0,s*1.454,-2.767,.049,.041,1.581)
        p.star('gold',0,s*1.45,-3.821,.311,4,0,'Y',.35,.069)
    return p

def _wheel():
    c=_asset('aurelune-celestial-wheel','浮光天轮','ride',0,213,
             '高约 136 米，48 座独立悬舱、双侧轮缘桁架、交错拉索、四组斜撑与连通登乘台。静态可编辑。')
    c['cabin_count']=48;c['wheel_bearing_radius_m']=65.0
    c['camera_xyz']=[105.,7.,53.];c['look_at']=[0.,212.,63.]
    Y=213
    hub=70.5
    p=_Part()
    for d in (-1,1):
        dy=d*2.63
        for rad,g,m in [(58.93,.329,'cream'),(61.94,.458,'ivory'),(62.63,.154,'brass'),(48.65,.162,'brass'),(31.42,.117,'copper'),(10.72,.395,'brass'),(8.911,.313,'cream')]:
            p.R(m,0,dy,0,rad,g,192 if rad>11 else 96,'Y')
        # Author a true quarter and instance it into this same editable rotor
        # mesh. This keeps even polygon rolls and sphere tessellation congruent
        # under the 90-degree visual cycle, not just the larger silhouette.
        whole=p;p=_Part()
        for i in range(24):
            t=i*T/96;u=t+T/96
            def F(r,a,y=dy):return r*cos(a),y,r*sin(a)
            p.P('jade',F(58.93,t),F(61.94,u),.112)
            p.P('teal',F(58.93,u),F(61.94,t),.112)
            p.P('brass',F(58.93,t),F(62.63,t),.161)
            p.P('cream',F(8.911,t),F(10.72,t),.096)
            p.orb('light',*F(62.48,t,dy+d*.18),.221,n=8,rings=4)
            if i%2==0:
                p.P('ivory',F(58.93,t),F(10.72,t+T/48),.169,8)
                p.P('cream',F(58.93,t),F(10.72,t-T/48),.168,8)
                p.P('brass',F(58.93,t),F(10.72,t),.094,6)
                p.P('ivory',F(61.94,t-T/96),F(65,t),.219)
                p.P('ivory',F(61.94,t+T/96),F(65,t),.219)
                p.P('teal',F(61.94,t),F(65,t),.12)
                p.orb('brass',*F(65,t),.373,n=10,rings=5)
                p.P('jade',F(58.93,t),F(58.93,t+T/96,-dy),.114)
                # Every other spoke carries a cross-tie between adjacent cabins.
                # A tie aligned to the rider pin would enter the cabin at the zenith.
                if d>0:p.P('teal',F(61.94,t+T/96),F(61.94,t+T/96,-dy),.13)
                p.P('cream',F(10.72,t),F(3.88,t+pi/4),.252,7)
            if i%4==0:
                # Lobed sun-ring between the main compression and lamp rims.
                p.pipe('gold',[F(48.63+8.68*sin(pi*k/10),t+k*T/240) for k in range(11)],.201,7)
                p.orb('light',*F(48.65,t),.362,n=8,rings=4)
                # The 24-prong inner sun couples the small hub to the new intermediate hoop.
                for sign in (-1,1):
                    p.P('brass',F(10.72,t+sign*T/96),F(20.24,t),.163,7)
                    p.P('jade',F(20.24,t),F(31.42,t+sign*T/96),.088,6)
                p.orb('gold',*F(20.24,t),.362,n=8,rings=4)
        for finish,(vs,fs,smooth) in p.d.items():
            vs1=vs
            for sector in range(4):
                base=len(whole.d[finish][1]) if finish in whole.d else 0
                whole.raw(finish,vs1,fs)
                whole.d[finish][2].extend(base+j for j in smooth)
                vs1=[(-z,y,x) for x,y,z in vs1]
        p=whole
        p.P('jade',(0,0,0),(0,d*4.07,0),5.86,48)
        p.P('brass',(0,d*4.1,0),(0,d*5.05,0),5.31,48)
        p.P('navy',(0,d*4.98,0),(0,d*5.25,0),4.45,48)
        p.star('gold',0,d*5.31,0,4.62,8,0,'Y',.46,.41)
        jewel=_Part();jewel.orb('light',0,0,0,1.32,1.32,.425,16,6)
        vs,fs,_=jewel.d['light']
        p.raw('light',[(x,d*5.69-z,y) for x,y,z in vs],fs,True)
    p.put(c,'W01 | Meridian star and tension wheel',(0,Y,hub))
    cabins=[_cab(m) for m in ('terra','teal','coral','navy')]
    for i,t in enumerate(_angles(48)):
        cabins[i%4].put(c,'W02 | Cabin %02d'%(1+i),(65*cos(t),Y,hub+65*sin(t)))
    p=_Part()
    for d in [-1,1]:
        for s in [-1,1]:
            x=s*27.8;dy=d*12.655
            p.B('stone',x,dy,1.26,7.78,6.002,2.49)
            p.B('sandstone',x,dy,2.76,6.64,5.73,.88)
            p.B('brass',x,dy,3.44,5.01,4.1,.68)
            p.P('ivory',(x,dy,3.29),(0,4.39*d,hub),1.218,12)
            p.P('cream',(x+s*2,dy,3.29),(0,4.39*d,hub),.45,8)
            p.P('jade',(x-s*2,dy,3.29),(0,4.39*d,hub),.504,8)
            for j in range(14):
                t=j/14;u=(j+1)/14
                A=((x+s*2*(-1)**j)*(1-t),dy+(4.39*d-dy)*t,3.32+(hub-3.32)*t)
                B=((x-s*2*(-1)**j)*(1-u),dy+(4.39*d-dy)*u,3.32+(hub-3.32)*u)
                p.P('copper',A,B,.178,7)
        p.P('brass',(-24.064,d*11.534,12.4),(24.064,d*11.534,12.4),.364,9)
        p.P('cream',(-23.019,d*11.21,14.85),(23.019,d*11.21,14.85),.286,8)
        for j in range(26):
            a=-23.41+j*1.801;b=a+1.801
            p.P('teal',(a,d*(11.21 if j%2 else 11.53),14.85 if j%2 else 12.41),
                (b,d*(11.53 if j%2 else 11.21),12.41 if j%2 else 14.85),.12,6)
        # Mid-height open chevron yoke. Both tension chords stay outside the swept rim.
        for sign in (-1,1):
            p.P('ivory',(sign*23.004,d*11.213,14.843),(0,d*8.941,30.223),.282,9)
            p.P('brass',(sign*16.69,d*9.356,30.211),(0,d*8.941,30.223),.207,8)
        p.orb('gold',0,d*8.941,30.223,.612,n=12,rings=6)
        # Independent platform edges flank the swept volume of hanging cabins.
        p.B('limestone',0,d*5.74,.63,26,6.91,1.225)
        p.B('lightwood',0,d*5.74,1.276,26.02,6.91,.098)
        p.B('brass',0,d*2.345,1.368,26.02,.27,.059)
        p.B('teal',0,d*8.95,1.353,26,.281,.068)
        for x in (-12,-8,-4,4,8,12):
            _col(p,x,d*8.84,1.33,5.315,.213)
            p.P('jade',(x,d*8.84,4.95),(x,d*4.12,6.09),.151)
        p.roof('deep_jade',0,d*6.47,[(6.39,27,5.85),(6.62,27.03,5.96),(7.84,24.79,2.08)])
        p.B('brass',0,d*6.47,7.89,24.95,2.22,.144)
        for j in range(7):
            p.B('limestone',0,d*(9.407+.442*j),.71-.08*j,8.8,.453,1.322-.168*j)
        for s in (-1,1):
            _guard(p,[(s*(4.6+2.04*j),9.097*d,1.313) for j in range(5)])
            p.B('jade',s*6.8,d*9.47,4.53,4.06,.32,1.23)
    for d in (-1,1):
        _guard(p,[(d*13,-3.1-j*3.1,1.32) for j in range(3)])
        _plant(p,d*14.58,-9.3,.172,1.75)
    for x in (-15.7,-10.2,-4.7,4.7,10.2,15.7):
        _guard(p,[(x,-14.91-j*2.49,.17) for j in range(5)])
    p.put(c,'W03 | Trestle, loading platforms and queues',(0,Y,0))
    for s,txt in ((-1,'BOARD'),(1,'EXIT')):_sign(c,txt,s*6.8,Y-9.681,4.5,.66)

def _square():
    c=_asset('armillary-fountain','昼夜仪喷泉','scenery',0,0,
         '十二时辰与七十二刻度的黄铜天球仪，双层跌水、弧形水柱与环形观景广场。')
    p=_Part()
    p.C('pave',0,0,.083,43,.178,112)
    for r,w,m in [(42,.85,'limestone'),(39.6,.34,'sandstone'),(35.1,.22,'ivory'),(33.8,.2,'brass'),(22.7,.156,'jade'),(21.5,1.285,'limestone')]:
        p.arc(m,0,0,.192,r,w,0,T,112)
    for j,t in enumerate(_angles(48)):
        x,y,_=_xy(0,0,28.22,t)
        if j%3==0:_rosette(p,x,y,.19,2.57,t)
        else:p.B('sandstone',x,y,.19,9.96,.139,.015,t)
    p.prof('limestone',0,0,[(.164,17.5),(.301,17.5),(.52,16.96),(.61,16.85),(.928,16.84)],100)
    p.C('water',0,0,.986,16.05,.179,96)
    p.R('cream',0,0,1.07,16.42,.394,108)
    p.R('brass',0,0,1.035,16.87,.066,108)
    p.prof('jade',0,0,[(1.04,6.01),(1.33,5.68),(2.31,4.32),(2.926,6.59)],48)
    p.C('water_deep',0,0,2.964,6.48,.155,48)
    p.R('brass',0,0,3.004,6.65,.139,64)
    p.prof('cream',0,0,[(3,3.49),(3.282,3.49),(3.6,2.94),(4.89,1.827),(5.352,2.07)],32)
    p.C('gold',0,0,5.38,2.17,.187,36)
    for j,t in enumerate(_angles(24)):
        p.pipe('glass',[_xy(0,0,13.88-8.59*u/17,t,1.15+1.88*u/17+(3.6 if j%2 else 5.47)*sin(pi*u/17)) for u in range(18)],.112 if j%2 else .147,7)
        p.C('copper',*_xy(0,0,13.88,t,1.224),.227,.297,9)
        p.orb('light',*_xy(0,0,13.88,t,1.451),.162,n=7,rings=4)
        p.P('glass',_xy(0,0,6.52,t,2.92),_xy(0,0,7.105,t,1.053),.123,7)
        if j%2==0:p.R('mint',*_xy(0,0,13.88,t,1.103),.98,.042,20)
    h=10.01
    # Tilted orbital planes, a true spherical cage and graduated equinox band.
    for i in range(5):
        az=pi*i/5
        p.pipe('brass',[(4.6*cos(t)*cos(az),4.6*cos(t)*sin(az),h+4.6*sin(t)) for t in _angles(64)],.083,7,True)
    p.R('gold',0,0,h,4.79,.149,80)
    for j,t in enumerate(_angles(72)):
        p.P('copper',_xy(0,0,4.6,t,h),_xy(0,0,5.03 if j%6 else 5.48,t,h),.06,6)
        if not j%6:p.orb('light',*_xy(0,0,5.46,t,h),.26,n=10,rings=5)
    for i,v in enumerate((-.62,.62)):
        p.pipe('gold',[(5.46*cos(t),5.46*cos(v)*sin(t),h+5.46*sin(v)*sin(t)) for t in _angles(80)],.16,8,True)
    p.P('brass',(-1.42,0,h-5.07),(1.66,0,h+5.58),.216,9)
    p.orb('gold',0,0,h,2.04,n=32,rings=16)
    p.R('light',0,0,h,2.21,.136,56,'Y')
    p.star('light',1.63,-.16,h+5.57,1.473,4,0,'Y',.25,.224)
    for t in _angles(4,pi/4):
        x,y,_=_xy(0,0,39,t);_lamp(p,x,y,.18,6.413)
        for s in (-1,1):
            x,y,_=_xy(0,0,38.23,t+s*.15);_bench(p,x,y,.176,t-pi/2)
    p.put(c,'Armillary and meridian pavement')

def _lake():
    c=_asset('willow-glass-lagoon','映柳湖','scenery',0,109,
       '主桥下的双湾静水，曲岸石堤、水生植物、湖心花岛。四处上岸平台围绕东西岸。')
    p=_Part()
    def rim(t,offset=0,z=.15):
        r=1+.054*cos(4*t+.7)+.061*sin(3*t-.3)
        return (r*60*cos(t)+offset*cos(t),r*51*sin(t)+offset*sin(t),z)
    N=148
    p.raw('water',[rim(t) for t in _angles(N)],[tuple(range(N))])
    for w,m,z in [(1.74,'sandstone',.21),(5.98,'limestone',.173)]:
        p.strip(m,[[rim(t,w,z),rim(t,-.32,z)] for t in _angles(N)],True)
    # Actual abutment breaks where the approach slopes meet the stone shore.
    for a0 in (-pi/2,pi/2):
        shore=[rim(a0+pi*j/(N//2),.11,.38) for j in range(1,N//2)]
        p.pipe('cream',[pt for pt in shore if abs(pt[0])>9.21],.414,7,False,(0,0,1))
    p.pipe('stone',[rim(t,5.96,.178) for t in _angles(N)],.158,6,True,(0,0,1))
    rand=Random(48279)
    for a in _angles(24):
        cx,cy,_=rim(a,4.77)
        if abs(cx)>12:_lamp(p,cx,cy,.18,4.55)
        cx,cy,_=rim(a+.125,4.77)
        if abs(cx)>12.5:_bench(p,cx,cy,.177,a+.125-pi/2)
        cx,cy,_=rim(a,-4.67)
        if abs(cx)<15:continue
        for j in range(11):
            x=cx+rand.uniform(-2.24,2.24);y=cy+rand.uniform(-2.24,2.24)
            r=rand.uniform(.28,.67)
            p.C('leaf_light' if j%3 else 'leaf',x,y,.195+rand.uniform(0,.03),r,.034,8,a=j)
            if j%5==0:p.orb('flower',x,y,.33,.255,.255,.196,8,4)
    for i,t in enumerate([.587,2.392,3.501,5.51]):
        x,y,_=rim(t,-17)
        p.prof('stone',x,y,[(.12,6.731),(.41,6.414),(1.09,5.99)],12,ys=.68)
        p.C('grass_dark',x,y,1.091,6.019,.204,12,ys=.68)
        for j in range(10):
            xx=x+rand.uniform(-3.98,3.98);yy=y+rand.uniform(-2.33,2.33)
            p.orb(['flower','leaf_light','leaf','grass'][j%4],xx,yy,1.367,1.299,.917,.707,7,4)
        tree('Island flowering willow',x,y+109,1.188,8.51,c,3 if i%2 else 0)
        tree('Island alder',x+2.89,y+109,1.188,5.07,c,1)
    p.put(c,'Double bay and ornamental islands',(0,109,0))

    c=_asset('starling-pedestrian-bridge','栖星长桥','building',0,109,
         '全长 130 米，净宽约 16 米，连续微拱桥面与六跨石拱；双侧灯柱和铜扶手。')
    p=_Part()
    def H(u):return .21+4.795*cos(pi*u/130)**2
    for sx in (-1,1):
        p.strip('cream',[[(sx*8.46,y,H(y)-.811),(sx*8.46,y,H(y))][::sx] for y in range(-65,66)],False)
        p.strip('sandstone',[[(sx*7.2+.5,y,H(y)+.041),(sx*7.2-.5,y,H(y)+.041)] for y in range(-65,66)])
        p.pipe('brass',[(sx*7.94,y,H(y)+.094) for y in range(-65,66)],.096,7)
        _guard(p,[(sx*8.259,-65+2.5*i,H(-65+2.5*i)) for i in range(53)],1.294,.088)
        for y in range(-60,61,15):
            _lamp(p,sx*8.217,y,H(y),4.983)
        for y in (-61,-42,-21,0,21,42,61):
            p.B('stone',sx*8.265,y,H(y)*.5,1.53,1.93,H(y))
        for ya,yb in [(-61,-42),(-42,-21),(-21,0),(0,21),(21,42),(42,61)]:
            ps=[]
            for j in range(21):
                u=j/20;y=ya+(yb-ya)*u;z=H(y)
                z0=max(.135,(z-.87)*(.14+.86*(1-(2*u-1)**2)**.5))
                ps.append([(sx*8.4,y,z0),(sx*8.4,y,z-.365)])
            p.strip('ivory',ps[::sx])
            p.pipe('sandstone',[v[0] for v in ps],.221,8)
    p.strip('pave',[[(8.46,y,H(y)),(-8.46,y,H(y))] for y in range(-65,66)])
    p.strip('stone',[[(-8.46,y,H(y)-.805),(8.46,y,H(y)-.805)] for y in range(-65,66)])
    for y in range(-65,66,5):
        p.B('limestone',0,y,H(y)+.02,14.78,.251,.046)
    for y in (-61,-42,-21,0,21,42,61):
        p.B('stone',0,y,max(.08,(H(y)-.79)/2),16.72,1.52,max(.21,H(y)-.778))
    p.put(c,'Cresting path, spandrels and balustrades',(0,109,0))

    c=_asset('swan-skiff-landings','白鹭游舟','ride',0,109,
             '两岸木栈埠、栏杆、系泊桩与八艘带座舱和船篷的手划游舟。仅表现静态船位。')
    for d in (-1,1):
        x=56*d;y=105
        p=_Part()
        for i in range(31):p.B('lightwood' if i%3 else 'wood',d*(42+.91*i),y,.515,.875,6.01,.29)
        p.B('darkwood',d*56,y,.319,28,5.774,.331)
        for s in (-1,1):
            for i in range(7):p.C('copper',d*(42+4.36*i),y+3*s,.716,.21,1.23,9)
        _guard(p,[(d*(51+i*2.77),y+2.83,.663) for i in range(7)],1.111)
        _guard(p,[(d*(53+i*2.72),y-2.83,.663) for i in range(6)],1.111)
        p.put(c,'Boat landing')
    # Starters are surveyed clear of both bank islands, the docks, lilies
    # and bridge. These are also the exact first poses of the optional motion rig.
    starts=[(-26.5,87.8,.54),(-32,114,-.43),(-36.8,106.8,pi-.02),(36.6,105.4,.055),
            (21.3,98.6,.62),(45,114,.19),(17,141,1.35),(-19.8,132,-.55)]
    for i,(x,y,a) in enumerate(starts):
        p=_Part()
        m=('terra','jade','deep_jade','teal')[i%4]
        p.prof(m,0,0,[(.089,2.18),(.393,2.701),(.87,3.084)],16,ys=.452)
        p.C('wood',0,0,.887,2.773,.08,16,ys=.439)
        p.R('cream',0,0,.878,3.08,.125,16,ys=.452)
        p.R('mint',0,0,.193,3.66,.041,22,ys=.525)
        for sx in (-1,1):
            p.B('cream',sx*.901,0,1.078,.561,2.02,.24)
            for sy in (-1,1):p.C('brass',sx*1.49,sy*.88,1.787,.053,1.86,6)
        p.roof('ivory' if i%2 else 'coral',0,0,[(2.604,3.59,2.222),(2.84,3.336,2.041),(3.17,2.09,.28)])
        p.B('brass',0,0,3.151,2.25,.311,.17)
        p.pipe('cream',[(2.296,0,.858),(2.598,0,1.247),(2.432,0,1.841),(2.555,0,2.248),(2.823,0,2.422)],.202,8)
        p.orb('cream',2.889,0,2.415,.33,.264,.282)
        p.P('copper',(3.117,0,2.423),(3.579,0,2.318),.112,7)
        p.put(c,'Egret skiff %02d'%(i+1),(x,y,0),a)

def _paths():
    c=_asset('meridian-public-walk','昼夜长廊与北岸环路','scenery',0,-44,
             '入园前场、主轴园路、三段横街、湖岸侧路、天轮避让双支路、北站广场及四区衔接铺地。')
    p=_Part()
    def slab(x,y,w,d,m='pave',z=.154):p.B(m,x,y,z/2-.012,w,d,z+.024)
    slab(0,-357,159,66)
    slab(0,-333,169,35,'sandstone',.162)
    slab(0,-198,22.4,362,'pave',.171)
    slab(0,0,180,24,'pave',.149)
    slab(0,34,22.4,44,'pave',.157)
    for s in (-1,1):
        slab(s*11,-195,1.57,334,'limestone',.183)
        slab(s*8.74,-195,.245,334,'brass',.187)
        slab(s*7.934,-195,.19,334,'jade',.186)
        slab(0,s*11.8,180,.418,'cream',.18)
    for y in [-321,-245,-116,211,282,350]:
        slab(0,y,180,12,'sandstone',.156)
        for s in [-1,1]:slab(0,y+5.8*s,180,.588,'limestone',.168)
    for y in range(-351,-45,12):slab(0,y,14.9,.446,'limestone',.191)
    for y in (-335,-284,-224,-156,-91):_rosette(p,0,y,.202,6.79)
    for y in (-292,-189,-78,278):
        for s in (-1,1):
            slab(52*s,y,57 if y!=-78 else 55,58 if y!=-78 else 53,'sandstone',.111)
            slab(s*44,y,72,12,'pave',.152)
    for s in (-1,1):
        slab(75*s,105,30,12,'sandstone',.137)
        slab(77*s,109,12,169,'pave',.138)
        slab(55*s,29,55,12,'pave',.136)
        slab(58*s,189,53,12,'pave',.129)
        slab(51*s,213,15,53,'pave',.145)
        slab(42*s,196,56,13,'pave',.121)
        slab(75*s,280,12,150,'pave',.117)
        slab(54*s,-294,12,57,'pave',.123)
        slab(48*s,-239,12,49,'pave',.122)
        slab(48*s,-144,12,61,'pave',.121)
        slab(48*s,-83,12,56,'pave',.121)
        slab(54*s,317,12,42,'pave',.122)
        for dy in (-1,1):
            ry=33 if dy<0 else 44  # disjoint from the bridge end balustrades
            pts=[(s*(48*cos(a)),213+dy*(ry*sin(a))) for a in [i*pi/48 for i in range(25)]]
            path_strip('Wheel bypass',pts,17,.18,'pave',c)
            for d in (-1,1):
                path_strip('Ring inlay',[(s*((48+7*d)*cos(a)),213+dy*((ry+7*d)*sin(a))) for a in [i*pi/48 for i in range(25)]],.565,.189,'cream',c)
        slab(s*47,246,12,61,'pave',.123)
        path_strip('North parterre bypass',[(s*16,282),(s*25,282),(s*31,299),(s*42,304),(s*61,304),(s*74,294),(s*75,282)],12,.166,'pave',c)
    slab(0,187,44,56,'pave',.154)
    slab(0,239,44,47,'pave',.155)
    slab(0,307,21,145,'pave',.163)
    for d in (-1,1):
        slab(10*d,308,1.024,144,'cream',.186)
    slab(0,343,143,43,'sandstone',.137)
    for y in (275,303,363):_rosette(p,0,y,.192,6.49)
    p.put(c,'Pavers, linked forecourts and wind roses')

def _station():
    c=_asset('north-vault-concourse','北岸穹廊候车厅','building',0,343,
            '穿堂拱廊直达北岸环园车站。两侧设候车长椅、时钟、问询及售票窗口。拱顶可单独隐藏。')
    c['entry_x']=0.;c['entry_y']=328.5;c['entry_z']=.163;c['entry_width']=18.;c['entry_dir']='N'
    p=_Part();q=_Part()
    for s in (-1,1):
        p.B('cream',22.5*s,0,.216,20.9,30.46,.366)
        for j,y in enumerate(range(-14,15,7)):
            for x in [12,32]:_col(p,x*s,y,.22,8.72 if x==12 else 6.57,.535)
            p.P('brass',(s*12,y,8.84),(s*32,y,6.68),.183,8)
            if j!=4:
                _bench(p,s*15,y+3.5,.399,-s*pi/2)
                _bench(p,s*27,y+3.5,.399,s*pi/2)
                _lamp(p,s*31,y+3.5,.393,4.11)
            if s>0:q.arch('deep_jade',0,y,8.67,11.71,6.61,.557,.55,38)
            if s>0:q.arch('brass',0,y-.32,8.67,11.93,6.83,.11,.15,38)
        for t in (-1,1):
            q.B('jade',s*22,t*14.36,6.91,20,.42,.784)
        q.roof('roof',22*s,0,[(6.66,22.92,31.88),(6.93,22.98,31.99),(9.11,7.07,29.68)])
        q.B('brass',s*22,0,9.251,7.29,30.09,.253)
        p.B('jade',s*22,-1,1.32,4.72,16.13,1.85)
        p.B('lightwood',s*22,-1,2.31,4.94,16.42,.18)
        p.B('ivory',s*22,-1,3.899,.35,15.65,3.1)
        for y in [-6.21,-1,4.21]:
            p.B('ink',s*20.23,y,2.63,.56,1.007,.64)
            p.B('glass',s*19.93,y,2.662,.039,.799,.429)
        for y in [-10.93,9.93]:_plant(p,s*22,y,.395,1.53)
        for x in [16.68,27.86]:
            p.B('jade',s*x,-13.06,5.05,6.18,.43,1.53)
            p.P('brass',(s*x,-13.06,5.811),(s*x,-13.06,6.971),.07)
    for i in range(25):
        a=pi*i/24
        q.P('brass' if i%3==0 else 'jade',(12.04*cos(a),-15.14,8.67+6.966*sin(a)),(12.04*cos(a),15.14,8.67+6.966*sin(a)),.136 if i%3==0 else .068)
    for i in range(24):
        if i%3==2:continue
        a=pi*i/24;b=pi*(i+1)/24
        q.strip('glass' if i%3 else 'teal',[[(12.03*cos(t),-14.966,8.67+6.911*sin(t)),(12.03*cos(t),14.966,8.67+6.911*sin(t))] for t in [b,a]])
    q.P('gold',(-11.93,-14.301,8.699),(11.93,-14.301,8.699),.236,10)
    q.P('brass',(0,-14.351,11.312),(0,-14.351,15.72),.172,8)
    _clock(q,0,-14.67,11.23,2.643)
    q.B('deep_jade',0,-14.59,7.22,18.2,.42,2.227)
    q.B('gold',0,-14.61,6.1,18.63,.49,.136)
    p.put(c,'North ticket counter, waiting room and arcade',(0,343,0))
    q.put(c,'ROOF_Northern barrel vault',(0,343,0))
    _sign(c,'NORTH STATION',0,328.113,7.263,1.379)
    for s in (-1,1):
        _sign(c,'TRAINS',16.68*s,329.671,5.08,.923)
        _sign(c,'TICKETS',27.86*s,329.671,5.08,.894)

def _halls():
    for s in (-1,1):
        x=50*s;y=-288
        c=(_asset('west-welcome-house','西庭游客服务所','service',x,y,
                   '开放式访客廊：问询与失物招领柜台、急救诊间、分隔厕位及自助储物柜，可隐藏屋顶查看。') if s<0 else
           _asset('rosewater-patisserie','蔷薇水糕点屋','building',x,y,
                   '双拱廊糕点屋，室内双人桌、面包柜、甜品橱、餐具与沿街遮阳座位。可独立隐藏屋面。'))
        p=_Part();q=_Part()
        c['entry_x']=float(x);c['entry_y']=float(y-10);c['entry_z']=.497;c['entry_width']=5.1;c['entry_dir']='N'
        c['camera_xyz']=[x,-301.,3.3];c['look_at']=[x,-284.,1.9]
        roof='deep_jade' if s<0 else 'terra'
        p.B('limestone',0,0,.229,42.7,31.52,.31)
        p.B('lightwood',0,1,.429,36,22,.136)
        for xx in range(-16,17,4):p.B('sandstone',xx,1,.505,.092,21.91,.025)
        for d in (-1,1):
            p.B('cream',d*18,1,3.766,.42,22.326,6.723)
            p.B('jade',d*18.06,1,1.184,.51,22.342,1.414)
            for yy in (-10.027,12):
                _col(p,d*18,yy,.384,6.791,.353)
            _plant(p,d*17.41,-14.324,.381,1.509,2)
            for xx in (4.94,9.52,14.27):
                p.B('cream',d*xx,-10,1.123,4.622,.38,1.33)
                p.B('glass',d*xx,-10,3.719,4.412,.146,3.927)
                for z in (1.759,4.476,5.693):p.B('jade',d*xx,-10,z,4.85,.291,.129)
                for sign in (-1,1):p.B('jade',d*xx+sign*2.247,-10,3.5,.199,.286,5.072)
                p.B('cream',d*xx,-10,6.41,4.97,.408,1.48)
        p.B('ivory',0,12,3.73,36.29,.45,6.746)
        p.B('jade',0,11.78,1.187,36.419,.239,1.683)
        p.B('deep_jade',0,-10,6.373,5.72,.47,1.55)
        for xx in (-17.99,-11.99,-6,6,11.99,17.99):
            _col(p,xx,-14.35,.354,5.66,.293)
            p.orb('light',xx,-14.35,4.881,.282,.368,.391,n=8,rings=4)
        for xx in (-14.99,-8.99,8.99,14.99):
            p.arch('ivory',xx,-14.35,3.5,2.764,1.797,.575,.637)
            p.arch('brass',xx,-14.685,3.5,2.854,1.894,.112,.125)
        p.arch('jade',0,-14.35,3.493,5.67,2.006,.531,.641)
        p.B('deep_jade',0,-14.5,6.294,41.92,.895,1.294)
        for z in (5.659,6.926):p.B('brass',0,-14.517,z,42.12,.96,.098)
        for i in range(3):
            p.B('sandstone',0,-16.04-.471*i,.217-.044*i,10.76,.493,.36-.098*i)
        q.roof(roof,0,-.53,[(6.923,43.22,32.294),(7.361,43.22,32.294),(10.793,34.72,22.17),(11.413,32.71,21.45)])
        q.B('gold',0,-.53,11.41,32.92,21.56,.113)
        q.B('slate',0,-.53,11.509,32.48,21.13,.09)
        for t in (-1,1):
            for j in (-1,1):
                q.P('brass',(t*21.554,-.53+j*16.06,7.24),(t*16.36,-.53+j*10.75,11.475),.106)
            q.C('jade',t*14.03,-9.259,11.523,2.341,2.86,8)
            _crown(q,t*14.03,-9.259,12.921,2.91,5.091,roof,8)
        q.prof('cream',0,1.62,[(11.475,5.453),(13.351,5.453),(13.867,5.67)],12)
        for a in _angles(12):
            xx,yy,_=_xy(0,1.62,5.289,a+pi/12)
            q.B('glass',xx,yy,12.538,1.76,.216,1.635,a+pi/12+pi/2)
        _crown(q,0,1.62,13.84,6.52,6.35,'roof' if s<0 else 'terra')
        for xx in (-10,-4,4,10):
            for yy in (-6,2,8):
                q.C('brass',xx,yy,6.44,.055,1.206,7)
                q.prof('copper',xx,yy,[(5.635,.635),(5.708,.627),(6.073,.117)],10)
                q.orb('light',xx,yy,5.61,.387,.387,.303,8,4)
        if s<0:
            # Distinct programmes: publicly accessible enquiry desk, first aid
            # and private stalls with real openings, shelves, sink and lockers.
            p.B('jade',0,2.7,1.063,11.37,2.002,1.191)
            p.B('lightwood',0,2.7,1.712,11.57,2.213,.169)
            for xx in (-3.87,0,3.87):
                p.B('ink',xx,2.7,2.157,1.165,.323,.765)
                p.B('glass',xx,2.51,2.157,1.012,.044,.611)
                p.B('cream',xx,2.007,1.828,.961,.537,.047)
            p.B('deep_jade',0,11.426,4.267,12.11,.349,1.916)
            for xx in (-7.54,7.54):p.B('ivory',xx,4.69,2.774,.226,14.57,4.638)
            for xx in (9.33,12.36,15.39):
                p.B('stone',xx,9.45,.918,1.219,2.058,.83)
                p.C('white',xx,9.04,1.331,.526,.159,14,ys=1.46)
                p.C('water',xx,9.04,1.417,.334,.046,14,ys=1.33)
                p.B('white',xx,10.276,1.57,1.121,.415,1.521)
                p.B('jade',xx+.36,6.92,1.954,2.159,.169,2.937)
                p.B('ivory',xx+1.527,9.395,2.274,.157,5.031,3.58)
            p.B('lightwood',16.551,2.849,1.38,1.668,6.271,.229)
            for yy in (1.117,3.078,4.938):
                p.C('cream',16.459,yy,1.601,.675,.265,14,ys=.86)
                p.C('glass',16.459,yy,1.74,.485,.052,14,ys=.86)
                p.P('brass',(17.121,yy,1.512),(17.121,yy,2.116),.063)
            for xx in (-15.034,-10.207):
                p.B('teal',xx,6.11,.856,2.495,5.53,.798)
                p.B('white',xx,6.11,1.381,2.512,5.513,.302)
                p.B('cream',xx,8.052,1.691,1.932,1.014,.332)
                p.B('mint',xx,4.809,1.653,2.553,2.907,.245)
            p.B('red',-12,11.402,4.029,3.319,.293,.981)
            p.B('red',-12,11.39,4.029,.978,.322,3.32)
            for d in (-1,1):
                for i in range(9):
                    for j in range(4):
                        xx=d*(7.4+1.015*i)
                        p.B('teal' if j%2 else 'mint',xx,-6.285,.978+j*.998,.989,1.113,.967)
                        p.B('gold',xx+.241,-6.853,.956+j*.998,.212,.076,.11)
                _bench(p,d*3.88,-3.386,.497,d*pi/2)
            for txt,xx,yy,zz,sz in [('LOST & FOUND',0,11.231,4.28,.821),('FIRST AID',-12.511,-2,3.431,.768),('WC',12.523,-2,3.431,1.035)]:
                if xx:
                    p.B('jade',xx,yy,zz,8.14,.313,1.441)
                    for j in (-1,1):p.C('brass',xx+j*3.8,yy,5.471,.06,2.77,8)
                _sign(c,txt,x+xx,y+yy-.191,zz,sz)
        else:
            for xx in (-12.932,-7.434,7.434,12.932):
                for yy in (-6.241,-.53,5.032):
                    _table(p,xx,yy,.501,pi/2,'cream' if yy<0 else 'linen')
            p.B('jade',0,5.297,1.1,9.411,2.821,1.173)
            p.B('wood',0,5.297,1.751,9.58,2.913,.182)
            for j in range(6):
                x0=-3.751+j*1.507
                p.C('white',x0,4.965,1.867,.605,.081,14)
                p.C(('cream','terra','rose')[j%3],x0,4.965,2.099,.48,.379,14)
                p.orb('flower',x0,4.965,2.361,.219,n=8,rings=4)
            for j in range(4):
                hh=1.2+j*.886
                p.B('darkwood',0,10.79,hh,15,1.435,.116)
                for k in range(15):
                    p.orb('peach' if k%2 else 'copper',-6.431+.92*k,10.601,hh+.271,.394,.549,.219,8,4)
            for xx in (-7.4,0,7.4):p.B('darkwood',xx,10.827,2.728,.17,1.449,4.131)
        p.put(c,'Arrival furnishings and open colonnade',(x,y,0))
        q.put(c,'ROOF_Lantern clerestory',(x,y,0))
        _sign(c,'VISITOR CENTRE' if s<0 else 'ROSEWATER',x,y-15.004,6.299,1.066)

def _restaurant():
    x,y=-51,-184
    c=_asset('cloud-orchard-teahouse','云上果园茶阁','building',x,y,
             '高架环形餐厅，双层观景回廊、环芯旋梯、中央升降井、桌椅茶具与屋顶花灯；屋面独立可隐藏。')
    p=_Part();q=_Part()
    p.C('limestone',0,0,.159,23.5,.29,64)
    p.C('sandstone',0,0,.318,21.826,.145,64)
    p.prof('jade',0,0,[(.37,4.38),(1.21,4.38),(2.073,3.39),(18.731,3.39),(20,5.61),(21.91,5.782)],16)
    for z in (.86,6.3,11.59,17.05):p.R('gold',0,0,z,3.541,.139,24)
    for t in _angles(8):
        u,v,_=_xy(0,0,3.383,t)
        p.B('glass',u,v,10.173,1.443,.231,16.724,t+pi/2)
    for z in (.395,22.057):
        p.C('deep_jade',0,0,z+2.321,3.553,4.653,16)
        for s in [-1,1]:p.B('brass',s*.712,-3.443,z+1.53,1.35,.314,3.06)
        p.B('light',0,-3.564,z+3.39,2.52,.238,.216)
    # Continuous spiral with individual treads, copper stringer and rail.
    n=126
    for i in range(n):
        a=(i+1)*T*2.25/n;zz=.399+21.657*(i+1)/n
        p.B('lightwood',5.784*cos(a),5.784*sin(a),zz-.096,3.012,.849,.19,a)
        if i%3==0:p.C('jade',7.238*cos(a),7.238*sin(a),zz+.563,.06,1.126,6)
    for r,z in ((7.238,1.116),(4.284,-.252),(7.138,-.252)):
        p.pipe('brass' if z>0 else 'jade',[_xy(0,0,r,(j+1)*T*2.25/n,.399+21.657*(j+1)/n+z) for j in range(n)],.098 if z>0 else .184)
    for i,t in enumerate(_angles(12,pi/12)):
        ax,ay,_=_xy(0,0,12.829,t)
        _col(p,ax,ay,.39,18.904,.51,'ivory')
        p.P('cream',(ax,ay,16.1),_xy(0,0,17.373,t,21.55),.554,9)
        p.P('ivory',(ax,ay,16.28),_xy(0,0,8.461,t,21.55),.373,9)
        p.P('jade',(ax,ay,19.196),_xy(0,0,12.829,t+pi/6,19.196),.296,9)
        _plant(p,ax,ay,.386,1.663,i%3)
        _plant(p,*_xy(0,0,16.492,t,22.056),1.197,i%3)
        tx,ty,_=_xy(0,0,13.37,t)
        _table(p,tx,ty,22.057,t+pi/2,'cream' if i%2 else 'linen')
        bx,by,_=_xy(0,0,16.83,t+pi/12)
        _bench(p,bx,by,22.054,t+pi/12+pi/2)
        _col(p,11.2*cos(t),11.2*sin(t),22.049,6.203,.237)
        _lamp(p,*_xy(0,0,19.088,t,.391),4.223)
        if i%2==0:
            bx,by,_=_xy(0,0,17.089,t+pi/12)
            _table(p,bx,by,.39,t+pi/12,'cream')
    p.annulus('deep_jade',[(19.893,7.601),(19.893,11.549),(20.025,12.547),(20.914,15.341),
                            (21.534,18.322),(21.752,18.372),(21.752,7.601)])
    p.annulus('cream',[(21.732,7.601),(21.732,18.506),(22.0565,18.506),(22.0565,7.601)])
    # The last tread lands on the +Y radial bridge. A second bridge serves the lift.
    for d in (-1,1):
        p.B('lightwood',-1.024 if d>0 else 0,d*5.411,21.921,2.329 if d>0 else 4.32,4.704,.272)
        for k in (-1,1):
            if d>0 and k>0:continue
            _guard(p,[(k*2.115,d*(3.471+j*1.321),22.058) for j in range(4)],1.07,.073)
    p.R('brass',0,0,21.696,18.407,.156,64)
    p.R('light',0,0,21.385,17.741,.083,64)
    # Annular deck and two guarded landings, one each for the lift and stair.
    _guard(p,[_xy(0,0,18.111,T*j/60,22.06) for j in range(61)],1.31,.086)
    for i in range(2):
        _guard(p,[_xy(0,0,7.793,T*(.25+i/2+.044+j*.02747),22.059) for j in range(16)],1.07,.073)
    for t in _angles(12,pi/12):
        q.P('cream',_xy(0,0,11.2,t,28.133),_xy(0,0,17.441,t,27.598),.225,7)
        q.P('cream',_xy(0,0,11.2,t,27.098),_xy(0,0,16.228,t,27.653),.133,7)
        q.C('brass',13.33*cos(t),13.33*sin(t),26.598,.056,2.13,7)
        q.orb('light',13.33*cos(t),13.33*sin(t),25.53,.353,.353,.466)
    q.prof('roof',0,0,[(27.324,19.602),(27.799,19.434),(29.193,14.321),(31.537,9.223),(34.065,7.148)],24)
    for t in _angles(24):
        q.pipe('brass',[_xy(0,0,r,t,z) for r,z in [(19.609,27.443),(19.492,27.854),(14.405,29.247),(9.301,31.595),(7.208,34.133)]],.112,6)
    q.R('copper',0,0,27.68,19.588,.224,48)
    q.C('glass',0,0,35.388,6.942,2.784,12)
    for t in _angles(12):_col(q,6.917*cos(t),6.917*sin(t),34.018,2.834,.182)
    _crown(q,0,0,36.793,8.21,11.95,'deep_jade',16)
    p.put(c,'Aerial dining floor, lift and wrapped stair',(x,y,0))
    q.put(c,'ROOF_Cloud Orchard pavilion',(x,y,0))

def _orrery():
    x,y=51,-184
    c=_asset('almanac-orbit','黄铜行星仪','ride',x,y,
             '花园亲子飞行器，八组错层曲臂与双人行星座舱，带登乘平台、分隔栏、仪表亭与中央星灯。')
    p=_Part();p.C('limestone',0,0,.276,23.293,.478,64)
    p.C('jade',0,0,.592,21.752,.21,64)
    p.C('sandstone',0,0,.745,20.575,.228,64)
    for r in (8.35,13.007,17.83,21.275):p.arc('brass',0,0,.87,r,.182,0,T,64)
    for i,t in enumerate(_angles(8)):
        p.arc('deep_jade',0,0,.89,12.163,13.21,t-.049,t+.049,4)
        p.star('ivory',*_xy(0,0,18.108,t+pi/8,.914),1.84,4,t+pi/8,depth=.039)
        a=t+pi/8
        _lamp(p,*_xy(0,0,22.462,a,.519),5.891)
    p.prof('deep_jade',0,0,[(.832,4.998),(1.22,4.998),(2.3,3.892),(6.15,3.15),
                                    (6.573,3.751),(7.259,3.625),(8.623,2.373),(12.24,1.927)],24)
    for z,r in ((2.371,3.868),(6.154,3.801),(7.21,3.682),(11.71,2.014)):p.R('gold',0,0,z,r,.151,32)
    p.orb('copper',0,0,15.33,4.195,n=24,rings=12)
    for phase in (0,pi/3,-pi/3):
        p.pipe('brass',[(6.672*cos(t),6.672*sin(t)*cos(phase),15.53+6.672*sin(t)*sin(phase)) for t in _angles(56)],.175,8,True)
    p.R('light',0,0,15.35,4.36,.096,48,'Y')
    for i,t in enumerate(_angles(8)):
        z=(5.52,8.33,10.33,6.14,3.662,7.653,9.115,4.11)[i]
        m=['coral','navy','terra','teal'][i%4]
        X,Y,_=_xy(0,0,15.541,t)
        for s in (-1,1):
            p.pipe('cream',[_xy(0,0,r,t+s*.046,zz) for r,zz in [(3.09,5.681),(6.787,4.781),(11.89,z-1.963),(15.531,z-1.321)]],.28,8)
            p.P('brass',_xy(0,0,3.351,t+s*.046,6.891),_xy(0,0,15.51,t+s*.046,z-1.33),.146,8)
        p.P('jade',(X,Y,z-1.45),(X,Y,z+.271),.299,10)
        p.prof(m,X,Y,[(z-1.429,.871),(z-1.196,1.604),(z-.74,2.071),(z+.184,2.246)],16)
        p.R('cream',X,Y,z+.27,2.18,.104,24)
        p.C('darkwood',X,Y,z+.204,1.868,.078,16)
        for s in (-1,1):
            X0,Y0,_=_xy(X,Y,.598*s,t)
            p.B('linen',X0,Y0,z+.567,.861,1.04,.23,t)
            p.B('wood',X0+.46*sin(t),Y0-.46*cos(t),z+1.009,.946,.294,.998,t)
            p.P('jade',(X0-.525*sin(t),Y0+.525*cos(t),z+.557),(X0-.525*sin(t),Y0+.525*cos(t),z+1.073),.068)
            p.C('brass',X+1.582*s*cos(t),Y+1.582*s*sin(t),z+1.673,.066,3.042,6)
        _crown(p,X,Y,z+3.02,2.306,1.88,m,8)
        p.orb('light',X-2.052*sin(t),Y+2.052*cos(t),z-.535,.251)
    _guard(p,[_xy(0,0,22.548,pi*(-.413+1.831*i/58),.515) for i in range(59)],1.324,.084)
    for i in range(3):p.B('ivory',0,-23.375-i*.442,.297-.07*i,9.512,.622,.562-.131*i)
    p.put(c,'Almanac flight and eight gondolas',(x,y,0))

def _gardens():
    c=_asset('daynight-parterres','昼夜花境','scenery',0,-90,
             '南北双列花坛、叠植树群、长椅与铜灯。天轮外侧为观景林，主轴留出连续通行宽度。')
    p=_Part();rand=Random(55109)
    for s in (-1,1):
        for y in (-346,-331,-306,-282,-260,-230,-208,-183,-156,-135,-101,-77,-57,270,296,314):
            _lamp(p,s*12.853,y,.155,5.874)
            _bench(p,s*15.902,y+3,.149,-s*pi/2)
            _plant(p,s*13.49,y-4.624,.15,1.264,rand.randrange(3))
            p.B('limestone',s*18.31,y,.291,5.78,9.651,.51)
            p.B('grass_dark',s*18.31,y,.556,5.072,8.96,.112)
            tree('Copper walk tree',s*18.31,y,.609,rand.uniform(6.45,9.95),c,rand.choice([0,0,1,3,4]))
            for j in range(8):
                xx=s*18.31+rand.uniform(-1.725,1.725);yy=y+rand.uniform(-3.92,3.92)
                p.orb(rand.choice(['leaf_light','leaf','flower','lavender']),xx,yy,.968,.935,.757,.719,7,4)
        for y in (-342,-331,-308,-293,-275,-261,-231,-222,-204,-190,-176,-159,-144,-130,-103,-91,-74,-54,-39,-22,21,39,53,69,82,129,146,169,198,225,238,251,266,300,317,333):
            xx=s*rand.uniform(82.031,85.267);yy=y+rand.uniform(-1.12,1.12)
            tree('Park margin birch',xx,yy,.025,rand.uniform(6.53,10.31),c,rand.choice([0,0,1,2,3,4]))
        for y in (-339,-259,-221,-139,-97,236):
            for i in range(4):
                xx=s*(27+13*i);yy=y+rand.uniform(-3,3)
                size=rand.uniform(6.21,9.848);variant=rand.choice([0,1,2,3,4])
                if y==236 and i<3:continue
                tree('Park birch',xx,yy,.151,size,c,variant)
        for y in (-72,276):
            xx=51*s
            for r,m,z in ((19.602,'cream',.32),(18.93,'grass_dark',.396),(14.771,'sandstone',.412),(9.668,'flower',.456),(8.974,'leaf_light',.51)):
                p.C(m,xx,y,z/2,r,z,48)
            for i,a in enumerate(_angles(12)):
                bx,by,_=_xy(xx,y,16.807,a)
                if i%3!=0:tree('Dappled petals',bx,by,.399,rand.uniform(5.951,8.152),c,[0,3,1][i%3])
                ax,ay,_=_xy(xx,y,11.62,a)
                if i%2:_bench(p,ax,ay,.416,a-pi/2)
                else:_lamp(p,ax,ay,.416,4.154)
            for a in _angles(16):
                p.orb('flower' if cos(4*a)>.2 else 'leaf',*_xy(xx,y,7.636,a,.925),1.651,1.65,1.106,8,4)
            p.C('cream',xx,y,1.836,4.128,2.79,12,3.53)
            _crown(p,xx,y,6.43,6.589,8.142,'teal' if s>0 else 'roof')
            for a in _angles(8):_col(p,*_xy(xx,y,4.231,a,.506),5.958,.229)
            p.R('brass',xx,y,3.088,3.641,.164,12)
            p.orb('gold',xx,y,4.283,1.182,n=16,rings=8)
        for y in (-25,24,230,192,325):
            for i in range(4):
                xx=s*(61+rand.uniform(0,8));yy=y+rand.uniform(-5,5)
                tree('Promenade grove',xx,yy,.14,rand.uniform(6.035,11.281),c,rand.choice([0,0,1,2,3]))
    p.put(c,'Flowerbed edges, clipped shrubs, kerb lanterns and seating')

def build():
    _paths()
    _entrance()
    _halls()
    _restaurant()
    _orrery()
    _square()
    _lake()
    _wheel()
    _station()
    _gardens()
