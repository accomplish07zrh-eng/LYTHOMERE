"""Revision only: five local crafts in the mountain square and five unlike merchants.

Run after zone_fantasy, fantasy_detail and zone_island_south. Original sources and
original .blend are left intact. Alter the named static collections IN THIS SCENE.
All measurements are metres. None of the scenery is generated from bitmaps.
"""
from park_common import *
from zone_fantasy import Work,point,seq,TAU
from math import radians,sqrt,atan2
import bmesh

def _drop(c,o):
    # Deliberately restricted to private, nonanimated, nonparented shop components.
    if len(o.users_collection)!=1 or o.users_collection[0]!=c or o.parent or o.animation_data:
        raise RuntimeError('Unsafe replacement: '+o.name)
    bpy.data.objects.remove(o,do_unlink=True)

def _ring(o,x,y,z,rad,wire,m,n=36):
    o.line([(x+rad*cos(t),y,z+rad*sin(t)) for t in seq(n)],wire,m,7,True)

def _arch(o,x,y,z,r,m='cream',w=.13,k=18):
    o.line([(x+r*cos(pi*i/k),y,z+r*sin(pi*i/k)) for i in range(k+1)],w,m,7)

def _fan(o,x,y,z,r,m,wire=.035):
    for j in range(1,8):
        a=pi*j/8
        o.rod((x,y,z),(x+r*cos(a),y,z+r*sin(a)),wire,m,6)

def _sign(c,text,x,y,h,size,co='cream'):
    label('Highland • carved lettering',text,(x,y,h),size,co,c)

def _vessel(o,x,y,z,r,h,m='cream'):
    o.lathe(x,y,[(.001,z),(.82*r,z),(r,z+.16*h),(.93*r,z+.68*h),(.58*r,z+.84*h),
                 (.6*r,z+.97*h),(.7*r,z+h),(.5*r,z+h),(.42*r,z+.84*h)],m,16)
    o.band(x,y,z+.63*h,r*.982,r*.08,.06*h,'brass',16)

def _roundpane(o,x,y,z,r,col='light'):
    o.rod((x,y-.03,z),(x,y+.04,z),r,col,36)
    _ring(o,x,y-.11,z,r+.034,.086,'darkwood')
    _ring(o,x,y-.117,z,.79*r,.039,'brass')
    for t in seq(8):
        o.rod((x,y-.12,z),(x+r*cos(t),y-.12,z+r*sin(t)),.035,'darkwood')

