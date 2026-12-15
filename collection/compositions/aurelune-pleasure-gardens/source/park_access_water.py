"""Harbourside and children's boarding details. Apply after water_detail before
motion_water. Closed gates, retracted slips: presentation art, not dispatch logic."""
from park_common import *
from math import hypot

def _bay(c,x,y,s,z0,z1,w,n,L,stack,gate=True):
    """y is the lip of the landside waiting area. Local +v faces the craft."""
    N='Slip | '
    def p(u,v,z):return (x+u,y+s*v,z)
    def part(label,u,v,h,a,b,d,m):
        return box(N+label,p(u,v,h),(a,b,d),m,c)
    run=.318 if gate else .265
    tread=(z1-z0)/n
    for i in range(n):
        h=(i+1)*tread;v=-L-run*(n-i-.5)
        part('sandstone riser',0,v,z0+h/2,w,run,h,'limestone')
        part('non slip edge',0,v-.5*run+.05,z0+h+.006,w-.058,.068,.012,'copper')
    part('boarding plinth',0,-L*.5,(z0+z1)*.5,w,L,z1-z0,'jade')
    part('teak landing',0,-L*.5,z1+.012,w+.013,L,.024,'lightwood')
    for i in range(4):
        part('brass grip',0,-.10-i*.15,z1+.028,w-.13,.026,.008,'brass')
    for a in (-1,1):
        u=a*(w/2-.087)
        end=-.119 if gate else -L-.06
        for v,h in ((-L-n*run+.10,z0+tread),(-L-.06,z1))+(((-.119,z1),) if gate else ()):
            beam(N+'rail standard',p(u,v,h),p(u,v,h+.90),.055,'jade',c,8)
        tube(N+'continuous rail',[p(u,-L-n*run+.10,z0+tread+.90),p(u,end,z1+.90)],.051,'brass',c)
        if not gate:continue
        ico(N+'standby lamp',p(u,-.119,z1+.997),.098,'light',c,1)
    if gate:
        # The slide-out leaves are nested inside the shore plinth, never
        # permanently bridged through moving vehicles in the show loop.
        for i in range(stack):
            part('nested teak leaf',0,-L*.49+.037*i,z1-.054-.068*i,w-.38-.070*i,L*.96,.055,'wood')
            part('retracted sill',0,.018+.037*i,z1-.054-.068*i,w-.38-.070*i,.060,.065,'gold')
        for h in (.27,.78):
            beam(N+'hinged stop bar',p(-w/2+.09,-.12,z1+h),p(w/2-.127,-.12,z1+h),.048,'brass',c,10)
        part('gate enamel',0,-.118,z1+.525,w-.39,.088,.366,'deep_jade')
        for i in range(5):
            part('gate inlay',(i-2)*.21,-.170,z1+.521,.081,.027,.27,'ivory' if i%2 else 'gold')
        for h in (.25,.78):
            cyl(N+'gate hinge',p(-w*.5+.088,-.119,z1+h),.092,.162,'copper',c,10)

def _logs(c):
    for x in (164.52,171.48):
        for s,y in ((1,-174.10),(-1,-167.94)):
            _bay(c,x,y,s,1.34,2.166,2.42,5,1.54,2)
    c['boarding_visual']='Opposed stepped landing pairs, retracted bridge leaves over channel coping. Show loop only.'

def _raft(c):
    _bay(c,397,-177.05,1,1.24,1.874,3.16,4,1.68,3)
    for s in (-1,1):
        x=397+s*2.43
        fence('Slip | queue lane',[(x,-184.4,1.24),(x,-180.4,1.24),(x,-177.32,1.24)],c,1.07,2,'jade')
    c['boarding_visual']='Centreline stair with folded telescopic slip and closed berth gate.'

