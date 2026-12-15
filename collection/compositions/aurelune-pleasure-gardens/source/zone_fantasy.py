"""LYTHOMERE : Wonder Gardens / 星环万象园
An original, procedural, metre-scale architectural maquette. Z up, south-facing arrivals.
The 12 m avenues cross the 17 m Star Walk at y=148 and 234. Each collection is
independent. Ornament is grouped by architectural part, never by the entire district.
No textures, fonts, network calls, external libraries, scene resets or export settings.
"""
from park_common import *
import random

TAU=2*pi
ZONE='wonder-gardens'
def seq(n):return (TAU*i/n for i in range(n))
def circ(x,y,r,n=48):return [(x+r*cos(a),y+r*sin(a)) for a in seq(n)]
def point(x,y,a,u=0,v=0,z=0):
    return x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z

def facility(slug,title,kind,x,y,desc,entry=None):
    c=asset(ZONE,slug,title,kind,(x,y,0),desc)
    if entry is not None:
        c['arrival_x']=float(entry[0]);c['arrival_y']=float(entry[1])
    return c

# Batches keep small decorations (hundreds of mullions, gilded bars, etc.)
# in a handful of editable meshes with local pivots and named material slots.
class Work:
    def __init__(self,c,name,x=0,y=0,z=0,t=0):
        self.c=c; self.name=name; self.origin=(x,y,z); self.t=t
        self.v=[];self.f=[];self.ma={};self.mi=[];self.sm=[]
    def form(self,vs,fs,m,s=False):
        i=len(self.v);self.v.extend(vs)
        k=self.ma.setdefault(m,len(self.ma))
        for f in fs:
            self.f.append(tuple(i+j for j in f));self.mi.append(k);self.sm.append(bool(s))
    def finish(self):
        if not self.f:return
        o=mesh(self.name,self.v,self.f,self.c,None,self.origin)
        for k in self.ma:o.data.materials.append(M(k))
        o.data.polygons.foreach_set('material_index',self.mi)
        o.data.polygons.foreach_set('use_smooth',self.sm)
        o.rotation_euler.z=self.t
        return o
    def extrude(self,poly,a,b,m,plane='xz',t=0,ox=0,oy=0):
        # Counterclockwise in the supplied plane. XZ front faces -Y.
        n=len(poly);v=[]
        for w in (a,b):
            for u,h in poly:
                v.append(point(ox,oy,t,u,w,h) if plane=='xz' else point(ox,oy,t,u,h,w))
        f=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]
        f.extend((j,n+j,n+(j+1)%n,(j+1)%n) for j in range(n))
        if plane=='xy':f=[tuple(reversed(a)) for a in f]
        self.form(v,f,m)
    def block(self,x,y,z,w,d,h,m,t=0):
        self.extrude([(-w*.5,-d*.5),(w*.5,-d*.5),(w*.5,d*.5),(-w*.5,d*.5)],z-h*.5,z+h*.5,m,'xy',t,x,y)
    def rod(self,a,b,r,m,n=7,r2=None):
        a,b=Vector(a),Vector(b)
        if (b-a).length<1e-6:return
        d=(b-a).normalized()
        u=Vector((1,0,0)) if abs(d.z)>.999 else d.cross(Vector((0,0,1))).normalized()
        v=d.cross(u);r2=r if r2 is None else r2
        vs=[tuple(p+q*(u*cos(t)+v*sin(t))) for p,q in ((a,r),(b,r2)) for t in seq(n)]
        self.form(vs,[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m)
    def line(self,pts,r,m,n=6,loop=False):
        pts=list(pts)
        if loop:pts=pts+[pts[0]]
        for a,b in zip(pts,pts[1:]):self.rod(a,b,r,m,n)
    def lathe(self,x,y,pr,m,n=24,smooth=False,start=0,span=TAU):
        """Turn a radius/height profile; partial sweeps are capped at the ends."""
        cut=span<TAU-.001; stride=n+int(cut)
        vs=[(x+r*cos(start+span*i/n),y+r*sin(start+span*i/n),z) for r,z in pr for i in range(stride)]
        faces=[]
        for j in range(len(pr)-1):
            for i in range(n):
                u=stride*j+i;v=stride*j+(i+1)%stride
                faces.append((u,v,v+stride,u+stride))
        if cut:
            faces.append(tuple(j*stride for j in reversed(range(len(pr)))))
            faces.append(tuple((j+1)*stride-1 for j in range(len(pr))))
        self.form(vs,faces,m,smooth)
    def band(self,x,y,z,r,w,h,m,n=36,start=0,span=TAU):
        self.lathe(x,y,[(r-w,z),(r,z),(r,z+h),(r-w,z+h),(r-w,z)],m,n,False,start,span)
    def orb(self,x,y,z,rx,ry,rz,m,n=10,k=6,t=0):
        v=[(x,y,z-rz)]
        for j in range(1,k):
            q=pi*(j/k-.5)
            v.extend(point(x,y,t,rx*cos(q)*cos(a),ry*cos(q)*sin(a),z+rz*sin(q)) for a in seq(n))
        v.append((x,y,z+rz));fs=[(0,(i+1)%n+1,i+1) for i in range(n)]
        for j in range(k-2):
            for i in range(n):
                p=1+n*j+i;q=1+n*j+(i+1)%n;fs.append((p,q,q+n,p+n))
        fs.extend((1+n*(k-2)+i,1+n*(k-2)+(i+1)%n,len(v)-1) for i in range(n))
        self.form(v,fs,m,True)
    def hip(self,x,y,z,a,b,a1,b1,h,m,n=4,angle=pi/4,eave=0):
        v=[]
        for dx,dy,dz in ((a,b,0),(a1,b1,h)):
            for t in seq(n):
                v.append((x+dx*cos(t+angle),y+dy*sin(t+angle),z+dz))
        self.form(v,[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],m)
    def pier(self,x,y,a,b,r=0.45,m='cream'):
        self.rod((x,y,a),(x,y,b),r,m,10,r*.86)
        for zz,rad,h,co in ((a,r*1.6,.3,'stone'),(a+.28,r*1.35,.18,'sandstone'),(b-.26,r*1.28,.19,'brass'),(b-.14,r*1.56,.19,'cream')):
            self.rod((x,y,zz),(x,y,zz+h),rad,co,10)

def arch(c,x,y,z,r,h,top,depth,wall='ivory',name='Vault',trim='brass',rot=0,legs=.8):
    """Freestanding hollow arch; span=2r, vertical jamb h, crown z+h+r."""
    w=Work(c,name,x,y,z,rot); d=depth/2; n=16
    for s in (-1,1):
        w.block(s*(r+legs/2),0,top/2,legs,depth,top,wall)
        for zz,hh,col,ext in [(.28,.56,'stone',.34),(h-.12,.32,'sandstone',.32),(h+.12,.16,trim,.4)]:
            w.block(s*(r+legs/2),0,zz,legs+ext,depth+ext,hh,col)
    # Spandrel panels following the underside of the semicircular vault.
    for i in range(n):
        a=pi*(1-i/n);b=pi*(1-(i+1)/n)
        u,v=r*cos(a),r*cos(b);p=h+r*sin(a);q=h+r*sin(b)
        w.extrude([(u,p),(v,q),(v,top),(u,top)],-d,d,wall)
        r1=r+.34
        w.extrude([(u,p),(v,q),(r1*cos(b),h+r1*sin(b)),(r1*cos(a),h+r1*sin(a))],-d-.16,d+.16,trim if i%2==0 else 'cream')
    for s in (-1,1):
        w.block(0,s*(d+.13),h+r+.12,.78,.36,.9,'gold')
    w.block(0,0,top+.11,r*2+legs*2+.32,depth+.46,.24,'cream')
    return w.finish()

def window(c,x,y,z,w,h,a=0,col='navy',trim='cream',name='Oriel'):
    # Local exterior points to -Y; deep glazed backing, arch, mullions, sill.
    o=Work(c,name,x,y,z,a);r=w/2;spring=h-r
    outline=[(-r,0),(r,0)]+[(r*cos(pi*i/10),spring+r*sin(pi*i/10)) for i in range(11)]
    o.extrude(outline,-.1,.12,col)
    for s in (-1,1):o.block(s*(r+.07),-.14,spring/2,.2,.4,spring+.06,trim)
    for i in range(10):
        a0=pi*i/10;a1=pi*(i+1)/10
        o.extrude([(rr*cos(t),spring+rr*sin(t)) for rr,t in ((r,a0),(r+.18,a0),(r+.18,a1),(r,a1))],-.32,.08,trim)
    o.block(0,-.21,-.03,w+.76,.66,.26,trim)
    o.block(0,-.155,spring,w+.03,.13,.1,'brass')
    o.block(0,-.16,h*.5,.095,.14,h,'brass')
    if w>1.6:
        for s in (-1,1):
            o.block(s*r*.49,-.15,spring*.5,.062,.11,spring,'brass')
            o.rod((0,-.14,spring),(s*r*.72,-.14,spring+r*.69),.047,'brass')
    return o.finish()

def flag(c,x,y,z,sz=1,cl='coral',a=0):
    o=Work(c,'Swallowtail pennant',x,y,z,a)
    o.rod((0,0,0),(0,0,4.7*sz),.078*sz,'gold',8)
    o.orb(0,0,4.72*sz,.17*sz,.17*sz,.22*sz,'gold')
    vs=[]
    for i in range(9):
        f=i/8
        vs.extend([(f*3.9*sz,.4*sz*sin(6*f),sz*(4.54-.52*f+.25*sin(5*f))),
                   (f*3.9*sz,.4*sz*sin(6*f),sz*(2.63+1.32*f+.25*sin(5*f)))])
    o.form(vs,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(8)],cl)
    o.finish()

def star(c,x,y,z,r,m='gold',t=0,vertical=False):
    o=Work(c,'Eight-point compass',x,y,z,t)
    p=[((r if i%4==0 else r*.66 if i%2==0 else r*.25)*cos(a),(r if i%4==0 else r*.66 if i%2==0 else r*.25)*sin(a)) for i,a in enumerate(seq(16))]
    o.extrude(p,-.055,.055,m,'xz' if vertical else 'xy')
    return o.finish()

