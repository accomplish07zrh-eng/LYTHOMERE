"""Twenty-second, native Blender animation loops for the Wonder Gardens.

Call apply() after zone_fantasy.build(), optionally after fantasy_detail.build().
Static local-space roots are deliberate: a GLB exporter may translate each whole
asset back to its own origin without changing any animated transform. No drivers,
external dependencies, constraints or frame handlers. Frame 481 closes frame 1.
"""
import bpy,math
from mathutils import Matrix,Vector,Quaternion
from bisect import bisect_right
from math import atan2,pi,sin,cos
T=480; LAST=T+1; TAU=2*pi
TAG='WG_LOOP_v2'
ASSETS=('winged-courser','azalea-china','valley-mill','oriole-express')
def _group(slug):
    return bpy.data.collections.get('asset__'+slug)
def _list(c,key):
    return [o for o in c.objects if o.name.startswith(key)]
def _expect(c,key,count):
    obs=_list(c,key)
    if len(obs)!=count:raise RuntimeError(f'{c.name}: {key} expects {count} authored parts, got {len(obs)}')
    return obs
def _root(c):
    origin=Vector((c['anchor_x'],c['anchor_y'],c.get('anchor_z',0.)))
    e=_pivot(c,c['asset_id']+' • fixed datum',origin)
    e[TAG]=True;e['cycle_seconds']=20.;e['cycle_first']=1;e['cycle_last']=LAST
    return e
def _pivot(c,name,xyz=(0,0,0),parent=None):
    o=bpy.data.objects.new('WG / '+name,None)
    c.objects.link(o);o.empty_display_type='PLAIN_AXES';o.empty_display_size=.42
    o.parent=parent;o.location=xyz
    return o
def _bind(o,parent,origin):
    # Parenting by subtraction keeps the authored rotation, handedness and scale.
    # Every gear is at identity rotation on the opening key.
    o.parent=parent
    o.matrix_parent_inverse=Matrix.Identity(4)
    o.location-=Vector(origin)
def _channel(o,path,idx,keys):
    # Linear interpolation guarantees a constant angular velocity for the gears.
    ad=o.animation_data_create()
    if not ad.action:ad.action=bpy.data.actions.new('WG • '+o.name)
    f=ad.action.fcurves.new(data_path=path,index=idx)
    f.keyframe_points.add(len(keys))
    f.keyframe_points.foreach_set('co',[q for t,v in keys for q in (float(t),float(v))])
    for p in f.keyframe_points:p.interpolation='LINEAR'
    f.update()
    return f
def _spin(o,turns,axis=2):
    q=o.rotation_euler[axis]
    # 15°-30° steps also survive exporters that resample rotations sparsely.
    n=abs(turns)*16
    _channel(o,'rotation_euler',axis,[(1+T*j/n,q+TAU*turns*j/n) for j in range(n+1)])
def _carousel(c):
    horses=_expect(c,'Carousel mount',24)
    posts=_expect(c,'Polished slide pole',24)
    deck=sum((_list(c,s) for s in ('Rotating platform','Inlaid board','Deck and drum inlays','Turntable mirrors','Canopy ribs and festoons','Fluted copper spire','Swallowtail pennant','WG Carousel •')),[])
    root=_root(c); hub=_pivot(c,'Coursers • rotating stage',parent=root)
    for o in horses+posts+deck:_bind(o,hub,root.location)
    _spin(hub,1)
    for horse in horses:
        p=horse.location;phase=5*atan2(p.y,p.x)
        rest=p.z
        # Original .54 m stroke encoded in the maquette, propagated as a wave
        # in opposite directions on the two concentric rings.
        turns=4 if p.xy.length>11 else -3
        keys=[(f+1,rest+.54*(sin(phase+TAU*turns*f/T)-sin(phase))) for f in range(0,T+1,3)]
        _channel(horse,'location',2,keys)
    c['motion_note']='One stage revolution; 24 sliding mounts on two phase-offset cam tracks.'
def _china(c):
    cups=_expect(c,'Porcelain cabin',12);plates=_expect(c,'Satellite disc',3)
    pot=_expect(c,'Giant rosewater pot',1)[0]
    root=_root(c);hub=_pivot(c,'China • sun gear',parent=root)
    for o in [pot]+[x for x in _list(c,'Porcelain turntable') if x.location.z>.34]+_list(c,'WG China •'):
        _bind(o,hub,root.location)
    _spin(hub,1)
    bound=set()
    for j,plate in enumerate(plates):
        world=plate.location.copy()
        planet=_pivot(c,'China • planet '+str(j+1),world-root.location,hub)
        _bind(plate,planet,world)
        # Equal, counter-rotating satellite plates. Handles on a single plate
        # retain quarter-turn phasing so they cannot face one another head-on.
        _spin(planet,-2)
        for o in cups:
            if o in bound or (o.location-world).xy.length>4.4:continue
            _bind(o,planet,world)
            _spin(o,(4,2,3)[j]);bound.add(o)
    assert len(bound)==12,'Tea cups must each belong to exactly one satellite.'
    c['motion_note']='One orbital turn, two reverse turns on each of three planets, independent cup yaw.'
