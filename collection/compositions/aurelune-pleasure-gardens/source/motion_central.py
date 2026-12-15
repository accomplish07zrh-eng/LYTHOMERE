"""Aurelune Pleasure Gardens — optional central motion rig, 24 fps, 1..481.

Call apply() after zone_central.build().  The frame-1 mesh pose is retained.
Every animated asset owns its controllers. All exported root locations are
constant; translation keys live below a fixed local rest frame. No drivers,
constraints, handlers, external parents or animation-time Python are required.

These are stylised display loops, not a dynamics or operations simulation.
The wheel has 48 evenly spaced cars and four finishes. A visual cycle advances
12 cars (90 degrees) in 20 seconds; a specific car returns in 80 seconds.
"""
from __future__ import annotations
from math import cos, sin, hypot, atan2, pi
from collections import defaultdict
import re
import bpy
from mathutils import Matrix, Vector, Euler

T=2*pi
FIRST,LAST,FPS=1,481,24
PERIOD=LAST-FIRST
VERSION='central-1.0'
WHEEL='aurelune-celestial-wheel'
PLANETS='almanac-orbit'
SKIFFS='swan-skiff-landings'

def _rest(xyz,angles=(0,0,0)):
    return Matrix.Translation(Vector(xyz)) @ Euler(angles,'XYZ').to_matrix().to_4x4()

class _Rig:
    """Rigid transforms keyed in their actual local spaces, without parent inverses."""
    def __init__(self,c,code):
        self.c=c;self.code=code
        self.rest={}; self.controls=[];self.keyed=[];self.mesh_count=0
    def node(self,name,role,xyz,angles=(0,0,0),parent=None,size=.58):
        ob=bpy.data.objects.new(self.code+' • '+name,None)
        self.c.objects.link(ob)
        ob.empty_display_type='PLAIN_AXES';ob.empty_display_size=size
        ob['asset_id']=self.c['asset_id'];ob['central_motion']=VERSION
        ob['mechanism']=role
        ob.rotation_mode='XYZ'
        M=_rest(xyz,angles)
        if parent is not None:
            ob.parent=parent;ob.matrix_parent_inverse=Matrix.Identity(4)
            ob.matrix_basis=self.rest[parent].inverted_safe()@M
        else:
            ob.matrix_basis=M
        self.rest[ob]=M;self.controls.append(ob)
        return ob
    def bind(self,o,p,world=None):
        if o.parent is not None:
            raise RuntimeError('Refusing to replace existing rig: '+o.name)
        M=(o.matrix_world.copy() if world is None else world)
        o.parent=p
        o.matrix_parent_inverse=Matrix.Identity(4)
        o.matrix_basis=self.rest[p].inverted_safe()@M
        self.mesh_count+=1
    def curve(self,o,path,channel,samples,wrap=False):
        # samples are (relative frame, coordinate, derivative per frame).
        if o.animation_data is None or o.animation_data.action is None:
            ad=o.animation_data_create()
            ad.action=bpy.data.actions.new('Central | '+o.name)
            self.keyed.append(o)
        a=o.animation_data.action
        # Blender 4.3's direct channel API avoids per-key scene evaluation.
        fc=a.fcurves.new(data_path=path,index=channel,action_group='Display cycle')
        fc.keyframe_points.add(len(samples))
        for j,(t,v,d) in enumerate(samples):
            kp=fc.keyframe_points[j];kp.co=(t+FIRST,v)
            if d is None:
                kp.interpolation='LINEAR'
            else:
                left=(t-samples[j-1][0] if j else samples[1][0]-t)/3
                right=(samples[j+1][0]-t if j<len(samples)-1 else t-samples[j-1][0])/3
                kp.interpolation='BEZIER';kp.handle_left_type='FREE';kp.handle_right_type='FREE'
                kp.handle_left=(t+FIRST-left,v-d*left)
                kp.handle_right=(t+FIRST+right,v+d*right)
        fc.update()
        mod=fc.modifiers.new('CYCLES')
        mod.mode_before=mod.mode_after='REPEAT_OFFSET' if wrap else 'REPEAT'
        return fc
    def spin(self,o,axis,turns):
        # Quarter-interval keys remove long-arc ambiguity in quaternion exporters.
        start=float(o.rotation_euler[axis])
        self.curve(o,'rotation_euler',axis,
                   [(j*PERIOD/8,start+T*turns*j/8,None) for j in range(9)],True)
    def wave(self,o,path,axis,terms,step=12):
        """Periodic Hermite curve, with identical value and velocity at the seam.

        Each term is (amplitude, frequency in integer cycles, phase). Subtracting
        the initial value guarantees exact alignment at frame 1.
        """
        assert PERIOD%step==0
        base=float(getattr(o,path)[axis])
        def sample(k):
            f=0 if k==PERIOD else k
            v=base;rate=0.
            for amp,n,phi in terms:
                w=n*T/PERIOD
                v+=amp*(sin(f*w+phi)-sin(phi))
                rate+=amp*w*cos(f*w+phi)
            return k,v,rate
        self.curve(o,path,axis,[sample(k) for k in range(0,PERIOD+1,step)])
    def done(self,summary,notes):
        c=self.c;c['motion_version']=VERSION;c['animation']='visual-loop'
        c['motion_fps']=FPS;c['motion_first_frame']=FIRST;c['motion_last_frame']=LAST
        c['motion_seconds']=PERIOD/FPS;c['motion_notes']=notes
        c['motion_controllers']=len(self.controls);c['motion_actions']=len(self.keyed)
        c['motion_mesh_parts']=self.mesh_count;c['description']=summary
        return {k:c[k] for k in ('motion_controllers','motion_actions','motion_mesh_parts','motion_notes')}

