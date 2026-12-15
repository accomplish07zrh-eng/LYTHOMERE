"""24 fps, 20-second chamber animation passes. Frames 1 and 481 coincide.

Every visible moving part belongs to its venue. A fixed in-collection empty
holds the venue's world anchor so that local tracks survive a GLB pivot shift.
This is exhibit choreography, not a mechanical or safety model.
"""
import bpy
from math import hypot,pi,tau,sin,cos,acos,asin,atan2,exp
from bisect import bisect_right
from mathutils import Matrix, Vector

FIRST=1;SPAN=480;LAST=481;TAG='LUCENT_CHAMBER_LOOP_v3'

def _root(c):
    fixed=bpy.data.objects.new('LUCENT / '+c['asset_id']+' / local datum',None)
    fixed.empty_display_type='PLAIN_AXES';fixed.empty_display_size=.42
    c.objects.link(fixed);fixed.location=(c['anchor_x'],c['anchor_y'],c['anchor_z'])
    fixed[TAG]=True;fixed['loop_seconds']=20.;fixed['loop_from']=FIRST;fixed['loop_to']=LAST
    return fixed

def _bind(o,root):
    if o.parent is not None:raise ValueError('Unexpected pre-existing parent: '+o.name)
    pos=o.location.copy();o.parent=root;o.matrix_parent_inverse=Matrix.Identity(4)
    o.location=pos-root.location

def _keys(o,path,index,vals):
    anim=o.animation_data_create()
    if not anim.action:anim.action=bpy.data.actions.new('Lucent • '+o.name)
    f=anim.action.fcurves.new(data_path=path,index=index)
    f.keyframe_points.add(len(vals))
    f.keyframe_points.foreach_set('co',[v for fr,q in vals for v in (float(fr),float(q))])
    for k in f.keyframe_points:k.interpolation='LINEAR'
    f.update()

def _spin(o,n,axis):
    theta=o.rotation_euler[axis]
    steps=max(16,16*abs(n))
    _keys(o,'rotation_euler',axis,[(1+SPAN*j/steps,theta+tau*n*j/steps) for j in range(steps+1)])

def _unroll(angle,prev):
    return prev+(angle-prev+pi)%tau-pi