def spire(c,x,y,z,r,h,color='deep_jade',rib='brass',hasflag=False):
    o=Work(c,'Fluted copper spire',x,y,z)
    pr=[(r*q,h*f) for q,f in [(1.04,0),(1.08,.035),(.92,.091),(.82,.17),(.6,.37),(.24,.8),(.044,1)]]
    o.lathe(0,0,pr,color,24)
    for u,v in (pr[0],pr[2],pr[4],pr[-2]):
        o.band(0,0,v,u+.085,.17,.12,rib,24)
    for t in seq(8):
        o.line([(u*cos(t),u*sin(t),v) for u,v in pr[1:]],max(.045,r*.011),rib,5)
    o.rod((0,0,h-.22),(0,0,h+.35),.18,'gold',10)
    o.orb(0,0,h+.4,.34,.34,.42,'gold')
    o.finish()
    if hasflag:flag(c,x,y,z+h+.6,min(r*.25,1.38),'coral',.19)

def tower(c,x,y,r,h,roofh,roof='deep_jade',windows=6,fl=False,z=.4,body='ivory'):
    o=Work(c,'Stone drum • belt courses',x,y,z)
    o.rod((0,0,0),(0,0,h),r,body,24)
    o.rod((0,0,0),(0,0,3.2),r*1.17,'sandstone',24,r*1.02)
    for hz,rr,d,m in ((.38,1.18,.36,'stone'),(3.13,1.072,.29,'cream'),(h*.49,1.04,.3,'limestone'),(h-.92,1.09,.5,'cream'),(h-.42,1.14,.44,'brass')):
        o.band(0,0,hz,r*rr,rr*r-r+.1,d,m,24)
    for t in seq(16):
        o.rod((r*.96*cos(t),r*.96*sin(t),h-1.95),(r*1.075*cos(t),r*1.075*sin(t),h-.76),.16,'sandstone',6,.32)
    o.finish()
    for j,a in enumerate(seq(windows)):
        for k,q in enumerate(([.23,.64] if h>22 else [.56])):
            w=min(r*.43,2.15)
            window(c,x+r*cos(a),y+r*sin(a),z+h*q,w,min(h*.21,5.4),a+pi/2,'light' if (j+2*k)%5==1 else 'navy')
    spire(c,x,y,z+h,r*1.145,roofh,roof,'brass',fl)

def clock(c,x,y,z,r):
    o=Work(c,'Astronomical clock',x,y,z)
    o.rod((0,.01,0),(0,-.27,0),r+.25,'brass',32)
    o.rod((0,-.28,0),(0,-.36,0),r,'navy',32)
    for i,t in enumerate(seq(12)):
        o.rod((r*.76*cos(t),-.42,r*.76*sin(t)),(r*.93*cos(t),-.42,r*.93*sin(t)),.085,'gold')
    for t,s in ((.81,.8),(2.59,.56)):
        o.rod((0,-.5,0),(r*s*cos(t),-.5,r*s*sin(t)),.13,'cream',8,.045)
    o.orb(0,-.54,0,.18,.1,.18,'gold')
    o.finish()

def pot(c,x,y,z,r=.8,co='flower'):
    o=Work(c,'Flower urn',x,y,z)
    o.rod((0,0,0),(0,0,r*.93),.53*r,'sandstone',10,.83*r)
    o.band(0,0,.82*r,.91*r,.24*r,.17*r,'cream',12)
    o.orb(0,0,r,.84*r,.84*r,.51*r,'grass_dark',8,4)
    for i,a in enumerate(seq(7)):
        o.orb(.6*r*cos(a),.6*r*sin(a),r*1.21,.235*r,.24*r,.25*r,'peach' if i%3==0 else co,6,4)
    o.finish()

def bridge(c,x,y,length,width,top=.55,a=0,col='limestone'):
    o=Work(c,'Waterside bridge',x,y,0,a)
    o.block(0,0,top-.18,width,length,.36,col)
    for s in (-1,1):
        u=s*(width*.5-.18)
        o.block(u,0,top+.92,.16,length,.2,'brass')
        o.block(u,0,top+.19,.25,length,.22,'sandstone')
        for j in range(int(length/1.4)+1):
            k=(j/int(length/1.4)-.5)*length
            o.block(u,k,top+.5,.21,.23,1.03,'cream')
        for j in (-1,1):
            o.block(u,j*length*.48,top+.63,.56,.56,1.26,'sandstone')
            o.orb(u,j*length*.48,top+1.47,.29,.29,.35,'light')
    o.finish()

def fountain(c,x,y,z,r):
    o=Work(c,'Scalloped fountain',x,y,z)
    o.rod((0,0,0),(0,0,.4),r,'sandstone',32)
    o.band(0,0,.38,r,.33,.25,'cream',32)
    o.rod((0,0,.39),(0,0,.54),r-.31,'water',32)
    o.rod((0,0,.52),(0,0,r*.63),r*.18,'cream',16,r*.09)
    o.rod((0,0,r*.53),(0,0,r*.63),r*.16,'gold',24,r*.47)
    o.band(0,0,r*.62,r*.47,.14,.14,'cream',24)
    o.rod((0,0,r*.62),(0,0,r*.69),r*.454,'water',24)
    o.rod((0,0,r*.6),(0,0,r*.97),r*.067,'brass',12)
    o.orb(0,0,r*1.02,r*.096,r*.096,r*.096,'gold',12)
    for i,a in enumerate(seq(8)):
        o.line([(r*(.45+.34*t/8)*cos(a),r*(.45+.34*t/8)*sin(a),r*.69+.15*r*math.sin(pi*t/8)-(.69*r-.55)*(t/8)**2) for t in range(9)],.065,'glass',5)
    o.finish()

def castle():
    x,y=-270,286
    c=facility('solstice-palace','曦环宫 · 七曜星堡','building',x,y,'环壕、敞开钟门、七座主塔、投影凸窗、花园内庭、穿堂及王座厅。',(x,245))
    # Rectangular water court with a shadowed masonry island, three access bridges.
    box('Canal sill',(x,y,.05),(98,80,.24),'sandstone',c)
    box('Sky moat',(x,y,.183),(95.8,78.2,.12),'water',c)
    box('Palace island',(x,y,.23),(78,64,.48),'limestone',c)
    box('Courtyard paving',(x,y,.48),(73.7,61,.06),'cream',c)
    bridge(c,x,y-36,12,14,.52)
    for s in (-1,1):
        bridge(c,x+s*44,y-3,12,7,.52,pi/2)
    for k in range(4):box('Arrival step',(x,243.2+k*.49,.15+.048*k),(14,.51,.12+.095*k),'limestone',c)
    # Clock gate: south-to-north walk-through bore, second floor set over the vault.
    arch(c,x,y-27,.51,5.8,7.0,22.2,8.6,'ivory','Clock gate • 11.6 m throughway','sandstone',legs=4.3)
    clock(c,x,y-31.38,18.2,3.31)
    for s in (-1,1):
        window(c,x+s*7.82,y-31.34,9.25,1.86,5.1,0,'light')
        window(c,x+s*7.82,y-31.34,16.1,1.72,4.2,0,'navy')
        lamp('Entry lantern',x+s*6.68,y-31.94,.5,c,5.05)
        # Ornamental hanging pennants on the towers, not in the entrance.
        u=x+s*13.2
        o=Work(c,'Guild banner',u,y-32.21,.5)
        o.rod((-1.52,0,18.8),(1.52,0,18.8),.095,'brass')
        o.extrude([(-1.19,13.58),(0,12.86),(1.19,13.58),(1.19,18.8),(-1.19,18.8)],-.09,.02,'coral')
        o.finish()
        star(c,u,y-32.37,16.41,.89,'gold',vertical=True)
    o=Work(c,'Clock French roof',x,y-27,22.88)
    o.hip(0,0,0,15,7.4,9.4,3.15,6.5,'teal')
    o.block(0,0,6.52,13.5,4.6,.32,'brass')
    o.finish()
    flag(c,x,y-27,29.33,1.03,'gold',.19)
    for s in (-1,1):
        # Projecting defensive drums and court wings. Upper volumes bridge real open passages.
        tower(c,x+s*13.2,y-27,5.12,30.8,13.4,'teal',8,True)
        tower(c,x+s*31,y-21,6.6,23.9,13.3,'deep_jade',8,False)
        tower(c,x+s*29.5,y+20,7.45,40.8,21.0,'teal',8,True)
        box('Bastion',(x+s*22.4,y-24.1,6.4),(13,6.4,12),'ivory',c)
        box('Bastion coping',(x+s*22.4,y-24.1,12.53),(14,7.05,.5),'sandstone',c)
        for j in (-1,0,1):
            window(c,x+s*22.4+j*2.84,y-27.34,4.08,1.54,4.8,0,'glass')
        for j in range(6):
            box('Crenel',(x+s*22.4+(j-2.5)*2.19,y-27.1,13.19),(1.2,1.04,1.28),'cream',c)
        for vv,d in ((-13,11),(8,15)):
            box('Chamber wing',(x+s*30,y+vv,8.35),(8.9,d,15.8),'ivory',c)
            roof_gable('Chamber slate',(x+s*30,y+vv,16.2),10.2,d+.72,5.7,'jade',c)
            for j in (-1,1):
                for b in (4.15,10.9):
                    for a in (-1,1):
                        window(c,x+s*30+a*4.49,y+vv+j*d*.22,b,1.7,3.75,pi/2*a,'glass' if a==s else 'navy')
        arch(c,x+s*30,y-3.5,.51,3.36,4.7,15.7,8.95,'ivory','Side court portal','sandstone',pi/2,.8)
        roof_gable('Side gate slate',(x+s*30,y-3.5,16.18),10.2,8.8,5.7,'jade',c)
        # Court arcades; each has an open ground floor behind the row.
        for j in range(5):
            yy=y-16+j*6.7
            arch(c,x+s*21.6,yy,.51,2.74,3.8,7.35,1.34,'limestone','Cloister arcade','cream',pi/2,.61)
        box('Cloister terrace',(x+s*23.47,y-2.6,8),(5.34,33.4,.56),'sandstone',c)
        for k in (-1,1):
            pot(c,x+s*17.5,y+k*9,.51,1.24,'lavender')
            tree('Palace cherry',x+s*15,y+k*7,.51,8.4,c,3)
        for k in (-11,0,11):
            bench('Royal garden',x+s*12.2,y+k,.51,c,rot=-s*pi/2)
        # Rear palace wings: gabled volutes, projecting glass bays and stone skirts.
        u=x+s*19.8
        box('Orangery wing',(u,y+20.7,12.22),(18.1,14.6,23.45),'ivory',c)
        box('Piano nobile',(u,y+20.7,10.8),(18.42,14.92,.58),'sandstone',c)
        roof_gable('Orangery gable',(u,y+20.7,23.9),19.55,16.2,11,'deep_jade',c)
        o=Work(c,'Shell tympanum',u,y+12.39,23.7)
        o.extrude([(-8.84,0),(8.84,0),(0,10.04)],-.26,.75,'limestone')
        o.line([(-9.54,-.4,.03),(0,-.4,10.88),(9.54,-.4,.03)],.29,'brass',8)
        o.finish()
        star(c,u,y+11.92,27.53,2.1,'gold',vertical=True)
        for j in (-1,1):
            window(c,u+j*5.93,y+13.36,13.25,1.98,6.8,0,'navy')
            window(c,u+j*5.93,y+13.36,3.27,1.98,5.2,0,'glass')
        cyl('Projecting oriel',(u,y+13.53,10.89),3.45,18.05,'sandstone',c,8,smooth=False)
        for a in (-pi/4,0,pi/4):
            for z in (4.16,12.7):window(c,u+3.45*sin(a),y+13.53-3.45*cos(a),z,1.85,5.68,a,'glass')
        spire(c,u,y+13.53,19.9,3.84,7.9,'teal')
    # Central grand hall: open-sided transparent front arcade and fully furnished throne dais.
    u=y+19.3
    for s in (-1,1):
        box('Great hall flank',(x+s*11.25,u,10.12),(.71,20.4,19.24),'limestone',c)
        for j in range(3):
            cyl('Star hall torch shaft',(x+s*8.05,u-5+j*5,2.61),.2,4.2,'brass',c,12)
            ico('Star hall glass',(x+s*8.05,u-5+j*5,4.8),(.47,.47,.68),'light',c)
    box('Great hall back',(x,u+10.03,10.12),(22.8,.64,19.24),'limestone',c)
    arch(c,x,u-9.82,.51,5.25,8,19.2,1.12,'cream','Great hall entrance','brass',legs=6.34)
    for s in (-1,1):
        window(c,x+s*8.5,u-10.4,6.13,2.5,7.47,0,'glass')
        star(c,x+s*8.5,u-10.54,16.24,1.2,'brass',vertical=True)
    box('Star hall ceiling',(x,u,19.89),(23.6,21.04,.5),'sandstone',c)
    box('Throne runner',(x,u-3.1,.545),(5.7,13.9,.06),'coral',c)
    for k in range(4):box('Throne dais',(x,u+5.74,.63+k*.33),(12-k*.55,6.28-k*.72,.35),'sandstone' if k%2==0 else 'cream',c)
    box('Sovereign seat',(x,u+6.22,2.31),(3.3,2.1,1.18),'coral',c,.16)
    box('High brass back',(x,u+7.15,4.02),(3.61,.4,4.32),'gold',c,.1)
    box('Velvet inlay',(x,u+6.83,4.09),(3.11,.33,3.7),'rose',c,.1)
    for s in (-1,1):
        box('Lion arm',(x+s*1.61,u+6.03,2.85),(.4,2.2,1.28),'brass',c,.08)
        pot(c,x+s*4.24,u+6.37,1.8,1.34,'flower')
    star(c,x,u+6.6,5.05,.76,'gold',vertical=True)
    for j in (0,1):
        cy=u-5.4+j*8
        cyl('Chandelier stem',(x,cy,16),.095,7.6,'brass',c,10)
        ring('Chandelier',(x,cy,12.28),2.55,.14,'gold',c,n=24)
        for a in seq(8):
            beam('Chandelier chain',(x,cy,14.82),(x+2.55*cos(a),cy+2.55*sin(a),12.28),.048,'brass',c,6)
            ico('Glass tulip',(x+2.55*cos(a),cy+2.55*sin(a),12.52),(.24,.24,.41),'light',c)
    tower(c,x,u,9.15,36.4,25.4,'deep_jade',12,True,z=20.12,body='cream')
    for j,a in enumerate(seq(4)):
        tower(c,x+9.33*cos(a+pi/4),u+9.33*sin(a+pi/4),2.64,17.2,10.45,'teal',4,False,20.12)
    # Court medallion and water garden. The two side aisles remain clear.
    cyl('Court medallion',(x,y-4,.54),8.5,.06,'sandstone',c,48)
    star(c,x,y-4,.62,8.35,'ivory')
    fountain(c,x,y-4,.65,4.4)
    for s in (-1,1):
        for t in (-1,1):lamp('Court torch',x+s*9.61,y-4+t*8.2,.51,c,5.5)