def _loft(c,i,x,y):
    """Architectural shell; southern front is open, no concealed box behind the entry."""
    o=Work(c,'Folk trades • '+['','hoist guild','dairy','choir','copper works','florist'][i],x,y)
    q=Work(c,'ROOF_Folk trades • '+str(i),x,y)
    u=Work(c,'Trades • workshop furnishings '+str(i),x,y)
    a=[0,5.86,6.26,6.01,5.64,6.09][i]
    d=[0,5.37,5.26,5.74,5.33,5.35][i]
    h=[0,8.37,4.83,3.31,6.05,7.24][i]
    plaster=['','terra','ivory','stone','sandstone','cream'][i]
    m=['','deep_jade','wood','navy','copper','jade'][i]
    o.block(0,0,.238,2*a+.46,2*d+.55,.11,'stone')
    o.block(0,0,.303,2*a-.17,2*d-.16,.028,'lightwood')
    o.block(0,d-.114,(h+.292)/2,2*a,.228,h-.292,plaster)
    for s in (-1,1):
        # Real side apertures between piers. Panes are lit, not transparent cards.
        X=s*(a-.12)
        o.block(X,0,.73,.238,2*d,.96,'stone')
        o.block(X,0,(h+2.97)/2,.239,2*d,h-2.97,plaster)
        for n in range(4):
            v=-d+(n+.5)*d/2
            o.block(X,v,2.09,.119,d/2,1.78,'light' if (i+n)%3 else 'glass')
            o.block(X+s*.062,v,2.14,.12,d/2,.076,m)
            for k in (-1,0,1):
                o.block(X+s*.072,v+k*.448,2.09,.116,.058,1.78,m)
            for k in (-1,1):o.block(X,v+k*d*.25,2.09,.25,.39,1.79,plaster)
            o.block(X+s*.11,v,1.162,.321,d*.5-.12,.097,'cream')
        for j in range(5):
            o.block(s*a,-d+j*.5*d,(h+.19)*.5,.22,.27,h-.19,'darkwood')
        # Counter and shelving to either side of a central public aisle.
        if i!=3:
            u.block(s*(a-1.58),.45,.814,1.15,5.48,.996,'darkwood')
            u.block(s*(a-1.58),.45,1.334,1.298,5.64,.112,'lightwood')
            for j in range(6):
                v=-1.61+j*.808;U=s*(a-1.58)
                if i==1:
                    u.block(U,v,1.56,.55,.524,.34,'wood')
                    u.block(U,v,1.761,.586,.546,.073,'brass')
                    u.block(U,v,1.79,.08,.568,.053,'darkwood')
                elif i==2:
                    for k in range(1+j%3):
                        u.rod((U,v,1.391+.148*k),(U,v,1.535+.148*k),.362,'gold' if k%2 else 'peach',18)
                        u.band(U,v,1.445+.148*k,.367,.019,.023,'cream',18)
                elif i==4:
                    _vessel(u,U,v,1.39,.276,.465+.077*(j%3),'copper')
                    _ring(u,U+s*.282,v,1.614,.124,.024,'brass',12)
                else:
                    _vessel(u,U,v,1.392,.28,.46,'terra')
                    for t in seq(5):
                        V=(U+.21*cos(t),v+.21*sin(t),2.061+.21*sin(3*t))
                        u.rod((U,v,1.713),V,.021,'leaf',5)
                        u.orb(*V,.128,.116,.13,'flower' if j%2 else 'peach',7,4)
    o.block(0,-d,h-.088,a*2+.33,.384,.246,'darkwood')
    # Contrasting construction systems, not different colours over a single gable.
    if i==1:
        # Tapered brick step-gable with a hoist and a deep doorway.
        for s in (-1,1):
            o.block(s*(a+1.63)/2,-d,2.231,a-1.63,.332,3.87,'terra')
            o.block(s*3.76,-d-.188,2.14,2.78,.101,2.62,'light')
            for k in range(5):o.block(s*3.76+.657*(k-2),-d-.266,2.14,.068,.098,2.66,'darkwood')
            for k in (-1,0,1):o.block(s*3.76,-d-.277,2.19+1.28*k,2.86,.147,.094,'cream')
            o.block(s*1.65,-d-.149,2.24,.29,.384,3.88,'sandstone')
        o.block(0,-d,6.247,2*a,.363,4.17,'terra')
        o.block(0,-d-.15,4.18,2*a+.25,.46,.326,'cream')
        o.block(0,-d-.253,3.711,3.12,.336,.636,'darkwood')
        _sign(c,'JOINERS',x,y-d-.429,3.735,.413)
        for j in (-1,0,1):
            U=j*3.67
            o.block(U,-d-.225,6.333,2.25,.125,2.73,'navy' if j==0 else 'light')
            for k in (-1,0,1):
                o.block(U+k*1.133,-d-.326,6.333,.127,.175,2.761,'cream')
                o.block(U,-d-.334,6.333+k*1.36,2.451,.165,.125,'cream')
            for k in (-1,1):o.block(U+k*.535,-d-.33,6.333,.061,.125,2.75,'wood')
        for j in range(6):
            w=2*a+.19-j*1.811;z=h+j*.944
            q.block(0,-d-.082,z+.455,w,.632,.973,'terra')
            q.block(0,-d-.117,z+.951,w+.19,.798,.127,'limestone')
            for s in (-1,1):q.block(s*(w*.5-.239),-d-.396,z+.39,.49,.088,.249,'sandstone')
        q.extrude([(-a,h),(a,h),(0,h+5.12)],-d+.13,d+.19,'deep_jade')
        _roundpane(q,0,-d-.46,10.51,1.19)
        q.block(0,-d-1.21,12.434,.231,2.67,.28,'wood')
        q.rod((0,-d-.461,11.72),(0,-d-2.33,12.4),.091,'darkwood')
        q.rod((0,-d-2.274,12.39),(0,-d-2.274,8.11),.027,'brass')
        q.block(0,-d-2.274,7.692,1.02,.813,.849,'wood')
        for s in (-1,1):q.block(.36*s,-d-2.274,7.68,.079,.839,.885,'brass')
        # Floor joists with an access ladder to the loft.
        o.block(0,.11,4.278,a*2-.36,d*2-.41,.171,'wood')
        for s in (-1,1):o.rod((s*.376,d-1.56,.314),(s*.376,d-.31,4.24),.052,'darkwood')
        for j in range(12):o.block(0,d-1.478+j*.102,.606+.309*j,.82,.092,.066,'wood')
    elif i==2:
        # Arcaded dairy; octagonal timber hay loft with a flaring hat.
        for j in range(4):
            U=(j-1.5)*3.967
            o.pier(U,-d,.279,3.23,.278,'ivory')
        for j in (-1,0,1):
            U=j*3.967
            _arch(o,U,-d,2.814,1.828,'cream',.193)
            for k in range(11):
                t=pi*(k+.5)/11
                rim=[(U+1.812*cos(t+.142*q),2.814+1.812*sin(t+.142*q)) for q in (1,-1)]
                o.extrude([*rim,(rim[1][0],h),(rim[0][0],h)],-d-.084,-d+.113,'ivory')
        q.hip(0,0,h-.11,9.96,8.32,6.918,6.186,1.691,'terra',4)
        q.rod((0,0,h+1.42),(0,0,h+4.91),4.35,'lightwood',8)
        for j,t in enumerate(seq(8)):
            U=4.36*cos(t);V=4.36*sin(t)
            q.rod((U,V,h+1.41),(U,V,h+5.061),.173,'darkwood')
            a1=t+pi/8
            q.block(4.035*cos(a1),4.035*sin(a1),h+3.27,1.71,.161,1.83,'navy',a1+pi/2)
            for k in range(6):q.block(4.17*cos(a1),4.17*sin(a1),h+2.53+.277*k,1.89,.167,.09,'wood',a1+pi/2)
        q.lathe(0,0,[(.001,9.56),(5.26,9.56),(5.49,9.751),(4.081,10.46),(.345,14.071),(.014,14.27)],'deep_jade',8)
        for t in seq(8):q.line([(5.49*cos(t),5.49*sin(t),9.78),(4.085*cos(t),4.085*sin(t),10.476),(.33*cos(t),.33*sin(t),14.087)],.079,'brass')
        for s in (-1,1):
            for k in range(2):_vessel(u,s*(3.34+k*1.21),-d+.889,.319,.502,1.206,'stone')
        u.block(0,d-1,.794,5.67,1.09,.947,'lightwood')
        u.block(0,d-1,1.289,5.8,1.227,.131,'cream')
        for j in range(6):_vessel(u,-2.22+j*.89,d-1,1.355,.277,.541,'ivory')
    elif i==3:
        # True open timber A-frame with a raised choral platform and tall pipe organ.
        H=16.93
        for s in (-1,1):
            q.extrude([(0,H-.17),(s*(a+.127),h-.48),(s*(a+.608),h-.442),(0,H+.72)],-d-.85,d+.37,'deep_jade')
            for j in range(16):
                V=-d-.836+j*(2*d+1.177)/15
                q.rod((s*(a+.612),V,h-.42),(0,V,H+.734),.089 if j%3 else .17,'copper' if j%3 else 'wood')
            o.rod((s*(a-.1),-d-.128,.31),(s*(a-.1),-d-.128,h),.19,'wood')
            q.rod((s*(a-.1),-d-.128,h),(0,-d-.128,H-.19),.216,'darkwood')
        q.extrude([(-a,h),(a,h),(0,H)],d-.23,d,'wood')
        q.extrude([(-a,h),(a,h),(0,H)],-d,-d+.139,'glass')
        for k in range(-7,8):
            U=k*.742;top=H-abs(U)/a*(H-h)
            q.block(U,-d-.103,(top+h)*.5,.097,.194,top-h,'darkwood')
        for j in range(2,13,3):
            q.block(0,-d-.143,h+j,2*a*(H-h-j)/(H-h),.17,.127,'brass')
        _roundpane(q,0,-d-.297,8.69,2.013,'light')
        u.block(0,d-2,.489,9.54,3.23,.34,'wood')
        for j in range(21):
            U=(j-10)*.31
            top=3.079+(10-abs(j-10))*.47
            u.rod((U,d-1.22,.663),(U,d-1.22,top),.137,'brass' if j%3 else 'copper',10)
            u.band(U,d-1.22,top-.227,.155,.029,.078,'gold',12)
        for s in (-1,1):
            for j in range(3):
                u.block(s*3.189,-3.93+2.12*j,.579,3.47,.48,.52,'wood')
                u.block(s*3.189,-4.131+2.12*j,1.156,3.52,.127,.682,'rose')
    elif i==4:
        # Hammered copper barrel, daylight ribs and a capped exhaust stack.
        for s in (-1,1):
            o.block(s*(a+1.99)/2,-d,3.089,a-1.99,.31,5.641,'sandstone')
            _roundpane(o,s*3.77,-d-.249,3.578,1.21,'navy')
            o.block(s*2,-d-.24,2.74,.27,.34,4.979,'darkwood')
            u.lathe(s*3.59,-d+.773,[(.17,.338),(.81,.396),(1.041,.954),(.948,1.787),(.431,2.391),(.294,3.15),(.184,3.18)],'copper',18)
            u.band(s*3.59,-d+.773,1.463,1.019,.11,.12,'darkwood',18)
        for j in range(24):
            t=pi*j/24;b=t+pi/24
            def A(t,v,z):return ((a+.366)*cos(t),v,h+(3.953+z)*sin(t))
            q.form([A(t,-d-.611,0),A(t,d+.318,0),A(b,d+.318,0),A(b,-d-.611,0)],[(0,1,2,3)],'copper' if j%5 else 'glass')
        for v in (-d-.612,-d+.014,-2.21,.13,2.48,d+.32):
            q.line([A(pi*l/24,v,.023) for l in range(25)],.129,'darkwood')
        for V in (-d,d):
            q.extrude([((a+.029)*cos(pi*k/24),h+3.946*sin(pi*k/24)) for k in range(25)],V-.13,V+.063,'light' if V<0 else 'wood')
        for j in range(13):
            t=j*pi/12
            q.rod((0,-d-.19,h),(a*cos(t),-d-.19,h+3.919*sin(t)),.082,'wood')
        q.rod((3.31,1.478,h),(3.31,1.478,14.36),1.007,'terra',16,.667)
        for z in (10.51,12.86,14.22):q.band(3.31,1.478,z,.883,.263,.197,'stone',16)
        q.rod((3.31,1.478,14.373),(3.31,1.478,14.86),.688,'ink',16)
        for s in (-1,1):u.line([(s*3.59,-d+.773,3.14),(s*3.59,-d+.773,3.65),(s*5.519,-d+.773,4.074)],.116,'copper')
    else:
        # Florist's lantern, mansard and iron-and-glass bow windows.
        o.block(0,-d,5.95,2*a,.409,2.63,'cream')
        for s in (-1,1):
            C=3.767*s
            o.block(C,-d,2.511,4.574,.283,4.44,'glass')
            o.block(C,-d-.263,5.878,3.057,.208,1.704,'light')
            for k in range(-2,3):o.block(C+.755*k,-d-.421,5.853,.087,.131,1.791,'jade')
            for k in range(11):
                t=pi*k/10;U=C+2.243*cos(t);V=-d-.971*sin(t)
                o.rod((U,V,.318),(U,V,4.693),.073,'deep_jade')
                if k<10:
                    b=t+pi/10;X=C+2.243*cos(b);Y=-d-.971*sin(b)
                    o.form([(U,V,.71),(X,Y,.71),(X,Y,4.496),(U,V,4.496)],[(0,1,2,3)],'light' if k%4 else 'glass')
                    o.form([(U,V,4.502),(X,Y,4.502),(C,-d+.1,4.971)],[(0,1,2)],'jade')
                    o.rod((U,V,.63),(X,Y,.63),.16,'cream')
                    for zz in (3.469,4.567):o.rod((U,V,zz),(X,Y,zz),.072,'brass')
                    u.orb(U,V-.123,.852,.266,.224,.243,'leaf',8,4)
                    u.orb(U,V-.162,1.049,.159,.152,.173,'flower',7,4)
        _arch(o,0,-d-.19,3.09,1.527,'jade',.151)
        q.hip(0,0,h-.11,9.53,8.17,7.98,6.35,3.797,'navy')
        q.hip(0,0,h+3.683,8.024,6.42,3.29,1.438,1.78,'jade')
        for s in (-1,1):
            for k in (-1,0,1):
                C=k*3.767
                q.block(C,s*5.137,9.04,1.733,1.306,2.032,'cream')
                q.block(C,s*5.817,9.04,1.512,.108,1.82,'light')
                q.block(C,s*5.923,9.04,.082,.142,1.82,'wood')
                q.extrude([(C-1.169,10.047),(C+1.169,10.047),(C,10.96)],s*5.105-1.09,s*5.105+1.09,'terra')
        q.rod((0,0,12.13),(0,0,13.51),1.14,'light',12)
        q.rod((0,0,13.45),(0,0,14.32),1.325,'copper',12,.106)
        for t in seq(8):q.rod((1.15*cos(t),1.15*sin(t),12.23),(1.15*cos(t),1.15*sin(t),13.49),.064,'brass')
    o.finish();u.finish();q.finish()

