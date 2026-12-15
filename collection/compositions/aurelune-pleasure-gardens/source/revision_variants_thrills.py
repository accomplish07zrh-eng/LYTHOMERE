"""Six in-place shell alternatives, authored at the original anchors.
Apply to a copy of the assembled scene. No replacement collections or rides.
Remove roof using ROOF_ as before; all floor plans, thresholds and rigs survive.
"""
from zone_island_north import _Kit,V,X,Y,Z,T,_e,_f,_wing
from park_common import bpy,mat,label,M
from math import pi,sin,cos,sqrt

SHOTS={
'cloud-orison':((619,62,29),(580,132,13),28),
'cloud-foundry':((618,145,28),(580,209,13),30),
'cloud-rime':((806,49,37),(757,130,13),29),
'cloud-spectrum':((696,166,24),(664,212,19),23),
'cloud-swallow':((670,103,17),(646,75,8),24),
'ridge-aid':((412,149,13),(390,186,6.5),33)}
def _drop(c,fn):
    for o in list(c.objects):
        if fn(o.name):
            if len(o.users_collection)==1:bpy.data.objects.remove(o,do_unlink=True)
            else:c.objects.unlink(o)
def _paint(c,prefix,changes):
    for o in c.objects:
        if o.type!='MESH' or not o.name.startswith(prefix):continue
        key=o.name.split(' / ')[1]
        if key in changes:
            m=changes[key];o.data.materials[0]=M(m) if isinstance(m,str) else m
def _clear(c,brand,extras=()):
    gone=('marquee canopy','marquee gilt','enamel logo','column','emblem ray','enamel emblem','pearl','entry lamps','pilaster flute','lintel band')+extras
    _drop(c,lambda n:n.startswith(brand+' | marquee') or (n.startswith(brand+' | exterior / ') and n.split(' / ')[1] in gone))

def _orison(c):
    # A long-range flying wing. The section tapers to the tips; the dark
    # leading-edge belt and the elliptical inlet are separate hulls.
    ice=mat('flight_ceramic','#DFE8E9',.26,.31)
    ink=mat('flight_graphite','#263853',.48,.31)
    trim=mat('flight_ion','#97EDF4',.2,.26,1.03)
    grey=mat('flight_alloy','#778CA3',.53,.27)
    _clear(c,'O R I S O N',('storefront mullion','storefront belt'))
    _paint(c,'O R I S O N | exterior',{'front plinth':grey,'front transom':ink,'front piers':ink,'portal over':ink,'buttress':grey,'cornice':ice,'side crown':ink,'side lights':ink,'storefront':ink})
    _drop(c,lambda n:n.startswith('ROOF_Orison_Conch'))
    b=_Kit(c,'ROOF_Orison_Airfoil')
    def q(i,j):
        t=i/16-1;f=j/16;lift=max(0,1-t*t)**.69
        return V(580+t*31.45,112.05+54.01*f-(1-f)*9.14*lift**2,
                 20.78+lift*(2.2+10.5*sin(pi*(.125+.82*f))**2)+.74*sin(pi*f))
    for i in range(32):
        for j in range(16):
            tone=ink if j in (1,2) else (grey if i in (4,5,12,19,26,27) else ice)
            b.facet('swept ceramic plates',tone,[q(i,j),q(i+1,j),q(i+1,j+1),q(i,j+1)],.36)
        for j in (0,16):
            a=q(i,j);d=q(i+1,j);u=V(a.x,a.y,20.36);v=V(d.x,d.y,20.36)
            b.slab('blue brow',ink,([u,v,d,a] if not j else [v,u,a,d]),.17)
            if not j:b.facet('prow soffit',grey,[u,v,V(v.x,113,20.36),V(u.x,113,20.36)],.18)
        if i%2==0:
            b.rail('composite stringer',[q(i,j)+Z*.086 for j in range(17)],.118,grey)
    for i in (0,32):
        for j in range(16):
            a=q(i,j);d=q(i,j+1)
            b.slab('fascia',grey,[V(a.x,a.y,20.26),V(d.x,d.y,20.26),d,a],.28)
    for j in (0,1,3,16):
        b.rail('running lights',[q(i,j)+Z*.074 for i in range(33)],.17,trim if j in (0,3) else grey)
    b.bake()
    b=_Kit(c,'Orison | nacelle')
    for k in range(3):
        # The lower portion of the ovoid is open at grade.
        arc=[V(580+(8.63+.86*k)*cos(i*pi/48),105.97+k*2.75,.20+(11.26+1.6*k)*sin(i*pi/48)) for i in range(49)]
        b.rail('intake lip',arc,.43,ice,9)
        b.rail('luminous reveal',[p-Y*.418 for p in arc],.082,trim)
        if k:
            for i in range(48):b.slab('wind tunnel',ink if i%3!=2 else grey,[prev[i],prev[i+1],arc[i+1],arc[i]],.124)
        prev=arc
    for s in (-1,1):
        for j in range(9):
            x=580+s*(10.96+2.19*j)
            a=V(x,112.34,1.04);d=V(x+s*(.2+2.52*(1-j/9)),112.26,18.71)
            b.slab('air brakes',ice,[a,d,d-Y*2.18-Z*(6.91-.51*j),a-Y*(.61+j*.109)+Z*2.05],.38)
            b.bar('fin tracers',a-Y*(.61+j*.109)+Z*2.05,d-Y*2.18-Z*(6.91-.51*j),.063,trim)
        for j in range(8):
            a=V(580+s*30.62,114.2+j*6.47,1.77)
            # Lift the terminal pair over the west hornbeam, keeping their lintels.
            h=6.88 if s<0 and j>=6 else 0
            b.slab('fuselage vents',grey,[a+Z*h,a+Y*4.86+Z*(2.08+h*.79),a+Y*5.61+Z*16.48,a+X*s*1.14+Z*10.36],.18)
    b.box('wordmark keel',(580,111.53,17.64),(19.1,.78,3.31),ink)
    label('Orison | wordmark','O R I S O N',(580,111.076,17.67),2.28,trim,c)
    b.bake()

