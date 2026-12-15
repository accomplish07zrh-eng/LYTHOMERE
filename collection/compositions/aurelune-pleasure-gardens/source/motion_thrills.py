"""Floating Ridge: local, editable mechanical choreography for the 6 rides.

Run apply() after zone_thrills.build().  Nothing here requires a frame
handler, external cache, script execution on load or an online service.
All tracks are baked transforms; GLB exporters should use SCENE mode and
keep frames 1..481 (the terminal pose duplicates the first for looping).
For a 24 Hz video use frames 1..480.

The track itself is never moved. Each of the seven rows in both trains is
recovered, not approximated, from its material batches and given a frame
on the identical arc table used to fabricate the rails. Adjacent drawbars
follow both knuckles. The exhibition's 20 second cycle is a time-lapse,
not an engineering speed, dispatch or safety simulation.
"""
import bpy
import math
import bisect
from mathutils import Vector, Matrix, Quaternion
from math import pi, cos, sin, radians, sqrt, atan2
from zone_thrills import _track, _X, _Y, _Z, _e, _f

_PERIOD=480
_TAU=2*pi
_T=tuple(i/_PERIOD for i in range(_PERIOD+1))
_ZERO=Vector((0,0,0))
_ID=Quaternion((1,0,0,0))

def _basis(x,y,z):
    return Matrix((x,y,z)).transposed().to_quaternion().normalized()

def _clamp(t): return max(0.,min(1.,t))
def _smooth(t):
    t=_clamp(t);return t*t*(3-2*t)

def _get(slug):
    return bpy.data.collections.get('asset__ridge-'+slug)

def _pivot(c,name,p,parent=None):
    """P is the original global rest pivot, never a posed parent offset."""
    o=bpy.data.objects.new(name,None);c.objects.link(o)
    o.empty_display_type='ARROWS';o.empty_display_size=.43
    o['rest_pivot_m']=list(p)
    o['asset_id_ref']=c['asset_id']
    o.parent=parent
    o.location=Vector(p)-(Vector(parent['rest_pivot_m']) if parent else _ZERO)
    return o

def _root(c):
    p=Vector((c['anchor_x'],c['anchor_y'],c['anchor_z']))
    r=_pivot(c,'RIG_'+c['asset_id'],p)
    r['frame_range']='1..481 at 24 fps; duplicate endpoint'
    r['purpose']='Silent rest anchor for export; all animation is below it.'
    r.empty_display_type='PLAIN_AXES';r.empty_display_size=.86
    return r

def _bind(pivot,objects):
    o=Vector(pivot['rest_pivot_m'])
    for m in objects:
        if m.parent is not None:raise RuntimeError('Unexpected parent on '+m.name)
        m.parent=pivot;m.location=m.location-o

def _parts(c,prefix):
    return [o for o in c.objects if o.name.startswith(prefix)]

def _drive(o,loc=None,rot=None,scale=None,every=1):
    """Bulk creation avoids frame-stepping the full park and touching static meshes."""
    a=bpy.data.actions.new('Motion | '+o.name)
    a.id_root='OBJECT';o.animation_data_create().action=a
    o['clip_period_frames']=_PERIOD
    linear=bpy.types.Keyframe.bl_rna.properties['interpolation'].enum_items['LINEAR'].value
    def channels(path,seq):
        if seq is None:return
        if len(seq)!=_PERIOD+1:raise RuntimeError('Incomplete sample count on '+o.name)
        setattr(o,path,seq[0])
        for i in range(len(seq[0])):
            vals=[x[i] for x in seq]
            if max(vals)-min(vals)<1e-7:continue
            fc=a.fcurves.new(data_path=path,index=i,action_group='Exhibition cycle')
            entries=[(k+1,vals[k]) for k in range(0,_PERIOD+1,every)]
            fc.keyframe_points.add(len(entries))
            fc.keyframe_points.foreach_set('co',[v for it in entries for v in it])
            fc.keyframe_points.foreach_set('interpolation',[linear]*len(entries))
            fc.update()
    if rot is not None:
        o.rotation_mode='QUATERNION'
        # Ensure quaternion hemisphere continuity up to and through inversions.
        qs=[rot[0].copy()]
        for v in rot[1:]:
            q=v.copy()
            if q.dot(qs[-1])<0:q.negate()
            qs.append(q)
        rot=qs
    channels('location',loc);channels('rotation_quaternion',rot);channels('scale',scale)
    if not a.fcurves:raise RuntimeError('Empty motion on '+o.name)
    return o

