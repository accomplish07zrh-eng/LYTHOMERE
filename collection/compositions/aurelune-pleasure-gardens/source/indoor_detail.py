"""LYTHOMERE chamber details | editorial layer for the 13 furnished halls.
This file only appends to a venue that is present. No reference to a second
collection is needed when a venue is taken out of the model. Interior luminaires
are Blender-only; their mesh counterparts stay in the exported assets.

The Chinese lettering is a set of independent, editable triangle meshes, not
textures or a system font link. Build-time source: the SC face of Noto Serif CJK
(when supplied by the system), flattened and tessellated once per character.
"""
import bpy, math
from math import pi,tau,sin,cos,sqrt,hypot,atan2
from pathlib import Path
from random import Random
from functools import lru_cache
from mathutils import Vector
from park_common import mat,M
import zone_interiors as I

SLUGS=('social-mooncourt','social-teahouse','social-cardroom','lucent-opera',
       'lucent-orrery','lucent-ocean','lucent-geode','lucent-museum','lucent-palm',
       'lucent-arcade','lucent-bakery','lucent-curio','lucent-service')
TAG='lucent_detail_v3'
def _palette():
    global IVORY,EMERALD,BEESWAX,OAK,VERDIGRIS,AZURE,SILK,BLUSH,TIDE,PEARL,SAFFRON,ONYX,INDIGO
    I._pal()
    IVORY=mat('Lacquer_Porcelain','#F2E6D2',.05,.27)
    EMERALD=mat('Lacquer_Emerald','#224F49',.1,.28)
    BEESWAX=mat('Lantern_Beeswax','#FFCE85',.02,.42,.69)
    OAK=mat('Lacquer_Mahogany','#5C3632',.13,.32)
    VERDIGRIS=mat('Lacquer_Verdigris','#80B0A3',.18,.24)
    AZURE=mat('Alga_Blue','#77D7DB',.05,.33,.65)
    SILK=mat('Lantern_Unbleached_Silk','#FFE4B3',.02,.37,.39)
    BLUSH=mat('Lacquer_Persimmon','#C56240',.11,.32)
    TIDE=mat('Alga_Lapis','#1C4057',.14,.31,.073)
    PEARL=mat('Shell_Lustre','#BFD0C7',.23,.29)
    SAFFRON=mat('Lamp_Saffron','#EB965A',.01,.48,.82)
    ONYX=mat('Lacquer_Obsidian','#20262F',.13,.33)
    INDIGO=mat('Night_Coffer','#172638',.02,.72)

def _font():
    global _glyphset,_charmap,_fontfile,_Pen
    _glyphset=None;_fontfile=None
    # Nothing is downloaded. If neither the optional fontTools package nor
    # the SC font is installed, the existing Latin marquees remain in place.
    p=Path('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc')
    alternatives=(p,Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'),
                  Path(__file__).resolve().with_name('NotoSerifCJKsc-Bold.otf'))
    p=next((t for t in alternatives if t.is_file()),None)
    if p is None:return
    try:
        from fontTools.ttLib import TTFont
        from fontTools.pens.basePen import BasePen
    except ImportError:return
    _fontfile=TTFont(str(p),fontNumber=2 if p.suffix=='.ttc' else 0,lazy=True)
    _charmap=_fontfile.getBestCmap()
    _glyphset=_fontfile.getGlyphSet()
    class Pen(BasePen):
        def __init__(self,source):
            super().__init__(source);self.paths=[];self.q=[]
        def _moveTo(self,p):self.q=[p]
        def _lineTo(self,p):
            if self.q[-1]!=p:self.q.append(p)
        def _curveToOne(self,a,b,c):
            p=self.q[-1]
            # More samples on long, visibly curved calligraphic strokes.
            n=2 if math.dist(p,c)<130 else 3
            for j in range(1,n+1):
                t=j/n;k=1-t
                self._lineTo(tuple(p[i]*k**3+3*a[i]*k*k*t+3*b[i]*k*t*t+c[i]*t**3 for i in (0,1)))
        def _qCurveToOne(self,a,b):
            p=self.q[-1]
            for t in (.5,1):self._lineTo(tuple(p[i]*(1-t)**2+2*a[i]*t*(1-t)+b[i]*t*t for i in (0,1)))
        def _closePath(self):
            if len(self.q)>1 and self.q[0]==self.q[-1]:self.q.pop()
            if len(self.q)>=3:self.paths.append([Vector((u,v,0.)) for u,v in self.q])
            self.q=[]
        def _endPath(self):self._closePath()
    _Pen=Pen

@lru_cache(maxsize=300)
def _letter(ch):
    if _glyphset is None or ord(ch) not in _charmap:return [],[]
    pen=_Pen(_glyphset);_glyphset[_charmap[ord(ch)]].draw(pen)
    if not pen.paths:return [],[]
    # One global triangulation and explicit even-odd classification. Several
    # SC ideographs combine disjoint outlines with nested counters, for which
    # a single polygon-fill call can generate overlapping triangles.
    from mathutils.geometry import delaunay_2d_cdt
    coords=[];edges=[];segments=[]
    for loop in pen.paths:
        first=len(coords)
        for j,p in enumerate(loop):
            q=loop[(j+1)%len(loop)]
            coords.append(p.xy);edges.append((first+j,first+(j+1)%len(loop)))
            if abs(q.y-p.y)>.00001:
                segments.append((min(p.y,q.y),max(p.y,q.y),p.x,p.y,(q.x-p.x)/(q.y-p.y)))
    vs,_,faces,*_=delaunay_2d_cdt(coords,edges,[],0,.0001,False)
    dx=(max(p.x for p in vs)+min(p.x for p in vs))*.5
    dy=(max(p.y for p in vs)+min(p.y for p in vs))*.5
    pts=[((p.x-dx)*.001,(p.y-dy)*.001) for p in vs];tri=[]
    for i,j,k in faces:
        p=(vs[i]+vs[j]+vs[k])/3
        qx=p.x;qy=p.y
        count=sum(1 for lo,hi,xx,yy,slope in segments if lo<=qy<hi and qx<xx+slope*(qy-yy))
        if count%2:
            sig=(vs[j]-vs[i]).cross(vs[k]-vs[i])
            if abs(sig)>.05:tri.append((i,j,k) if sig>0 else (i,k,j))
    return pts,tri

class Kit(I._Kit):
    def __init__(self,c,name,u=0,v=0,h=0):
        super().__init__(c,name,c['anchor_x']+u,c['anchor_y']+v,h)
    def cut(self,x,y,z,pts,th,m,a=0):
        # Rounded outline extruded parallel to z.
        n=len(pts);ca,sa=cos(a),sin(a)
        V=[(x+u*ca-v*sa,y+u*sa+v*ca,z+t) for t in (-th*.5,th*.5) for u,v in pts]
        F=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
        self.poly(V,F,m)
    def soft(self,x,y,z,w,d,th,bevel,m,a=0):
        r=min(bevel,.48*w,.48*d);p=[]
        for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            for j in range(4):
                t=pi*.5*(i+j/3)
                p.append(((w*.5-r)*sx+cos(t)*r,(d*.5-r)*sy+sin(t)*r))
        self.cut(x,y,z,p,th,m,a)
    def lathe(self,x,y,z,profile,m,n=12,caps=True):
        # The profile runs bottom to top and can turn back inside a vessel.
        V=[(x+r*cos(i*tau/n),y+r*sin(i*tau/n),z+h) for r,h in profile for i in range(n)]
        F=[]
        for j in range(len(profile)-1):
            o=j*n
            for i in range(n):
                a=o+i;b=o+(i+1)%n;F.append((a,b,b+n,a+n))
        if caps:F.extend([tuple(reversed(range(n))),tuple(range(len(V)-n,len(V)))])
        self.poly(V,F,m)
    def seam(self,pts,r,m,n=5):
        for a,b in zip(pts,pts[1:]):self.rod(a,b,r,m,n)
    def text(self,x,y,z,txt,size,m,face=-1,a=0,tracking=1.10):
        # face -1 is toward the south; +1 toward north; 0 horizontal, +z.
        for j,ch in enumerate(txt):
            V,F=_letter(ch)
            if not F:continue
            pos=tracking*(j-(len(txt)-1)/2)
            if face:
                verts=[(x-(u+pos)*size*face,y,z+v*size) for u,v in V]
            else:
                verts=[(x+((u+pos)*cos(a)-v*sin(a))*size,y+((u+pos)*sin(a)+v*cos(a))*size,z) for u,v in V]
            self.poly(verts,F,m)
    def fruit(self,x,y,z,m='peach',s=1):
        self.ball(x,y,z+.072*s,(.082*s,.081*s,.072*s),m,8,5)
        self.rod((x,y,z+.134*s),(x+.022*s,y,z+.185*s),.009*s,'wood',5)
        self.ball(x+.035*s,y,z+.156*s,(.056*s,.02*s,.011*s),'leaf',6,3,.56)
    def cup(self,x,y,z,m='cream',s=1,coffee=False):
        self.post(x,y,z,.096*s,.011*s,'cream',12,.107*s)
        self.lathe(x,y,z+.012*s,[(a*s,b*s) for a,b in ((.035,0),(.041,.015),(.065,.061),(.067,.081),(.059,.081),(.055,.064))],m,12)
        self.post(x,y,z+.078*s,.057*s,.005*s,'darkwood' if coffee else 'copper',12)
        if coffee:self.hoop(x+.074*s,y,z+.055*s,.029*s,.008*s,'cream','Y',8,4,pi*.65,-pi*.65)
    def book(self,x,y,z,a,m,size=1):
        def p(dx,dy,dz):return x+size*(dx*cos(a)-dy*sin(a)),y+size*(dx*sin(a)+dy*cos(a)),z+size*dz
        self.cube(*p(0,0,.033),.263*size,.33*size,.049*size,'linen',a)
        for zz in (.005,.064):self.cube(*p(0,0,zz),.274*size,.343*size,.011*size,m,a)
        self.cube(*p(-.136,0,.034),.019*size,.341*size,.068*size,m,a)
        self.cube(*p(.012,.078,.071),.12*size,.018*size,.004*size,'gold',a)
    def blossom(self,x,y,z,h,tint='rose'):
        self.lathe(x,y,z,[(.078*h,0),(.10*h,.04*h),(.13*h,.18*h),(.055*h,.32*h),(.058*h,.39*h),(.072*h,.41*h)],IVORY,10)
        self.post(x,y,z+.388*h,.068*h,.012*h,'gold',10)
        for j in range(5):
            a=tau*j/5+.33;t=.72+.20*cos(2.42*j)
            p=(x+.14*h*cos(a),y+.14*h*sin(a),z+h*t)
            self.rod((x,y,z+.38*h),p,.008*h,'leaf',5)
            self.ball(*p,(.097*h,.082*h,.092*h),tint if j%2 else 'peach',7,4)
            self.ball(p[0]-.01*h,p[1],p[2]-.087*h,(.123*h,.043*h,.022*h),'jade',6,3,a+pi/2)

def _softbox(c,label,src,target,power,color,size,spec=.28):
    name='INTERIOR_LIGHT_'+label
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.color=color;d.shape='DISK';d.size=size
    if hasattr(d,'specular_factor'):d.specular_factor=spec
    o=bpy.data.objects.new(name,d);c.objects.link(o)
    o.location=(c['anchor_x']+src[0],c['anchor_y']+src[1],src[2])
    o.rotation_euler=(Vector(target)-Vector(src)).to_track_quat('-Z','Y').to_euler()
    o['interior_softbox']=True
    if label in ('Blue_Grotto','Ray_Passage','Crystal_Cove','Aerium'):
        o.visible_glossy=False  # Do not print the softbox shape in the acrylic.
    return o

def _lights(c):
    slug=c['asset_id']
    # Individual bounce sources sit below the ceiling or just inside a window.
    # They are never the sole representation of a fixture.
    tones=(1,.68,.41),(.45,.73,1),(.53,.89,1),(1,.85,.65)
    sets={
      'social-mooncourt':[('Mooncourt_Candle',(-2,3,4.82),(0,-1,1),1190,0,5.14),
                          ('Mooncourt_Blue',(5,-6.6,4.95),(0,0,1.1),1250,1,4.15)],
      'social-teahouse':[('Tea_Sunpaper',(10.8,-3.7,5.31),(3,0,1.3),1950,3,5.62),
                          ('Tea_Garden',(-6,1,5.67),(1,4,1.1),2370,2,6.14)],
      'social-cardroom':[('Cards_Library',(-6,-1,5.43),(-6,-4,1.1),1360,3,5.54),
                          ('Cards_Saloon',(5.3,1.6,5.46),(3,-1,1),1770,0,5.33)],
      'lucent-opera':[('Velvet_Wash',(-7,3,16.5),(0,23,4.5),20900,0,16.4),
                      ('Opera_Gallery',(11,-18,15.7),(0,-6,2),21700,3,16.5)],
      'lucent-ocean':[('Blue_Grotto',(-8.6,-6,10.89),(-1,1,2),15400,2,12.4),
                      ('Ray_Passage',(9.3,13,10.77),(2,5,2),11200,1,10.5)],
      'lucent-orrery':[('Night_Lecture',(1,-5,19.6),(0,9,4.2),16500,1,15.46)],
      'lucent-geode':[('Crystal_Cove',(-9,-13,11.64),(1,-15,1.9),12070,1,13.2)],
      'lucent-museum':[('Aerium',(-5,-12,14.04),(1,0,4.5),15000,3,13.82)],
      'lucent-palm':[('Atrium',(-6,-9,11.2),(0,-5,1.5),3650,3,11.82)]
    }
    for key,src,target,power,hue,size in sets.get(slug,[]):
        _softbox(c,key,src,target,power,tones[hue],size)

