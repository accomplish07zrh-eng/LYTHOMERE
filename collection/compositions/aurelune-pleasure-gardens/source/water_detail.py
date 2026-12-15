"""Aurelune • close-range detail and clearance pass for 镜潮港.
Run build() after zone_water.build(), before motion_water.apply().
All additions stay in the existing individual facility collections.
"""
from park_common import *
from math import atan2,hypot,sqrt
from mathutils import Matrix, Quaternion
from random import Random

TAU=2*pi
PASS='HW_detail_v2'

def _collection(s):return bpy.data.collections.get('asset__tide-'+s)
def _pick(c,start):return [o for o in c.objects if o.name.startswith(start)]
def _only(c,start):
    g=_pick(c,start)
    if len(g)!=1:raise ValueError('Expected one '+start+' in '+c.name)
    return g[0]

class _Batch:
    """Group repeated inlay tesserae and individual leaves by actual material.
    Loose parts remain editable/separable without thousands of view-layer nodes."""
    def __init__(self):self.d={}
    def face(self,m,points):
        vs,fs=self.d.setdefault(m,([],[]))
        ids=tuple(range(len(vs),len(vs)+len(points)));vs.extend(points);fs.append(ids)
    def rect(self,m,x,y,z,w,d,a=0):
        self.face(m,[(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z) for u,v in ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))])
    def rim(self,m,x,y,z,r,w,sy=1.,n=64,lo=0.,hi=TAU):
        for i in range(n):
            a=lo+(hi-lo)*i/n;b=lo+(hi-lo)*(i+1)/n
            self.face(m,[(x+u*cos(t),y+u*sy*sin(t),z) for u,t in ((r-w,a),(r,a),(r,b),(r-w,b))])
    def blossom(self,x,y,z,r,m,n=6):
        for i in range(n):
            a=i*TAU/n
            self.face(m,[(x+u*r*cos(a)-v*r*sin(a),y+u*r*sin(a)+v*r*cos(a),z) for u,v in ((.12,0),(.54,-.24),(1,0),(.54,.24))])
    def finish(self,c,name):
        return [mesh(name+' | '+(m if isinstance(m,str) else m.name),v,f,c,m) for m,(v,f) in self.d.items()]