def queue(c,x,y,w,d,rot=0):
    """Slim serpentine waiting lane, open at both ends."""
    o=Work(c,'Brass queue rails',x,y,.17,rot)
    o.block(0,0,0,w+.9,d+.8,.12,'sandstone')
    for i in range(4):
        u=(i/3-.5)*w
        a=-d*.5+(1.8 if i==2 else 0);b=d*.5-(1.8 if i==1 else 0)
        for t in range(4):
            v=a+t*(b-a)/3
            o.rod((u,v,0),(u,v,1.1),.074,'ink')
            o.orb(u,v,1.14,.12,.12,.12,'gold',7,4)
        for z in (.43,1.04):o.rod((u,a,z),(u,b,z),.056,'brass')
    o.finish()

def round_rail(c,x,y,r,opening=.22,h=1.21):
    o=Work(c,'Guardrail • paired boarding gaps',x,y,.17)
    for s in (-1,1):
        a=0 if s>0 else pi
        for z in (.21,h):
            o.band(0,0,z,r,.13,.12,'brass',32,a-pi/2+opening,pi-2*opening)
        for j in range(29):
            t=a-pi/2+opening+j*(pi-2*opening)/28
            u,v=(r-.07)*cos(t),(r-.07)*sin(t)
            o.rod((u,v,0),(u,v,h+.14),.075,'jade')
            if j%4==0:o.orb(u,v,h+.22,.16,.16,.16,'gold',7,4)
    o.finish()

def horse(c,x,y,z,t,coat,saddle):
    o=Work(c,'Carousel mount • winged courser',x,y,z,t)
    # horse looks +X
    o.orb(0,0,0,1.27,.454,.55,coat,14,7)
    o.orb(-.74,0,.02,.67,.51,.58,coat)
    o.rod((.69,0,.01),(1.07,0,1.05),.53,coat,12,.31)
    o.orb(1.24,0,1.02,.552,.307,.346,coat,12)
    o.orb(1.63,0,.885,.31,.274,.239,'sandstone')
    for s in (-1,1):
        o.orb(1.33,s*.283,1.124,.062,.035,.063,'ink',7,4)
        o.rod((1.04,s*.15,1.2),(.97,s*.16,1.64),.15,coat,7,.015)
        for k in (-1,1):
            p=(k*.77,s*.22,-.21); q=(k*.89+s*.29,s*.27,-.84 if s>0 else -.62)
            end=(k*1.22+s*.36,s*.31,-1.36 if s>0 else -1.1)
            o.rod(p,q,.17,coat,8,.13);o.rod(q,end,.14,coat,8,.099)
            o.rod(end,(end[0]+.08,end[1],end[2]-.16),.13,'brass',8,.167)
        for j in range(3):
            o.rod((.18,s*.32,.08+j*.115),(-1.3+j*.18,s*(.54+j*.08),.54+j*.355),.211,'cream' if j!=1 else 'brass',9,.03)
        o.line([(1.62,s*.28,.95),(.87,s*.47,.66),(.41,s*.41,.7)],.037,'brass')
    o.rod((1.19,0,1.31),(1.54,0,2.01),.139,'gold',9,.01)
    o.rod((-.93,0,.29),(-1.61,0,.02),.28,saddle,10,.23)
    o.rod((-1.61,0,.02),(-1.99,.16,-.65),.23,saddle,10,.04)
    o.orb(-.26,0,.49,.57,.43,.16,saddle)
    o.orb(-.75,0,.61,.16,.43,.24,'gold')
    o.line([(.35,0,.43),(.35,0,.95),(.35,.35,.95)],.055,'brass')
    o.finish()

def carousel():
    x,y=-321,192
    c=facility('winged-courser','逐光翼马回旋厅','ride',x,y,'双圈二十四匹独角翼马，二十瓣鎏金帐篷、明镜转鼓及候乘栏杆。',(x,163))
    cyl('Rose roundel',(x,y,.072),22.7,.174,'limestone',c,64)
    cyl('Stepped deck',(x,y,.291),18.4,.31,'sandstone',c,64)
    cyl('Rotating platform',(x,y,.566),17.33,.27,'wood',c,64)
    cyl('Inlaid board',(x,y,.718),16.8,.058,'lightwood',c,64)
    o=Work(c,'Deck and drum inlays',x,y)
    for r in (5.9,8.22,11.42,15.65,16.55):o.band(0,0,.735,r,.18,.045,'gold',60)
    for i,a in enumerate(seq(20)):
        o.rod((5*cos(a),5*sin(a),.76),(16.5*cos(a),16.5*sin(a),.76),.042,'sandstone')
    o.rod((0,0,.7),(0,0,8.6),4.91,'teal',20)
    for z,r,h,m in [(.75,5.32,.42,'brass'),(1.17,5.05,.63,'coral'),(1.8,5.18,.23,'gold'),(7.2,5.25,.26,'gold'),(7.46,5.56,1.18,'coral')]:
        o.band(0,0,z,r,.92,h,m,40)
    o.finish()
    for i,a in enumerate(seq(10)):
        window(c,x+4.92*cos(a),y+4.92*sin(a),2.52,1.72,3.78,a+pi/2,'glass','gold','Turntable mirrors')
    o=Work(c,'Canopy ribs and festoons',x,y)
    for i,a in enumerate(seq(20)):
        a1=a+TAU/20;mid=(a+a1)*.5
        o.lathe(0,0,[(18.55,8.88),(17.85,9.7),(12.6,11.27),(7,13.8),(3.95,16.65),(2.8,16.76)],'coral' if i%2 else 'cream',4,False,a,TAU/20)
        o.line([(18.53*cos(a),18.53*sin(a),8.95),(17.86*cos(a),17.86*sin(a),9.74),(12.6*cos(a),12.6*sin(a),11.33),(7*cos(a),7*sin(a),13.86),(3.91*cos(a),3.91*sin(a),16.71)],.11,'brass')
        o.rod((4.6*cos(a),4.6*sin(a),8.12),(18.31*cos(a),18.31*sin(a),8.62),.18,'gold')
        o.rod((16.5*cos(a),16.5*sin(a),.75),(16.5*cos(a),16.5*sin(a),8.98),.16,'jade',8)
        for z in (1.08,7.54,8.3):
            o.rod((16.5*cos(a),16.5*sin(a),z),(16.5*cos(a),16.5*sin(a),z+.27),.275,'gold')
        o.orb(18.35*cos(a),18.35*sin(a),7.38,.29,.29,.37,'light',8,5)
        pts=[(18.53*cos(t),18.53*sin(t),8.22-.8*sin(pi*k/8)) for k,t in enumerate([a+(a1-a)*j/8 for j in range(9)])]
        o.line(pts,.09,'gold')
        for p in pts[1::2]:o.orb(*p,.112,.112,.11,'light',6,4)
        for k in range(8):
            p,q=pts[k:k+2]
            o.form([p,q,(q[0],q[1],8.97),(p[0],p[1],8.97)],[(0,1,2,3)],'teal')
        o.orb(18.52*cos(mid),18.52*sin(mid),8.38,.46,.46,.49,'gold',8,5)
    o.band(0,0,8.76,18.76,.56,.46,'brass',80)
    o.band(0,0,16.54,4.05,1.62,.38,'brass',32)
    o.finish()
    spire(c,x,y,16.87,3.78,4.7,'deep_jade','gold',True)
    for k,(n,r) in enumerate(((14,13.74),(10,9.14))):
        for i,a in enumerate(seq(n)):
            a+=k*.28; u=x+r*cos(a);v=y+r*sin(a)
            cyl('Polished slide pole',(u,v,4.71),.082,7.98,'gold',c,10)
            horse(c,u,v,2.52+.54*(1+sin(5*a)),a+pi/2,('cream','peach','ivory','mint')[i%4],('coral','teal','lavender')[i%3])
    round_rail(c,x,y,19.55)
    queue(c,x,y-24.42,7.4,8.77)
    for s in (-1,1):
        for k in (-1,1):pot(c,x+15*s,y+16*k,.148,1.28,'coral')
        lamp('Music lantern',x+5.23*s,y-21,.16,c,5)
    path_strip('Winged ride queue',[(x,148),(x,166)],7.9,.124,'limestone',c)
    path_strip('Winged ride exit',[(x,210),(x,234)],7.9,.125,'limestone',c)