def _rose(c):
    _bay(c,406,-239.47,-1,.815,2.226,2.82,8,1.39,2)
    # The outer section straddles three concentric paving tiers.
    box('Slip | bonded plinth',(406,-237.47,.555),(2.813,3.926,.523),'stone',c)
    for j in range(2):
        box('Slip | curb step',(406,-235.36+j*.295,.51+.051*(2-j)),(2.854,.295,.102*(2-j)),'lightwood',c)
    for s in (-1,1):
        fence('Slip | pier entry',[(406+s*1.65,-235.25,.484),(406+s*2.18,-232.45,.267)],c,1.02,1.54,'brass')
    c['boarding_visual']='North side berth outside circular sailing path. Show loop does not stop.'

def _galleon(c):
    # Break the ship-side ornamental guard into two fixed halves and a
    # closed central leaf. Carvel pieces are attached to the swinging hull.
    for o in list(c.objects):
        if not o.name.startswith('Galleon | rail') or o.type!='CURVE':continue
        sp=o.data.splines[0];pts=[tuple(v.co.xyz) for v in sp.points]
        if len(pts)!=41 or pts[20][1]<-267 or pts[20][2]<7.4:continue
        matkey='cream' if pts[20][2]<8.0 else 'brass'
        o.data.splines.clear()
        for run in (pts[:20],pts[21:]):
            sp=o.data.splines.new('POLY');sp.points.add(len(run)-1)
            sp.points.foreach_set('co',[u for p in run for u in (*p,1.)])
        beam('Carvel | hinged rail',pts[19],pts[21],.093,matkey,c)
        for p in (pts[19],pts[21]):
            ico('Carvel | latch shoe',p,.19,'copper',c,1)
    for i in (-1,0,1):
        xx=335+i*1.98
        for j in range(3):
            yy=-258.99-.078*j
            box('Slip | stowed brow',(xx,yy,5.405-.14*j),(1.87-.13*j,.172,.114),'jade',c)
            box('Slip | telescopic nose',(xx,yy-.09,5.405-.14*j),(1.73-.13*j,.04,.093),'brass',c)
        for s in (-1,1):
            beam('Slip | folding ram',(xx+s*.71,-258.91,5.23),(xx+s*.71,-257.85,4.67),.094,'copper',c)
            beam('Slip | shore bracket',(xx+s*.71,-257.85,4.67),(xx+s*.71,-257.85,5.25),.10,'jade',c)
    c['boarding_visual']='Closed centre gunwale leaf and nested gangways shown in the stowed state. No boarding simulation.'

def _bees(c):
    box('Slip | threshold',(-404,27.048,.2635),(2.79,.716,.167),'limestone',c)
    _bay(c,-404,29.264,1,.347,1.369,2.76,6,.65,0,False)
    c['boarding_visual']='Landside steps outside the low-level sweep. Boarding is not animated.'

def _whales(c):
    # Side saddles: each flight is parallel to, not underneath, the rocker.
    for stop in [o for o in c.objects if o.name.startswith('Whales | buffer')]:
        stop.location.y=min((-32.,-37.,-42.),key=lambda y:abs(y-stop.location.y))-1.32
    for i,cy in enumerate((-32.,-37.,-42.)):
        for s in (-1,1):
            x=150+s*5.73;y=cy+1.902;h=(1.446,1.563,1.613)[i];z0=.26
            for j in range(7):
                xx=x+s*(.815+(6.5-j)*.265);dz=(h-z0)*(j+1)/7
                box('Slip | whale step',(xx,y,z0+.5*dz),(.265,1.043,dz),'lightwood',c)
                box('Slip | grip',(xx+s*.085,y,z0+dz+.009),(.037,1.014,.018),'copper',c)
            box('Slip | saddle landing',(x,y,(z0+h)/2),(1.63,1.043,h-z0),'jade',c)
            box('Slip | saddle tread',(x,y,h+.016),(1.63,1.043,.032),'lightwood',c)
            for xx,z in ((x-s*.705,h),(x+s*.753,h),(x+s*2.55,z0+.17)):
                beam('Slip | step post',(xx,y+.45,z),(xx,y+.45,z+.72),.042,'jade',c,8)
            tube('Slip | step rail',[(x-s*.705,y+.45,h+.72),(x+s*.753,y+.45,h+.72),(x+s*2.55,y+.45,z0+.89)],.048,'brass',c)
    c['boarding_visual']='Six side flights aligned to low saddles; no boarding simulation.'