def _area(c,name,xyz,dest,size,power,color):
    attr=bpy.data.lights.new('INTERIOR_LIGHT_'+name,'AREA')
    attr.shape='DISK';attr.size=size;attr.energy=power;attr.color=color
    o=bpy.data.objects.new(attr.name,attr);c.objects.link(o)
    o.location=xyz;o.rotation_euler=(Vector(dest)-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
    o['presentation_only']=True
    return o

def _mosaic(c):
    x,y=157,-245
    b=_Batch()
    # The floor substrate and original plank seams top out at 1.045 m.
    for r,w,m in ((3.32,.08,'brass'),(3.21,.24,'jade'),(2.93,.049,'gold'),(2.83,.045,'terra'),(.93,.09,'copper'),(.79,.32,'jade')):
        b.rim(m,x,y,1.047,r,w,.91,96)
    for i in range(48):
        a=i*TAU/48
        b.rect('cream' if i%2 else 'peach',x+3.09*cos(a),y+2.81*sin(a),1.048,.093,.155,a)
    for i in range(16):
        a=i*pi/8;r=2.69 if i%2==0 else 1.99
        def p(u,v):return (x+u*cos(a)-v*sin(a),y+.91*(u*sin(a)+v*cos(a)),1.048)
        b.face('deep_jade' if i%4==0 else 'jade' if i%2==0 else 'terra',[p(.96,0),p(1.45,-.22),p(r,0)])
        b.face('cream' if i%2==0 else 'peach',[p(.96,0),p(r,0),p(1.45,.22)])
    b.blossom(x,y,1.049,.43,'gold',8)
    for r,m in ((14.93,'wood'),(15.12,'brass'),(15.64,'deep_jade')):
        b.rim(m,x,y,1.048,r,.074,.712,112)
    for i in range(84):
        a=i*TAU/84
        b.rect('jade' if i%3 else 'terra',x+15.32*cos(a),y+10.90*sin(a),1.048,.12,.35,a)
    b.finish(c,'Bistro | compass marquetry')

def _tea_cart(c):
    # A mobile dessert trolley, to the right of the north entry, outside its
    # 2.4 m centre band. Rounded green service handles and turning casters.
    x=159.21;y=-240.50;z=1.046;a=-.33
    def pt(u,v,h):return (x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z+h)
    for u in (-.704,.704):
        for v in (-.353,.353):
            beam('Tea cart | wheel',pt(u,v-.057,.106),pt(u,v+.057,.106),.101,'ink',c,14)
            beam('Tea cart | hub',pt(u,v-.068,.106),pt(u,v+.068,.106),.043,'brass',c,10)
            cyl('Tea cart | uprights',pt(u,v,.662),.035,.925,'gold',c,10)
            ico('Tea cart | cap',pt(u,v,1.145),.058,'brass',c,1)
    for h in (.276,1.055):
        box('Tea cart | oak tray',pt(0,0,h),(1.59,.855,.069),'darkwood',c,.025,a)
        box('Tea cart | enamel inlay',pt(0,0,h+.04),(1.49,.79,.018),'mint' if h>.5 else 'cream',c,rot=a)
    for v in (-.353,.353):
        tube('Tea cart | cane handle',[pt(u,v,h) for u,h in ((.69,1.05),(.83,1.20),(.95,1.22))],.036,'brass',c)
    beam('Tea cart | grip',pt(.95,-.353,1.22),pt(.95,.353,1.22),.045,'wood',c,10)
    for u in (-.45,0,.45):
        for j in range(5):
            cyl('Tea cart | stacked china',pt(u,.04,.35+j*.047),.177,.046,'white',c,18,.19)
    # Porcelain teapot with toroidal handle, two cups and gold rims.
    ico('Tea cart | jasmine pot',pt(.42,-.03,1.287),(.205,.189,.19),'cream',c,3)
    cyl('Tea cart | lid',pt(.42,-.03,1.449),.151,.057,'jade',c,20,.111)
    ico('Tea cart | lid knob',pt(.42,-.03,1.511),.052,'gold',c,2)
    tube('Tea cart | curved spout',[pt(u,-.03,h) for u,h in ((.305,1.24),(.19,1.269),(.136,1.41),(.071,1.432))],.048,'ivory',c)
    tube('Tea cart | pot handle',[pt(.576+.14*cos(t),-.03,1.30+.127*sin(t)) for t in [pi*(i/14-.5) for i in range(15)]],.034,'gold',c)
    for u,v in ((.10,.216),(-.075,.102)):
        cyl('Tea cart | saucer',pt(u,v,1.118),.124,.029,'white',c,16)
        cyl('Tea cart | teacup',pt(u,v,1.193),.065,.137,'ivory',c,16,.091)
        cyl('Tea cart | tea',pt(u,v,1.267),.078,.008,'wood',c,16)
        ring('Tea cart | rim',pt(u,v,1.272),.089,.007,'gold',c,n=16)
    # Alternating strawberry and buttercream layers with berries on top.
    for j,(r,h,m) in enumerate(((.313,1.13,'white'),(.269,1.17,'terra'),(.259,1.22,'cream'),(.25,1.27,'rose'),(.246,1.32,'white'))):
        cyl('Tea cart | layer cake',pt(-.431,-.014,h),r,.043 if j==0 else .053,m,c,28)
    for i in range(8):
        t=i*TAU/8
        ico('Tea cart | berry',pt(-.431+.176*cos(t),-.014+.176*sin(t),1.388),(.053,.044,.062),'red',c,2)
        ico('Tea cart | mint leaf',pt(-.423+.144*cos(t),-.003+.144*sin(t),1.425),(.043,.021,.017),'jade',c,1)

def _coffee(c):
    # All equipment sits on the existing 2.315 m high slab.
    x=148.02;y=-246.27;z=2.315
    def p(u,v,w):return x+u,y+v,z+w
    box('Coffee | espresso base',p(0,0,.08),(1.21,1.56,.16),'ink',c,.048)
    box('Coffee | machine back',p(-.45,0,.465),(.32,1.54,.83),'deep_jade',c,.091)
    box('Coffee | polished head',p(0,0,.88),(1.04,1.62,.38),'jade',c,.076)
    box('Coffee | brass fascia',p(.53,0,.91),(.036,1.54,.234),'brass',c)
    for i in range(3):
        v=(i-1)*.45
        beam('Coffee | gauge',p(.547,v,.93),p(.578,v,.93),.084,'white',c,16)
        beam('Coffee | gauge hand',p(.58,v,.93),p(.58,v+.052,.961),.008,'ink',c,6)
    for v in (-.37,.37):
        cyl('Coffee | portafilter',p(.28,v,.636),.156,.133,'copper',c,16)
        beam('Coffee | portafilter grip',p(.31,v,.61),p(.736,v,.59),.046,'darkwood',c,8)
        cyl('Coffee | ceramic mug',p(.28,v,.261),.121,.196,'white',c,16,.14)
        cyl('Coffee | top mug',p(.14,v,1.174),.138,.222,'cream',c,16,.114)
    for i in range(11):box('Coffee | drip rack',p(.26,(i-5)*.135,.173),(.57,.031,.024),'brass',c)
    for v in (-2.42,1.53):
        box('Coffee | grinder',p(-.06,v,.259),(.71,.59,.519),'terra',c,.072)
        cone('Coffee | hopper',p(-.06,v,.77),.115,.311,.52,'glass',c,20)
        cyl('Coffee | hopper lid',p(-.06,v,1.05),.319,.067,'brass',c,20)
        beam('Coffee | dial',p(.282,v,.366),p(.35,v,.366),.09,'gold',c,12)
    for j in range(3):
        v=3.04+j*.72
        cyl('Coffee | pedestal',p(.07,v,.204),.073,.408,'brass',c,12)
        cyl('Coffee | cake plate',p(.07,v,.434),.32,.049,'cream',c,24)
        for k in range(5):
            t=k*TAU/5
            ico('Coffee | patisserie',p(.07+.17*cos(t),v+.17*sin(t),.544),(.104,.094,.113),('peach','coral','mint')[j],c,2)

def _restaurant(c):
    x,y=157,-245
    # The railing has four open bays. The two land-side arrivals also need
    # their centre baluster off the continuous walking axis.
    for post in _pick(c,'Terrace | post'):
        xx,yy,_=post.location
        if abs(xx-157)<.01 and yy>-230:
            post.location.xy=(161.22,-228.97)
            cyl('Terrace | north entry baluster',(152.78,-228.97,1.55),.081,1.16,'deep_jade',c,8)
        if abs(yy+245)<.01 and xx<136:
            post.location.xy=(134.82,-248.22)
            cyl('Terrace | west entry baluster',(134.82,-241.78,1.55),.081,1.16,'deep_jade',c,8)
    # Terrace tables move to the south-facing corner of each side bay;
    # shorten the two adjoining glazed spans, opening a 2.8 m side passage.
    for o in c.objects:
        if not o.name.startswith(('Bistro |','Chair |','Parasols |','Canvas sunshade |')):continue
        xx,yy=o.location.xy
        if abs(xx)<.001 and abs(yy)<.001:
            if o.type=='CURVE':
                pts=o.data.splines[0].points;xx=sum(p.co.x for p in pts)/len(pts)
            elif o.type=='MESH':
                pts=o.data.vertices;xx=sum(p.co.x for p in pts)/len(pts)
        if o.name.startswith(('Parasols |','Canvas sunshade |')) or (abs(xx-157)>17.13 and abs(xx-157)<21.33):
            o.location.y-=4.69
            continue
        if o.name.startswith(('Bistro | gallery post','Bistro | brass foot','Bistro | capital')) and abs(abs(yy+245)-1.276)<.1:
            o.location.x+=.1126*(1 if xx<157 else -1);o.location.y+=.352*(1 if yy>-245 else -1)
        elif o.name.startswith(('Bistro | stone sill','Bistro | polished cap','Bistro | glazed bay','Bistro | transom')) and abs(abs(yy+245)-2.521)<.1:
            o.location.x+=.0563*(1 if xx<157 else -1);o.location.y+=.176*(1 if yy>-245 else -1)
            width=max(v.co.x for v in o.data.vertices)-min(v.co.x for v in o.data.vertices)
            o.scale.x=(width-.3695)/width
    _mosaic(c);_tea_cart(c);_coffee(c)
    roof=_only(c,'ROOF_Tide | tide-bistro roof')
    def lid(o):
        o.parent=roof;o['removable_group']='tide-bistro roof';return o
    for h,rx,ry,t,m in [(7.11,16,11.4,.174,'copper'),(7.08,13.,9.3,.11,'brass'),(7.11,7.21,5.16,.093,'brass')]:
        lid(tube('ROOF_Tide | ceiling ovolo',[(x+rx*cos(a),y+ry*sin(a),h) for a in [i*TAU/84 for i in range(84)]],t,m,c,True))
    # A pleated crest crowns every glass bay and the four clear openings.
    for i in range(28):
        a=(i-.5)*TAU/28;b=a+TAU/28
        def p(t,h,rad=15.83):
            return (x+rad*((1-t)*cos(a)+t*cos(b)),y+rad*.7125*((1-t)*sin(a)+t*sin(b)),h)
        lid(tube('ROOF_Tide | festoon braid',[p(j/12,6.67-.52*sin(pi*j/12)) for j in range(13)],.053,'gold',c))
        vs=[]
        for j in range(13):
            t=j/12;rad=15.85+.064*cos(j*pi)
            vs.extend((p(t,7.26,rad),p(t,6.72-.52*sin(t*pi),rad)))
        lid(mesh('ROOF_Tide | scalloped valance',vs,[(j*2,j*2+1,j*2+3,j*2+2) for j in range(12)],c,'mint' if i%2 else 'jade'))
        lid(ico('ROOF_Tide | tassel',p(.5,6.01),(.084,.084,.148),'gold',c,2))
    # Cutlery and individual dessert courses, all physically placed on existing china.
    for i,plate in enumerate(_pick(c,'Bistro | porcelain plate')):
        px,py,pz=plate.location
        if i>=24:continue
        ox,oy=[(-5,-6),(5,-6),(-5,6),(5,6),(10.4,2.8),(10.4,-2.8)][i//4]
        a=atan2(py-y-oy,px-x-ox)
        def local(u,v,h):return (px+u*cos(a)-v*sin(a),py+u*sin(a)+v*cos(a),pz+h)
        box('Bistro | folded cutlery',local(.045,-.251,.028),(.233,.032,.015),'brass',c,rot=a)
        cyl('Bistro | petit four',local(0,0,.054),.114,.062,('peach','terra','lightwood')[i%3],c,12)
        cyl('Bistro | icing',local(0,0,.096),.111,.026,'white',c,12)
        ico('Bistro | berry',local(.023,-.012,.143),(.046,.04,.041),'red',c,1)
    # Original glass panes and terrace openings remain intact.
    for i in (1,4,10,13,15,18,24,27):
        a=i*TAU/28;xx=x+14.31*cos(a);yy=y+10.17*sin(a)
        cyl('Bistro | planter',(xx,yy,1.43),.41,.783,'cream',c,14,.54)
        cyl('Bistro | planter ring',(xx,yy,1.84),.555,.091,'brass',c,14)
        for j in range(6):
            u=j*TAU/6
            ob=ico('Bistro | aspidistra',(xx+.26*cos(u),yy+.26*sin(u),2.12+.08*sin(j*3)),(.127,.235,.58),'leaf' if j%2 else 'jade',c,1)
            ob.rotation_euler=(0,.65,u)
    for i in range(8):
        a=i*TAU/8
        for s in (-1,1):
            lid(tube('ROOF_Tide | bronze fan rib',[(x+r*cos(a+s*.15*sin(t*pi)),y+r*sin(a+s*.15*sin(t*pi)),7.05-.15*sin(t*pi)) for t,r in [(j/13,2+3.3*j/13) for j in range(14)]],.045,'brass',c))
    # Local lamps under the opaque roof, never exported as glTF lights.
    for light in (_area(c,'TIDE_MAIN',(158,-244,6.79),(159,-244,1.02),8.6,1860,(1.,.821,.628)),
                  _area(c,'TIDE_BAR',(150,-245,5.74),(147.6,-245,2.02),4.31,705,(1.,.737,.52))):
        light.parent=roof

def _repin(o,a,b):
    """Re-pin a primitive round tube while preserving its original shared mesh."""
    a=Vector(a);b=Vector(b);d=b-a
    length=max(v.co.z for v in o.data.vertices)-min(v.co.z for v in o.data.vertices)
    o.location=(a+b)/2;o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    o.scale.z=d.length/length

def _remap_beam(o,fn):
    z0=min(v.co.z for v in o.data.vertices);z1=max(v.co.z for v in o.data.vertices)
    a=fn(*(o.matrix_basis@Vector((0,0,z0))));b=fn(*(o.matrix_basis@Vector((0,0,z1))))
    _repin(o,a,b)

def _slides(c):
    """A pair of free, uninterrupted internal water lanes.
    Original vertical blockout axes coincide with the lower turns. Move
    masts *outside* both channels; add cantilevers ending at existing saddles.
    The launch deck stops at the cut line rather than covering the chute."""
    x,y=324,-124
    def support(xx,yy):
        dx,dy=xx-x,yy-y
        r=hypot(dx,dy)
        rr=12.79 if r<19 else (26.88 if dx>9. and dy<-9. else 25.15)
        return x+rr*dx/r,y+rr*dy/r
    for footing in _pick(c,'Waterslide | splayed base'):
        xx,yy,_=footing.location
        footing.location.xy=support(xx,yy)
    for mast in _pick(c,'Waterslide | spine'):
        xx,yy,h=mast.location;xx,yy=support(xx,yy);top=2*h-1.49
        _repin(mast,(xx,yy,0),(xx,yy,top))
        cyl('Slide works | saddle cap',(xx,yy,top),.47,.21,'copper',c,12)
        cyl('Slide works | socket',(xx,yy,.76),.51,.31,'jade',c,12)
    for r in (16,22):
        for i in range(0,181,10):
            a=pi/2-4.5*pi*i/180
            xx,yy=x+r*cos(a),y+r*sin(a)
            u,v=support(xx,yy)
            h=24-19.8*i/180-1.64
            beam('Slide works | outrigger',(u,v,h),(xx,yy,h),.219,'jade',c,10)
            beam('Slide works | knee',(u,v,max(.76,h-2.54)),(xx,yy,h),.164,'copper',c,10)
            cyl('Slide works | collar',(u,v,h),.417,.36,'gold',c,12)
            cyl('Slide works | bearing',(xx,yy,h),.324,.31,'jade',c,12)
    # Single, continuous entrance edge against the two start positions.
    deck=_only(c,'Launch | high deck')
    deck.location.xy=(316.75,-100.95);deck.scale.xy=(14.5/21,17.9/16)
    for o in _pick(c,'Launch | post'):
        xx,yy,z=o.location
        o.location.xy=(323.23 if xx>328 else xx,-98.0 if yy<-91 else yy)
    for o in _pick(c,'Launch | shaded column'):
        if o.location.x>328:o.location.x=322.4
    def maprail(xx,yy,z):
        return (xx if xx<=321 else 321+(xx-321)*.328,
                yy if yy>=-98 else yy+(yy+98)*.19,z)
    for ob in _pick(c,'Launch | platform rail'):_remap_beam(ob,maprail)
    for i,o in enumerate(_pick(c,'Launch | truss')):
        yy=-98 if i%2==0 else -80;v=-80 if i%2==0 else -98
        _repin(o,(310,yy,i*3),(310,v,(i+1)*3))
        beam('Launch works | east truss',(323.23,v,i*3),(323.23,yy,(i+1)*3),.151,'jade',c,10)
        beam('Launch works | tie',(310,yy,i*3+.16),(323.23,yy,i*3+.16),.17,'copper',c,10)
    for u in (310,316.2,323.23):
        beam('Launch works | under-deck beam',(u,-109.79,23.52),(u,-91.91,23.52),.209,'deep_jade',c,10)
        if u!=316.2:
            beam('Launch works | cantilever',(u,-98,18.89),(u,-109.63,23.54),.214,'copper',c,10)
    for v in (-105,-94):
        beam('Launch works | canopy tie',(311,v,28.22),(329,v,28.22),.177,'wood',c,10)
        beam('Launch works | canopy knee',(322.4,v,26.1),(328.94,v,28.22),.17,'wood',c,10)
    for v in (-109.64,-105.08,-99.86):
        beam('Launch works | divider',(319.41,v,25.02),(323.94,v,25.02),.09,'gold',c)
        for u in (319.41,323.94):cyl('Launch works | queue post',(u,v,24.52),.082,1.08,'jade',c,8)
    for xx,yy in ((324,-108),(324,-102)):
        tube('Launch works | arched start guide',[(xx-.12,yy+1.57*cos(a),25.58+1.53*sin(a)) for a in [pi*j/20 for j in range(21)]],.106,'brass',c)
        for t in (-1,1):
            cyl('Launch works | start gate rail',(xx-.12,yy+t*1.57,24.79),.102,1.58,'brass',c,10)
    for i in range(16):
        a=i*TAU/16
        path=[(320+rx*cos(a),-99+ry*sin(a),28.25+h+.32*cos(8*a)*rx/15+.03) for rx,ry,h in ((15,12,0),(14.8,11.8,.38),(8,6,2.4),(2,1.5,4.2))]
        tube('Launch works | copper seam',path,.067,'copper',c)
    # Keep the planted island inside the inner row of supports.
    about=Vector((324,-124,0))
    for o in _pick(c,'Date palm | '):
        o.location=about+(o.location-about)*.71;o.scale*=.71
    # The pool has a textured foam edge, inset from the tiled rim.
    b=_Batch()
    for i in range(72):
        a=i*TAU/72
        b.rim('mint' if i%3 else 'cream',334,-166,.827,19.55,.24,.65,3,a,a+TAU/72-.008)
    b.finish(c,'Splashdown | mosaic waterline')
    for center in (340,346):
        for w in range(4):
            angle=[pi*(1.18+j*.64/20) for j in range(21)]
            tube('Splashdown | spray crescent',[(center+(1.9+.45*w)*cos(a),-164.2+(2.46+.68*w)*sin(a),.857+.017*cos(9*a)) for a in angle],.053,'white' if not w else 'mint',c,res=0)
    c['lane_upgrade']='Off-axis supports, triangulated outriggers, trimmed launch deck; illustrative miniature, not structural specifications.'

def _mast_work(c,carousel=False):
    # All fittings live on the vessel itself; the motion rig binds these
    # embellishments with the appropriate sail, not with the fixed pier.
    # At the sail apex six fabric columns converge at the same spatial
    # point. Weld the tip so an exporter sees a true triangle fan.
    for sail in _pick(c,'Sail | wind-filled canvas'):
        bm=bmesh.new();bm.from_mesh(sail.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00078)
        bm.to_mesh(sail.data);bm.free();sail.data.update()
    for mast in _pick(c,'Sail | mast'):
        x,y,z=mast.location
        length=max(v.co.z for v in mast.data.vertices)-min(v.co.z for v in mast.data.vertices)
        size=length/.82;water=z-.73*size
        lo=water+.063*size;hi=water+1.14*size
        _repin(mast,(x,y,lo),(x,y,hi))
        r=size*(.024 if carousel else .021)
        cyl('Mast collar | oak partner',(x,y,water+.114*size),r*.95,.108*size,'wood',c,10,r*.86)
        for h in (.094,.165,.313):
            cyl('Mast collar | brass band',(x,y,water+h*size),r,.018*size,'gold',c,12)
        # Small pennant about the mizzen.
        def heel(a,b,u):
            if u<water+.27*size and not carousel:return a,b,water+.138*size
            return a,b,u
        for stay in _pick(c,'Sail | stay'):
            if hypot(stay.location.x-x,stay.location.y-y)<.29*size:
                _remap_beam(stay,heel)

def _lantern(c,x,y,z,scale=1):
    h=scale
    cyl('Quayside | lantern shaft',(x,y,z+1.29*h),.091*h,2.58*h,'deep_jade',c,10)
    cyl('Quayside | lantern base',(x,y,z+2.48*h),.33*h,.142*h,'brass',c,10)
    cyl('Quayside | opal lamp',(x,y,z+2.92*h),.255*h,.782*h,'light',c,10,.298*h)
    for i in range(4):
        t=pi*i/2
        cyl('Quayside | lamp cage',(x+.285*h*cos(t),y+.285*h*sin(t),z+2.90*h),.027*h,.812*h,'copper',c,7)
    cone('Quayside | copper hood',(x,y,z+3.43*h),.451*h,.103*h,.32*h,'brass',c,10)
    ico('Quayside | lamp finial',(x,y,z+3.65*h),.116*h,'gold',c,1)

def _lifering(c,x,y,z,axis='X'):
    ring('Marina fixture | life ring',(x,y,z),.54,.124,'cream',c,axis=axis,n=36)
    def p(a,r=.54):
        if axis=='X':return x,y+r*cos(a),z+r*sin(a)
        return x+r*cos(a),y,z+r*sin(a)
    for i in range(4):
        centre=i*pi/2
        tube('Marina fixture | red wrap',[p(centre+t*.105) for t in range(-3,4)],.129,'terra',c)
        tube('Marina fixture | lifeline',[p(centre+.09+j*.14,.66+.102*sin(pi*j/10)) for j in range(11)],.023,'lightwood',c)

def _docks(c):
    _mast_work(c)
    for i,pile in enumerate(_pick(c,'Marina | piling cap')):
        x,y,_=pile.location
        ring('Marina fixture | band',(x,y,1.385),.263,.045,'brass',c,n=14)
        if i%3==1:
            # A figure-eight line and a two-horned metal cleat.
            cyl('Marina fixture | cleat pin',(x,y,1.759),.102,.282,'ink',c,10)
            beam('Marina fixture | cleat arms',(x-.37,y,1.86),(x+.37,y,1.86),.071,'brass',c,9)
            tube('Marina fixture | coiled hemp',[(x+.292*cos(t),y+.121*sin(2*t),1.763+.004*j) for j,t in enumerate([k*TAU/19 for k in range(39)])],.031,'linen',c,res=0)
        if i in (12,17,24,29):_lantern(c,x,y,1.609,1.11)
    for x in (135.93,140.07,168.93,173.07):
        for i in (1,3):
            yy=-316.7+6.68*i
            tube('Marina fixture | hanging mooring rope',[(x,yy+t*6.68,1.47-.372*sin(t*pi)) for t in [j/16 for j in range(17)]],.056,'linen',c)
    for x,s in ((138,-1),(171,1)):
        y=-288.6
        cyl('Marina fixture | rescue post',(x+2.08*s,y,1.71),.114,1.61,'jade',c,10)
        _lifering(c,x+2.37*s,y,1.94)
        # Retractable water ladder fixed to the side of the boardwalk.
        for yy in (-311.84,-310.52):
            xx=x+2.34*s
            tube('Marina fixture | rounded ladder',[(xx-.51*s,yy,.92),(xx-.51*s,yy,1.47),(xx-.35*s,yy,1.62),(xx+.08*s,yy,1.67),(xx+.46*s,yy,1.51),(xx+.5*s,yy,.06)],.069,'brass',c)
        for h in (.28,.59,.9,1.19):
            beam('Marina fixture | ladder rung',(x+2.84*s,-311.84,h),(x+2.84*s,-310.52,h),.066,'cream',c,8)
    # Brass nail lines are discrete inlays, not a painted texture.
    batch=_Batch()
    for u in (138.,171.):
        for s in (-1,1):
            for j in range(43):batch.rect('copper',u+1.82*s,-316.62+.76*j,.925,.088,.071)
    batch.finish(c,'Marina fixture | rivets')

def _beacon(c):
    x,y=225,-300
    # A real annular segment, clear of the Fresnel ribs and the outer cage.
    vs=[];fs=[]
    for j in range(43):
        a=.38*pi+.98*pi*j/42
        for r,h in ((3.46,48.56),(3.56,48.56),(3.56,53.55),(3.46,53.55)):
            vs.append((x+r*cos(a),y+r*sin(a),h))
        if j:
            i=j*4
            for s in range(4):fs.append((i-4+s,i-4+(s+1)%4,i+(s+1)%4,i+s))
    fs.extend([(0,1,2,3),tuple(range(len(vs)-1,len(vs)-5,-1))])
    mesh('Beacon rotor | copper reflector',vs,fs,c,'copper')
    for j in range(8):
        a=.38*pi+.98*pi*j/7
        cyl('Beacon rotor | vertical flute',(x+3.583*cos(a),y+3.583*sin(a),51.05),.079,4.98,'brass',c,8)
    for r,h in ((10.9,13.68),(8.66,35.69),(7.96,46.71)):
        for j in range(12):
            a=j*TAU/12
            beam('Beacon bezel | gallery knee',(x+(r-2.50)*cos(a),y+(r-2.50)*sin(a),h-2.4),(x+(r-.36)*cos(a),y+(r-.36)*sin(a),h-.14),.145,'jade',c,9)
            if j%3==0:ico('Beacon bezel | gallery pearl',(x+(r-.15)*cos(a),y+(r-.15)*sin(a),h+2.04),.183,'light',c,2)
    for j in range(16):
        a=j*pi/8
        tube('Beacon bezel | cap seam',[(x+r*cos(a),y+r*sin(a),53.65+h) for r,h in ((5.49,.55),(4.7,1),(4,2.37),(2.17,3.76),(.51,4.82))],.055,'gold',c)
    for j in (-1,1):
        _lantern(c,x+j*3.94,y+11.87,1.08,.94)
    # Island paving: eight cardinal shell marks around the circular walk.
    batch=_Batch()
    for r in (12.41,14.63,18.08):
        batch.rim('brass',x,y,1.084,r,.085,n=96)
    for i in range(16):
        a=i*pi/8
        batch.blossom(x+13.50*cos(a),y+13.50*sin(a),1.085,.72,'jade' if i%2 else 'coral',5)
    batch.finish(c,'Beacon plaza | tide compass')

def _entrance(c,x,y,rot):
    """Open spans, not blocked facades. Columns are outside the 12 m paving."""
    def p(u,v,h):return (x+u*cos(rot)-v*sin(rot),y+u*sin(rot)+v*cos(rot),h)
    for s in (-1,1):
        cyl('Quay gate | base',p(7.72*s,0,.42),.96,.82,'limestone',c,12,.79)
        cyl('Quay gate | column',p(7.72*s,0,4.6),.521,7.67,'jade',c,16,.36)
        for h,r in ((.93,.65),(1.19,.56),(7.8,.55),(8.11,.67)):
            cyl('Quay gate | turned collar',p(s*7.72,0,h),r,.18,'brass',c,12)
        cone('Quay gate | copper finial',p(s*7.72,0,8.79),.87,.117,.93,'copper',c,12)
        ico('Quay gate | pearl',p(s*7.72,0,9.35),.346,'light',c,2)
        beam('Quay gate | spur',p(s*7.72,0,5.02),p(s*5.43,0,8.52),.19,'brass',c,10)
    for v in (-.275,.275):
        tube('Quay gate | curved arch',[p(7.72*t,v,8.08+1.61*(1-t*t)) for t in [i/18 for i in range(-18,19)]],.165,'copper',c)
    tube('Quay gate | hanging light string',[p(t*7.72,0,6.65+1.2*t*t) for t in [i/18 for i in range(-18,19)]],.043,'ink',c)
    for i in range(-5,6):
        u=i*1.26;h=6.65+1.2*(u/7.72)**2
        beam('Quay gate | drop',p(u,0,h),p(u,0,h-.33),.031,'brass',c,7)
        ico('Quay gate | paper lantern',p(u,0,h-.59),(.264,.264,.387),'light' if i%2 else 'peach',c,2)
        for w in (-.28,-.882):cyl('Quay gate | lantern rim',p(u,0,h+w),.177,.095,'brass',c,10)
    # Lacquered, inset shell at the head of the arch.
    for v in (-.31,.31):
        pts=[p(t*.77,v,8.93+1.61*sqrt(max(0,1-t*t))) for t in [i/10 for i in range(-10,11)]]
        mesh('Quay gate | shell medallion',[p(0,v,8.53)]+pts,[tuple(range(22))],c,'jade')
        tube('Quay gate | shell gilt rim',pts,.065,'gold',c)
        for t in (-.81,-.43,0,.43,.81):
            beam('Quay gate | shell reed',p(0,v,8.53),p(t*.77,v,8.93+1.61*sqrt(1-t*t)),.051,'gold',c,8)

def _paving(c):
    _entrance(c,122,-205,pi/2)
    _entrance(c,275,-69.3,0.)
    # Tessellated tile borders along each primary axis, leaving the fountain
    # court and paving changes open. Heights only millimetres above the road.
    batch=_Batch()
    for x,y,L,a,z in ((110.1,-205,138.4,0,.1535),(301.6,-205,138.3,0,.1535),
                      (275,-65.41,113.,-pi/2,.1569),(275,-231.66,77.,-pi/2,.1569)):
        def p(u,v):return (x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a))
        n=int(L/2.42);w=L/n
        for s in (-1,1):
            for v,m,b in ((5.68,'jade',.122),(4.73,'brass',.065),(5.48,'copper',.046)):
                batch.rect(m,*p(L/2,s*v),z,L,b,a)
            for i in range(n):
                k=(i+.5)*w
                batch.rect('sandstone',*p(k,s*5.12),z,w-.124,.46,a)
                batch.rect('cream' if i%3 else 'jade',*p(k,s*5.12),z+.001,.238,.238,a+pi/4)
                if i%5==0:batch.rect('sandstone',*p(k,s*2.21),z,.042,4.41,a)
    for xx,yy,sz in ((156.8,-205,2.71),(225,-205,2.71),(335,-205,2.71),(402,-205,2.71),(275,-95,3.48),(275,-298,2.78)):
        for r,t,col in ((sz,.14,'jade'),(sz-.19,.081,'gold'),(sz-.41,.06,'terra')):
            batch.rim(col,xx,yy,.185,r,t,n=40)
        batch.blossom(xx,yy,.188,sz-.65,'teal',8)
        batch.blossom(xx,yy,.189,sz*.36,'cream',6)
    batch.finish(c,'Quay | wave-and-shell paving')
    # Warm suspended lanterns over the pedestrian approach to the glass facade.
    for x in (150.99,163.01):
        _lantern(c,x,-217.1,.02,1.28)
        _lantern(c,x,-223.4,.02,1.28)

def _plaza(c):
    b=_Batch()
    for i in range(12):
        a=i*TAU/12
        b.rim('coral' if i%2 else 'jade',275,-205,.243,18.03,.68,n=16,lo=a+.013,hi=a+TAU/12-.013)
        b.blossom(275+16.36*cos(a),-205+16.36*sin(a),.244,.653,'cream',6)
    b.finish(c,'Shell court | radial tide tiles')
    for i in range(6):
        a=i*TAU/6
        def p(r,u,h):return (275+r*cos(a)-u*sin(a),-205+r*sin(a)+u*cos(a),h)
        vs=[]
        for j in range(10):
            t=j/9;r=.58+1.39*t;h=6.47+1.75*t;w=.62*sin(t*pi)**.67+.031
            vs.extend((p(r,-w,h),p(r+.18*sin(pi*t),0,h),p(r,w,h)))
        mesh('Shell court | pearl cradle',vs,[(j*3+k,j*3+k+1,j*3+k+4,j*3+k+3) for k in range(2) for j in range(9)],c,'copper')
        tube('Shell court | petal vein',vs[1::3],.052,'gold',c)

def build():
    """Apply once to each initialized facility. Safe for partial previews."""
    jobs=[('glass-bistro',_restaurant),('spiral-slides',_slides),
          ('regatta',_docks),('wind-rose',lambda c:_mast_work(c,True)),
          ('moon-beacon',_beacon),('harbor-walk',_paving),('shell-fountain',_plaza)]
    jobs.extend(_MORE)
    rocker=bpy.data.collections.get('asset__promenade-whale-rockers')
    if rocker and not rocker.get(PASS):
        pad=_only(rocker,'Whales | rubber pad')
        pad.scale.z=.63;pad.location.z=.22
        for stop in _pick(rocker,'Whales | buffer'):
            s=1 if stop.location.x>150 else -1
            stop.location.x=150+s*5.02;stop.location.y+=1.32
            stop.location.z=.426;stop.scale=(.45,.45,.7)
        rocker[PASS]=True
    for slug,fn in jobs:
        c=_collection(slug)
        if c is None or c.get(PASS):continue
        fn(c);c[PASS]=True

_MORE=[]

def _new_crag(name,m,seed):
    # Six irregular geological courses, a cut crown and preserved sharp edges.
    rng=Random(seed);n=9;vs=[];faces=[]
    angles=[TAU*(i+rng.uniform(-.14,.14))/n for i in range(n)]
    radii=[rng.uniform(.78,1.) for i in range(n)]
    layers=[(-1.,.87),(-.53,1.),(-.09,.98),(.03,.93),(.44,.9),(.81,.71),(.96,.55)]
    for j,(h,w) in enumerate(layers):
        for k,t in enumerate(angles):
            r=radii[k]*w*rng.uniform(.92,1.04)
            z=h if j==0 else h+.049*cos(t*3+seed)+.021*sin(t+seed)
            vs.append((r*cos(t)+.047*h,r*sin(t)-.053*h,z))
        if j:
            b=j*n
            for k in range(n):
                r=b+k;q=b+(k+1)%n
                faces.append((r-n,q-n,q,r))
    faces.extend([tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))])
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],faces);me.update();me.materials.append(m)
    me.materials.append(M('stone'));me.materials.append(M('slate'))
    for i in range(n*2,n*3):me.polygons[i].material_index=1 if i%3 else 2
    return me