def cup(c,x,y,z,a,co):
    o=Work(c,'Porcelain cabin',x,y,z,a)
    o.rod((0,0,0),(0,0,.18),2.48,'cream',28,2.65)
    o.band(0,0,.17,2.65,.22,.14,'gold',28)
    o.rod((0,0,.17),(0,0,.45),1.47,co,24)
    o.rod((0,0,.45),(0,0,.52),1.39,'lightwood',24)
    pr=[(1.33,.41),(1.78,.67),(2.03,1.33),(2.1,1.97),(1.95,1.98),(1.9,1.37),(1.64,.79),(1.22,.5)]
    o.lathe(0,0,pr,co,30,True,-1.22,TAU-.82)
    o.band(0,0,1.9,2.14,.23,.15,'gold',30,-1.22,TAU-.82)
    o.band(0,0,1.51,2.075,.12,.122,'cream',30,-1.22,TAU-.82)
    o.band(0,0,.72,1.63,.54,.27,'cream',22,-.8,TAU-1.68)
    o.rod((0,0,.52),(0,0,1.28),.16,'brass',10)
    o.rod((0,0,1.28),(0,0,1.39),.52,'gold',14)
    o.line([(2.24+.67*cos(-2.14+4.4*i/14),0,1.32+.68*sin(-2.14+4.4*i/14)) for i in range(15)],.14,'gold',8)
    for j in range(7):
        a=-.94+j*.784
        o.orb(1.95*cos(a),1.95*sin(a),1.21,.168,.168,.2,'cream',7,4)
    o.finish()

def teacups():
    x,y=-216,193
    c=facility('azalea-china','杜鹃瓷旋舞','ride',x,y,'三座卫星盘、十二只开口描金杯、中心花茶壶与流光茶汤。',(x,165))
    for rr,z,h,col in [(22.5,.08,.17,'limestone'),(18.99,.24,.23,'sandstone'),(18.4,.41,.19,'rose'),(17.9,.539,.09,'cream')]:
        cyl('Porcelain turntable',(x,y,z),rr,h,col,c,64)
    for j,t in enumerate(seq(3)):
        t+=pi/2;u=x+10.67*cos(t);v=y+10.67*sin(t)
        cyl('Satellite disc',(u,v,.64),6.91,.14,('mint','peach','lavender')[j],c,40)
        for i,a in enumerate(seq(4)):
            a+=.32*t
            cup(c,u+4.22*cos(a),v+4.22*sin(a),.71,a-.82,('teal','coral','lavender','mint')[(i+j)%4])
    o=Work(c,'Giant rosewater pot',x,y)
    o.rod((0,0,.53),(0,0,1.14),3.03,'brass',24,2.63)
    o.orb(0,0,3.29,3.55,3.55,2.89,'teal',28,15)
    o.band(0,0,3.52,3.59,.18,.28,'cream',36)
    o.rod((0,0,5.22),(0,0,5.75),2.64,'brass',24,2.78)
    o.rod((0,0,5.75),(0,0,6.57),2.83,'coral',32,1.09)
    o.orb(0,0,6.77,.74,.74,.76,'gold',12,8)
    o.line([(-3.04-1.75*cos(-1.85+i*3.69/20),0,3.61+2.11*sin(-1.85+i*3.69/20)) for i in range(21)],.31,'brass',9)
    o.rod((1.89,0,2.56),(4.7,0,4.33),1.24,'teal',16,.69)
    o.rod((4.7,0,4.33),(5.79,0,6.66),.69,'teal',16,.42)
    o.rod((5.79,0,6.66),(6.28,0,7.06),.43,'gold',16,.62)
    for a in seq(11):
        o.orb(3.34*cos(a),3.34*sin(a),2.5,.27,.27,.35,'peach',8,5)
    o.finish()
    round_rail(c,x,y,19.65)
    queue(c,x,y-24.55,7.4,8.7)
    path_strip('Porcelain approach',[(x,148),(x,170)],8.3,.123,'limestone',c)
    path_strip('Porcelain exit',[(x,211),(x,234)],8.3,.127,'limestone',c)
    for s in (-1,1):
        for k in (-1,1):pot(c,x+s*15.5,y+k*15.5,.16,1.29,'flower')
        lamp('Tea light',x+s*5.3,y-22,.16,c,5)

def rail_points(keys,per=14):
    v=[Vector(a) for a in keys];pts=[]
    for i in range(len(v)):
        a,b,d,e=[v[(i+j)%len(v)] for j in (-1,0,1,2)]
        for k in range(per):
            t=k/per
            pts.append(((1-t)**3*a+(3*t**3-6*t*t+4)*b+(-3*t**3+3*t*t+3*t+1)*d+t**3*e)/6)
    return pts

def coaster():
    x,y=-371,105
    c=facility('oriole-express','金莺山谷列车','ride',x,y,'亲子缓坡过山车，闭合双轨、三角支架、羽翼金莺车队及可进入的乘降长廊。',(x-21,70))
    # A C2-continuous centreline leaves the boarding straight tangent to both
    # platforms, without the overshoot of interpolating cardinal splines.
    # Its closed twin rails retain the 295.1 m route and approx. 14 m crest.
    path=[(-36,-21,1.4),(-24,-21,1.4),(-11,-21,1.4),(-5,-21,1.4),
          (5.25,-19.6,2.2),(17.13,-10.92,5.6),(30.05,-10.64,8.3),
          (37.58,-19.49,7.6),(47.44,-20.95,5.8),(56.9,-13.66,5.2),
          (56.26,4.29,7.8),(45.22,20.51,12.4),(25.79,22.2,14.35),
          (9.47,9.44,8.7),(-6.05,-1.06,5.4),(-20.59,6.83,9.5),
          (-34.87,21.43,16.05),(-50.68,19.79,10.7),(-56.75,3.6,7.2),
          (-55.74,-11.43,3.9),(-48.13,-20.08,1.7),(-41,-21,1.4)]
    pts=rail_points(path)
    n=len(pts); tangents=[(pts[(i+1)%n]-pts[i-1]).normalized() for i in range(n)]
    axis=[v.cross(Vector((0,0,1))).normalized() for v in tangents]
    o=Work(c,'Railway • double rails and spine',x,y)
    for s in (-1,1):
        o.line([p+v*(s*.78) for p,v in zip(pts,axis)],.113,'gold',8,True)
    o.line([p-Vector((0,0,.44)) for p in pts],.241,'teal',9,True)
    distance=0.;last=-5.;prev=-3.;su=Work(c,'Railway • tied trestles',x,y)
    for i,(p,v) in enumerate(zip(pts,axis)):
        distance+=(p-pts[i-1]).length
        if distance-prev>1.31:
            prev=distance
            o.rod(p+v*.9,p-v*.9,.109,'coral',7)
            for s in (-1,1):o.rod(p+v*.7,p-Vector((0,0,.45)),.076,'coral')
        if distance-last>6.3:
            last=distance
            q=p-Vector((0,0,.5));base=Vector((p.x,p.y,.22))
            for s in (-1,1):
                b=base+s*v*min(2.35,p.z*.18)
                su.rod(q,b,.21,'deep_jade',8,.29)
                su.rod(b-Vector((0,0,.22)),b+Vector((0,0,.25)),.62,'stone',8)
            if p.z>5:su.rod(q*.58+base*.42-v*.065*p.z,q*.58+base*.42+v*.065*p.z,.145,'brass')
    o.finish();su.finish()
    c['track_length_m']=round(distance,1);c['track_peak_m']=round(max(a.z for a in pts),2)
    # Five articulated goldfinch cars on the straight approach.
    for j in range(5):
        u=x-11.9-j*3.68
        o=Work(c,'Oriole carriage '+str(j+1),u,y-21,1.4)
        o.block(0,0,.38,3.25,1.95,.42,'deep_jade')
        o.orb(0,0,.8,1.74,1.12,.53,'peach',18,8)
        o.block(.02,0,1.17,2.82,2.02,.26,'coral')
        for s in (-1,1):
            for dx in (-1.07,1.08):
                o.rod((dx,s*.58,.27),(dx,s*.95,.27),.223,'ink',12)
            o.block(-.52,s*.47,1.62,.28,.77,1.19,'navy')
            o.block(-.51,s*.47,2.28,.28,.62,.33,'brass')
            o.block(-.12,s*.47,1.32,.82,.69,.34,'navy')
            o.line([(.28,s*.8,1.13),(.29,s*.8,1.7),(.29,s*.15,1.7),(.29,s*.15,1.13)],.07,'gold')
            for k in range(3):
                o.rod((.59,1.03*s,.84),(-1.67+.16*k,(1.31+.11*k)*s,.88+.32*k),.18,'gold' if k==1 else 'cream',8,.035)
        if j==0:
            o.orb(1.24,0,1.48,.72,.79,.75,'gold',16,9)
            o.rod((1.72,0,1.42),(2.48,0,1.33),.32,'coral',9,.005)
            for s in (-1,1):o.orb(1.6,s*.55,1.69,.17,.14,.16,'ink')
        o.finish()
    box('South boarding platform',(x-23.6,y-24.91,.88),(27.5,4.63,1.76),'sandstone',c)
    box('North alighting platform',(x-23.6,y-17.3,.88),(27.5,4.21,1.76),'limestone',c)
    for s in (-1,1):
        for j in range(6):
            u=x-36.8+j*5.3
            cyl('Station post',(u,y-21+s*5.14,4.24),.22,5.03,'deep_jade',c,10)
        for k in range(8):
            box('Station steps',(x-23.4,y-21+s*(9.6-k*.46),.13+k*.1),(6.9,.51,.26+k*.2),'sandstone',c)
        fence('Platform edge',[(x-36.7,y-21+s*5.63,1.76),(x-27.1,y-21+s*5.63,1.76)],c)
        fence('Platform edge',[(x-19.9,y-21+s*5.63,1.76),(x-10,y-21+s*5.63,1.76)],c)
    o=Work(c,'Butterfly station roof',x-23.6,y-21,6.72)
    o.hip(0,0,0,21,9.42,17,1.84,3.15,'teal')
    o.block(0,0,3.17,24.2,2.72,.28,'gold')
    for j in range(-2,3):o.orb(j*5.4,-6.12,.03,.32,.32,.42,'light')
    o.finish()
    for j in (-1,1):flag(c,x-23.6+j*10.75,y-21,10.01,.96,'coral')
    path_strip('Station walk',[(x-23.4,65),(x-23.4,77)],7.2,.16,'limestone',c)
    path_strip('Station exit',[(x-23.4,94.6),(x-23.4,102),(x-5,115),(x-5,148)],5.1,.15,'limestone',c)
    queue(c,x-11.6,72.01,8.1,8.87,pi/2)
    path_strip('Holding pen connection',[(x-23.4,70),(x-11.4,70)],5.1,.152,'limestone',c)
    # Ornamental meadow and shade grove, kept away from the track.
    for u,v in ((-41,-3),(-34,-6),(-35,4),(-30,1),(-14,-10),(4,-8),(22,0),(31,5),(43,1),(39,9)):
        tree('Oriole grove',x+u,y+v,0,6.85+u%4,c,(u+3)%5)
    for u in (-46,-31,-17,13,28,43):tree('Valley poplar',x+u,y+29.6,0,8.2+u%3,c,int(u%5))
    for s in (-1,1):
        fence('Garden edge',[(x+s*61,77,.08),(x+s*61,137,.08)],c,1.22,4.5,'jade')