def _rime(c):
    frost=mat('blue_firn','#CAE4ED',.18,.3)
    berg=mat('ice_pelagic','#56849F',.32,.25)
    blue=mat('ice_shade','#354C76',.24,.31)
    edge=mat('ice_edge','#F0F6FF',.06,.39)
    _clear(c,'R I M E',('storefront belt',))
    _paint(c,'R I M E | exterior',{'front plinth':blue,'front transom':frost,'front piers':frost,'portal over':berg,'buttress':frost,'cornice':blue,'side crown':frost,'side lights':berg})
    _drop(c,lambda n:n.startswith('ROOF_Rime_Crystal'))
    b=_Kit(c,'ROOF_Rime_Seracs')
    # Varying ridge widths and alternating triangulation break the barrel.
    xs=[-42.1,-34.6,-20.2,-12.9,-3.1,14.5,19,34,42.1]
    hs=[0,6.2,1,9.7,3.19,13.3,2.2,6.1,0]
    def q(i,j):
        t=j/6
        return V(757+xs[i]+(1.72*sin(pi*t)*(-1)**i if i not in (0,8) else 0),
                 111.43+55.14*t,14.97+hs[i]*(.86+.17*sin(pi*t)+.13*cos(pi*t+i))+(2.7+(i%2))*sin(pi*t))
    for i in range(8):
        for j in range(6):
            p=q(i,j);a=q(i+1,j);d=q(i+1,j+1);w=q(i,j+1)
            if (i+j)%2:p,a,d,w=a,d,w,p
            b.facet('broken ice',frost if i%2 else berg,[p,a,d],.278)
            b.facet('split faces',edge if i%2 else frost,[p,d,w],.278)
            b.bar('folds',p,d,.101,edge)
        for j in (0,6):
            a=q(i,j);d=q(i+1,j);u=V(a.x,a.y,14.41);v=V(d.x,d.y,14.41)
            b.slab('clerestory',berg if i%2 else blue,[u,v,d,a] if not j else [v,u,a,d],.33)
            for k in range(1,6):b.bar('truss teeth',u.lerp(v,k/6)-Y*.09,a.lerp(d,k/6)-Y*.09,.074,edge)
        if i%2:
            b.rail('ridge caps',[q(i,j) for j in range(7)],.246,edge)
    for i in (0,8):
        for j in range(6):
            p=q(i,j);a=q(i,j+1)
            b.slab('flank',blue,[V(p.x,p.y,14.41),V(a.x,a.y,14.41),a,p],.18)
    for j in (0,6):b.rail('cornice',[q(i,j) for i in range(9)],.293,edge)
    b.bake()
    b=_Kit(c,'Rime | glacier')
    for s in (-1,1):
        for j in range(5):
            x=757+s*(7.35+j*7.25)
            a=V(x,110.95,.26);d=a+X*s*3.64+Z*14.38
            b.slab('crystalline braces',edge,[a-X*.55,a+X*.55,d+X*.32,d-X*.32],.77)
            b.bar('back stays',a,d-X*s*6.04,.169,berg)
            b.bar('bracket',a+Z*2.51+X*s*.61,V(x,112.64,2.38),.24,blue)
        p=V(757+s*5.78,111.91,6.39);q=V(757+s*8.13,106.67,4.96)
        h=V(757,105.93,9.62);u=V(757,112.68,8.43)
        b.facet('snowfold',frost,[p,q,h] if s<0 else [p,h,q],.24)
        b.facet('snowfold',edge,[p,h,u] if s<0 else [p,u,h],.22)
        b.bar('rake',q,h,.165,edge)
        b.bar('tension rod',q,V(757+s*7.31,112.22,12.86),.096,blue)
    b.box('badge',(757,111.53,11.31),(11.06,.82,3.81),blue)
    label('Rime | front','R I M E',(757,111.07,11.32),2.42,edge,c)
    b.bake()