def _wheel(c):
    g=_Rig(c,'MC1')
    objects=list(c.objects)
    rotor=[o for o in objects if o.name.startswith('W01 |')]
    cabins=defaultdict(list)
    for o in objects:
        m=re.match(r'W02 \| Cabin (\d+) \|',o.name)
        if m:cabins[int(m.group(1))].append(o)
    if set(cabins)!=set(range(1,49)) or not rotor:
        raise RuntimeError('Central wheel: expected W01 rotor and exactly 48 complete W02 cabins')
    origin=rotor[0].matrix_world.translation.copy()
    axle=g.node('01 • 90 deg per cycle','wheel_axle',origin,size=4.1)
    axle['turn_degrees_per_cycle']=90.;axle['physical_period_seconds']=80.
    axle['visual_period_seconds']=20.;axle['cycle_symmetry_slots']=12
    axle['symmetry']='48 cabins, four repeating colours, fourfold solar medallion'
    for ob in rotor:g.bind(ob,axle)
    g.spin(axle,1,.25)
    for i,parts in sorted(cabins.items()):
        pivot=parts[0].matrix_world.translation.copy()
        if abs((pivot-origin).length-65)>.001:raise RuntimeError('Wheel: cabin pin off the 65 m circle')
        if any((ob.matrix_world.translation-pivot).length>1e-4 for ob in parts):
            raise RuntimeError('Wheel: cabin mesh origins disagree at slot %02d'%i)
        o=g.node('02 • upright cabin %02d'%i,'wheel_counterpivot',pivot,parent=axle,size=1.43)
        o['cabin_slot']=i;o['counter_turn_degrees']=-90.
        for ob in parts:g.bind(ob,o)
        g.spin(o,1,-.25)
    c['wheel_slot_advance']=12;c['wheel_individual_period_s']=80.
    c['motion_visual_loop']='90 deg / 20 s; identical motif and 12 matching adjacent slots; cabin IDs return after four loops.'
    return g.done('约 136 米双轮缘，48 座悬舱独立反向补偿；登乘台与斜撑固定。可编辑展示动画。',
                  '48 upright cabins. 20s visual repeat by quarter-turn symmetry; one cabin completes a revolution in 80s. W03 stays still.')

def _components(me):
    """Index disconnected authored primitives; no welding or shape approximation."""
    root=list(range(len(me.vertices)))
    def find(a):
        while a!=root[a]:
            root[a]=root[root[a]];a=root[a]
        return a
    for edge in me.edges:
        a,b=edge.vertices;i,j=find(a),find(b)
        if i!=j:root[j]=i
    groups={}
    for v in me.vertices:
        k=find(v.index)
        groups.setdefault(k,([],[]))[0].append(v.index)
    for p in me.polygons:
        groups[find(p.vertices[0])][1].append(p.index)
    return groups.values()

