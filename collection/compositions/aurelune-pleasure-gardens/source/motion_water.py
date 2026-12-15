"""LYTHOMERE • animated harbor and small promenade machinery.

Call apply() after the respective zone builders and optional detail pass.
Native Blender F-curves, 24 fps, 1..481 closing key. No callbacks, drivers,
network, physics or runtime scripts. A fixed datum in the asset collection
insulates child motion from recentering on export. All movement is illustrative,
not operator controls or an engineering model. The six visually identical
boats in each channel advance by ONE berth per cycle, not one 20s speed-lap.
"""
from bisect import bisect_right
from math import sin,cos,pi,atan2,asin,hypot,sqrt,exp
import bpy
from mathutils import Vector,Quaternion,Matrix

PERIOD=480
TAU=2*pi
STAMP='LYT_HARBOR_LOOP_2'
ZERO=Vector((0,0,0))
UNIT=Quaternion((1,0,0,0))

def _get(slug):return bpy.data.collections.get('asset__'+slug)

def _pieces(c,markers):
    return [ob for ob in c.objects if ob.name.startswith(markers)]

def _expect(c,markers,n):
    obs=_pieces(c,markers)
    if len(obs)!=n:
        raise ValueError('%s %s: expected %s parts; found %s'%(c.name,markers,n,len(obs)))
    return obs

def _empty(c,name,offset,parent=None):
    o=bpy.data.objects.new('HW | '+name,None);c.objects.link(o)
    o.empty_display_type='PLAIN_AXES';o.empty_display_size=.48
    o.parent=parent;o.location=offset
    return o

def _base(c,note):
    root=_empty(c,c['asset_id']+' | datum',(c['anchor_x'],c['anchor_y'],c.get('anchor_z',0.)))
    root[STAMP]=True
    root['role']='Static local datum; export recentering goes here'
    root['cycle_seconds']=20.;root['cycle_first']=1;root['cycle_last']=481
    c['motion_note']=note
    c['motion_use']='Illustrative keyed movement only, not ride or equipment controls.'
    return root

def _bind(items,pivot,world_origin):
    """Subtract the parent datum without decomposing/authored transforms."""
    point=Vector(world_origin)
    for o in items:
        if o.parent is not None:raise ValueError('Unexpected parent of '+o.name)
        o.parent=pivot;o.matrix_parent_inverse=Matrix.Identity(4)
        o.location-=point

def _rig(c,root,title,at,items):
    if not items:raise ValueError('No pieces for '+title)
    ob=_empty(c,title,Vector(at)-root.location,root)
    _bind(items,ob,at)
    ob['bound_parts']=len(items)
    return ob

def _curve(o,path,index,values):
    """A small action per independent mechanism. Sample times span 20 seconds."""
    values=list(values)
    if not values:return
    if max(values)-min(values)<1.e-8:return
    data=o.animation_data_create()
    if data.action is None:data.action=bpy.data.actions.new('Aurelune | '+o.name)
    fc=data.action.fcurves.new(data_path=path,index=index)
    fc.keyframe_points.add(len(values))
    step=PERIOD/(len(values)-1)
    fc.keyframe_points.foreach_set('co',[q for j,v in enumerate(values) for q in (1.+j*step,float(v))])
    for key in fc.keyframe_points:key.interpolation='LINEAR'
    fc.update()

def _keys(o,path,vecs):
    for index,values in enumerate(zip(*vecs)):_curve(o,path,index,values)

def _turn(o,axis,n,modulation=0.):
    N=abs(n)*32
    _curve(o,'rotation_euler',axis,[TAU*n*j/N+modulation*sin(TAU*j/N) for j in range(N+1)])

def _samples(n=120):return [j/n for j in range(n+1)]

def _quaternions(o,qq):
    o.rotation_mode='QUATERNION'
    last=qq[0].copy();o.rotation_quaternion=last
    values=[]
    for q in qq:
        q=q.copy()
        if q.dot(last)<0:q.negate()
        values.append(tuple(q));last=q
    _keys(o,'rotation_quaternion',values)

def _center(o):
    """Object centroid, including the meshes authored with world coordinates."""
    if o.type=='MESH':
        vs=o.data.vertices
        pt=sum((v.co for v in vs),ZERO.copy())/len(vs)
    elif o.type=='CURVE':
        vs=o.data.splines[0].points
        pt=sum((Vector(v.co[:3]) for v in vs),ZERO.copy())/len(vs)
    else:pt=ZERO.copy()
    return o.matrix_basis@pt

