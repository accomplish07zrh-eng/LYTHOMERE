"""Cloud Island North: portable transform animation for original exhibits.
Each rig has a static root at its own asset anchor, with frame-1 geometry intact.
Use 1..480 for a 20 s exhibition loop. Frame 481 is the repeated endpoint.
No handlers, hidden scripts, simulation cache or external service required.
"""
import bpy,math,bisect
from math import pi,sin,cos,sqrt,asin,radians
from mathutils import Quaternion,Vector
from zone_island_north import V,X,Y,Z,T,_e,_f,_cableline,_kartline
from motion_thrills import _root,_pivot,_drive,_spin,_bind,_T,_parts

def _branch(c,parent,prefix,key):
    objs=_parts(c,prefix+' / ')
    if not objs:raise RuntimeError('No moving source parts for '+prefix)
    p=objs[0].location.copy()
    o=_pivot(c,'CLK_'+c['asset_id']+'_'+key,p,parent)
    _bind(o,objs)
    return o

class _Pace:
    """Arc clock with spatial easing near the gondola terminals."""
    def __init__(self,route,weight):
        self.route=route
        speed=[weight(s,p) for s,p in zip(route.lengths,route.p)]
        self.tt=[0.]
        for i,(s,b) in enumerate(zip(route.lengths,route.lengths[1:])):
            self.tt.append(self.tt[-1]+(b-s)*.5*(speed[i]+speed[(i+1)%len(speed)]))
        self.tt=[k/self.tt[-1] for k in self.tt]
    @staticmethod
    def _interp(x,A,B):
        j=max(0,min(len(A)-2,bisect.bisect_right(A,x)-1))
        return B[j]+(B[j+1]-B[j])*(x-A[j])/(A[j+1]-A[j])
    def time(self,s):return self._interp(s,self.route.lengths,self.tt)
    def phase(self,u):return self._interp(u%1.,self.tt,self.route.lengths)

def _circuit(c,parent,prefix,route,count,offset,weight):
    clock=_Pace(route,weight)
    for i in range(count):
        o=_branch(c,parent,prefix+'%02d'%(i+1),'vehicle_%02d'%(i+1))
        s=route.length*(i/count)+offset
        phase=clock.time(s)
        root=Vector(parent['rest_pivot_m'])
        base=route.pose(s)
        sample=[base]+[route.pose(clock.phase(t+phase)) for t in _T[1:-1]]+[base]
        _drive(o,loc=[p-root for p,a in sample],
               rot=[Quaternion(Z,h-base[1]) for p,h in sample])
        o['start_fraction']=s/route.length
    c['loop_length_m']=round(route.length,3)

def _cable(c,root):
    route=_cableline()
    def weight(s,p):
        f=max(0.,min(1.,(min(p.x-578,776-p.x))/27))
        return 1.89-.89*(f*f*(3-2*f))
    _circuit(c,root,'CB_Cabin_',route,14,3.6,weight)
    for side in ('West','East'):
        o=_branch(c,root,'CB_'+side+' | drive','return_'+side)
        _spin(o,Z,[12*T*t for t in _T],1)

def _racing(c,root):
    route=_kartline()
    def weight(s,p):
        q=route.point(s-2);r=route.point(s+2)
        return 1+2.35*(1-(p-q).normalized().dot((r-p).normalized()))
    _circuit(c,root,'KT_Car_',route,10,route.length*.032,weight)

def _sails(c,root):
    hub=_branch(c,root,'GL_Hub','windmill')
    _spin(hub,Z,[2*T*t+.097*sin(T*t) for t in _T])
    for i in range(8):
        n=_branch(c,hub,'GL_Wing_%02d'%(i+1),'glider_%02d'%(i+1))
        a=i*pi/4+.18
        _spin(n,_f(a),[radians(6.24)*(sin(2*T*t+a)-sin(a)) for t in _T],2)

def _skippers(c,root):
    for i in range(6):
        o=_branch(c,root,'SK_Basket_%02d'%(i+1),'basket_%02d'%(i+1))
        a=i*pi/3+.42
        _drive(o,loc=[o.location+Z*(2.69*(sin(2*T*t+a)-sin(a))) for t in _T],every=2)

def _science(c,root):
    for i in range(13):
        o=_branch(c,root,'SP_Bob_%02d'%(i+1),'pendulum_%02d'%(i+1))
        _spin(o,X,[radians(17.4)*sin((i+6)*T*t) for t in _T],1)

def _works(c,root):
    f=_branch(c,root,'ST_Flywheel','flywheel')
    rod=_branch(c,root,'ST_Rod','coupler')
    slider=_branch(c,root,'ST_Slider','piston')
    P=Vector(f['rest_pivot_m'])-Y*2.79-Vector(root['rest_pivot_m'])
    t=[3*T*u+.18*sin(2*T*u) for u in _T]
    _spin(f,Y,[-a for a in t],1)
    # The eccentric and small-end positions are computed from one crank angle.
    # The linkage has a constant length, not a free-floating animated piston.
    a=[P+2.57*(X*cos(h)+Z*sin(h)) for h in t]
    b=[P+X*(2.57*cos(h)+sqrt(10.03**2-(2.57*sin(h))**2)) for h in t]
    rot=[Quaternion(Y,asin(2.57*sin(h)/10.03)) for h in t]
    _drive(rod,loc=a,rot=rot)
    _drive(slider,loc=b)
    for i,ratio in enumerate((3,-4,6)):
        o=_branch(c,root,'ST_Gear_%02d'%(i+1),'gear_%02d'%(i+1))
        _spin(o,Y,[ratio*h/3 for h in t],1)

def _orison(c,root):
    for j in range(9):
        o=_branch(c,root,'CI_Pod_%02d'%(j+1),'suspended_row_%02d'%(j+1))
        rot=[]
        for t in _T:
            a=radians(4.12)*sin(2*T*t)+radians(.76)*sin((j//3+3)*T*t)
            b=radians(1.67)*sin(3*T*t)*(1-.069*(j%3))
            rot.append(Quaternion(X,a)@Quaternion(Y,b))
        _drive(o,rot=rot,every=2)

def _carillon(c,root):
    # Independent staggered rocker strikes; visual-only, not a playback engine.
    for i in range(19):
        o=_branch(c,root,'CH_Mallet_%02d'%(i+1),'hammer_%02d'%(i+1))
        a=i*T/19
        def pulse(t):return ((1+cos((3+(i%3))*T*t-a))/2)**7
        _spin(o,X,[radians(10.6)*(pulse(t)-pulse(0)) for t in _T],2)

def apply():
    scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=481
    scene.render.fps=24;scene.render.fps_base=1.
    scene.frame_set(1)
    done=[]
    for k,fn in (('highline',_cable),('ribbon',_racing),('sailwing',_sails),('skippers',_skippers),
                 ('foundry',_works),('orison',_orison),('spectrum',_science),('carillon',_carillon)):
        c=bpy.data.collections.get('asset__cloud-'+k)
        if c is None or c.get('island_animation'):continue
        r=_root(c)
        fn(c,r);done.append(k)
        c['island_animation']='20 s exhibition / 24 fps; 1..481 inclusive'
    scene.frame_set(1)
    return done