def amphitheatre():
    x,y=-394,201
    c=facility('opal-bandshell','贝光露天乐台','building',x,y,'弧形扇座、三条无顶通道、八道贝壳声学拱；舞台上陈列钢琴和弦乐谱架。',(x,161))
    cyl('Stage apron',(x,y,.077),23,.16,'limestone',c,56)
    cyl('Orchestra platform',(x,y,1.13),14.68,2.1,'sandstone',c,48)
    cyl('Acoustic maple',(x,y,2.22),14.79,.16,'lightwood',c,48)
    # Successive tilted half ellipses form a ribbed, scalloped concert shell.
    o=Work(c,'Pearlescent acoustic shell',x,y,2.29)
    prev=None
    for j in range(9):
        t=j*pi/16
        line=[(15.5*cos(a),15.5*sin(a)*cos(t),18.55*sin(a)*sin(t)) for a in (pi*k/32 for k in range(33))]
        o.line(line,.206,'brass',7)
        if prev:
            for i in range(32):
                o.form([prev[i],line[i],line[i+1],prev[i+1]],[(0,1,2,3)],('ivory','peach','cream','mint')[j%4])
        prev=line
    for a in (pi*k/8 for k in range(1,8)):
        o.orb(15.5*cos(a),-.21,18.55*sin(a),.32,.4,.33,'light')
    o.finish()
    for side in (-1,1):
        for i in range(7):box('Stage stair',(x+side*(15.35-.45*i),y-7.2,.18+i*.154),(1.35,3.45,.36+i*.308),'limestone',c)
        for n in range(3):
            u=x+side*(5+n*2.7)
            beam('Music stand',(u,y-2,2.28),(u,y-2,3.53),.065,'ink',c,8)
            box('Music score',(u,y-2,3.59),(.98,.085,.68),'cream',c,rot=(.33,0,0))
    piano=Work(c,'Grand piano',x,y-2.8,2.31)
    for u,v in ((-1.6,-.54),(1.6,-.54),(-.55,2.05)):piano.rod((u,v,0),(u,v,1.03),.12,'ink',8)
    piano.block(0,.01,1.18,3.45,1.62,.53,'navy')
    piano.orb(-.51,.97,1.19,1.14,1.7,.24,'ink',14,6)
    piano.block(0,-.92,1.22,3.31,.53,.13,'white')
    for i in range(16):piano.block((i-7.5)*.19,-.87,1.32,.065,.36,.09,'ink')
    piano.finish()
    # Three blocks of risers, with central and side aisles, face inward.
    o=Work(c,'Raked auditorium',x,y,.05)
    for k in range(8):
        r=18.52+k*2.03;h=.38+k*.43
        for a,b in ((-.955,-.096),(.096,.955)):
            o.band(0,0,0,r+1.01,2.1,h,'sandstone' if k%2==0 else 'limestone',18,a-pi/2,b-a)
            count=int(r*(b-a)/1.23)
            for j in range(count):
                t=a+(b-a)*(j+.5)/count-pi/2
                o.block(r*cos(t),r*sin(t),h+.29,.92,.67,.54,'wood',t+pi/2)
                o.block((r+.33)*cos(t),(r+.33)*sin(t),h+.7,.95,.13,.74,('teal','coral','teal','deep_jade')[k%4],t+pi/2)
        for a in (-1.055,0,1.055):
            for j in (-1,1):
                o.band(0,0,0,r+.5+j*.51,1.02,h-.18*(j<0),'stone',5,a-pi/2-.091,.182)
    o.finish()
    path_strip('Bandshell grand stair',[(x,148),(x,169)],7.4,.141,'limestone',c)
    for s in (-1,1):
        path_strip('Stage wings',[(x+s*20,234),(x+s*20,196),(x+s*31,181)],6.1,.123,'limestone',c)
        for k in (-1,1):
            tower(c,x+s*25,y+k*7.3,2.4,9,5.2,'teal',4,False,z=.1)
            lamp('Promenade lantern',x+s*17,y+k*6,.17,c,5.8)
        for k in range(3):tree('Amphitheatre laurel',x+s*31.83,y-3+k*11,.0,8.4+k,c,3 if k==0 else 0)

def observatory():
    x,y=-148,192
    c=facility('heavens-dome','极夜天象馆','building',x,y,'分瓣铜穹、黄道十二星环、折射望远镜、柱廊与朝南台阶。',(x,164))
    for r,z,h,m in [(24.5,.09,.18,'sandstone'),(21.5,.31,.29,'limestone'),(20.5,.54,.23,'cream'),(19.43,.78,.29,'sandstone'),(18.53,1.02,.21,'limestone')]:
        cyl('Mosaic plinth',(x,y,z),r,h,m,c,48)
    cyl('Planetarium rotunda',(x,y,7.04),13.42,11.92,'ivory',c,32)
    o=Work(c,'Colonnade and entablature',x,y)
    for a in seq(20):
        if abs(a-1.5*pi)<.25:continue
        o.pier(16.92*cos(a),16.92*sin(a),1.07,12.54,.53)
    for z,rad,d,h,m in [(12.54,18.1,6,.88,'cream'),(13.41,18.38,6,.41,'brass'),(13.81,17.4,5,1.21,'teal'),(15,17.6,6,.22,'brass')]:
        o.band(0,0,z,rad,d,h,m,48)
    o.finish()
    for i,a in enumerate(seq(16)):
        window(c,x+13.44*cos(a),y+13.44*sin(a),1.18 if i==12 else 3.2,3.52 if i==12 else 2.45,8.32 if i==12 else 6.18,a+pi/2,'wood' if i==12 else 'navy','cream')
    arch(c,x,y-16.6,1.08,3.82,6.05,11.35,2.76,'ivory','Meridian portico','brass',legs=1.12)
    o=Work(c,'Split copper cupola',x,y,15.17)
    for j in range(24):
        a=j*TAU/24
        pr=[(15.4*cos(pi*.5*k/15),14.4*sin(pi*.5*k/15)) for k in range(16)]
        col='navy' if j in (16,17) else 'teal' if j%2==0 else 'jade'
        o.lathe(0,0,pr,col,4,True,a,TAU/24)
        o.line([(r*cos(a),r*sin(a),z+.04) for r,z in pr],.104,'gold',6)
    for i,t in enumerate(seq(12)):
        u=17.48*cos(t);v=17.48*sin(t)
        o.orb(u,v,-.74,.45,.45,.47,'light',8,4)
    # Cylindrical barrel, lens hood and rings point into the south-west sky.
    p=Vector((-2.77,-8.73,9.84));d=Vector((-.268,-.826,.5)).normalized()
    o.rod(p,p+d*12,1.18,'navy',20,1.58)
    for k in (3.75,6.7,10,12):
        o.rod(p+d*k,p+d*(k+.42),1.28+.04*k,'brass',20)
    o.rod(p+d*12.38,p+d*12.48,1.58,'glass',20)
    o.finish()
    cyl('Astrolabe axle',(x,y,32.7),.175,7.92,'gold',c,12)
    for ax in ('X','Y','Z'):ring('Celestial brass',(x,y,33.18),3.87,.135,'gold',c,ax,44)
    ico('Pole star',(x,y,33.18),1.28,'light',c,2)
    star(c,x,y-16.88,12.3,1.65,'gold',vertical=True)
    path_strip('Planetarium promenade',[(x,148),(x,174)],9.6,.126,'limestone',c)
    path_strip('Planetarium side walk',[(x,211),(x,234)],7.5,.127,'limestone',c)
    path_strip('Lateral star gallery',[(x+18,201),(-117,211)],6.7,.125,'limestone',c)
    for s in (-1,1):
        for j in (-1,1):pot(c,x+s*16.98,y+j*16.95,.14,1.39,'lavender')

