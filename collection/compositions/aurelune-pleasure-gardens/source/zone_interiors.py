"""The Lucent Quarter (琉光剧院城), a walk-through miniature for LYTHOMERE.

Units: metres.  No external assets. Every venue is autonomous. Hide ROOF_*
for cutaways; no walls or ground-floor furniture belong to these objects.
The MID and NORTH promenades are at -265 and -168. The visitor path is .15 high.
"""
from park_common import *
from math import tau,atan2,sqrt,hypot
from random import Random

# Camera pairs are also stored on each Blender asset for non-destructive reuse.
VIEWS={
 'lucent-orrery':((-385,-143,6.4),(-386,-103,9.4)),
 'lucent-opera':((-284,-138,7.0),(-272,-91,7.0)),
 'lucent-ocean':((-165,-141,2.35),(-165,-103,5.0)),
 'lucent-geode':((-401,-242,6.2),(-379,-211,5.0)),
 'lucent-palm':((-287,-239,3.2),(-271,-212,3.9)),
 'lucent-museum':((-165,-243,3.1),(-165,-208,4.8)),
 'lucent-arcade':((-386,-284,3.0),(-387,-309,3.3)),
 'lucent-bakery':((-299,-284,2.3),(-300,-305,1.85)),
 'lucent-curio':((-251,-284,2.3),(-252,-304,1.7)),
 'lucent-service':((-166,-285,3.0),(-170,-306,1.75))
}

def _venue(slug,title,kind,x,y,description):
    c=asset('indoor-quarter',slug,title,kind,(x,y,0),description)
    if slug in VIEWS:
        c['camera_xyz']=list(VIEWS[slug][0]);c['look_at']=list(VIEWS[slug][1])
        c['cutaway']='Hide all ROOF_* objects in this asset'
    return c

