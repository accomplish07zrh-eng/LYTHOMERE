"""Twenty-second Cloud Mirror movement study. No constraints or external drivers.
The authored track and the train consume the same C² closed spline. Fixed roots
keep actions in the correct space even after an individual collection is detached.
"""
import bpy,math
from math import sin,cos,pi,floor
from mathutils import Vector,Quaternion,Matrix
from bisect import bisect_right
from zone_island_south import _group,rail_points,PINE_KEYS,SKY_A,SKY_LENGTH,sky_point
T=480;TAU=2*pi
def _parts(c,key,count):
    a=sorted([o for o in c.objects if o.name.startswith(key)],key=lambda o:o.name)
    if len(a)!=count:raise RuntimeError(f'{c.name}: {key} found {len(a)} pieces; expected {count}')
    return a
def _root(c):
    e=bpy.data.objects.new('Cloud root • '+c['asset_id'],None);c.objects.link(e)
    e.empty_display_type='PLAIN_AXES';e.empty_display_size=.5
    e.location=(c['anchor_x'],c['anchor_y'],c.get('anchor_z',0.))
    e['cloud_motion_anchor']=True;e['cycle_seconds']=20;e['frames']=[1,481]
    return e
def _bind(o,r):
    o.parent=r;o.matrix_parent_inverse=Matrix.Identity(4);o.location-=r.location
def _keys(o,field,i,values):
    ad=o.animation_data_create()
    if ad.action is None:ad.action=bpy.data.actions.new('Cloud sequence • '+o.name)
    f=ad.action.fcurves.new(data_path=field,index=i)
    f.keyframe_points.add(len(values));last=len(values)-1
    f.keyframe_points.foreach_set('co',[v for j,q in enumerate(values) for v in (1+T*j/last,float(q))])
    for k in f.keyframe_points:k.interpolation='LINEAR'
    f.update()

def _train(c):
    cars=_parts(c,'Cloud pine • coach',5)
    root=_root(c)
    pts=rail_points(PINE_KEYS,126);pts.append(pts[0].copy());arc=[.0]
    for p,q in zip(pts,pts[1:]):arc.append(arc[-1]+(q-p).length)
    length=arc[-1];c['motion_path_m']=round(length,3)
    def sample(s):
        s=s%length;i=bisect_right(arc,s)-1
        return pts[i].lerp(pts[i+1],(s-arc[i])/(arc[i+1]-arc[i]))
    def closest(p):
        d=1e8;arg=0
        for i,(q,r) in enumerate(zip(pts,pts[1:])):
            v=r-q;t=min(1,max(0,v.dot(p-q)/v.length_squared))
            d0=(p-q-t*v).length_squared
            if d0<d:d=d0;arg=arc[i]+t*v.length
        return arg
    def attitude(s):
        f=(sample(s+1.047)-sample(s-1.047)).normalized()
        l=Vector((-f.y,f.x,0.)).normalized();u=f.cross(l).normalized()
        return Matrix((f,l,u)).transposed().to_quaternion()
    for ob in cars:
        _bind(ob,root);ob.rotation_mode='QUATERNION'
        p0=ob.location.copy();s0=closest(p0);prev=Quaternion((1.,0.,0.,0.))
        xyz=[];rot=[]
        for f in range(T+1):
            t=f/T
            d=(t-.43*sin(TAU*t)/TAU-.24*sin(2*TAU*t)/(2*TAU))*length
            p=sample(s0+d);q=attitude(s0+d)
            if f in (0,T):p=p0;q=Quaternion((1.,0.,0.,0.))
            if q.dot(prev)<0:q.negate()
            xyz.append(tuple(p));rot.append(tuple(q));prev=q
        for i,values in enumerate(zip(*xyz)):_keys(ob,'location',i,values)
        for i,values in enumerate(zip(*rot)):_keys(ob,'rotation_quaternion',i,values)
    c['motion_note']='Five individually posed timber coaches traverse the low crossing and upper bridge.'

def _scroll(c):
    a=_parts(c,'Cloud scroll • cabin',8);r=_root(c)
    for j,o in enumerate(a):
        _bind(o,r);start=SKY_A+j*SKY_LENGTH/8
        ps=[];angles=[]
        for i in range(T+1):
            h=start+i*SKY_LENGTH/T
            u,v,t=sky_point(h)
            ps.append((u,v));angles.append(t-TAU*floor(h/SKY_LENGTH))
        ps[0]=ps[-1]=tuple(o.location.xy)
        angles[0]=o.rotation_euler.z;angles[-1]=angles[0]-TAU
        for k,values in enumerate(zip(*ps)):_keys(o,'location',k,values)
        _keys(o,'rotation_euler',2,angles)
    c['motion_note']='Eight hanging cabins maintain equal spacing along the closed stadium guideway.'

def _harp(c):
    r=_root(c);o=_parts(c,'Cloud harp • moving crown',1)[0];_bind(o,r)
    _keys(o,'rotation_euler',2,[-TAU*j/24 for j in range(25)])
    c['motion_note']='The twelve suspended double seats and folded canopy share one common spindle.'

def _wings(c):
    r=_root(c)
    for i,o in enumerate(_parts(c,'Shadow • articulated wing',2)):
        _bind(o,r);s=1 if 'high' in o.name else -1
        _keys(o,'rotation_euler',1,[s*(.169*sin(5*TAU*i/160)+.036*sin(10*TAU*i/160)) for i in range(161)])
    c['motion_note']='Two articulated phoenix wings pivot in the screen plane, through five beats.'

def apply():
    scene=bpy.context.scene;scene.render.fps=24;scene.render.fps_base=1.
    scene.frame_start=1;scene.frame_end=481;scene.frame_set(1)
    for key,fn in (('pine-run',_train),('sky-scroll',_scroll),('sky-harp',_harp),('shadow-theatre',_wings)):
        c=_group(key)
        if c is None or any(o.get('cloud_motion_anchor') for o in c.objects):continue
        fn(c)
    scene.frame_set(1)