def pagoda():
    x,y=-171,293
    c=facility('seven-cloud-pagoda','七重云阙与卧虹桥','building',x,y,'七层起翘瓦檐、飞角铜铃、回廊、莲池与三座游桥。',(x,250))
    cyl('Lotus stone bank',(x,y,.105),38.1,.21,'sandstone',c,72)
    cyl('Lotus pond',(x,y,.206),36.96,.12,'water_deep',c,72)
    cyl('Moongate island',(x,y,.33),23.1,.6,'limestone',c,48)
    for s in (-1,1):bridge(c,x+s*30.2,y,17.21,5.13,.64,pi/2,'lightwood')
    bridge(c,x,y-30.4,17.8,8.82,.64,0,'lightwood')
    for i in range(4):
        cyl('Ceremonial step',(x,y,.65+i*.26),18.13-i*1.23,.27,'sandstone' if i%2==0 else 'ivory',c,8,smooth=False)
    for k in range(7):
        z=1.56+k*5.73;r=11.2-k*.96
        o=Work(c,'Cloud gallery • tier '+str(k+1),x,y,z)
        o.rod((0,0,0),(0,0,5.74),r*.69,'terra',8)
        o.band(0,0,0,r+.5,r*.45,.46,'lightwood',8)
        for j,a in enumerate(seq(8)):
            u,v=r*cos(a),r*sin(a)
            o.pier(u,v,.28,4.33,.315 if k==0 else .23,'terra')
            t=a+pi/4;b=(r*cos(t),r*sin(t))
            if j not in (5,6) or k>0:
                for h in (.55,1.51):o.rod((u,v,h),(*b,h),.099,'brass')
                for n in range(1,6):
                    q=n/6;uu=u*(1-q)+b[0]*q;vv=v*(1-q)+b[1]*q
                    o.rod((uu,vv,.55),(uu,vv,1.51),.074,'terra')
            # Recurved copper eaves, each faceted into six ribs, tips cast up.
            def tip(g,t):
                q=(1-g)*r*.57+g*(r+2.58)
                return ((cos(a)*(1-t)+cos(a+pi/4)*t)*q,(sin(a)*(1-t)+sin(a+pi/4)*t)*q,6.65-2.92*g+1.63*g**4*abs(2*t-1)**2)
            for n in range(6):
                q=n/6;v2=(n+1)/6
                for l in range(4):
                    p0=l/4;p1=(l+1)/4
                    o.form([tip(p0,q),tip(p1,q),tip(p1,v2),tip(p0,v2)],[(0,1,2,3)],'teal' if k%2 else 'deep_jade')
                o.rod(tip(1,q),tip(1,v2),.12,'brass')
            o.line([tip(l/4,0) for l in range(5)],.124,'gold')
            uu,vv,zz=tip(1,0)
            o.rod((uu,vv,zz),(uu,vv,zz-.7),.049,'gold')
            o.orb(uu,vv,zz-.76,.218,.218,.29,'light',8,5)
        o.finish()
        for j,a in enumerate(seq(8)):
            a+=pi/8
            window(c,x+r*.64*cos(a),y+r*.64*sin(a),z+.53 if j==5 and k==0 else z+1.19,min(r*.29,1.97),3.22 if k==0 else 2.64,a+pi/2,'wood' if j==5 and k==0 else 'navy','brass','Cloud lattice')
    spire(c,x,y,42.12,3.47,6.77,'deep_jade')
    o=Work(c,'Stacked lotus finial',x,y,47.6)
    for k in range(7):
        o.rod((0,0,k*.51),(0,0,k*.51+.49),.27,'gold',10)
        o.orb(0,0,k*.51,.86-.089*k,.86-.089*k,.19,'gold',12,4)
    o.finish()
    o=Work(c,'Lotus shoals',x,y,.278)
    for k in range(52):
        t=k*2.411;r=24.8+(k*7%11)
        if abs(sin(t))<.14 or abs(cos(t))<.2:continue
        u,v=r*cos(t),r*sin(t)
        o.orb(u,v,.06,1.22,1.04,.103,'leaf' if k%2 else 'grass_dark',10,4,t)
        if k%3:
            for a in seq(6):o.orb(u+.32*cos(a),v+.32*sin(a),.29,.37,.22,.29,'flower' if k%2 else 'cream',7,4,a)
            o.orb(u,v,.51,.17,.17,.15,'gold',7,4)
    o.finish()
    path_strip('Lotus approach',[(x,234),(x,255)],9,.137,'limestone',c)
    for s in (-1,1):
        path_strip('Lotus wing',[(x+37*s,y),(x+53*s,y)],6.4,.141,'limestone',c)
        for k in (-1,1):
            tree('Blossom',x+33*s,y+26*k,.0,11.5,c,3)
            tree('Bamboo crown',x+38*s,y+23*k,.0,8.6,c,0)
            lamp('Lotus edge',x+28*s,y+27*k,0,c,4.4)

def gondola(c,x,y,a):
    o=Work(c,'Gilded gondola',x,y,.26,a)
    for i in range(12):
        t=i/12;u=(i+1)/12
        def side(q,s,z):
            return ((q-.5)*12,s*1.17*sin(q*pi)**.54,z+abs(2*q-1)**4*1.02)
        for s in (-1,1):
            o.form([side(t,s,.0),side(u,s,0),side(u,s,.7),side(t,s,.7)],[(0,1,2,3)],'navy')
            o.rod(side(t,s,.73),side(u,s,.73),.095,'brass')
        o.form([side(t,1,.17),side(t,-1,.17),side(u,-1,.17),side(u,1,.17)],[(0,1,2,3)],'wood')
    for k in (-1,1):o.block(k*1.85,0,.57,.98,1.71,.32,'coral')
    o.rod((-3.2,.64,.78),(1.7,-2.74,.01),.088,'lightwood')
    o.finish()

def venice():
    x,y=-171,105
    c=facility('apricot-loggia','杏金水巷宫','building',x,y,'九跨实心拱券骑楼、海风露台、穹顶钟楼和运河贡多拉。',(x,82))
    box('Quay',(x,y,.11),(87,65,.22),'limestone',c)
    box('Canal',(x,y-13,.22),(84,19,.11),'water',c)
    for s in (-1,1):
        bridge(c,x+s*24,y-13,21.9,6.2,.55)
        gondola(c,x+s*10,y-12+s*2,s*.17)
        for j in range(3):pot(c,x+s*(7.3+j*5.1),y-25.9,.23,.76,'flower')
    for j in range(9):
        u=x-31+j*6.4
        arch(c,u,y+.36,.25,2.61,4.91,8.42,2.1,'ivory','Water arcade','sandstone',legs=.59)
        arch(c,u,y+10.8,.25,2.61,4.91,8.42,1.63,'peach','Court arcade','cream',legs=.59)
        window(c,u,y+2.37,10.58,2.04,4.64,0,'navy','cream')
        window(c,u,y+2.37,17.1,1.78,3.47,0,'light' if j%4==0 else 'glass','cream')
        if j%2==0:
            box('Juliet balcony',(u,y+1.36,10.14),(4.68,2.49,.39),'cream',c)
            fence('Balcony',[(u-2.14,y+2.26,10.32),(u-2.14,y+.28,10.32),(u+2.14,y+.28,10.32),(u+2.14,y+2.26,10.32)],c,1.14,1.03,'brass')
    box('Loggia terrace',(x-5.4,y+10.54,8.94),(58.6,23.6,.65),'sandstone',c)
    box('Apricot salon',(x-5.4,y+12.62,15.54),(57.44,20.36,12.72),'peach',c)
    box('Cornice',(x-5.4,y+12.52,16.24),(57.96,20.84,.39),'cream',c)
    box('Eave course',(x-5.4,y+12.6,21.81),(58.33,21,.55),'sandstone',c)
    o=Work(c,'Hipped tile roofs',x-5.4,y+12.6,22.08)
    o.hip(0,0,0,42.5,15.8,31,2,6.2,'terra')
    o.block(0,0,6.24,44.3,3.07,.35,'brass')
    for j in (-1,1):
        o.block(j*17.4,4.14,5.28,1.9,1.9,5.1,'sandstone')
        o.block(j*17.4,4.14,7.83,2.43,2.43,.44,'cream')
    o.finish()
    for s in (-1,1):
        for j in range(4):window(c,x-5.4+s*28.76,y+5.85+j*4.44,11.42,1.97,5.3,s*pi/2,'navy','cream')
    # Brick campanile with four open belfry arches and four clock faces.
    u,v=x+31.77,y+10.6
    box('Campanile',(u,v,13.28),(11.66,11.66,26.3),'terra',c)
    for z in (.61,4.32,17.42,26.29,34.53):
        box('White string course',(u,v,z),(12.51,12.51,.74),'cream',c)
    for j in range(4):
        t=j*pi/2
        px,py,_=point(u,v,t,0,-5.23)
        arch(c,px,py,26.55,3.15,3.88,7.62,1.14,'cream','Open belfry','sandstone',t,2.68)
        window(c,u+5.89*sin(t),v-5.89*cos(t),6.72,2.41,7.1,t,'navy','cream')
    clock(c,u,v-5.89,21.86,2.78)
    o=Work(c,'Campanile crown',u,v,34.87)
    o.hip(0,0,0,9.27,9.27,.5,.5,12.6,'jade')
    o.rod((0,0,-.27),(0,0,-3.76),.26,'brass',10)
    o.rod((0,0,-3.65),(0,0,-6.03),1.34,'brass',20,2.14)
    o.finish()
    flag(c,u,v,47.53,.9,'coral')
    for k in range(9):
        a=x-32+k*7.77
        lamp('Quay lamps',a,y-27.66,.2,c,4.3)
    for v in (y-26,y+29):
        path_strip('Quay path',[(x-55,v),(x+55,v)],6,.153,'limestone',c)
    for s in (-1,1):
        path_strip('Loggia connection',[(x+37*s,y+28),(x+37*s,148)],7,.137,'limestone',c)