def _cluster(obs,positions):
    """Rigid craft parts are assigned by geometry rather than .001 suffixes."""
    sets=[[] for p in positions]
    for ob in obs:
        q=_center(ob)
        sets[min(range(len(sets)),key=lambda i:(q-positions[i]).length_squared)].append(ob)
    return sets

def _rail_and_rate(c,strip):
    # The authored mesh stores paired port/starboard edges. Compute centreline
    # from those vertices so both the miniature and motion share one path.
    ob=_expect(c,strip,1)[0]
    vs=ob.data.vertices
    rail=[ob.matrix_basis@((vs[i].co+vs[i+1].co)*.5) for i in range(0,len(vs),2)]
    arc=[0.];clock=[0.];n=len(rail)
    for i,a in enumerate(rail):
        b=rail[(i+1)%n]
        delta=b-a;d=delta.length
        if d<1.e-5:raise ValueError('Degenerate channel segment at %d'%i)
        # Greater time per metre in climbs, less in the long downhill chute.
        arc.append(arc[-1]+d);clock.append(clock[-1]+d+.86*delta.z)
    def position(seconds):
        u=seconds%clock[-1]
        k=min(n-1,bisect_right(clock,u)-1)
        return rail[k].lerp(rail[(k+1)%n],(u-clock[k])/(clock[k+1]-clock[k]))
    return rail,clock,arc,position

def _boats(c,logs):
    strip,prefix,berths,part_count=(
        ('Flume | continuous current','Flume log | ',(3,23,65,110,153,188),11)
        if logs else ('Rapids | water','Raft | ',(5,29,53,77,98,126),20))
    rail,clock,arc,sample=_rail_and_rate(c,strip)
    if len(rail)!=(220 if logs else 144):raise ValueError('Channel mesh topology was changed')
    key=[clock[k] for k in berths]
    widths=[(key[(i+1)%6]-key[i])%clock[-1] for i in range(6)]
    # Harmonic mean velocities at exchange points; smooth across the cut.
    rates=[2/(1/widths[i-1]+1/widths[i]) for i in range(6)]
    centers=[rail[i]+Vector((0,0,.017 if logs else 0.)) for i in berths]
    def heading(i):
        delta=rail[(i+1)%len(rail)]-rail[i]
        return atan2(delta.y,delta.x)
    pitches=list(c.get('motion_launch_pitches',[0.]*6))
    groups=_cluster(_expect(c,prefix,6*part_count),centers)
    if any(len(g)!=part_count for g in groups):
        raise ValueError('Boat fixtures are no longer clustered into six complete hulls.')
    root=_base(c,'Six visually identical craft advance one berth on the actual water mesh. At frame 481 their positions and poses match frame 1 as a cyclic permutation; not one full-speed lap.')
    c['motion_rail_metres']=round(arc[-1],3);c['motion_berth_indices']=list(berths)
    c['motion_loop']='six-identical-craft-permutation';c['motion_lap_seconds']=120.
    for i,parts in enumerate(groups):
        label='Canyon launch ' if logs else 'Reef raft '
        j=(i+1)%6
        ob=_rig(c,root,label+str(i+1),centers[i],parts)
        ob['next_berth']=j+1;ob['route_asset']=c['asset_id']
        ob['craft_number']=i+1
        ob['craft_length_m']=6.6 if logs else 5.44
        a,b=heading(berths[i]),heading(berths[j])
        pp=[];qq=[]
        for t in _samples(240):
            # Monotone cubic progression, faster on the descent.
            u=key[i]+t*(1-t)**2*rates[i]+(3-2*t)*t*t*widths[i]-t*t*(1-t)*rates[j]
            p=sample(u)
            if logs:
                tangent=sample(u+1.8)-sample(u-1.8)
                yaw=atan2(tangent.y,tangent.x)
                pitch=atan2(tangent.z,max(1.e-5,tangent.xy.length))
                # Six original boats were posed level. Let keel pitch settle
                # gently on approach to each authored berth so the cut is exact.
                k=min(1.,min(t,1-t)/.084);w=k*k*(3-2*k)
                aim=a if t<.5 else b
                yaw+=atan2(sin(aim-yaw),cos(aim-yaw))*(1-w)
                initial_pitch=pitches[i];dest_pitch=pitches[j]
                attitude=pitch*w+(initial_pitch if t<.5 else dest_pitch)*(1-w)
                q=Quaternion((0,0,1),yaw)@Quaternion((0,1,0),initial_pitch-attitude)@Quaternion((0,0,1),-a)
                p.z+=.017
            else:
                # Round rafts pirouette about their centre, preserving the
                # eight-seat orientation exactly after one turn.
                q=Quaternion((0,0,1),TAU*t+.17*sin(3*TAU*t))@Quaternion((1,0,0),.017*sin(TAU*4*t))
                p.z+=.034*sin(4*TAU*t)
            if t==0:p=centers[i];q=UNIT
            if t==1:p=centers[j];q=Quaternion((0,0,1),b)@Quaternion((0,1,0),pitches[i]-pitches[j])@Quaternion((0,0,1),-a) if logs else UNIT
            pp.append(tuple(p-root.location));qq.append(q)
        _keys(ob,'location',pp);_quaternions(ob,qq)

