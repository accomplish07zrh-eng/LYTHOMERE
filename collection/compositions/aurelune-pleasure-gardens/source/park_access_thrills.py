"""Ridge | pedestrian access retrofit. Call after thrill_detail, before motion.
Only registered stationary barriers are edited; each moving train and vehicle
remains on the validated trajectory. These are exhibition models, not drawings
for amusement-ride construction, crowd handling or operating procedures.
"""
from zone_thrills import _Parts,_e,_f,_X,_Y,_Z,_arc,_tau
from park_common import *
from math import pi

def _find(c,name):
    return [o for o in c.objects if o.name.startswith(name)]

def _redraw(c,names,count):
    original=[o for o in c.objects if o.type=='MESH' and o.name.startswith(names)]
    if len(original)!=count:raise RuntimeError('Unexpected barrier anatomy '+str([o.name for o in original]))
    for ob in original:bpy.data.objects.remove(ob,do_unlink=True)

def _flight(b,start,axis,w,run,rise,n,under=.17):
    # Top reference for the first tread is one riser above the lower landing.
    p=Vector(start); side=axis.cross(_Z); u=run/n; h=rise/n
    for i in range(n):
        v=p+axis*(u*(i+.5))+_Z*(h*(i+1))
        b.box('stair slabs',v-_Z*.103,(w,u+.012,.206),'sandstone',side,axis)
        b.box('brass nosings',v-axis*(.418*u)+_Z*.006,(w-.02,.052,.014),'brass',side,axis)
    for s in (-1,1):
        q=p+side*s*(w/2-.102);end=q+axis*run+_Z*rise
        b.bal('stair banister',[q+_Z*h,end],1.15,1.76,'deep_jade')
        b.bar('raking stringer',q-_Z*.12,end-_Z*.25,.166,'jade')
        if run>3.:
            for t in (.41,.84):
                top=q.lerp(end,t)-_Z*.21
                lo=top.copy();lo.z=under
                if top.z>lo.z+.14:b.bar('stringer supports',lo,top,.115,'copper',8)

def _exit(c):
    _redraw(c,('Skyloom Terminal / edge posts /','Skyloom Terminal / edge rails /'),3)
    b=_Parts(c,'Skyloom | North exit')
    for a,d in ((195.,240.49),(243.51,249.)):
        b.bal('upper guard',[(a,228.68,6.81),(d,228.68,6.81)])
    for a,d in ((195,198),(204,240),(246,249)):
        b.bal('south guard',[(a,209.32,6.81),(d,209.32,6.81)])
    # A pair of 19-riser flights separated by a full-width rest. The low
    # egress lane runs BETWEEN the piers at x=220 and x=224, below the rail.
    z0=.183;dz=(6.81-z0)*.5;zm=z0+dz
    def landing(x1,x2,z):
        b.box('landing',((x1+x2)*.5,230.60,z-.153),(x2-x1,2.94,.306),'ivory')
        for x in (x1+.23,x2-.23):
            for y in (229.37,231.83):
                b.disk('pier',(x,y,(z-.30)/2),.137,z-.30,'jade',9)
                b.disk('pier shoe',(x,y,.33),.237,.59,'brass',9)
    landing(240.49,243.51,6.81);landing(231.63,234.13,zm)
    b.box('threshold',(242,228.99,6.703),(3.02,.286,.218),'jade')
    _flight(b,(234.13,230.60,zm),_X,2.94,6.36,dz,19)
    _flight(b,(225.27,230.60,z0),_X,2.94,6.36,dz,19)
    b.bal('return rail',[(240.49,228.68,6.81),(240.49,229.235,6.81)])
    b.bal('upper guard',[(243.51,228.68,6.81),(243.51,231.97,6.81),(240.49,231.97,6.81)])
    for yy in (229.235,231.97):b.bal('rest guard',[(231.63,yy,zm),(234.13,yy,zm)])
    for y in (229.37,231.82):
        b.bar('floor beams',(240.57,y,6.41),(243.42,y,6.41),.135,'deep_jade')
    b.box('crosswalk',(222.72,230.60,z0-.061),(5.1,2.94,.122),'limestone')
    b.box('street link',(222,222.795,z0-.061),(2.86,12.67,.122),'limestone')
    for s in (-1,1):
        x=222+s*1.334
        b.box('walk stripe',(x,222.815,z0+.007),(.069,12.58,.012),'copper')
        b.bal('underpass guard',[(x,220.71,z0),(x,228.72,z0)],.995)
    for y in (217.33,220.63,224.61,227.82,230.48):
        for d in (-1,1):
            b.bar('exit arrows',(222,y,z0+.018),(222+.43*d,y+.41,z0+.018),.033,'jade',6)
    for y in (222.92,225.84):
        b.box('underpass opal',(222,y,5.442),(1.88,.316,.205),'light')
    b.bake()
    c['north_exit_xyz']=[242.,228.68,6.81]
    c['north_exit_path']='242,228.68 > 242,230.60 > 232.88,230.60 > 222,230.60 > 222,216.46'
    c['north_exit_risers']=38