def chalet(c,x,y,w,d,h,roof,wall='cream',z=.2):
    box('Lodge masonry',(x,y,z+h/2),(w,d,h),wall,c)
    box('Lodge stone footing',(x,y,z+.44),(w+.37,d+.4,.87),'stone',c)
    roof_gable('Alpine gable',(x,y,z+h),w+2.01,d+1.82,w*.46,roof,c)
    o=Work(c,'Alpine half-timber',x,y-d*.5-.09,z)
    for s in (-1,1):
        o.block(s*(w*.5-.21),0,h/2,.38,.29,h,'darkwood')
        for j in range(3):
            p=w*(j+.3)*.148
            o.block(s*p,-1.03,h+w*(.406-p/w*.79)*.5,.19,.2,w*(.406-p/w*.79),'darkwood')
    o.extrude([(-w*.5,h),(w*.5,h),(0,h+w*.402)],-.99,-.69,'ivory')
    o.line([(-w*.51,-1.17,h),(.0,-1.17,h+w*.439),(w*.51,-1.17,h)],.19,'wood')
    o.block(0,-.08,h,w+.58,.46,.41,'darkwood')
    o.block(0,-.12,h*.52,w+.42,.43,.39,'wood')
    o.block(0,-.83,h*.56,w*.86,1.73,.34,'wood')
    for i in range(13):
        u=w*.41*(i/6-1)
        o.block(u,-1.67,h*.56+.62,.11,.12,1.22,'wood')
    o.block(0,-1.67,h*.56+1.21,w*.85,.18,.2,'lightwood')
    o.block(w*.26,d*.66,h+w*.21,1.35,1.47,w*.49,'sandstone')
    o.block(w*.26,d*.66,h+w*.45,1.64,1.72,.33,'cream')
    o.finish()
    window(c,x,y-d*.5-.13,z,2.07,3.46,0,'wood','lightwood','Entry leaf')
    for s in (-1,1):
        for k in range(2):
            window(c,x+s*w*.286,y-d*.5-.13,z+h*(.142+.506*k),1.55,h*.259,0,'glass' if k==0 else 'light','wood')
        for j in (-1,1):
            window(c,x+s*(w*.5+.04),y+j*d*.23,z+h*.23,1.55,2.82,s*pi/2,'glass','wood')
        pot(c,x+s*w*.26,y-d*.5-1.35,z+h*.56+.18,.59,'flower')

def alpine():
    x,y=-381,284
    c=facility('alpine-court','风铃谷山麓村','building',x,y,'六座木构山屋、钟堂、花窗露台与村落喷泉。',(x,245))
    box('Village square',(x,y-.79,.092),(91,61,.184),'sandstone',c)
    box('Long cobbled piazza',(x,y-.79,.187),(17,60,.08),'limestone',c)
    for j,(u,v) in enumerate(((-32,-20),(-14,-20),(18,-20),(36,-20),(-32,6),(37,6))):
        chalet(c,x+u,y+v,12.75+j%3,12.32,10.18+j%3*1.07,('teal','terra','slate')[j%3],('peach','ivory','cream')[j%3])
        for s in (-1,1):tree('Pine berry',x+u+s*5.23,y+v+8,.18,6.7+(j%2),c,(j+1)%5)
    # Village clock chapel with free-standing porch and a slender octagonal spire.
    chalet(c,x-7.5,y+15,17.4,20.53,14.32,'deep_jade','ivory')
    box('Clock tower',(x-7.5,y+4.09,13.8),(8.93,8.7,27.29),'ivory',c)
    for z in (10,17.24,26.53):box('Tower course',(x-7.5,y+4.09,z),(9.61,9.63,.55),'sandstone',c)
    arch(c,x-7.5,y-1.08,.2,2.33,3.81,7.67,1.72,'ivory','Chapel porch','brass',legs=1.56)
    window(c,x-7.5,y-.32,.21,3.82,5.75,0,'darkwood','sandstone','Chapel doors')
    clock(c,x-7.5,y-.31,21.78,2.69)
    spire(c,x-7.5,y+4.09,27.45,6.45,14.38,'teal','brass',True)
    fountain(c,x+1.24,y-10,.24,4.41)
    path_strip('Village walk',[(x,234),(x,263)],11.87,.165,'limestone',c)
    for s in (-1,1):
        for j in (0,1):bench('Village square',x+1.24+s*7.42,y-11+j*4,.2,c,rot=-s*pi/2)
        path_strip('Village gates',[(x+37*s,y-3),(x+53*s,y-3)],7.3,.159,'limestone',c)
    for j in range(6):
        lamp('Village lantern',x-39+j*15.6,y-28,.17,c,4.7)
    for k in range(4):pot(c,x+9.13,y-5+k*4,.2,1.27,'flower')

def mill():
    x,y=-365,299
    c=facility('valley-mill','风铃谷 · 星翼风车','scenery',x,y,'石砌风磨、木肋帆翼与环形观景栏杆。',(x,290))
    cyl('Mill plinth',(x,y,.53),7.23,.72,'stone',c,24)
    cone('Stone mill',(x,y,9.2),6.61,3.98,17.2,'cream',c,24)
    cyl('Mill gallery',(x,y,6.67),7.68,.49,'wood',c,32)
    o=Work(c,'Mill rail',x,y,6.84)
    o.band(0,0,1.28,7.48,.23,.17,'darkwood',28)
    for a in seq(28):
        o.rod((7.38*cos(a),7.38*sin(a),0),(7.38*cos(a),7.38*sin(a),1.38),.092,'darkwood')
    o.finish()
    spire(c,x,y,17.63,4.79,6.77,'terra')
    for a in (0,pi/2,pi,3*pi/2):
        window(c,x+5.1*cos(a),y+5.1*sin(a),9.21,1.65,3.45,a+pi/2,'navy','wood')
    window(c,x,y-6.37,.92,2.19,3.77,0,'wood','brass')
    o=Work(c,'Linen sails',x,y-8.18,15.62)
    o.rod((0,0,0),(0,5,0),.68,'darkwood',12)
    o.orb(0,-.39,0,.86,.72,.86,'gold')
    for a in seq(4):
        a+=.59
        def p(i,j):return (i*cos(a)-j*sin(a),-.39,i*sin(a)+j*cos(a))
        o.rod(p(0,0),p(12.15,0),.22,'wood',8)
        o.form([p(2.19,0),p(12,0),p(12,2.71),p(2.19,1.02)],[(0,1,2,3)],'linen')
        o.rod(p(2.19,1.02),p(12,2.71),.14,'wood',7)
        for j in range(8):o.rod(p(2.2+j*1.4,0),p(2.2+j*1.4,1.02+j*.245),.1,'wood',6)
    o.finish()

def viaduct():
    x,y=-381,320
    c=facility('fable-viaduct','绘本山岚高架小火车','scenery',x,y,'十个拱跨托起静态景观列车、蓄水箱与山坡松林。')
    for j in range(10):
        u=x+(j-4.5)*9
        arch(c,u,y,.08,3.75,4.18,9.08,4.81,'stone','Viaduct arch','limestone',legs=.75)
    o=Work(c,'Drawn iron line',x,y,9.34)
    o.block(0,0,0,91.5,5.32,.41,'sandstone')
    for s in (-1,1):
        o.block(0,s*.79,.41,91,.157,.26,'ink')
        o.block(0,s*2.38,1.12,91,.115,.19,'brass')
    for k in range(51):
        o.block((k-25)*1.8,0,.28,.29,2.48,.21,'wood')
        for s in (-1,1):o.block((k-25)*1.8,s*2.38,.69,.11,.13,.92,'ink')
    o.finish()
    for j in range(5):
        u=x-23.4+j*10.14
        o=Work(c,'Sleeping car '+str(j+1),u,y,9.83)
        o.block(0,0,.97,9.97,3.24,.36,'navy')
        for s in (-1,1):
            for v in (-3.24,3.24):
                o.rod((v,s*.7,.53),(v,s*.98,.53),.53,'ink',14)
                o.rod((v,s*.99,.53),(v,s*1.04,.53),.246,'brass',12)
        if j<4:
            o.block(0,0,2.62,9.39,3.13,2.96,('rose','teal','coral','jade')[j])
            o.block(0,0,4.31,9.72,3.49,.34,'navy')
            for i in range(5):
                for s in (-1,1):
                    o.block((i-2)*1.74,s*1.61,2.83,1.22,.1,1.34,'light' if (i+j)%3==0 else 'glass')
        else:
            o.block(-2.91,0,2.67,3.51,3.18,3.13,'terra')
            o.block(-2.91,0,4.35,3.87,3.56,.32,'navy')
            o.rod((-1.68,0,2.29),(4.62,0,2.29),1.27,'teal',20)
            o.rod((3.16,0,3.08),(3.16,0,4.89),.51,'ink',12,.7)
            o.rod((4.43,0,2.29),(4.81,0,2.29),.72,'brass',16)
            for s in (-1,1):o.block(-2.87,s*1.62,3.04,1.69,.11,1.44,'light')
        o.finish()
    for i in range(15):
        u=x-43.5+i*6.25;v=y+10.85+2.5*sin(i*4)
        h=6.8+6.9*(.5+.5*sin(i*.8))
        cyl('Furrow trunk',(u,v,h*.16),.33,h*.32,'wood',c,8)
        for k in range(3):cone('Fir',(u,v,h*(.39+k*.17)),h*(.27-.048*k),.05,h*.52,('deep_jade','grass_dark','leaf')[k],c,9)

def gate():
    x,y=-270,80
    c=facility('starwind-arch','星风之门','building',x,y,'横跨星路的双塔仪门，中央净宽十七米，设横向小拱廊与星盘。',(x,65))
    arch(c,x,y,.19,8.67,6.32,16.77,3.45,'ivory','Sunrise Gate','brass',legs=2.38)
    for s in (-1,1):
        tower(c,x+s*12.2,y,3.96,17.48,7.38,'jade',6,True,.21)
        arch(c,x+s*19.04,y,.19,3.29,3.8,8.89,3.32,'peach','Side gate','sandstone',legs=.78)
        pot(c,x+s*10.26,y-4.33,.18,1.24,'coral')
        lamp('Star portal',x+s*16,y-3.83,.12,c,5.49)
    for a in ('X','Y','Z'):ring('Gyroscope',(x,y,20.68),3.74,.18,'brass',c,a,36)
    cyl('Gate ornament shaft',(x,y,20.77),.18,7.49,'brass',c,12)
    star(c,x,y-.51,20.79,2.72,'gold',vertical=True)
    for s in (-1,1):
        beam('Rod',(x+s*9.14,y,16.98),(x+s*3.2,y,18.97),.15,'brass',c)
        beam('Rod',(x+s*9.14,y,17.3),(x+s*3.2,y,19.29),.128,'brass',c)