def _folk(c):
    # Retain one original half-timbered inn, the clock chapel and the square.
    for i,(x,y) in enumerate([(-395,264),(-363,264),(-345,264),(-413,290),(-344,290)],1):
        items=[ob for ob in c.objects if ob.name.startswith(('Lodge masonry','Lodge stone footing','Alpine gable','Alpine half-timber','Entry leaf','Oriel','Flower urn'))
               and abs(ob.location.x-x)<7.96 and -8.22<ob.location.y-y<5.13]
        if len(items)!=15:raise ValueError(('unexpected original lodge',x,y,len(items),[o.name for o in items]))
        for ob in items:_drop(c,ob)
        _loft(c,i,x,y)
    c['description']='保留山麓木屋与喷泉钟堂；五座小屋改为砖砌吊运作坊、拱廊奶酪铺、木桁架小乐堂、铜匠铺和弧窗花房。'
    c['variant_camera']=[-381.,218.,21.];c['variant_target']=[-381.,274.,6.9]

def _market(c,food):
    """Keep the two original shop counters, thematic wares, pendants and patio.
    The roof was authored in the same batch as the counters. Its disconnected
    shells are removed by extent, without touching the wall tops or the lights."""
    x,y=c['anchor_x'],c['anchor_y'];a=-pi/2 if food else pi/2
    base=next(o for o in c.objects if o.name.startswith('Counter hall'))
    old=next(o for o in c.objects if o.name.startswith('Swallowtail pennant'))
    _drop(c,old)
    m=bmesh.new();m.from_mesh(base.data)
    kill=[v for v in m.verts if v.co.z>6.69 or (abs(v.co.y)>6.22 and v.co.z>5.31)]
    bmesh.ops.delete(m,geom=kill,context='VERTS')
    m.to_mesh(base.data);base.data.update();m.free()
    q=Work(c,'ROOF_Hearth • oven vaults' if food else 'ROOF_Night compass • crystal lantern',x,y,.19,a)
    o=Work(c,'Bakers • curved canvas and frames' if food else 'Compass • display arcade',x,y,.19,a)
    q.block(0,0,6.464,16.33,13.28,.332,'darkwood')
    if food:
        # Kiln and offset brick flue. The two vaults form a shared bakehouse.
        for t,r,H in [(-4.21,4.637,3.222),(4.625,4.18,5.323)]:
            Z=6.605
            for j in range(24):
                b=j*pi/24
                def A(b,v):return t+r*cos(b),v,Z+H*sin(b)
                q.form([A(b,-6.93),A(b,6.637),A(b+pi/24,6.637),A(b+pi/24,-6.93)],[(0,1,2,3)],'terra' if j not in (6,7,16,17) else 'glass')
            for v in (-6.968,-4.92,-2.63,-.18,2.36,4.31,6.687):
                q.line([A(k*pi/24,v) for k in range(25)],.082,'copper')
            for v in (-6.71,6.45):
                q.extrude([(t+r*cos(j*pi/24),Z+H*sin(j*pi/24)) for j in range(25)],v-.081,v+.121,'peach')
            # Two semicircular rooflights framed in voussoirs.
            R=r*.626
            q.extrude([(t+R*cos(pi*j/22),Z+.111+R*sin(pi*j/22)) for j in range(23)],-6.862,-6.747,'light')
            _fan(q,t,-6.893,Z+.111,R,'darkwood',.058)
            _arch(q,t,-6.912,Z+.111,R,'cream',.139)
            q.block(t,-6.854,Z+.084,r*2,.18,.167,'wood')
        for j,U in enumerate((-6.02,-3.7)):
            h=14.2-j*1.78
            q.block(U,3.317,(8.09+h)/2,1.691,1.784,h-8.09,'terra')
            for k in range(8):
                z=h-.63-.526*k
                if z>9.32:q.block(U,3.317,z,1.725,1.818,.089,'sandstone')
            q.block(U,3.317,h+.068,2.1,2.162,.298,'cream')
            q.rod((U,3.317,h+.181),(U,3.317,h+.82),.668,'darkwood',12,.578)
            q.band(U,3.317,h+.759,.703,.191,.166,'copper',12)
        for s in (-1,1):
            for j in range(8):
                U=s*(1.731+.848*j)
                def C(du,b):return U+du,-5.948-1.618*sin(b),4.081+2.267*cos(b)
                for k in range(8):
                    b=k*pi/16;d=b+pi/16
                    o.form([C(-.424,b),C(-.424,d),C(.424,d),C(.424,b)],[(0,1,2,3)],'coral' if j%2 else 'cream')
                o.line([C(-.424,k*pi/16) for k in range(9)],.027,'copper')
                o.orb(U,-7.564,4.087,.427,.083,.184,'coral' if j%2 else 'cream',11,5)
            o.line([(s*7.22,-5.268,3.21),(s*7.22,-7.568,4.07),(s*1.36,-7.568,4.07)],.086,'wood')
            # Shallow, functioning bread cooling rack between the column and side wall.
            for j in (-1,1):o.block(s*7.072,-.476+1.036*j,1.773,.137,.148,3.15,'wood')
            for k in range(4):
                z=.676+k*.686
                o.block(s*7.072,-.476,z,.769,2.266,.086,'lightwood')
                for n in range(4):
                    v=-1.255+.511*n
                    o.orb(s*7.072,v,z+.183,.288,.166,.142,'peach',10,5)
                    for m in (-1,0,1):o.block(s*7.072+m*.113,v,z+.313-.015*abs(m),.027,.143,.023,'cream',.25)
        q.block(0,-6.829,6.38,16.63,.59,.37,'wood')
        c['description']='双跨蜂蜜色烤炉拱房，大小错落的弧顶天窗、双砖烟囱、弧面布棚和侧架面包；保留原柜台器物和露台。'
    else:
        # A seamless square-to-octagon transition and a faceted, tilted-star lantern.
        for j,t in enumerate(seq(16)):
            def R(a,k):
                ca,sa=cos(a),sin(a);g=max(abs(ca),abs(sa))
                rx,ry,z=[(8.662/g,7.214/g,6.632),(6.19,6.19,8.173),(6.014,6.014,10.89),
                         (4.287,4.287,13.212),(.786,.786,15.139)][k]
                return rx*ca,ry*sa,z
            a1=t+pi/8
            for k in range(4):
                color=('deep_jade','light' if j%4==2 else 'glass','teal' if j%2 else 'navy','jade')[k]
                q.form([R(t,k),R(a1,k),R(a1,k+1),R(t,k+1)],[(0,1,2,3)],color)
                q.rod(R(t,k),R(a1,k),.089,'brass',7)
                q.rod(R(t,k),R(t,k+1),.113,'gold' if not j%4 else 'deep_jade',7)
                if k==1:q.rod(R(t,k),R(a1,k+1),.083,'brass')
        q.rod((0,0,14.97),(0,0,17.46),.922,'gold',16,.079)
        for j in range(2):
            q.line([(1.376*cos(t),(.49 if j else -.49)*sin(t),16.891+1.22*sin(t)) for t in seq(36)],.074,'brass',7,True)
        q.orb(0,0,16.798,.491,.491,.491,'light',12,7)
        q.block(0,-6.74,6.43,16.42,.42,.397,'deep_jade')
        for s in (-1,1):
            for k in (0,1):
                U=s*(2.764+4.442*k)
                o.rod((U,-5.28,.213),(U,-5.28,6.35),.122,'brass',8)
                o.rod((U,-5.28,.196),(U,-5.28,1.03),.279,'deep_jade',8,.183)
                o.rod((U,-5.28,5.469),(U,-5.28,6.362),.173,'deep_jade',8,.354)
            _arch(o,s*4.984,-5.28,3.411,2.221,'brass',.119)
            _arch(o,s*4.984,-5.28,3.411,2.009,'deep_jade',.073)
            for k in range(9):
                t=(k+.5)*pi/9
                o.rod((s*4.984+2.184*cos(t),-5.28,3.411+2.184*sin(t)),(s*4.984+2.184*cos(t),-5.28,6.311),.044,'gold')
        c['description']='十六面星象纪念铺：昼夜两色天窗、拱肋、双环浑仪与展示廊；保留原礼盒货架、卡座及风玫瑰店徽。'
    q.finish();o.finish()
    c['cutaway']='Hide ROOF_ components for shop plan.'