def _marquee(c):
    # Raised Chinese signboards above the porticoes, independent of the original
    # Latin fascia. Leave the lowest 4 m of the real door opening unobstructed.
    if _glyphset is None:return
    key=c['asset_id'];title=c['title']
    small=key.startswith('social-');side=1 if c['entry_dir']=='S' else -1
    b=abs(c['entry_y']-c['anchor_y'])
    z=(5.95 if key=='social-teahouse' else 6.10) if small else 9.213
    size=.54 if small else .94;w=(len(title)*1.10+1.85)*size
    # Lower flanking buildings have a shallow cornice: suspend the name from
    # two rear brackets over the glazed porch, not in the doorway.
    sy=side*(b+(.82 if small else 6.835))
    B=Kit(c,'Inlaid nameboard | '+title)
    B.cube(0,sy,z,w,.24,size*1.55,EMERALD if key!='social-mooncourt' else INDIGO)
    for t in (-1,1):
        B.cube(0,sy,z+size*.777*t,w+.075,.31,.060,'brass')
        B.cube(t*w*.5,sy,z,.066,.31,size*1.63,'gold')
        B.star(t*(w*.5-size*.48),sy+side*.135,z,size*.225,'gold',True,4)
        if not small:B.post(t*w*.38,sy,8.48,.097,.51,'brass',8)
        else:B.cube(t*w*.32,sy-side*.38,z-.15,.12,.66,.11,'brass')
    B.text(0,sy+side*.142,z,title,size,BEESWAX,side)
    o=B.done();o['lettering_zh']=title;o['source_font']='Noto Serif CJK SC • baked outlines'

def _social(c):
    key=c['asset_id'];moon=key=='social-mooncourt';tea=key=='social-teahouse'
    s=-1 if tea else 1
    h=7.32 if moon else (6.38 if tea else 6.61)
    panel=INDIGO if moon else (EMERALD if tea else I.PLUM)
    B=Kit(c,'Fitted joinery | linen window shades, brass glazing bars and wall skirting')
    for side in (-1,1):
        u=side*18.12
        B.cube(u,0,.56,.11,19.45,.83,'darkwood')
        B.cube(u-.07*side,0,1.09,.25,19.54,.135,'wood')
        B.cube(u-.09*side,0,1.16,.30,19.61,.042,'gold')
        for i in range(4):
            v=(i-1.5)*4.9
            top=h-1.47;bottom=1.22
            # Small, soft backlit clerestories catch the eye even at night.
            B.cube(u,v,h-1.97,.082,4.21,.82,SILK if not moon else TIDE)
            for j in range(-3,4):
                B.cube(u-.084*side,v+j*.685,(top+bottom)*.5,.081,.057,top-bottom,'darkwood')
                B.cube(u-.131*side,v+j*.685,h-1.97,.021,.019,.83,'gold')
            for z in (1.22,1.72,h-2.39,h-1.47):
                B.cube(u-.08*side,v,z,.084,4.32,.067,'wood')
            for j in (-1,1):
                B.cube(u-.12*side,v+j*2.07,(top+bottom)*.5,.18,.141,top-bottom,'wood')
                B.cube(u-.23*side,v+j*2.07,1.53,.22,.246,.51,'brass')
            for j in range(-2,3):
                v0=v+j*.81;t=h-1.99
                B.seam([(u-.14*side,v0+du,t+dz) for du,dz in ((-.36,0),(0,.34),(.36,0),(0,-.34),(-.36,0))],.025,'copper')
        # A second rail around the back and both flanks of the vestibule.
        for yy,x,w in ((-s*9.60,0,36.41),(s*9.60,side*10.7,15.23)):
            if side==1 and x==0:continue
            B.cube(x,yy,.53,w,.17,.72,panel)
            B.cube(x,yy,.93,w,.23,.09,'brass')
            B.cube(x,yy,h-.82,w,.22,.182,'wood')
            B.cube(x,yy,h-.97,w,.27,.044,BEESWAX)
        for j in range(3):
            xu=side*(5.62+j*5.05)
            B.cube(xu,s*9.52,2.85,4.12,.14,3.31,'darkwood')
            B.cube(xu,s*9.398,2.85,3.83,.13,3.03,panel)
            B.hoop(xu,s*9.25,2.85,1.15,.063,'brass','Y',20,4)
            for t in range(4):
                w=1.72-.37*t
                B.cube(xu,s*9.20,2.36+t*.32,w,.07,.038,'brass')
        for i in range(2):
            z=1.42+i*.086
            B.cube(3.27*side,9.51*s,z,.51,.28,.058,'gold')
    B.done()
    B=Kit(c,'ROOF_Chamber_Brass_Coffers')
    # Five fluted ceiling bays. The original trusses are visible whenever
    # the tiled roofs are on; the interior cutaway removes both in one step.
    for i in range(-3,4):
        u=5.20*i
        B.cube(u,0,h-.086,.20,19.44,.22,'darkwood')
        B.cube(u,0,h-.21,.26,19.52,.052,'brass')
        for j in range(-1,2):
            v=j*6.35
            B.cube(u,v,h-.06,4.86,5.89,.115,panel if moon else 'wood')
            if moon:
                B.star(u,v,h-.134,1.14,'gold',False,8)
                B.hoop(u,v,h-.18,1.42,.041,'brass','Z',20,4)
        for d in (-1,1):
            B.cube(u+2.48*d,0,h-.08,.086,19.24,.078,'gold')
    for j in (-3,-1,1,3):
        v=j*3.175
        B.cube(0,v,h-.259,36.68,.23,.231,'darkwood')
        B.cube(0,v,h-.39,36.71,.30,.061,'brass')
        for i in (-3,-2,-1,0,1,2,3):
            B.cube(i*5.2,v,h-.449,.34,.34,.091,BEESWAX)
    B.done()
    # Narrow the cloth runner between furnished bays so that it never
    # fights with either of the individual table rugs.
    cloth=.454 if tea else (.732 if not moon else 1.0)
    if cloth<1:
        for o in c.objects:
            if o.name.startswith('Terrazzo | entrance and interior') and len(o.data.vertices)==80:
                for i,v in enumerate(o.data.vertices):
                    if i>=56 or 24<=i<32 or 48<=i<56:v.co.x*=cloth
                o.data.update()
    B=Kit(c,'Foyer | woven medallion and brass entry guides')
    B.hoop(0,5*s,.213,2.21,.025,'cream','Z',36,4)
    B.hoop(0,5*s,.212,2.31,.02,'brass','Z',36,4)
    for i in range(16):
        a=tau*i/16
        B.cube(2.11*cos(a),5*s+2.11*sin(a),.212,.133,.133,.018,'gold',a+pi/4)
    for u in (-2.41,2.41):
        B.cube(u,5*s,.208,.032,9.92,.014,'gold')
    mat=B.done()
    if cloth<1:mat.scale.x=cloth

def _sideboard(c,u,v,direction=1,kind='tea'):
    B=Kit(c,'Service trolley | '+kind,u,v)
    for i in (-1,1):
        for j in (-1,1):
            B.post(i*.72,j*.363,.28,.033,.93,'brass',6)
            B.hoop(i*.72,j*.363,.311,.099,.028,'rubber','Y',10,4)
        B.rod((i*.72,-.36,1.21),(i*.72,.36,1.21),.041,'wood',7)
    for z in (.47,1.037):
        B.soft(0,0,z,1.49,.775,.067,.124,'wood')
        B.soft(0,0,z+.04,1.395,.69,.021,.11,'brass')
    B.cup(.12,-.14,1.089,IVORY,1.23)
    B.cup(.47,-.09,1.089,IVORY,1.12)
    B.blossom(-.49,.13,1.089,.68,'rose')
    B.book(.28,.03,.523,.10,'teal',1.47);B.book(.26,.029,.612,-.05,'coral',1.34)
    B.fruit(-.17,-.17,1.089,BLUSH)
    B.fruit(-.35,-.20,1.089,I.PAPAYA)
    B.done().rotation_euler[2]=direction*.26

def _wolf(B,u,v,z,r,direction=None):
    # Bespoke stylized silver-inlay wolf mask. The axial ridge and two cheeks
    # have different planes: not a texture, decal or borrowed character.
    P=[(0,.50),(.765,.98),(.694,.26),(.93,-.15),(.55,-.28),(.24,-.78),(0,-.93)]
    for t in (-1,1):
        def point(w,q,depth):
            if direction is None:return(u+r*w*t,v+depth*r,z+q*r)
            return (u+direction*depth*r,v+r*w*t,z+q*r)
        verts=[point(a,b,.05) for a,b in P]+[point(.30,.066,.20),point(0,-.39,.26)]
        for k,(f,m) in enumerate([((0,1,7),'gold'),((1,2,7),'cream'),((2,3,7),VERDIGRIS),((3,4,7),'brass'),
                                   ((4,5,8,7),PEARL),((5,6,8),'cream'),((0,7,8),EMERALD)]):
            B.poly(verts,[f if t==1 else tuple(reversed(f))],m)
        B.poly([point(.26,.075,.227),point(.62,.155,.149),point(.41,-.018,.223)],[(0,1,2)],BEESWAX)
        B.poly([point(.148,-.57,.205),point(0,-.509,.34),point(0,-.742,.227)],[(0,1,2)],ONYX)
        B.seam([point(a,b,.085) for a,b in P],.018*r,'brass',5)