def _spin(o,axis,angles,every=2):
    return _drive(o,rot=[Quaternion(axis,a) for a in angles],every=every)

class _Shard:
    """Lossless primitive rebatching, preserving all face and material assignments."""
    def __init__(self,p,q=None,sz=1.):
        self.p=Vector(p);self.q=(q or _ID).inverted();self.sz=sz
        self.v=[];self.f=[];self.mats=[];self.slots=[];self.err=0.
    def pull(self,src,k,n):
        data=src.data
        assert len(data.vertices)%n==0 and len(data.polygons)%n==0,src.name
        nv=len(data.vertices)//n;nf=len(data.polygons)//n
        d=len(self.v)-nv*k
        mat=data.materials[0]
        if mat not in self.mats:self.mats.append(mat)
        idx=self.mats.index(mat)
        for j in range(k*nv,(k+1)*nv):
            w=src.location+data.vertices[j].co
            q=self.q @ (w-self.p);q.z/=self.sz
            self.v.append(tuple(q))
        for j in range(k*nf,(k+1)*nf):
            f=data.polygons[j]
            assert all(k*nv<=w<(k+1)*nv for w in f.vertices),src.name
            self.f.append(tuple(w+d for w in f.vertices));self.slots.append(idx)
    def mesh(self,c,name,parent):
        me=bpy.data.meshes.new(name+' mesh')
        me.from_pydata(self.v,[],self.f)
        for m in self.mats:me.materials.append(m)
        me.polygons.foreach_set('material_index',self.slots);me.update()
        o=bpy.data.objects.new(name,me);c.objects.link(o)
        o.parent=parent;o.location=self.p-Vector(parent['rest_pivot_m'])
        o['rest_pivot_m']=list(self.p);o['asset_id_ref']=c['asset_id']
        return o

def _retire(batch,shards):
    """Retire only the geometry that has just been reassembled in this collection."""
    assert sum(len(o.data.vertices) for o in batch)==sum(len(s.v) for s in shards)
    assert sum(len(o.data.polygons) for o in batch)==sum(len(s.f) for s in shards)
    for o in batch:
        me=o.data;bpy.data.objects.remove(o,do_unlink=True)
        if me.users==0:bpy.data.meshes.remove(me)

class _RailClock:
    """Periodic arc-length look-up, with a smooth interval of rest in the station."""
    def __init__(self):
        f,self.length=_track()
        self.n=len(f);self.pitch=self.length/self.n
        self.poses=[(p.copy(),_basis(x,y,z)) for p,x,y,z,_,_ in f]
        def nearest(p):return min(range(self.n),key=lambda i:(f[i][0]-Vector(p)).length)
        self.bay=nearest((238,219,6.2));self.crest=nearest((403,254,63))
        # A creative timing envelope based on mean train height, station approach,
        # and a slower chain tow. Distances and inversion frames remain unaltered.
        weights=[]
        for k in range(self.n):
            i=(self.bay+k)%self.n
            z=sum(f[(i-3*j)%self.n][0].z for j in range(7))/7
            d=min(k,self.n-k)*self.pitch
            coast=sqrt(max(1,2*9.81*(73-z)))
            cruise=(.32+.68*_smooth(d/98))*coast
            tow=_smooth((k*self.pitch-34)/33)*(1-_smooth((k*self.pitch-132)/35))
            speed=cruise+(14.0-cruise)*tow
            weights.append(self.pitch/speed)
        acc=[0.]
        for k in range(self.n):acc.append(acc[-1]+(weights[k]+weights[(k+1)%self.n])*.5)
        self.clock=[u/acc[-1] for u in acc]
        self.crest_phase=self.index_phase(self.crest)
    def _warped(self,t):
        # Sinusoidal velocity ramps yield continuous acceleration at both joins.
        hold=.020;r=.0475
        u=_clamp((t-hold)/(1-2*hold))
        def toe(v):return .5*(v-r/pi*sin(pi*v/r))/(1-r)
        if u<r:return toe(u)
        if u>1-r:return 1-toe(1-u)
        return (u-.5*r)/(1-r)
    def index_phase(self,i):
        if i==self.bay:return 0.
        target=self.clock[(i-self.bay)%self.n];lo=0.;hi=1.
        for j in range(50):
            mid=.5*(lo+hi)
            if self._warped(mid)<target:lo=mid
            else:hi=mid
        return .5*(lo+hi)
    def index(self,phase):
        u=self._warped(phase%1.)
        k=bisect.bisect_right(self.clock,u)-1
        if k>=self.n:return float(self.bay)
        return (k+(u-self.clock[k])/(self.clock[k+1]-self.clock[k])+self.bay)%self.n
    def sample(self,s):
        # We fabricated polyline rails, so positions are linearly interpolated
        # between exactly those vertices. Orientation takes the spherical arc.
        s=s%self.n;k=int(s);v=s-k
        p,q=self.poses[k]
        if v<1e-9:return p.copy(),q.copy()
        p1,q1=self.poses[(k+1)%self.n]
        return p.lerp(p1,v),q.slerp(q1,v)
    def train(self,lead):
        return [self.sample(lead-3*j) for j in range(7)]