def _bumpers(c):
    # Existing spectator barrier and two impact strip batches combine the
    # four edges. Restore three intact sides; split only the east threshold.
    _redraw(c,('Relay Hall / impact rail /','Relay Hall / impact cap /','Relay | exhibition joinery / spectator rail /'),4)
    b=_Parts(c,'Relay Hall | east gate')
    for yy in (173.56,190.44):
        b.box('side cushion',(219,yy,1.18),(37,.52,.94),'rubber')
        b.box('side cap',(219,yy,1.67),(37,.53,.09),'terra')
    for x,a,d in ((200.7,173.755,190.245),(237.3,173.755,176.925),(237.3,180.075,190.245)):
        b.box('end cushion',(x,(a+d)/2,1.17),(.52,d-a,.91),'rubber')
        b.box('end cap',(x,(a+d)/2,1.64),(.53,d-a,.12),'brass')
    for x,a,d in ((199.53,175.32,188.6),(238.47,175.32,176.925),(238.47,180.075,188.6)):
        b.bar('gallery rail',(x,a,1.879),(x,d,1.879),.08,'copper',7)
    for s in (-1,1):
        y=178.5+1.63*s
        b.disk('side post',(238.47,y,1.285),.122,1.205,'jade',10)
        b.disk('side trim',(238.47,y,1.898),.145,.127,'brass',10)
        b.box('guide channel',(237.61,y,2.65),(.24,.195,3.94),'jade')
        b.box('brass runner',(237.49,y,2.641),(.082,.087,3.89),'brass')
        b.bar('gate roll',(237.21,y,4.35),(237.76,y,4.35),.272,'copper',12)
        b.bar('threshold rails',(237.61,y,1.83),(238.47,y,1.83),.073,'brass')
        b.disk('gate signal',(237.6,y,4.807),.166,.399,'light',10)
    b.box('raised liftgate',(237.32,178.5,3.914),(.48,3.106,.912),'rubber')
    b.box('gate header',(237.54,178.5,4.54),(.424,3.64,.241),'deep_jade')
    for i in range(7):
        b.box('warning tile',(237.571,177.18+i*.44,3.69),(.031,.236,.286),'peach' if i%2 else 'terra')
    # 140 mm change from boardwalk to rink via short chamfered sill.
    b.facet('inclined sill','lightwood',[(236.993,177.042,.826),(239,177.042,.688),(239,179.958,.688),(236.993,179.958,.826)],.14)
    _flight(b,(242.15,178.5,.151),-_X,2.9,1.93,.534,3,.15)
    b.bake()
    c['side_gate_xyz']=[237.3,178.5,.824]
    c['gate_note']='East boarding threshold, raised for visual inspection; not a simulated interlock.'

def build():
    changed=[]
    for slug,fn in (('switchyard',_exit),('relay',_bumpers),('needle',_needle),('kites',_stowed),('sundial',_stowed),('astrolabe',_stowed)):
        c=bpy.data.collections.get('asset__ridge-'+slug)
        if c is not None and not c.get('access_edition'):
            fn(c);c['access_edition']='North return & east boarding / 1.0';changed.append(slug)
    return changed

def _needle(c):
    # The animation approaches a real annular transfer deck near its rest pose.
    # Keep its inside lip OUTSIDE the outermost 5.86 m ring at every frame.
    P=Vector((146,105,0));z=6.875
    b=_Parts(c,'Ridge | induction / Needle')
    b.band('ring girder',P+_Z*(z-.198),6.29,9.42,0,_tau,'jade',.39,72)
    b.band('boarding deck',P+_Z*z,6.25,9.44,0,_tau,'lightwood',.201,72)
    b.band('noseline',P+_Z*(z+.018),6.27,6.42,0,_tau,'gold',.023,72)
    b.band('warning line',P+_Z*(z+.014),6.66,6.76,0,_tau,'terra',.02,72)
    for i in range(24):
        a=i*_tau/24;r=_e(a);s=_f(a)
        q=P+r*7.44
        b.box('places',q+_Z*(z+.021),(.55,.41,.037),'jade' if i%2 else 'teal',r,s)
        for j in (-1,1):
            b.bar('arrow',q-r*.134+_Z*(z+.051),q+r*.126+s*j*.118+_Z*(z+.051),.026,'cream',6)
        a+=pi/24;r=_e(a)
        b.disk('indicator',P+r*6.538+_Z*(z+.024),.072,.031,'light',8)
        if i%2:continue
        f=P+r*7.77
        b.disk('shoe',f+_Z*1.407,.337,.355,'brass',9,.27)
        b.bar('colonnade',f+_Z*1.532,f+_Z*(z-.49),.229,'ivory',10,.198)
        for j in (-1,1):
            b.bar('fork',f+_Z*(z-2),f+r*j*1.164+_Z*(z-.528),.124,'copper',8)
    b.bal('rail',_arc(P+_Z*z,9.324,pi/2+.211,pi/2+_tau-.211,64),1.18,2.)
    _flight(b,(146,127.12,.19),-_Y,3.98,12.94,z-.19,38,.68)
    b.box('grip plate',(146,114.214,z+.014),(3.89,.422,.031),'jade')
    for s in (-1,1):
        for y in (127.69,129.62):
            b.disk('queue bulb',(146+s*1.88,y,1.482),.149,.178,'light',9)
        b.bal('way rail',[(146+s*1.88,127.15,.18),(146+s*1.88,129.62,.18)],1.214)
    b.box('approach',(146,128.86,.117),(4.39,5.16,.143),'limestone')
    b.bake()
    c['boarding_model']='Fixed annular gallery and 38 steps outside the travel cylinder. No people or gate logic.'
    c['boarding_altitude_m']=z