def _stream(c,name):
    v=_only(c,name).data.vertices
    return [(v[i].co+v[i+1].co)*.5 for i in range(0,len(v),2)]

def _facets(c,path=None,clearance=0):
    cache={}
    for i,o in enumerate(_pick(c,'Slate outcrop')):
        ma=o.data.materials[0];key=(ma.name,i%7)
        if key not in cache:
            cache[key]=_new_crag(c['asset_id']+' | tidal rock %02d'%len(cache),ma,203+i%7)
        o.data=cache[key]
        if path:
            # Keep the inner faces of the rockery out of the vehicle channel.
            x,y=o.location.xy
            r2=min((p.x-x)**2+(p.y-y)**2 for p in path)
            bound=max(.39,sqrt(r2)-clearance)
            scale=min(1.,bound/(1.04*max(o.scale.x,o.scale.y)))
            o.scale.x*=scale;o.scale.y*=scale
            if scale<.81:
                o.scale.z*=sqrt(scale);o.location.z=o.scale.z-.027

def _shrubs(batch,x,y,z,r,rng,n=4):
    for j in range(n):
        t=j*2.388;rr=(.13+.24*j)*r;u=x+rr*cos(t);v=y+rr*sin(t)
        a=r*rng.uniform(.47,.78);h=a*rng.uniform(1.12,1.74)
        m=rng.choice(('leaf','leaf_light','grass_dark','grass','jade'))
        nside=8
        def pt(i,s,w):
            ang=i*TAU/nside
            return (u+a*s*cos(ang),v+a*.81*s*sin(ang),z+h*w)
        for i in range(nside):
            batch.face(m,[pt(i,.76,0),pt(i+1,.76,0),pt(i+1,1,.44),pt(i,1,.44)])
            batch.face(m,[pt(i,1,.44),pt(i+1,1,.44),pt(i+1,.61,.83),pt(i,.61,.83)])
            batch.face(m,[pt(i,.61,.83),pt(i+1,.61,.83),pt(0,0,1.)])
        if j%2==0:
            for k in range(8):
                t=k*TAU/8
                xx,yy=u+.39*a*cos(t),v+.29*a*sin(t)
                batch.blossom(xx,yy,z+h*.928,.143*a,'flower' if k%3 else 'peach',5)

