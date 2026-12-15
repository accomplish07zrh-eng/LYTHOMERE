"""Close views for Floating Ridge: inherited brass, fold-shadow and jade.

This second pass adds hand-fabricated detail to existing collections. It
does not create additional "attractions" from props. The station's central
train envelope, boarding aperture and all roof separation rules are kept.
Use after zone_thrills.build(), before surface preparation or animation.
"""
import bpy, math, random
from math import pi,cos,sin,sqrt,radians
from mathutils import Vector, Quaternion
from park_common import label, ico, bench
from zone_thrills import _Parts, _X, _Y, _Z, _e, _f, _arc, _tau, _star

def _coll(slug):return bpy.data.collections.get('asset__ridge-'+slug)
def _p(x,y,z):return Vector((x,y,z))

def _dial(b,p,R,n,minute=49,hour=11):
    """Two-dimensional radial design built out from the viewing plane, not a decal."""
    p=Vector(p);n=Vector(n);u=_Z.cross(n)
    def q(a,r,w):return p+(u*sin(a)+_Z*cos(a))*(R*r)+n*R*w
    b.bar('clock back',p-n*.14*R,p+n*.066*R,R,'deep_jade',48)
    b.bar('clock bezel',p+n*.04*R,p+n*.12*R,.95*R,'copper',48)
    b.bar('clock face',p+n*.11*R,p+n*.14*R,.88*R,'linen',48)
    for r,diam,m in ((1,.034,'brass'),(.876,.027,'gold'),(.574,.008,'copper')):
        b.rail('enamel clock rings',_arc(p+n*R*.14,r*R,0,_tau,44,u,_Z),R*diam,m,6)
    for i in range(60):
        a=i*pi/30
        h0,h1,m=(.635,.815,'deep_jade') if i%5==0 else (.746,.815,'copper')
        b.bar('minute scale',q(a,h0,.145),q(a,h1,.145),(.021 if i%5==0 else .008)*R,m,6)
    for a,l,w,m in (((hour+minute/60)*pi/6,.474,.046,'navy'),(minute*pi/30,.715,.029,'terra')):
        b.bar('clock hands',q(a,-.13,.19),q(a,l,.19),w*R,m,7,.015*R)
    b.bar('clock pin',p+n*.135*R,p+n*.24*R,R*.071,'gold',10)

def _starburst(b,pt,n,R,m='brass'):
    u=_Z.cross(n);p=Vector(pt)
    for k in range(8):
        a=k*pi/4;v=u*cos(a)+_Z*sin(a);w=-u*sin(a)+_Z*cos(a)
        b.bar('gilded star',p+v*.09*R,p+v*R*(1 if k%2==0 else .64),.064*R,m,6,.009*R)
    b.bar('star centre',p-n*.06,p+n*.06,R*.17,'light',10)

def _lantern(b,p,s=1.,pole=False):
    q=Vector(p)
    if pole:
        b.disk('lamp base',q+_Z*s*.18,.29*s,.36*s,'stone',10,.22*s)
        b.disk('lamp stem',q+_Z*1.35*s,.119*s,2.25*s,'deep_jade',9,.079*s)
        q+=_Z*2.47*s
    b.disk('lamp shoe',q,.32*s,.13*s,'copper',10,.276*s)
    b.disk('lamp well',q+_Z*.35*s,.237*s,.63*s,'light',8,.313*s)
    b.disk('lamp cover',q+_Z*.74*s,.42*s,.23*s,'jade',8,.135*s)
    b.disk('lamp finial',q+_Z*.92*s,.086*s,.21*s,'gold',9,.014*s)
    for i in range(4):
        u=_e(pi/4+i*pi/2)
        b.bar('lamp cage',q+u*s*.252,q+u*s*.331+_Z*s*.69,.024*s,'brass',6)