def _galleon(c):
    names=('flared planked hull','rail','baluster','rivet','stay','shroud','figurehead','upholstered bench','backrest','lap bar')
    parts=_pieces(c,tuple('Galleon | '+n for n in names))
    if len(parts)!=144:raise ValueError('Galleon vessel: expected 144 moving pieces, found '+str(len(parts)))
    parts.extend(_pieces(c,'Carvel | '))
    root=_base(c,'Two pendulum swings in 20 seconds about the modeled axle. Towers, axle, enclosure and boarding pier stay fixed.')
    ob=_rig(c,root,'Galleon | swinging hull',(335,-267,34),parts)
    phase=asin(.29/.82)
    _curve(ob,'rotation_euler',1,[.29-.82*sin(phase+2*TAU*t) for t in _samples(240)])

def _rose(c):
    live=('Mast collar | ','Wind rose cabin | ','Sail | ','Wind rose | spoke','Wind rose | stay','Wind rose | rib',
          'Wind rose | tensile awning','Wind rose | globe','Wind rose | boss')
    parts=_pieces(c,live)
    if len([o for o in parts if 'shaped shell' in o.name])!=10:raise ValueError('Wind rose cabin count')
    root=_base(c,'Ten sail gondolas on the same hub as the copper spokes, stays and scalloped shade.')
    ob=_rig(c,root,'Regatta carousel | common turntable',(406,-258,0),parts)
    _turn(ob,2,1,.057)

def _marina(c):
    centers=[Vector((x,y,.39)) for x,y in [(129,-292),(129,-307),(146,-303),(162,-293),(179,-303),(187,-277),(204,-263)]]
    sets=_cluster(_pieces(c,('Regatta | ','Sail | ')),centers)
    if any(len(g)!=16 for g in sets):raise ValueError('Marina: missing hull or sail pieces')
    for g,hardware in zip(sets,_cluster(_pieces(c,'Mast collar | '),centers)):g.extend(hardware)
    root=_base(c,'Seven independent sailboats lift and rock gently. Pilings, piers and handrails remain stationary.')
    for i,parts in enumerate(sets):
        ob=_rig(c,root,'Moored sloop '+str(i+1),centers[i],parts)
        q=i*1.85
        _curve(ob,'location',2,[ob.location.z+.043*sin(3*TAU*t)*cos(q)+.025*sin(5*TAU*t)*sin(q) for t in _samples()])
        _curve(ob,'rotation_euler',0,[.021*sin(q+2*TAU*t)-.021*sin(q) for t in _samples()])
        _curve(ob,'rotation_euler',1,[.011*sin(3*TAU*t)*cos(i*2.3) for t in _samples()])

def _fountain(c):
    root=_base(c,'Six phased pairs of fountains around the shell bowl. A 20-second pulse pattern returns exactly to the original arcs.')
    sets=[[] for i in range(6)]
    for o in _expect(c,'Foam | arching water jet',18):
        x,y,z=o.data.splines[0].points[0].co[:3]
        if z>.6:continue
        u=round((atan2(y+205,x-275)-.2)*6/TAU)%6
        sets[u].append(o)
    if any(len(g)!=2 for g in sets):raise ValueError('Six paired water jets are required')
    for i,parts in enumerate(sets):
        pivot=_rig(c,root,'Six-petal jets '+str(i+1),(275,-205,.42),parts)
        q=i*TAU/6
        _curve(pivot,'scale',2,[1+.125*(sin(TAU*3*t+q)-sin(q))+.04*sin(6*TAU*t) for t in _samples()])