def _reeds(batch,x,y,z,r,seed):
    rng=Random(seed)
    for k in range(29):
        t=k*2.4;rad=r*sqrt((k+1)/29);xx=x+rad*cos(t);yy=y+rad*sin(t)
        h=rng.uniform(.55,1.14)*r
        s=rng.uniform(.073,.14)*r
        def p(a,b,d):return (xx+cos(t)*a-sin(t)*b,yy+sin(t)*a+cos(t)*b,z+d)
        m=rng.choice(('leaf','leaf_light','grass_dark','mint'))
        batch.face(m,[p(0,-.25*s,0),p(0,.25*s,0),p(h*.15,s,h*.6),p(h*.15,-s,h*.6)])
        batch.face(m,[p(h*.15,-s,h*.6),p(h*.15,s,h*.6),p(h*.52,0,h)])
        if k%4==0:batch.face('peach',[p(h*.14,-.7*s,h*.6),p(h*.14,.7*s,h*.6),p(h*.23,0,h*1.17)])

def _island(c):
    _facets(c)
    b=_Batch();rng=Random(115)
    for i,(x,y) in enumerate(((120,-264),(124,-272),(121,-298),(137,-327),(153,-328),(180,-323),
            (213,-328),(238,-323),(250,-306),(248,-264),(249,-238),(243,-229),(207,-226),(188,-229),(136,-230))):
        _reeds(b,x,y,.36,rng.uniform(1.2,2.35),221+i)
    for x,y in ((120,-280),(125,-231),(135,-224),(177,-221),(180,-215),(210,-219),(233,-218),(245,-223),(251,-230),(256,-240),(254,-260),(255,-289),(256,-313),(243,-330),(196,-331),(171,-332),(137,-331)):
        _shrubs(b,x,y,.025,rng.uniform(1.26,2.59),rng)
    b.finish(c,'Lagoon | bank thickets')
    # Not translucent decals: each broken wave is a three-dimensional,
    # tapered crest. Three keyed groups keep distant water gently alive.
    rows=[(152,-282),(176,-276),(170,-265),(194,-299),(204,-283),(210,-278),(214,-253),
          (204,-245),(193,-258),(158,-288),(188,-290),(232,-264),(237,-272),(182,-311),
          (141,-276),(127,-283),(198,-272),(152,-314),(182,-286),(246,-269),(191,-317)]
    for j in range(3):
        b=_Batch()
        for i,(x,y) in enumerate(rows):
            if i%3!=j:continue
            for k in range(6):
                length=rng.uniform(1.3,4.3);xx=x+rng.uniform(-3.1,3.1);yy=y-2.5+k*.84
                def p(t,q):
                    w=sin(t*pi)
                    return (xx+length*(t-.5),yy-.157*w+q*.123*w,.378+.061*(1-abs(q))*w)
                for q in range(11):
                    t=q/11;u=(q+1)/11
                    for side in (-1,0):
                        pts=[p(t,side),p(u,side),p(u,side+1),p(t,side+1)]
                        if q==0:pts=pts[:3]
                        elif q==10:pts.pop(2)
                        b.face('mint' if side==0 else 'glass',pts)
        b.finish(c,'Tidal lace '+str(j))

