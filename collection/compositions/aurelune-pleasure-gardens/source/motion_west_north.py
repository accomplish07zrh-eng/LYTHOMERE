"""Mist island northern gallery, optional native animation for five assets.

Frame 1 is the unmodified rest pose; 480 intervals at 24 fps make a 20-second
visual loop. Sky-cycle groups repeat the same four liveries three times. Advancing
one group (4 vehicles) closes the loop; individual carriage identities return
after 60 seconds. No hidden drivers, hooks, caches, or cross-asset references.
"""
import bpy
from mathutils import Vector,Quaternion
from math import pi,cos,sin
from motion_thrills import _T,_root,_pivot,_bind,_parts,_spin,_drive
from zone_west_north import SkyCurve,LIFT_Z
T=2*pi
Y=Vector((0,1,0));Z=Vector((0,0,1))

def _branch(c,root,prefix):
    objects=_parts(c,prefix+' | ')
    if not objects:raise RuntimeError('Missing '+prefix+' mesh group')
    point=objects[0].location.copy()
    if any((o.location-point).length>.0001 for o in objects):
        raise RuntimeError('Inconsistent pivots in '+prefix)
    q=_pivot(c,'CTRL_'+prefix,point,root)
    _bind(q,objects)
    return q,objects[0].rotation_euler.z

def _bike(c,root):
    tr=SkyCurve()
    for i in range(12):
        q,yaw=_branch(c,root,'WN_Bike_%02d'%(i+1))
        p,init=tr.pose(tr.slot(i))
        path=[tr.pose(tr.slot(i)+t*tr.L/3) for t in _T]
        # Evaluation is anchored to the original vertex positions at frame 1.
        _drive(q,loc=[q.location+Vector(pos)-Vector(p) for pos,a in path],
               rot=[Quaternion(Z,a-init) for pos,a in path])
        k,_=_branch(c,q,'WN_Crank_%02d'%(i+1))
        axle=Quaternion(Z,yaw)@Y
        _spin(k,axle,[T*13*t for t in _T],1)
        q['visual_rotation_fraction']=1/3
        q['one_vehicle_period_s']=60
    return '12 sky cycles, 4 matching carriage slots per loop. Crank arms turn in local frames.'

def _ring(c,root):
    q,_=_branch(c,root,'WN_LiftCabin')
    q['centre_min_z_m']=.58;q['centre_max_z_m']=2*LIFT_Z-.58
    # Angular speed falls to zero at both vertical turnarounds.
    _drive(q,loc=[q.location+Z*((LIFT_Z-.58)*sin(T*t)) for t in _T],
           rot=[Quaternion(Z,T*t+.5*sin(2*T*t)) for t in _T],every=2)
    return 'Annular observation cabin climbs, turns and descends; static crown and concourse.'

def _wings(c,root):
    for sign,key in ((-1,'L'),(1,'R')):
        q,_=_branch(c,root,'WN_Heron'+key)
        _spin(q,Y,[-sign*(.287*sin(2*T*t)+.042*sin(4*T*t)) for t in _T],2)
    return 'A pair of 14-feather wings sweep about independent mechanical hinges.'

def _rail(c,root):
    q,_=_branch(c,root,'WN_ModelTrain')
    _spin(q,Z,[T*t+.138*sin(T*t) for t in _T],2)
    return 'A locomotive and four passenger cars circle the miniature mountain town.'

def _post(c,root):
    q,_=_branch(c,root,'WN_PostCarrier')
    _spin(q,Z,[2*T*t-.343*sin(2*T*t) for t in _T],2)
    return 'Sealed pneumatic carrier circles the glazed mail tube twice.'

def apply():
    sc=bpy.context.scene;sc.frame_start=1;sc.frame_end=481
    sc.render.fps=24;sc.render.fps_base=1.;sc.frame_set(1)
    done=[]
    for k,f in (('sky-cycles',_bike),('cloud-lift',_ring),('heron',_wings),('diorama',_rail),('post',_post)):
        c=bpy.data.collections.get('asset__wisp-'+k)
        if not c or c.get('wisp_motion'):continue
        root=_root(c);c['motion_notes']=f(c,root)
        c['wisp_motion']='v1';c['motion_seconds']=20.;c['motion_fps']=24
        c['motion_first_frame']=1;c['motion_last_frame']=481
        c['animation']='visual-loop';done.append(k)
    sc.frame_set(1)
    return done