def _folded_shade(c,title,x,y,width,depth,n,shade):
    """Opposed saddles drain to the outer eaves; supports stay outside the queue."""
    b=_Parts(c,'ROOF_'+title+'_Sails',(x,y,0))
    f=_Parts(c,title+' | queue supports',(x,y,0))
    dx=width/n
    for k in range(n+1):
        xx=x-width/2+k*dx
        for side in (-1,1):
            floor=.161 if title=='Needle' else (.151 if side<0 else .167)
            q=_p(xx,y+depth*.5*side,floor+.0001)
            f.bar('slender columns',q,q+_Z*4.14,.123,'deep_jade',9,.084)
            f.disk('column plinth',q+_Z*.28,.247,.56,'limestone',8,.195)
            f.disk('column socket',q+_Z*3.98,.212,.23,'gold',10,.25)
            f.bar('tension forks',q+_Z*3.05,q+_Z*4.046-_Y*side*1.36,.088,'copper',7)
        f.bar('raker',_p(xx,y-depth*.5,4.13),_p(xx,y+depth*.5,4.13),.092,'deep_jade',8)
    for i in range(n):
        xx=x-width/2+i*dx
        def pt(k,j):
            u=k/10;v=j/8;fold=sin(pi*u)
            z=4.32+fold*(1.01+.44*cos(_tau*v))+.32*sin(pi*v)+.42*sin(pi*v)*cos(pi*u)*(-1)**i
            return _p(xx+dx*u,y+(v-.5)*depth,z)
        for k in range(10):
            color=(shade if k in (0,1,8,9) else ('linen' if i%2==0 else 'cream'))
            for j in range(8):
                b.facet('woven fabric',color,[pt(k,j),pt(k+1,j),pt(k+1,j+1),pt(k,j+1)],.087)
        for j in (0,4,8):b.rail('raised seams',[pt(k,j) for k in range(11)],.066,'brass',7)
        for k in (0,5,10):b.rail('stiffeners',[pt(k,j)-_Z*.094 for j in range(9)],.075,'jade',7)
        p=pt(5,4)
        b.bar('central pendant',p-_Z*.09,p-_Z*.82,.042,'brass',7)
        b.disk('diffuser',p-_Z*.9,.255,.37,'light',10,.33)
        b.disk('diffuser shell',p-_Z*.695,.39,.134,'copper',10,.19)
    f.bake();b.bake()

def _station(c):
    z=6.81;b=_Parts(c,'Skyloom | platform finishes')
    # Brass portal dial and two enamel roses at each end of the long through-room.
    for si in (-1,1):
        x=222+si*29.19
        _dial(b,_p(x,219,15.46),1.77,_X*si)
        for j in (-1,1):
            _starburst(b,_p(x,219+5.14*j,14.36),_X*si,.79)
            b.bar('pendant draw rods',_p(x,219+j*.5,17.16),_p(x,219+j*.5,18.21),.088,'copper')
    for s in (-1,1):
        for a,d in ((195.34,215.02),(240.98,248.66)):
            # Two fixed wings; the central aperture exactly spans the loading train.
            yy=219+s*2.74
            b.bal('end guard',[(a,yy,z),(d,yy,z)],1.1,2.9,'jade')
            for j in range(1,int((d-a)/.52)):
                k=a+j*.52
                b.bar('end guard bars',(k,yy,z+.22),(k,yy,z+1.04),.034,'jade',6)
        for j in range(14):
            x=202+3*j; p=_p(x,219+s*3.71,z)
            b.disk('lane markers',p+_Z*1.09,.139,.12,'gold',10,.101)
            b.disk('lane markers',p+_Z*.106,.149,.21,'copper',10,.105)
        for x in (206,212,218,224,230,236):
            # A true waiting side behind the lane opening. Nothing is placed on the track.
            bench('Skyloom | beech bench',x,219+s*7.9,z,c,0 if s==1 else pi)
            b.box('underseat line',(x,219+s*7.91,z+.326),(1.8,.29,.067),'gold')
        for x in (206,216,226,236):
            yy=219+s*6.36
            b.box('tile diamonds',(x,yy,z+.014),(.649,.649,.022),'jade',_e(pi/4),_f(pi/4))
            b.box('tile diamonds',(x,yy,z+.03),(.379,.379,.018),'sandstone',_e(pi/4),_f(pi/4))
        for y in (5.84,7.04):
            b.box('tile borders',(222,219+s*y,z+.023),(53.57,.087,.04),'copper')
        for j in range(107):
            x=195.48+j*.5
            b.box('terracotta warning pips',(x,219+s*2.31,z+.074),(.184,.117,.049),'cream')
        for x in (206.5,237.5):
            y=219+s*5.98
            for dx in (-2.27,2.27):
                b.bar('board hangers',(x+dx,y,10.81),(x+dx,y,15.89),.049,'gold',7)
            b.box('departure board',(x,y,10.54),(5.33,.21,.87),'deep_jade')
            for dz in (-.4,.4):b.box('board rails',(x,y,10.54+dz),(5.46,.26,.068),'brass')
            label('Skyloom | wayboard','PLATFORM  1' if s<0 else 'EXIT  /  NORTH',(x,y-.12,10.54),.48,'cream',c)
    # End ramps receive matching carved wayfinding totems.
    for x in (201,243):
        for j in (-1,1):
            p=_p(x+j*3.32,196.82,.16)
            _lantern(b,p,1.11,True)
    b.bake()
    roof=_Parts(c,'ROOF_Skyloom_Rooflights')
    for x in range(196,249,8):
        pts=[(x,219+10.66*sin(a),12.91+5.19*cos(a)) for a in (-pi/2+i*pi/20 for i in range(21))]
        roof.rail('inside arch',pts,.105,'ivory',7)
        for j in (-1,1):
            roof.bar('vault knee',(x,219+j*8.99,11.26),(x,219+j*8.26,16.19),.12,'brass')
            roof.bar('vault knee',(x,219+j*8.99,11.26),(x,219+j*10.44,13.82),.12,'brass')
    for j in (-1,1):
        for i in range(27):
            x=195+j+i*2
            roof.bar('cornice beads',(x,219+j*10.86,12.64),(x,219+j*10.86,12.91),.126,'light',8)
        roof.bar('cornice rail',(193,219+j*10.86,12.93),(251,219+j*10.86,12.93),.097,'gold',8)
    roof.bake()
    _folded_shade(c,'Skyloom',221.5,202,28.22,9.29,4,'teal')