def _foundry(c):
    brick=mat('kiln_terracotta','#954E3C',.03,.81)
    dark=mat('kiln_cast_iron','#393C3C',.46,.44)
    hot=mat('kiln_opal','#E5B979',.08,.48,.36)
    _clear(c,'F O U N D R Y',('storefront mullion','storefront belt'))
    _paint(c,'F O U N D R Y | exterior',{'front plinth':brick,'front transom':brick,'front piers':brick,'portal over':brick,'buttress':brick,'cornice':dark,'side crown':brick,'side lights':dark,'mullion':dark})
    b=_Kit(c,'Foundry | Romanesque castings')
    # Fanlight with radiating cast-iron spokes, tapered voussoirs and lintel key.
    for s in (-1,1):
        for k in range(5):
            x=580+s*(4.84+(k+.5)*5.032);q=V(x,193.58,7.68)
            b.bar('fan glass',q+Y*.05,q+Y*.21,2.07,dark,24)
            for j in range(11):
                a=pi*(j+.025)/11;t=pi*(j+.975)/11
                b.slab('voussoirs',('terra','copper',brick)[j%3],
                    [q+(X*cos(v)+Z*sin(v))*r-Y*.12 for v,r in ((a,2.04),(a,2.47),(t,2.47),(t,2.04))],.42)
            for j in range(7):
                a=pi*j/6
                b.bar('fan bars',q,q+2.09*(X*cos(a)+Z*sin(a)),.061,'copper')
            for j in range(-2,3):
                b.box('window grids',(x+j*.744,193.69,4.66),(.11,.49,5.93),dark)
            for z in (1.77,3.71,5.7,7.68):
                b.box('girders',(x,193.66,z),(4.58,.51,.16),dark)
        for j in range(9):
            y=194+j*5.5
            for z in (2.11,8.34,10.31,12.85):
                b.box('stone bonds',(580+s*29.89,y,z),(1.03,.91,.28),'sandstone')
        b.box('door jamb',(580+s*5.21,193.12,5.29),(.78,1.79,10.14),dark)
        for z in (1.21,4.08,7.41,9.82):
            b.box('column cuff',(580+s*5.21,193.14,z),(1.06,2.11,.19),'copper')
    b.box('sign girder',(580,192.27,8.44),(11.96,.99,2.12),dark)
    label('Foundry | gate','F O U N D R Y',(580,191.754,8.48),1.38,hot,c)
    for i in range(13):
        a=574.75+i*.875
        b.bar('rivet',(a,191.69,7.62),(a,191.76,7.62),.072,'brass')
    b.bake()
    b=_Kit(c,'ROOF_Foundry_Clockhouse')
    p=V(569.04,197.49)
    b.box('belfry',p+Z*20.04,(8.54,8.37,12.95),brick)
    for z,l in ((18.02,9.04),(25.67,9.08),(26.48,9.61)):
        b.box('corbel',p+Z*z,(l,l,.41),'sandstone')
    for i in range(4):
        v=_e(i*pi/2);u=_f(i*pi/2);q=p+v*4.31+Z*21.93
        b.bar('opal face',q-v*.21,q+v*.17,2.84,hot,40)
        b.arc('chapter ring',q+v*.17,2.94,dark,.203,n=48,u=u,v=Z)
        for k in range(12):
            n=u*cos(T*k/12)+Z*sin(T*k/12)
            b.bar('hour bolts',q+v*.197+n*2.23,q+v*.197+n*2.63,.096,dark)
        for a,r in ((1.06,2.19),(2.49,1.43)):
            b.bar('hands',q+v*.296,q+v*.296+(Z*sin(a)+u*cos(a))*r,.14,dark)
        b.bar('winding spindle',q+v*.23,q+v*.51,.23,'copper')
    for j in range(4):
        v=_e(j*pi/2);u=_f(j*pi/2)
        b.facet('steep cap','copper',[p+v*4.87-u*4.87+Z*26.79,p+v*4.87+u*4.87+Z*26.79,p+Z*32.42],.24)
    b.bar('weather spike',p+Z*32.13,p+Z*34.21,.17,'brass',9,.06)
    b.bake()