def _drawbar(a,b):
    # A local unit-length shaft stretched between the adjacent moving pivots.
    p,q=a;w,r=b
    u=p+q@Vector((-1.27,0,.35));v=w+r@Vector((1.27,0,.35))
    z=(v-u).normalized()
    side=(q@_Y)+(r@_Y)
    x=(side-z*side.dot(z)).normalized();y=z.cross(x)
    return (u+v)*.5,_basis(x,y,z),(v-u).length

def _train(c,root,clock,variant):
    tag='Skyloom | '+variant+' train / '
    batch=_parts(c,tag)
    if not batch:raise RuntimeError('Skyloom: no source train '+variant)
    is_bay=variant=='Bay'
    lead=clock.bay if is_bay else clock.crest
    phase=0. if is_bay else clock.crest_phase
    cstart=clock.train(lead)
    cars=[_Shard(p,q) for p,q in cstart]
    joints=[_Shard(*_drawbar(a,b)) for a,b in zip(cstart,cstart[1:])]
    for o in batch:
        part=o.name.split(' / ')[1]
        if part=='couplers':
            for i,j in enumerate(joints):j.pull(o,i,len(joints))
        elif part in ('leading cowling','headlamps'):cars[0].pull(o,0,1)
        else:
            for i,car in enumerate(cars):car.pull(o,i,7)
    # Frame 481 intentionally duplicates the original frame 1 vertex pose.
    timeline=[cstart]+[clock.train(clock.index(t+phase)) for t in _T[1:-1]]+[cstart]
    prefix='CLK_ridge-skyloom_'+variant
    a=Vector(root['rest_pivot_m'])
    for i,shard in enumerate(cars):
        o=shard.mesh(c,prefix+'_car_%02d'%(i+1),root)
        o['train']=variant;o['row']=i+1;o['nominal_pitch_m']=round(3*clock.pitch,5)
        _drive(o,[w[i][0]-a for w in timeline],[w[i][1] for w in timeline])
    for i,shard in enumerate(joints):
        o=shard.mesh(c,prefix+'_link_%02d'%(i+1),root)
        links=[_drawbar(w[i],w[i+1]) for w in timeline]
        _drive(o,[p-a for p,_,_ in links],[q for _,q,_ in links],
               [Vector((1.,1.,length)) for _,_,length in links])
    _retire(batch,cars+joints)

def _skyloom(c,root):
    clock=_RailClock()
    c['arc_samples']=clock.n
    c['animation_note']='Two articulated trains. Full closed-loop time-lapse, not physical speed.'
    _train(c,root,clock,'Crest')
    _train(c,root,clock,'Bay')

def _hermite(time,stops):
    # stops: (time in seconds, displacement, velocity).
    i=max(0,min(len(stops)-2,bisect.bisect_right([p[0] for p in stops],time)-1))
    t0,y0,v0=stops[i];t1,y1,v1=stops[i+1]
    d=t1-t0;q=_clamp((time-t0)/d)
    return (2*q**3-3*q*q+1)*y0+(q**3-2*q*q+q)*d*v0+(-2*q**3+3*q*q)*y1+(q**3-q*q)*d*v1