def _cascade(c,centres,width,seed):
    """Flood-polished ribbon with split foam filaments on its front face."""
    from zone_water import _wave
    rng=Random(seed)
    path=_wave(centres,6,False)
    b=_Batch()
    def p(i,k):
        t=i/(len(path)-1);x,y,z=path[i]
        return (x+(k-.5)*width*(.95+.19*t),y+.226*sin(13*k+t*2.2)-.29*sin(pi*t),z+.127*sin(18*k+.55*t))
    for i in range(len(path)-1):
        for j in range(16):
            l=j/16;r=(j+1)/16
            b.face(('water','glass','water','teal')[j%4],[p(i,l),p(i+1,l),p(i+1,r),p(i,r)])
    b.finish(c,'Rapids | broken cascade')
    for j in (0,2,5,7,10,14,16):
        t=j/16
        tube('Rapids | silver cascade thread',[(x,y-.043,z+.022) for x,y,z in [p(i,t) for i in range(len(path))]],.057 if j%2 else .088,'white' if j%2 else 'mint',c,res=0)
    x,y,z=path[-1]
    for i in range(28):
        s=rng.uniform(.16,.58)
        ico('Rapids | foaming eddy',(x+rng.uniform(-.64,.64)*width,y+rng.uniform(-.65,.65),z+rng.uniform(-.08,.13)),(s,s*.83,s*.48),'white' if i%3 else 'mint',c,1)
    for j in range(3):
        tube('Rapids | pool break',[(x+(width*.51+.47*j)*cos(t),y+(1.26+.48*j)*sin(t),z+.051) for t in [pi*(1+i/23) for i in range(24)]],.049,'mint',c,res=0)

