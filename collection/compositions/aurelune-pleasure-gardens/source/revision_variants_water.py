"""Coast and Flowering Letters / five independent silhouette studies.
Apply once to an assembled copy of Aurelune. The host IDs, anchors, entry
thresholds, prop ownership, path geometry and actuator curves remain untouched.
Objects beginning ROOF_ are the new lift-off construction kits.
"""
from park_common import *
from zone_west_south import K
from math import hypot,atan2,sqrt,tau,exp
from pathlib import Path
import json
import numpy as np

REVISED=('tide-glass-bistro','tide-sorbet-arcade','flor-morpho','flor-essence','flor-post')
CAMERAS={
 'tide-glass-bistro':((192.,-199.,24.6),(157.,-245.,7.3),37),
 'tide-sorbet-arcade':((385.,-270.,19.3),(406.,-322.,3.8),34),
 'flor-morpho':((-713.,-194.,56.),(-767.,-120.,15.4),29),
 'flor-essence':((-639.,-246.,26.),(-680.,-199.,8.6),41),
 'flor-post':((-550.,-337.,23.6),(-582.,-292.,8.8),43)}
_FLAG='coastal_floriography_revision'
_remove=[]
_repeat={}

def _material(k,v,rough=.36,metal=0.,alpha=1.,glow=0.,t=0.):
    key='coast_rev_'+k
    if not bpy.data.materials.get('LYT_'+key):
        m=mat(key,v,metallic=metal,roughness=rough,emission=glow)
        bs=m.node_tree.nodes.get('Principled BSDF')
        if alpha<1:
            m.diffuse_color=(*rgb(v),alpha);bs.inputs['Alpha'].default_value=alpha
            if hasattr(m,'surface_render_method'):m.surface_render_method='DITHERED'
            bs.inputs['IOR'].default_value=1.46
            if 'Transmission Weight' in bs.inputs:bs.inputs['Transmission Weight'].default_value=t
            if 'Coat Weight' in bs.inputs:bs.inputs['Coat Weight'].default_value=.23
    return key

def _palette():
    global opal,azure,bottle,marine,fern,sea,caddy,salmon,tin,cream,canary,clay,lacquer,plaster
    opal=_material('opal','#B7E7E3',.105,.035,.31,t=.28)
    azure=_material('sky','#75CBD1',.135,.048,.48,t=.22)
    bottle=_material('malachite_glass','#288D8A',.14,.061,.66,t=.26)
    marine=_material('gradient_pane','#356185',.19,.116,.84,t=.14)
    fern=_material('wing_edge','#153E47',.28,.37)
    sea=_material('verdigris','#387B74',.42,.43)
    caddy=_material('anodised_apricot','#BC6D41',.33,.62)
    salmon=_material('lobster','#B85C48',.47,.05)
    tin=_material('zinc','#739C9C',.41,.47)
    cream=_material('mother_of_pearl','#F6EAD5',.29,.13)
    canary=_material('honey','#FFCC77',.28,.04,1.,.66)
    clay=_material('terra_dove','#975943',.58,.07)
    lacquer=_material('lacquer','#6B3337',.32,.24)
    plaster=_material('shell_plaster','#F9E5BA',.57)

def _drop(c,*prefix):
    _remove.extend(o for o in c.objects if o.name.startswith(prefix))

def _uv(me):
    # The master has packed PBR sets. Preserve their real-metre surface scale
    # on the new local parts too, without touching any shared material.
    keys=[a.get('lythomere_surface_set','') if a else '' for a in me.materials]
    if not any(keys):return
    n=len(me.polygons);nl=len(me.loops)
    v=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',v)
    idx=np.empty(nl,np.int32);me.loops.foreach_get('vertex_index',idx)
    p=v.reshape(-1,3)[idx]
    m=np.empty(n,np.int32);k=np.empty(n,np.int32);f=np.empty(n*3,np.float32)
    me.polygons.foreach_get('material_index',m);me.polygons.foreach_get('loop_total',k);me.polygons.foreach_get('normal',f)
    axis=np.repeat(np.argmax(abs(f.reshape(-1,3)),axis=1),k)
    scale=np.repeat(np.asarray([_repeat.get(key,2.3) for key in keys],np.float32)[m],k)
    u=np.stack([np.where(axis==0,p[:,1],p[:,0]),np.where(axis==2,p[:,1],p[:,2])],1)/scale[:,None]
    lay=me.uv_layers.get('LYT_Surface') or me.uv_layers.new(name='LYT_Surface',do_init=False)
    lay.data.foreach_set('uv',u.ravel());me.uv_layers.active=lay;lay.active_render=True