def _detail_mooncourt(c):
    B=Kit(c,'Lunar council | silver wolf, brass pinwork and forest medallion')
    B.rod((-.54,-8.875,4.44),(-.54,-8.77,4.44),1.63,INDIGO,36)
    B.hoop(-.54,-8.735,4.44,1.62,.040,'brass','Y',36)
    _wolf(B,-.54,-8.65,4.42,1.29)
    for s in (-1,1):
        for v in (-6.13,6.13):
            u=s*7.932
            B.cube(u,v,2.33,.095,5.711,3.08,INDIGO)
            B.cube(u,v,2.33,.134,5.35,2.91,I.PLUM)
            B.rod((u-s*.078,v,2.33),(u-s*.14,v,2.33),1.22,INDIGO,24)
            B.hoop(u-s*.157,v,2.33,1.225,.055,'brass','X',24)
            _wolf(B,u-s*.19,v,2.33,.944,-s)
            for j in (-1,1):
                B.cube(u-s*.1,v+j*2.62,2.33,.112,.082,2.94,'brass')
                B.cube(u-s*.1,v,2.33+j*1.44,.11,5.32,.088,'brass')
                B.rod((u-.17*s,v+1.93*j,1.72),(u-.54*s,v+1.93*j,1.94),.045,'gold',6)
                B.post(u-.54*s,v+1.93*j,1.9,.165,.11,'gold',8,.204)
                B.ball(u-.54*s,v+1.93*j,2.216,(.146,.146,.29),BEESWAX,8,4)
        for i in range(6):
            u=s*(8.4+i*1.73)
            B.cube(u,-9.51,5.19,1.41,.18,2.49,INDIGO)
            B.hoop(u,-9.37,5.42,.50,.055,'brass','Y',16,4)
            B.rod((u,-9.39,5.42),(u,-9.294,5.42),.401,BEESWAX,18)
            B.rod((u-.21*cos(i*pi/5),-9.28,5.42),(u-.21*cos(i*pi/5),-9.24,5.42),.401,INDIGO,18)
        B.soft(s*13,1.76,1.151,1.38,.63,.037,.15,'brass')
        B.book(s*13-.28,1.76,1.18,.15*s,'jade',1.25)
        B.cup(s*13+.39,1.76,1.176,IVORY,1.22)
        B.blossom(13*s,2.36,1.15,.88)
    B.done()
    B=Kit(c,'Astrolabe | turning constellation disc',-.54,-8.27,4.44)
    B.hoop(0,0,0,1.739,.026,'gold','Y',36,4)
    for i in range(12):
        t=tau*i/12
        B.star(1.742*cos(t),0,1.742*sin(t),.134 if i%3==0 else .091,BEESWAX,True,4)
    B.done()
    B=Kit(c,'Tribunal | numbered seats, engraved brass and double-scribed velvet border',0,-.72)
    for radius in (4.86,5.04,5.46,5.58):
        B.hoop(0,0,.26,radius,.021,'gold' if radius<5.2 else 'lightwood','Z',48,4)
    for i in range(48):
        a=tau*i/48
        B.cube(5.34*cos(a),5.34*sin(a),.269,.135,.135,.022,'lightwood' if i%3 else 'gold',a+pi/4)
    for j in range(12):
        a=tau*(j+.5)/12;u,v=cos(a),sin(a)
        # Each plaque is tangent to the curved table; ink outlines are fused
        # into one furniture mesh, with every loose island still editable.
        def pt(rad,tan,z):return (rad*u-tan*v,rad*v+tan*u,z)
        B.rod(pt(4.231,0,1.296),pt(4.274,0,1.296),.174,'brass',12)
        B.rod(pt(4.275,0,1.296),pt(4.283,0,1.296),.139,INDIGO,12)
        txt=('一','二','三','四','五','六','七','八','九','十','十一','十二')[j]
        for i,ch in enumerate(txt):
            V,F=_letter(ch)
            scl=.11 if j>=10 else .16
            if F:B.poly([pt(4.284,(r+i-(len(txt)-1)*.5)*scl,1.296+q*scl) for r,q in V],F,BEESWAX)
        for i in (-1,1):
            B.ball(*pt(4.184,.302*i,1.756),.051,'gold',6,3)
            B.rod(pt(4.166,.264*i,1.00),pt(4.166,.264*i,1.58),.017,'gold',5)
        B.cube(*pt(2.955,.473,1.329),.149,.313,.046,'brass',a)
        B.cube(*pt(2.955,.473,1.361),.134,.288,.031,INDIGO,a)
        B.text(*pt(2.955,.473,1.379),txt,.107,BEESWAX,0,a+pi/2)
        B.cube(*pt(2.41,-.098,1.328),.163,.043,.039,'gold',a)
        B.post(*pt(2.26,.48,1.308),.086,.047,I.VEL,9)
        B.post(*pt(2.26,.48,1.356),.052,.016,'gold',8)
        # Constellation engraved on the inner table surface.
        B.rod(pt(1.87,0,1.319),pt(2.091,.103,1.32),.014,'gold',5)
        B.ball(*pt(2.091,.103,1.332),.044,BEESWAX,5,3)
    B.done()
    B=Kit(c,'ROOF_Mooncourt_Astrolabe_Collar',0,-.72)
    B.hoop(0,0,5.06,3.11,.064,'brass','Z',36)
    B.hoop(0,0,6.31,1.57,.115,'gold','Z',36)
    for i in range(12):
        a=tau*i/12;u,v=cos(a),sin(a)
        B.rod((3.11*u,3.11*v,5.06),(1.57*u,1.57*v,6.31),.035,'brass',6)
        B.rod((1.57*u,1.57*v,6.31),(.49*u,.49*v,7.26),.035,'brass',6)
        z=4.04 if i%2 else 4.41
        for t in (-1,1):
            B.hoop(u*3.22,v*3.22,z+.31*t,.337,.029,'copper','Z',12,4)
    B.done()
    # Carry the ring above the audience sightline. Bulbs, tassels and cuffs
    # translate together; only the top suspension wires become shorter.
    for ob in c.objects:
        if ob.name.startswith(('ROOF_Mooncourt_Orrery_Lights','ROOF_Mooncourt_Astrolabe_Collar')):
            for v in ob.data.vertices:
                z=v.co.z
                v.co.z=z+1.11 if z<5.12 else 6.23+(z-5.12)*.454
            ob.data.update()
    _sideboard(c,13.73,-3.61,1,'folios and mulled fruit')
    I._desk(c,c['anchor_x']-13.25,c['anchor_y']-3.38,5.77,1,'jade','Mooncourt | session host reception')

def _inkscape(B,u,v,z,width,height,face,tone):
    """Small original scroll, assembled from layered ridgelines and pale mist."""
    B.cube(u,v,z,width,.065,height,'linen')
    B.cube(u,v+face*.046,z,width*.90,.044,height*.86,IVORY)
    for d in (-1,1):
        B.rod((u-width*.565,v,z+d*height*.501),(u+width*.565,v,z+d*height*.501),.053,'wood',8)
        B.cube(u+width*.47*d,v+face*.047,z,.033,.048,height,'brass')
    B.rod((u-.15*width,v+.077*face,z+.203*height),(u-.15*width,v+.081*face,z+.203*height),.113*width,BLUSH,20)
    for k,m in enumerate((PEARL,VERDIGRIS,tone,EMERALD)):
        points=[]
        for i in range(21):
            t=i/20
            h=(.05+.07*cos(t*13.4+k*1.77)+.079*cos(t*6.29+k*3.1)+.026*cos(t*26.79+k)-.096*k)
            points.append((u+width*(t-.5)*.87,v+face*(.09+.008*k),z+h*height))
        vs=[(a,b,dz) for a,b,t in points for dz in (z-height*.38,t)]
        B.poly(vs,[(j,j+2,j+3,j+1) for j in range(0,40,2)],m)
        B.seam([(a,b+face*.004,d+.015) for a,b,d in points],.011,'gold',4)
    for i in range(4):
        p=u+(.11+.06*i)*width;q=z+(.13+.049*sin(i*4.7))*height
        B.seam([(p-.06,v+face*.115,q+.04),(p,v+face*.115,q),(p+.06,v+face*.115,q+.04)],.012,'ink',4)
    B.cube(u-.35*width,v+face*.14,z-.31*height,.146,.018,.146,'terra')

def _bamboo(B,x,y,z,h,s,stem=0):
    # Thin stalk drawn on the inside face of a paper folding screen.
    def at(t,w=0):return (x+s*.055,y+.21*sin(t*2.71+stem)+w,z+t*h)
    for k in range(6):
        B.rod(at(k/6),at((k+1)/6),.037,'jade',6,.028)
        B.rod(at(k/6),at(k/6+.009),.048,'brass',6)
        if k:
            d=1 if k%2==0 else -1
            p=at(k/6);q=at(k/6+.115,.48*d)
            B.rod(p,q,.023,'jade',5,.009)
            for j in range(3):
                v=Vector(p).lerp(Vector(q),.4+.21*j)
                tip=Vector((0,d*(.33-.052*j),.136-.13*j));edge=Vector((0,.015,.049))
                B.poly([tuple(v),tuple(v+tip*.45+edge),tuple(v+tip),tuple(v+tip*.54-edge)],[(0,1,2,3)],EMERALD if j%2 else 'leaf')

def _detail_teahouse(c):
    B=Kit(c,'Stone and bamboo | partition fretwork, ink scrolls and ricepaper lamps')
    for s in (-1,1):
        _inkscape(B,5.51*s,9.495,3.26,2.94,4.21,-1,'teal')
        for j,ch in enumerate(('听','竹') if s==1 else ('观','棋')):
            B.text(5.51*s-.92,9.354,4.57-.35*j,ch,.267,'ink',-1)
        for j in (-1,1):
            v=6.03*j
            for d in (-1,1):
                x=7.85*s+.156*d
                B.cube(x,v,1.89,.066,5.59,2.91,IVORY)
                for u in (-2.81,2.81):
                    B.cube(x+.046*d,v+u,1.91,.073,.079,3.06,'wood')
                    B.cube(x+.064*d,v+u*.89,1.91,.064,.033,2.91,'brass')
                for t in (.48,.68,3.13,3.34):
                    B.cube(x+.071*d,v,t,.073,5.58,.066,'wood')
                for t in (-1,1):_bamboo(B,x+.071*d,v+1.38*t,.73,2.26,d,t*j)
                B.rod((x+.101*d,v,1.94),(x+.125*d,v,1.94),.478,EMERALD,18)
                B.hoop(x+.137*d,v,1.94,.511,.041,'brass','X',24,4)
                # One heroic character inside each moon-window.
                V,F=_letter('茶' if j>0 else '弈')
                if F:B.poly([(x+.143*d,v+d*u*.613,1.94+w*.613) for u,w in V],F,BEESWAX)
        for j in range(4):
            u=s*(9.54+j*2.07)
            B.cube(u,9.55,5.02,1.79,.131,1.03,EMERALD)
            B.cube(u,9.46,4.48,1.78,.11,.072,'brass')
            B.text(u,9.47,5.03,('春','夏','秋','冬')[j] if s==1 else ('梅','兰','竹','菊')[j],.59,BEESWAX)
    B.done()
    B=Kit(c,'Tea room | Xiangqi engraved disks, river inscriptions and Go bowls')
    for s in (-1,1):
        U=s*4.18
        for a in (-1,1):
            ids='车马相仕帅仕相马车炮炮兵兵兵兵兵' if a>0 else '车马象士将士象马车炮炮卒卒卒卒卒'
            for j,ch in enumerate(ids):
                u=-.64+j*.16 if j<9 else ((j-9.5)*.96 if j<11 else (j-13)*.32)
                v=a*(.72 if j<9 else (.4 if j<11 else .24))
                B.post(U+u,-3.98+v,1.289,.0535,.009,IVORY,12)
                B.text(U+u,-3.98+v,1.299,ch,.088,BLUSH if a>0 else ONYX,0,pi if a>0 else 0)
            B.text(U+a*.355,-3.98,1.224,'楚河' if a<0 else '汉界',.111,'darkwood',0,0,1.36)
            B.cup(U-.95*a,-3.98+.92*a,1.136,IVORY,.93)
            for j in range(9):
                b=tau*j/9
                B.ball(U+.89*a+.083*cos(b),3.69+.083*sin(b),1.28,(.034,.034,.017),ONYX if a>0 else IVORY,6,3)
            B.cup(U+.92*a,3.69-.89*a,1.136,VERDIGRIS,.95)
            for v in (-3.98,3.69):
                B.cup(11.33*s+.91*a,v-.89*a,1.14,IVORY,.88)
                if a<0:continue
                B.hoop(11.33*s,v,1.151,.194,.021,'brass','Z',16,4)
                B.cube(11.33*s,v,1.143,.115,.115,.014,'gold',pi/4)
    B.done()
    B=Kit(c,'Gongfu tea | scalloped porcelain, timber drawers and leaf caddies')
    for i in range(11):
        u=-3.87+.774*i
        B.cube(u,7.288,.682,.684,.077,.824,'wood')
        B.cube(u,7.241,.683,.557,.036,.659,EMERALD)
        B.ball(u,7.189,.81,.053,'brass',7,4)
    for j in (-1,0,1):
        u=2.55*j
        B.hoop(u+.198,8.24,1.648,.136,.021,IVORY,'Y',12,5,pi*1.46,pi*.54)
        B.ball(u+.44,8.24,1.931,.064,IVORY)
        for k in range(3):B.post(u-.65+.274*k,7.99,1.536,.095,.007,'copper',10)
    for s in (-1,1):
        B.blossom(s*3.97,8.14,1.291,.955,'flower')
        B.cube(s*2.87,9.57,3.44,.57,.112,2.38,EMERALD)
        for j,ch in enumerate(('烹','茶','会','友') if s>0 else ('清','坐','听','风')):
            B.text(s*2.87,9.482,4.21-j*.511,ch,.354,BEESWAX)
    B.done()
    _sideboard(c,15.76,3.75,1,'porcelain tea service')
    _sideboard(c,-15.76,-2.21,-1,'Go stone refills')

def _reprint_card_hands(c):
    """Replace broad blockout hand fans with thin, printed decks on the felt.
    Distinguish the packed index of each real face, including both jokers.
    The backs use one enamel throughout a deck; the 54 cards are decorative.
    """
    import bmesh
    tables=[o for o in c.objects if o.name.startswith('Three Leaves | 3 chairs, 3 hands')]
    for n,table in enumerate(tables):
        # Only the 54 original overlapping card islands satisfy this annulus.
        bm=bmesh.new();bm.from_mesh(table.data)
        old=[v for v in bm.verts if v.co.z>1.154 and v.co.z<1.265 and v.co.xy.length<1.09]
        if old:
            bmesh.ops.delete(bm,geom=old,context='VERTS')
            bm.to_mesh(table.data);table.data.update()
        bm.free()
        u=table.location.x-c['anchor_x'];v=table.location.y-c['anchor_y']
        B=Kit(c,'Three Leaves | printed deck %02d'%(n+1),u,v)
        palette='teal' if n%2 else 'terra'
        deck=[(value,suit) for value in ('A','2','3','4','5','6','7','8','9','10','J','Q','K') for suit in range(4)]
        deck.extend([('小',4),('大',5)])
        Random(1721+n*19).shuffle(deck)
        def single(x,y,z,a,index,back=False):
            h=.112;w=.080
            # Thin laminated leaf, lifted just far enough for its own ink.
            B.cube(x,y,z,w,h,.00091,'cream',a)
            if back:
                B.cube(x,y,z+.000583,w-.0045,h-.0045,.00018,palette,a)
                B.star(x,y,z+.000722,.024,'gold',False,6,a)
                return
            value,suit=deck[index]
            ink=BLUSH if suit in (1,3,5) else INDIGO
            ca,sa=cos(a),sin(a)
            # Print a true rank at the exposed edge, with the near-end glyph
            # facing its seat. Card faces are unique, not 17 identical icons.
            dx=-.0257;dy=-.0394
            if value=='10':
                B.text(x+dx*ca-dy*sa,y+dy*ca+dx*sa,z+.000646,value,.019,ink,0,a,.396)
            else:B.text(x+dx*ca-dy*sa,y+dy*ca+dx*sa,z+.000646,value,.024,ink,0,a)
            if suit==0:B.star(x,y,z+.000693,.020,ink,False,4,a)
            elif suit==1:B.cube(x,y,z+.000625,.021,.021,.0002,ink,a+pi/4)
            elif suit==2:
                for q in range(3):B.post(x+.0075*cos(tau*q/3+a),y+.0075*sin(tau*q/3+a),z+.000524,.0069,.00017,ink,6)
            elif suit==3:
                heart=[(-.016,.006),(-.012,.012),(-.006,.014),(0,.010),(.006,.014),(.012,.012),(.016,.006),(.014,0),(0,-.017),(-.014,0)]
                B.poly([(x+du*ca-dv*sa,y+du*sa+dv*ca,z+.000693) for du,dv in heart],[tuple(reversed(range(10)))],ink)
            else:B.star(x,y,z+.000694,.02,ink,False,7,a)
        for j in range(3):
            t=j*tau/3+pi/2
            for k in range(17):
                g=t+(k-8)*.057
                single(.897*cos(g),.897*sin(g),1.15249+k*.001337,g+pi/2,j*17+k,j==1)
            single((j-1)*.093,0,1.15249,0,51+j)
        obj=B.done();obj['printed_cards']=54;obj['cards_in_three_hands']=51;obj['reveal_cards']=3