def _outcrop(c,x,y,r,ry,h,seed):
    o=link('Crag | sloping slate',_new_crag('Crag | ledge '+str(seed),M('slate' if seed%2 else 'stone'),seed),c,(x,y,h/2-.015))
    o.scale=(r,ry,h*.5)
    return o

def _pool(c,x,y,rx,ry,h):
    from zone_water import _tier
    _tier(c,'Falls | pool rim',(x,y,.03),[(rx,ry,0),(rx,ry,h-.09)],'stone')
    _tier(c,'Falls | pool water',(x,y,h-.065),[(rx-.25,ry-.25,0),(rx-.25,ry-.25,.061)],'water_deep')

def _flume(c):
    from zone_water import _sweep
    route=_stream(c,'Flume | continuous current')
    _facets(c,route,3.02)
    # The projected keel may cross a very shallow flat polygon at a convex
    # grade transition. Recess the inner floor without changing the outer
    # silhouette or the route. The original high-slope berth needs a pitched
    # launch, not a vessel suspended horizontally across its incline.
    bed=_only(c,'Flume | basalt bed')
    for v in bed.data.vertices:
        if v.index%4 in (2,3):v.co.z-=.24
    for wall in _pick(c,'Flume | retaining cheek'):
        for v in wall.data.vertices:
            if v.index%4 in (0,1):v.co.z-=.19
    idx=153;centre=route[idx]+Vector((0.,0.,.017))
    delta=route[idx+1]-route[idx];chord=route[idx+1]-route[idx-1]
    yaw=atan2(delta.y,delta.x);pitch=atan2(chord.z,chord.xy.length)
    q=Quaternion((0,0,1),yaw)@Quaternion((0,1,0),-pitch)@Quaternion((0,0,1),-yaw)
    xform=Matrix.Translation(centre)@q.to_matrix().to_4x4()@Matrix.Translation(-centre)
    changed=0
    for o in _pick(c,'Flume log | '):
        if o.type=='CURVE':
            pts=o.data.splines[0].points
            pos=sum((Vector(p.co[:3]) for p in pts),Vector((0.,0.,0.)))/len(pts)
        elif o.location.length<.01:
            pts=o.data.vertices
            pos=sum((p.co for p in pts),Vector((0.,0.,0.)))/len(pts)
        else:pos=o.location
        if (pos-centre).length<5:
            o.matrix_basis=xform@o.matrix_basis;changed+=1
    if changed!=11:raise ValueError('High-slope berth should have one complete timber launch')
    c['motion_launch_pitches']=[0.,0.,0.,0.,pitch,0.]
    # Flume maintenance terraces: cantilevers and longitudinal walkways.
    for start,end,side in ((27,82,1),(128,154,-1)):
        pts=route[start:end+1]
        _sweep(c,'Flume detail | timber service walk',pts,[(side*u,h) for u,h in ((2.41,-.44),(4.15,-.44),(4.15,-.19),(2.41,-.19))],'lightwood',False,True)
        posts=[]
        for j,p in enumerate(pts):
            k=j+start;a=route[k-1];v=route[k+1]
            theta=atan2(v.y-a.y,v.x-a.x)
            def q(u,h):return (p.x-u*side*sin(theta),p.y+u*side*cos(theta),p.z+h)
            posts.append(q(4.,1.11))
            if j%2==0 or j==len(pts)-1:
                beam('Flume detail | rail stanchion',q(4.,-.26),q(4.,1.1),.085,'jade',c,8)
                beam('Flume detail | cantilever',q(2.25,-.58),q(4.02,-.37),.113,'copper',c,8)
            if j%6==0:ico('Flume detail | edge lamp',q(4,1.18),.164,'light',c,1)
        tube('Flume detail | handrail',posts,.103,'brass',c)
        tube('Flume detail | middle rail',[(xx,yy,zz-.6) for xx,yy,zz in posts],.054,'jade',c,res=0)
    for dog in _pick(c,'Lift | bronze dog'):
        k=min(range(len(route)),key=lambda i:(route[i]-dog.location).length_squared)
        tang=route[k+1]-route[k-1]
        dog.rotation_euler.y=-atan2(tang.z,tang.xy.length)
    # A nested inlet between two bends, distinct from the passenger channel.
    for i,(x,y,r,h) in enumerate(((154,-117,6.81,14.87),(160,-117.6,4.66,14.1),(164.25,-119.5,5.55,15.42),(167,-123.5,3.38,9.91),(155,-124.9,4.31,8.53))):
        _outcrop(c,x,y,r,r*.84,h,451+i)
    _pool(c,160,-136.68,6.33,5.21,1.06)
    _cascade(c,[(159.55,-116.7,14.17),(159.66,-120.27,14.02),(159.89,-123.04,12.86),(160.23,-125.81,6.43),(160.1,-129.86,5.47),(160.3,-132.36,1.42),(160.39,-135.68,1.055)],3.82,913)
    b=_Batch();rng=Random(321)
    for x,y in ((136,-111),(142,-101),(153,-98),(164,-104),(169,-115),(169,-122),(154,-141),(149,-150),(140,-152),
                (136,-129),(132,-145),(143,-123),(157,-104),(173,-99),(190,-100),(208,-105),(213,-123),(226,-109),(232,-112),
                (198,-132),(218,-133),(178,-139),(209,-157),(231,-159),(158,-187),(184,-182),(241,-174),(236,-77)):
        d=min(hypot(x-v.x,y-v.y) for v in route)
        if d>5.45:_shrubs(b,x,y,.03,min(3.33,(d-3.01)/1.74),rng,5)
    for i,(x,y) in enumerate(((155,-136),(160,-141),(164,-138),(164,-131),(158,-129),(153,-132))):
        _reeds(b,x,y,.9,1.46,i+73)
    b.finish(c,'Flume detail | gorge planting')
    # The boarding canopy gains its own gilded ribs and outer eave line.
    for i in range(16):
        a=i*pi/8
        tube('Flume detail | rib',[(168+xx*cos(a),-171+yy*sin(a),6.36+z+.32*cos(8*a)*xx/19+.045) for xx,yy,z in ((19,11,.0),(18,10,.4),(11.5,5,2.4),(10,3.8,3.65))],.072,'brass',c)
    for x in (156.5,179.5):_lantern(c,x,-177.5,1.34,.88)