def _spectrum(c):
    dusk=mat('spectrum_dusk','#474364',.32,.32)
    iris=mat('spectrum_iris','#726789',.25,.36)
    opal=mat('spectrum_opal','#D7D0F6',.13,.29,.42)
    _drop(c,lambda n:n.startswith('ROOF_Spectrum_Dome / cupola'))
    for o in c.objects:
        if o.name.startswith('ROOF_Spectrum_Dome / crown facets'):
            m=o.name.split(' / ')[-1]
            o.data.materials[0]={'jade':dusk,'teal':iris,'glass':M('navy'),'mint':M('lavender')}[m]
    b=_Kit(c,'ROOF_Spectrum_Heliostat')
    p=V(664,216);q=p+Z*36.83
    b.tier('bezel',p,[(3.42,3.14,26.79,27.68,'brass'),(3.06,2.52,27.66,29.73,dusk),
             (2.65,2.18,29.67,30.27,'gold'),(1.06,.85,30.12,34.16,'brass')],32)
    b.orb('luminous sun',q,2.83,opal,32,16)
    for j in range(4):
        a=.412+j*.778;u=_e(a);v=(_f(a)*cos(.19+.39*j)+Z*sin(.19+.39*j)).normalized()
        r=5.48+j*.52
        b.arc('ecliptic',q,r,'brass' if j!=1 else opal,.157,n=64,u=u,v=v)
        for s in (-1,1):b.bar('radial pivots',q+u*s*2.66,q+u*s*r,.086,'brass')
        for i in range(48):
            t=i*T/48;n=u*cos(t)+v*sin(t)
            b.bar('engraved scale',q+n*(r-.066),q+n*(r+(.56 if i%4==0 else .267)),.053,'gold',6)
        b.orb('planet',q+(u*cos(j*1.73+.91)+v*sin(j*1.73+.91))*r,.745,('coral','copper','mint','lavender')[j],16,8)
    for s in (-1,1):
        a=p+X*s*10.79+Z*25.22
        b.bar('bearings',a,q+X*s*5.72,.26,'copper',12,.161)
        b.orb('articulation',q+X*s*5.72,.41,'gold',10,6)
    b.bar('polar axis',q-X*5.74,q+X*5.74,.134,'gold')
    b.bake()
    b=_Kit(c,'Spectrum | prism breaks')
    tones=[mat('spectrum_band_'+str(i),color,.2,.25,.19) for i,color in enumerate(('#C27D82','#DFAD6E','#DFCD87','#75BDA0','#689BAB','#666699','#AA8FAB'))]
    for s in (-1,1):
        for j in range(7):
            a=-pi/2+s*(.329+.156*j);u=_e(a);v=_f(a)
            w=p+u*23.43+Z*1.84
            q=w+Z*(7.59+.47*j)
            b.slab('crystal',tones[j],[w-v*.567,w+v*.567,q+u*(1.1+.18*j)+v*.22,q-v*.39],.19)
            b.bar('pin',q+u*(1.1+.18*j)+v*.22,w-v*.567,.062,'brass')
            b.bar('mount',w-u*.79,w,.146,'copper')
            b.bar('mount',q-u*.88,q,.131,'copper')
    b.bake()