def _lake(c):
    root=_base(c,'Lacquered wavelets move across the lake. Shoreline, physical water level, vegetation and piers are fixed.')
    ripples=_pieces(c,'Lagoon | glint')
    for j in range(3):
        group=ripples[j::3]+_pieces(c,'Tidal lace '+str(j)+' | ')
        if not group:continue
        ob=_rig(c,root,'Lake | wavelet band '+str(j+1),(186,-278,.36),group)
        for k in range(2):
            _curve(ob,'location',k,[ob.location[k]+(.27 if k==0 else .13)*(sin((j+2)*TAU*t+j*1.87+k)-sin(j*1.87+k)) for t in _samples()])
        _curve(ob,'location',2,[ob.location.z+.0065*sin((3+j)*TAU*t) for t in _samples()])

def _lens(c):
    parts=_pieces(c,'Beacon rotor | ')
    if not parts:return
    root=_base(c,'A slowly turning annular lantern reflector; no simulated detection or control system.')
    ob=_rig(c,root,'Lantern | annular hood',(225,-300,51.),parts)
    _turn(ob,2,2)

def _beam_motion(ob,parent,origin,a,targets):
    """Animate the articulated rod, not an unconnected floating cabin.

    The cylinder keeps its native mesh at the design length. A local Z scale
    handles telescoping. Rotational deltas avoid Euler gimbal jumps at pitch=0.
    """
    _bind([ob],parent,origin)
    p=ob.location.copy();q=ob.rotation_euler.to_quaternion()
    a=Vector(a);v0=Vector(targets[0])-a
    pp=[];qq=[];scales=[]
    for b in targets:
        v=Vector(b)-a
        pp.append(tuple(p+(v-v0)*.5))
        qq.append(v0.rotation_difference(v)@q);scales.append(v.length/v0.length)
    _keys(ob,'location',pp);_quaternions(ob,qq);_curve(ob,'scale',2,scales)

def _bees(c):
    xyz=Vector((-404,36.63,0));root=_base(c,'Six linked bee cabins on one turntable. Each primary arm keeps its design length while the lower strut telescopes.')
    hub=_rig(c,root,'Honey | rotating hub',xyz,_pieces(c,('Honey | spindle','Honey | hive course','Honey | crown pearl')))
    _turn(hub,2,1,.032)
    arms=_expect(c,'Honey | articulated arm',12)
    rams=_expect(c,'Honey | piston',12)
    body=_pieces(c,('Honey | hull','Honey | black band','Honey | face','Honey | seat','Honey | back','Honey | restraint','Honey | wing','Honey | eye','Honey | antenna'))
    cabins=[[] for i in range(6)]
    for o in body:
        d=_center(o)-xyz
        cabins[round(atan2(d.y,d.x)*6/TAU)%6].append(o)
    if any(len(g)!=14 for g in cabins):raise ValueError('Expected six complete bee cabins')
    for i,g in enumerate(cabins):
        a=i*TAU/6
        def p(r,v,h):return xyz+Vector((r*cos(a)-v*sin(a),r*sin(a)+v*cos(a),h))
        z0=2.67+1.24*sin(2*a);arm_length=hypot(5.09,z0-3.34)
        def pose(t):
            z=2.67+1.24*sin(2*a+TAU*3*t)
            dr=sqrt(arm_length**2-(z-3.34)**2)-5.09
            return dr,z
        poses=[pose(t) for t in _samples()]
        q=p(5.92,0,z0)
        cab=_empty(c,'Honey | lift '+str(i+1),q-xyz,hub)
        _bind(g,cab,q)
        _keys(cab,'location',[tuple(p(5.92+dr,0,z)-xyz) for dr,z in poses])
        for s in (-1,1):
            for rods,u,z,hscale,r0 in ((arms,.66,3.21,1.,5.75),(rams,.96,1.5,.59,3.65)):
                start=p(u,.36*s,z)
                tips=[p(r0+dr*hscale,s*.36,3.21+(h-3.34)*hscale) for dr,h in poses]
                mid=(start+tips[0])*.5
                rod=min(rods,key=lambda o:(o.location-mid).length_squared)
                if (rod.location-mid).length>.002:raise ValueError('Beam attachment point not found.')
                rods.remove(rod)
                _beam_motion(rod,hub,xyz,start,tips)