class _Kit:
    """Editable compound mesh for a single furnishing or architectural assembly.
    Material slots are preserved, as are independent islands for loose-part edits."""
    def __init__(self,c,name,x=0,y=0,z=0):
        self.c,self.name,self.loc=c,name,(x,y,z)
        self.v=[];self.f=[];self.idx=[];self.ms={}
    def poly(self,v,f,m):
        k=len(self.v);self.v.extend(v)
        i=self.ms.setdefault(m,len(self.ms))
        self.f.extend(tuple(k+a for a in q) for q in f)
        self.idx.extend([i]*len(f))
    def done(self):
        if not self.f:return
        o=mesh(self.name,self.v,self.f,self.c,None,self.loc)
        for m in self.ms:o.data.materials.append(M(m) if isinstance(m,str) else m)
        o.data.polygons.foreach_set('material_index',self.idx)
        if self.name.startswith('ROOF_'):o['cutaway_part']=True
        return o
    def cube(self,x,y,z,w,d,h,m,a=0):
        u,v=w*.5,d*.5;ca,sa=cos(a),sin(a)
        self.poly([(x+i*ca-j*sa,y+i*sa+j*ca,z+t) for t in (-h*.5,h*.5)
                   for i,j in ((-u,-v),(u,-v),(u,v),(-u,v))],
                  [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def post(self,x,y,z,r,h,m,n=12,top=None,a=0):
        self.rod((x,y,z),(x,y,z+h),r,m,n,top,a)
    def rod(self,p,q,r,m,n=8,top=None,ang=0):
        # capped truncated cylinder, taper at q. Stable horizontal basis for verticals
        p=Vector(p);q=Vector(q);u=q-p
        if u.length<.0001:return
        u.normalize()
        s=Vector((1,0,0)) if abs(u.z)>.99999 else Vector((-u.y,u.x,0)).normalized()
        t=u.cross(s);t.normalize()
        top=r if top is None else top
        ds=[s*cos(tau*i/n+ang)+t*sin(tau*i/n+ang) for i in range(n)]
        self.poly([tuple(b+rad*v) for b,rad in ((p,r),(q,top)) for v in ds],
                  [tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m)
    def ball(self,x,y,z,r,m,n=10,k=6,a=0,floor=None):
        rx,ry,rz=(r,r,r) if isinstance(r,(float,int)) else r
        lower=rz if floor is None else min(rz, max(.01,z-floor))
        V=[(x,y,z-lower)]
        for j in range(1,k):
            t=pi*j/k-pi/2
            for i in range(n):
                w=tau*i/n;u=rx*cos(w)*cos(t);v=ry*sin(w)*cos(t)
                V.append((x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z+(rz if t>=0 else lower)*sin(t)))
        V.append((x,y,z+rz));b=len(V)-1
        F=[(0,1+(i+1)%n,1+i) for i in range(n)]
        for j in range(k-2):
            o=1+j*n
            for i in range(n):
                f=o+i;g=o+(i+1)%n;F.append((f,g,g+n,f+n))
        F.extend((b-n+i,b-n+(i+1)%n,b) for i in range(n))
        self.poly(V,F,m)
    def hoop(self,x,y,z,r,th,m,axis='Z',n=32,k=5,end=tau,start=0):
        V=[];F=[]
        for i in range(n+1):
            a=start+(end-start)*i/n
            for j in range(k):
                p=tau*j/k;u=(r+th*cos(p))*cos(a);v=(r+th*cos(p))*sin(a);t=th*sin(p)
                V.append((x+u,y+v,z+t) if axis=='Z' else ((x+u,y-t,z+v) if axis=='Y' else (x+t,y+u,z+v)))
        for i in range(n):
            for j in range(k):
                p=i*k+j;q=i*k+(j+1)%k
                F.append((p,p+k,q+k,q))
        self.poly(V,F,m)
    def star(self,x,y,z,r,m,vertical=False,n=8,rot=0):
        a=[]
        for j in range(n*2):
            t=j*pi/n+rot;u=r*(.38 if j%2 else 1)
            a.append((x+u*cos(t),y,z+u*sin(t)) if vertical else (x+u*cos(t),y+u*sin(t),z))
        self.poly(a,[tuple(range(2*n))],m)

def _clear(key,tint,alpha):
    m=mat(key,tint,metallic=.18,roughness=.17)
    m.diffuse_color=(*rgb(tint),alpha)
    m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=alpha
    if hasattr(m,'surface_render_method'):m.surface_render_method='DITHERED'
    elif hasattr(m,'blend_method'):m.blend_method='HASHED'
    return m

def _pal():
    global GL,AQUA,VEL,PLUM,CELESTIAL,LUME,BLUE,PEARL,PAPAYA,STAR
    GL=_clear('lucent_glass','#8CBEBB',.30)
    AQUA=_clear('lucent_aquarium','#428D9D',.24)
    VEL=mat('lucent_velvet','#994751',roughness=.86)
    PLUM=mat('lucent_dark_velvet','#5D3441',roughness=.8)
    CELESTIAL=mat('lucent_midnight','#142E48',roughness=.44)
    LUME=mat('lucent_teal','#7DCFD0',roughness=.33,emission=1.75)
    BLUE=mat('lucent_atoll','#26596F',roughness=.25,emission=.24)
    PEARL=mat('lucent_pearl','#E2DDD0',roughness=.46)
    PAPAYA=mat('lucent_fruit','#E89C59',roughness=.53)
    STAR=mat('lucent_constellation','#FFE1A2',roughness=.29,emission=3.0)

def _sign(c,x,y,z,text,size,side=-1):
    label('Marquee | '+text,text,(x,y,z),size,'light',c,(pi/2,0,0 if side==-1 else pi))

def _shell(c,x,y,w,d,h,face=-1,wall='ivory',inlay='deep_jade',floor='limestone',gap=12,mode='standard'):
    """Front gap is physical; all side bays are individually glazed openings."""
    a=w/2;b=d/2;s=face
    _entry(c,x,y+s*b,"N" if s<0 else "S",gap-.8)
    B=_Kit(c,'Terrazzo | entrance and interior',x,y)
    B.cube(0,0,.085,w+.8,d+.8,.17,floor)
    for j in (-1,1):
        B.cube(j*(a-1),0,.183,.24,d-1,.026,inlay)
        B.cube(0,j*(b-1),.183,w-2,.24,.026,inlay)
        B.cube(j*(gap*.5-1.1),s*(b-4.5),.19,.08,8.8,.022,'brass')
    B.cube(0,s*(b-5),.181,gap-1,10,.020,inlay)
    B.star(0,s*(b-5),.205,2.75,'gold')
    B.done()
    B=_Kit(c,'Masonry | open portico, glazed wings and pilasters',x,y)
    B.cube(0,-s*b,h*.5+.08,w,.58,h-.16,wall)
    for j in (-1,1):
        B.cube(j*(a+gap/2)/2,s*b,h*.5+.08,a-gap/2,.62,h-.16,wall)
        B.cube(j*(a-.06),0,.66,.74,d,1,'stone')
        B.cube(j*(a-.06),0,h-.72,.82,d,1.44,inlay)
        B.cube(j*(a-.06),0,h-1.44,.95,d,.16,'brass')
        K=max(4,round((d-1)/6.7));S=(d-.4)/K
        for i in range(K):
            Y=-b+.2+S*(i+.5)
            glazing=GL if mode=='winter' else ('glass' if mode=='bright' else 'navy')
            B.cube(j*(a-.13),Y,(h-.30)/2,.16,S-.08,h-2.55,glazing)
            for k in (-1,1):
                B.cube(j*(a-.05),Y+k*S/6,(h-.30)/2,.4,.11,h-2.35,inlay)
            B.cube(j*(a+.02),Y,h*.64,.34,S,.22,'brass')
            Y=-b+.2+S*i
            B.cube(j*a,Y,h*.5,.8,.78,h,'cream')
            B.cube(j*a,Y,.64,1.11,1.1,1.13,'stone')
            B.cube(j*a,Y,h-1.03,1.08,1.12,.44,'gold')
        for L in (-b,b):
            B.cube(j*a,L,h*.5,1.35,1.32,h,'limestone')
        K=max(2,round((a-gap/2)/6.4));S=(a-gap/2)/K
        # Recessed arch rhythm framing the invitation
        for t in range(K):
            X=j*(gap/2+(t+.5)*S);R=S*.354
            T=max(2.2,h*.67-R*.22);Q=s*(b+.34)
            B.cube(X,Q,(1.42+T)/2,R*2,.21,T-1.42,'glass' if mode!='dark' else BLUE)
            B.cube(X,Q+s*.13,(1.42+T)/2,.105,.13,T-1.42,'gold')
            B.cube(X,Q+s*.13,T,R*2+.21,.09,.145,'brass')
            B.poly([(X+R*cos(pi*i/12),Q+.105*s,T+R*sin(pi*i/12)) for i in range(13)],
                   [tuple(range(13))],'navy' if mode!='winter' else 'glass')
            B.hoop(X,Q+s*.15,T,R,.15,'brass','Y',12,5,pi)
            B.cube(X,Q+s*.16,1.37,2*R+.5,.48,.24,'cream')
            X=j*(gap*.5+t*S)
            B.cube(X,s*(b+.35),h*.5,.84,1,h,'cream')
            B.cube(X,s*(b+.35),h-.8,1.25,1.32,.58,'brass')
            B.cube(X,s*(b+.35),1,1.28,1.28,1.76,'stone')
            B.cube(X,s*(b+.9),h*.49,.17,.08,h*.49,'light')
    entry=min(h-1.5,6.75)
    B.cube(0,s*b,(entry+h)/2,gap,.75,h-entry,wall)
    for L in (-1,1):
        B.cube(0,L*b,h-.23,w+1.6,1.25,.45,inlay)
        B.cube(0,L*b,h-.54,w+1.45,1.21,.15,'gold')
    B.done()

def _portico(c,x,y,d,h,text,gap=12,face=-1,m='jade'):
    s=face;yy=y+s*d/2;top=min(h-1.15,6.8);W=gap+8
    B=_Kit(c,'Promenade | porte cochere and ornamental frieze',x,yy)
    for j in (-1,1):
        for k in (1.3,5.7):
            X=j*(gap/2+.8);Y=s*k
            B.post(X,Y,.15,.82,.47,'stone',12)
            B.post(X,Y,.62,.67,.28,'brass')
            B.post(X,Y,.90,.5,top-1.32,'cream',12,.40)
            B.post(X,Y,top-.51,.76,.48,'gold',12,.86)
        B.ball(j*(W/2-1),s*6.2,top+.43,.42,'light',10)
    B.cube(0,s*3.3,top+.12,W,7.4,.48,m)
    B.cube(0,s*3.3,top-.19,W+.24,7.62,.17,'brass')
    B.cube(0,s*3.3,top-.34,W-.35,7.31,.15,'light')
    B.cube(0,s*6.8,top+.68,W-3,.46,1.85,'deep_jade')
    B.cube(0,s*6.8,top+1.62,W-2.7,.56,.13,'gold')
    for i in (-1,1):B.star((W/2-2.3)*i,s*7.05,top+.72,.51,'light',True,5)
    for j in range(9):B.cube(0,s*(.53+.72*j),top+.43,W-.65,.115,.16,'copper')
    B.done()
    _sign(c,x,yy+s*7.055,top+.73,text,min(1.18,(W-6)/(len(text)*.64)),s)

def _hip(c,x,y,w,d,h,rise,m='jade',inset=.53,prefix='Lantern',curve=1.6):
    B=_Kit(c,'ROOF_'+prefix,x,y)
    a=w*.5+1.6;b=d*.5+1.6
    # Overlaid eaves with a fluted, gently rising, faceted mansard and a copper ridge.
    def layer(t,k,f):
        z=h+rise*t+.02
        return [((a-k)*px,(b-k)*py,z+f*curve*abs(px*py)**3) for px,py in
                [(-1+2*i/10,-1) for i in range(10)]+[(1,-1+2*i/10) for i in range(10)]
                +[(1-2*i/10,1) for i in range(10)]+[(-1,1-2*i/10) for i in range(10)]]
    S=min(a,b)*inset
    rings=[layer(0,0,.4),layer(.05,.08,.4),layer(.39,.54*S,.1),layer(.97,S,0),layer(1,S+.1,0)]
    B.cube(0,0,h+.07,w+.6,d+.62,.22,'wood')
    N=len(rings[0])
    for i,ma in enumerate(('gold',m,m,'brass')):
        for j in range(N):
            t=(j+1)%N
            B.poly([rings[i][j],rings[i][t],rings[i+1][t],rings[i+1][j]],[(0,1,2,3)],ma)
            if i in (1,2):
                B.rod(rings[i][j],rings[i+1][j],.21 if j%10==0 else .087,'gold' if j%10==0 else 'copper',6)
    B.poly(rings[-1],[tuple(range(N))],m)
    for j in (-1,1):
        B.cube(j*(a-S),0,h+rise,.27,2*(b-S),.26,'copper')
        B.cube(0,j*(b-S),h+rise,2*(a-S),.27,.26,'copper')
    B.done()

def _dome(c,x,y,z,r,h,m='jade',name='Atlas',flutes=16,crown=True):
    B=_Kit(c,'ROOF_'+name,x,y,z)
    N=flutes*3
    rings=[[(r*cos(tau*i/N)*cos(t),r*sin(tau*i/N)*cos(t),h*sin(t)) for i in range(N)]
           for t in [1.45*i/12 for i in range(13)]]
    for j in range(12):
        for i in range(N):
            k=(i+1)%N
            B.poly([rings[j][i],rings[j][k],rings[j+1][k],rings[j+1][i]],[(0,1,2,3)],m)
            if i%3==0:B.rod(rings[j][i],rings[j+1][i],max(.086,.006*r),'brass',7)
    B.hoop(0,0,0,r+.02,.18,'gold','Z',N)
    B.hoop(0,0,.46*h,sqrt(1-.46**2)*r,.135,'copper','Z',N)
    B.post(0,0,h*.991,r*.13,.46,'brass',N)
    if crown:
        B.post(0,0,h+.25,.1*r,.16*r,'deep_jade',12,.07*r)
        B.post(0,0,h+.16*r,.145*r,.095*r,'gold',12,.035*r)
        B.post(0,0,h+.24*r,.186,.18*r,'brass',8,.08)
        B.ball(0,0,h+.40*r,.042*r,'light',10)
    B.done()

def _corner(c,x,y,z,r,h,m='jade',name='Spire'):
    B=_Kit(c,'ROOF_'+name,x,y,z)
    B.post(0,0,0,r*1.08,.48,'brass',12)
    B.post(0,0,.48,r,h*.33,'cream',12,.95*r)
    for i in range(8):
        a=tau*i/8
        B.cube(r*.953*cos(a),r*.953*sin(a),h*.16+.36,r*.45,.20,h*.21,'glass',a-pi/2)
    B.post(0,0,h*.33+.48,r*1.18,.36,'gold',12)
    B.post(0,0,h*.33+.84,r*1.18,h*.25,m,12,r*.52)
    B.post(0,0,h*.58+.84,r*.52,h*.29,m,12,r*.12)
    B.post(0,0,h*.87+.84,r*.16,h*.21,'brass',8,.08)
    B.ball(0,0,h*1.08+.84,r*.135,'light',8)
    B.done()

def _entry(c,x,y,dir,w):
    c['entry_x']=float(x);c['entry_y']=float(y);c['entry_z']=.17
    c['entry_dir']=dir;c['entry_width']=float(w)

def _seats(c,x,y,count,rows,seat='coral',step=1.37,rise=.18,back=0):
    # Front row faces north. Three stepped blocks and a continuous level centre aisle.
    for n in range(rows):
        B=_Kit(c,'Stalls | row %02d'%(n+1),x,y-step*n)
        for side in (-1,1):
            W=count*.93;X=side*(W*.5+1.8);Z=.203+(n+1)*rise+back
            B.cube(X,0,(Z+.17)*.5,W+.72,step-.018,Z-.17,'darkwood')
            B.cube(X,0,Z+.014,W+.68,step-.04,.03,PLUM)
            for j in (-1,1):
                B.cube(X+j*(W/2+.24),0,Z+.046,.06,step-.16,.035,'light')
            for t in range(count):
                X1=side*(2.25+t*.93)
                B.cube(X1,.04,Z+.37,.42,.40,.69,'ink')
                B.cube(X1,.02,Z+.59,.80,.72,.22,seat)
                B.cube(X1,-.31,Z+.977,.82,.215,.94,seat)
                B.cube(X1,-.358,Z+1.443,.76,.17,.09,'gold')
                B.cube(X1+side*.436,.027,Z+.78,.095,.65,.105,'darkwood')
        B.done()
    for j in (-1,1):
        box('Stall aisle | brass line',(x+j*1.32,y-(rows-1)*step/2,.204),(.06,rows*step,.029),'gold',c)

def _desk(c,x,y,w,side=-1,palette='jade',name='Concierge'):
    B=_Kit(c,name,x,y)
    B.cube(0,0,.86,w,1.45,1.37,palette)
    B.cube(0,0,1.59,w+.15,1.63,.15,'lightwood')
    B.cube(0,.735*side,.89,w-.19,.12,.60,'cream')
    B.cube(0,.793*side,.89,w-.30,.07,.075,'gold')
    for u in (-.32,.32):
        B.cube(u*w,0,1.89,.18,.22,.5,'ink')
        B.cube(u*w,0,2.04,1.10,.15,.66,'slate')
        B.cube(u*w,.084*side,2.04,.95,.048,.51,LUME)
    B.done()

def _orrery():
    x,y=-386,-112
    c=_venue('lucent-orrery','星轨环幕影院','ride',x,y,'环形穹幕 / 阶梯四维座席 / 机械星仪 / 入口检票')
    _entry(c,x,y-36,'N',11.5)
    B=_Kit(c,'Rotunda | lapis inlaid floor',x,y)
    B.post(0,0,.02,36.6,.15,'slate',72)
    for r in (31,34,35.2):B.hoop(0,0,.178,r,.038,'brass','Z',72)
    B.cube(0,-21,.185,7,29,.024,'navy')
    B.star(0,-28,.212,3.2,'gold')
    B.done()
    B=_Kit(c,'Atlas | arcaded drum and open entrance',x,y)
    n=48;r=36
    for k in range(n):
        a=-pi/2+tau*k/n;u,v=cos(a),sin(a);X=r*u;Y=r*v
        if k not in (47,0,1):
            B.cube(X,Y,7.55,4.813,.78,14.76,'navy',a-pi/2)
            B.cube(36.45*u,36.45*v,7.05,3.55,.17,9.9,'glass',a-pi/2)
            B.cube(36.64*u,36.64*v,7.15,.115,.24,10.46,'brass',a-pi/2)
            B.cube(36.64*u,36.64*v,9.15,3.71,.22,.14,'brass',a-pi/2)
            t=a+pi/48
            B.post(36.37*cos(t),36.37*sin(t),.16,.65,14.88,'cream',10,.39)
            B.post(36.37*cos(t),36.37*sin(t),.18,.88,.76,'stone')
            B.post(36.37*cos(t),36.37*sin(t),13.72,.74,.82,'gold')
        else:B.cube(X,Y,10.76,4.83,.80,8.34,'navy',a-pi/2)
        B.cube(36.1*u,36.1*v,14.76,4.86,2,.82,'ivory',a-pi/2)
    B.hoop(0,0,14.45,37,.18,'gold','Z',96)
    B.done()
    _portico(c,x,y,72,14,'O R R E R Y',14,m='navy')
    _dome(c,x,y,15,37.1,23,'teal','Orrery_Dome',20,False)
    B=_Kit(c,'ROOF_Orrery_Equatorial_Rings',x,y,38)
    B.post(0,0,-.25,4.85,.97,'gold',32,3.5)
    B.post(0,0,.72,2.8,2.5,'navy',16,1.9)
    B.ball(0,0,7.1,2.6,'light',20,12)
    B.hoop(0,0,7,6.2,.31,'gold','Y',48)
    B.hoop(0,0,7,5.7,.22,'copper','X',48)
    B.hoop(0,0,7,8.45,.26,'gold','Z',48)
    for j in range(6):B.ball(8.45*cos(tau*j/6),8.45*sin(tau*j/6),7,.67,'light')
    B.done()
    B=_Kit(c,'Panoramic screen | zodiac constellations',x,y)
    rand=Random(8192)
    for j in range(28):
        t=.435+2.27*(j+.5)/28
        B.cube(28.0*cos(t),28.0*sin(t),9.24,2.32,.27,13.5,CELESTIAL,t-pi/2)
        for z in (2.43,16.05):
            B.cube(27.92*cos(t),27.92*sin(t),z,2.39,.51,.21,LUME,t-pi/2)
        for k in range(6):
            a=t+rand.uniform(-.037,.037)
            B.ball(27.7*cos(a),27.7*sin(a),rand.uniform(3,15.6),rand.uniform(.03,.16),'light',5,3)
    B.ball(0,22,10.5,4.3,'peach',24,15)
    B.hoop(0,22,10.5,6.5,.24,'gold')
    B.hoop(0,22,10.5,7.05,.10,'light')
    for i in range(6):
        a=.6+i*.385;u=23*cos(a);v=23*sin(a)
        if abs(u)<4:continue
        B.ball(u,v,7+3*cos(i*1.8),.84+.52*(i%3),['coral','jade','lavender'][i%3],12)
    B.done()
    _seats(c,x,y+4,13,14,'teal',1.48,.17)
    for side in (-1,1):
        _desk(c,x+side*11.5,y-24,8,palette='navy',name='Motion glasses | collection counter')
        B=_Kit(c,'Planetary clock | brass globe',x+side*21,y-5)
        B.post(0,0,.17,2.5,.8,'brass',20,1.81);B.post(0,0,.97,1.43,1.8,'ink',16,.84)
        B.ball(0,0,4.68,1.92,'teal',16,10)
        for i in ('X','Y','Z'):B.hoop(0,0,4.68,2.31,.082,'gold',i)
        B.done()

def _opera():
    x,y=-274,-111
    c=_venue('lucent-opera','琉光大剧院','building',x,y,'镜框舞台 / 折幕与乐池 / 池座和侧厢 / 两层门廊')
    _shell(c,x,y,82,70,18,wall='cream',inlay=VEL,floor='lightwood',gap=16,mode='dark')
    _portico(c,x,y,70,18,'T H E   O P E R A',16,m=VEL)
    _hip(c,x,y,82,70,18,9,'deep_jade',.54,'Opera_Mansard')
    _dome(c,x,y+5,27.08,13.2,8.8,'copper','Opera_Lantern',12)
    for s in (-1,1):
        for dy in (-30,30):
            X=s*36
            B=_Kit(c,'Opera | four corner loggias',x+X,y+dy)
            B.post(0,0,.16,6.46,1,'stone',12,6.12)
            B.post(0,0,1.16,6.06,16.95,'ivory',12)
            for j in range(12):
                a=tau*(j+.5)/12
                B.cube(5.91*cos(a),5.91*sin(a),9.3,2.23,.34,12,'navy',a-pi/2)
                B.cube(6.08*cos(a),6.08*sin(a),9.31,.19,.25,12.3,'brass',a-pi/2)
            B.done()
            _corner(c,x+X,y+dy,18,6.28,20 if dy<0 else 14,'teal','Opera_Campanile')
        B=_Kit(c,'Grand arcade | colonnade',x,y)
        for i in range(5):
            X=s*(11.7+i*4.92)
            B.post(X,-38,.15,1.12,.95,'stone',12,.91)
            B.post(X,-38,1.10,.78,13.74,'ivory',16,.60)
            B.post(X,-38,14.84,1.05,1.03,'gold',12,1.27)
            B.post(X,-38,2.2,.845,.27,'brass')
        B.cube(s*21.2,-36.8,16.17,24.3,5.35,.85,'cream')
        B.cube(s*21.2,-36.8,16.7,24.56,5.52,.32,'gold')
        B.done()
    B=_Kit(c,'Opera | gilded tympanum and mask',x,y)
    B.poly([(-12,-39.45,15.7),(12,-39.45,15.7),(0,-39.45,21.8)],[(0,1,2)],'deep_jade')
    B.rod((-12,-39.67,15.7),(0,-39.67,21.8),.41,'gold',8)
    B.rod((12,-39.67,15.7),(0,-39.67,21.8),.41,'gold',8)
    B.cube(0,-39.48,15.62,24.55,.62,.62,'gold')
    B.star(0,-39.80,18.1,2.27,'light',True,7)
    for j in (-1,1):
        B.cube(j*9.7,-37.26,10.95,1.35,4.3,9.24,'cream')
        B.cube(j*9.7,-39.45,11.51,.21,.21,7.6,'light')
    B.done()
    # Stage and fluted velvet legs
    B=_Kit(c,'Proscenium | suspended curtain, orchestra pit and footlights',x,y)
    B.cube(0,22,.93,56,20,1.52,'darkwood')
    B.cube(0,22,1.725,56.2,20.2,.14,'lightwood')
    B.cube(0,30,8.1,51,.6,12.9,CELESTIAL)
    B.hoop(0,29.52,8.4,4.67,.23,'light','Y',48)
    B.ball(-1.6,29.55,8.4,(3.6,.36,3.6),'gold',24,14)
    B.ball(.0,29.15,9.4,(3.27,.31,3.31),CELESTIAL,24,14)
    for j in (-1,1):
        for k in range(8):
            B.cube(j*29.8,12.58+k*.56,.26+k*.099,3.55,.59,.2+k*.2,'wood')
        for i in range(12):
            X=j*(16.36+i*.92)
            B.post(X,14.45+.38*cos(pi*i),1.8,.70,13.9,VEL if i%2 else PLUM,9,.62)
            B.ball(X,14.21,13.62,(1.08,.77,1.72),'rose')
        B.cube(j*27.46,13.3,8.32,1.25,2.07,13.39,'gold')
        B.post(j*27.44,12.12,1.77,.44,13.51,'cream',12,.36)
    for i in range(13):
        X=(i-6)*3.93
        B.ball(X,13.35,14.68,(3.19,.88,2.33),VEL,12,7)
        B.ball(X,12.65,13.33,.24,'gold',9)
    B.cube(0,13,16.01,57,2,1.33,'brass')
    for i in range(31):
        B.ball((i-15)*1.23,11.94,1.87,.16,'light',6,4)
    for i in range(46):
        X=12.9*sin(61*i);Z=7.84+5.52*cos(238.2*i)
        B.star(X,29.12,Z,.19+.12*(i%4),'light',True,4)
    B.done()
    B=_Kit(c,'Grand piano | raised lid, ebony keys and bench',x-7,y+19)
    B.cube(0,1.04,2.74,2.8,2.5,.48,'ink')
    B.ball(.29,2.09,2.74,(1.13,1.65,.23),'ink')
    for xx in (-1.08,1.08):
        for yy in (0,1.88):B.post(xx,yy,1.79,.112,.83,'darkwood')
    B.cube(0,-.39,2.62,2.46,.45,.14,'cream')
    for i in range(27):B.cube((i-13)*.085,-.35,2.73,.031,.24,.09,'ink')
    B.cube(0,-1.41,2.07,1.19,.56,.55,'darkwood')
    B.done()
    _seats(c,x,y+7.1,18,17,VEL,1.37,.156)
    for s in (-1,1):
        B=_Kit(c,'Gilded boxes | raised side galleries',x,y)
        for i in range(5):
            Y=-18+6.61*i
            B.cube(s*33,Y,4.73,13.73,5.78,.74,'darkwood')
            B.cube(s*26.2,Y,5.83,.65,5.86,1.55,PLUM)
            B.cube(s*26.2,Y,6.64,.73,6.02,.15,'gold')
            for j in (-1,1):
                B.post(s*27.6,Y+j*2.59,.18,.36,15.71,'cream',10,.27)
                B.post(s*27.6,Y+j*2.59,4.2,.52,.3,'gold')
            for j in range(4):
                B.cube(s*28.5,Y-1.95+j*1.29,5.48,.72,.85,.77,VEL)
                B.cube(s*28.97,Y-1.95+j*1.29,6.09,.18,.87,.78,'rose')
            B.ball(s*27,Y,3.5,.39,'light')
        for i in range(22):
            B.cube(s*33,-31+i*.47,.286+i*.111,5,.47,.23+i*.222,'wood')
        B.done()
        _desk(c,x+22*s,y-29,12,palette=PLUM,name='Coat check | reception')
    B=_Kit(c,'ROOF_Opera_Chandelier',x,y-2)
    B.rod((0,0,13.5),(0,0,18.1),.14,'gold')
    for r,z in ((5.3,13.5),(3.4,12.4),(1.8,11.3)):
        B.hoop(0,0,z,r,.14,'brass')
        for i in range(18):
            a=tau*i/18;B.ball(r*cos(a),r*sin(a),z-.44,(.19,.19,.52),'light',7,4)
            if i%3==0:B.rod((0,0,15),(r*cos(a),r*sin(a),z),.05,'gold',6)
    B.done()

def _wave(c,x,y,w,d,z,h,glaze=False,n=3,key='Surf'):
    B=_Kit(c,'ROOF_'+key,x,y,z);W=(w+2.48)/n;D=d/2+1.44
    for u in range(n):
        X=-W*(n-1)*.5+u*W;H=h*(1.26 if u==(n-1)/2 else .88)
        arc=[(X+W*.5*cos(pi*j/18),.14+H*sin(pi*j/18)) for j in range(19)]
        for j in range(18):
            A,B1=arc[j],arc[j+1]
            B.poly([(A[0],-D,A[1]),(A[0],D,A[1]),(B1[0],D,B1[1]),(B1[0],-D,B1[1])],
                   [(0,1,2,3)],GL if glaze else (['teal','teal','jade','mint'][(j//3+u)%4]))
            if j%3==0:B.rod((A[0],-D,A[1]),(A[0],D,A[1]),.158,'gold',7)
            for k in range(11):
                Y=-D+k*D/5
                B.rod((A[0],Y,A[1]),(B1[0],Y,B1[1]),.29 if k%5==0 else .13,'cream' if glaze else 'brass',6)
        for i in (-1,1):
            B.poly([(a,i*(D-1.44),b) for a,b in arc],[tuple(range(19))],GL if glaze else 'glass')
            for j in range(2,18,2):
                a,b=arc[j];B.rod((a,i*(D-1.46),.13),(a,i*(D-1.46),b),.096,'cream',6)
    B.done()

def _fish(B,u,v,w,s,tint,t=0):
    B.ball(u,v,w,(s,s*.36,s*.47),tint,9,5,t)
    a,b=cos(t),sin(t)
    B.poly([(u-a*s*.6,v-b*s*.6,w),(u-a*s*1.51,v-b*s*1.51,w+s*.62),
            (u-a*s*1.51,v-b*s*1.51,w-s*.62)],[(0,1,2)],tint)
    for i in (-1,1):B.ball(u+a*s*.61-b*i*s*.26,v+b*s*.61+a*i*s*.26,w+.076*s,.079*s,'ink',5,3)

def _ocean():
    x,y=-165,-112
    c=_venue('lucent-ocean','鲸歌海洋馆','building',x,y,'穹顶观鲸长廊 / 鱼群、珊瑚与水母展池 / 触摸池和科普台')
    _shell(c,x,y,80,68,14.8,wall='ivory',inlay='teal',floor='navy',mode='bright')
    _portico(c,x,y,68,14.8,'T I D E   H A L L',m='teal')
    _wave(c,x,y,80,68,14.8,8.6,False,3)
    # Leaping whale with joined elliptical cross-sections, flukes and fins.
    B=_Kit(c,'ROOF_Whale_Weathervane',x,y,28.1)
    sec=[(-20,.12,5.4),(-17,1.17,4),(-13,1.55,2.03),(-8,2.38,.55),(-2,3.81,.3),(3,4.43,.85),
         (9,4.16,1.81),(13,3.24,2.35),(15,2.38,2.57),(16.2,1.10,2.50),(16.38,.1,2.4)]
    rings=[[(u,r*cos(tau*i/16),z+.76*r*sin(tau*i/16)) for i in range(16)] for u,r,z in sec]
    for j in range(len(rings)-1):
        for k in range(16):
            l=(k+1)%16
            B.poly([rings[j][k],rings[j][l],rings[j+1][l],rings[j+1][k]],[(0,1,2,3)],
                   PEARL if 9<=k<=14 else ('gold' if k in (8,15) else 'navy'))
    for s in (-1,1):
        B.ball(10.36,3.79*s,2.43,.53,'gold')
        B.ball(10.54,4.01*s,2.52,.27,'ink')
        B.ball(-19,s*3.35,5.08,(2.32,5,.61),'teal',14,8,s*.46)
        B.ball(1,5.64*s,.52,(2.07,6.8,.52),'teal',14,8,s*.82)
    B.post(0,0,-3.2,.59,2.94,'gold')
    for j in range(4):
        B.ball(6+1.65*j,0,5.3+j**.69*2,.26+j*.18,LUME)
    B.done()
    R=Random(231)
    B=_Kit(c,'Tunnel | transparent barrel and ten brass hoops',x,y)
    B.cube(0,0,.233,10,42,.13,'slate')
    for k in range(12):
        t=pi*k/12;t1=pi*(k+1)/12
        B.poly([(5*cos(j),v,2.35+5*sin(j)) for v,j in ((-21,t),(21,t),(21,t1),(-21,t1))],[(0,1,2,3)],AQUA)
    for v in range(-21,22,4):
        B.hoop(0,v,2.35,5,.108,'brass','Y',24,5,pi)
        for s in (-1,1):B.post(5*s,v,.17,.12,2.18,'gold')
    for s in (-1,1):
        B.cube(5.04*s,0,1.26,.08,42,2.18,AQUA)
        B.cube(4.82*s,0,.47,.14,42,.18,LUME)
        B.cube(4.55*s,0,1.16,.19,42,.15,'brass')
        B.cube(16*s,0,.42,21.96,41.8,.47,'sand')
        B.cube(27.06*s,0,5.83,.36,42,11.32,BLUE)
        B.cube(16*s,0,11.43,22,42,.08,AQUA)
        for p in (-1,1):B.cube(16*s,21*p,5.8,22,.17,11.39,AQUA)
    B.cube(0,0,11.43,10.01,42,.08,AQUA)
    B.done()
    for s in (-1,1):
        B=_Kit(c,'Living reef | schools, coral, anemones and perches',x,y)
        for j in range(48):
            u=R.uniform(7,25)*s;v=R.uniform(-20,20);h=R.uniform(.55,2)
            B.ball(u,v,.68,(R.uniform(.7,1.93),R.uniform(.7,1.77),h),'slate' if j%2 else 'stone',7,4,floor=.64)
            q=['coral','mint','rose',PAPAYA,'leaf_light'][j%5]
            for k in range(4):
                du=R.uniform(-1,1);dv=R.uniform(-1,1)
                B.rod((u,v,.71+h*.85),(u+du,v+dv,.8+h*1.82+R.random()),.147,q,6,.051)
                B.ball(u+du,v+dv,.8+h*1.82,(.17,.17,.41),q,5,3)
        for j in range(70):
            _fish(B,s*R.uniform(6.8,24),R.uniform(-19.5,19.5),R.uniform(4,10),R.uniform(.35,1.29),
                  ['coral','gold','mint','cream',PAPAYA,LUME][j%6],R.uniform(-pi,pi))
        for k in range(8):
            _fish(B,s*R.uniform(.25,4),R.uniform(-19,19),R.uniform(8.31,10.41),R.uniform(.56,1.41),
                  ['gold',LUME,'peach'][k%3],R.uniform(.1,2.91))
        B.done()
        for v in (-10,10):
            B=_Kit(c,'Moon jellies | freestanding cylindrical tank',x+s*33,y+v)
            B.post(0,0,.17,3.71,.84,'ink',28);B.post(0,0,1,3.55,6.98,AQUA,28)
            for z in (1,8):B.hoop(0,0,z,3.61,.19,LUME,'Z',28)
            for j in range(8):
                u=2.16*cos(j*1.36);v1=2.16*sin(j*1.36);z=3.8+3.19*R.random()
                B.ball(u,v1,z,(.59,.59,.34),'lavender' if j%2 else LUME)
                for k in range(4):B.rod((u+.26*cos(1.57*k),v1+.26*sin(1.57*k),z),(u+R.uniform(-.5,.5),v1,z-R.uniform(.93,2.34)),.032,'cream',5)
            B.done()
        _desk(c,x+20*s,y-29,9,palette='teal',name='Blue gallery | learning desk')
    B=_Kit(c,'North wall | pelagic fish display',x,y)
    B.cube(0,33.1,6,59,.4,11.3,BLUE)
    B.cube(0,27.5,6,59,.08,11.3,AQUA)
    for j in range(26):_fish(B,R.uniform(-26,26),R.uniform(28.7,32),R.uniform(1.7,10.4),R.uniform(.53,1.77),['peach','ivory','mint','gold'][j%4],pi if j%2 else 0)
    B.done()

def _geode():
    x,y=-386,-215
    c=_venue('lucent-geode','星髓晶矿暗乘','ride',x,y,'双轨闭环 / 分组矿车与站台 / 晶簇、矿洞拱架、发光地脉')
    _shell(c,x,y,86,68,13.5,wall='sandstone',inlay='copper',floor='slate',gap=13,mode='dark')
    _portico(c,x,y,68,13.5,'G E O D E   R A I L',13,m='copper')
    _hip(c,x,y,86,68,13.5,7.1,'slate',.68,'Geode_Cavern')
    R=Random(4102)
    B=_Kit(c,'ROOF_Geode_Mountains',x,y,13.76)
    for i in range(40):
        u=R.uniform(-31,31);v=R.uniform(-20,20);a=R.uniform(4.1,12)
        B.ball(u,v,1.08,(a,a*.8,R.uniform(5.6,14.8)),['stone','slate','limestone'][i%3],7,4,floor=0)
    for i in range(20):
        u=R.uniform(-23,23);v=R.uniform(-15,15);size=R.uniform(2.25,4.78);w=R.uniform(14,27)
        p=(u,v,2);q=(u+u*.36,v+v*.35,w)
        B.rod(p,q,size,['teal','jade','mint','glass'][i%4],6,size*.75)
        B.rod(q,(q[0]+u*.095,q[1]+v*.075,w+size*1.58),size*.75,LUME if i%5==0 else 'mint',6,.03)
    B.done()
    def track(t,s=0):
        # Rounded ellipse with two lobes; rails use the actual planar tangent.
        X=33*cos(t);Y=20*sin(t)+3.25*sin(3*t)+2
        dx=-33*sin(t);dy=20*cos(t)+9.75*cos(3*t);a=atan2(dy,dx)
        return (X-s*sin(a),Y+s*cos(a),.49+.84*(1+sin(t))**2),a
    B=_Kit(c,'Mining railway | continuous twin rails, ties and trestles',x,y)
    for i in range(172):
        t=i*tau/172;p,a=track(t)
        for s in (-.81,.81):
            B.rod(track(t,s)[0],track(t+tau/172,s)[0],.092,'brass',8)
        B.cube(p[0],p[1],p[2]-.19,.24,2.55,.22,'wood',a)
        if i%3==0:
            for j in (-.72,.72):
                q=track(t,j)[0]
                if p[2]>.55:B.post(q[0],q[1],.16,.148,p[2]-.34,'ink',6)
        if i%11==0 and not 3.78<t<5.65:
            p0=track(t,-2.46)[0];p1=track(t,2.46)[0]
            for q in (p0,p1):
                B.post(q[0],q[1],.17,.23,p[2]+4.44,'wood',8)
                B.ball(q[0],q[1],p[2]+3.7,.32,'light')
            B.cube(p[0],p[1],p[2]+4.55,.48,6,.42,'wood',a)
    B.done()
    for g,phase in enumerate((.19,2.39,4.58)):
        for j in range(3):
            if j:
                # Constant arc distance matters here: the rail is deliberately not circular.
                prev=track(phase)[0]
                while math.dist(prev,track(phase)[0])<4.42:phase+=.001
            (U,V,W),a=track(phase)
            B=_Kit(c,'Mine train %d | carriage %d'%(g+1,j+1),x+U,y+V,W)
            B.cube(0,0,.38,3.33,2.03,.49,'ink')
            B.cube(0,0,.79,3.36,2.24,.53,'terra')
            for n in (-1,1):
                B.cube(0,n*1.05,1.16,3.34,.14,.64,'wood')
                B.cube(0,n*1.07,1.51,3.45,.18,.12,'gold')
                for u in (-1.1,1.1):B.rod((u,n*.69,.29),(u,n*1.02,.29),.32,'rubber',12)
            for u in (-.72,.79):
                B.cube(u,0,1.16,.79,1.81,.24,'lightwood')
                B.cube(u-.40,0,1.61,.15,1.83,.95,'darkwood')
                B.cube(u+.46,0,1.61,.13,1.89,.13,'brass')
            B.ball(1.69,0,.87,.23,'light')
            B.done().rotation_euler[2]=a
    B=_Kit(c,'Ore quay | boarding deck, switchback railing and dispatch',x,y)
    B.cube(0,-19.72,.477,13.70,6.86,.614,'wood')
    for i in range(4):
        B.cube(0,-23.39-i*.48,.416-i*.069,9,.48,.49-i*.138,'lightwood')
    for i in (-1,1):
        for j in range(4):B.cube(i*(10.4+2*j),-22.61,.236,.23,6,.131,'gold')
    B.done()
    _desk(c,x+23,y-27,9,palette='copper',name='Dispatch | station office')
    B=_Kit(c,'Grotto | ore veins and basalt columns',x,y)
    for j in range(64):
        a=R.random()*tau;rs=R.random()**.55
        u=21*rs*cos(a);v=9*rs*sin(a)+2;h=R.uniform(1.8,8.45)
        B.ball(u,v,.75,(3.55,2.83,h*.6),'stone' if j%2 else 'ink',7,4,floor=.17)
        for k in range(3):
            q=(u+R.uniform(-2.45,2.45),v+R.uniform(-2.25,2.25),h+R.uniform(0,2))
            m=[LUME,'teal','lavender','mint','gold'][int(5*R.random())]
            r=R.uniform(.35,1)
            B.rod((u,v,.77),q,r,m,6,r*.77)
            B.rod(q,(q[0]+.18,q[1]+.12,q[2]+r*1.87),r*.77,m,6,.02)
    rail=[track(tau*i/384)[0] for i in range(384)]
    for i in range(38):
        t=i*tau/38
        if 3.75<t<5.8:continue
        U=39.37*cos(t);V=30.13*sin(t)
        radius=min(3.1,min(hypot(X-U,Y-V) for X,Y,_ in rail)-3.42)
        if radius>.46:B.ball(U,V,2.89,(radius,radius*.91,R.uniform(4,10)),'slate' if i%2 else 'stone',6,4,floor=.17)
    B.done()

def _palm(c,x,y,h,m='leaf',pot=True):
    B=_Kit(c,'Palm | fan leaves and fluted planter',x,y)
    if pot:
        B.post(0,0,.17,h*.11,h*.114,'ivory',10,h*.15)
        B.post(0,0,.17+h*.114,h*.16,.15,'brass',12)
        B.post(0,0,.32+h*.114,h*.145,.08,'darkwood',12)
    B.rod((0,0,.24),(.26,0,h*.8),h*.039,'wood',9,h*.023)
    for j in range(12):
        t=2.4*j;r=h*(.23+.12*(j%3)/2)
        def point(a,b,z):return (.26+a*r*cos(t)-b*r*sin(t),a*r*sin(t)+b*r*cos(t),z*h)
        B.rod(point(0,0,.78),point(.53,0,.92),.057,'leaf_light',5)
        B.poly([point(0,0,.79),point(.57,-.18,.89),point(.54,0,.98),point(.57,.18,.88),point(1,0,.74+.11*(j%3))],
               [(0,1,2),(0,2,3),(2,1,4),(2,4,3)],m if j%2 else 'leaf_light')
    B.done()

def _dining(c,x,y,n=4,seat='teal',cloth='cream',big=1):
    B=_Kit(c,'Bistro | freestanding table, settings and chairs',x,y)
    B.post(0,0,.17,.52,.115,'ink',12);B.post(0,0,.285,.11,.73,'brass',8)
    B.post(0,0,1.015,1.10*big,.14,'wood',24);B.post(0,0,1.155,1.08*big,.055,cloth,24)
    B.post(0,0,1.21,.133,.36,'glass',8,.08);B.ball(0,0,1.67,(.26,.25,.18),'flower',7,4)
    for j in range(n):
        a=j*tau/n+pi/4;u,v=cos(a),sin(a);w=1.6*big
        B.post(.72*u*big,.72*v*big,1.21,.219,.048,'white',12)
        B.post(.58*u*big-.31*v,.58*v*big+.31*u,1.21,.091,.182,'gold',8)
        B.post(w*u,w*v,.17,.17,.51,'wood',8,.11)
        B.cube(w*u,w*v,.70,.73,.69,.16,seat,a-pi/2)
        B.cube((w+.32)*u,(w+.32)*v,1.04,.72,.133,.79,seat,a-pi/2)
        B.cube((w+.32)*u,(w+.32)*v,1.45,.75,.144,.064,'gold',a-pi/2)
    B.done()

def _palmhouse():
    x,y=-275,-215
    c=_venue('lucent-palm','月光温室餐厅','building',x,y,'三跨玻璃花房 / 棕榈与浮莲池 / 餐台、备餐区和独立桌椅')
    _shell(c,x,y,82,66,12,wall='cream',inlay='jade',floor='limestone',gap=14,mode='winter')
    _portico(c,x,y,66,12,'T H E   P A L M S',14,m='mint')
    _wave(c,x,y,82,66,12,10,True,3,'Palm_Crystal_Conservatory')
    B=_Kit(c,'Atrium | pool, lotus and illuminated fountain',x,y)
    B.post(0,0,.175,12.6,.45,'ivory',48)
    B.post(0,0,.625,11.8,.11,'water',48)
    B.hoop(0,0,.72,12.15,.19,'gold','Z',64)
    B.post(0,0,.75,2.38,2.3,'stone',16,1.05)
    B.post(0,0,3.05,1.18,1.36,'ivory',24,3.35)
    B.post(0,0,4.41,3.38,.15,'gold',24);B.post(0,0,4.58,3.17,.06,'water',24)
    for i in range(14):
        a=tau*i/14;r=8+i%3
        B.post(r*cos(a),r*sin(a),.752,.73+.30*(i%2),.06,'grass_dark',12)
        B.ball(r*cos(a),r*sin(a),.88,(.36,.31,.158),'flower')
        B.ball(1.5*cos(a),1.5*sin(a),4.8,(1.28,.45,.48),'peach' if i%2 else 'rose',8,5,a)
        last=(2.84*cos(a),2.84*sin(a),4.59)
        for j in range(1,9):
            q=j/8;p=((2.84+3*q)*cos(a),(2.84+3*q)*sin(a),4.59+3.4*q-7.24*q*q)
            B.rod(last,p,.044,LUME,5);last=p
    B.ball(0,0,5.6,1.17,STAR,16)
    for X in (-14.0,14.0):
        for Y in range(-29,31,10):
            B.post(X,Y,.17,.43,.71,'stone',10)
            B.post(X,Y,.88,.26,11.1,'cream',10)
            B.post(X,Y,11.23,.47,.68,'brass',10)
    B.done()
    for s in (-1,1):
        for t in (-1,1):
            for i in (-11,0,11):
                _palm(c,x+s*36,y+i+t*15,7.45 if i!=0 else 10.8)
            _palm(c,x+s*11,y+t*12,8.25,'jade')
        for i in range(3):
            for j in range(6):
                _dining(c,x+s*(17.65+i*6.94),y-23+j*7.34,4 if i!=1 else 3,'teal' if (i+j)%2 else 'rose')
        _desk(c,x+s*21,y+23,16,palette='teal',name='Tea station | espresso and bar')
        for j in range(6):
            if j==2:continue
            _dining(c,x+s*(5.45+6*(j%3)),y-16.87-(j//3)*11.8,3,'gold')
    B=_Kit(c,'Pantry | service openings, kitchen islands and plate racks',x,y)
    for s in (-1,1):
        B.cube(s*18,26,2.18,28,.41,4.06,'ivory')
        B.cube(s*18,30,.88,25,2.05,1.39,'slate')
        B.cube(s*18,30,1.62,25,2.16,.13,'cream')
        for j in range(9):
            X=s*(7+2.66*j)
            B.cube(X,29,.88,2.48,.08,1.31,'wood')
            B.post(X,30,1.71,.49,.42,'slate',12)
            B.post(X,30,2.13,.53,.05,'brass',12)
    B.done()

def _museum():
    x,y=-165,-215
    c=_venue('lucent-museum','云汐机械博物馆','building',x,y,'浮空艇展馆 / 铜制潮汐仪 / 齿轮模型与拱廊微缩建筑展柜')
    _shell(c,x,y,80,68,15.8,wall='ivory',inlay='deep_jade',floor='sandstone',mode='bright')
    _portico(c,x,y,68,15.8,'A E R I U M',m='navy')
    _hip(c,x,y,80,68,15.8,6.72,'roof',.61,'Museum_Mansard')
    _corner(c,x,y,22.58,8.8,21.3,'jade','Museum_Clock')
    B=_Kit(c,'ROOF_Tower_Dials',x,y,26.1)
    for s in (-1,1):
        B.rod((0,8.69*s,0),(0,9.46*s,0),3.69,'cream',32)
        B.hoop(0,s*9.51,0,3.68,.22,'gold','Y')
        B.rod((0,s*9.56,0),(-1.77,s*9.57,1.82),.16,'ink')
        B.rod((0,s*9.56,0),(2.86,s*9.57,.54),.13,'ink')
        for i in range(12):B.ball(3.08*cos(i*pi/6),s*9.56,3.08*sin(i*pi/6),.17,'brass',7,4)
    B.done()
    for s in (-1,1):
        for t in (-1,1):_corner(c,x+34*s,y+28*t,15.8,4.1,11,'copper','Museum_Louvre')
    B=_Kit(c,'Museum | floating dirigible, inspection gondola and propellers',x,y+1)
    B.post(0,0,.174,14.44,.31,'ink',48);B.hoop(0,0,.49,14.02,.09,'gold','Z',48)
    B.star(0,0,.497,12.88,'lightwood',False,16)
    B.ball(0,0,8.81,(16.42,5.37,5.17),'linen',32,16)
    for i in range(-3,4):
        u=i*4;R=5.42*sqrt(1-(u/16.49)**2)
        B.hoop(u,0,8.81,R,.133,'copper','X',40)
        if i%2==0:
            for j in (-1,1):B.rod((u,R*j*.8,6.23),(u*.5,j,3.4),.055,'ink')
    B.cube(0,0,2.99,11,3.15,1.67,'wood')
    B.cube(0,0,3.9,11.41,3.39,.21,'teal')
    for i in range(-4,5):
        for j in (-1,1):B.cube(1.13*i,1.59*j,3.14,.84,.09,.59,LUME)
    for j in (-1,1):
        B.post(j*4,0,.49,.27,1.75,'brass')
        B.ball(-13,4*j,8.87,(4.03,3.75,.24),'coral')
    B.ball(-13,0,10.6,(3,.24,4.88),'coral')
    B.rod((16,0,8.87),(17.84,0,8.87),.38,'gold')
    B.ball(17.88,0,8.87,(.32,3.21,.49),'wood')
    B.done()
    for s in (-1,1):
        B=_Kit(c,'Museum | automata, brass differentials and cases',x,y)
        for j in range(5):
            v=-21+j*10.81;u=s*28
            B.cube(u,v,1,9,6,1.65,'deep_jade')
            B.cube(u,v,1.86,9.33,6.26,.18,'brass')
            B.cube(u,v,4.91,9.26,6.21,5.93,GL)
            for k in (-1,1):
                for t in (-1,1):B.post(u+4.59*k,v+3.09*t,1.93,.071,6,'gold',6)
            if j%2:
                for l in range(3):
                    U=u+(l-1)*2.57
                    B.cube(U,v,3,2.17,3.14,2.11,'cream')
                    B.post(U,v,4.05,1.71,2.65,'teal',6,.11)
                    for t in (-1,1):B.cube(U,v+1.58*t,3.15,1,.11,.95,'glass')
            else:
                for k in (-1,1):
                    U=u+k*1.93;Z=4.8+k*.71
                    B.hoop(U,v,Z,1.76,.31,'gold','Y',24)
                    B.rod((U,v,1.95),(U,v,Z),.17,'ink')
                    for i in range(12):
                        a=tau*i/12
                        B.rod((U,v,Z),(U+2.22*cos(a),v,Z+2.22*sin(a)),.168,'copper',7)
            B.cube(u-s*5.54,v,.87,.37,1.64,1.37,'slate')
            B.cube(u-s*5.54,v,1.62,.74,1.88,.16,'cream')
        B.done()
        _desk(c,x+s*16,y-28,9,palette='copper',name='Gallery | catalogue desk')
        for u in range(5):bench('Museum settee',x+s*11,y+26-u*2.5,.19,c,s*pi/2)

def _arcade():
    x,y=-386,-306
    c=_venue('lucent-arcade','星潮游艺厅','ride',x,y,'街机廊 / 双人气垫球 / VR 座舱 / 环形投球机 / 兑奖台')
    _shell(c,x,y,84,48,11.8,face=1,wall='cream',inlay='navy',floor='ink',mode='dark')
    _portico(c,x,y,48,11.8,'S T A R   A R C A D E',face=1,m='rose')
    _hip(c,x,y,84,48,11.8,5.23,'terra',.75,'Arcade_Marquee')
    for side in (-1,1):
        _dome(c,x+side*25,y,17.12,8.7,5.7,'teal','Arcade_Dome',12)
        B=_Kit(c,'Arcade | twin cabinet gallery',x,y)
        for j in range(11):
            u=side*(7.9+2.91*j)
            B.cube(u,-19.9,1.78,2.35,2.1,3.19,'teal' if j%2 else 'terra')
            B.cube(u,-18.77,2.15,1.97,.26,1.69,'ink')
            B.cube(u,-18.62,2.15,1.69,.066,1.36,LUME if j%2 else 'light')
            B.star(u,-18.56,2.15,.49,VEL if j%2 else 'navy',True,j%4+4)
            B.cube(u,-18.42,1.31,2.14,.91,.19,'gold')
            B.post(u-.46,-18.3,1.41,.062,.29,'ink',6);B.ball(u-.46,-18.3,1.75,.14,'coral')
            for t in range(3):B.post(u+.18+t*.21,-18.23,1.41,.073,.071,'red',7)
            B.post(u,-16.87,.17,.35,.73,'slate',10,.18);B.post(u,-16.87,.9,.54,.14,'coral',12)
        B.done()
        for i in (-4,5):
            for j in range(3):
                U=x+side*(8+j*6.18)
                B=_Kit(c,'Air hockey | bats, puck and scoreboard',U,y+i)
                B.cube(0,0,.76,2.35,4.65,1.2,'navy')
                B.cube(0,0,1.38,2.44,4.78,.12,'cream')
                for t in (-1,1):
                    B.cube(t*1.23,0,1.53,.13,4.92,.22,LUME)
                    B.cube(0,t*2.39,1.53,2.52,.14,.19,'copper')
                    B.post(-.35*t,t*1.65,1.44,.22,.18,'red' if t==1 else 'teal')
                B.hoop(0,0,1.453,.64,.031,'rose');B.post(.45,.24,1.44,.153,.09,'ink')
                B.done()
        for i in range(3):
            B=_Kit(c,'VR | suspended two-seat motion pod',x+side*31,y-10+i*10)
            B.post(0,0,.17,4.15,.51,'navy',24,3.75);B.hoop(0,0,.69,3.67,.108,LUME)
            B.hoop(0,0,3.87,3.25,.31,'cream','Y',32)
            B.hoop(0,0,3.87,2.87,.12,'coral','X',32)
            B.cube(0,0,2.53,4.25,2.27,.29,'ink')
            for j in (-1,1):
                B.cube(j*.91,.1,2.93,1.52,1.29,.51,'rose')
                B.cube(j*.91,-.48,3.73,1.51,.36,2.1,'terra')
                B.cube(j*.91,.28,4.01,.8,.56,.38,'slate')
                B.cube(j*.91,.58,4.01,.63,.12,.21,LUME)
            B.done()
        _desk(c,x+side*16,y+17,13,1,'rose','Arcade | prize counters')
    B=_Kit(c,'Arcade | projection floor',x,y)
    B.cube(0,1,.177,7.93,42,.011,'navy')
    for j in range(-3,4):
        B.star(0,j*5.37,.20,1.23,LUME if j%2 else 'light',False,5,pi/2)
    B.done()

def _shop(c,x,y,bread=False):
    B=_Kit(c,'Shop | linen-striped awnings',x,y)
    for s in (-1,1):
        for i in range(10):
            u=s*(6.2+i*1.067)
            B.cube(u,25.16,4.37,1.066,2.62,.16,'cream' if i%2 else ('rose' if bread else 'jade'))
            B.ball(u,26.38,4.31,(.53,.22,.51),'cream' if i%2 else ('rose' if bread else 'jade'),8,4)
    B.done()
    for s in (-1,1):
        B=_Kit(c,'Shop | goods, wall shelving and stock',x,y)
        for j in range(4):
            U=s*14.61;V=-17+j*9.5
            B.cube(U+s*.63,V,2.15,.17,8.46,3.93,'wood')
            for l in range(4):
                Z=.61+l*.91
                B.cube(U,V,Z,1.97,8.48,.17,'lightwood')
                for t in range(8):
                    W=V+(t-3.5)*1.013
                    if bread:
                        B.ball(U,W,Z+.35,(.56,.38,.29),PAPAYA if (l+t)%2 else 'peach',8,4)
                        B.cube(U,W,Z+.6,.49,.076,.075,'cream',.48)
                    else:
                        B.cube(U,W,Z+.39,.88,.76,.62,['rose','teal','lavender','peach'][(t+j+l)%4])
                        B.cube(U,W,Z+.41,.949,.11,.69,'gold')
                        B.cube(U,W,Z+.72,.18,.81,.085,'gold')
        B.done()
    if bread:
        for s in (-1,1):
            for i in range(3):_dining(c,x+7.75*s,y+11.7-6.42*i,3,'rose','linen',1.16)
        B=_Kit(c,'Pastry | glazed display and stone bread oven',x,y)
        B.cube(0,-9,.91,18,2.3,1.48,'wood')
        B.cube(0,-9,1.71,18.28,2.44,.17,'cream')
        B.cube(0,-9,2.36,18.12,2.39,1.17,GL)
        for j in range(12):
            u=(j-5.5)*1.43
            B.post(u,-9,1.81,.59,.09,'white',12)
            B.post(u,-9,1.90,.49,.33,'rose' if j%2 else PAPAYA,12)
            B.post(u,-9,2.23,.47,.10,'cream',12)
            B.ball(u,-9,2.43,.18,'red',6,4)
        B.cube(0,-19,1.13,7.41,6.33,1.92,'stone')
        B.ball(0,-19,2.11,(3.6,3.32,2.78),'terra',16,9,floor=.19)
        B.ball(0,-16.09,2.26,(2.1,.66,1.57),'ink',16,9)
        B.ball(0,-15.56,2.21,(1.33,.21,.75),'light',14,7)
        B.post(0,-19,3.91,1.08,5.18,'copper',12,.84)
        B.done()
    else:
        _desk(c,x,y-15,16,1,'jade','Curios | gift wrapping')
        for s in (-1,1):
            for j in range(3):
                B=_Kit(c,'Souvenirs | miniature hot-air balloons',x+s*6.91,y+11-j*9)
                B.post(0,0,.17,2.87,1.13,'wood',16,2.62)
                B.post(0,0,1.3,2.93,.18,'gold',16)
                for k in range(7):
                    u=1.91*cos(tau*k/7);v=1.91*sin(tau*k/7)
                    B.post(u,v,1.48,.28,.47,'copper',8,.32)
                    B.post(u,v,1.95,.043,.58,'gold',6)
                    B.ball(u,v,2.91,(.51,.51,.71),['coral','mint','cream'][k%3])
                B.ball(0,0,2.63,(.99,.98,1.18),'teal')
                B.done()

def _shops():
    for x,bread in ((-299,True),(-251,False)):
        y=-306;m='terra' if bread else 'teal'
        c=_venue('lucent-bakery' if bread else 'lucent-curio','晚霞烘焙屋' if bread else '拾光纪念铺',
                 'service',x,y,'炉窑 / 蛋糕陈列柜 / 面包架 / 小桌座' if bread else '礼品墙 / 热气球展台 / 包装收银')
        _shell(c,x,y,34,48,9.5,face=1,wall='cream',inlay=m,floor='lightwood',gap=8,mode='bright')
        _portico(c,x,y,48,9.5,'P A T I S S E R I E' if bread else 'S O U V E N I R S',8,1,m)
        _hip(c,x,y,34,48,9.5,7.86,m,.81,'Bakery' if bread else 'Souvenir')
        _shop(c,x,y,bread)
        if bread:
            B=_Kit(c,'ROOF_Oven_Chimney',x,y-19)
            B.post(0,0,9,1.32,11,'terra',10,1.08);B.post(0,0,20,1.44,.7,'cream',10)
            B.post(0,0,20.7,1.59,1.6,'copper',10,.29)
            B.done()
        else:_corner(c,x,y+7,17.4,3.82,8.32,'gold','Souvenir_Belfry')

def _service():
    x,y=-165,-306
    c=_venue('lucent-service','微澜游客中心','service',x,y,'咨询和轮椅借用 / 急救床位 / 失物招领 / 分隔盥洗室')
    _shell(c,x,y,80,48,9.23,face=1,wall='ivory',inlay='jade',mode='bright')
    _portico(c,x,y,48,9.23,'G U E S T   C A R E',face=1,m='deep_jade')
    _hip(c,x,y,80,48,9.23,5.55,'jade',.66,'Care_Pavilion')
    B=_Kit(c,'ROOF_Care_Skylight',x,y,14.87)
    B.post(0,0,0,8.06,.63,'gold',32);B.post(0,0,.63,7.8,.53,'cream',32)
    B.cube(0,0,1.19,3.16,11.7,.21,'teal');B.cube(0,0,1.19,11.7,3.16,.21,'teal')
    B.done()
    _desk(c,x,y-.75,17,1,'jade','Reception | guest care')
    B=_Kit(c,'Care | internal partitions with side access and sanitary cubicles',x,y)
    for s in (-1,1):
        for v,l in ((-11,25),(17,13)):
            B.cube(s*16,v,2.48,.31,l,4.61,'cream')
        B.cube(s*29,-7,2.26,20,.32,4.16,'ivory')
        B.cube(s*12,-7,2.29,8,.32,4.23,'ivory')
        for j in range(4):
            u=s*(20.69+j*4.74)
            B.cube(u+2.3*s,-19,1.81,.12,8.41,3.27,'jade')
            B.cube(u,-14.8,1.69,4.01,.13,3,'mint')
            B.cube(u,-22.15,.92,1.29,.62,1.52,'white')
            B.ball(u,-21.21,.72,(.63,.93,.51),'cream')
            B.hoop(u,-21.11,1.08,.52,.081,'white')
        for j in range(3):
            u=s*(25+4*j)
            B.cube(u,-8.4,.73,2.64,1.83,1.13,'stone')
            B.ball(u,-8.4,1.33,(.87,.64,.24),'white')
            B.rod((u,-7.72,1.32),(u,-7.72,1.88),.062,'brass')
            B.cube(u,-7.21,2.32,2.03,.09,1.46,'glass')
        for j in range(3):
            for k in range(3):
                u=s*(20.66+j*6.34);v=3.3+6.63*k
                if s==1 and j!=0:
                    B.cube(u,v,.51,2.91,5.27,.68,'ink')
                    B.cube(u,v,.99,2.84,5.18,.37,'white')
                    B.cube(u,v-1.81,1.32,2.36,.86,.29,'cream')
                    B.cube(u,v+.45,1.23,2.94,3.27,.18,'mint')
                    B.cube(u+2.12,v,1.72,.16,6.02,3.11,'linen')
                elif s==-1:
                    for t in range(3):
                        B.cube(u+t*1.52,v,1.55,1.45,1.61,2.76,'teal' if t%2 else 'slate')
                        B.cube(u+t*1.52+.37,v+.84,1.64,.14,.11,.32,'gold')
    B.done()
    for i in range(4):
        for s in (-1,1):bench('Waiting | teak bench',x+10.5*s,y+4+i*4.42,.17,c,pi/2*s)
    for i in range(4):
        B=_Kit(c,'Care | wheelchair',x-10+i*3.4,y-16)
        B.cube(0,0,.96,1.03,1.08,.18,'teal');B.cube(0,-.48,1.38,1.07,.15,.87,'ink')
        for s in (-1,1):
            B.hoop(s*.61,0,.83,.65,.072,'rubber','X',18)
            B.rod((s*.61,-.41,1.82),(s*.61,.73,.48),.057,'brass',6)
            B.hoop(s*.61,.73,.34,.17,.06,'ink','X',12)
        B.done()

def _avenue():
    c=_venue('lucent-colonnade','琉光剧院城·步道与花庭','scenery',-275,-201,'十馆通廊 / 12 米十字主路 / 外环与门庭 / 桂树、石座和引路灯')
    R=Random(6549)
    B=_Kit(c,'Promenades | crossings, thresholds and star mosaics',-275,-200)
    def paving(x,y,w,d,z,m):
        B.cube(x+275,y+200,z/2,w,d,z,m)
    for y in (-168,-265):
        paving(-275,y,330,12,.15,'pave')
        for dy in (-5.84,5.84):
            paving(-275,y+dy,330,.32,.177,'cream')
        for t in range(33):
            u=-435+10*t
            if min(abs(u+329),abs(u+219))>8:paving(u,y,.15,11.67,.161,'sandstone')
    for x in (-329,-219):
        paving(x,-202.5,12,275,.146,'sandstone')
        for dx in (-5.86,5.86):
            paving(x+dx,-202.5,.28,275,.171,'cream')
        for y in (-168,-265):
            B.post(x+275,y+200,.151,8.25,.031,'cream',32)
            B.post(x+275,y+200,.182,7.2,.033,'teal',32)
            B.star(x+275,y+200,.22,6.7,'gold')
            B.hoop(x+275,y+200,.218,5.52,.083,'cream')
    for x in (-436,-114):paving(x,-202.5,8,275,.134,'stone')
    for y in (-69,-336):paving(-275,y,328,8,.126,'limestone')
    for x,y,w,d in [(-386,-154.9,39,15),(-274,-153.97,56,16.52),(-165,-153.87,47,16.28),
                    (-386,-253.89,44,11.04),(-275,-253.29,44,12.17),(-165,-253.9,44,11.11),
                    (-386,-276.49,44,11.31),(-299,-276.53,22,11.42),(-251,-276.53,22,11.42),(-165,-276.52,42,11.35)]:
        paving(x,y,w,d,.138,'limestone')
        for side in (-1,1):
            paving(x+side*(w/2-.36),y,.36,d,.158,'sandstone')
            lamp('Turquoise theatre lantern',x+side*(w/2-1.36),y,.14,c,h=4.35)
    paving(-275,-302,8,62,.114,'sandstone')
    B.done()
    beds=_Kit(c,'Gardens | limestone ribbon planters and flowers',-275,-200)
    def grove(u,v,r=2.6):
        beds.post(u+275,v+200,0,r,.5,'cream',12,r*.99)
        beds.post(u+275,v+200,.51,r*.89,.085,'grass_dark',12)
        for j in range(7):
            a=tau*j/7;rr=r*.73
            beds.ball(u+275+rr*cos(a),v+200+rr*sin(a),.91,(.7,.66,.56),'flower' if j%3==0 else 'leaf_light',6,4)
        tree('Lucent garden | parasol tree',u,v,.6,R.uniform(5.61,9.61),c,R.choice((0,1,1,2,3)))
    for x in (-329,-219):
        for v in (-78,-94,-111,-129,-145,-188,-202,-218,-234,-248,-287,-305,-324):
            for s in (-1,1):
                u=x+s*8.86
                grove(u,v,2.19)
                if int(v)%3==0:lamp('Crossing lantern',u,v-5,.13,c,h=4.7)
    for v,us in ((-156,(-425,-412,-357,-345,-312,-238,-204,-191,-135,-124)),
                 (-254,(-425,-415,-358,-344,-313,-304,-246,-235,-204,-195,-136,-124)),
                 (-276,(-423,-415,-358,-345,-313,-284,-266,-236,-205,-193,-136,-124))):
        for j,u in enumerate(us):
            grove(u,v,2.34)
            bench('Terrazzo bench',u,v+(-3.26 if v>-270 else 3.26),.1,c,rot=0 if v>-270 else pi)
    for u,v in ((-418,-80),(-410,-79),(-356,-80),(-350,-90),(-423,-134),(-351,-137)):
        grove(u,v)
    beds.done()

def build():
    _pal()
    _orrery()
    _opera()
    _ocean()
    _geode()
    _palmhouse()
    _museum()
    _arcade()
    _shops()
    _service()
    _avenue()