def market(c,x,y,a,co,food=False):
    o=Work(c,'Counter hall • '+('bakery' if food else 'souvenirs'),x,y,.19,a)
    o.block(0,0,.1,16,13,.2,'limestone')
    o.block(0,5.72,3.12,15.34,.41,6.06,'peach')
    for s in (-1,1):
        o.block(s*7.42,2.52,3.11,.41,6.61,6.19,'ivory')
        for v in (-5.28,.43):o.pier(s*7.22,v,.13,6.5,.26,'cream')
        o.block(s*4.84,-2.16,.88,4.34,1.06,1.46,'wood')
        o.block(s*4.84,-2.16,1.62,4.57,1.31,.19,'cream')
        o.block(s*4.84,-2.81,.92,3.54,.19,.92,co)
        for k in range(4):
            px=s*(3.46+k*.88)
            o.orb(px,-2.16,1.93,.31,.29,.31,'peach' if food else 'gold',9,5)
            if not food:o.rod((px,-2.16,2.04),(px,-2.16,2.38),.29,'teal',8,.035)
    for j in range(3):
        o.block(0,4.83,1.22+j*1.19,14.18,1.16,.15,'wood')
        for i in range(15):
            px=(i-7)*.91;m=('coral','teal','gold','cream','lavender')[(i+j)%5]
            if food:
                o.orb(px,4.78,1.55+j*1.19,.38,.36,.26,'peach',9,5)
                o.orb(px,4.78,1.79+j*1.19,.19,.18,.13,m,8,5)
            else:
                o.block(px,4.81,1.61+j*1.19,.64,.63,.65,m)
                o.block(px,4.81,1.96+j*1.19,.73,.74,.11,'brass')
    o.block(0,0,6.51,16.33,13.24,.43,'gold')
    o.hip(0,0,6.72,12.58,10.24,5.42,3.63,4.62,co)
    o.block(0,0,11.36,7.87,5.22,.31,'brass')
    for j in range(15):
        u=(j-7)*1.04
        o.block(u,-6.62,6.31,1.04,.12,.85,'cream' if j%2 else co)
        o.orb(u,-6.62,5.87,.522,.11,.45,'cream' if j%2 else co)
    o.finish()
    for s in (-1,1):
        u,v,_=point(x,y,a,s*7.22,-6.85)
        pot(c,u,v,.18,.97,'flower')
    flag(c,x,y,11.72,.86,'peach' if food else 'teal')
    for s in (-1,1):
        u,v,_=point(x,y,a,s*4.8,-10.2)
        cyl('Patio pedestal',(u,v,.68),.18,1.06,'brass',c,10)
        cyl('Patio table',(u,v,1.21),1.11,.17,'cream',c,20)
        for t in seq(3):
            q=u+1.73*cos(t);r=v+1.73*sin(t)
            cyl('Cafe stool',(q,r,.49),.322,.74,'wood',c,10)
            cyl('Cafe cushion',(q,r,.92),.42,.18,co,c,14)

def shops():
    for s,co,slug,title,food in ((-1,'teal','travellers-curios','星羽纪念品铺',False),(1,'coral','almond-kitchen','杏仁蜜饼屋',True)):
        x,y=-270+s*27,111
        c=facility(slug,title,'service',x,y,'主街敞开店面，双侧柜台、三层货架、门前遮棚与露天坐席。',(x-s*11,y))
        box('Patio',(x,y,.081),(28,43,.161),'limestone',c)
        market(c,x,y,-s*pi/2,co,food)
        path_strip('Patio apron',[(x,y),(x-s*27,y)],17,.179,'sandstone',c)
        for j in (-1,1):
            for k in (-1,1):
                tree('Plum blossom',x+k*9.57,y+j*15.87,.16,8.3+(k+j)*.4,c,3 if j==k else 1)
                bench('Cafe respite',x+k*5.89,y+j*12.48,.17,c,rot=pi if j<0 else 0)
            lamp('Counter lamp',x,y+j*11.4,.16,c,4.41)

def gardens():
    x,y=-270,191
    c=facility('parables-garden','双生寓言花园','scenery',x,y,'卷草花圃围绕对称水庭，四本展开的寓言书与金色八芒星嵌道。',(x,155))
    for s in (-1,1):
        u=x+s*17.96
        box('Knot garden',(u,y,.081),(17.4,63,.17),'limestone',c)
        fountain(c,u,y,.16,6.34)
        for j in (-1,1):
            v=y+j*18.7
            o=Work(c,'Boxwood scrolls',u,v,.16)
            o.rod((0,0,0),(0,0,.37),7.72,'sandstone',44)
            o.rod((0,0,.37),(0,0,.48),7.37,'grass_dark',44)
            for k in range(4):
                a=k*pi/2
                o.band(0,0,.46,7.15,1.1,.88,'leaf',12,a+.14,pi/2-.28)
                for l in range(11):
                    t=a+.2+l*.117
                    o.orb(6.57*cos(t),6.57*sin(t),1.41,.47,.49,.43,('flower','peach','lavender','cream')[(l+k)%4],7,4)
                p=3.54*cos(a);q=3.54*sin(a)
                o.orb(p,q,.97,1.12,1.14,1.22,'leaf_light',10,6)
            o.rod((0,0,.41),(0,0,2.21),1.73,'ivory',12,1.38)
            o.rod((0,0,2.16),(0,0,2.45),1.44,'brass',12,1.82)
            for k in (-1,1):
                vs=[(0,-1.42,2.53),(k*2.22,-1.42,3.5),(k*2.22,1.42,3.5),(0,1.42,2.53)]
                o.form(vs,[(0,1,2,3)],'cream')
                o.line(vs,.111,'gold',7,True)
                for l in range(6):
                    a=-.96+l*.36
                    o.rod((.37*k,a,2.747),(1.89*k,a,3.394),.027,'copper')
            o.finish()
            for k in (-1,1):
                tree('Petal canopy',u+5.26*k,v+j*10.25,.19,7.16+.7*k,c,3 if k==s else 1)
                bench('Garden settee',u+6.74*k,y+j*8.53,.19,c,-k*pi/2)
        for k in (-1,1):lamp('Verse lamp',u-s*6.57,y+k*12.17,.18,c,4.36)
    for j in range(3):star(c,x,y+(j-1)*21,.244,5.74,'brass',pi/4)

def promenade():
    c=facility('wonder-promenade','万象十字星径','scenery',-270,148,'十七米中轴、十二米横街、通往各处入口的石板支路及林荫休息区。',(-270,65))
    def avenue(x,y,w,d,z=.135,m='pave'):
        box('Coursed stone',(x,y,z-.067),(w,d,.134),m,c)
    # Streets at distinct elevations to avoid coplanar z-fighting.
    avenue(-270,154.5,17,179,.162,'limestone')
    for s in (-1,1):avenue(-270+s*8.2,154.6,.43,179,.197,'sandstone')
    for v in (148,234):
        avenue(-275,v,330,12,.146,'pave')
        for s in (-1,1):avenue(-275,v+s*5.74,330,.48,.181,'cream')
    for u in (-435,-117):
        avenue(u,202.5,10,267,.116,'pave')
        for v in (105,211,282):
            if u==-117:avenue(-115,v,10,11,.144,'limestone')
    for u,v,d in ((-354,191,86),(-183,191,86),(-328,285,103),(-214,285,103),(-310,110,73),(-228,110,73)):
        avenue(u,v,8.4,d,.111,'pave')
    # Cross aisles joining every scenic arrival rather than isolated pads.
    for u,v,w in ((-331,193,48),(-206,193,40),(-373,71,132),(-285,72,66),(-251,72,48),(-171,72,111),(-385,335.2,108),(-270,335.2,116),(-165,335.2,108)):
        avenue(u,v,w,7.77,.118+(u%13)*.0006,'pave')
    for u in (-324,-216):
        avenue(u,283,15.75,6.6,.131,'limestone')
    for v in (148,234):
        for u in (-396,-354,-322,-270,-216,-184,-148):
            cyl('Crossing mosaic',(u,v,.171),5.65,.046,'sandstone',c,24)
            star(c,u,v,.213,4.76,'ivory',pi/4)
        for u in (-417,-380,-338,-297,-244,-198,-163,-133):
            for s in (-1,1):
                lamp('Star walk',u,v+s*6.97,.12,c,4.9)
                pot(c,u+1.8,v+s*7.21,.08,.92,'lavender')
    for u in (-278.8,-261.2):
        for v in (91,109,129,162,182,202,221):lamp('Brass torchiere',u,v,0,c,5.9)
    for s in (-1,1):
        for j in range(4):
            x=-270+s*(18+j*8.4)
            tree('Castle approach',x,242,0,5.83+j*.77,c,3 if j%2 else 1)
            tree('Rear hedge crest',x,330.5,0,7.9+j*.44,c,2)
    # Irregular woodland clusters soften the scale of off-stage buffers.
    rng=random.Random(731)
    for u,v,w,d,count in [(-374,161,20,9,9),(-417,164,17,8,7),(-328,222,14,7,5),(-302,217,9,14,5),
                           (-300,161,8,10,5),(-245,223,9,8,4),(-239,159,9,6,4),(-194,163,12,9,5),
                           (-197,218,11,9,5),(-130,164,13,10,5),(-136,222,21,8,7),(-139,251,18,14,6),
                           (-206,252,15,12,6),(-134,322,15,12,5),(-210,320,13,10,5),(-416,246,19,9,6),
                           (-347,246,20,8,7),(-341,304,11,12,4),(-421,305,10,11,4)]:
        for j in range(count):
            a=TAU*j/count;x=u+w*.44*cos(a)+rng.uniform(-1,1);y=v+d*.42*sin(a)+rng.uniform(-1,1)
            tree('Storybook grove',x,y,0,rng.uniform(5,10.33),c,rng.choice((0,0,1,2,3,3,4)))

def build():
    castle();carousel();teacups();coaster();amphitheatre();observatory();pagoda();venice()
    alpine();mill();viaduct();gate();shops();gardens();promenade()