def _rockers(c):
    root=_base(c,'Three paired whale rockers with phase-offset tilts. Original stationary mounts, buffers and central axles.')
    names=('Whales | beam','Whales | painted body','Whales | nose','Whales | eye','Whales | tail fluke','Whales | grab rail','Whales | foot bar','Whales | saddle','Whales | backrest')
    centers=[Vector((150,-36-y,1.58)) for y in (-4.,1.,6.)]
    sets=_cluster(_pieces(c,names),centers)
    for i,(g,a) in enumerate(zip(sets,(.12,-.097,.05))):
        if len(g)!=28:raise ValueError('Whale rocker: expected beam and two whale seats; found '+str(len(g)))
        ob=_rig(c,root,'Whale fulcrum '+str(i+1),centers[i],g)
        stroke=max(abs(a),.087);phase=asin(a/stroke)
        _curve(ob,'rotation_euler',1,[atan2(sin(stroke*sin(phase+(4+i)*TAU*t)),1.)-atan2(sin(a),1.) for t in _samples(240)])

def _drum(c):
    root=_base(c,'Sixteen hand-posed stages of flight. Three drum rotations and four synchronized hand cranks.')
    drum=_rig(c,root,'Dawn zoetrope | slotted drum',(404,37,0),_pieces(c,('Zoetrope | slit drum','Zoetrope | border','Zoetrope | body','Zoetrope | head','Zoetrope | wing','Zoetrope | rim light','Zoetrope | hoop')))
    _turn(drum,2,3)
    centers=[Vector((404+x,36+y,1.66)) for x in (-3.7,3.7) for y in (-3.69,5.69)]
    groups=_cluster([o for o in c.objects if o.name.startswith(('Zoetrope | crank','Zoetrope | spoke','Zoetrope | handle')) and not o.name.startswith('Zoetrope | crank pillar')],centers)
    for i,group in enumerate(groups):
        pivot=_rig(c,root,'Dawn zoetrope | hand crank '+str(i+1),centers[i],group)
        _turn(pivot,1,6)

def _organ(c):
    root=_base(c,'Eight stepping keys with phase-matched arcs of water; silent visual study, not audio playback.')
    jets=_expect(c,'Hydraulis | water arc',8)
    for i in range(8):
        x=-404-(i-3.5)*1.85
        curves=[o for o in jets if abs(_center(o).x-x)<.1]
        keys=[o for o in _pieces(c,('Hydraulis | pedal key','Hydraulis | inlay')) if abs(o.location.x-x)<.1]
        if len(curves)!=1 or len(keys)!=2:raise ValueError('Hydraulis registers do not match')
        ob=_rig(c,root,'Hydraulis | stream '+str(i+1),(x,-36.32,1.131),curves)
        pedal=_rig(c,root,'Hydraulis | key '+str(i+1),(x,-35.34,.5),keys)
        def wave(t):return (.5-.5*cos(TAU*(2*t-i/8)))**3
        values=[wave(t)-wave(0.) for t in _samples()]
        _curve(ob,'scale',2,[1+.27*q for q in values])
        _curve(pedal,'rotation_euler',0,[-.021*q for q in values])

BUILDERS=(
 ('tide-cloud-flume',lambda c:_boats(c,True)),
 ('tide-reef-rapids',lambda c:_boats(c,False)),
 ('tide-galleon',_galleon),('tide-wind-rose',_rose),('tide-regatta',_marina),
 ('tide-shell-fountain',_fountain),('tide-mirror-lagoon',_lake),('tide-moon-beacon',_lens),
 ('promenade-honey-lift',_bees),('promenade-whale-rockers',_rockers),
 ('promenade-dawn-zoetrope',_drum),('promenade-tide-organ',_organ)
)

def apply():
    """Install in the collections present, safely skipping previously bound rigs."""
    s=bpy.context.scene;s.render.fps=24;s.render.fps_base=1.
    s.frame_start=1;s.frame_end=PERIOD+1;s.frame_set(1)
    for slug,builder in BUILDERS:
        c=_get(slug)
        if c is not None and not any(o.get(STAMP,False) for o in c.objects):builder(c)
    s.frame_set(1)