def _rapids(c):
    route=_stream(c,'Rapids | water')
    _facets(c,route,5.82)
    for o in _pick(c,'Slate outcrop'):
        x,y,_=o.location
        if y<-133 and abs(x-397.30)<6.3 and y>-145:
            o.scale.z*=.24;o.location.z=o.scale.z-.025
    for i,(x,y,r,h) in enumerate(((394.8,-121,6.1,10.03),(398.5,-121.9,6.83,10.15),(401.62,-122,5.1,11.37))):
        _outcrop(c,x,y,r,5.8,h,121+i)
    _pool(c,397.31,-139.24,5.24,4.8,1.098)
    _cascade(c,[(397.15,-124.4,10.43),(397.2,-130.08,9.85),(397.38,-133.3,5.05),(397.37,-137.53,1.116)],3.47,431)
    b=_Batch();rng=Random(982)
    for i in range(25):
        t=TAU*i/25;xx=397+18.33*cos(t);yy=-126+31.4*sin(t)
        if min(hypot(xx-v.x,yy-v.y) for v in route)>8.61:_shrubs(b,xx,yy,.025,1.77+1.05*rng.random(),rng)
    for k in range(0,len(route),9):
        u,v=route[k],route[(k+2)%len(route)]
        a=atan2(v.y-u.y,v.x-u.x)
        for j in range(3):
            s=1 if (j+k)%2==0 else -1
            dx=s*(3.1+.5*j)
            p=u+Vector((-dx*sin(a),dx*cos(a),.049))
            b.rect('mint',p.x,p.y,p.z,.87+.46*j,.072,a)
    b.finish(c,'Rapids | fern island')
    for x in (386.7,407.3):_lifering(c,x,-184.9,1.94,'Y')
    for x in (386.7,407.3):
        cyl('Rapids | rescue stand',(x,-184.638,1.98),.134,1.6,'teal',c,10)