def _mill(c):
    vanes=_expect(c,'Linen sails',1)[0]
    root=_root(c)
    _bind(vanes,root,root.location)
    _spin(vanes,2,1)
    c['motion_note']='Two full turns about the horizontal mill shaft.'

def _track(c):
    """Recover the track from the *actual* rail mesh, not an approximation.
    The authored two cylindrical running rails each use eight-sided rod caps,
    followed by the nine-sided spine and transverse sleeper fittings.
    """
    ob=_expect(c,'Railway • double rails and spine',1)[0]
    me=ob.data;faces=me.polygons
    p0=next(p.index for p in faces if len(p.vertices)==9)
    n,rem=divmod(p0,20)
    if rem or n<20:raise ValueError('Oriole rail topology is no longer the authored twin-rail section')
    def center(p):
        face=faces[p]
        return sum((me.vertices[i].co for i in face.vertices),Vector((0,0,0)))/len(face.vertices)
    pts=[(center(i*10)+center((i+n)*10))*.5 for i in range(n)]
    for i,p in enumerate(pts):
        if (p-center(p0+11*i)-Vector((0,0,.44))).length>.003:
            raise ValueError('Oriole running rails diverged from their known support')
    # Split each polygon segment into 6 interpolated samples, then accumulate
    # real centre-line distance; five coaches share an arc-length parameter.
    samples=[]
    for i in range(n):
        a,b,d,e=[pts[(i+k)%n] for k in (-1,0,1,2)]
        for j in range(6):
            t=j/6
            samples.append((2*b+(d-a)*t+(2*a-5*b+4*d-e)*t*t+(-a+3*b-3*d+e)*t*t*t)*.5)
    samples.append(samples[0].copy())
    arc=[0.]
    for a,b in zip(samples,samples[1:]):arc.append(arc[-1]+(b-a).length)
    def sample(s):
        s=s%arc[-1];i=bisect_right(arc,s)-1
        return samples[i].lerp(samples[i+1],(s-arc[i])/(arc[i+1]-arc[i]))
    def closest(p):
        best=1e10;arg=0
        for i,(a,b) in enumerate(zip(samples,samples[1:])):
            v=b-a;t=max(0,min(1,(p-a).dot(v)/v.length_squared))
            d=(a+t*v-p).length_squared
            if d<best:arg=arc[i]+t*(arc[i+1]-arc[i]);best=d
        return arg
    return sample,closest,arc[-1]

def _coaster(c):
    cars=sorted(_expect(c,'Oriole carriage',5),key=lambda o:o.name)
    sample,closest,length=_track(c)
    root=_root(c)
    def basis(u):
        # Pitch is resolved across the two wheelsets, not by copying the
        # yaw of the leading car. The track has no cross-slope.
        f=(sample(u+1.07)-sample(u-1.07)).normalized()
        l=Vector((-f.y,f.x,0)).normalized();up=f.cross(l).normalized()
        return Matrix((f,l,up)).transposed().to_quaternion()
    for car in cars:
        _bind(car,root,root.location)
        origin=car.location.copy()
        s0=closest(origin)
        residual=origin-sample(s0)
        station_rot=basis(s0).inverted()
        car.rotation_mode='QUATERNION'
        last=Quaternion((1,0,0,0));xyz=[];rot=[]
        for i in range(T+1):
            # Symmetric acceleration leaves the train slowest in the station.
            t=i/T
            s=length*(t-.41*sin(TAU*t)/TAU-.31*sin(2*TAU*t)/(2*TAU))
            # The static train was posed on a straight chord. Smoothly remove
            # that tiny (<15 cm) chord offset just outside the boarding area.
            w=math.exp(-(min(s,length-s)/4.6)**2)
            q=basis(s0+s)@Quaternion((1,0,0,0)).slerp(station_rot,w)
            p=sample(s0+s)+w*residual
            if i==0 or i==T:
                p=origin.copy();q=Quaternion((1,0,0,0))
            if q.dot(last)<0:q.negate()
            xyz.append(tuple(p));rot.append(tuple(q));last=q
        for j in range(3):_channel(car,'location',j,[(f+1,p[j]) for f,p in enumerate(xyz)])
        for j in range(4):_channel(car,'rotation_quaternion',j,[(f+1,p[j]) for f,p in enumerate(rot)])
    c['motion_note']='Five articulated coaches; closed arc-length path rebuilt from the actual twin rails.'
    c['motion_rail_metres']=round(length,3)

def apply():
    """Install loops into present Wonder Gardens assets. Safe for partial builds."""
    s=bpy.context.scene
    s.render.fps=24;s.render.fps_base=1.0;s.frame_start=1;s.frame_end=LAST
    s.frame_set(1)
    for key,fn in zip(ASSETS,(_carousel,_china,_mill,_coaster)):
        c=_group(key)
        if c is None or any(o.get(TAG) for o in c.objects):continue
        fn(c)
    s.frame_set(1)