def _detail_cardroom(c):
    B=Kit(c,'Three Leaves | inlaid reading wall and fluted library lighting')
    for s in (-1,1):
        for q in (7.17,13.44):
            u=s*q
            B.cube(u,-9.47,4.87,5.73,.151,1.27,'darkwood')
            B.cube(u,-9.35,4.87,5.36,.121,.92,EMERALD)
            B.cube(u,-9.23,5.46,5.89,.23,.077,'brass')
            B.cube(u,-8.12,4.02,5.43,.125,.065,BEESWAX)
            for d in (-1,1):
                B.cube(u+2.65*d,-8.13,2.096,.086,.113,3.64,'brass')
                B.cube(u+1.93*d,-8.58,4.07,.062,1.21,.063,'brass')
            B.text(u,-9.28,4.854,'慢读时光' if q==7.17 else '桌游借阅',.626,BEESWAX,1)
        for t in (-1,1):
            u=16.83*s
            B.cube(u,-7.77,1.63,.29,.29,2.76,'wood')
            B.lathe(u,-7.77,.17,[(.66,0),(.58,.094),(.41,.166),(.224,.81)],'brass',12)
            B.lathe(u,-7.77,2.52,[(.678,0),(.44,.81)],SILK,16)
            B.hoop(u,-7.77,2.56,.672,.019,'copper','Z',16,4)
            break
    for k in range(3):
        u=(k-1)*2.31
        B.hoop(u,-9.096,3.096,.914,.047,'gold','Y',24)
        for j in range(8):
            a=tau*j/8
            B.ball(u+.956*cos(a),-9.063,3.096+.956*sin(a),.042,BEESWAX,5,3)
        B.cube(u,-9.164,1.65,1.98,.085,.059,'brass')
        B.cube(u,-9.164,4.55,1.98,.085,.059,'brass')
        B.rod((u,-9.41,5.199),(u,-8.975,5.199),.068,'gold',7)
        B.rod((u-.61,-8.93,5.126),(u+.61,-8.93,5.126),.107,'gold',8)
        B.cube(u,-8.946,5.022,1.15,.123,.057,BEESWAX)
    B.cube(0,-9.45,5.835,6.88,.12,.709,'teal')
    B.text(0,-9.355,5.846,'三叶桌游馆',.482,'cream',1)
    B.done()
    B=Kit(c,'Reading salon | leather-bound books and brass tea trays')
    B.soft(-11.72,3.29,.448,3.01,1.201,.31,.45,'wood')
    B.soft(-11.72,3.29,.65,3.38,1.61,.114,.67,'brass')
    B.soft(-11.72,3.29,.72,3.28,1.508,.042,.45,EMERALD)
    B.book(-11.84,3.26,.742,.35,I.VEL,1.64)
    B.book(-11.80,3.29,.858,.18,'lightwood',1.49)
    B.cup(-12.68,3.40,.743,IVORY,1.46,True)
    B.cup(-10.95,3.25,.743,IVORY,1.48,True)
    B.blossom(-11.43,2.768,.743,.836,'flower')
    B.blossom(11.196,5.28,1.668,.859,'flower')
    for i in range(3):B.book(10.46,5.81,1.674+.087*i,.14*i,'jade' if i==1 else 'coral',1.25)
    B.cube(11.25,6.28,.95,4.61,.122,.65,'deep_jade')
    B.text(11.25,6.352,.951,'迎宾与借阅',.334,BEESWAX,1)
    B.done()
    # Decorative side-table pads identify the three playing positions. Their
    # real dimensions (0.22 x 0.10m) leave the original three hands intact.
    for s in (-1,1):
        B=Kit(c,'Three Leaves | brass table numbers and corner-printed hands')
        for i,(a,b) in enumerate(((4.42,3.58),(5.33,-3.68),(11.26,-3.86))):
            u=s*a;v=b
            B.hoop(u,v,1.158,.586,.009,'gold','Z',28,4)
            B.hoop(u,v,1.157,.613,.006,'cream','Z',28,4)
            B.hoop(u,v,.225,2.17,.021,'wood','Z',32,4)
            for j in range(3):
                t=tau*j/3+pi*.5
                B.cube(u+1.18*cos(t),v+1.18*sin(t),.948,.46,.088,.146,'gold',t-pi/2)
                B.cube(u+1.236*cos(t),v+1.236*sin(t),.945,.405,.03,.108,ONYX,t-pi/2)
            for k in range(12):
                g=(k+.5)*tau/12
                B.cube(u+1.158*cos(g),v+1.158*sin(g),1.157,.056,.056,.011,'gold',g+pi/4)
        B.done()
        for j in range(2):
            u=s*(16.47-j*.52);v=-4.73
            B=Kit(c,'Club | low library side plinth',u,v)
            B.lathe(0,0,.17,[(.224,0),(.204,.05),(.118,.16),(.083,.51),(.19,.68)],'brass',9)
            B.post(0,0,.85,.236,.046,'wood',10)
            B.book(0,0,.876,.18*s,'navy' if j else I.VEL)
            B.done()
    _sideboard(c,6.55,-.061,-1,'card-deck returns')
    _reprint_card_hands(c)

def _booth(c,u,v,s,tint,word,no,rope=True):
    B=Kit(c,'Gallery desk | '+word+' '+str(no),u,v)
    # Public-side front faces s. The rear is deliberately open to staff.
    B.soft(0,0,.199,3.55,2.12,.061,.27,'darkwood')
    B.soft(0,.652*s,.62,3.27,.62,.812,.08,tint)
    B.soft(0,.652*s,1.082,3.47,.816,.122,.107,'wood')
    for j in (-1,1):
        B.cube(1.52*j,-.22*s,.66,.22,1.36,.87,tint)
        for k in (-1,1):
            B.lathe(1.54*j,.849*k,.219,[(.155,0),(.154,.106),(.096,.187),(.066,2.39),(.13,2.51)],'brass',9)
        B.cube(j*.81,.988*s,.666,1.36,.064,.58,'cream')
        B.cube(j*.81,1.026*s,.666,1.212,.063,.47,tint)
        B.star(j*.81,s*1.06,.67,.189,'gold',True,6)
        B.cube(j*1.41,s*.52,1.82,.122,.16,1.44,'brass')
        B.cube(j*1.478,-.051*s,1.81,.081,1.206,1.278,I.GL)
        B.cube(j*.98,.56*s,1.8,.79,.057,1.30,I.GL)
        B.cube(j*.61,.58*s,1.81,.041,.061,1.33,'gold')
        B.post(j*1.49,s*.998,2.84,.13,.42,'gold',7)
        B.ball(j*1.49,s*.998,3.29,.12,BEESWAX,7,4)
        B.ball(j*1.54,s*.912,2.338,(.109,.108,.155),I.STAR,7,4)
    B.soft(0,0,2.711,3.91,2.334,.24,.265,'brass')
    B.soft(0,0,2.9,3.762,2.245,.164,.227,tint)
    B.cube(0,1.038*s,3.165,2.45,.252,.618,'brass')
    B.cube(0,1.172*s,3.165,2.308,.055,.515,INDIGO)
    B.text(0,1.208*s,3.165,word,.330,BEESWAX,s)
    B.cube(0,1.095*s,2.587,3.51,.052,.06,BEESWAX)
    for j in (-1,1):
        B.star(j*.931,1.209*s,3.165,.089,'gold',True,4)
        B.cube(1.416*j,.612*s,1.805,.022,.019,1.3,SILK)
        B.cube(j*.81,1.061*s,.399,1.32,.016,.021,BEESWAX)
    B.post(0,0,2.98,.78,.218,'brass',16,.48)
    B.ball(0,0,3.183,(.49,.49,.22),tint,10,5)
    B.ball(0,0,3.438,.13,BEESWAX,8,4)
    # Eyeline terminal, under-counter stool, an open visitor leaflet and bell.
    B.post(0,-.419*s,.223,.235,.09,'ink',10,.15)
    B.post(0,-.419*s,.311,.06,.469,'brass',8)
    B.post(0,-.419*s,.785,.306,.093,I.VEL,14)
    B.cube(-.713,.495*s,1.302,.084,.087,.32,'ink')
    B.cube(-.713,.474*s,1.504,.571,.101,.385,'ink')
    B.cube(-.713,.415*s,1.505,.53,.033,.345,AZURE)
    B.book(.427,.722*s,1.15,.087,tint,1.0)
    B.cube(0,.725*s,1.151,.188,.283,.021,'cream')
    B.cube(0,.794*s,1.164,.102,.019,.011,'coral')
    B.lathe(-.29,.828*s,1.146,[(.095,0),(.127,.016),(.103,.085),(.057,.121)],'brass',9)
    B.ball(-.29,.828*s,1.301,.033,'gold',6,4)
    if rope:
        for j in (-1,1):
            for k in (0,1):
                B.lathe(j*1.18,s*(1.382+k*1.55),.177,[(.163,0),(.13,.046),(.042,.108),(.039,.818),(.077,.862)],'brass',8)
                B.ball(j*1.18,s*(1.382+k*1.55),1.102,.081,'gold',7,4)
            B.seam([(j*1.18,s*(1.382+1.55*t/8),1.03-.149*sin(pi*t/8)) for t in range(9)],.027,I.VEL,6)
    obj=B.done();obj['counter_height_m']=.973;obj['service_side']='N' if s>0 else 'S'

def _public(c):
    key=c['asset_id'];x,y=c['anchor_x'],c['anchor_y']
    spots={
        'lucent-opera':(11.5,-26.93,-1,I.PLUM,'剧场检票'),
        'lucent-orrery':(6,-28.64,-1,INDIGO,'星轨入场'),
        'lucent-ocean':(10.06,-27.64,-1,EMERALD,'海洋导览'),
        'lucent-geode':(10.57,-27,-1,BLUSH,'矿车乘降'),
        'lucent-museum':(8.41,-27.91,-1,'navy','观展登记'),
        'lucent-arcade':(5.56,17.06,1,'terra','游艺咨询')
    }
    if key in spots:
        U,V,s,m,word=spots[key]
        for i in (-1,1):_booth(c,U*i,V,s,m,word,1 if i<0 else 2)
    # Interior timber sills and glazed clerestories below the roof seam.
    dims={
        'lucent-opera':(82,70,18),'lucent-ocean':(80,68,14.8),'lucent-geode':(86,68,13.5),
        'lucent-museum':(80,68,15.8),'lucent-palm':(82,66,12),'lucent-arcade':(84,48,11.8),
        'lucent-bakery':(34,48,9.5),'lucent-curio':(34,48,9.5),'lucent-service':(80,48,9.23)}
    if key in dims:
        w,d,h=dims[key];n=max(4,round((d-1)/6.7));pitch=(d-.4)/n
        B=Kit(c,'Arcade | bronze fanlights and architectural interior trim')
        for side in (-1,1):
            u=side*(w/2-.29)
            B.cube(u,0,1.182,.55,d-.68,.105,'wood')
            B.cube(u,0,h-1.58,.532,d-.6,.137,'brass')
            B.cube(u-side*.224,0,h-1.645,.067,d-.8,.054,BEESWAX)
            for j in range(n):
                v=-d/2+.2+pitch*(j+.5)
                B.cube(u,v,h-2.49,.214,pitch-.57,.089,'copper')
                for k in (-2,-1,1,2):
                    B.cube(u-side*.027,v+pitch*k/6,(h-1.1)/2,.13,.061,h-3.38,'wood')
                for k in (-1,1):
                    B.rod((u-side*.093,v+k*pitch*.423,h-2.42),(u-side*.093,v,h-1.629),.053,'gold',6)
        B.done()
    if key in ('lucent-bakery','lucent-curio','lucent-service','lucent-arcade'):
        w,d,h=dims[key];B=Kit(c,'ROOF_Library_Transom_and_Pendants')
        for i in range(-2,3):
            u=i*w/5
            B.cube(u,0,h-.194,.41,d-.36,.36,'wood')
            B.cube(u,0,h-.412,.28,d-.36,.107,'brass')
            for j in (-1,1):
                v=j*10
                B.rod((u,v,h-.425),(u,v,h-1.68),.036,'brass',6)
                B.post(u,v,h-1.91,.52,.32,'copper',9,.21)
                B.ball(u,v,h-1.94,(.363,.363,.16),BEESWAX,8,4)
        B.done()