def _galleon(c):
    x,y=335,-267;a=.29
    def p(u,v,w):return (x+u*cos(a)+(30-w)*sin(a),y+v,34+u*sin(a)+(w-30)*cos(a))
    def w(u):return 1.65+7*(abs(u)/20)**3
    def v(u):return 5.36*(1-.89*(u/20)**4)
    for s in (-1,1):
        for r,h in ((.905,-.365),(.798,-.91)):
            # Gold strakes run parallel to the original flared planks.
            tube('Carvel | sheer strake',[p(u,s*v(u)*r,w(u)+h) for u in range(-20,21)],.093,'gold' if h>-.8 else 'copper',c)
        for u in range(-15,16,3):
            point=p(u,s*v(u)*.875,w(u)-.54)
            cyl('Carvel | dark bullseye',point,.277,.184,'navy',c,14,rotation=(pi/2,0,0))
            ring('Carvel | bullseye rim',(point[0],point[1]+s*.098,point[2]),.279,.062,'brass',c,axis='Y',n=18)
        for t in (-1,1):
            tube('Carvel | carved scroll',[p(t*(19.8+.84*cos(ang)),s*.45,10.43+.814*sin(ang)) for ang in [pi*j/14 for j in range(29)]],.129,'copper',c)
    # The fixed loading deck is outside the sweep of the hull. Its service
    # gates are stowed at the lip, not a permanent bridge through the vessel.
    box('Harbor boarding | upper pier',(335,-257.1,5.408),(18,3.53,.466),'lightwood',c,.08)
    for i in range(18):
        h=2.50+(i+1)*.1745
        box('Harbor boarding | riser',(335,-249.43-i*.341,h-.128),(9.8,.358,.26),'lightwood',c,.03)
    for s in (-1,1):
        for yy in (-258.45,-255.71):
            for u in (4.8,8.57):
                cyl('Harbor boarding | pier pile',(335+u*s,yy,2.64),.294,5.29,'jade',c,10)
                cyl('Harbor boarding | pile socket',(335+u*s,yy,.73),.454,.47,'brass',c,10)
        for h in (0.,1.14):
            beam('Harbor boarding | stringer',(335+s*4.8,-249.25,2.56+h),(335+s*4.8,-255.56,5.65+h),.094 if h else .185,'brass' if h else 'deep_jade',c)
        for j in range(5):
            cyl('Harbor boarding | handrail post',(335+s*4.8,-249.3-j*1.53,3.156+j*.75),.081,1.15,'jade',c,8)
        fence('Harbor boarding | guard',[(335+s*4.91,-255.38,5.64),(335+s*8.84,-255.38,5.64),(335+s*8.84,-258.77,5.64),(335+s*4.96,-258.77,5.64)],c,1.14,2.0,'brass')
    for j in range(5):
        xx=331.04+j*1.98
        box('Harbor boarding | folding gate',(xx,-258.73,6.127),(1.89,.143,.966),'jade',c,.044)
        box('Harbor boarding | gate top',(xx,-258.73,6.64),(1.89,.175,.095),'gold',c)
        ico('Harbor boarding | boarding light',(xx,-258.85,6.17),.096,'light',c,1)

def _bathhouse(c):
    # Privacy screens and interior hanging rails in the actual changing bays.
    for i in range(12):
        x=302.3+i*5.36
        for s in (-1,1):
            box('Pool house | door jamb',(x+s*2.038,-319.8,2.56),(.561,.265,4.02),'ivory',c)
            cyl('Pool house | stoop post',(x+s*2.30,-316.81,2.02),.083,3.76,'teal',c,9)
        box('Pool house | transom',(x,-319.8,4.208),(3.60,.26,.763),'cream',c)
        box('Pool house | bay lintel',(x,-316.84,3.91),(5.36,.189,.171),'brass',c)
        box('Pool house | fascia',(x,-317.99,4.13),(5.36,2.68,.145),'jade' if i%2 else 'rose',c,rot=(.13,0,0))
        box('Pool house | bench',(x,-327.15,1.08),(4.01,1,.19),'lightwood',c,.05)
        for s in (-1,1):box('Pool house | bench foot',(x+s*1.44,-327.15,.811),(.15,.68,.542),'wood',c)
        beam('Pool house | clothes rail',(x-2.31,-327.3,3.43),(x+2.31,-327.3,3.43),.077,'brass',c)
        for j in range(2):
            box('Pool house | towel',(x-.66+1.32*j,-327.27,2.756),(.84,.178,1.41),'cream' if not j else 'mint',c,.046)
        cyl('Pool house | grate',(x+.7,-311.2,.168),.48,.032,'slate',c,12)
        for j in range(-2,3):
            box('Pool house | drain grille',(x+.7+.13*j,-311.2,.194),(.055,.72,.017),'stone',c)
        ico('Pool house | opal lamp',(x,-317.02,3.731),(.154,.163,.221),'light',c,1)

def _bridge(c):
    # Decorative diagonal brass lashes, turned caps, and warm inset lamps.
    def p(t,s,h):return (225+3.793*s,-222-61*t,.63+.45*t+3.2*sin(pi*t)**2+h)
    for s in (-1,1):
        for j in range(20):
            u=j/20;v=(j+1)/20
            beam('Moon bridge | top lattice',p(u,s,.56),p(v,s,1.382),.052,'copper',c,8)
            beam('Moon bridge | cross lattice',p(u,s,1.382),p(v,s,.56),.052,'copper',c,8)
            if j in (0,5,10,15):
                cyl('Moon bridge | post cap',p(u,s,1.45),.166,.129,'brass',c,10)
                ico('Moon bridge | lamp',p(u,s,1.697),.211,'light',c,2)

_MORE.extend([('mirror-lagoon',_island),('cloud-flume',_flume),('reef-rapids',_rapids),
              ('galleon',_galleon),('pool-house',_bathhouse),('pearl-bridge',_bridge)])