def _needle(c,root):
    p=Vector((146,105,56.5))
    g=_pivot(c,'CLK_ridge-needle_drop',p,root)
    _bind(g,_parts(c,'Needle | drop gondola / '))
    stops=[(0,56.5,6.1),(2.85,72.3,0),(4.42,72.3,0),(5.84,62.62,-14.45),
           (6.94,40.79,-25.91),(7.66,21.12,-27.46),(8.61,7.16,0),
           (9.41,8.34,0),(10.22,7.35,0),(11.7,7.35,0),(20,56.5,6.1)]
    _drive(g,loc=[Vector((0,0,_hermite(t*20,stops))) for t in _T])

def _sundial(c,root):
    Q=Vector((218,108,42))
    x=_e(radians(-13));axis=_f(radians(-13));a=radians(39)
    d=x*sin(a)-_Z*cos(a);W=Q+d*29.5
    arm=_pivot(c,'CLK_ridge-sundial_arm',Q,root)
    disc=_pivot(c,'CLK_ridge-sundial_wheel',W,arm)
    rigid=('swing hub','twin boom','edge lights','X-lacing')
    moving=_parts(c,'Sundial | rotor / ')
    _bind(arm,[o for o in moving if o.name.split(' / ')[1] in rigid])
    _bind(disc,[o for o in moving if o.name.split(' / ')[1] not in rigid])
    amplitude=radians(55)
    offset=math.acos(a/amplitude)
    _spin(arm,axis,[a-amplitude*cos(2*_TAU*t+offset) for t in _T],every=1)
    _spin(disc,-d,[3*_TAU*t+.35*sin(2*_TAU*t) for t in _T])

def _kites(c,root):
    R=Vector((393,108,41))
    crown=_pivot(c,'CLK_ridge-kites_crown',R,root)
    chair_parts=('chair support','suspension chains','hanging seat','head cushion',
                 'lap bars','seat pan','shoulder restraints','backrest','upholstery')
    batch=_parts(c,'Kites | flight / ')
    cast=[o for o in batch if o.name.split(' / ')[1] in chair_parts]
    _bind(crown,[o for o in batch if o not in cast])
    holders=[_Shard(R+_e(i*_TAU/24)*13.05) for i in range(24)]
    for o in cast:
        name=o.name.split(' / ')[1]
        if name in ('backrest','upholstery'):
            terra=o.name.endswith('/ terra')
            indices=[i for i in range(24) if (i%3==0)==terra]
        else:indices=list(range(24))
        for k,j in enumerate(indices):holders[j].pull(o,k,len(indices))
    for i,h in enumerate(holders):
        o=h.mesh(c,'CLK_ridge-kites_chair_%02d'%(i+1),crown)
        # The two anchor eyes define the actual swing axis for each chair.
        a=i*_TAU/24;axis=-_e(a-.15)
        _spin(o,axis,[.022*sin(3*_TAU*t+a)-.022*sin(a)+.007*sin(5*_TAU*t) for t in _T],every=3)
    _retire(cast,holders)
    _spin(crown,_Z,[2*_TAU*t+.087*sin(_TAU*t) for t in _T])

def _astrolabe(c,root):
    P=Vector((317,107,0))
    carrier=_pivot(c,'CLK_ridge-astrolabe_carrier',P+_Z*5.45,root)
    ring=_pivot(c,'CLK_ridge-astrolabe_meridian',P+_Z*15.77,root)
    _bind(ring,_parts(c,'Astrolabe | axis / armillary'))
    _spin(ring,_Z,[-_TAU*t for t in _T],every=4)
    for i in range(6):
        Q=P+_e(i*pi/3+.2)*17.31+_Z*(5.95+2.76*(i%2))
        d=_pivot(c,'CLK_ridge-astrolabe_disc_%02d'%(i+1),Q,carrier)
        batch=_parts(c,'Astrolabe | satellite %02d / '%(i+1))
        rigid=('radial beams','piston')
        _bind(carrier,[o for o in batch if o.name.split(' / ')[1] in rigid])
        _bind(d,[o for o in batch if o.name.split(' / ')[1] not in rigid])
        s=1 if i%2==0 else -1
        _spin(d,_Z,[s*(3*_TAU*t+.17*(sin(2*_TAU*t+i)-sin(i))) for t in _T])
    _spin(carrier,_Z,[_TAU*t+.10*sin(_TAU*t) for t in _T])