class B(K):
    def __init__(self,c,part,x=None,y=None,z=0,roof=True):
        super().__init__(c,('ROOF_' if roof else 'COAST | ')+part,c['anchor_x'] if x is None else x,c['anchor_y'] if y is None else y,z)
    def face(self,pts,colour):
        self.poly(pts,[tuple(range(len(pts)))],colour)
    def strip(self,a,b,m):
        self.poly(a+b,[(i,i+1,len(a)+i+1,len(a)+i) for i in range(len(a)-1)],m)
    def done(self,parent=None):
        o=super().done()
        if o:
            if parent:
                o.parent=parent
                o['removable_group']='tide-bistro roof'
            _uv(o.data)
        return o

def _name(c,form,note):
    c['architecture_variant']=form;c['description']=note
    eye,aim,lens=CAMERAS[c['asset_id']]
    c['revision_eye']=eye;c['revision_aim']=aim;c['revision_lens_mm']=lens
    c['cutaway']='Hide ROOF_* in this facility; original entrances, display objects and floor remain.'
    c[_FLAG]='Floriography 1'

def _skin(o,key):
    for slot in o.material_slots:
        if slot.material and slot.material.name in ('LYT_hv_glaze','LYT_brine-glazing'):
            slot.link='OBJECT';slot.material=M(key)