def _threshold(c,x,y,symbol,m):
    """A paired leaf portal wired for a readable, pedestrian-scale approach."""
    b=_Parts(c,'Ride entrance | '+symbol,(x,y,0))
    for side in (-1,1):
        p=_p(x+side*4.3,y,.17)
        b.disk('pier',p+_Z*2.14,.256,4.26,'deep_jade',10,.17)
        b.disk('plinth',p+_Z*.34,.459,.69,'limestone',8,.379)
        b.disk('collar',p+_Z*.75,.38,.149,'brass',10)
        b.disk('capital',p+_Z*4.24,.332,.31,'copper',10,.51)
        b.bar('upper bracket',p+_Z*3.45,p+_Z*5.36-_X*side*1.32,.122,'ivory',8)
        _lantern(b,p+_Z*4.42,.94)
    for a in (-.29,.29):
        b.rail('arched fascia',[(x+4.32*cos(pi*k/24),y+a,4.4+1.65*sin(pi*k/24)) for k in range(25)],.146,m,9)
    for k in range(1,12):
        p=_p(x+4.32*cos(pi*k/12),y,4.4+1.65*sin(pi*k/12))
        b.bar('edge fillet',p-_Y*.33,p+_Y*.33,.067,'gold')
    b.box('rider marquee',(x,y,4.84),(6.48,.48,1.04),'cream')
    b.box('rider marquee',(x,y+.247,4.84),(6.16,.08,.84),m)
    label('Ridge | threshold '+symbol,symbol,(x,y+.301,4.84),.587,'cream',c,rotation=(pi/2,0,pi))
    _starburst(b,_p(x,y+.36,6.13),_Y,.73)
    for j in (-1,1):
        p=_p(x+3.56*j,y+.71,.16)
        b.box('reader pedestal',p+_Z*.61,(.381,.47,1.21),'deep_jade')
        b.box('reader bezel',p+_Z*1.26,(.45,.54,.105),'brass')
        b.box('reader screen',p+_Z*1.335,(.31,.29,.048),'glass')
    b.bake()