def _bumper_start(i,j):
    a=(i*1.72+j*2.35+.1)%_TAU
    p=Vector((219-13.1+i*8.62+sin(i*j)*.55,182-5.2+j*5.1+.6*cos(a),.86))
    return p,a

def _bumper_paths():
    """Paired passing lanes with a continuous, reversible steering envelope.

    Each car can drive forward or back up. While it is easing to a stop,
    steering settles into the next lane instead of flipping through 180 degrees.
    """
    poses={}
    for col in range(4):
        home=[_bumper_start(col,j) for j in range(3)]
        order=[0,1,2];first=0 if col%2==0 else 1
        for move,low in enumerate((first,1-first,1-first,first)):
            for lane,which in enumerate(order):
                source=home[lane][0];car=which*4+col
                hs=home[which][1];seq=poses.setdefault(car,[])
                for j in range(120):
                    t=j/120;u=_smooth((t-.135)/.73)
                    if lane in (low,low+1):
                        sign=1 if lane==low else -1
                        v=home[lane+sign][0]
                        mid=.5*(source+v);r=source-mid;ph=pi*u
                        l=sign*1.97*_X
                        p=mid+r*cos(ph)+l*sin(ph)
                        fwd=-r*sin(ph)+l*cos(ph)
                        ang=atan2(fwd.y,fwd.x)-hs
                    else:
                        sign=1 if (move+col)%2 else -1
                        p=source+_X*(sign*1.68*sin(_TAU*u))+_Y*(.18*sin(pi*u)**2)
                        # Idle lane slowly backs up at each horizontal extremum.
                        ang=.165*sin(_TAU*u)-hs
                    # Express the tangent in the car's own initial heading,
                    # choosing the nearest forward/backward driving direction.
                    ref=seq[-1][1] if seq else 0.
                    ang+=pi*round((ref-ang)/pi)
                    seq.append((p,ang))
            order[low],order[low+1]=order[low+1],order[low]
        assert order==[0,1,2]
    for car,seq in poses.items():
        # A symmetric window removes steering impulses. The boundary blend
        # simultaneously restores the original orientation and zero yaw rate.
        end=_TAU*round(seq[-1][1]/_TAU);seq.append((seq[0][0],end))
        raw=[a for p,a in seq]
        kernel=[(k,1+cos(pi*k/16)) for k in range(-16,17)]
        for j,(pos,ang) in enumerate(seq):
            smooth=sum(w*raw[min(_PERIOD,max(0,j+k))] for k,w in kernel)/32
            rest=0. if j<_PERIOD*.5 else end
            fade=_smooth(min(j,_PERIOD-j)/40)
            seq[j]=(pos,rest+(smooth-rest)*fade)
    return poses

def _relay(c,root):
    poses=_bumper_paths()
    a=Vector(root['rest_pivot_m'])
    for i in range(12):
        p=_pivot(c,'CLK_ridge-relay_car_%02d'%(i+1),poses[i][0][0],root)
        _bind(p,_parts(c,'Relay car %02d / '%(i+1)))
        _drive(p,loc=[q-a for q,ang in poses[i]],rot=[Quaternion(_Z,ang) for q,ang in poses[i]],every=2)

def apply():
    """Install portable baked animation exactly once; partial-zone builds are supported."""
    sc=bpy.context.scene
    sc.frame_start=1;sc.frame_end=_PERIOD+1;sc.render.fps=24;sc.render.fps_base=1.
    sc.frame_set(1)
    made=[]
    for slug,fn in (('skyloom',_skyloom),('needle',_needle),('sundial',_sundial),
                    ('kites',_kites),('astrolabe',_astrolabe),('relay',_relay)):
        c=_get(slug)
        if not c or c.get('ridge_animation'):continue
        root=_root(c)
        fn(c,root)
        c['ridge_animation']='480-frame exhibition loop / 24 fps'
        made.append(c['asset_id'])
    sc.frame_set(1)
    return made