def _auditorium(c,cinema=False):
    count,rows,dy,dh,Y=(13,14,1.48,.17,4.) if cinema else (18,17,1.37,.156,7.1)
    dark=TIDE if cinema else I.PLUM;ink='teal' if cinema else I.VEL
    B=Kit(c,'Processional | carpet runner, end caps and brass aisle inserts')
    end=Y-(rows-1)*dy
    centre=(end+Y)/2
    B.cube(0,centre,.208,2.508,rows*dy,.038,dark)
    for t in (-1,1):
        B.cube(1.16*t,centre,.231,.047,rows*dy,.015,'brass')
        B.cube(1.078*t,centre,.229,.018,rows*dy,.014,'cream')
    for j in range(rows):
        v=Y-j*dy
        for t in (-1,1):
            B.cube(1.132*t,v,.246,.142,.142,.017,BEESWAX,pi/4)
            B.cube(t*(2.19+.93*count),v,.206,.096,dy-.16,.04,'brass')
    B.done()
    for j in range(rows):
        B=Kit(c,'Seat piping | upholstery row %02d'%(j+1),0,Y-j*dy)
        z=.203+(j+1)*dh
        for s in (-1,1):
            for k in range(count):
                u=s*(2.25+k*.93)
                # 3D shoulder cap, inset stitched panel and plaque. Side edges
                # are bevelled in the cut profile rather than post-process blur.
                shape=[(-.355,.674),(.355,.674),(.355,1.29),(.28,1.37),(-.28,1.37),(-.355,1.29)]
                B.poly([(u+x,-.428,z+t) for x,t in shape],[tuple(range(6))],dark)
                B.poly([(u+x,-.433,z+t) for x,t in ((-.29,.761),(.29,.761),(.29,1.24),(.24,1.29),(-.24,1.29),(-.29,1.24))],
                       [tuple(range(6))],ink)
                B.cube(u,-.439,z+1.123,.211,.021,.094,'brass')
                B.poly([(u+x,-.451,z+1.123+t) for x,t in ((-.061,-.021),(.061,-.021),(.061,.021),(-.061,.021))],
                       [(0,1,2,3)],dark)
                B.cube(u,-.273,z+1.523,.669,.228,.083,dark)
            u=t0=s*1.83
            B.cube(t0,.09,z+.46,.115,.741,.87,'darkwood')
            B.cube(t0,.091,z+.918,.138,.818,.068,'brass')
            B.cube(t0,-.325,z+.49,.102,.013,.25,BEESWAX)
            # A letter is repeated at both ends of each row rather than
            # printing near-invisible seat-level text hundreds of times.
            B.text(s*2.25,-.463,z+1.115,chr(65+j),.082,BEESWAX)
        B.done()

def _crane(c,u,v,z,scale,side):
    B=Kit(c,'Nocturne | folded mechanical swift',u,v,z)
    def pt(x,y,z):return(x*scale*side,y*scale,z*scale)
    core=[pt(*p) for p in ((-.94,0,0),(-.29,.19,.19),(.38,0,.052),(-.28,-.19,-.24),(-.21,.1,-.08))]
    B.poly(core,[(0,1,3),(1,2,3),(2,4,3),(3,4,0)],IVORY)
    for s in (-1,1):
        pts=[pt(*p) for p in ((-.59,0,-.04),(.17,.01,.04),(-.57,.12*s,.31),(-1.233,.55*s,.68*s),(-.74,.47*s,.714*s))]
        B.poly(pts,[(0,1,2),(2,1,4)],'gold' if s<0 else IVORY)
        B.poly(pts,[(0,2,3),(2,4,3)],VERDIGRIS if s>0 else 'brass')
        B.seam([pts[1],pts[4],pts[3]],.026*scale,BEESWAX,4)
    B.rod(pt(.25,0,.033),pt(.58,0,.31),.069*scale,'gold',6,.038*scale)
    B.rod(pt(.58,0,.31),pt(.864,0,.20),.099*scale,IVORY,5,.008)
    B.ball(*pt(.611,-.069,.311),.031*scale,INDIGO,5,3)
    o=B.done();o['lucent_bob']=[.63,.264,.655,1.42*side,2.]

def _detail_opera(c):
    _auditorium(c)
    B=Kit(c,'Opera | twin organ wings, fluted gilded pipes and fine casework')
    for s in (-1,1):
        u=s*12.86
        B.cube(u,23.04,2.48,6.2,2.07,1.38,'wood')
        B.cube(u,23.04,3.18,6.48,2.23,.18,'brass')
        B.cube(u,23.89,7.047,6.2,.22,8.24,'darkwood')
        for i in range(15):
            X=s*(10.31+i*.368)
            h=4.56+2.35*i/14+1.28*(.5+.5*cos(i*2*pi/7))
            B.lathe(X,22.86,3.22,[(.13,.0),(.161,.36),(.14,.53),(.152,h-.41),(.175,h-.22),(.18,h)],'brass',9)
            B.post(X,22.86,3.53,.162,.084,'cream',9)
            B.post(X,22.86,3.18+h,.18,.14,'gold',9)
            B.cube(X,22.695,4.02,.142,.063,.214,'ink')
            B.cube(X,22.661,4.21,.152,.058,.064,BEESWAX)
        for d in (-1,1):
            B.post(u+d*3.02,22.00,1.82,.23,9.82,'wood',10,.19)
            B.post(u+d*3.02,22.00,11.64,.288,.32,'gold',10,.17)
            B.ball(u+d*3.02,22.00,12.08,.194,BEESWAX)
            B.rod((u+d*3.05,22,11.73),(u,22,12.27),.141,'brass',8)
        for i in range(7):
            X=u+(.812*(i-3));B.cube(X,21.97,2.52,.695,.087,.89,EMERALD)
            B.star(X,21.889,2.52,.23,'gold',True,4)
        # Layered picture-frame edge runs up to the head curtain.
        X=16.41*s
        for k in range(3):
            B.post(X+.202*s*k,13.62-.13*k,1.82,.116,11.518,'gold' if k!=1 else I.VEL,8)
        for z in (2.34,6.82,10.64):
            B.cube(s*20.62,13.11,z,7.92,.133,.103,'gold')
            B.cube(s*20.62,13.12,z+.17,7.92,.134,.052,'brass')
        for i in range(6):
            v=-18.03+i*6.61
            if i==5:continue
            B.cube(s*25.844,v,5.28,.122,5.75,.154,'gold')
            B.cube(s*25.844,v,6.392,.127,5.75,.081,'brass')
            for j in range(5):
                V=v+(j-2)*1.10
                B.rod((s*25.84,V,5.811),(s*25.73,V,5.811),.241,'brass',8)
                B.rod((s*25.73,V,5.811),(s*25.677,V,5.811),.168,I.VEL,8)
            for j in (-1,1):
                B.ball(s*26.22,v+2.59*j,7.01,(.19,.19,.37),BEESWAX,8,4)
    for i in range(11):
        X=(i-5)*2.931
        B.seam([(X-1.46+2.92*k/8,12.469,13.676-.69*sin(k*pi/8)) for k in range(9)],.071,'gold',5)
        B.lathe(X,12.412,12.271,[(.058,0),(.146,.063),(.11,.49),(.054,.567)],'brass',8)
        B.ball(X,12.413,12.82,.123,'light',7,4)
    B.done()
    B=Kit(c,'Orchestra | score stands, bound sheet music, risers, stools')
    for s in (-1,1):
        for j in range(7):
            u=s*(3.17+j*1.89);v=9.82+.243*sin(j*pi*.5)
            B.post(u,v+.37,.178,.389,.084,'wood',10)
            B.post(u,v+.37,.263,.071,.462,'brass',7)
            B.post(u,v+.37,.711,.304,.135,I.VEL,12)
            B.post(u,v-.391,.17,.262,.066,'ink',9,.181)
            B.post(u,v-.391,.24,.038,.981,'brass',6)
            B.cube(u,v-.389,1.26,.706,.093,.42,'darkwood')
            for k in (-1,1):
                B.cube(u+.166*k,v-.457,1.288,.315,.035,.362,'cream')
                for z in (1.19,1.24,1.29,1.34,1.39):B.cube(u+.166*k,v-.48,z,.257,.011,.007,'ink')
        for i in range(10):
            u=s*(2.11+i*1.76)
            B.post(u,8.76,.176,.063,.675,'gold',7)
            B.ball(u,8.76,.90,.083,BEESWAX,6,4)
        B.rod((s*2.11,8.76,.86),(s*17.95,8.76,.86),.053,'gold',7)
        B.cube(s*10,8.76,.496,15.82,.15,.596,I.PLUM)
        for i in range(8):
            u=s*(2.9+i*2.01)
            B.star(u,8.66,.531,.174,'brass',True,5)
    B.done()
    B=Kit(c,'Opera | zodiac escapement',0,28.49,8.4)
    for r in (4.96,5.21):B.hoop(0,0,0,r,.042,'gold','Y',48,4)
    for i in range(24):
        a=tau*i/24
        B.star(5.04*cos(a),-.089,5.04*sin(a),.249 if i%3==0 else .132,'light',True,4)
    B.done()['lucent_turn']=[1,1]
    _crane(c,-5.72,20.32,7.41,1.55,1)
    _crane(c,4.49,19.84,5.53,1.71,-1)
    B=Kit(c,'ROOF_Opera_Burnished_Coffers')
    for r in (6.13,8.92,9.04,12.51,13.06):
        B.hoop(0,-2,17.78,r,.121,'brass','Z',48,5)
    for i in range(24):
        a=tau*i/24
        B.rod((6.13*cos(a),-2+6.13*sin(a),17.78),(13.01*cos(a),-2+13.01*sin(a),17.78),.071,'gold',5)
        B.ball(11*cos(a),-2+11*sin(a),17.54,(.20,.20,.31),BEESWAX,7,4)
    for j in (-1,1):
        for i in range(5):
            u=j*(15.07+5.72*i)
            if abs(u)>40:continue
            B.cube(u,0,17.62,.414,68.63,.576,'darkwood')
            B.cube(u,0,17.332,.445,68.63,.061,'brass')
            for k in range(8):B.cube(u,-28+8*k,17.28,.51,.54,.046,BEESWAX)
    for v in (-29,-20,14,25):
        B.cube(0,v,17.56,80.47,.43,.58,'wood')
        B.cube(0,v,17.228,80.47,.51,.136,'brass')
    B.done()