def _stowed(c):
    # Distinct home positions and concentric markings match each installation.
    # These compact transfer lifts show their COLLAPSED geometry only. There
    # is no keyframe on these stands, nor any claim of a boarding simulation.
    slug=c['asset_id'][6:]
    x,y,offset,theta,m,divisions={
     'sundial':(218,108,11.04,-13*pi/180,'terra',32),
     'kites':(393,108,14.72,0.,'jade',24),
     'astrolabe':(317,107,25.21,0.,'navy',6)
    }[slug]
    b=_Parts(c,'Ridge | induction / '+slug)
    R=_e(theta);N=_f(theta)
    P=Vector((x,y,0))+N*offset
    def q(x,y,z):return P+R*x+N*y+_Z*z
    depth=3.14;w=4.61;H=1.08
    b.box('lift recess',q(0,0,.282),(4.71,3.28,.111),'slate',R,N)
    b.box('lower bed',q(0,0,.364),(4.55,3.163,.123),'deep_jade',R,N)
    b.box('deck frame',q(0,0,H-.162),(w,depth,.181),m,R,N)
    b.box('landing',q(0,0,H-.046),(w-.068,depth-.04,.092),'lightwood',R,N)
    for s in (-1,1):
        for a in (-1,1):
            u=1.88*s+.087*a
            b.bar('collapsed scissors',q(u,-1.207*a,.475),q(u,1.207*a,.82),.075,'brass' if a<0 else 'copper',8)
            for t in (-1,1):
                p=q(u,1.207*t,.82 if a*t>0 else .475)
                b.bar('axle',p-R*.108,p+R*.108,.093,'jade',10)
        p=q(1.88*s,0,.648)
        b.bar('knee pin',p-R*.209,p+R*.209,.129,'ivory',10)
        b.bal('rails',[q(2.214*s,-1.433,H),q(2.214*s,1.437,H),q(1.612*s,1.437,H)],1.07,1.5)
        b.disk('beacon',q(2.214*s,-1.433,H+1.174),.124,.23,'light',8)
        b.disk('beacon hood',q(2.214*s,-1.433,H+1.324),.135,.083,m,10,.066)
        b.bar('gate hinge',q(.01*s,-1.465,H-.054),q(2.071*s,-1.465,H-.054),.131,'brass',9)
        b.box('folded bridge',q(1.048*s,-1.128,H+.037),(2.016,.71,.074),'ink',R,N)
        for j in range(6):
            b.box('warning patch',q(s*(.24+.314*j),-1.173,H+.082),(.15,.368,.023),'peach',_e(theta+.34),_f(theta+.34))
    _flight(b,q(0,3.223,.23),-N,3.276,1.664,H-.23,5,.23)
    if slug=='kites':
        for i in range(24):
            a=_tau*i/24
            if i==6:continue
            u,v=_e(a),_f(a);p=Vector((x,y,.26))+u*13.23
            b.box('chair mark',p,(1.28,.95,.056),'lightwood',u,v)
            b.box('chair inset',p+_Z*.037,(.814,.233,.026),m,u,v)
    if slug=='sundial':
        for s in (-1,1):
            a=pi/2+s*.608+theta;p=Vector((x,y,.25))
            b.band('clear mark',p,10.92,11.109,a-.269,a+.269,'terra',.03,16)
    if slug=='astrolabe':
        for j in range(6):
            a=pi/2+j*pi/3
            if j:b.band('alignment mark',Vector((x,y,.25)),24.91,25.23,a-.135,a+.135,'navy',.03,8)
    b.bake()
    c['boarding_xyz_m']=list(q(0,0,H))
    c['boarding_model']='Stowed transfer-platform exhibit, independent of the motion rig; no loading cycle or live boarding.'