def _arcade(c):
    b=_Parts(c,'Relay | exhibition joinery')
    # A luminous lintel with genuine return depth, not letters floating over the portal.
    for j in range(25):
        xx=210.94+j*.669
        for h in (6.85,8.59):
            b.bar('carnival lights',(xx,169.87,h),(xx,169.99,h),.081,'light',8)
    for x in (210.5,227.5):
        for j in range(1,6):
            b.bar('carnival lights',(x,169.87,6.89+j*.275),(x,169.99,6.89+j*.275),.075,'light',8)
    for x in (204.39,209.26,214.13,219,223.87,228.74,233.61):
        for h in (2.03,3.13,6.41):
            b.disk('column bands',(x,171.28,h),.305,.107,'brass',10)
    # A mural built from two parallel hoops and fan lines was designed for this hall.
    y=192.41
    b.box('wall display',(219,y,4.47),(20.12,.24,4.36),'deep_jade')
    for yy in (-.14,.14):
        for z in (2.39,6.55):b.box('mural rim',(219,y+yy,z),(20.34,.17,.12),'brass')
    for i in (-1,1):
        q=_p(219+i*6.21,y-.176,4.5)
        for r,m in ((1.38,'cream'),(1.61,'copper')):
            b.rail('mural roundel',_arc(q,r,0,_tau,32,_X,_Z),.079,m,6)
        _starburst(b,q-_Y*.02,-_Y,1.22)
    for j in range(4):
        x=215.7+j*1.62
        b.rail('mural arrows',[(x,y-.21,3.32),(x+1.32,y-.21,4.47),(x,y-.21,5.62)],.148,
               ('terra','peach','mint','ivory')[j],8)
    # Operator console kept behind the table and clear of the centre aisle.
    b.box('cash register',(201.63,172.25,2.31),(.88,.63,.33),'jade')
    b.box('console hood',(201.63,172.18,2.7),(.89,.21,.68),'ivory')
    b.box('console display',(201.63,172.059,2.74),(.76,.053,.45),'glass')
    for j in range(4):
        b.disk('ride tokens',(200.22+j*.25,172.18,2.224),.112,.166+.027*j,'copper' if j%2 else 'gold',12)
    for x in (199.53,238.47):
        for y in (175.32,182,188.6):
            b.disk('stanchions',(x,y,1.277),.116,1.13,'jade',8,.082)
            b.disk('stanchions',(x,y,1.923),.148,.166,'brass',10)
        b.bar('spectator rail',(x,175.32,1.879),(x,188.6,1.879),.08,'copper',7)
    b.bake()

def _cafe(c):
    b=_Parts(c,'Mistral | patisserie')
    # Ivory china, counter rail, wall jars and open-sided pastry tiers.
    for j in range(4):
        x=151+(j-1.5)*30*.204
        for k in (-1,0,1):
            q=_p(x+k*.39,182.41,2.42)
            b.disk('coffee',q+_Z*.183,.151,.022,'darkwood',16)
            b.rail('cup handle',_arc(q+_X*.136,.089,-pi/2,pi/2,10,_X,_Z),.022,'cream',5)
            b.disk('saucer',q-_Z*.194,.194,.039,'white',16)
        for s in (-1,1):
            b.bar('machine taps',(x+s*.28,185.94,2.12),(x+s*.28,185.94,1.73),.05,'brass',8)
            b.disk('service cup',(x+s*.28,185.92,1.52),.137,.31,'linen',10,.165)
        b.box('drip tray',(x,185.91,1.355),(1.26,.53,.084),'ink')
        b.box('coffee machine badge',(x,185.811,2.48),(.88,.046,.193),'gold')
    for i in (-1,0,1):
        x=151+i*6.12
        for j in (-1,1):
            b.disk('tier posts',(x+1.31*j,182.44,2.79),.034,1.164,'brass',7)
        for k in range(2):
            b.box('patisserie shelf',(x,182.44,2.29+k*.63),(2.87,1.24,.094),'ivory')
            for j in range(5):
                q=_p(x+(j-2)*.499,182.44,2.43+k*.63)
                b.disk('cake stand',q-_Z*.079,.226,.061,'copper',12)
                b.disk('cake',q+_Z*.038,.183,.203,'peach' if (j+k)%2 else 'linen',12,.161)
                b.disk('icing',q+_Z*.149,.17,.041,'white',12,.129)
                b.disk('berry',q+_Z*.198,.061,.077,'terra',8,.049)
        b.box('menu crown',(x,182.44,3.47),(2.9,1.16,.149),'jade')
    for j in range(3):
        x=144.82+j*6.18
        b.box('jar shelf',(x,193.54,2.61),(5.41,1.14,.149),'wood')
        for k in range(8):
            q=_p(x+(k-3.5)*.593,193.37,2.668)
            b.disk('spice jars',q+_Z*.319,.203,.65,('slate','lightwood','mint','coral')[k%4],10,.19)
            b.disk('jar lids',q+_Z*.676,.211,.092,'brass',10)
            b.disk('paper label',q+_Z*.31,.208,.192,'linen',10)
    for j in range(5):
        q=_p(140+j*5.44,171.8,1.532)
        if j in (0,4):q+=_Y*.49
        b.disk('table vase',q+_Z*.172,.126,.356,'jade',10,.091)
        for k in range(4):
            v=_e(k*pi/2)
            b.bar('stems',q+_Z*.27,q+v*.169+_Z*.64,.019,'leaf',5)
            b.bar('table bloom',q+v*.169+_Z*.56,q+v*.194+_Z*.72,.09,'flower' if k%2 else 'cream',6,.062)
    b.bake()