def _swallow(c):
    ochre=mat('swallow_saffron','#E09C51',.03,.66)
    silk=mat('swallow_vermilion','#B34C40',.05,.59)
    paper=mat('swallow_mulberry','#EAD5A9',.03,.77)
    plum=mat('swallow_crimson','#7C3849',.07,.55)
    for o in c.objects:
        if o.name.startswith('ROOF_Swallow_Folds / moth wings'):
            m=o.name.split(' / ')[-1]
            o.data.materials[0]={'jade':silk,'teal':ochre,'glass':plum,'mint':paper,
                'roof':plum,'cream':paper,'coral':silk}[m]
    # Two upswept bamboo kite leaves sit on the original pleated frame.
    # The cable route still runs far above (cabin floors above 28 m).
    b=_Kit(c,'ROOF_Swallow_LiftedFeathers')
    p=V(641.62,73.33,13.47)
    for s in (-1,1):
        def pt(t,f):
            tip=12.08 if s<0 else 17.23
            return p+V(s*tip*t,2.11*t+(f-.43)*(4.41+6.53*sin(pi*t))*(1-t**3),
                       .19-1.77*sin(pi*t)+t*t*(5.17+s*.86)+1.29*sin(pi*f)*(1-t*t))
        for i in range(10):
            for j in range(4):
                a=pt(i/10,j/4);d=pt((i+1)/10,j/4);u=pt((i+1)/10,(j+1)/4);v=pt(i/10,(j+1)/4)
                pts=[a,d,v] if i==9 else [a,d,u,v]
                b.facet('hand tinted silk',(plum,silk,paper,ochre)[(j+int(i in (2,8)))%4],pts if s>0 else pts[::-1],.088)
            b.rail('splints',[pt(i/10,k/4)+Z*.056 for k in range(5)],.076,'lightwood')
            if i in (3,6,8):
                aa=pt(i/10,.5)
                # Terminate each strut on a particular existing radial fold,
                # rather than an estimated vertical timber length.
                j0=19 if s<0 else 1;ang=T*j0/40
                reach=1.139+.046*sin(5*ang+.74)
                q0=V(644+(12.87*cos(ang)+1.91*cos(2*ang)+1.91)*reach,
                      75.2+(11.73*sin(ang)+1.18*sin(2*ang))*reach,
                      7.11+1.21*cos(ang+.32)+.66*sin(3*ang+.4)+.37)
                f={3:.61,6:.257,8:0}[i]
                mount=q0.lerp(V(641.62,73.33,13.69),f)+Z*(-.391*sin(pi*f)+.32*f*sin(2*ang))
                b.bar('kingpost',mount,aa,.125,'wood')
                b.orb('bindings',mount,.215,'copper')
        for j in (0,2,4):
            b.rail('lacquer rib',[pt(i/10,j/4)+Z*.112 for i in range(11)],.093,'gold')
        a=pt(1,0);prev=None
        for i in range(16):
            t=i/15;n=a+V(s*1.01*sin(t*7),-4.58*t+.42*sin(t*9),-5.52*t-.57*sin(pi*t))
            v=X*(.194+.077*sin(4*t))+Y*.11
            if prev:b.slab('ribbons',silk if i%5!=0 else ochre,[prev[0],prev[1],n+v,n-v],.052)
            prev=n-v,n+v
        b.orb('knot',a,.234,'copper')
    b.bake()