def _detail_orrery(c):
    _auditorium(c,True)
    # Pull the entire central planet assembly slightly forward so its outer
    # rim cannot meet the curved projection wall. The two closest fixed
    # planets also move sideways to clear the polar orbit in all 480 poses.
    centre=19.63
    screen=next((o for o in c.objects if o.name.startswith('Panoramic screen |')),None)
    if screen:
        verts=screen.data.vertices;sat=12*5+2;first=len(verts)-6*sat
        planet=first-(24*14+2)-2*33*5
        if (verts[planet].co-Vector((0,22,6.2))).length>.002:
            raise RuntimeError('Unexpected planet assembly source layout')
        for i in range(planet,first):verts[i].co.y+=centre-22.
        for i in range(6):
            p=first+i*sat;u=verts[p].co.x
            if abs(u)>7.68:continue
            dx=(7.68 if u>0 else -7.68)-u
            for j in range(sat):verts[p+j].co.x+=dx
        screen.data.update()
    B=Kit(c,'Planetarium | cast bronze meridians and rotating star charts')
    # Point and line geometry represents projected constellation diagrams.
    for j in range(7):
        a=.492+j*.321
        pts=[]
        for i in range(7):
            t=a+i*.0352
            z=12.38+1.65*sin(i*2.61+j*1.45)+.54*cos(j+1.21*i)
            pts.append((27.46*cos(t),27.46*sin(t),z))
        B.seam(pts,.021,VERDIGRIS,4)
        for p in pts:B.ball(*p,.090,BEESWAX,6,3)
    for j in range(16):
        t=tau*j/16
        for v in (-1,1):
            x=35.1*cos(t+.017*v);y=35.1*sin(t+.017*v)
            if y<0 and abs(x)<8:continue
            B.post(x,y,.174,.106,14.74,'copper',7)
        if 27.46*sin(t)>0:
            x=27.229*cos(t);y=27.229*sin(t)
            B.post(x,y,.176,.133,2.201,'brass',8)
    B.done()
    # No moving screen texture; these two tangible armatures orbit the planet.
    B=Kit(c,'Armillary | polar ephemeris',0,centre,10.5)
    B.hoop(0,0,0,4.638,.051,'gold','Y',44,4)
    B.hoop(0,0,0,4.804,.038,AZURE,'Y',44,4)
    for j in range(12):
        a=tau*j/12
        B.rod((4.64*cos(a),0,4.64*sin(a)),(4.98*cos(a),0,4.98*sin(a)),.048,'gold',5)
    B.ball(4.82,0,0,.45,'light',10,6)
    B.ball(-4.82,0,0,.29,'glass',10,6)
    B.done()['lucent_turn']=[1,1]
    B=Kit(c,'Armillary | equatorial moons',0,centre,10.5)
    for j in range(3):
        a=tau*j/3
        B.ball(5.728*cos(a),5.728*sin(a),.12,(.315,.315,.315),['gold','mint',I.PAPAYA][j],10,6)
    B.hoop(0,0,.12,5.728,.048,'brass','Z',48,4)
    B.done()['lucent_turn']=[2,-1]
    B=Kit(c,'ROOF_Planetarium_Firmament')
    R=Random(742)
    for i in range(312):
        a=tau*R.random();v=R.uniform(.124,1.37);r=36.47*cos(v);h=14.5+22.79*sin(v)
        B.ball(r*cos(a),r*sin(a),h,.057+.11*R.random(),AZURE if i%4 else BEESWAX,5,3)
    for i in range(4):
        a=.373+.235*i
        B.hoop(0,0,14.51+22.6*sin(a),36.47*cos(a),.057,'brass','Z',80,4)
    B.done()
    # Twin historic optical instruments clear of the central aisle.
    for j in (-1,1):
        B=Kit(c,'Optical projector | mirrored studio lamp',j*19.51,-14.7)
        B.post(0,0,.176,1.34,.24,'wood',16,1.16)
        B.post(0,0,.416,.33,1.81,'brass',12,.241)
        for k in (-1,1):
            B.rod((0,k*.61,.389),(0,0,1.48),.095,'ink',7)
            B.rod((k*.36,0,2.27),(k*.79,0,3.19),.086,'copper',7)
        B.ball(0,0,3.11,.924,INDIGO,14,9)
        B.hoop(0,0,3.11,.976,.062,'brass','Y',28,5)
        for i in range(10):
            a=tau*i/10
            B.rod((.64*cos(a),.55,3.11+.64*sin(a)),(.76*cos(a),.93,3.11+.76*sin(a)),.145,'brass',9,.193)
            B.rod((.76*cos(a),.93,3.11+.76*sin(a)),(.78*cos(a),.99,3.11+.78*sin(a)),.152,AZURE,9)
        B.done()

def _raft_fish(c):
    """Rearticulate the existing shoals without a second set of static fish.

    The authored stylized fish is a nine-sided body, two eyes and a tail.
    Allocate clear swimming volumes above the coral, keeping the central
    window free for a ray. No trigonometric drivers are needed at playback.
    """
    import bmesh
    R=Random(5021)
    reefs=[o for o in c.objects if o.name.startswith('Living reef | schools')]
    for old in reefs:
        m=old.data;N=(2+9*4)+3+2*(2+5*2)
        start=len(m.vertices)-N*78
        assert start>0
        s=-1 if m.vertices[start].co.x<0 else 1
        pieces=[[] for i in range(78)]
        for p in m.polygons:
            if p.vertices[0]<start:continue
            j=(p.vertices[0]-start)//N
            F=tuple(t-start-j*N for t in p.vertices)
            if not all(0<=i<N for i in F):raise RuntimeError('Unexpected shoal layout')
            pieces[j].append((F,m.materials[p.material_index]))
        # Constrain the complete mesh, not just its centroid, to the exhibition
        # tank. A repeatable blue-noise packing keeps the silhouettes readable.
        occupied=[]
        for school in range(6):
            B=Kit(c,'Shoal | reef drifters %s%02d'%('E' if s>0 else 'W',school+1),s*17.8,0,8)
            for j in range(school*13,school*13+13):
                verts=[m.vertices[i+start+j*N].co for i in range(N)]
                oldcentre=(verts[0]+verts[37])*.5
                size=R.uniform(.54,.77)
                r=size*max((v-oldcentre).length for v in verts)
                assert .13<r<2.35
                # Maximum cavity extent from the contour of the old fins.
                for attempt in range(1500):
                    if attempt and attempt%177==0:r*=.925;size*=.925
                    spot=Vector((R.uniform(10.13+r,26.03-r)*s,R.uniform(-20.43+r,20.43-r),R.uniform(6.19+r*.38,10.61-r*.47)))
                    if all((spot-pos).length>r+R0+.38 for pos,R0 in occupied):break
                if attempt==1499:raise RuntimeError('Out of shoal clearance')
                occupied.append((spot,r))
                origin=Vector((17.8*s,0,8))
                V=[tuple(spot-origin+(p-oldcentre)*size) for p in verts]
                # Use one indexed island per original fish, retaining its eye inks.
                base=len(B.v);B.v.extend(V)
                for f,ma in pieces[j]:
                    if ma==I.LUME:ma=AZURE
                    idx=B.ms.setdefault(ma,len(B.ms))
                    B.f.append(tuple(base+k for k in f));B.idx.append(idx)
            o=B.done();o['lucent_bob']=[.043,.092,.061,.65*school+.53*s,2.]
            o['fish']=13
        bm=bmesh.new();bm.from_mesh(m);bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=list(bm.verts)[start:],context='VERTS')
        bm.to_mesh(m);bm.free();m.update()
        old.name='Living reef | planted coral and basalt'

def _shoal(c,s,j):
    rx=1.07;ry=5.53
    u=s*7.87;v=j*8.63;z=6.57+(.35 if j*s>0 else .0)
    B=Kit(c,'Shoal | close butterflyfish %s%d'%('E' if s==1 else 'W',1 if j<0 else 2),u+rx,v,z)
    # A darting formation with a different size and crest in every row.
    cells=((.93,0,.18,.415),(.313,-.45,.46,.354),(.223,.46,-.24,.350),
           (-.25,-.53,-.17,.264),(-.573,.054,.26,.347),(-1.046,.57,-.005,.247),(-1.13,-.45,.19,.242))
    for i,(x,y,z0,r) in enumerate(cells):
        def p(u,v,w):return (x+u*r,y+v*r,z0+w*r)
        tint=(I.PAPAYA,AZURE,'coral',VERDIGRIS)[(i+2+(1 if s*j<0 else 0))%4]
        # Head, light bands and tail are connected rings, not floating decals.
        rings=[(-.82,.11,.095),(-.65,.173,.23),(-.50,.24,.34),(-.37,.29,.46),
               (-.01,.35,.57),(.11,.33,.547),(.52,.26,.432),(.62,.211,.347),(.83,.055,.072)]
        for k,((a,b,h),(aa,bb,hh)) in enumerate(zip(rings,rings[1:])):
            V=[p(t,w*cos(tau*g/10),e*sin(tau*g/10)) for t,w,e in ((a,b,h),(aa,bb,hh)) for g in range(10)]
            B.poly(V,[(q,(q+1)%10,(q+1)%10+10,q+10) for q in range(10)],IVORY if k in (2,4,6) else tint)
        B.poly([p(.16,0,.49),p(-.31,0,.83),p(-.62,0,.21),p(-.37,0,.39)],[(0,1,2,3)],tint)
        B.poly([p(-.73,0,0),p(-1.25,0,.493),p(-1.14,0,.0),p(-1.26,0,-.51)],[(0,1,2,3)],tint)
        for t in (-1,1):
            B.ball(*p(.515,.27*t,.101),.097*r,INDIGO,7,4)
            B.ball(*p(.536,.349*t,.136),.028*r,IVORY,5,3)
            B.poly([p(.12,.27*t,.047),p(-.32,.63*t,-.34),p(-.29,.35*t,-.083)],[(0,1,2)],SAFFRON)
    o=B.done();o.rotation_euler.z=j*pi/2;o['lucent_swim']=[rx,ry,.225,float(j)];o['fish']=len(cells)

def _ray(c):
    # A single kite-like manta, travelling above visitors. The smooth bent
    # wings have different upper and lower surfaces, not a flat billboard.
    B=Kit(c,'Shoal | blue manta, seven gill ridges and trailing tail',2.12,-3.8,9.23)
    ink=mat('Ray_Slate','#16415D',.08,.352,.098)
    mist=mat('Ray_Glacier','#A1DBCF',.068,.41,.21)
    def span(t,r):
        fore=1.19-.611*r-.923*r*r
        aft=-1.13+.86*r-.207*r*r
        x=fore*(1-t)+aft*t
        return x,2.88*r,.491*r**2-.232*sin(pi*r)-.023*t
    def face(t,r,s,level):
        x,y,z=span(t,r)
        h=(.067+.25*(1-r)**3)*sin(pi*t)**.64*(1-r*.84)
        return (x,y*s,z+h*level)
    for s in (-1,1):
        for level in (-1,1):
            v=[];f=[]
            for j in range(11):
                r=j/10
                for k in range(11):
                    t=k/10
                    v.append(face(t,r,s,level))
                    if j*k:
                        i=j*11+k
                        ids=(i-12,i-11,i,i-1)
                        f.append(ids if s*level<0 else ids[::-1])
            B.poly(v,f,ink if level>0 else mist)
        for q in (0.0,.086):
            B.seam([face(q,t/14,s,-1) for t in range(15)],.023 if not q else .014,VERDIGRIS)
        B.rod((.826,.47*s,-.018),(1.416,.583*s,.057),.145,ink,10,.075)
        B.rod((1.416,.583*s,.057),(1.48,.513*s,.137),.075,ink,10,.044)
        B.ball(.881,.426*s,.079,.083,INDIGO,11,6)
        B.ball(.929,.467*s,.123,.023,IVORY,7,4)
        for j in range(6):
            u=.245+.061*j
            B.seam([face(u+.017*k,.046+.054*k,s,-1) for k in range(4)],.017,ink,5)
        for j in range(10):
            q=.45+.21*sin(j*2.216);r=.398+.19*cos(j*3.5)
            B.ball(*face(q,r,s,1),(.054,.029,.029),PEARL,7,3)
    tail=[(-.98-2.35*(t/11),.13*sin(5*t/11),.06+.123*sin(7*t/11)) for t in range(12)]
    for j in range(11):B.rod(tail[j],tail[j+1],.081-.0065*j,ink,8,.081-.0065*(j+1))
    o=B.done();o.rotation_euler.z=pi/2;o['lucent_swim']=[2.12,9.23,.327,1.]
    o['fish']=1
    for p in o.data.polygons:
        if p.index<400:p.use_smooth=True

def _detail_ocean(c):
    _raft_fish(c);_ray(c)
    for s in (-1,1):
        for j in (-1,1):_shoal(c,s,j)
    # A continuous, thin, polished enamel floor overlays the tessellated slab.
    B=Kit(c,'Tidewalk | nacre compass, wave guide and luminous coping')
    B.soft(0,0,.3028,9.64,41.997,.009,.32,TIDE)
    for s in (-1,1):
        B.cube(s*4.21,0,.312,.055,41.93,.014,AZURE)
        B.cube(s*4.12,0,.310,.026,41.93,.014,'brass')
        B.cube(s*4.52,0,1.242,.128,41.93,.034,'wood')
        for j in range(11):
            v=-21+j*4.2
            B.post(s*4.55,v,.307,.042,.858,'brass',7)
            B.rod((s*4.56,v,1.143),(s*4.889,v,1.044),.035,'brass',6)
        for j in range(33):
            v=-19.72+1.221*j
            x=s*(3.763+.141*sin(j*.81))
            B.star(x,v,.3094,.127 if j%3==0 else .067,AZURE if j%2==0 else 'gold',False,4)
    for v in (-15.5,-.05,15.5):
        B.hoop(0,v,.317,1.316,.014,'brass','Z',36,4)
        B.hoop(0,v,.318,1.238,.010,AZURE,'Z',34,4)
        B.star(0,v,.312,1.16,VERDIGRIS,False,8)
        B.star(0,v,.313,.696,'brass',False,8)
        for j in range(16):
            t=tau*j/16
            B.cube(1.42*cos(t),v+1.42*sin(t),.313,.086,.043,.007,'brass',t)
    B.done()
    B=Kit(c,'Tidewalk | glowing fan ribs and riveted frames')
    for i,v in enumerate((-21,-17,-13,-9,-5,-1,3,7,11,15,19,21)):
        B.hoop(0,v,2.35,4.876,.024,AZURE if i%3==0 else VERDIGRIS,'Y',26,5,pi)
        if i==11:
            B.hoop(0,v,2.35,5,.108,'brass','Y',24,5,pi)
        for s in (-1,1):
            if i==11:B.post(5*s,v,.17,.12,2.18,'gold')
            B.post(4.919*s,v,.31,.211,.27,'brass',9,.18)
            B.post(4.912*s,v,2.17,.196,.27,'brass',9,.26)
            B.post(4.89*s,v,.53,.035,1.68,AZURE,7)
        for j in range(7):
            t=(j+1)*pi/8
            B.ball(4.932*cos(t),v-.093,2.35+4.932*sin(t),.073,SAFFRON if j==3 else 'gold',7,4)
    for s in (-1,1):
        B.cube(16*s,-21.163,11.227,22.4,.368,.786,EMERALD)
        B.cube(16*s,-21.362,11.127,22.37,.087,.068,AZURE)
        B.cube(16*s,-21.361,11.529,22.37,.087,.051,'brass')
        B.cube(16*s,-21.072,.602,21.97,.399,.893,EMERALD)
        B.cube(16*s,-21.293,1.09,22.06,.21,.15,'brass')
        for j in range(5):
            u=s*(5+j*5.5)
            B.post(u,-21.092,.65,.14,10.73,'brass',9)
            B.post(u,-21.225,1.08,.03,10.03,AZURE,7)
    B.done()
    B=Kit(c,'Tidewalk | cloisonné marquee and seaweed mosaic')
    # Over the tank, not in the door or inside a swimming volume.
    B.cube(0,-21.26,9.33,10.02,.42,3.11,TIDE)
    B.cube(0,-21.47,9.38,9.73,.16,2.74,INDIGO)
    B.text(0,-21.564,9.33,'鲸歌长廊',1.261,SILK)
    for t in (-1,1):
        B.cube(0,-21.584,9.33+t*1.13,9.21,.032,.057,'brass')
        B.star(t*3.59,-21.588,9.33,.47,AZURE,True,8)
        B.post(t*4.77,-21.097,7.65,.091,3.38,'gold',9)
        for j in range(5):
            u=t*(7.75+4.12*j)
            B.cube(u,-21.283,.626,3.51,.14,.531,TIDE)
            for k in range(5):
                B.star(u-.84+k*.421,-21.361,.617,.081,'gold',True,5)
    B.done()
    c['swimming_animals']=185