def _infirmary(c):
    b=_Parts(c,'Ridge House | recovery suites')
    for i in range(4):
        x=390-17*.77+i*17*.51
        # Separate bedside console, hanging examination lamp and a fold-screen band.
        q=_p(x+2.09,189.9,2.04)
        b.box('console face',q-_Y*.139,(.81,.046,.5),'glass')
        for k in range(3):
            b.bar('switches',q+_X*(-.24+k*.22)-_Y*.139-_Z*.25,
                   q+_X*(-.24+k*.22)-_Y*.185-_Z*.25,.042,'gold' if k==2 else 'light',8)
        for side in (-1,1):
            b.bar('couch edging',(x+side*1.01,187.41,1.55),(x+side*1.01,191.13,1.55),.066,'ivory',7)
        b.box('folded linen',(x,188.32,1.83),(2.043,.83,.146),'mint')
        b.bar('exam fixture',(x,191.34,7.71),(x,191.34,5.61),.075,'jade',7)
        b.bar('exam fixture',(x,191.34,5.63),(x,190.6,5.37),.097,'ivory',7)
        b.disk('lamp housing',(x,190.6,5.27),.503,.27,'slate',16,.346)
        b.disk('lamp diffuser',(x,190.6,5.114),.442,.064,'light',16,.4)
        b.box('headwall rail',(x,195.32,3.44),(5.56,.19,.39),'mint')
    b.box('register',(381.71,182.49,2.282),(1.23,.63,.344),'ink')
    b.box('information display',(381.71,182.55,2.766),(1.32,.29,.87),'ivory')
    b.box('information display',(381.71,182.39,2.766),(1.18,.043,.72),'glass')
    for j in range(6):
        x=385.5+j*1.67
        b.box('service lockers',(x,195.07,1.46),(1.57,.93,2.03),'ivory')
        b.box('locker panel',(x,194.57,1.5),(1.39,.085,1.79),'teal')
        b.bar('locker handle',(x+.49,194.49,1.35),(x+.49,194.49,1.68),.045,'brass',7)
    b.bake()