def _table():
    # The exact differentiable path used by zone_interiors._geode(). The two
    # running rails are offsets of +/-0.81 m from this centre ribbon.
    def point(t):
        return (33*cos(t),20*sin(t)+3.25*sin(3*t)+2,.49+.84*(1+sin(t))**2)
    def tangent(t):
        dx=-33*sin(t);dy=20*cos(t)+9.75*cos(3*t)
        return atan2(dy,dx),-atan2(1.68*cos(t)*(1+sin(t)),hypot(dx,dy))
    n=6144
    arc=[0.]
    a=point(0.)
    for j in range(1,n+1):
        b=point(tau*j/n)
        arc.append(arc[-1]+hypot(*(v-u for u,v in zip(a,b))))
        a=b
    length=arc[-1]
    def phase(s):
        s=s%length;j=min(n-1,max(0,bisect_right(arc,s)-1))
        return tau*(j+(s-arc[j])/(arc[j+1]-arc[j]))/n
    def station(xyz):
        t=acos(max(-1.,min(1.,xyz.x/33)))
        if xyz.y<2:t=tau-t
        f=t*n/tau;k=min(n-1,int(f))
        s=arc[k]+(f-k)*(arc[k+1]-arc[k])
        if (Vector(point(phase(s)))-xyz).length>.002:
            raise ValueError('Mine carriage is not on its own authored rail.')
        return s
    return point,tangent,station,phase,length,arc[3*n//4]

def _mine(c,root):
    p,orient,nearest,angle,L,platform=_table()
    # Common speed along each consist, including its end cars. The nonlinear
    # clock slows at the actual boarding platform on the south side of the loop.
    def clock(q):return q+.40*sin(q)+.096*sin(q*2)
    def undo(u):
        q=u
        for k in range(6):
            q-=(clock(q)-u)/(1+.40*cos(q)+.192*cos(2*q))
        return q
    def travel(s,t):
        u=(s-platform)*tau/L
        return (undo(clock(u)+t*tau)-u)*L/tau
    for group in (1,2,3):
        train=sorted([o for o in c.objects if o.name.startswith('Mine train %d | carriage '%group)],key=lambda o:o.name)
        if len(train)!=3:raise RuntimeError('Expected three editable cars per consist')
        for car in train:_bind(car,root)
        poses=[nearest(o.location) for o in train]
        for car,s0 in zip(train,poses):
            p0=car.location.copy();yaw0=car.rotation_euler[2];pitch0=orient(angle(s0))[1]
            yaw=yaw0;frames=[]
            for j in range(SPAN+1):
                if j in (0,SPAN):
                    xyz=p0.copy();yaw=yaw0+(tau if j else 0);pitch=0.
                else:
                    dist=travel(poses[1],j/SPAN);t=angle(s0+dist)
                    xyz=p(t);q,pitch=orient(t);yaw=_unroll(q,yaw)
                    # Respect the hand-posed opening silhouette. Release its tiny
                    # pitch correction smoothly as each car starts to travel.
                    pitch-=pitch0*exp(-(min(dist,L-dist)/4.63)**2)
                frames.append((*xyz,pitch,yaw))
            for k in range(3):_keys(car,'location',k,[(i+1,v[k]) for i,v in enumerate(frames)])
            for k in (1,2):_keys(car,'rotation_euler',k,[(i+1,v[k+2]) for i,v in enumerate(frames)])
            car['movement']='one closed, arc-length timed lap'
    c['motion_rail_metres']=round(L,3)

def _swim(o):
    # The mesh origin is the initial leading-school position. A signed
    # multiplier changes direction without reflecting any authored fish.
    rx,ry,dz,turns=[float(v) for v in o['lucent_swim']]
    x0,y0,z0=o.location;heading=o.rotation_euler.z
    base=heading
    frames=[]
    for j in range(0,SPAN+1,4):
        a=tau*turns*j/SPAN
        heading=_unroll(atan2(ry*cos(a)*turns,-rx*sin(a)*turns),heading)
        q=sin(a);position=(x0+rx*(cos(a)-1),y0+ry*q,z0+dz*sin(a*2))
        if j==SPAN:position=(x0,y0,z0);heading=base+(tau*turns if rx*ry>0 else -tau*turns)
        frames.append((j+1,*position,heading,.072*sin(4*a),.06*sin(3*a)))
    for k in range(3):_keys(o,'location',k,[(p[0],p[1+k]) for p in frames])
    for k in range(3):_keys(o,'rotation_euler',k,[(p[0],p[6-k]) for p in frames])

def _sway(o):
    axis,amount,count,offset=o['lucent_sway'];axis=int(axis)
    initial=o.rotation_euler[axis]
    vals=[(1+t,initial+amount*(sin(tau*count*t/SPAN+offset)-sin(offset))) for t in range(0,SPAN+1,4)]
    _keys(o,'rotation_euler',axis,vals)

def _float(o):
    v=o.location.copy();dx,dy,dz,phase,n=o['lucent_bob']
    for k,amp in enumerate((dx,dy,dz)):
        if not amp:continue
        offset=phase+k*.88
        _keys(o,'location',k,[(j+1,v[k]+amp*(sin(n*tau*j/SPAN+offset)-sin(offset))) for j in range(0,SPAN+1,4)])

def apply():
    scene=bpy.context.scene;scene.render.fps=24;scene.render.fps_base=1.
    scene.frame_start=FIRST;scene.frame_end=LAST;scene.frame_set(FIRST)
    for c in list(bpy.data.collections):
        if c.get('zone') not in ('social-quarter','indoor-quarter'):continue
        if any(o.get(TAG) for o in c.objects):continue
        jobs=[]
        for o in list(c.objects):
            if o.name.startswith('Astrolabe | turning constellation disc'):
                jobs.append((o,'wheel'))
            for key in ('lucent_swim','lucent_turn','lucent_bob','lucent_sway'):
                if key in o:jobs.append((o,key));break
        mine=c.get('asset_id')=='lucent-geode'
        if not jobs and not mine:continue
        root=_root(c)
        if mine:_mine(c,root)
        for o,job in jobs:
            _bind(o,root)
            if job=='wheel':_spin(o,-1,1)
            elif job=='lucent_turn':
                axis,turns=o[job];_spin(o,int(turns),int(axis))
            elif job=='lucent_swim':_swim(o)
            elif job=='lucent_bob':_float(o)
            elif job=='lucent_sway':_sway(o)
        c['motion_note']='Twenty-second visual loop. %s local mesh tracks; no runtime handlers.'%(len(jobs)+(9 if mine else 0))
        c['motion_notes']={
            'lucent-geode':'三组三节矿车按轨道弧长巡行并在站台前减速；双绞盘同步转动。',
            'lucent-ocean':'十二组礁鱼、四组蝴蝶鱼和一只蝠鲼在隧道外巡游。',
            'lucent-opera':'机械折纸鹤轻浮，舞台星环缓转。',
            'lucent-orrery':'极轴与赤道双轨星仪绕行。',
            'lucent-museum':'浮空艇桨叶、四个反向转轮和潮钟指针。',
            'lucent-palm':'温室莲灯随波，锦鲤回游。',
            'social-mooncourt':'月隐会馆狼首外环十二星转动。'
        }.get(c['asset_id'],c['motion_note'])
    scene.frame_set(FIRST)