def _orbit_tag(me,ids):
    vs=[me.vertices[i].co for i in ids]
    radii=[hypot(v.x,v.y) for v in vs];r0=min(radii);r1=max(radii)
    z1=max(v.z for v in vs)
    # Outer guardrails, posts and treads, plus every paving inlay, are static.
    if r0>19.0 or z1<1.035:return ('fixed',-1)
    if r1<8.0:
        # Orbital bronze sphere and its tilted hoops counter-rotate slowly.
        return ('sun',-1) if z1>13.9 else ('fixed',-1)
    a=atan2(sum(v.y for v in vs),sum(v.x for v in vs))
    sector=round(a/(T/8))%8
    if r0<6.1 and r1>13.0:return ('arm',sector)
    if 11.34<r0 and r1<18.722:return ('cup',sector)
    raise ValueError('Unrecognised Almanac primitive: %.3f..%.3f m, high %.3f m'%(r0,r1,z1))

def _partition(o,c):
    """Return objects by movement group. Original indices and smooth flags survive."""
    me=o.data; buckets=defaultdict(lambda:([],[]))
    for vi,fi in _components(me):
        group=_orbit_tag(me,vi)
        buckets[group][0].extend(vi);buckets[group][1].extend(fi)
    local=o.matrix_world.copy()
    if len(buckets)==1:
        return [(next(iter(buckets)),o,local)]
    results=[]
    for (kind,slot),(vi,fi) in sorted(buckets.items()):
        vi.sort();fi.sort()
        remap={old:j for j,old in enumerate(vi)}
        suffix=' %02d'%(slot+1) if slot>=0 else ''
        label='Almanac '+kind+suffix+' | '+me.materials[0].name.removeprefix('LYT_')
        data=bpy.data.meshes.new(label+'M')
        data.from_pydata([tuple(me.vertices[i].co) for i in vi],[],
                        [tuple(remap[k] for k in me.polygons[i].vertices) for i in fi])
        for mat in me.materials:data.materials.append(mat)
        for j,i in enumerate(fi):
            data.polygons[j].use_smooth=me.polygons[i].use_smooth
            data.polygons[j].material_index=me.polygons[i].material_index
        data.update()
        ob=bpy.data.objects.new(label,data);c.objects.link(ob);ob.matrix_world=local
        results.append(((kind,slot),ob,local))
    bpy.data.objects.remove(o,do_unlink=True)
    if not me.users:bpy.data.meshes.remove(me)
    return results

def _orbit(c):
    g=_Rig(c,'MC2')
    objects=[o for o in c.objects if o.name.startswith('Almanac flight and eight gondolas |')]
    if not objects:raise RuntimeError('Central orrery: missing original assembly')
    base=objects[0].matrix_world.translation.copy()
    parts=defaultdict(list)
    for ob in objects:
        for tag,piece,M in _partition(ob,c):
            parts[tag].append((piece,M))
    for i in range(8):
        if not parts['arm',i] or not parts['cup',i]:raise RuntimeError('Missing flight arm %d'%i)
    # All 8 arms turn about a common mast. A miniature epicycle at the top
    # runs at a separate phase. The base and floor mosaics are deliberately fixed.
    carrier=g.node('01 • azimuth','orbit_carrier',base,size=4.1)
    g.spin(carrier,2,1.)
    sun=g.node('02 • bronze sun','orbit_heliosphere',base+Vector((0,0,15.33)),size=1.76)
    for ob,M in parts['sun',-1]:g.bind(ob,sun,M)
    g.spin(sun,2,-1.)
    heights=(5.52,8.33,10.33,6.14,3.662,7.653,9.115,4.11)
    for i,z in enumerate(heights):
        a=i*T/8
        def at(r,h):return base+Vector((r*cos(a),r*sin(a),h))
        arm=g.node('03 • rocker %02d'%(i+1),'orbit_rocker',at(3.162,5.735),(0,0,a),carrier,1.24)
        cup=g.node('04 • passenger pod %02d'%(i+1),'orbit_levelpod',at(15.541,z-1.321),(0,0,a),arm,.88)
        cup['flight_slot']=i+1;arm['flight_slot']=i+1
        for ob,M in parts['arm',i]:g.bind(ob,arm,M)
        for ob,M in parts['cup',i]:g.bind(ob,cup,M)
        # Low pods rise away from the pavement. Limit the near-floor rocker
        # excursion; the rising/lowering order follows an eight-place travelling wave.
        if z<4.5:
            terms=[(.057,2,pi/2),(.018,2,(i%2)*pi),(.012,1,pi/2)]
        else:
            terms=[(.061,2,i*pi/4),(.014,1,i*pi/2)]
        g.wave(arm,'rotation_euler',1,terms)
        g.wave(cup,'rotation_euler',1,[(-amp,n,phase) for amp,n,phase in terms])
    c['flight_count']=8
    return g.done('八艘双人行星座舱可独立升降并保持直立；中央日轮逆向自转，外圈铺地与候乘区固定。',
                  '20s full revolution; eight independently phased lift arms with matching counter-pitch; bronze epicycle turns in reverse.')