def _east(c,case):
    # The three tilted lots retain their exact anchor, azimuth and tabletop fixtures.
    x,y=c['anchor_x'],c['anchor_y'];a=radians(c['bearing_deg'])
    orig=next(o for o in c.objects if o.name.startswith('ROOF_Southern_lane_'))
    _drop(c,orig)
    q=Work(c,'ROOF_South lane • '+('water clock joinery','silk canopy','scroll library')[case],x,y,0,a)
    o=Work(c,'New street framing • '+str(case),x,y,0,a)
    mat=['wood','cs_rouge','cs_lacquer'][case]
    # Lintel carries retained projecting enamel shop sign.
    o.block(0,-5.665,4.989,8.712,1.982,.213,mat)
    for s in (-1,1):o.rod((s*2.638,-4.81,4.196),(s*2.638,-6.461,4.942),.087,'cs_amber')
    if case==0:
        # Workshop built as a joiner's open scissor truss and short, offset lean-to.
        q.block(0,0,5.13,16.37,11.06,.17,'darkwood')
        pts=[(-8.509,5.149),(-3.11,10.851),(2.69,5.149),(2.69,6.888),(8.438,5.149)]
        for j in (0,1,3):
            U,Z=pts[j];X,H=pts[j+1]
            q.extrude([(U,Z-.024),(X,H-.024),(X,H+.26),(U,Z+.26)],-6.194,5.91,'cs_glaze' if j!=3 else 'terra')
            for k in range(13):
                V=-6.2+1.011*k
                q.rod((U,V,Z+.269),(X,V,H+.269),.082,'cs_amber' if not k%3 else 'darkwood')
        for V in (-5.36,5.281):
            q.extrude(pts[:3][::-1],V-.11,V+.11,'lightwood')
            q.extrude([(2.69,5.143),(8.438,5.143),(2.69,6.927)],V-.11,V+.11,'cs_paper')
        for V in (-6.251,-5.391,-2.49,1.564,5.429):
            q.line([(u,V,z) for u,z in pts],.158,'darkwood')
            q.rod((-8.509,V,5.15),(8.438,V,5.15),.138,'wood')
            for s in (-1,1):q.rod((-3.11+s*5.329,V,5.206),(-3.11-s*1.559,V,9.223),.098,'wood')
        # Static logo: meshed wheels, pinned teeth and a small swinging-weight motif.
        for U,Z,r,n in ((-3.83,7.315,1.421,20),(-1.697,6.457,.809,12),(4.419,5.8,.466,9)):
            _ring(q,U,-6.571,Z,r-.134,.13,'cs_amber',n)
            for t in seq(n):
                w=.79*pi*r/n
                q.extrude([(U+(r+v)*cos(t)-d*sin(t),Z+(r+v)*sin(t)+d*cos(t)) for v,d in ((-.065,-w),(.119,-w*.683),(.119,w*.683),(-.065,w))],-6.671,-6.457,'cs_honey')
            for t in seq(6):q.rod((U,-6.571,Z),(U+r*.884*cos(t),-6.571,Z+r*.884*sin(t)),.061,'darkwood')
            q.rod((U,-6.747,Z),(U,-5.222,Z),.175,'cs_lacquer',10)
        for s in (-1,1):
            for k in range(4):
                u=s*(7.721-.392*k)
                o.block(u,-4.914,4.819-.268*k,.31,.673,.376,'wood')
            o.rod((s*7.712,-4.82,3.102),(s*5.621,-4.82,5.069),.113,'lightwood')
        c['description']+=' 新木桁架主跨、偏置矮披棚与榫接齿轮招牌。'
    elif case==1:
        # A pleated tensile costume canopy, with a raised central pole and four guyed corners.
        # Its support rim curves upward from a rectangle to the silk rosette.
        def sail(t,k):
            C,S=cos(t),sin(t);g=max(abs(C),abs(S))
            z=5.358+1.687*((1-g)/.293)**2*(1-k)**2+4.711*k**2+.384*sin(t*16)*sin(pi*k)
            return C*((8.733/g)*(1-k)+.671*k),S*((6.156/g)*(1-k)+.671*k),z
        n=96
        for j,t in enumerate(seq(n)):
            a1=t+TAU/n
            for k in range(10):
                q.form([sail(t,k*.1),sail(a1,k*.1),sail(a1,(k+1)*.1),sail(t,(k+1)*.1)],
                       [(0,1,2,3)],('cs_rouge','cs_lotus','cs_cinnabar','cs_flax')[(j//3)%4])
            if j%3==0:q.line([sail(t,k*.1) for k in range(11)],.049,'cs_amber')
            q.rod(sail(t,0),sail(a1,0),.095,'cs_amber')
            q.rod(sail(t,1),sail(a1,1),.086,'cs_honey')
            # Seam between the straight eave tie and the undulating hem.
            A,B=sail(t,0),sail(a1,0)
            q.form([(*A[:2],5.127),(*B[:2],5.127),B,A],[(0,1,2,3)],'cs_rouge' if j%4 else 'cs_amber')
        q.rod((0,0,10.017),(0,0,10.868),.728,'cs_honey',16,.089)
        q.orb(0,0,10.88,.15,.15,.261,'cs_pearl',10,6)
        for sx in [-1,1]:
            for sy in [-1,1]:
                q.line([(sx*7.75,sy*4.81,5.06),(sx*8.733,sy*6.156,7.051),(0,0,10.037)],.107,'cs_lacquer')
                q.rod((sx*7.75,sy*4.81,5.067),(0,0,9.91),.099,'cs_amber')
            # Draped theatre valances on each side, opening onto the silk counters.
            def curtain(t,h):
                width=1.684-.963*(1-abs(2*h-.757))**2
                return sx*(7.908-width*t),-5.632+.131*cos(18*t)-.214*h,.268+4.811*h
            for k in range(19):
                for b in range(8):o.form([curtain((k+p)/19,(b+t)/8) for p,t in [(0,0),(1,0),(1,1),(0,1)]],[(0,1,2,3)],'cs_cinnabar' if k%3 else 'cs_rouge')
            o.line([curtain(k/19,.375) for k in range(20)],.066,'cs_amber')
            o.line([curtain(1,k/8) for k in range(9)],.034,'cs_honey')
            for j in range(5):
                u=(4.334+.449*j)*sx
                o.rod((u,-6.087,5.149),(u,-6.087,4.251-.091*j),.025,'cs_amber')
                o.orb(u,-6.087,4.116-.091*j,.114,.108,.211,'cs_pearl')
        # Perimeter beams carry the lamps and close off the open edge.
        for s in (-1,1):
            q.block(0,s*5.116,5.138,16.43,2.144,.173,'cs_lacquer')
            q.block(s*8.076,0,5.113,1.36,10.561,.187,'cs_lacquer')
        c['description']+=' 屋盖为放射折褶绸帐，抬角系索、绣球珠串与舞台束幔。'
    else:
        # Limewashed firebreak walls with articulated stone copings and a roll-top roof.
        q.block(0,0,5.132,16.23,11.124,.18,'cs_lacquer')
        q.extrude([(-5.776,5.177),(5.931,5.177),(.21,8.131)],-8.017,8.017,'slate','xz',pi/2)
        for j in range(35):
            U=-7.89+15.78*j/34
            q.line([(U,-5.81,5.195),(U,.213,8.206),(U,5.966,5.179)],.071,'ink',7)
        for s in (-1,1):
            for j in range(7):
                V=(j-3)*1.693;H=9.216-.844*abs(3-j)
                q.block(7.889*s,V,(5.016+H)/2,.437,1.699,H-5.016,'ivory')
                q.block(7.889*s,V,H+.074,.647,1.786,.194,'ink')
                q.block(7.889*s,V,H+.169,.337,1.828,.164,'slate')
            # Folded rice-paper gallery with layered hand-cut mountain silhouettes.
            for j in range(6):
                U=s*(3.11+.807*j)
                o.block(U,-5.457,3.815,.823,.11,2.188,'cs_flax')
                for k,col in enumerate(('cs_celadon','cs_glaze','cs_blue')):
                    z0=2.751;top=4.482-.343*k+.178*cos(j*1.09+.773*k)
                    o.extrude([(U-.41,z0),(U+.41,z0),(U+.411,top-.268),(U+.17,top-.191),(U-.063,top),(U-.41,top-.276)],-5.528-k*.019,-5.513-k*.019,col)
                o.block(U-.402,-5.611,3.816,.039,.136,2.229,'darkwood')
            for z in (2.709,4.867):o.rod((s*2.593,-5.527,z),(s*7.701,-5.527,z),.079,'cs_lacquer',10)
            o.rod((s*2.673,-5.518,2.627),(s*2.673,-5.518,5.088),.077,'cs_lacquer')
        for j in range(17):
            U=(j-8)*.892
            q.rod((U,-5.471,5.278),(U,-6.444,5.013),.077,'darkwood')
        q.rod((-7.612,-6.44,5.032),(7.612,-6.44,5.032),.202,'cs_silk',20)
        for s in [-1,1]:q.rod((s*7.576,-6.44,5.032),(s*7.997,-6.44,5.032),.132,'cs_lacquer',12)
        c['description']+=' 江南马头墙、黑瓦过脊、卷轴檐头与山影纸帘。'
    q.finish();o.finish()

def build():
    ids=('alpine-court','almond-kitchen','travellers-curios','cloud-wood-toys','cloud-costume-studio','cloud-ink-station')
    for j,slug in enumerate(ids):
        c=bpy.data.collections.get('asset__'+slug)
        if c is None or c.get('rev_folk'):continue
        if not j:_folk(c)
        elif j<3:_market(c,j==1)
        else:_east(c,j-3)
        c['rev_folk']=True
    bpy.context.view_layer.update()