def _winch(c,u,v,h,r,turn,dark=False):
    B=Kit(c,'Cavern | cable sheave' if dark else 'Clockworks | drive wheel',u,v,h)
    case='copper' if dark else mat('Clockwork_Enamel','#DAAC72',.48,.269,.179)
    B.hoop(0,0,0,r,.073*r,case,'Y',36,6)
    B.hoop(0,-.074*r,0,.91*r,.018*r,AZURE if dark else BEESWAX,'Y',32,4)
    for k in range(16):
        a=tau*k/16
        if k%2==0:
            B.rod((0,0,0),(.92*r*cos(a),0,.92*r*sin(a)),.055*r,'wood' if dark else case,8,.043*r)
            B.ball(.961*r*cos(a),-.073*r,.961*r*sin(a),.043*r,'gold',7,4)
        if not dark:
            # Drive teeth are extruded along Y so every side has finite width.
            def pt(R,t,Y):return R*r*cos(t),Y*r,R*r*sin(t)
            B.poly([pt(R,a+t,s*.059) for s in (-1,1) for R,t in ((1.,-.121),(1.166,-.077),(1.166,.077),(1.,.121))],
                   [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],case)
    B.rod((0,-.194*r,0),(0,.192*r,0),.206*r,case,14)
    B.rod((0,-.244*r,0),(0,-.192*r,0),.116*r,INDIGO,8)
    B.star(0,-.245*r,0,.089*r,BEESWAX,True,6)
    o=B.done();o['lucent_turn']=[1,turn]
    if not dark and abs(u)>14:o.rotation_euler.y=pi/16

def _detail_geode(c):
    # Freestanding entry truss and loading-gate rails. The inside edge stays
    # 1.54 m south of even the closest track centre. All upright braces follow
    # the edge of the deck, outside the three-car loading opening.
    B=Kit(c,'Cavern | ironwood boarding gates, footlights and oak stair nosings')
    for i in range(4):
        y=-23.39-.48*i
        B.cube(0,y-.162,.664-.138*i,8.923,.047,.008,BEESWAX)
    for u in (-6.43,6.43):
        for v in (-22.61,-17.27):
            B.cube(u,v,3.053,.272,.281,4.542,'darkwood')
            B.cube(u,v,.974,.467,.455,.409,'ink')
            for z in (1.17,1.31,4.958,5.271):B.cube(u,v,z,.34,.34,.078,'brass')
            B.rod((u,v,4.01),(.794*u,v,5.33),.121,'wood',7)
        B.cube(u,-19.93,5.343,.322,6.061,.294,'wood')
        for j in range(5):
            v=-22.16+j*1.038
            B.post(u,v,.79,.055,1.079,'brass',7)
            B.ball(u,v,1.867,.078,BEESWAX,6,4)
        for z in (1.235,1.814):B.rod((u,-22.57,z),(u,-17.26,z),.055,'brass',8)
        for v in (-21.512,-18.413):
            B.cube(u*.989,v,1.286,.081,.932,.722,'teal')
            B.cube(u*.997,v,1.27,.079,.811,.606,'ink')
    for y in (-22.61,-17.27):
        B.cube(0,y,5.394,13.77,.394,.375,'wood')
        B.cube(0,y-.19,5.492,13.943,.049,.044,'gold')
    for i in range(-8,9):
        u=i*.768
        B.cube(u,-19.91,5.62,.36,5.789,.143,'darkwood')
    for i in range(-9,10):
        u=i*.681
        B.cube(u,-16.646,.795,.33,.141,.021,BEESWAX if i%2==0 else 'gold')
        B.cube(u,-22.915,.796,.379,.043,.022,'brass')
    B.cube(0,-16.867,.803,12.58,.042,.017,SAFFRON)
    for i in (-1,1):
        for k in (-1,1):
            v=-22.585 if k<0 else -17.27
            u=i*5.27
            B.post(u,v,4.64,.024,.596,'brass',6)
            B.lathe(u,v,4.071,[(.14,0),(.211,.061),(.22,.388),(.146,.479)],BEESWAX,8)
            B.lathe(u,v,4.53,[(.335,0),(.091,.18)],'copper',8)
            B.lathe(u,v,4.031,[(.172,0),(.239,.06)],'ink',8)
            for j in range(6):
                t=tau*j/6
                B.post(u+.214*cos(t),v+.214*sin(t),4.075,.013,.46,'copper',5)
    B.done()
    B=Kit(c,'Cavern | loading platform lacquered lightbox and copper rivets')
    B.soft(0,-22.849,4.707,7.934,.431,1.193,.120,'brass')
    B.cube(0,-23.077,4.707,7.657,.071,1.025,'deep_jade')
    B.text(0,-23.125,4.737,'星髓矿站',.775,SILK)
    for i in (-1,1):
        B.star(i*2.891,-23.121,4.731,.265,SAFFRON,True,8)
        B.cube(0,-23.122,4.707+i*.462,7.327,.014,.029,'gold')
        for t in (-1,1):B.ball(i*3.678,-23.149,4.707+t*.311,.057,'brass',7,4)
    B.done()
    # Two independently turning sheaves, high and clear of the moving train.
    for s in (-1,1):
        u=s*24.62;v=-23.67
        _winch(c,u,v,7.912,2.171,s*2,True)
        B=Kit(c,'Cavern | headframe, counterweight cables and low gear cabinet')
        for j in (-1,1):
            B.rod((u+2.2*j,v+.48,.174),(u+.611*j,v+.48,8.412),.155,'wood',8,.132)
            B.rod((u+2.2*j,v+.48,.174),(u-.671*j,v+.48,6.106),.088,'copper',7)
            B.post(u+2.181*j,v,.201,.036,7.708,'darkwood',5)
            B.post(u+2.20*j,v+.469,.179,.378,.465,'slate',8,.329)
        B.cube(u,v+.491,7.97,3.202,.338,.318,'wood')
        B.cube(u,v+.491,4.77,3.893,.294,.291,'wood')
        B.rod((u,v-.057,7.912),(u,v+.564,7.912),.172,'copper',10)
        B.cube(u,v,.902,3.183,1.569,1.478,'ink')
        B.cube(u,v,1.665,3.265,1.677,.117,'brass')
        B.done()
    B=Kit(c,'Cavern | carpenter crates, oil lamps, tools and polished ore')
    R=Random(1941)
    for u,v,z,w in ((-18.77,-26.87,.17,1.36),(-20.21,-26.87,.17,1.36),(-19.51,-26.87,1.53,1.08),
                    (-21.32,-26.714,.17,.75),(18.015,-29.01,.17,1.11),(16.69,-28.95,.17,1.384)):
        B.cube(u,v,z+w*.5,w*.96,w*.96,w*.99,'wood')
        for s in (-1,1):
            for j in (-1,1):B.cube(u+.47*w*s,v+.47*w*j,z+.5*w,.062*w,.062*w,w,'darkwood')
            for h in (.068,.932):B.cube(u,v+.489*w*s,z+h*w,w,.061,.094*w,'brass')
            B.rod((u-.387*w,v-.501*w,z+w*(.50+.367*s)),(u+.387*w,v-.501*w,z+w*(.50-.367*s)),.041*w,'lightwood',6)
        B.cube(u+.217*w,v-.542*w,z+.687*w,.238*w,.035,.16*w,IVORY)
    for s in (-1,1):
        for i in range(13):
            u=s*(20.12+R.uniform(-1.82,2.1));v=-29.173+R.random()*1.07
            if s==1 and u>18.65:continue
            h=R.uniform(.12,.47);r=R.uniform(.091,.18)
            B.post(u,v,.173,r,h,'teal',6,r*.8)
            B.post(u,v,.173+h,r*.81,r*1.28,AZURE,6,.01)
    B.done()
    B=Kit(c,'ROOF_Crystal_Ceiling_Timber')
    for i in (-2,-1,0,1,2):
        B.cube(i*14.863,0,13.134,.39,67.81,.714,'wood')
    for j in range(-5,6):
        B.cube(0,5.891*j,13.012,85.422,.216,.266,'darkwood')
    for j in range(69):
        B.ball(R.uniform(-40,40),R.uniform(-31,31),13.439,R.uniform(.053,.135),AZURE,6,4)
    B.done()

def _airship_propeller(c):
    import bmesh
    air=next((o for o in c.objects if o.name.startswith('Museum | floating dirigible')),None)
    if not air:return
    # The old wooden placeholder is one ellipsoid with a distinct 52-vertex
    # island. Replace just that island, keeping the shaft and envelope intact.
    old=air.data;start=len(old.vertices)-52
    if not all(abs(v.co.x-17.88)<.326 and abs(v.co.y)<=3.22 for v in list(old.vertices)[start:]):
        return
    bm=bmesh.new();bm.from_mesh(old);bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=list(bm.verts)[start:],context='VERTS')
    bm.to_mesh(old);bm.free();old.update()
    B=Kit(c,'Aerium | counterbalanced walnut propeller',17.95,1,8.87)
    B.rod((-.239,0,0),(.212,0,0),.482,'brass',17,.388)
    B.ball(.244,0,0,(.34,.395,.395),EMERALD,13,6)
    B.hoop(.128,0,0,.421,.037,'gold','X',19,5)
    for j in range(4):
        u=j*tau/4
        def point(r,w,x):
            return (x+w*.24,r*cos(u)-w*sin(u),r*sin(u)+w*cos(u))
        profile=[(.32,-.093),(.79,-.32),(1.81,-.432),(2.59,-.274),(3.056,-.011),
                 (3.151,.224),(2.93,.383),(2.38,.373),(1.42,.163),(.44,.114)]
        B.poly([point(r,w,x) for x in (-.041,.041) for r,w in profile],[
             tuple(reversed(range(10))),tuple(range(10,20))]+[(i,(i+1)%10,(i+1)%10+10,i+10) for i in range(10)],OAK)
        B.seam([point(r,w,.033) for r,w in profile[1:8]],.026,'brass',5)
        B.rod(point(2.64,-.21,.056),point(2.641,.361,.056),.069,'gold',6)
        B.ball(*point(.314,0,.225),.064,'gold',8,4)
    o=B.done();o['lucent_turn']=[0,3]