def _morpho(c):
    """Double-lobed greenhouse, four patterned fore/hind wings and a ventral keel."""
    _drop(c,'ROOF_Morpho | leaf','ROOF_Morpho | oculus')
    for o in c.objects:
        if o.name.startswith('FL | Butterfly hall | curtain'): _skin(o,opal)
    A=112;L=23
    # The original footprint is an honest ellipse. The lobes rise from it
    # on either side of the spine and return into the low glazed saddle.
    def form(u,v):
        p=sqrt(max(0.,1-u*u-v*v))
        flute=1-exp(-11.5*u*u)
        bulge=exp(-17*(v-.385)**2)+.78*exp(-21*(v+.449)**2)
        return (35*u,39*v,6.5+p*(24.07+flute*(8.65+13.05*bulge))+p*1.19*v)
    def pt(i,j):
        a=tau*i/A;r=cos(j/L*1.491)
        return form(cos(a)*r,sin(a)*r)
    for k in range(8):
        b=B(c,'Morpho | sector ribs and panes %02d'%(k+1))
        for i in range(14*k,14*(k+1)):
            row=[pt(i,j) for j in range(L+1)]
            if i%2==0:b.liner(row,.166 if i%4==0 else .078,fern if i%4==0 else 'brass',7)
            for j in range(L):
                a=row[j];d=row[j+1];e=pt(i+1,j);f=pt(i+1,j+1)
                glass=(opal,opal,azure,opal)[(i//4+j//5)%4]
                if j<2:glass=fern if j==0 else sea
                elif j==2 or (i%4==0 and j<7):glass=bottle
                elif j==3 and i%4 in (1,2):glass=cream
                elif j==4 and i%4 in (1,2):glass=marine
                elif j>20:glass=azure
                b.poly([a,e,f,d],[(0,1,2),(0,2,3)],glass)
                if j%3==0:b.rod(a,e,.126 if j==0 else .07,fern if j%6==0 else 'brass',6)
                if (i%4==0 and j%3==0 and j>4 and j<20):
                    b.rod(a,pt(i+2,j+2),.084,fern,6)
                    b.rod(pt(i+4,j),pt(i+2,j+2),.084,fern,6)
        b.done()
    b=B(c,'Morpho | iridescent ocelli')
    for s in (-1,1):
        for v0,r in ((.385,1.),(-.445,.755)):
            def p(k,rd,z):
                t=tau*k/52
                u=s*(.537+.133*rd*cos(t)+.033*rd*sin(t));v=v0+.114*rd*sin(t)
                x,y,h=form(u,v);return (x,y,h+z)
            def line(rd,z):return [p(k,rd,z) for k in range(52)]
            for rd,rd1,m in ((1.024,.91,fern),(.91,.834,'gold'),(.834,.58,azure),(.58,.35,marine),(.35,.14,fern)):
                a=line(rd*r,.35);g=line(rd1*r,.35)
                b.strip(a+[a[0]],g+[g[0]],m)
            for t in (1.024,.83,.352):b.liner(line(t*r,.417),.082,'brass',6,True)
            b.face(line(.145*r,.36),canary)
            for k in range(0,52,4):
                b.rod(p(k,.92*r,-.06),p(k,.92*r,.39),.081,'brass',6)
    b.done()
    b=B(c,'Morpho | operable vent ridge and leading antennae')
    a=[pt(i,L) for i in range(A)]
    b.face(a,azure);b.liner(a,.187,'brass',8,True)
    for sign in (-1,1):
        rail=[]
        for i in range(27):
            u=(i-13)/13;v=.862*u;w=.043*sign*(1.1-.63*u*u)
            x,y,z=form(w,v);rail.append((x,y,z+.326))
        b.liner(rail,.19,fern,8)
        crest=[(0,y,form(0,y/39)[2]+.99) for x,y,z in rail]
        b.strip(rail,crest,plaster)
        if sign>0:b.liner(crest,.16,'copper')
        for i,(x,y,z) in enumerate(rail):
            b.rod((x,y,z-.65),(x,y,z),.09,fern,6)
            if 0<i<26:b.rod(rail[i],crest[i],.069,'gold',6)
        def feel(t):
            x=sign*(.21+8.48*t+2.63*sin(pi*t));y=-19.85-9.4*t
            return (x,y,form(0,-19.85/39)[2]+.79+15.43*t-7.94*t*t)
        b.liner([feel(i/24) for i in range(25)],.146,'brass',8)
        b.ball(*feel(1),(.43,.53,.92),canary,14,7)
    b.done()
    _name(c,'Morpho · four-lobed veined winter garden','四瓣翼脉玻璃温室，天窗沿中脊错落抬起，四组彩釉眼斑嵌在翼面；双向门廊接入蝶食花床、羽化柜与三组机械彩蝶。')

def _tide(c):
    """A three-part wind scoop. Preserve the existing roof parent and lights."""
    root=next(o for o in c.objects if o.name.startswith('ROOF_Tide | tide-bistro roof'))
    _drop(c,'ROOF_Tide | clerestory','ROOF_Tide | roof lantern','ROOF_Tide | pearl finial','ROOF_Tide | standing seam')
    for o in c.objects:
        if o.name.startswith('Bistro | glazed bay'):_skin(o,opal)
    x,y=157.,-245.
    b=B(c,'Tide | curtain ring',x,y)
    def ellipse(a,z,r=1.):return (16.19*r*cos(a),11.66*r*sin(a),z)
    for h,m,r in ((7.38,fern,.207),(7.62,'brass',.094)):
        b.liner([ellipse(i*tau/112,h) for i in range(112)],r,m,8,True)
    for i in range(28):
        a=i*tau/28
        b.rod(ellipse(a,7.38),ellipse(a,7.39,1.173),.105,'wood',8)
    new=b.done()
    # Original parent has world-space vertices and a zero datum. Preserve
    # parent identity, so the original light children lift off with the roof.
    for v in new.data.vertices:v.co+=Vector((x,y,0))
    root.data=new.data;root['cutaway_part']=True
    _remove.append(new)
    # Continuous wavelike north and south edge, rising in the middle. Each
    # transverse segment can be removed independently, without shuttering
    # the sea-facing glass bays below.
    def q(a,t,dh=0):
        r=1.0-.895*t
        ex=18.93*r*cos(a)+3.13*t;ey=14.39*r*sin(a)-1.77*t
        height=7.57+6.41*sin(t*pi*.55)+(.45+2.93*sin(t*pi))*(.51+.49*cos(3*a-1.72*t))
        return ex,ey,height+dh
    for j in range(3):
        b=B(c,'Tide | helical sea scoop %d'%j)
        def arc(i,k):
            t=k/21;return (j+i/28)*tau/3+.62*t,t
        for i in range(28):
            rib=[q(*arc(i,k),.068) for k in range(22)]
            if i in (0,8,20):b.liner(rib,.152,'brass',7)
            elif i%2==0:b.liner(rib,.045,'copper',6)
            for k in range(21):
                p=[q(*arc(v,z)) for v,z in ((i,k),(i+1,k),(i+1,k+1),(i,k+1))]
                m=cream if i<19 else sea
                if 18<=i<25 and 2<=k<20:m=azure if i%2 else opal
                if i==25:m='brass'
                if i==26 or k==0:m=fern
                b.poly(p,[(0,1,2),(0,2,3)],m)
                if k%4==0 and 18<=i<25:b.rod(p[0],p[1],.058,'deep_jade',6)
            outer=q(*arc(i,0));outer1=q(*arc(i+1,0))
            b.rod(outer,outer1,.126,'brass',7)
            b.face([outer,outer1,(*outer1[:2],7.23),(*outer[:2],7.23)],fern)
            if i%2==0:
                a,t=arc(i,0);b.rod(ellipse(a,7.42),(*outer[:2],7.35),.083,'wood')
        b.done(root)
    b=B(c,'Tide | masthead and radial diamond rig')
    A=(3.13,-1.77)
    ring=[q(tau*j/84,1.) for j in range(84)]
    b.face(ring,azure);b.liner(ring,.21,'brass',8,True)
    b.stack(*A,13.87,[(0,2.1),(.47,2.24),(.65,2.06),(1.43,1.76),(1.74,1.98),(1.90,1.94),(2.38,.72)],sea,24)
    b.post(*A,15.91,.188,6.28,'brass',14,.09)
    for i in range(3):
        t=i*tau/3+.18
        b.rod((A[0],A[1],20.67),q(t,.08,.148),.041,'brass')
    b.face([(*A,21.88),(A[0]-3.72,A[1]-.8,21.19),(*A,20.49)],'coral')
    b.ball(*A,22.18,.256,canary);b.done(root)
    _name(c,'Nacre · helical shore sails','三片白贝帆沿铜肋旋入偏心采光桅舱，环形玻璃餐厅保留四处通透门廊、吧台和面向帆船的露台。ROOF_Tide 主屋面可整体揭开。')

def _essence(c):
    """A low northlight workhall; an open chimney court contains copper
    retorts with swan necks, and an eight-ribbed distillation lantern."""
    _drop(c,'ROOF_ESSENCE | shell','ROOF_ESSENCE | main cross tie','ROOF_ESSENCE | scalloped')
    for o in c.objects:
        if o.name.startswith('FL | ESSENCE | windows'):_skin(o,opal)
    b=B(c,'Essence | workshop eaves and king posts')
    for v in (-14.,14.):
        b.cube(0,v,6.41,43.52,.66,.42,fern)
        b.cube(0,v,6.62,43.47,.76,.083,'brass')
        for j in range(11):
            x=(j-5)*3.78
            b.beam((x,v*.999,5.57),(x,v*1.068,6.42),.148,.166,'wood')
    for sign in (-1,1):
        b.cube(21*sign,0,6.43,.54,29.6,.414,sea)
    for u in (-20.89,-14.,-7.,0.,7.,14.,20.89):
        b.cube(u,0,6.55,.24,28.7,.32,'darkwood')
    for y in (-13.87,-4.67,0.,4.67,13.87):
        b.cube(0,y,6.488,42.32,.291,.31,'wood')
    b.done()
    for j in range(3):
        # South is the front: each opaque slope faces the visitor; real glass
        # northlights wrap around the long factory eaves at the two ends.
        b=B(c,'Essence | northlight bay %02d'%(j+1))
        y0=-14.+j*28/3;y1=y0+28/3
        y2=y1-1.44;z1=(10.38,11.32,10.81)[j]
        def top(t):return (y0+(y2-y0)*t,6.78+(z1-6.78)*t)
        for i in range(30):
            x=-21.+i*1.4
            if not(j==1 and 6<=i<12):
                b.face([(x,*top(0)),(x+1.4,*top(0)),(x+1.4,*top(1)),(x,*top(1))],sea if i%4 else tin)
                b.rod((x,*top(0)),(x,*top(1)),.059,fern,6)
                b.face([(x,*top(1)),(x+1.4,*top(1)),(x+1.4,y1,6.78),(x,y1,6.78)],opal if i%5 else azure)
                b.rod((x,*top(1)),(x,y1,6.78),.072,'brass')
            if not i%5 and not (j==1 and i==10):
                b.beam((x,y0,6.65),(x,y2,z1-.081),.165,.29,'wood')
                b.beam((x,y2,z1),(x,y1,6.65),.154,.26,'wood')
                b.rod((x,y2,z1),(x,y2,6.58),.078,'copper')
                b.rod((x,y2,6.61),(x,*top(.47)),.069,'brass')
        for u in (-21.,21.):
            b.face([(u,y0,6.657),(u,y1,6.657),(u,y2,z1)],azure)
            b.beam((u,y0,6.73),(u,y2,z1+.01),.196,.226,'darkwood')
            b.beam((u,y1,6.73),(u,y2,z1+.01),.196,.226,'darkwood')
            for k in range(1,7):
                y,z=top(k/7)
                b.rod((u,y,6.68),(u,y,z),.064,fern)
        for a,h in (((-21.,-12.6) if j==1 else (-21.,21.)),((-4.2,21.) if j==1 else (0.,0.))):
            if h<=a:continue
            b.rod((a,y2,z1),(h,y2,z1),.162,caddy,10)
            b.rod((a,y1,6.723),(h,y1,6.723),.108,fern,10)
            b.rod((a,y2+.77,(z1+6.78)/2),(h,y2+.77,(z1+6.78)/2),.06,fern,7)
        b.done()
    b=B(c,'Essence | octagonal copper still and goose neck',-688.4,-199.)
    # Genuine opening in the second sawtooth (8.4 × 9.33); square-to-round curb.
    for s in (-1,1):
        b.cube(s*4.2,0,9.06,.221,9.34,5.14,plaster)
        b.cube(0,s*4.6,9.04,8.4,.196,5.11,plaster)
        for q in (-1,1):
            b.cube(s*4.19,q*4.58,9.12,.245,.273,5.39,fern)
        b.cube(0,s*4.7,10.486,7.92,.102,1.691,fern)
        for i in range(7):
            b.cube(0,s*4.794,9.799+i*.222,7.81,.182,.076,'brass')
    b.cube(0,0,11.66,8.95,9.97,.43,sea)
    b.cube(0,0,11.88,9.14,10.01,.12,'brass')
    prof=[(0,3.88),(.19,4.07),(.61,4.11),(1.24,3.931),(2.03,3.61),(2.84,2.93),(3.41,2.04),(3.86,1.39),(4.32,1.01),(5.11,.822),(5.49,.764)]
    b.stack(0,0,11.91,prof,caddy,48)
    for j in range(20):
        a=tau*j/20
        b.liner([(r*cos(a),r*sin(a),11.91+h) for h,r in prof],.046,'brass',6)
    for h,r in ((12.19,4.086),(12.56,4.117),(15.76,1.42),(17.28,.85)):
        b.hoop(0,0,h,r,.081,'brass',n=36)
    b.stack(0,0,17.33,[(0,1.04),(.22,1.1),(.38,.76),(2.75,.69),(2.92,1.13),(3.09,1.13),(3.75,.31)],caddy,24)
    for i in range(9):b.hoop(0,0,17.95+i*.237,.787,.052,'gold',n=24)
    b.ball(0,0,21.09,.312,canary,12,6)
    bend=[(.15,0,18.88),(1.31,0,18.88),(3.01,0,19.47),(5.21,0,19.85),(7.08,0,19.86),(8.44,0,19.64),(9.49,0,19.21),(10.52,0,18.23),(10.95,0,17.08),(11.04,0,15.19)]
    b.liner(bend,.334,'copper',14)
    for v in (-.74,.74):
        b.beam((11.04,v,8.24),(11.04,v,15.15),.163,.147,fern)
        b.beam((11.04,v,11.87),(11.04,2.45*v,10.01),.13,.134,'brass')
    b.post(11.04,0,9.12,.68,6.33,bottle,20)
    for i in range(8):b.hoop(11.04,0,11.57+i*.504,.76,.123,'brass',n=24)
    b.done()
    b=B(c,'Essence | drop canopy')
    for i in range(13):
        x=(i-6)*.75
        b.beam((x,-14.13,5.15),(x,-17.34,4.525),.738,.089,azure if 4<=i<=8 else bottle)
        b.rod((x-.372,-14.13,5.22),(x-.372,-17.34,4.572),.054,'brass')
    b.cube(0,-17.34,4.42,9.86,.187,.354,fern)
    for s in (-1,1):
        b.rod((s*4.13,-14.1,6.014),(s*4.13,-17.39,4.59),.071,caddy)
    b.done()
    _name(c,'Attar · northlight perfume works','锯齿形北向采光天窗围合铜釜塔，曲颈接入螺旋冷凝筒。下方设蒸馏演示、六组调香工位、香料柜和手作陈列。')

def _post(c):
    """Mailhouse: a left-hand clock belvedere and a stepped timber parcel barn."""
    _drop(c,'ROOF_LETTER | shell','ROOF_LETTER | main cross tie','ROOF_Letter | enameled clock','ROOF_LETTER | scalloped canopy')
    for o in c.objects:
        if o.name.startswith('FL | LETTER | windows'):_skin(o,opal)
    b=B(c,'Letter | timber hall and parcel loft')
    # Folded roofs break around an actual 7.8 x 8.4 metre clock tower.
    for u in (-15.77,-11.7,-3.91,0.,4.4,8.8,13.2,15.67):
        b.beam((u,-11.63,5.47),(u,11.63,5.47),.32,.417,'wood')
        for s in (-1,1):
            if s==-1 and -11.75<u<-3.86:continue
            b.beam((u,s*11.49,5.39),(u,0,10.61),.273,.52,'darkwood')
            b.beam((u,s*9.89,5.52),(u,s*4.,8.653),.21,.25,'wood')
        b.rod((u,0,5.52),(u,0,10.65),.126,'brass',8)
    b.cube(0,0,5.418,32.12,.282,.346,'darkwood')
    b.cube(0,0,10.67,33.63,.51,.49,lacquer)
    for s in (-1,1):
        def slope(r):return (12.28*s*r,10.77-5.44*r)
        for j in range(18):
            t=j/18;t1=(j+1)/18
            ranges=((-16.71,-11.71),(-3.91,16.71)) if s<0 and j>=4 else ((-16.71,16.71),)
            for start,end in ranges:
                b.face([(start,*slope(t)),(end,*slope(t)),(end,*slope(t1)),(start,*slope(t1))],salmon if j%4==0 else clay)
                q,z=slope(t1)
                b.rod((start,q,z),(end,q,z),.069,lacquer,6)
                for k in range(1,max(2,round((end-start)/1.82))):
                    u=start+(k+.32*(j%2))*(end-start)/max(2,round((end-start)/1.82))
                    b.rod((u,*slope(t)),(u,*slope(t1)),.031,'copper',6)
        b.beam((-16.74,s*12.28,5.338),(16.74,s*12.28,5.338),.226,.338,'wood')
        for a in (-1,1):
            b.face([(a*15.66,0,10.62),(a*15.66,s*11,5.63),(a*15.66,0,5.63)],plaster)
            for j in range(1,5):
                b.beam((a*15.78,s*j*2.21,5.39),(a*15.78,s*j*2.21,10.68-.98*j),.135,.22,'wood')
            b.beam((a*15.78,0,5.48),(a*15.78,7.02*s,7.53),.186,.229,'darkwood')
            b.beam((a*16.6,s*12.4,5.29),(a*16.6,0,10.81),.34,.331,'wood')
    b.done()
    b=B(c,'Letter | tower lantern and four clocks',-589.81,-299.175)
    b.cube(0,0,9.363,7.8,8.89,8.1,plaster)
    for s in (-1,1):
        for t in (-1,1):
            b.cube(s*3.82,t*4.34,9.49,.32,.369,8.37,'darkwood')
        for side in range(2):
            def rot(u,z,d=0):return (u,s*(4.462+d),z) if not side else (s*(3.926+d),u,z)
            b.rod(rot(0,10.47),rot(0,10.47,.254),2.272,fern,40)
            b.rod(rot(0,10.47,.26),rot(0,10.47,.3),2.104,cream,40)
            for j in range(48):
                a=tau*j/48;r=1.746 if j%4==0 else 1.91
                b.rod(rot(r*cos(a),10.47+r*sin(a),.351),rot(1.99*cos(a),10.47+1.99*sin(a),.351),.047 if j%4==0 else .022,'copper')
            for a,h in ((2.535,1.099),(.533,1.669)):
                b.rod(rot(0,10.47,.4),rot(h*cos(a),10.47+h*sin(a),.4),.071,'deep_jade')
            b.ball(*rot(0,10.47,.44),.153,'brass',8,4)
            for q in (-1,1):
                b.beam(rot(q*3.745,8.12,.02),rot(q*2.26,6.04,.02),.196,.179,'wood')
                b.beam(rot(q*3.745,12.99,.04),rot(q*2.36,12.08,.04),.196,.179,'wood')
    for z,w,d,h,m in ((5.69,8.24,9.35,.26,'wood'),(7.45,8.07,9.15,.28,'wood'),(13.36,8.43,9.39,.38,'darkwood'),(13.74,9.17,10.36,.35,fern),(14.02,8.73,9.76,.17,'gold')):
        b.cube(0,0,z,w,d,h,m)
    for j in range(4):
        a=pi*j/2;A=[(r*4.51*cos(t),r*5.02*sin(t),z) for r,z in ((1.414,14.05),(.701,15.44),(.45,18.11),(.149,20.339)) for t in (a-pi/4,a+pi/4)]
        for k in range(0,6,2):
            b.face([A[k],A[k+1],A[k+3],A[k+2]],sea if j%2 else fern)
            b.rod(A[k],A[k+2],.079,'brass')
            for f in (.25,.50,.75):
                b.rod(Vector(A[k]).lerp(Vector(A[k+1]),f),Vector(A[k+2]).lerp(Vector(A[k+3]),f),.046,'copper')
    b.post(0,0,20.28,.58,.3,fern,8)
    b.post(0,0,20.45,.068,2.72,'brass')
    b.ball(0,0,20.68,.39,'gold')
    # Weathercock shaped like a folded paper envelope.
    b.cube(.932,0,22.25,1.762,.132,1.083,cream)
    for s in (-1,1):
        b.rod((.062,.09*s,22.761),(.93,.09*s,21.949),.057,'copper')
        b.rod((1.79,.09*s,22.761),(.93,.09*s,21.949),.057,'copper')
    b.rod((-1.9,0,21.35),(1.9,0,21.35),.061,'brass')
    b.face([(-2.27,0,21.35),(-1.47,0,21.68),(-1.47,0,21.02)],'brass')
    b.done()
    b=B(c,'Letter | front porter porch')
    for s in (-1,1):
        b.face([(0,-10.53,6.22),(s*4.74,-10.53,4.471),(s*4.74,-14.62,4.471),(0,-14.62,6.22)],fern)
        b.beam((0,-14.62,6.21),(s*4.74,-14.62,4.471),.165,.173,'brass')
        b.beam((s*3.713,-13.77,4.33),(s*3.713,-11.08,5.303),.14,.191,'wood')
        for i in range(1,6):
            b.rod((s*i*.774,-10.57,6.241-i*.282),(s*i*.774,-14.62,6.241-i*.282),.057,'brass')
    b.cube(0,-14.016,4.43,8.38,.25,.66,'deep_jade')
    b.done()
    _name(c,'Iris · half-timbered post and four-dial clock','赭红叠瓦、木桁架山墙、四面时钟与信封风向标，柜台内设分拣鸽巢、明信片长桌、压花工具和独立邮具。')

def _market(c):
    """Replacing three repeated parasols with a clinker store, a streamlined
    soda bar and a high-side loft with visible hoist, hook and hanging basket."""
    _drop(c,'Sorbet | striped awning','Sorbet | fabric fringe')
    # Public side lowered by 0.55m. Contents stay on their own counters.
    for o in c.objects:
        if o.name.startswith('Sorbet | counter slab'):o.location.z=1.491
        elif o.name.startswith('Sorbet | counter'):
            o.scale.z=.896/1.41;o.location.z=.973
        elif o.name.startswith('Sorbet | gelato jar'):
            h=(o.location.z-2.05)*2
            o.scale=(.596,.596,.657);o.location.z=1.561+.3285*h
        elif o.name.startswith('Sorbet | lid'):
            h=o.location.z-2.08
            o.scale=(.599,.599,.658);o.location.z=1.579+.657*h
        elif o.name.startswith('Sorbet | handpainted sign'):
            o.location.y=-318.557;o.location.z=4.882;o.data.size=1.01
    for j,x in enumerate((390,406,422)):
        col=(salmon,sea,fern)[j]
        b=B(c,'Pier shop | timberwork '+str(j+1),x,-323,roof=False)
        for i in range(23):
            xx=(i-11)*.427
            b.cube(xx,4.12,.988,.39,.076,.81,'lightwood' if i%3 else 'wood')
        b.cube(0,4.14,.631,10.08,.158,.142,'copper')
        b.cube(0,4.23,4.851,11.1,.341,1.091,col)
        for h in (4.288,5.425):b.cube(0,4.22,h,11.51,.449,.083,'brass')
        for s in (-1,1):
            for side in (-1,1):
                b.beam((s*5.46,3.78*side,3.556),(s*3.84,3.78*side,5.34),.186,.186,'wood')
                b.beam((s*5.46,3.78*side,3.782),(s*5.46,2.11*side,5.342),.165,.227,'wood')
                b.rod((s*4.6,3.91*side,4.038),(s*4.6,3.91*side,4.47),.038,'brass')
                b.ball(s*4.6,3.91*side,3.911,(.172,.172,.244),canary)
            # Slim boards form half-height side windbreaks; vendors enter aft.
            b.cube(5.46*s,1.37,1.056,.238,4.49,1.034,col)
            b.cube(5.46*s,1.37,1.613,.282,4.68,.119,'wood')
            for k in range(4):
                y=-.87+k*1.145
                b.post(5.46*s,y,1.647,.069,2.36,'wood',8)
                b.cube(5.46*s,y+.539,2.831,.049,1.064,2.23,opal)
            for h in (2.94,4.01):b.cube(5.46*s,1.37,h,.15,4.57,.106,'wood')
            b.cube(4.484*s,-3.14,1.066,1.68,1.11,1.078,'jade')
            b.cube(4.484*s,-3.14,1.653,1.768,1.20,.102,cream)
            # Oak shelves, bottles and scale sink.
            for h in (2.046,2.882,3.69):
                b.cube(3.73*s,-3.454,h,3.22,.524,.087,'wood')
                for u in range(8):
                    b.jar(s*(2.482+.367*u),-3.412,h+.044,.46+.056*(u%3),(bottle,caddy,marine,azure)[(u+j)%4])
            b.cube(5.46*s,0,5.381,.314,9.56,.286,'darkwood')
        for i in range(11):
            b.cube((i-5)*.349,-3.765,2.531,.338,.208,3.87,'wood')
        for i in range(4):
            b.rod((-.98,-3.568,1.129+i*.87),(.99,-3.568,1.129+i*.87),.068,'brass')
        b.done()
    b=B(c,'Pier | clinker gable',390,-323)
    for s in (-1,1):
        b.face([(0,-5.34,9.53),(s*6.59,-5.34,5.288),(s*6.59,5.63,5.288),(0,5.63,9.53)],salmon)
        for k in range(13):
            u=k*.53;v=9.646-.644*u
            b.beam((s*u,-5.4,v),(s*u,5.69,v),.562,.167,clay if k%2 else salmon)
        y=s*4.291
        b.face([(-5.95,y,5.38),(5.95,y,5.38),(0,y,9.43)],plaster)
        for f in (-1,1):
            b.beam((0,y+.11*s,5.53),(f*3.44,y+.11*s,7.13),.183,.206,'wood')
            b.beam((0,5.63*s,9.72),(6.67*f,5.63*s,5.357),.24,.234,'darkwood')
        b.rod((0,y+.207*s,7.426),(0,y+.36*s,7.426),.891,fern,24)
        b.hoop(0,y+.37*s,7.426,.86,.094,'brass','Y')
        b.rod((0,y+.451*s,6.652),(0,y+.451*s,8.21),.058,cream)
        b.rod((-.79,y+.451*s,7.426),(.79,y+.451*s,7.426),.058,cream)
    b.cube(0,.09,9.723,.35,11.72,.33,'brass')
    b.done()
    b=B(c,'Pier | deco citrus pavilion',406,-323)
    for i in range(4):
        w=6.54-.151*i;d=5.267-i*.192;z=5.391+i*.272
        def rim(j,h):
            a=tau*j/60
            return (w*math.copysign(abs(cos(a))**.42,cos(a)),d*math.copysign(abs(sin(a))**.42,sin(a)),h)
        ring=[rim(j,z) for j in range(60)]
        b.face(ring,cream if i%2 else sea)
        b.liner(ring,.093,cream if i%2 else sea,7,True)
        b.strip([rim(j,z) for j in range(61)],[rim(j,z+.266) for j in range(61)],sea if i%2 else cream)
    b.face([rim(j,z+.266) for j in range(60)],cream)
    b.stack(0,0,6.394,[(0,2.258),(.31,2.393),(.468,2.356),(.759,1.925),(3.23,2.212),(3.46,2.464),(3.612,2.478)],azure,32,False)
    b.stack(0,0,6.734,[(0,1.893),(2.156,2.085),(2.42,2.098)],'peach',32)
    for k in range(12):
        a=k*tau/12
        b.rod((1.96*cos(a),1.96*sin(a),7.1),(2.249*cos(a),2.249*sin(a),9.864),.051,'brass')
        b.ball(1.39*cos(a),1.39*sin(a),9.46+.158*(k%3),(.45,.45,.278),cream,8,4)
    b.liner([(-.51,0,9.07),(-1.19,0,11.41),(-2.92,0,12.45)],.17,salmon,12)
    b.hoop(1.48,.22,10.28,1.034,.143,'gold','Y')
    b.rod((1.48,.092,10.28),(1.48,.32,10.28),.965,'peach',28)
    for i in range(8):
        a=i*tau/8
        b.rod((1.48,.053,10.28),(1.48+.921*cos(a),.053,10.28+.921*sin(a)),.049,cream)
    b.done()
    b=B(c,'Pier | lifted sail loft',422,-323)
    def loft(u):return 9.12-.261*(u+6.67)
    for i in range(24):
        u=-6.67+i*.555
        b.face([(u,-5.23,loft(u)),(u+.555,-5.23,loft(u+.555)),(u+.555,5.17,loft(u+.555)),(u,5.17,loft(u))],tin if i%4 else sea)
        b.rod((u,-5.23,loft(u)),(u,5.18,loft(u)),.079,fern)
    for s in (-1,1):
        y=4.025*s
        for k in range(21):
            x=(k-10)*.537;h=loft(x)-5.377
            b.cube(x,y,5.377+h/2,.526,.228,h,'lightwood' if k%3 else 'wood')
        b.beam((-6.659,y,loft(-6.659)),(6.676,y,loft(6.676)),.425,.319,'darkwood')
        b.cube(0,y,5.462,11.694,.378,.251,'darkwood')
        b.beam((-5.48,y+s*.17,5.462),(-.081,y+s*.17,loft(0)),.23,.238,fern)
        b.beam((-5.48,y+s*.17,loft(-5.486)),(-.081,y+s*.17,5.462),.226,.24,fern)
        x=5.47*s
        b.cube(x,0,5.399+(loft(x)-5.399)/2,.227,8.242,loft(x)-5.399,'wood')
    b.cube(-3.1,3.95,7.576,.275,5.971,.301,'darkwood')
    b.beam((-3.1,4.16,6.109),(-3.1,6.078,7.44),.174,.226,'copper')
    b.rod((-3.422,6.581,7.309),(-2.785,6.581,7.309),.343,'brass',18)
    b.rod((-3.12,6.902,7.313),(-3.12,6.902,5.548),.052,'wood')
    for s in (-1,1):
        b.rod((-3.12,6.902,5.566),(-3.12+s*.657,6.902,4.956),.055,'wood')
    b.cube(-3.12,6.902,4.66,1.41,.92,.651,'lightwood')
    for i in range(3):b.cube(-3.12,6.902,4.394+.26*i,1.52,1.04,.093,'wood')
    b.done()
    _name(c,'Breakwater · three trades on a pier','三座开放柜铺分设渔港木山墙、流线汽水杯亭与绞盘斜顶货栈。保留前场步行带和外摆，备料架、罐盖与交易面按柜台高度重排。')

def build():
    _remove.clear();_repeat.clear()
    path=Path(__file__).resolve().parent/'textures'/'texture-index.json'
    if path.exists():_repeat.update({k:v['repeat_m'] for k,v in json.loads(path.read_text()).items()})
    _palette()
    for key,fn in zip(REVISED,(_tide,_market,_morpho,_essence,_post)):
        c=bpy.data.collections.get('asset__'+key)
        if c is None or c.get(_FLAG):continue
        fn(c)
    if _remove:
        bpy.data.batch_remove(ids=tuple(_remove));_remove.clear()