def _falls(c):
    b=_Parts(c,'Jade Falls | headwaters')
    # Build the crest water back to a rock-bound headpool, matching the first
    # vertex in each original falling sheet, including its undulating waterline.
    for i in range(14):
        q=_p(337-9.1+i*1.32,266+6.69-.13*cos(i),17+.49*sin(i*2.17)+.29)
        left=q-_X*.708;right=q+_X*.708
        rear=_p(q.x,275.6,17.16)
        b.facet('upper basin','water',[left,right,rear+_X*.706,rear-_X*.706],.32)
        b.bar('cascade lip',left-_Z*.031,right-_Z*.031,.078,'mint',8)
        g=_p(q.x,274.86,.02)
        b.bar('retaining cliff',g,g+_Z*16.97,2.77,'slate' if i%3 else 'stone',8,1.73)
    rng=random.Random(881299)
    for i in range(51):
        q=_p(326.94+rng.random()*19.45,264+rng.random()*2.1,.391+rng.random()*.38)
        ico('Jade Falls | spray',q,(rng.uniform(.13,.39),rng.uniform(.16,.44),rng.uniform(.16,.38)),
            'mint' if i%3 else 'white',c,1)
    for x,y in ((312,258),(315,256),(317,258.3),(354,253),(359,254.2),(366,260.8),(364,263.6)):
        for i in range(6):
            q=_p(x+rng.uniform(-.65,.65),y+rng.uniform(-.65,.65),.279+.012*i)
            r=rng.uniform(.23,.48)
            b.disk('lily pads',q,r,.046,'leaf_light' if i%2 else 'leaf',10)
            if i%3:continue
            for j in range(7):
                t=j*_tau/7
                b.bar('lotus petals',q+_Z*.038,q+_e(t)*.184+_Z*.17,.077,'flower' if j%2 else 'cream',6,.029)
            b.disk('lotus centre',q+_Z*.155,.092,.157,'gold',8,.057)
    for x in (380.07,388.04,396.03,402.97):
        for y in (257.04,262.96):
            _lantern(b,_p(x,y,2.628),.8)
    b.bake()

    _land_jetty(c)

def _land_jetty(c):
    """Move the timber landing over water. A dog-leg stone approach passes
    between the first-drop pier shoes without altering either support."""
    old=_p(406.13,260,0);new=_p(393,262.25,0);r=radians(-11);rot=Quaternion(_Z,r)
    for o in c.objects:
        if o.name.startswith(('Jade Falls / jetty','Jade Falls / stair','Jade Falls | headwaters / lamp')):
            o.location=new+rot@(o.location-old)
            o.rotation_euler.z+=r
    centers=[_p(x,y,.18) for x,y in ((392.34,262.38),(396.88,261.59),(402.32,258.18),(407.37,258.18))]
    offsets=[]
    for i,p in enumerate(centers):
        a=centers[max(0,i-1)];b=centers[min(len(centers)-1,i+1)]
        f=(b-a).normalized()
        offsets.append(_Z.cross(f))
    b=_Parts(c,'Jade Falls | water approach')
    for i,p in enumerate(centers[:-1]):
        v=centers[i+1];u=offsets[i];w=offsets[i+1]
        b.facet('limestone walk','limestone',[p-u*2.43,v-w*2.43,v+w*2.43,p+u*2.43],.11)
        for side in (-1,1):
            b.bar('verge',p+u*side*2.4,v+w*side*2.4,.077,'copper',7)
    b.bake()