def _derby(c):
    # Roll axes are normal to the centreline rather than offset in world X.
    # Each lane gets an unbroken centreline from the outer lift back around
    # the handwheel. Front catch and return are represented, not simulated.
    objs=list(c.objects)
    for o in objs:
        if o.name.startswith(('Derby | return rail','Derby | color rail','Derby | ball lift')):
            bpy.data.objects.remove(o,do_unlink=True)
        elif o.name.startswith('Derby | waiting marble'):
            o.scale=(.176,)*3;o.location.z=2.139
        elif o.name.startswith('Derby | rolling marble'):
            o.scale=(.176,)*3;o.location.z+=.1458
    for x,m in ((-6.48,'terra'),(0.,'teal'),(6.48,'gold')):
        def p(u,v,z):return (-150-x-u,-36-v,z)
        def pt(t,r):
            d=1.64*4*pi*cos(4*pi*t)/10.41;k=r/hypot(1,d)
            return p(1.64*sin(4*pi*t)+k,-4.32+10.41*t-d*k,1.71+2.03*t)
        for s in (-1,1):
            tube('Derby | paired rail',[pt(j/140,s*.145) for j in range(141)],.043,'cream',c)
            tube('Derby | outer rail',[pt(j/140,s*.33) for j in range(141)],.052,m,c)
            path=[(0,-4.32,1.71),(-.61,-4.628,1.631),(-1.28,-4.75,1.585),(-1.96,-4.61,1.54),(-2.41,-4.16,1.53),(-2.41,6.36,3.71),(-2.16,6.87,3.91),(-1.66,7.,3.98),(.85,7.,3.91),(1.085,6.75,3.87),(.89,6.49,3.84),(0.,6.09,3.74)]
            rail=[pt(0,s*.145)]
            for j,(u,v,z) in enumerate(path[1:-1],1):
                a,b,_=path[j-1];d,e,_=path[j+1]
                m0=Vector((a-u,b-v));m1=Vector((d-u,e-v))
                m0.normalize();m1.normalize();q=(m1-m0).normalized()
                offset=.145*s/q.dot(m1)
                rail.append(p(u-q.y*offset,v+q.x*offset,z))
            tube('Derby | continuous return',rail+[pt(1,s*.145)],.043,m,c)
        ring('Derby | pocket lip',p(2.05,-4.1,2.),.716,.056,'brass',c,n=20)
        for i in range(6):
            v=-3.97+i*1.965
            h=1.53+2.18*(v+4.16)/10.52
            beam('Derby | lift post',p(-2.41,v,1.-.033*v),p(-2.41,v,h-.076),.063,'jade',c,8)
            beam('Derby | lift shoe',p(-2.61,v,h-.076),p(-2.21,v,h-.076),.056,'brass',c,8)
        beam('Derby | feeder axle',p(0,-4.71,1.19),p(-1.28,-4.71,1.19),.071,'copper',c,10)
        cyl('Derby | feeder roller',p(-1.28,-4.71,1.19),.34,.31,'jade',c,14,rotation=(pi/2,0,0))
    c['boarding_visual']='Three continuous coloured return channels with handwheel rollers. Static tabletop exhibit only.'

def build():
    for slug,fn in (('tide-cloud-flume',_logs),('tide-reef-rapids',_raft),('tide-galleon',_galleon),('tide-wind-rose',_rose),('promenade-honey-lift',_bees),('promenade-whale-rockers',_whales),('promenade-pebble-derby',_derby)):
        c=bpy.data.collections.get('asset__'+slug)
        if c is not None and 'boarding_visual' not in c:fn(c)