def _detail_museum(c):
    _airship_propeller(c)
    B=Kit(c,'Aerium | stitched silk, bronze rigging and suspended lantern cabin',0,1)
    for i in range(12):
        a=tau*(i+.5)/12
        pts=[(16.44*sin(pi*j/40),5.406*cos(a)*cos(pi*j/40),8.81+5.209*sin(a)*cos(pi*j/40)) for j in range(-20,21)]
        B.seam(pts,.047,'copper' if i%3 else 'deep_jade',5)
    for s in (-1,1):
        for z in (2.226,2.459,3.491,3.846):
            B.cube(0,1.613*s,z,11.146,.071,.063,'brass')
        for j in range(-4,5):
            u=j*1.13
            for k in (-1,1):
                B.cube(u+.431*k,s*1.648,3.14,.048,.069,.69,'brass')
                B.cube(u,s*1.648,3.14+k*.319,.904,.069,.043,'brass')
            B.cube(u,s*1.659,3.14,.024,.026,.60,EMERALD)
            B.ball(u,s*1.664,2.592,.056,'gold',7,4)
        for j in (-3,-2,-1,1,2,3):
            u=j*4;r=5.419*sqrt(1-(u/16.49)**2)
            for k in (-1,1):
                B.rod((u,r*s*.803,8.81-.60*r),(u*.389+.319*k,s*1.619,4.013),.022,'copper',6)
        # An enamel crest, between rather than over the two copper bands.
        B.rod((-1.953,s*5.126,8.735),(-1.953,s*5.495,8.735),1.647,EMERALD,31)
        B.hoop(-1.953,s*5.527,8.735,1.607,.059,'brass','Y',32,6)
        B.hoop(-1.953,s*5.536,8.735,1.46,.017,'gold','Y',32,5)
        B.text(-1.953,s*5.558,8.735,'云汐号',.659,SILK,s)
        B.star(-1.953,s*5.567,9.55,.244,'gold',True,8)
        for j in range(3):B.cube(-1.953,s*5.560,8.039-.122*j,.83-.19*j,.036,.038,'gold')
    for j in (-1,1):
        B.rod((j*5.45,0,3.174),(j*5.786,0,3.174),.352,'brass',20)
        B.rod((j*5.78,0,3.174),(j*5.81,0,3.174),.266,BEESWAX,20)
        B.lathe(j*4,0,.49,[(.486,0),(.486,.115),(.411,.219),(.277,.394)],'copper',14)
    B.done()
    B=Kit(c,'Aerium | tour rope and upright caption lecterns',0,1)
    for j in range(32):
        a=tau*j/32;u=14.118*cos(a);v=14.118*sin(a)
        B.lathe(u,v,.476,[(.139,0),(.122,.045),(.043,.091),(.036,.913),(.061,.951)],'brass',8)
        B.ball(u,v,1.439,.069,'gold',7,4)
        pts=[]
        for k in range(7):
            b=a+tau*k/(6*32)
            pts.append((14.118*cos(b),14.118*sin(b),1.387-.173*sin(pi*k/6)))
        B.seam(pts,.031,I.VEL,5)
    for s in (-1,1):
        u=7.821*s;v=-13.481
        B.cube(u,v,.758,1.98,.39,1.174,EMERALD)
        B.cube(u,v,1.427,2.18,.54,.169,'wood')
        B.cube(u,v-.211,.987,1.812,.074,.483,'brass')
        B.cube(u,v-.254,.987,1.739,.028,.409,INDIGO)
        B.text(u,v-.27,.989,'首航纪' if s<0 else '浮空艇',.262,BEESWAX)
        B.book(u-.51,v,1.519,.087,'teal',.951)
        for j in range(5):B.cube(u+.350,v+.113-j*.041,1.523,.74-.053*(j%3),.016,.012,'linen')
    B.done()
    B=Kit(c,'Aerium | clock face, tide arrows and vaulted north wall')
    B.cube(0,33.427,7.817,47.329,.406,14.071,INDIGO)
    B.cube(0,33.152,8.324,17.718,.889,13.948,EMERALD)
    B.rod((0,32.761,8.528),(0,32.439,8.528),5.39,mat('Museum_Tide_Dial','#F1D7AB',.03,.41,.467),46)
    B.hoop(0,32.43,8.528,5.38,.169,BEESWAX,'Y',48,6)
    B.hoop(0,32.318,8.528,3.592,.058,I.PLUM,'Y',44,5)
    for j in range(60):
        a=tau*j/60
        a0=4.553 if j%5==0 else 4.86
        B.rod((a0*cos(a),32.365,8.528+a0*sin(a)),(5.064*cos(a),32.365,8.528+5.064*sin(a)),
              .051 if j%5 else .108,INDIGO,6)
    B.text(0,32.359,6.627,'云汐潮钟',.446,I.PLUM)
    B.star(0,32.359,10.812,.663,EMERALD,True,8)
    B.rod((0,32.192,8.528),(-2.73,32.192,10.18),.18,INDIGO,8,.076)
    B.rod((0,32.101,8.528),(1.88,32.101,12.42),.129,INDIGO,8,.071)
    for s in (-1,1):
        B.rod((11.84*s,33.178,8.11),(11.84*s,31.639,8.11),.38,'brass',12)
        B.rod((17.884*s,33.178,8.11),(17.884*s,31.639,8.11),.236,'brass',12)
        B.cube(14.75*s,32.917,8.11,7.541,.423,.488,'wood')
        B.cube(21.33*s,33.137,7.841,.476,.482,14.159,'brass')
        B.cube(7.961*s,32.511,7.841,.213,.482,14.159,'brass')
        _winch(c,11.84*s,31.938,8.11,2.672,s)
        _winch(c,17.884*s,31.938,8.11,2.672,-s)
    B.done()
    B=Kit(c,'Clockworks | tide needle',0,31.864,8.528)
    B.rod((1.397,0,.574),(-4.038,0,-1.659),.067,SAFFRON,7,.039)
    B.hoop(1.401,0,.577,.219,.049,SAFFRON,'Y',17,5)
    B.rod((0,-.278,0),(0,.354,0),.261,'gold',16)
    o=B.done();o['lucent_turn']=[1,1]
    B=Kit(c,'ROOF_Aerium_Ribbed_Coffers')
    for j in range(-5,6):
        v=6.112*j
        B.cube(0,v,15.659,80.08,.279,.32,'darkwood')
        B.cube(0,v,15.478,80.08,.317,.069,'brass')
    for j in (-3,-2,-1,1,2,3):
        u=j*10.994
        B.cube(u,0,15.516,.371,67.884,.344,'darkwood')
        B.cube(u,0,15.332,.231,67.884,.053,'brass')
        for k in (-3,-1,1,3):
            v=k*6.112
            if abs(j)==1 and abs(k)==1:continue
            B.rod((u,v,15.326),(u,v,13.02),.041,'brass',6)
            B.post(u,v,12.908,.613,.264,'brass',10,.228)
            B.ball(u,v,12.827,(.478,.478,.318),SILK,8,4)
    B.done()
    B=Kit(c,'Gallery | display case canopies and etched exhibit numbers')
    for s in (-1,1):
        for j in range(5):
            u=s*28;v=-21+j*10.81
            B.cube(u,v,7.923,9.413,6.41,.22,'brass')
            B.cube(u,v,8.112,9.237,6.199,.196,EMERALD)
            B.cube(u,v-3.113,7.706,8.912,.033,.047,BEESWAX)
            B.cube(u-4.612*s,v,7.706,.033,5.822,.047,BEESWAX)
            B.cube(u,v-3.204,.953,3.209,.088,.715,'brass')
            B.cube(u,v-3.253,.953,3.002,.031,.559,INDIGO)
            B.text(u,v-3.279,.953,('齿轮','街市','差速','舞台','机芯')[j],.37,BEESWAX)
    B.done()

def _detail_palm(c):
    # The front tasting table has four separately removable miniature dishes.
    # These stripes sit on the original dinner plates, leaving the extra place
    # settings and their support planes undisturbed.
    B=Kit(c,'Palms | celadon-banded dinner plates and small seasonal servings')
    R=Random(804)
    for o in list(c.objects):
        if not o.name.startswith('Bistro | freestanding'):continue
        u=o.location.x-c['anchor_x'];v=o.location.y-c['anchor_y']
        # Match the layout of the actual seats by reading the source plate rims.
        m=o.data
        for poly in m.polygons:
            if len(poly.vertices)!=12 or poly.normal.z<.995:continue
            p=poly.center
            if abs(p.z-1.258)>.0011:continue
            x=u+p.x;y=v+p.y;t=atan2(p.y,p.x)
            for r1,r2,tone in ((.190,.201,EMERALD),(.173,.178,'gold')):
                B.poly([(x+r*cos(j*tau/12),y+r*sin(j*tau/12),1.259) for r in (r1,r2) for j in range(12)],
                       [(i,i+12,(i+1)%12+12,(i+1)%12) for i in range(12)],tone)
            ax=u+.58*cos(t)-.31*sin(t);ay=v+.58*sin(t)+.31*cos(t)
            B.post(ax,ay,1.392,.076,.004,'darkwood',8)
            # The front party has small cakes, the others alternate between
            # the dessert course and freshly laid, unoccupied settings.
            if abs(u-5.45)<.02 and abs(v+16.87)<.02:
                B.post(x,y,1.259,.125,.032,'peach',18)
                B.post(x,y,1.291,.126,.025,IVORY,18)
                B.post(x,y,1.316,.124,.031,'peach',18)
                B.post(x,y,1.347,.125,.012,IVORY,18)
                for j in range(6):
                    a=tau*j/6
                    B.ball(x+.087*cos(a),y+.087*sin(a),1.379,(.031,.028,.028),BLUSH if j%2 else IVORY,9,5)
                B.ball(x,y,1.375,(.05,.022,.014),'leaf',8,4,.6)
            elif R.random()<.48:
                B.post(x,y,1.259,.119,.043,I.PAPAYA,9)
                B.post(x,y,1.302,.114,.016,IVORY,9)
                B.ball(x+.012,y,1.343,.036,BLUSH,6,3)
            elif R.random()>.51:
                B.cube(x,y,1.266,.229,.106,.015,VERDIGRIS,t)
                B.cube(x,y,1.277,.056,.11,.009,'gold',t)
    B.done()
    # A gently rotating inner koi school, inside the first ring of pads and
    # outside the landing points of the fourteen fountain jets.
    B=Kit(c,'Palms | circling porcelain koi')
    for j,t in enumerate((.14,.37,.62,2.97,3.18,4.31,4.51,4.72)):
        r=6.475+.065*sin(t*12.38)
        def f(a,b,z):
            return (r*cos(t)-a*sin(t)+b*cos(t),r*sin(t)+a*cos(t)+b*sin(t),.785+z)
        B.ball(*f(0,0,0),(.328,.121,.046),IVORY if j%2 else I.PAPAYA,10,5,t+pi/2)
        B.ball(*f(.158,.014,.018),(.109,.081,.031),BLUSH,8,4,t+pi/2)
        B.poly([f(-.49,-.163,.016),f(-.49,.161,.016),f(-.24,0,.011)],[(0,1,2)],'coral')
        for s in (-1,1):B.ball(*f(.224,s*.074,.015),.019,ONYX,5,3)
    o=B.done();o['lucent_turn']=[2,1]
    for j in range(3):
        B=Kit(c,'Palms | water lilies and tiny votives %d'%(j+1))
        for i in range(4):
            t=tau*(3*i+j+.27)/12
            x=11.426*cos(t);y=11.426*sin(t)
            B.post(x,y,.746,.297,.049,EMERALD,11)
            B.post(x,y,.796,.112,.052,'brass',11)
            B.ball(x,y,.903,(.089,.089,.115),BEESWAX,8,5)
            for k in range(6):
                a=tau*k/6
                B.ball(x+.132*cos(a),y+.132*sin(a),.839,(.121,.051,.05),'rose' if k%2 else 'peach',7,4,a)
        o=B.done();o['lucent_bob']=[.011,.014,.004,j*2.18,4.]
    B=Kit(c,'ROOF_Palmhouse_Pendant_Canopy')
    for s in (-1,1):
        for i in (-2,-1,0,1,2):
            y=i*10.2;x=s*24.59
            B.post(x,y,7.381,.035,11.07,'brass',6)
            B.post(x,y,7.204,.716,.453,'copper',12,.154)
            B.ball(x,y,7.146,(.511,.511,.218),SILK,9,5)
            B.hoop(x,y,7.21,.708,.036,'gold','Z',16,5)
    B.done()

# Roof-on editorial views: world coordinates, individual focal lengths.
# Direct tests in Cycles at the host venue, without external presentation lights.
PORTRAITS={
    'social-mooncourt':((-285.8,-28.81,2.36),(-286.37,-43.52,2.31),27.),
    'social-teahouse':((204.66,27.65,2.23),(207.02,42.1,2.39),25.),
    'social-cardroom':((332.82,-30.29,2.28),(330.59,-34.48,1.52),25.),
    'lucent-opera':((-278.,-136.,5.83),(-273.,-93.,6.84),26.),
    'lucent-orrery':((-385.47,-134.,4.21),(-386.,-97.,8.34),24.),
    'lucent-ocean':((-165.92,-130.81,2.17),(-164.65,-108.21,4.76),22.),
    'lucent-geode':((-387.15,-245.3,2.702),(-386.16,-229.71,3.58),22.),
    'lucent-museum':((-158.4,-241.197,4.38),(-165.83,-215.612,7.75),21.),
}


def build():
    """Idempotent detailing pass. Partial builds are supported."""
    _palette();_font()
    try:
        for slug in SLUGS:
            c=bpy.data.collections.get('asset__'+slug)
            if not c or c.get(TAG):continue
            _lights(c);_marquee(c)
            if slug.startswith('social-') and '_social' in globals():_social(c)
            if slug.startswith('lucent-') and '_public' in globals():_public(c)
            fn=globals().get('_detail_'+slug.split('-',1)[1])
            if fn:fn(c)
            if slug in PORTRAITS:
                camera,target,lens=PORTRAITS[slug]
                c['camera_xyz']=list(camera);c['look_at']=list(target);c['lens_mm']=lens
            c[TAG]=True
    finally:
        _letter.cache_clear()
        if _fontfile is not None:_fontfile.close()