def _clear_grove(c):
    """Small horticultural corrections around inclined columns.

    Test each whole tree as a single planted group. Preserve the authored
    grove unless a trunk, foliage or shrub would pass through a support.
    """
    steel=_coll('skyloom')
    if steel is None:return
    from zone_thrills import _track
    track=_track()[0]
    rod=next(o for o in steel.objects if o.name.startswith('Skyloom | pylons / tapered white strut'))
    V=rod.data.vertices;legs=[]
    for i in range(0,len(V),20):
        a=sum((V[k].co for k in range(i,i+10)),Vector((0,0,0)))/10+rod.location
        b=sum((V[k].co for k in range(i+10,i+20)),Vector((0,0,0)))/10+rod.location
        if b.z<a.z:a,b=b,a
        legs.append((a,b))
    groups={};small=0
    for o in c.objects:
        name=o.name;idx=int(name.rsplit('.',1)[1]) if '.' in name else 0
        if name.startswith('Ridge | gorge orchard '):k=('tree',idx)
        elif name.startswith('Ridge | fir '):k=('fir',idx//3 if 'spire' in name else idx)
        elif name.startswith('Ridge | bank shrubs'):k=('shrub',idx)
        else:continue
        groups.setdefault(k,[]).append(o)
    centers={}
    for k,members in groups.items():
        stem=next((o for o in members if 'trunk' in o.name),members[0])
        v=stem.location
        h=(v.z/.22 if k[0]=='tree' else v.z/.19 if k[0]=='fir' else 2.2)
        R=h*.435 if k[0]=='tree' else h*.297 if k[0]=='fir' else 1.79
        centers[k]=(v.x,v.y,h,R)
    def clear(x,y,h,R):
        for p,q in legs:
            if abs(p.x-x)>R+6 or abs(p.y-y)>R+6:continue
            if (x-p.x)**2+(y-p.y)**2<(2.63 if h>3 else R+1.95)**2:return False
            for z in (.32*h,.65*h,h):
                if z>q.z+.57:continue
                t=min(1.,max(.0,(z-p.z)/max(.1,q.z-p.z)))
                ax=p.x+(q.x-p.x)*t;ay=p.y+(q.y-p.y)*t
                if (x-ax)**2+(y-ay)**2<(1.16+R)**2:return False
        return True
    moved=0
    for key,group in groups.items():
        x,y,h,R=centers[key]
        if clear(x,y,h,R):continue
        solved=False
        for j in range(1,15):
            for i in range(16):
                a=i*pi/8+.21*j
                xx=x+1.01*j*cos(a);yy=y+1.01*j*sin(a)
                if not (125+R<xx<425-R and 221+R<yy<327-R):continue
                if 190<xx<254 and yy<234:continue
                if ((xx-337)/46)**2+((yy-266)/29)**2<1 or (xx>367 and 251<yy<273):continue
                if not clear(xx,yy,h,R):continue
                if any((xx-u)**2+(yy-v)**2<(.60*(r+R))**2 for k,(u,v,g,r) in centers.items() if k!=key):continue
                if any((xy.x-xx)**2+(xy.y-yy)**2<(R+2.14)**2 and xy.z<h+4 for xy,*rest in track[::2]):continue
                for o in group:o.location+=_p(xx-x,yy-y,0)
                centers[key]=xx,yy,h,R;moved+=1;solved=True;break
            if solved:break
    c['grove_clearances']=moved

def _lookout(c):
    b=_Parts(c,'Windrose | star charts')
    p=_p(322,186,14.034)
    for i in range(24):
        u,v=_e(i*pi/12),_f(i*pi/12)
        r=11.94
        b.box('deck rose',p+u*r,(.44 if i%3 else 1.38,.13,.035),
              'brass' if i%3 else 'cream',u,v)
    for i in range(8):
        u,v=_e(i*pi/4),_f(i*pi/4)
        q=p+u*14.51
        b.box('map shoe',q+_Z*.73,(.24,.33,1.43),'jade',u,v)
        b.box('enamel chart',q+_Z*1.48,(.681,1.41,.088),'cream',u,v)
        b.box('sky map',q+_Z*1.54,(.572,1.31,.049),'navy',u,v)
        for j in range(5):
            b.disk('constellation',q+_Z*1.577+v*((j-2)*.228)+u*(.13*sin(j*1.83+i)),.038,.025,'gold',7)
    # Weathervane over the central flysheet, intentionally separate with the canopy.
    b.bake()
    r=_Parts(c,'ROOF_Windrose_Weathervane')
    q=_p(322,186,25.56)
    r.rail('direction ring',_arc(q,1.41,0,_tau,32),.074,'brass',7)
    r.bar('constant star',q-_X*2.1,q+_X*2.07,.108,'deep_jade',8)
    for s in (-1,1):r.bar('needle',q+_X*1.04+_Y*s*.461,q+_X*2.17,.116,'gold',8,.065)
    r.bake()

def build():
    """Add detail in-place to the respective existing asset collections."""
    jobs=(('switchyard',_station),('needle',lambda c:_folded_shade(c,'Needle',146,135.6,25.38,9.73,4,'coral')),
          ('sundial',lambda c:_threshold(c,218,144.13,'S U N D I A L','terra')),
          ('astrolabe',lambda c:_threshold(c,317,143.36,'O R B I T','navy')),
          ('kites',lambda c:_threshold(c,393,143.73,'K I T E S','jade')),
          ('relay',_arcade),('mistral',_cafe),('aid',_infirmary),('jade-falls',_falls),('windrose',_lookout),('boulevards',_clear_grove))
    result=[]
    for slug,fn in jobs:
        c=_coll(slug)
        if c is None or c.get('ridge_detail'):continue
        fn(c);c['ridge_detail']='Enamel and brass close-view pass';result.append(slug)
    return result