def _boats(c):
    g=_Rig(c,'MC3')
    skiffs=defaultdict(list)
    for ob in list(c.objects):
        m=re.match(r'Egret skiff (\d+) \|',ob.name)
        if m:skiffs[int(m.group(1))].append(ob)
    if set(skiffs)!=set(range(1,9)):raise RuntimeError('Expected eight egret skiffs')
    # Signed radii. A zero indicates a berth, not a disabled rig. Locations come
    # from the actual authored hulls, so moving an entire collection remains safe.
    radii=(-4.47,4.65,0.,0.,4.3,3.52,-4.8,3.9)
    for i,parts in sorted(skiffs.items()):
        r=radii[i-1]
        first=parts[0];P=first.matrix_world.translation.copy()
        a=first.matrix_world.to_euler('XYZ').z
        center=P+Vector((-r*sin(a),r*cos(a),0))
        route=g.node('01 • '+('course ' if r else 'mooring ')+'%02d'%i,
                     'skiff_course' if r else 'skiff_mooring',center,(0,0,a),size=.85)
        hull=g.node('02 • hull %02d'%i,'skiff_buoyancy',P,(0,0,a),route,.73)
        route['skiff_id']=i;route['waterline_radius_m']=abs(r);hull['skiff_id']=i
        for ob in parts:g.bind(ob,hull)
        if r:
            g.spin(route,2,1. if r>0 else -1.)
            # Small wind-driven yaw and heel. Do not move the entire lake or pier.
            g.wave(hull,'rotation_euler',2,[(.029,2,.27*i),(.012,3,.65*i)])
        else:
            g.wave(hull,'location',0,[(.117,1,.41*i),(.035,2,.66*i)])
            g.wave(hull,'location',1,[(.093,2,.38*i)])
            g.wave(hull,'rotation_euler',2,[(.041,1,.17*i),(.014,2,.73*i)])
        g.wave(hull,'location',2,[(.0105,3,i*.83),(.0042,5,i*.41)],step=8)
        g.wave(hull,'rotation_euler',0,[(.0108,3,i*.83),(.0037,5,i*.37)],step=8)
        g.wave(hull,'rotation_euler',1,[(.0049,2,i*.72),(.0026,4,i*.46)],step=8)
    c['skiff_count']=8;c['cruising_skiffs']=6;c['moored_skiffs']=2
    return g.done('两处木栈埠，六艘绕湾巡游、两艘轻摇系泊；每艘白鹭船均有独立船体与水面微摆控制器。',
                  'Six closed patrols, two mooring drifts. Twenty-second periodic heave, heel and pitch, stationary landings.')

def apply():
    """Install this native loop exactly once on each present central asset.

    The parent project owns lighting, render, clip export and the global timeline.
    Returns a small audit summary; works on standalone or partial zone builds.
    """
    scene=bpy.context.scene
    scene.frame_set(FIRST);bpy.context.view_layer.update()
    results={}
    for slug,builder in ((WHEEL,_wheel),(PLANETS,_orbit),(SKIFFS,_boats)):
        c=bpy.data.collections.get('asset__'+slug)
        if c is None:continue
        if c.get('motion_version')==VERSION:
            results[slug]={k:c[k] for k in ('motion_controllers','motion_actions','motion_mesh_parts','motion_notes')}
            continue
        if c.get('motion_version') or any(o.get('central_motion') for o in c.objects):
            raise RuntimeError('Existing or incomplete motion rig on '+slug)
        results[slug]=builder(c)
    scene.frame_set(FIRST);bpy.context.view_layer.update()
    return results