def _aid(c):
    porcelain=mat('aid_porcelain','#F5F4E9',.08,.35)
    pool=mat('aid_seafoam','#69A89F',.19,.38)
    _drop(c,lambda n:n.startswith('ROOF_Infirmary') or (n.startswith('Ridge House / ') and n.split(' / ')[1] in ('awning','valance','awning bracket')))
    _paint(c,'Ridge House / ',{'porch column':porcelain,'terrace column':pool,'column shoe':pool,'name':pool,'muntins':porcelain,'eave beam':pool})
    b=_Kit(c,'ROOF_Infirmary_Lantern')
    # A daylight lantern above the treatment rooms. Deep white brise-soleil
    # echo the privacy screens, with a stepped corner over reception.
    def slab(x,y,w,d,r,z,t,m):
        outline=[]
        for i,(a,b0) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            for j in range(9):outline.append(V(x+(w/2-r)*a+r*cos((i+j/8)*pi/2),y+(d/2-r)*b0+r*sin((i+j/8)*pi/2),z))
        b.facet('rolled eaves',m,outline,t)
    slab(390,186.31,36.16,22.04,1.94,8.12,.66,porcelain)
    slab(390,186.31,35.77,21.66,1.79,8.31,.223,pool)
    slab(386.64,188.28,24.92,12.29,2.16,11.31,3.18,'glass')
    slab(386.64,188.28,26.69,13.85,2.63,11.58,.46,porcelain)
    slab(386.64,188.28,24.18,11.81,2.16,11.72,.18,pool)
    for i in range(16):
        x=376.45+i*1.35
        for s in (-1,1):
            b.box('sun fin',(x,188.28+s*6.14,9.74),(.143,.87,3.01),porcelain,_e(.26),_f(.26))
    for i in range(6):
        q=V(382.55+i*1.64,188.66,11.84)
        b.box('northlight',q,(1.55,6.48,.34),'navy')
        for s in (-1,1):b.box('glazing bar',q+X*s*.764+Z*.135,(.066,6.62,.13),porcelain)
    q=V(402.96,183.12)
    b.tier('beacon',q,[(2.75,2.75,8.23,8.89,porcelain),(2.54,2.54,8.86,12.14,pool),(2.78,2.78,12.09,12.48,porcelain)],36)
    for i in range(4):
        u=_e(i*pi/2);v=_f(i*pi/2)
        for w,h,z in ((2.18,.65,10.49),(.65,.77,11.2),(.65,.77,9.78)):
            b.box('first aid',q+u*2.54+Z*z,(.15,w,h),porcelain,u,v)
    b.bake()
    b=_Kit(c,'Aid | daylight shelves')
    # The name sits on the lip of the sunshade, not in its shadow.
    _drop(c,lambda n:n.startswith('Infirmary | name'))
    b.box('name rail',(390,175.18,5.53),(17.21,.25,1.18),pool)
    label('Aid | reception','F I R S T   A I D    /   I N F O',(390,175.027,5.53),1.01,porcelain,c)
    for i in range(6):
        x=373+i*34/6
        for j in range(4):
            b.box('shade',(x+2.84,175.49+j*.63,5.98+j*.053),(5.61,.59,.167),porcelain)
        b.bar('suspension',(x,175.4,6.02),(x,177.67,7.56),.077,pool)
    b.bar('outer edge',(373,175.26,5.97),(407,175.26,5.97),.12,pool)
    b.bake()

def build():
    for key,fn,description in (
        ('cloud-orison',_orison,'飞翼曲面、深蓝进气口及侧向导流鳍'),
        ('cloud-rime',_rime,'三角冰裂折脊、白色斜撑及悬挑雪檐'),
        ('cloud-foundry',_foundry,'红砖券窗、铸铁格扇与四面钟楼'),
        ('cloud-spectrum',_spectrum,'光谱棱片、靛紫穹顶及黄道浑仪'),
        ('cloud-swallow',_swallow,'手染绢面燕翼、竹篾拱肋与双尾飘带'),
        ('ridge-aid',_aid,'弧角退台、候诊遮阳格栅及日光高窗')):
        c=bpy.data.collections.get('asset__'+key)
        if not c or c.get('shell_variant'):continue
        fn(c)
        c['shell_variant']=description
        c['exterior_xyz']=list(SHOTS[key][0]);c['exterior_look']=list(SHOTS[key][1]);c['exterior_lens']=SHOTS[key][2]
