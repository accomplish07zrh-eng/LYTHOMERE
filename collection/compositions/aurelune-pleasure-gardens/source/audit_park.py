"""Aurelune / LYTHOMERE • independent, read-only scene & module audit.
blender -b out/aurelune.blend -t 2 --python-exit-code 1 -P audit_park.py -- --out out/audit.json
python3 audit_park.py --from-json out/audit.json --assets out/assets --out out/audit.json
python3 audit_park.py --bundle path/to/aurelune-pleasure-gardens [--reference out]
No exports, no scene edits and no external data requests. Units are metres.
"""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
import itertools
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile
import zlib
import zipfile
import numpy as np

GEO={'CURVE','FONT','MESH','SURFACE','META'}
DISTRICTS={
    'thrill-ridge':(100,55,450,350),'water-harbor':(100,-350,450,-55),
    'wonder-gardens':(-450,55,-100,350),'indoor-quarter':(-450,-350,-100,-55),
    'central-spine':(-100,-390,100,380), 'promenade-attractions':(-450,-55,450,55),
    'social-quarter':(-450,-55,450,55)
}
BASE_DISTRICTS=set(DISTRICTS)
# These are authoring envelopes, not estimates of the area actually covered.
ISLAND_INFRA={'east-island-infrastructure':(440,-370,840,370),'west-island-infrastructure':(-840,-370,-440,370)}
DISTRICTS.update({'island-north':(530,55,825,340),'island-south':(530,-340,825,-55),
                  'west-north':(-825,55,-530,340),'west-south':(-825,-340,-530,-55)})
BASE_DISTRICTS.update(set(DISTRICTS)|set(ISLAND_INFRA)|{'park-infrastructure'})
# Do not convert the authoring tag "ride" to a count of mechanical attractions.
# The following have a distinct activity but no guest vehicle, suspension seat or slide.
NON_BOARDING={'lucent-arcade','lucent-orrery','tide-shell-fountain'}
QUAY_TRADERS={'mist-paper','mist-oven','mist-tea','mist-rail'}
OPTIONAL_GUESTS={'aurelune-visitor-silhouettes','aurelune-meridian-guests',
                 'cloud-island-guests','mist-island-guests'}
LAND_PARCELS={'aurelune-ground':'Lythomere sculpted site',
              'cloud-island-ground':'East island grass terrace','mist-island-ground':'West island grass terrace'}
RIGHT_OF_WAY={'aurelune-canal','cloud-island-public-paths','cloud-island-south-bridge',
              'cloud-island-central-bridge','cloud-island-north-bridge',
              'aurelune-west-canal','mist-island-public-paths','mist-island-south-bridge',
              'mist-island-central-bridge','mist-island-north-bridge'}
# Additional case-by-case entrance centerlines measured against venue construction,
# not declarations of clear space. The bumper-car deck immediately meets its rail.
FIELD_ENTRIES={
 'west-welcome-house':(-50,-298,.497,'N',2.5),
 'rosewater-patisserie':(50,-298,.497,'N',2.5),
 'ridge-relay':(216.57,171.28,.685,'N',1.8),
 'ridge-mistral':(153.5,177.5,.475,'N',2.5),
 'ridge-aid':(387.17,178,.475,'N',2.5),
 'aurelune-postcard-workshop':(-380.,-27.8,.26,'S',2.5),
}
# These two courts have S-bends immediately in front of their doors. Sample
# the authored curves in addition to, not in place of, the straight baseline.
CURVED_APPROACH={
    'cloud-tidepost':lambda t:(716-4.74*math.sin(math.pi*.69*t)**2,85.65+9.13*t),
    'cloud-swallow':lambda t:(644+3.59*(1-math.cos(math.pi*t))-1.78*math.sin(2*math.pi*t),86.62+8.23*t),
}
BASIC_FIELDS=['asset_id','title','zone','kind','anchor_x','anchor_y','anchor_z']
REFERENCE_PLANE='Blender metres, +X east, +Y north, +Z up'
def digestfile(path):
    h=sha256()
    with open(path,'rb') as f:
        while b:=f.read(1048576): h.update(b)
    return h.hexdigest()

def manifest_check(path,tree,master_digest,blender,strict=True,expected_digest=None):
    """Bind the release inputs, not just the archive's own unverified declarations.
    A second pass checks the staged source copies against the manifest that was
    read with the master. No source file is imported or executed here.
    """
    path=Path(path);tree=Path(tree);errors=[]
    if not path.is_file() or path.is_symlink():
        return {'sha256':None,'matching_inputs':0,'errors':['Build manifest missing or not a regular file.']}
    digest=digestfile(path)
    if expected_digest and digest!=expected_digest:errors.append('Build manifest changed after master audit.')
    q=json.loads(path.read_text(encoding='utf-8'))
    if q.get('blender')!=blender:errors.append('Blender version differs from recorded build.')
    if strict and q.get('complete_scope') is not True:errors.append('Partial-scope build cannot be released as a full park.')
    published=q.get('master_sha256') or q.get('blend_sha256')
    if strict and not published:errors.append('Master SHA-256 missing from complete build manifest.')
    if published and published!=master_digest:errors.append('Master SHA-256 differs from build manifest.')
    key_names=('zones','detail_modules','motion_modules')
    for k in key_names:
        names=q.get(k,[])
        if not isinstance(names,list) or any(not isinstance(s,str) or not re.fullmatch(r'[a-zA-Z0-9_]+',s) for s in names):
            raise ValueError('Invalid module names in build manifest: '+k)
        if len(set(names))!=len(names):errors.append('Repeated build module in '+k)
    fingerprints=q.get('source_sha256',{})
    required={'park_common.py','build_park.py','surface_materials.py','textures.zip'}
    required.update('zone_'+k+'.py' for k in q.get('zones',[]))
    required.update(k+'.py' for k in q.get('detail_modules',[])+q.get('motion_modules',[]))
    if strict:
        required.add('park_infill.py')
        required.update('zone_'+k+'.py' for k in ('landscape','central','fantasy','thrills','water','interiors',
            'promenade','social','annex','island_north','island_south','west_annex','west_north','west_south'))
    if set(required)-set(fingerprints):
        errors.append('Build inputs not fingerprinted: '+', '.join(sorted(set(required)-set(fingerprints))))
    correct=0
    for name,want in sorted(fingerprints.items()):
        if not re.fullmatch(r'[a-zA-Z0-9_-]+[.](py|zip|json)',name) or not re.fullmatch(r'[a-f0-9]{64}',str(want)):
            errors.append('Invalid build hash record: '+str(name));continue
        f=tree/name
        if f.is_symlink() or not f.is_file() or f.resolve().parent!=tree.resolve():
            errors.append('Absent or non-local build input: '+name)
        elif digestfile(f)!=want:errors.append('Build input differs from recorded snapshot: '+name)
        else:correct+=1
    return {'sha256':digest,'complete_scope':bool(q.get('complete_scope')),'blender':q.get('blender'),
            'master_digest_present':bool(published),'recorded_inputs':len(fingerprints),
            'matching_inputs':correct,'errors':errors}

def r3(v):return [round(float(a),3) for a in v]
def groups(d):
    return [sorted(x) for x in d.values() if len(x)>1]

def pose_signature(named_boxes):
    """Compact screening for misplaced interior objects that simple extrema miss.
    Signed moments depend on mesh names, not on exporter ordering, vertex seam
    splits or triangulation. This is a statistical check, not a content proof.
    """
    items=sorted(named_boxes.items())
    if not items:return {}
    bounds=np.asarray([v for n,v in items],float)
    key=[sha256(n.encode('utf-8')).digest() for n,v in items]
    h=np.frombuffer(b''.join(key),np.uint8).reshape(len(items),32)[:,:6]
    mat=np.where(h%2,1.,-1.)
    checks=mat.T@bounds/math.sqrt(len(items))
    return {'named_nodes_sha256':sha256(b''.join(key)).hexdigest(),'signed_extrema_m':np.round(checks,5).tolist()}

def world_mesh(o,deps,with_tris=False):
    """Read actual evaluated geometry, including transformed curves and text."""
    ev=o.evaluated_get(deps);temp=(ev.type!='MESH')
    me=ev.to_mesh() if temp else ev.data
    try:
        co=np.empty(len(me.vertices)*3,np.float32)
        me.vertices.foreach_get('co',co)
        xf=np.asarray(ev.matrix_world,dtype=np.float64)
        xyz=co.reshape((-1,3))@xf[:3,:3].T+xf[:3,3]
        size=len(me.loop_triangles)
        tri=None
        if with_tris:
            tri=np.empty(size*3,np.int32)
            me.loop_triangles.foreach_get('vertices',tri)
            tri=tri.reshape((-1,3))
        mats=[ma.name for ma in me.materials if ma is not None]
        return xyz,size,tri,mats
    finally:
        if temp:ev.to_mesh_clear()


# The support function is independent of vertex/index reordering and seam splitting.
# Its axis-aligned and oblique extrema also detect rotations of centred objects.
_OBLIQUE=np.array([[.7,.43,.43],[-.25,.61,.73],[.58,-.49,.63]],dtype=float)
_OBLIQUE/=np.linalg.norm(_OBLIQUE,axis=1,keepdims=True)
def support(v):
    p=v@_OBLIQUE.T
    return np.concatenate((v.min(axis=0),v.max(axis=0),p.min(axis=0),p.max(axis=0)))

def closure_cloud(a,b):
    """Check repeated identical geometry that legitimately permutes at a loop seam."""
    from mathutils.kdtree import KDTree
    # Baseline is all corresponding mesh vertices of the same material family;
    # query a repeatable subset in both directions, not a random lottery.
    def directed(vs,queries):
        kd=KDTree(len(vs))
        for i,p in enumerate(vs.tolist()):kd.insert(p,i)
        kd.balance()
        if len(queries)>2400:queries=queries[np.linspace(0,len(queries)-1,2400,dtype=int)]
        d=[kd.find(p)[2] for p in queries.tolist()]
        return max(d,default=0),len(d),sum(v>.015 for v in d)
    da=directed(a,b);db=directed(b,a)
    return max(da[0],db[0]),da[1]+db[1],da[2]+db[2]

def maze_geometry(c,ray):
    """Independently trace sight corridors through the evaluated walls and furnishings."""
    nx,ny=map(int,re.findall('[0-9]+',c['maze_size']))
    pts=json.loads(c['solution_world_xy'])
    p0=np.asarray(pts[0],float);p1=np.asarray(pts[-1],float)
    extent=math.dist(p0,p1);cell=extent/ny
    if extent<.01:raise ValueError('Missing maze centreline')
    # Reconstruct in the measured entrance-to-exit bearing, independent of
    # the author's rotation label and of axis-aligned world bounding boxes.
    axis=(p1-p0)/extent;across=np.array([axis[1],-axis[0]])
    z=float(c['entry_z'])
    if not (2<=nx<=35 and 2<=ny<=35 and cell>1):raise ValueError('Unexpected maze dimensions')
    def clear(start,end):
        x,y=start;u,v=end
        length=math.hypot(u-x,v-y)
        if length<.01:return ['duplicate point']
        dx=(u-x)/length;dy=(v-y)/length
        for side in (0.,-.48,.48):
            for h in (.43,1.22,1.93):
                hit=ray((x-side*dy,y+side*dx,z+h),(u-side*dy,v+side*dx,z+h))
                if hit:return [*r3(start),*r3(end),side,h,*hit]
        return None
    blocked=[q for p,r in zip(pts,pts[1:]) if (q:=clear(p,r))]
    nodes={(i,j):(p0+(i+.5-nx/2)*cell*across+(j+.5)*cell*axis).tolist() for i in range(nx) for j in range(ny)}
    adjacent=defaultdict(set)
    for (i,j),p in nodes.items():
        for q in ((i+1,j),(i,j+1)):
            if q in nodes and clear(p,nodes[q]) is None:
                adjacent[(i,j)].add(q);adjacent[q].add((i,j))
    def bfs(origin):
        dist={origin:0};queue=[origin]
        for a in queue:
            for b in sorted(adjacent[a]):
                if b not in dist:dist[b]=dist[a]+1;queue.append(b)
        return dist
    explored=bfs((nx//2,0));path=explored.get((nx//2,ny-1))
    return {'grid_xy_cells':[nx,ny],'cell_m':round(cell,3),'axis_bearing_deg':round(math.degrees(math.atan2(-axis[0],axis[1])),4),
            'connected_cell_centres':len(explored),'exit_linked_in_reconstructed_graph':path is not None,
            'shortest_vertex_count':None if path is None else path+1,
            'inlaid_route_cells':len(pts)-2,'inlaid_route_length_m':round(sum(math.dist(a,b) for a,b in zip(pts,pts[1:])),3),
            'inlaid_segments':len(pts)-1,'obstructed_segments':len(blocked),'first_contacts':blocked[:5]}

def check_motion(scene,members,anim_targets,controls,by_asset,errors,scan=None):
    """Sample geometry downstream from keyed/controlled objects, then restore the loaded frame."""
    import bpy
    f0,f1=scene.frame_start,scene.frame_end
    current=scene.frame_current;sub=scene.frame_subframe
    fps=scene.render.fps/scene.render.fps_base
    # Extra off-beat times prevent false negatives with 1/8 or 1/4 rotation symmetry.
    frames=sorted({round(f0+(f1-f0)*t) for t in (0,.071,.125,.25,.333,.375,.5,.625,.75,.875,.949,1)})
    result={'method':'Snapshot world vertices of mesh descendants of animated controls. Witnesses are diverse moving mesh parts, not controls alone. Loop endpoint for identical moving parts also checks matched material vertex clouds in both directions; not physical dynamics or temporal continuity proof.',
        'range':[f0,f1],'fps':fps,'duration_s':round((f1-f0)/fps,6),'frames':frames,'targets':len(anim_targets),
        'with_motion':[],'no_visible_motion':[],'inspect_seam':[]}
    if not anim_targets:return result
    tracks={};root_keyed=defaultdict(list)
    for sid,keys in sorted(anim_targets.items()):
        entries=[]
        for obj in sorted(members[sid],key=lambda x:x.name):
            if obj.type not in GEO:continue
            ptr=obj
            while ptr is not None and ptr not in keys:ptr=ptr.parent
            if ptr is not None:
                entries.append(dict(ref=obj,key=ptr.name,peak=0.,terminal=0.,hull=[],first=None,last=None))
        tracks[sid]=entries
        for obj in keys & controls[sid]:
            ad=getattr(obj,'animation_data',None)
            if ad and ad.action and any(fc.data_path in ('location','delta_location') for fc in getattr(ad.action,'fcurves',[])):
                root_keyed[sid].append(obj.name)
    moving_references={e['ref'] for entries in tracks.values() for e in entries}
    planes=defaultdict(list);empty=defaultdict(list)
    try:
        for t in frames:
            scene.frame_set(t)
            deps=bpy.context.evaluated_depsgraph_get()
            for sid,entries in tracks.items():
                count=0;tri_count=0
                mn=np.full(3,np.inf);mx=np.full(3,-np.inf)
                for e in entries:
                    obj=e['ref'];pts,nt,_,ma=world_mesh(obj,deps)
                    if not len(pts) or not nt or not np.isfinite(pts).all():
                        empty[sid].append([t,obj.name]);continue
                    count+=1;tri_count+=nt
                    hull=support(pts);e['hull'].append(hull)
                    if scan is not None and t!=current:
                        scan(t,sid,obj,hull,pts,deps,moving_references)
                    np.minimum(hull[:3],mn,out=mn);np.maximum(hull[3:6],mx,out=mx)
                    if t==f0:
                        e['first']=pts;e['material']=tuple(sorted(ma))
                    if e['first'] is None or len(pts)!=len(e['first']):
                        e['topology_change']=True;continue
                    d=pts-e['first']
                    shift=math.sqrt(float(np.einsum('ij,ij->i',d,d).max()))
                    e['peak']=max(e['peak'],shift)
                    if t==f1:
                        e['terminal']=shift
                        if shift>.005:e['last']=pts
                planes[sid].append({'frame':t,'meshes':count,'triangles':tri_count,
                                    'min':r3(mn) if count else [],'max':r3(mx) if count else []})
    finally:
        scene.frame_set(current,subframe=sub)
    for sid,entries in tracks.items():
        movers=[e for e in entries if e['peak']>.005 and len(e['hull'])==len(frames)]
        movers.sort(key=lambda e:(-e['peak'],e['ref'].name))
        witnesses=[];keys=set()
        def evidence(e):
            return {'mesh':e['ref'].name,'control':e['key'],'peak_m':round(e['peak'],4),'supports_m':[r3(x) for x in e['hull']]}
        # Spread picks across distinct mechanisms, then add a few complex parts.
        chosen=set()
        for e in movers:
            if e['key'] in keys:continue
            keys.add(e['key']);chosen.add(e['ref'].name)
            witnesses.append(evidence(e))
            if len(witnesses)>=12:break
        for e in sorted(movers,key=lambda e:-len(e['first'])):
            if len(witnesses)>=12:break
            if e['ref'].name not in chosen:
                chosen.add(e['ref'].name);witnesses.append(evidence(e))
        endpoint=max((e['terminal'] for e in entries),default=0.)
        report={'animated_control_count':len(anim_targets[sid]),'geometry_under_controls':len(entries),
                'moving_geometry_objects':len(movers),'endpoint_named_vertex_max_m':round(endpoint,6),
                'loop_test':'corresponding vertices','sampled_mesh_bounds':planes[sid],'witnesses':witnesses}
        if not movers:result['no_visible_motion'].append(sid)
        else:result['with_motion'].append(sid)
        zone=by_asset[sid]['zone']
        if movers and zone in DISTRICTS:
            xmin,ymin,xmax,ymax=DISTRICTS[zone]
            offsets=np.array([[xmin-q['min'][0], ymin-q['min'][1], q['max'][0]-xmax, q['max'][1]-ymax]
                              for q in planes[sid] if q['min']])
            if offsets.max()>.25:report['outside_nominal_zone_m']=r3(np.maximum(0,offsets.max(0)))
        bad=[e['ref'].name for e in entries if e.get('topology_change')]
        if bad:report['topology_change']=bad[:12]
        if empty[sid]:
            errors.append('Invalid animation geometry: '+sid)
            report['invalid_samples']=empty[sid][:16]
        if root_keyed[sid]:report['animated_root_locations']=root_keyed[sid]
        if endpoint>.005:
            parts=defaultdict(list)
            for e in entries:
                if e['first'] is not None and e['last'] is not None:parts[e['material']].append(e)
            delta=0;probes=bad_count=0
            for key,group in sorted(parts.items()):
                a=np.concatenate([e['first'] for e in group]);b=np.concatenate([e['last'] for e in group])
                gap,n,nbad=closure_cloud(a,b)
                delta=max(delta,gap);probes+=n;bad_count+=nbad
            report.update(loop_test='same-material geometry, allowing permutation',cloud_samples=probes,
                          cloud_max_nearest_vertex_m=round(delta,6),cloud_over_15mm=bad_count)
            if bad_count:result['inspect_seam'].append(sid)
        by_asset[sid]['motion']=report
    return result

def run_blender(opt):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    scene=bpy.context.scene;deps=bpy.context.evaluated_depsgraph_get()
    src=bpy.data.filepath
    # Project the actual site geometry into both overview cameras. Background is not part of the site.
    camera_checks={};district_views={}
    preset_file=opt.source_tree/'render_presets.json'
    presets=json.loads(preset_file.read_text(encoding='utf-8')) if preset_file.exists() else []
    pano_modes={'01 Grand panorama':'grand','02 Site overview':'sky','01A Main park panorama':'main',
                '11 Cloud Island':'annex','12 Mist Island':'west'}
    for cam in scene.objects:
        if cam.type!='CAMERA' or cam.data.type!='ORTHO' or cam.name not in pano_modes:continue
        corn=np.asarray(cam.data.view_frame(scene=scene),float)
        inv=np.asarray(cam.matrix_world.inverted(),float)
        mode=pano_modes[cam.name]
        if mode in ('main','west','annex'):
            district_views[mode]=(inv,float(cam.data.ortho_scale),np.full(2,np.inf),np.full(2,-np.inf))
            continue
        camera_checks[cam.name]=(inv,corn[:,:2].min(0),np.ptp(corn[:,:2],axis=0),np.full(2,np.inf),np.full(2,-np.inf))
    members={};anim_targets={};controls={};memberships={};parcel_stats={};parcel_shapes={};mazes={};parcel_trees={};parcel_edges={}
    clip_links=[]

    answer={
        'schema':'lythomere.park-audit.3', 'source':Path(src).name if src else 'unsaved-test-scene',
        'source_sha256':digestfile(src) if src else None, 'blender':bpy.app.version_string,
        'frame':scene.frame_current, 'units':REFERENCE_PLANE, 'scale_length':scene.unit_settings.scale_length,
        'scope':'Read-only geometry at saved frame and animation samples. Not ride mechanics, operator certification, a navmesh or game-engine validation.',
    }
    errors=[];notes=[];by_asset={};by_title=defaultdict(list);shape=defaultdict(list)
    if src:
        mp=Path(src).parent/'build-manifest.json'
        if mp.exists() or (Path(src).parent.name=='out' and not opt.partial):
            identity=manifest_check(mp,opt.source_tree,answer['source_sha256'],answer['blender'],
                                    strict=not opt.partial)
            answer['build_manifest']=identity
            errors.extend(identity['errors'])
    parents=defaultdict(list);colls=[];all_geo=[];assigned={};materials=set();all_data=set()
    def visit(c):
        if c in colls:return
        colls.append(c)
        for child in c.children:
            parents[child].append(c)
            visit(child)
    visit(scene.collection)
    if abs(scene.unit_settings.scale_length-1)>.0001:errors.append('Scene unit length not 1 m.')
    missing=[]
    feature_counts=Counter(); cabin_ids=set()
    for c in colls:
        if c.name.startswith('asset__') and not c.get('asset_id'):errors.append('Missing asset_id: '+c.name)
        if not c.get('asset_id'):continue
        for key in BASIC_FIELDS:
            if key not in c or c[key] in ['',None]:errors.append(c.name+': missing '+key)
        slug=str(c.get('asset_id'));zone=str(c.get('zone'));kind=str(c.get('kind'))
        if not re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*',slug):errors.append('Non-slug asset id: '+slug)
        if c.name!='asset__'+slug:errors.append('Collection / id mismatch: '+c.name)
        if [p.name for p in parents[c]]!=['ZONE__'+zone]:errors.append('Unexpected parents: '+slug)
        if slug in by_asset:errors.append('Repeated asset id: '+slug)
        anchor=np.asarray([float(c.get('anchor_'+k,0)) for k in 'xyz'])
        if not np.isfinite(anchor).all():errors.append('Non-finite anchor: '+slug)
        by_title[str(c.get('title'))].append(slug)
        entry={k:c[k] for k in ('entry_x','entry_y','entry_z','entry_width','entry_dir') if k in c}
        a=by_asset[slug]={
            'id':slug,'title':str(c.get('title')),'zone':zone,'kind':kind,'anchor':r3(anchor),
            'objects':0,'vertices':0,'triangles':0,'roof_objects':0,'geometric_types':{},
        }
        if kind=='prop':a['anchor']=[round(v,6) for v in anchor.tolist()]
        if entry:
            a['doorway']=entry;a['doorway_basis']='venue metadata'
        elif slug in FIELD_ENTRIES:
            ex,ey,ez,dr,depth=FIELD_ENTRIES[slug]
            a['doorway']=dict(entry_x=ex,entry_y=ey,entry_z=ez,entry_dir=dr,probe_half_depth=depth)
            a['doorway_basis']='sample centreline from authored geometry'
        if c.get('solution_world_xy') and c.get('maze_size') and 'entry_z' in c:mazes[slug]=c
        for k in ('route_length_m','channel_length_m','max_rail_elevation_m','rail_gauge_m'):
            if k in c:a.setdefault('authored_measurements',{})[k]=float(c[k])
        for k in ('camera_xyz','look_at'):
            if k in c:a[k]=r3(c[k])
        objects=set(c.all_objects);members[slug]=objects
        for obj in objects:
            if obj in memberships:errors.append('Shared collection member: '+obj.name+' ('+memberships[obj]+', '+slug+')')
            memberships[obj]=slug
        a['member_objects']=len(objects);a['empty_pivots']=sum(o.type=='EMPTY' for o in objects)
        a['local_lights']=sum(o.type=='LIGHT' and o.data.energy>0 and not o.hide_render for o in objects)
        for k in ('discussion_seats','mahjong_tables','xiangqi_tables','go_tables','three_player_tables','boardgame_tables'):
            if k in c:a.setdefault('authored_room_counts',{})[k]=int(c[k])
        for k in ('host_asset_id','prop_type','prop_category','mount','lens_mm','placement','bearing_deg'):
            if k in c:a[k]=c[k] if isinstance(c[k],(int,float,str)) else str(c[k])
        keys=[]
        for obj in objects:
            owners=[obj,obj.data,getattr(obj.data,'shape_keys',None)]
            for owner in owners:
                ad=getattr(owner,'animation_data',None)
                if not ad:continue
                if ad.action or len(ad.drivers) or any(not t.mute and len(t.strips) for t in ad.nla_tracks):keys.append(obj)
                for dr in ad.drivers:
                    for var in dr.driver.variables:
                        for target in var.targets:
                            if isinstance(target.id,bpy.types.Object) and target.id not in objects:
                                clip_links.append([slug,obj.name,'driver',target.id.name])
            for constraint in [*obj.constraints,*obj.modifiers]:
                for attr in ('object','target','offset_object','mirror_object','origin'):
                    ref=getattr(constraint,attr,None)
                    if isinstance(ref,bpy.types.Object) and ref not in objects:
                        clip_links.append([slug,obj.name,constraint.type,ref.name])
        if keys:anim_targets[slug]=set(keys)
        controls[slug]=set(obj for obj in objects if obj.parent is None)

        lo=np.full(3,np.inf);hi=-lo;sig=[];types=Counter();mset=set()
        concealed=0;node_boxes={}
        for o in sorted(objects,key=lambda x:x.name):
            if o.parent and o.parent not in objects:errors.append(slug+' has external parent for '+o.name)
            if o.instance_collection is not None:notes.append(slug+': collection instance not evaluated: '+o.name)
            if o.type not in GEO:continue
            if o in assigned:errors.append(slug+' shares scene object with '+assigned[o]+': '+o.name)
            assigned[o]=slug
            if o.hide_render or c.hide_render:concealed+=1
            pts,nt,_,ma=world_mesh(o,deps)
            if nt==0 or not len(pts):missing.append((slug,o.name));continue
            if not np.isfinite(pts).all():errors.append(slug+': non-finite geometry '+o.name);continue
            cabin=re.match(r'^W02 [|] Cabin (\d+)',o.name)
            if cabin:
                cabin_ids.add(int(cabin.group(1)));feature_counts['wheel_cabin_mesh_parts']+=1
            if o.name.startswith('Enamel coach body'):feature_counts['train_carriage_bodies']+=1
            if o.name.startswith('Viaduct limestone pier'):feature_counts['viaduct_piers']+=1
            if o.name.startswith('Track crosstie'):feature_counts['rail_sleepers']+=1
            if not ma:notes.append(slug+': no material '+o.name)
            mset.update(ma);materials.update(ma);all_data.add(o.data)
            low=pts.min(axis=0);high=pts.max(axis=0)
            node_boxes[o.name]=np.r_[low,high]
            all_geo.append((slug,o,low.tolist(),high.tolist()))
            if not (o.hide_render or c.hide_render or kind=='environment'):
                for inv,mn,wh,pl,ph in camera_checks.values():
                    xy=(pts@inv[:2,:3].T+inv[:2,3]-mn)/wh
                    np.minimum(pl,xy.min(axis=0),out=pl);np.maximum(ph,xy.max(axis=0),out=ph)
                section='annex' if anchor[0]>495. else ('west' if anchor[0]<-495. else 'main')
                if section in district_views and slug not in RIGHT_OF_WAY:
                    inv,scale,pl,ph=district_views[section]
                    xy=pts@inv[:2,:3].T+inv[:2,3]
                    np.minimum(pl,xy.min(axis=0),out=pl);np.maximum(ph,xy.max(axis=0),out=ph)

            lo=np.minimum(lo,low);hi=np.maximum(hi,high)
            a['objects']+=1;a['vertices']+=len(pts);a['triangles']+=nt
            a['roof_objects']+=int(o.name.startswith('ROOF_') or bool(o.get('cutaway_part')))
            types[o.type]+=1
            # Use sub-millimetre detail for tabletop props and centimetres for large structures.
            sig.append(sha256(np.rint((pts-anchor)*(10000 if kind=='prop' else 100)).astype('<i4').tobytes()+struct.pack('<I',nt)).digest())
            if slug in LAND_PARCELS and o.name.startswith(LAND_PARCELS[slug]):
                # Use actual evaluated horizontal top triangles, not an angular
                # sort or convex hull, so real curved bays and notches are retained.
                _,_,tri,_=world_mesh(o,deps,True)
                planar=np.isclose(pts[:,2],high[2],atol=.0001)
                tri=tri[planar[tri].all(axis=1)]
                if len(tri):
                    va,vb,vc=pts[tri[:,0],:2],pts[tri[:,1],:2],pts[tri[:,2],:2]
                    d,e=vb-va,vc-va
                    signed=(d[:,0]*e[:,1]-d[:,1]*e[:,0])*.5
                    area=float(np.abs(signed).sum())
                    borders=Counter(tuple(sorted((int(u),int(v)))) for t in tri for u,v in zip(t,np.roll(t,1)))
                    p=pts[sorted({i for edge,n in borders.items() if n==1 for i in edge}),:2]
                    if len(p)<3 or area<1:raise ValueError('Top face has no valid outline: '+slug)
                    outline=pts[np.asarray([e for e,n in borders.items() if n==1]),:2]
                    left,right=outline[:,0,:],outline[:,1,:]
                    parcel_edges[slug]=(left,right,np.minimum(left,right),np.maximum(left,right))
                    parcel_trees[slug]=BVHTree.FromPolygons(np.c_[pts[:,:2],np.zeros(len(pts))].tolist(),tri.tolist(),all_triangles=True)
                    parcel_shapes[slug]=p
                    parcel_stats[slug]={'source_object':o.name,'boundary_vertices':len(p),'top_triangles':len(tri),
                        'min_xy_m':r3(p.min(0)),'max_xy_m':r3(p.max(0)),'size_xy_m':r3(np.ptp(p,axis=0)),
                        'projected_base_m2':round(area,2),'hectares':round(area/10000,4)}
            if slug=='aurelune-elevated-railway' and o.name.startswith('Rail bed deck'):
                center=(pts[::2]+pts[1::2])*.5
                length=float(np.linalg.norm(np.diff(center,axis=0),axis=1).sum())
                answer['railway']={'source_object':o.name,'centreline_length_m':round(length,3),
                      'end_point_gap_m':round(float(np.linalg.norm(center[0]-center[-1])),4),
                      'centreline_span_xy_m':r3(np.ptp(center,axis=0)[:2])}
        if not a['objects']:
            errors.append('No evaluated triangles: '+slug);continue
        a['pose_signature']=pose_signature(node_boxes)
        if concealed:a['hidden_from_render_objects']=concealed
        shape[sha256(b''.join(sorted(sig))).hexdigest()].append(slug)
        a.update(min=r3(lo),max=r3(hi),size=r3(hi-lo),geometric_types=dict(types),materials=len(mset))
        if kind!='environment' and ((anchor[:2]<lo[:2]-.5).any() or (anchor[:2]>hi[:2]+.5).any()):notes.append('Anchor outside XY body: '+slug)
        region=DISTRICTS.get(zone,ISLAND_INFRA.get(zone))
        if region and kind!='terrain':
            xmin,ymin,xmax,ymax=region
            v=[xmin-lo[0],ymin-lo[1],hi[0]-xmax,hi[1]-ymax]
            if max(v)>.25:a['outside_nominal_zone_m']=r3(np.maximum(0,v))
    if parcel_shapes:
        shapes=list(parcel_shapes.values());allxy=np.concatenate(shapes)
        area=sum(q['projected_base_m2'] for q in parcel_stats.values())
        if any((a.max(0)>b.min(0)).all() and (b.max(0)>a.min(0)).all() for a,b in itertools.combinations(shapes,2)):
            errors.append('Overlapping parcel boxes; summed area needs review.')
        answer['site']={'parcels':parcel_stats,'size_xy_m':r3(np.ptp(allxy,axis=0)),
          'projected_base_m2':round(area,2),'hectares':round(area/10000,4),
          'note':'Sum of separate flat top slab footprints using evaluated world-space triangles. Includes planting, rail, buffers and paths. Not the enclosing rectangle, net ride area or cadastral land. Excludes canals, connecting bridges over water, presentation hills and display stage.'}
        # Detect actual concave-outline overhang instead of testing a rectangular hull.
        for s,obj,lo,hi in all_geo:
            if by_asset[s]['kind'] in ('terrain','environment') or s in RIGHT_OF_WAY:continue
            # A single optional grove collection may scatter multiple independent
            # tree meshes across both sites. Select the parcel per object.
            centre=(lo[0]+hi[0])*.5
            region='cloud-island-ground' if centre>=495 else ('mist-island-ground' if centre<=-495 else 'aurelune-ground')
            if region not in parcel_trees:continue
            P,Q,ALo,AHi=parcel_edges[region];tree=parcel_trees[region]
            mid=(centre,(lo[1]+hi[1])*.5,1.)
            # No boundary segment near this box, and its centre is within the
            # slab. This is equivalent to testing all points of a connected box.
            if not np.any((ALo[:,0]<=hi[0])&(AHi[:,0]>=lo[0])&(ALo[:,1]<=hi[1])&(AHi[:,1]>=lo[1])):
                if tree.ray_cast(mid,(0.,0.,-1.),2.)[0] is not None:continue
            pts,*_=world_mesh(obj,deps)
            # Validate suspected misses in double precision. Nearest point
            # calculations on kilometre-scale, thin triangulations can lose precision.
            d=Q-P;den=(d*d).sum(1).clip(1e-12)
            excess=0.
            for x,y in pts[:,:2].tolist():
                if tree.ray_cast((x,y,1.),(0.,0.,-1.),2.)[0] is not None:continue
                straddle=(P[:,1]>y)!=(Q[:,1]>y)
                xx=P[straddle,0]+(y-P[straddle,1])*d[straddle,0]/d[straddle,1]
                if int((xx>x).sum())%2:continue
                from_p=np.array([x,y])-P
                t=np.clip((from_p*d).sum(1)/den,0.,1.)
                excess=max(excess,float(np.linalg.norm(from_p-t[:,None]*d,axis=1).min()))
            if excess>.1:
                r=by_asset[s].setdefault('parcel_overhang',{'objects':0,'max_side_excess_m':0.0,'example':''})
                r['objects']+=1
                if excess>r['max_side_excess_m']:r.update(max_side_excess_m=round(excess,3),example=obj.name)
        for s,a in by_asset.items():
            if 'parcel_overhang' in a:notes.append('Overhang beyond rounded parcel >0.1 m: '+s)
    stage={o.name for o in scene.objects if o.type in GEO and o not in assigned and any(c.name.startswith('PRESENTATION__') for c in o.users_collection)}
    answer['stage_geometry_excluded']=sorted(stage)
    answer['external_control_links']=clip_links
    for item in clip_links:errors.append('Rig outside collection: '+str(item))
    answer['overview_projection']={'method':'Actual transformed visible points within saved camera aspect, excluding backdrop and stage.',
        'output_xy':[scene.render.resolution_x,scene.render.resolution_y],
        'views':{name:{'min_uv':r3(lo),'max_uv':r3(hi),'inside':bool((lo>=0).all() and (hi<=1).all())}
                 for name,(_,__,___,lo,hi) in camera_checks.items() if np.isfinite(lo).all()}}
    frame_boxes={k:(s,l,h) for k,(_,s,l,h) in district_views.items()}
    for name,(_,m,wh,lo,hi) in camera_checks.items():
        frame_boxes[pano_modes[name]]=(wh[0],lo*wh+m,hi*wh+m)
    preview={}
    for p in presets:
        mode=p['view'];extra=p.get('extra',[])
        if mode not in frame_boxes or '--camera' in extra:continue
        scale,lo,hi=frame_boxes[mode]
        if not np.isfinite(lo).all():continue
        if '--ortho-scale' in extra:scale=float(extra[extra.index('--ortho-scale')+1])
        w,h=p['width'],p['height']
        span=np.array([w,h])*(scale/max(w,h))
        low,high=.5+lo/span,.5+hi/span
        preview[p['name']]={'output_xy':[w,h],'min_uv':r3(low),'max_uv':r3(high),
              'inside':bool((low>=0).all() and (high<=1).all())}
    answer['preset_framing']={'method':'Reproject actual visible geometry using the named orthographic preset aspect ratios and an unshifted horizontal camera. Main and side-island portraits check only that parcel, excluding over-water connections, not any other district that may appear at frame edge.',
        'views':preview}

    extra=sorted([o.name for o in scene.objects if o.type in GEO and o not in assigned and o.name not in stage])
    feature_counts['wheel_distinct_cabin_numbers']=len(cabin_ids)
    answer['feature_counts_by_object_name']=dict(feature_counts)
    answer['pbr_base_colors_linear']={}
    source_sets={};source_images={}
    for name in sorted(materials):
        m=bpy.data.materials.get(name)
        if m is None:continue
        bs=m.node_tree.nodes.get('Principled BSDF') if m.use_nodes else None
        rgba=list(bs.inputs['Base Color'].default_value if bs else m.diffuse_color)
        if bs:rgba[3]=float(bs.inputs['Alpha'].default_value)
        answer['pbr_base_colors_linear'][name]=[round(v,6) for v in rgba]
        if m.get('lythomere_surface_set'):
            key=m['lythomere_surface_set']
            slots={}
            if bs:
                for channel in ('Base Color','Roughness','Normal'):
                    branch=[ln.from_node for ln in bs.inputs[channel].links]
                    while branch:
                        node=branch.pop()
                        if node.type=='NORMAL_MAP':
                            branch.extend(ln.from_node for ln in node.inputs['Color'].links)
                        elif node.type=='TEX_IMAGE' and node.image is not None:
                            im=node.image;slots[channel]=im.name
                            linked=any(n.from_node.type=='UVMAP' and n.from_node.uv_map=='LYT_Surface' for n in node.inputs['Vector'].links)
                            source_images[im.name]={'size':list(im.size),'packed':bool(im.packed_file),
                                'colorspace':im.colorspace_settings.name,'lythomere_uv':linked}
                            if not all(im.size) or not im.packed_file:errors.append('Unpacked or empty source texture: '+im.name)
                            if not linked:notes.append('Review source mapping: '+im.name)
            if len(slots)<3:notes.append('Incomplete source PBR map branches: '+name)
            source_sets[name]={'key':key,'linked_channels':slots}
    source_mapped=Counter();no_uv=[];bad_uv=[]
    for me in sorted(all_data,key=lambda x:x.name):
        if not any(m and m.name in source_sets for m in me.materials):continue
        if not isinstance(me,bpy.types.Mesh):
            source_mapped['parametric_objects_using_texture_materials']+=1
            continue
        source_mapped['mesh_datablocks_using_texture_materials']+=1
        uv=me.uv_layers.get('LYT_Surface')
        if not uv or not len(uv.data):
            no_uv.append(me.name);continue
        vals=np.empty(len(uv.data)*2,np.float32)
        uv.data.foreach_get('uv',vals)
        if not np.isfinite(vals).all() or float(np.ptp(vals.reshape((-1,2)),axis=0).max())<1e-6:
            bad_uv.append(me.name);continue
        source_mapped['nonconstant_finite_uv_mesh_datablocks']+=1
    answer['source_textures']={'method':'Unique material and original geometry data, not instance counts. Three Principled inputs traced to packed images. Mesh UV layer checked for finite, nonconstant coordinates; converted curves are checked after export.',
      'material_sets':source_sets,'maps':source_images,'packed_maps':sum(v['packed'] for v in source_images.values()),
      'source_mapping':dict(source_mapped),'mesh_missing_uv':no_uv[:12],'mesh_bad_uv':bad_uv[:12]}
    if no_uv or bad_uv:notes.append(f'Review named UV layer: {len(no_uv)} missing, {len(bad_uv)} nonfinite/constant')
    if extra:notes.append('Unassigned geometric objects: '+str(len(extra)))
    if missing:notes.append('Zero-triangle objects: '+str(len(missing)))
    if not by_asset:errors.append('No assets found.')
    zone_names={a['zone'] for a in by_asset.values()}
    if not opt.partial:
        for zone in BASE_DISTRICTS-zone_names:errors.append('Expected district absent: '+zone)
        for pid in LAND_PARCELS:
            if pid not in parcel_stats:errors.append('Missing or unmeasurable site: '+pid)
        for sid in RIGHT_OF_WAY:
            if sid.endswith('-bridge') and sid not in by_asset:errors.append('Missing bridge: '+sid)
    answer['unassigned_geometry']=extra[:30];answer['empty_geometry']=sorted(missing)[:30]
    answer['duplicate_titles']=groups(by_title);answer['matching_geometry_candidates']=groups(shape)
    answer['duplicate_test']='Equal ordered vertex sequences relative to each anchor, rounded to centimetres (0.1 mm on prop-kind collections), ignoring object names, materials and object ordering. Not a semantic classifier.'
    answer['totals']={'asset_collections':len(by_asset),'bound_geometric_objects':sum(a['objects'] for a in by_asset.values()),
            'source_geometry_datablocks':len(all_data),'materials':len(materials),
            'evaluated_object_vertices':sum(a['vertices'] for a in by_asset.values()),
            'evaluated_triangles':sum(a['triangles'] for a in by_asset.values()),
            'by_zone':dict(sorted(Counter(a['zone'] for a in by_asset.values()).items())),
            'by_kind':dict(sorted(Counter(a['kind'] for a in by_asset.values()).items()))}
    classes=answer['totals']['by_kind']
    answer['totals']['by_role']={
        'ride':classes.get('ride',0),'experience':classes.get('experience',0),
        'buildings_and_service':sum(classes.get(k,0) for k in ('building','service')),
        'landscape_infrastructure_and_backdrop':sum(classes.get(k,0) for k in ('terrain','environment','transport','scenery')),
        'detachable_props':classes.get('prop',0)}
    if sum(answer['totals']['by_role'].values())!=len(by_asset):notes.append('Additional module classes need review.')
    rides={s for s,m in by_asset.items() if m['kind']=='ride'}
    boarding=rides-NON_BOARDING
    large=sorted(s for s in boarding if 'size' in by_asset[s] and
                 (max(by_asset[s]['size'][:2])>=100.0 or by_asset[s]['size'][2]>=40.0))
    answer['attraction_scale']={
      'method':'Subset of ride-tagged collections providing a passenger seat, moving platform, vessel, track or slide. Excludes arcade, theatre and splash-court tags; no additional counts for a queue, car, lane, track segment or canopy. Large envelope: saved-pose horizontal span >=100 m or vertical span >=40 m including station, scenery or approach. A comparison within this model, not a legal or engineering classification.',
      'ride_tags_without_boarding':sorted(rides & NON_BOARDING),
      'passenger_or_slide_modules':sorted(boarding),
      'large_envelope_subset':large,'remaining_passenger_or_slide_modules':sorted(boarding-set(large))}
    answer['tallest_guest_module']=max(((a['max'][2],s) for s,a in by_asset.items() if 'max' in a and a['kind'] not in ('terrain','environment','transport')),default=None)
    print('AUDIT geometries:',answer['totals'],flush=True)
    grid=defaultdict(list)
    def cells(lo,hi):
        for ix in range(math.floor(lo[0]/16),math.floor(hi[0]/16)+1):
            for iy in range(math.floor(lo[1]/16),math.floor(hi[1]/16)+1):yield ix,iy
    def shortlist(lo,hi):
        indices=set()
        for ij in cells(lo,hi):indices.update(grid.get(ij,()))
        for i in sorted(indices):
            _,_,a,b=all_geo[i]
            if all(b[k]>=lo[k] and a[k]<=hi[k] for k in range(3)):yield i
    @lru_cache(maxsize=128)
    def bvh(i):
        pts,_,tri,_=world_mesh(all_geo[i][1],deps,True)
        return BVHTree.FromPolygons(pts.tolist(),tri.tolist(),all_triangles=True)
    pairs=defaultdict(Counter);examples=defaultdict(list)
    for i,(sid,o,lo,hi) in enumerate(all_geo):
        if by_asset[sid]['kind'] in ('terrain','environment'):continue
        if not opt.skip_overlap and hi[2]>.62 and hi[2]-lo[2]>.05:
            for j in shortlist(lo,hi):
                oid,other,ol,oh=all_geo[j]
                if sid==oid or oh[2]<.62:continue
                delta=[min(hi[k],oh[k])-max(lo[k],ol[k]) for k in range(3)]
                if min(delta)<.05:continue
                key=tuple(sorted((sid,oid)));pairs[key]['box_candidates']+=1
                # Cap proof attempts for repeated support / landscaping intersections.
                if pairs[key]['tested_pairs']>=48 or len(examples[key])>=4:continue
                pairs[key]['tested_pairs']+=1
                if bvh(i).overlap(bvh(j)):
                    pairs[key]['triangle_hits']+=1
                    examples[key].append([o.name,other.name])
        for cell in cells(lo,hi):grid[cell].append(i)
    answer['cross_module_screen']={
        'method':'Cross-collection object bounds overlapping >5 cm on all axes, objects reaching above 0.62 m; terrain & backdrop excluded. Up to 48 BVH triangle checks or 4 witnesses per module pair, including intentional joints. No assertion of collision-free operation.',
        'skipped':opt.skip_overlap,
        'pairs':[{'modules':list(k),**dict(v),'witnesses':examples[k]} for k,v in sorted(pairs.items())]
    }
    def ray(start,end,only=None,roof_mode=None,ignore_ids=None):
        origin=Vector(start);dv=Vector(end)-origin
        dist=dv.length;direction=dv.normalized()
        lo=[min(a,b)-.0001 for a,b in zip(start,end)]
        hi=[max(a,b)+.0001 for a,b in zip(start,end)]
        found=[]
        for j in shortlist(lo,hi):
            sid0,object0=all_geo[j][:2]
            if ignore_ids and sid0 in ignore_ids:continue
            if only is not None and sid0!=only:continue
            if roof_mode is not None:
                is_roof=object0.name.upper().startswith('ROOF_') or bool(object0.get('cutaway_part'))
                if is_roof!=roof_mode:continue
            p,normal,face,t=bvh(j).ray_cast(origin,direction,dist)
            if p is not None:found.append((round(t,4),all_geo[j][0],all_geo[j][1].name))
        return min(found) if found else None
    guest_by_zone=Counter();guest_masks=[];guest_ground=[]
    for sid,obj,lo,hi in all_geo:
        if sid not in OPTIONAL_GUESTS or 'tailored coat' not in obj.name:continue
        guest_by_zone[sid]+=1
        x,y=(lo[0]+hi[0])*.5,(lo[1]+hi[1])*.5
        under=ray((x,y,.42),(x,y,.01),ignore_ids=OPTIONAL_GUESTS)
        mask=ray((x,y,.47),(x,y,hi[2]+.2),ignore_ids=OPTIONAL_GUESTS)
        if not under:guest_ground.append([sid,obj.name,*r3((x,y))])
        if mask:guest_masks.append([sid,obj.name,*r3((x,y)),*mask])
    answer['optional_visitors']={'method':'Count one coat mesh per figure in explicitly removable pedestrian groups. Spot-test the torso centreline against non-visitor geometry. Figures in other assets are excluded. Not a unique-character, staff or capacity figure.',
        'figures':sum(guest_by_zone.values()),'by_group':dict(guest_by_zone),
        'no_paving_under_torso':guest_ground,'torso_centreline_contacts':guest_masks}
    props={s:m for s,m in by_asset.items() if m['kind']=='prop'}
    indices=defaultdict(list)
    for i,(sid,ob,lo,hi) in enumerate(all_geo):indices[sid].append(i)
    overlaps=[];attachment_review=[];size_bands=Counter();other_supports=[]
    macro_line_checks={};macro_review=[];cropped=[]
    for sid,prop in sorted(props.items()):
        length=max(prop['size'])
        band='up_to_25cm' if length<=.25 else ('25_to_50cm' if length<=.50 else ('50_to_100cm' if length<=1.0 else ('1_to_2m' if length<=2. else 'over_2m')))
        size_bands[band]+=1
        anchor=np.asarray(prop['anchor']);mn=np.asarray(prop['min']);mx=np.asarray(prop['max'])
        host=prop.get('host_asset_id');mount=str(prop.get('mount','')).lower()
        if not host or host==sid or host in props or host not in by_asset:
            if not opt.partial:errors.append('Prop has no valid independent host: '+sid+' -> '+str(host))
            continue
        # Geometry and anchor measures are independent of the authored support label.
        part=np.concatenate([world_mesh(all_geo[i][1],deps)[0] for i in indices[sid]])
        bottom=float(part[:,2].min())
        report={'host':host,'height_above_anchor_m':round(float(part[:,2].max()-anchor[2]),6),
                'base_minus_anchor_m':round(bottom-float(anchor[2]),6),'max_size_band':band}
        # Representative low vertices, centroid and anchor; hanging and wall-mounted
        # objects are additionally probed along all three axes near the anchor.
        touching=part[part[:,2]<bottom+.0025,:2]
        if len(touching)>16:touching=touching[np.linspace(0,len(touching)-1,16,dtype=int)]
        probe=np.unique(np.round(np.vstack((touching,anchor[:2],(mn[:2]+mx[:2])/2)),5),axis=0)
        distances=[]
        for u,v in probe:
            for sign in (1,-1):
                q=ray((u,v,bottom+sign*.03),(u,v,bottom-sign*.1),host)
                if q:distances.append((abs(q[0]-.03),float(sign*(q[0]-.03)),q[2]))
        if distances:
            gap=min(distances)
            report['min_abs_host_surface_gap_m']=round(gap[0],5)
            report['signed_min_gap_m']=round(gap[1],5)
            report['nearest_host_surface']=gap[2]
        report['base_samples']=len(probe)
        report['base_near_host']=bool(distances and gap[0]<=.021)
        if not report['base_near_host']:
            anchor_hits=[]
            for axis in np.eye(3):
                p=ray(anchor-.022*axis,anchor+.022*axis,host)
                if p:anchor_hits.append(p[2])
            report['host_near_anchor']=sorted(set(anchor_hits))
            if not anchor_hits:
                # Exterior service items may belong to a pavilion but stand
                # directly on its separately authored footpath. Keep these
                # references distinct rather than renaming the physical support.
                surfaces=[]
                for u,v in probe:
                    q=ray((u,v,bottom+.025),(u,v,bottom-.46),ignore_ids={sid})
                    if q and q[1] not in props:surfaces.append((abs(q[0]-.025),round(q[0]-.025,5),q[1],q[2]))
                if surfaces:
                    delta,gap,owner,obj=min(surfaces)
                    report['alternative_surface']={'gap_m':gap,'asset_id':owner,'mesh':obj,
                        'samples':len(surfaces),'within_21mm':sum(v[0]<=.021 for v in surfaces)}
                    if delta<=.021:other_supports.append(sid)
                if sid not in other_supports:attachment_review.append(sid)
        if 'camera_xyz' in prop and 'look_at' in prop:
            eye=np.asarray(prop['camera_xyz'])
            prop['camera_first_surface']=ray(eye,prop['look_at'])
            # A framing axis can pass just above an object or through its opening.
            # Instead of judging that alone, aim additional rays at representative
            # extreme and intermediate vertices, with transparent faces counted.
            vertices=set(np.linspace(0,len(part)-1,min(len(part),11),dtype=int))
            vertices.update(part.argmin(0));vertices.update(part.argmax(0))
            masks=Counter();samples=0
            for i in sorted(vertices):
                q=part[i];v=q-eye;norm=float(np.linalg.norm(v))
                if norm<.001:continue
                samples+=1
                hit=ray(eye,q-v*(.001/norm))
                if hit is not None and hit[1]!=sid:masks[(hit[1],hit[2])]+=1
            free=samples-sum(masks.values())
            macro_line_checks[sid]={'lines':samples,'unobstructed_by_other_modules':free,
                'masks':[[host0,object0,num] for (host0,object0),num in masks.most_common(3)]}
            if free<samples*.4:macro_review.append(sid)
            if prop.get('lens_mm') and isinstance(prop['lens_mm'],(float,int)):
                lens=prop['lens_mm'];forward=Vector(prop['look_at'])-Vector(eye)
                rot=np.asarray(forward.to_track_quat('-Z','Y').to_matrix(),dtype=float)
                camera=(part-eye)@rot
                depth=-camera[:,2]
                if depth.min()>.001:
                    uv=camera[:,:2]/depth[:,None]*(lens/36.)*np.asarray([1.,16/9])+.5
                    mnuv,mxuv=uv.min(0),uv.max(0)
                    margin=min(float(mnuv.min()),1.-float(mxuv.max()))
                    macro_line_checks[sid].update(min_uv_16_9=r3(mnuv),max_uv_16_9=r3(mxuv),
                                                frame_margin_16_9=round(margin,4))
                    if margin<.045:
                        macro_line_checks[sid]['lens_for_5pct_margin_mm']=round(lens*.45/(.5-margin),2)
                    if margin<-.005:cropped.append(sid)
                else:cropped.append(sid)
        prop['prop_contact']=report
        # Most furniture and meals are much smaller than the general 50 mm screen.
        for other,q in sorted(props.items()):
            if other>=sid:continue
            if (np.minimum(mx,q['max'])-np.maximum(mn,q['min'])<.0005).any():continue
            example=None
            for i,j in itertools.product(indices[sid],indices[other]):
                p,r=all_geo[i],all_geo[j]
                if any(min(p[3][k],r[3][k])-max(p[2][k],r[2][k])<.0005 for k in range(3)):continue
                if bvh(i).overlap(bvh(j)):
                    example=[p[1].name,r[1].name];break
            if example:overlaps.append({'props':[sid,other],'witnesses':example})
    answer['prop_checks']={'method':'Only separately owned prop-kind collections. Validate non-prop host linkage and sample host surfaces within 21 mm of evaluated low points or wall/suspension anchor within 22 mm. Includes a separate submillimetre AABB + triangle screen across distinct props. A near hit is not simulation of support.',
        'total':len(props),'host_counts':dict(sorted(Counter(str(m.get('host_asset_id','')) for m in props.values()).items())),
        'types':dict(sorted(Counter(m.get('prop_type') or m.get('prop_category') or 'unclassified' for m in props.values()).items())),
        'by_largest_dimension':dict(size_bands),'base_near_host':sum(m.get('prop_contact',{}).get('base_near_host',False) for m in props.values()),
        'contact_sampled':sum('prop_contact' in m for m in props.values()),
        'attachment_review':attachment_review,'other_supports':other_supports,'prop_prop_intersections':overlaps,
        'camera_sampling':'Lines from optional macro view to representative geometry vertices. Any foreign surface, including transparent ones, can mask a line. If lens metadata exists, additionally project all vertices with an unshifted perspective camera, 36 mm horizontal sensor at 16:9. A closer detail view can intentionally crop the asset. This is not a rendered-pixel test.',
        'macro_framing_review':cropped,
        'macro_line_checks':macro_line_checks,'macro_occlusion_review':macro_review,
        'unique_geometry_signatures':sum(bool(set(seq)&set(props)) for seq in shape.values())}
    answer['maze_routes']={'method':'Use grid size and inlay endpoints for spacing only. Rebuild centre-to-centre adjacency independently against actual scene geometry. Require all nine rays clear (centre ±0.48 m, heights 0.43/1.22/1.93 m). Also test each authored route segment including entry and exit. Decor at a dead end may make the cell centre unavailable.',
                           'results':{s:maze_geometry(c,ray) for s,c in sorted(mazes.items())}}
    checked=[]
    for sid,a in sorted(by_asset.items()):
        if 'doorway' not in a:continue
        entry=a['doorway'];d=str(entry.get('entry_dir','')).upper()
        if not ('entry_x' in entry and 'entry_y' in entry and d in ('N','S','W','E')):
            notes.append('No complete doorway direction: '+sid);continue
        x,y,z=[float(entry.get('entry_'+v,.15)) for v in 'xyz']
        dx,dy={'N':(0,1),'S':(0,-1),'E':(1,0),'W':(-1,0)}[d]
        angle=math.radians(float(a.get('bearing_deg',0.0)))
        dx,dy=(dx*math.cos(angle)-dy*math.sin(angle),dx*math.sin(angle)+dy*math.cos(angle))
        depth=float(entry.get('probe_half_depth',2.5))
        hits=[];test_width=min(2.4,float(entry.get('entry_width',2.5))-.10)
        for offset in (-test_width/2,0,test_width/2):
            for h in (.42,1.20,2.05):
                start=(x-dx*depth-dy*offset,y-dy*depth+dx*offset,z+h)
                end=(x+dx*depth-dy*offset,y+dy*depth+dx*offset,z+h)
                result=ray(start,end)
                if result:hits.append([round(offset,2),h,*result])
        a['threshold_probe']={'tested_width_m':test_width,'tested_depth_m':depth*2,'clear':9-len(hits),'rays':9,'hits':hits}
        checked.append([sid,9-len(hits)])
        if sid in QUAY_TRADERS:
            # Reconstruct ground-floor turn, all tread centres, upper landing
            # and gallery from the door's bearing. Check actual stair surfaces
            # and head clearance in the complete assembly, including other assets.
            route=[]
            for u,v,p,q,h in [(0,-4.18,0,-2.5,z),(0,-2.5,-4.28,-2.5,z),
                    (-4.28,-2.5,-4.28,-3.68,z),(-4.28,-3.68,-5.704,-3.68,z),
                    (-5.704,-3.68,-5.704,-3.17,z),
                    (-5.704,3.1,-5.704,3.91,z+3.5),(-5.704,3.91,-1.95,3.91,z+3.5)]:
                for t in np.linspace(0.,1.,math.ceil(math.hypot(p-u,q-v)/.18)+1):
                    route.append((u+t*(p-u),v+t*(q-v),h,'gallery' if h>z else 'entry'))
            for j in range(20):
                for off in (-.48,0.,.48):
                    route.append((-5.704+off,-2.85+.3*j,z+.175*(j+1),'tread'))
            missing=[];blocked=[];hull=[]
            for u,v,h,part in route:
                px,py=x+u*dy+(v+5)*dx,y-u*dx+(v+5)*dy
                floor=ray((px,py,h+.033),(px,py,h-.033),only=sid)
                if not floor:missing.append([part,*r3((u,v,h))])
                else:hull.append(abs(floor[0]-.033))
                cap=ray((px,py,h+.05),(px,py,h+2.0))
                if cap:blocked.append([part,*r3((u,v,h)),*cap])
            a['shop_route_probe']={'method':'Door-relative centreline to lower landing; each 0.175 m tread at centre and +/-0.48 m; upper landing turn. Same-shop floor within 33 mm; check 0.05..2.00 m overhead against complete scene.',
                                   'samples':len(route),'treads':20,'tread_samples':60,'floor_misses':missing,
                                   'max_floor_deviation_m':round(max(hull),5) if hull else None,'head_contacts':blocked}
        if not opt.partial or sid in QUAY_TRADERS or sid in {'tide-glass-bistro','ridge-mistral'} or a['zone'].startswith(('island-','west-')):
            # Check a short exterior approach, not just the void through the wall.
            # A fixed ray can fail on a garden island even if a route curves around it.
            lanes=[]
            for off in (-min(.95,test_width/2),0.,min(.95,test_width/2)):
                misses=[];contacts=[];modules=[];prev=z;largest_jump=0.
                for i in range(17):
                    t=.5*i;px=x-t*dx-off*dy;py=y-t*dy+off*dx
                    origin_z=max(.65,z+.24)
                    floor_hit=ray((px,py,origin_z),(px,py,.01))
                    if floor_hit:
                        level=origin_z-floor_hit[0]
                        largest_jump=max(largest_jump,abs(level-prev));prev=level
                        if not modules or floor_hit[1]!=modules[-1]:modules.append(floor_hit[1])
                    else:
                        level=.16;misses.append(t)
                    head=ray((px,py,level+.32),(px,py,level+1.93))
                    if head:contacts.append([t,head[1],head[2]])
                lanes.append({'offset_m':off,'missing_floor_at_m':misses,'obstructions':contacts,
                              'largest_sample_height_jump_m':round(largest_jump,3),'modules':modules,
                              'continuous_sample':not contacts and not misses and largest_jump<.41})
            a['exterior_approach']=lanes
            if sid in CURVED_APPROACH:
                path=np.asarray([CURVED_APPROACH[sid](f) for f in np.linspace(0,1,49)])
                first=int(np.argmin(np.sum((path-(x,y))**2,axis=1)))
                path=np.vstack(([x,y],path[first+1:]))
                delta=np.gradient(path,axis=0)
                lateral=delta[:,[1,0]]*np.array([1,-1])/np.maximum(.0001,np.linalg.norm(delta,axis=1,keepdims=True))
                trials=[]
                for off in (0.,-.95,.95):
                    misses=[];contacts=[];prev=z;largest_jump=0.
                    for px,py in path+lateral*off:
                        origin_z=max(.65,z+.24)
                        hit=ray((px,py,origin_z),(px,py,.01))
                        if hit:
                            level=origin_z-hit[0];largest_jump=max(largest_jump,abs(level-prev));prev=level
                        else:
                            level=.16;misses.append(r3((px,py)))
                        head=ray((px,py,level+.32),(px,py,level+1.93))
                        if head:contacts.append([*r3((px,py)),head[1],head[2]])
                    trials.append({'offset_m':off,'samples':len(path),'floor_misses':misses,'obstructions':contacts,
                       'largest_sample_height_jump_m':round(largest_jump,3),
                       'continuous_sample':not misses and not contacts and largest_jump<.41})
                a['curved_approach']={'centre_length_m':round(float(np.linalg.norm(np.diff(path,axis=0),axis=1).sum()),3),
                                      'terminal_xy_m':r3(path[-1]),'lanes':trials}
        if a['roof_objects']:
            # This does not toggle object visibility: compare rays with and without roof parts.
            nroof=0;nvisible=0;nexposed=0;nfloor=0;minheight=math.inf
            for lateral in (-1.5,0.,1.5):
                for ahead in (3.5,6.,8.5):
                    point=(x+ahead*dx-lateral*dy,y+ahead*dy+lateral*dx,z+1.62)
                    top=(*point[:2],z+105)
                    roof_hit=ray(point,top,sid,True)
                    other_hit=ray(point,top,sid,False)
                    down=ray(point,(*point[:2],z-1.8),sid,False)
                    nfloor+=int(bool(down))
                    if roof_hit:
                        nroof+=1;minheight=min(minheight,roof_hit[0])
                        nvisible+=int(other_hit is None or other_hit[0]>=roof_hit[0]-.001)
                        nexposed+=int(other_hit is None)
            a['cutaway_probe']={'rays':9,'roof_overhead':nroof,'nearest_is_roof':nvisible,'open_if_roof_hidden':nexposed,
                     'floor_or_furnishing_below':nfloor,'min_overhead_roof_from_eye_m':None if not nroof else minheight}

        if 'camera_xyz' in a and 'look_at' in a:
            result=ray(a['camera_xyz'],a['look_at'])
            a['camera_first_surface']=result
    gates={'meridian-gate','north-vault-concourse','starwind-arch','apricot-loggia'}
    # Classifications are conservative: a booth, an open garden and a portal are
    # not a furnished hall merely because an entry point was authored for them.
    furnished={'solstice-palace','ridge-relay','ridge-mistral','ridge-aid','west-welcome-house',
               'cloud-lantern-trails','cloud-shadow-theatre','cloud-makers-hall','cloud-poem-kitchen',
               'cloud-costume-studio','cloud-ink-station','cloud-wood-toys',
               'cloud-orison','cloud-rime','cloud-foundry','cloud-spectrum','cloud-teahouse',
               'rosewater-patisserie','tide-glass-bistro','almond-kitchen','travellers-curios',
               'wisp-post','wisp-arcade','wisp-mirrors','wisp-kiln','wisp-diorama',
               'cloud-swallow','cloud-tidepost','flor-morpho','flor-apiary','flor-essence','flor-post'}
    standing={s for s,_ in checked if (s in furnished or s in QUAY_TRADERS or s.startswith(('lucent-','social-')))}
    other={s for s,_ in checked if s not in standing|gates and not s.startswith('promenade-')}
    answer['door_probes']={
        'method':'Horizontal 5 m lines (3.6 m at the short bumper-car apron) through selected entrances, at centre and two offsets, 0.42/1.2/2.05 m above declared floor. 9/9 is local evidence of an opening, not proof of full accessibility.',
        'outdoor_arcade':sum(s.startswith('promenade-') for s,_ in checked),'gate_and_concourse':sum(s in gates for s,_ in checked),
        'furnished_venue_samples':len(standing),'furnished_samples':sorted(standing),'other_entries':sorted(other),
        'tested':len(checked),'all_nine_clear':sum(v==9 for _,v in checked),'results':checked}
    approaches={s:a['exterior_approach'] for s,a in by_asset.items() if a.get('exterior_approach')}
    curves={s:a['curved_approach']['lanes'] for s,a in by_asset.items() if 'curved_approach' in a}
    continuous_curves=sorted(s for s,lines in curves.items() if any(l['continuous_sample'] for l in lines))
    continuous_lines=sorted(s for s,lines in approaches.items() if any(l['continuous_sample'] for l in lines))
    answer['approach_check']={'method':'Three parallel 8 m runs sampled outward every 0.5 m. Two authored S-bend paths are additionally traced along their actual curves. A sample needs above-grade geometry, <0.41 m jump from previous height and no vertical obstruction at 0.32–1.93 m. Limited visual screen, not a standard or swept navigation.',
                              'tested':len(approaches),
                              'all_three_lines_clear':sum(all(l['continuous_sample'] for l in lines) for lines in approaches.values()),
                              'one_or_more_lines_clear':len(continuous_lines),
                              'clear_curved_approaches':continuous_curves,
                              'one_or_more_straight_or_curved':len(set(continuous_lines)|set(continuous_curves)),
                              'review_alignment':sorted(set(approaches)-set(continuous_lines)-set(continuous_curves))}
    # Paving samples include intended apron/deck overlaps above the site surface.
    seams=[
        ('NW-south',(-270,54),(-270,73)),('NW-east',(-122,148),(-93,148)),
        ('NW-east2',(-122,234),(-93,234)),('NE-south',(272,54),(272,73)),
        ('NE-west',(93,157),(119,157)),('SE-north',(275,-54),(275,-75)),
        ('SE-west',(93,-205),(119,-205)),('SW-north',(-329,-54),(-329,-73)),
        ('SW-north2',(-219,-54),(-219,-73)),('SW-east',(-119,-168),(-93,-168)),
        ('SW-east2',(-119,-265),(-93,-265)),('south-gate',(0,-366),(0,-354))]
    if 'promenade-attractions' in zone_names:
        for x in (-404,-150,150,404):
            for side in (-1,1):
                seams.append((f'promenade-{x:+d}-{side:+d}',(x,side*10),(x,side*27)))
    for ss,mm in by_asset.items():
        if mm['zone']=='social-quarter' and 'doorway' in mm:
            d=mm['doorway'];seams.append((ss,(d['entry_x'],math.copysign(10,d['entry_y'])),(d['entry_x'],d['entry_y'])))
    for x in (-287,287):
        for side in (-1,1):
            seams.append((f'perimeter-{x:+d}-{side:+d}',(x,side*335),(x,side*373)))
    seams.extend([('north-station',(29,372),(29,382)),('east-station',(446,29),(456,29))])
    islands=[(tag,sign) for tag,sign in (('east',1),('west',-1))
             if ('mist' if sign<0 else 'cloud')+'-island-ground' in by_asset]
    proof=[]
    if opt.partial:seams=[]
    for tag,mirror in islands:
        for y in (-180,0,180):
            seams.append((f'island-bridge-{tag}-{y:+d}',(446*mirror,y),(543*mirror,y)))
        for s in (-1,1):
            zone=('island-' if mirror==1 else 'west-')+('north' if s==1 else 'south')
            if zone not in zone_names:continue
            for x in (600,675,755):
                seams.append((f'island-junction-{tag}-{x}-{s:+d}',(x*mirror,s*5),(x*mirror,s*74)))
            for y in (100,180,250):
                for key,x,x2 in [('canal',520,539),('outer',829,810)]:
                    seams.append((f'{zone}-{key}-{y}',(x*mirror,s*y),(x2*mirror,s*y)))
    if seams:
        for key,pt,qt in seams:
            samps=np.linspace(pt,qt,1+round(math.dist(pt,qt)))
            gaps=[];cross=[]
            for x,y in samps:
                hit=ray((x,y,.65),(x,y,.01))
                if not hit:gaps.append([round(float(x),1),round(float(y),1)])
                elif not cross or cross[-1]!=hit[1]:cross.append(hit[1])
            proof.append({'seam':key,'sample_count':len(samps),'modules':cross,'uncovered_samples':gaps})
    answer['surface_probes']={'method':'Vertical rays at 1 m intervals from 0.65 to 0.01 m above site, at nominated district seams. Any geometric hit counts; not a navigation test.', 'results':proof}
    # A nominated spine and district branches, deliberately steering around the two central icons.
    # Support and overhead probe results are separate: a floor by itself does not prove a free path.
    routes=[]
    # Recover cross-sections from actual evaluated pairs of verge vertices, so
    # the probe tracks the built design even when its source functions change.
    ribbon={};shore=[];branch_checks={}
    for sid,obj,lo,hi in all_geo:
        label=obj.name
        if not label.startswith(('Silk ribbon curved east-west boulevard','Shore winding stone walking path',
                                 'Shore access from ring footpath')):continue
        pts,_,_,_=world_mesh(obj,deps)
        if len(pts)<4 or len(pts)%2:
            errors.append('Unpaired edges on court/path strip: '+label);continue
        l,r=pts[::2,:2],pts[1::2,:2];mid=(l+r)/2
        if label.startswith('Silk ribbon'):
            ribbon[int(np.sign(mid[0,0]))]=(mid,l-r)
        else:
            end='north' if mid[0,1]>0 else 'south'
            name='shore-'+end if label.startswith('Shore winding') else 'coast-link-'+end+('-east' if mid[0,0]>0 else '-west')
            delta=l-r;axis=delta/np.linalg.norm(delta,axis=1,keepdims=True)
            for k in (0,-1,1):
                shore.append((name+('' if k==0 else '-offset%+d'%k),(mid+k*axis).tolist()))
    def boulevard_y(x):
        s=1 if x>0 else -1
        if s not in ribbon:return 0.
        xy=ribbon[s][0]
        return float(np.interp(abs(x),abs(xy[:,0]),xy[:,1]))
    # Verify the 17 distinct street courts independently of their short
    # doorway probes. A successful line runs all the way to the curved centre.
    if ribbon:
        for s,row in by_asset.items():
            if row['zone'] not in ('promenade-attractions','promenade-public-realm','social-quarter') or row['kind']=='scenery':continue
            entry=row.get('doorway',{})
            x,y=row['anchor'][:2]
            if abs(x)<95 or abs(y)<10:continue
            x=float(entry.get('entry_x',x));y=float(entry.get('entry_y',math.copysign(26.,y)))
            lines=[]
            for dx in (0.,-.85,.85):
                u=x+dx;y2=boulevard_y(u)
                xy=np.linspace((u,y),(u,y2),1+int(math.ceil(abs(y-y2)/.4)))
                fail=[];sides=[]
                for px,py in xy:
                    base=ray((px,py,.41),(px,py,.01))
                    block=ray((px,py,.49),(px,py,2.09))
                    if not base:fail.append(r3((px,py)))
                    if block:sides.append([*r3((px,py)),block[1],block[2]])
                lines.append({'offset_m':dx,'end_y':round(y2,3),'samples':len(xy),
                   'support_misses':len(fail),'obstructions':len(sides),'first_gap':fail[:1],
                   'first_obstruction':sides[:1],'clear':not fail and not sides})
            branch_checks[s]=lines
    answer['boulevard_checks']={
        'method':'Evaluated centre of paired street strip vertices. From each street-facing doorway or open apron to the curved centre at <=0.4 m pitch on centre and two parallel offsets of 0.85 m. Inspect support between z=0.01..0.41 and overhead contacts at 0.49..2.09 m. Other routes and lateral steering are not inferred.',
        'ribbons':{'east' if k>0 else 'west':{'cross_sections':len(mid),'width_range_m':r3((np.linalg.norm(span,axis=1).min(),np.linalg.norm(span,axis=1).max())),
                'centre_y_range_m':r3((mid[:,1].min(),mid[:,1].max()))} for k,(mid,span) in ribbon.items()},
        'lines':branch_checks,'tested':len(branch_checks),
        'all_lines_clear':sum(all(b['clear'] for b in lines) for lines in branch_checks.values()),
        'review_alignment':sorted(s for s,lines in branch_checks.items() if not any(b['clear'] for b in lines))}
    if not opt.partial or islands or shore or ribbon or 'aurelune-celestial-wheel' in by_asset or 'mist-street' in by_asset:
        def bend(cx,cy,rx,ry,turn_a,turn_b,pieces):
            return [(cx+rx*math.cos(v),cy+ry*math.sin(v)) for v in np.linspace(turn_a,turn_b,pieces+1)]
        quarter=math.pi/2
        routes_data=[
            ('arrival',[(0,-378),(0,-28)]),
            ('fountain-east',bend(0,0,28,28,-quarter,quarter,44)),
            ('fountain-west',bend(0,0,28,28,-quarter,-quarter*3,44)),
            ('lagoon-bridge',[(0,28),(0,180)]),
            # Continue beyond the end of the bridge (y=174) before turning onto the east ring.
            ('wheel-east',bend(0,213,48,33,-quarter,0,36)+bend(0,213,48,44,0,quarter,36)[1:]),
            ('wheel-west',bend(0,213,-48,33,-quarter,0,36)+bend(0,213,-48,44,0,quarter,36)[1:]),
            ('north-concourse',[(0,257),(0,372),(29,372),(29,379)]),
            ('gardens',[(-270,boulevard_y(-270)),(-270,148)]),
            ('ridge',[(272,boulevard_y(272)),(272,157)]),
            ('harbor',[(275,boulevard_y(275)),(275,-170)]),
            ('theatres',[(-329,boulevard_y(-329)),(-329,-265)]),
            ('theatres-east-seam',[(-219,boulevard_y(-219)),(-219,-73)])]
        if opt.partial:
            routes_data=routes_data[:7] if 'aurelune-celestial-wheel' in by_asset else []
        for k,which in ((-1,'west'),(1,'east')):
            if k in ribbon:
                a0=[(k*28,0)] if not opt.partial or 'aurelune-celestial-wheel' in by_asset else []
                routes_data.append(('boulevard-'+which,a0+ribbon[k][0].tolist()))
            elif not opt.partial:routes_data.append(('boulevard-'+which,[(k*28,0),(k*446,0)]))
        routes_data.extend(shore)
        if 'mist-street' in by_asset:
            for off in (0,-1,1):
                routes_data.append((f'mist-walk-{off:+d}',[(113,348.5+off),(244,348.5+off)]))
            for u,v in ((118,120),(166,166.34),(229,238)):
                routes_data.append((f'mist-link-{u}',[(u,348.5),(u,356),((u+v)/2,362),(v,367.3)]))
        for tag,k in islands:
            routes_data.extend([(tag+'-loop-to-north-bridge',[(446*k,0),(446*k,180)]),
                                (tag+'-loop-to-south-bridge',[(446*k,0),(446*k,-180)]),
                                (tag+'-canal-north',[(520*k,0),(520*k,180)]),
                                (tag+'-canal-south',[(520*k,0),(520*k,-180)]),
                                (tag+'-island-axis',[(520*k,0),(829*k,0)])])
            if k==1 and any(o.name.startswith('North viewing balcony') for o in members.get('cloud-island-north-bridge',())):
                routes_data.append(('north-bridge-balcony',[(495,180),(495,188)]))
            for y in (-180,0,180):
                routes_data.append((f'island-bridge-{tag}-{y:+d}',[(446*k,y),(540*k,y)]))
                for side in (-2,2):routes_data.append((f'island-bridge-{tag}-{y:+d}-offset{side:+d}',[(446*k,y+side),(540*k,y+side)]))
        for name,points in routes_data:
            hits=[];gaps=[];people=[];dist=0.;total=0
            for start,end in zip(points,points[1:]):
                ln=math.dist(start,end)
                dist+=ln
                step=.5 if name.startswith(('island-bridge-','shore-','coast-link-','boulevard-','mist-')) else (.15 if name=='north-bridge-balcony' else 2.)
                samples=max(1,int(round(ln/step)))
                pts=np.linspace(start,end,samples,endpoint=False)
                if name.startswith(('shore-','coast-link-')):
                    # A ray on the exact end edge can numerically fall outside
                    # the open strip. Sample each half-metre interval at midpoint.
                    pts+=(np.asarray(end)-np.asarray(start))/(2*samples)
                for x,y in pts:
                    total+=1
                    floor=.16
                    if name=='lagoon-bridge' and 44<=y<=174:
                        floor=.21+4.795*math.cos(math.pi*(y-109)/130)**2
                    if ray((x,y,floor+.25),(x,y,max(.01,floor-.3))) is None:
                        gaps.append(r3((x,y)))
                    ob=ray((x,y,floor+.32),(x,y,floor+1.93))
                    if ob and ob[1] in OPTIONAL_GUESTS:
                        people.append([*r3((x,y)),ob[2]])
                        ob=ray((x,y,floor+.32),(x,y,floor+1.93),ignore_ids=OPTIONAL_GUESTS)
                    if ob:hits.append([*r3((x,y)),ob[1],ob[2]])
            routes.append({'segment':name,'length_m':round(dist,2),'samples':total,'support_miss':gaps,'overhead_contact':hits,'visitor_contacts':people})
    answer['path_samples']={'method':'Selected branch centreline samples ~2 m apart; island bridges (±2 m offsets), coast paths/links (±1 m offsets) and curving boulevard (centre) on a ~0.5 m pitch. Vertical support ray near nominal floor and 0.32–1.93 m obstacle ray above it. On hitting an optional visitor silhouette, record it separately and test again without visitors. Samples are not a swept volume or pathfinding proof.', 'segments':routes}
    answer['roof_summary']={'collections_with_roof_parts':sum(m['roof_objects']>0 for m in by_asset.values()),
        'individually_tagged_parts':sum(m['roof_objects'] for m in by_asset.values()),
        'note':'Removable roof tags only; these may be exterior canopies. Not an indoor attraction count.'}
    answer['cutaway_check']={'method':'Nine saved-geometry upward rays at 1.62 m above floor, 3.5/6/8.5 m inside entrance and 1.5 m left/right of centre, before vs after excluding tagged roofs. Downward hits can include fixtures. Tests area near entrance, not all roof or furnishings.',
        'checked_collections':sum('cutaway_probe' in v for v in by_asset.values()),
        'open_after_omitting_roof':sum(v.get('cutaway_probe',{}).get('open_if_roof_hidden',0)>0 for v in by_asset.values())}
    answer['totals']['total_members']=sum(m['member_objects'] for m in by_asset.values())
    answer['totals']['control_empties']=sum(m['empty_pivots'] for m in by_asset.values())
    answer['totals']['local_lights']=sum(m['local_lights'] for m in by_asset.values())
    answer['totals']['all_scene_objects']=len(scene.objects)
    bvh.cache_clear()
    motion_pairs=defaultdict(Counter);motion_examples=defaultdict(list);motion_by_frame=defaultdict(Counter)
    def sample_contacts(frame,slug,obj,hull,points,graph,dynamic):
        lo=hull[:3].tolist();hi=hull[3:6].tolist();tree=None
        if hi[2]<.62 or hi[2]-lo[2]<=.05:return
        for j in shortlist(lo,hi):
            oid,other,ol,oh=all_geo[j]
            if slug==oid or other in dynamic or oh[2]<.62:continue
            if any(min(hi[k],oh[k])-max(lo[k],ol[k])<.05 for k in range(3)):continue
            pair=slug,oid;stat=motion_pairs[pair]
            stat['box_candidates']+=1
            if motion_by_frame[pair][frame]>=6 or len(motion_examples[pair])>=5:continue
            if tree is None:
                _,_,tri,_=world_mesh(obj,graph,True)
                tree=BVHTree.FromPolygons(points.tolist(),tri.tolist(),all_triangles=True)
            stat['tested_pairs']+=1;motion_by_frame[pair][frame]+=1
            if tree.overlap(bvh(j)):
                stat['triangle_hits']+=1
                motion_examples[pair].append([frame,obj.name,other.name])
    answer['animation_check']=check_motion(scene,members,anim_targets,controls,by_asset,errors,
                                            None if opt.skip_overlap else sample_contacts)
    answer['motion_contacts']={'skipped':opt.skip_overlap,
        'method':'At sampled frames other than the saved one, screen animated geometry against static objects of OTHER modules. Excludes moving-vs-moving and all within-module checks. Same 5 cm broad phase above 0.62 m as static pass; up to 6 BVH attempts per sampled frame or 5 triangle witnesses per ordered module pair. Intentional load-bearing and water contacts possible.',
        'pairs':[{'moving':key[0],'static':key[1],**dict(totals),'tested_frames':sorted(motion_by_frame[key]),'witnesses':motion_examples[key]} for key,totals in sorted(motion_pairs.items())]}
    bvh.cache_clear()
    answer['modules']=list(by_asset.values());answer['structural_errors']=sorted(errors)
    answer['review_notes']=sorted(notes)
    return answer


def motion_glb(data,array,transform,anchor,source,clock,seen):
    """Evaluate glTF animation channels without invoking Blender's importer."""
    nodes=data['nodes'];tracks={};checks=[];etimes=[];anim_nodes=set()
    parents={sub:i for i,p in enumerate(nodes) for sub in p.get('children',[])}
    names={nodes[i].get('name',''):i for i in seen if 'mesh' in nodes[i]}
    channels=0
    for clip in data.get('animations',[]):
        for ch in clip['channels']:
            tgt=ch['target'];node=tgt.get('node');kind=tgt['path'];channels+=1
            if node not in seen or kind not in ('translation','rotation','scale'):
                checks.append('unsupported or unbound animation channel');continue
            if (node,kind) in tracks:checks.append('overlapping action channels')
            sample=clip['samplers'][ch['sampler']]
            tt=array(sample['input'])[:,0].astype(float);y=array(sample['output']).astype(float)
            interp=sample.get('interpolation','LINEAR')
            if not np.isfinite(tt).all() or not np.isfinite(y).all() or np.any(np.diff(tt)<=0):
                raise ValueError('Nonfinite or unsorted animation keys')
            if y.shape!=(len(tt)*(3 if interp=='CUBICSPLINE' else 1),4 if kind=='rotation' else 3):
                raise ValueError('Invalid animation output count or shape')
            if interp not in ('LINEAR','STEP','CUBICSPLINE'):raise ValueError('Unknown animation interpolation')
            tracks[node,kind]=(tt,y,interp)
            raw=y[1::3] if interp=='CUBICSPLINE' else y
            if kind=='rotation' and np.max(np.abs(np.linalg.norm(raw,axis=1)-1))>.002:
                checks.append('nonunit quaternion keys')
            if len(raw)>1 and np.max(np.abs(raw-raw[0]))>.00001:anim_nodes.add(node)
            etimes.extend((float(tt[0]),float(tt[-1])))
    expected=bool(source and source['moving_geometry_objects']>0)
    if not expected and not tracks:
        return {'clips':len(data.get('animations',[])),'channels':channels,'validated_motion':False,'issues':sorted(set(checks))}
    if not expected and anim_nodes:checks.append('motion not found in source audit')
    if expected and not anim_nodes:checks.append('source motion missing in GLB')
    first=min(etimes,default=0);last=max(etimes,default=0)
    report={'clips':len(data.get('animations',[])),'channels':channels,'keyed_nodes':len(anim_nodes),
        'time_range_s':[round(first,6),round(last,6)],'validated_motion':False}
    if not expected or not anim_nodes:
        report['issues']=sorted(set(checks))
        return report
    def interp_key(tr,t,kind):
        tt,yy,mode=tr
        j=int(np.searchsorted(tt,t,side='right')-1)
        if j<0 or j>=len(tt)-1 or mode=='STEP':
            ind=min(len(tt)-1,max(0,j));v=yy[ind*3+1] if mode=='CUBICSPLINE' else yy[ind]
        else:
            dt=tt[j+1]-tt[j];w=(t-tt[j])/dt
            if mode=='CUBICSPLINE':
                v=((2*w**3-3*w**2+1)*yy[3*j+1]+(w**3-2*w**2+w)*dt*yy[3*j+2]
                   +(-2*w**3+3*w**2)*yy[3*j+4]+(w**3-w**2)*dt*yy[3*j+3])
            elif kind=='rotation':
                q,r=yy[j],yy[j+1]
                if np.dot(q,r)<0:r=-r
                co=max(-1.,min(1.,float(np.dot(q,r))))
                if co>.9995:v=(1-w)*q+w*r
                else:
                    omega=math.acos(co)
                    v=(math.sin((1-w)*omega)*q+math.sin(w*omega)*r)/math.sin(omega)
            else:v=(1-w)*yy[j]+w*yy[j+1]
        if kind=='rotation':
            norm=np.linalg.norm(v)
            if norm<1e-8:raise ValueError('Zero quaternion')
            return v/norm
        return v
    @lru_cache(maxsize=None)
    def matrix(i,t):
        q=dict(nodes[i])
        for k in ('translation','rotation','scale'):
            if (i,k) in tracks:
                if 'matrix' in q:raise ValueError('Animated matrix node')
                q[k]=interp_key(tracks[i,k],t,k)
        tr=transform(q)
        return matrix(parents[i],t)@tr if i in parents else tr
    fps=clock['fps'];f0=clock['range'][0]
    # Blender may use either time of frame 1 or a zero-based clip.
    offset=first if abs(first-f0/fps)<1.1/fps else f0/fps
    if abs((last-offset)-clock['duration_s'])>1.1/fps:checks.append('duration differs by >1 tick')
    deviation=0.;worst=None;tested=0;moved=0;missing=[]
    for sample in source.get('witnesses',[]):
        name=sample['mesh'];i=names.get(name)
        if i is None:
            missing.append(name);continue
        points=np.concatenate([array(p['attributes']['POSITION']) for p in data['meshes'][nodes[i]['mesh']]['primitives']])
        baseline=None;travel=0.
        for f,key in zip(clock['frames'],sample['supports_m']):
            t=(f-f0)/fps+offset;tr=matrix(i,t)
            xyz=points@tr[:3,:3].T+tr[:3,3]
            blender=xyz[:,[0,2,1]]*np.array([1.,-1.,1.])+anchor
            if not np.isfinite(blender).all():raise ValueError('Non-finite animation frame')
            err=float(np.max(np.abs(support(blender)-key)))
            if err>deviation:
                deviation=err;worst=[name,f]
            if baseline is None:baseline=blender
            travel=max(travel,float(np.max(np.abs(blender-baseline))))
            tested+=1
        if travel>.0025:moved+=1
    if missing:checks.append('missing mesh witnesses')
    if not moved:checks.append('no sampled visible geometry moved')
    if deviation>.015:checks.append('animated support differs >15 mm')
    report.update(mesh_witnesses=len(source.get('witnesses',[])),moving_witnesses=moved,
                  samples=tested,max_support_delta_m=round(deviation,6),worst_at=worst,
                  missing_witnesses=missing,issues=sorted(set(checks)),validated_motion=not checks)
    matrix.cache_clear()
    return report

def boarding_probe(faces):
    """The 5 m *level* line test intersects this intentional six-step flight.
    Use the actual exported triangles in original Blender metres and ask
    whether each tested foot point has the specified floor and 2 m of air."""
    tri=np.concatenate(faces,axis=0)
    a,b,c=tri[:,0],tri[:,1],tri[:,2];ab,ac=b-a,c-a
    det=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0]
    mask=np.abs(det)>1e-11
    a,ab,ac,det=(m[mask] for m in (a,ab,ac,det))
    result=[]
    for i,(y,level) in enumerate([(26.435,.18),(26.85,.347)]+
            [(28.614-.265*(5.5-k),.347+1.022*(k+1)/6) for k in range(6)]+
            [(28.77,1.393),(28.98,1.393),(29.136,1.393)]):
        for x in (-405.2,-404.,-402.8):
            u=x-a[:,0];v=y-a[:,1]
            s=(u*ac[:,1]-v*ac[:,0])/det;t=(v*ab[:,0]-u*ab[:,1])/det
            valid=(s>=-1e-6)&(t>=-1e-6)&(s+t<=1+1e-6)
            heights=(a[:,2]+s*ab[:,2]+t*ac[:,2])[valid]
            support=any(abs(h-level)<.016 for h in heights)
            hits=[h for h in heights if .05<h-level<=2.]
            result.append({'test_xyz':r3((x,y,level)),'tread':i-1 if 2<=i<=7 else None,
                           'support':support,'overhead_m':None if not hits else round(float(min(hits)-level),4)})
    return {'method':'GLB initial-pose vertical triangle intersections. Three lines through threshold, six stair treads and landing, same module floor within 16 mm and 0.05 to 2 m overhead. Not a boarding simulation.',
            'probes':result,'checked':len(result),'with_support':sum(p['support'] for p in result),
            'free_above':sum(p['overhead_m'] is None for p in result)}

def verify_glb(path,anchor,colors=None,source=None,clock=None):
    """Independently decode uncompressed glTF accessors and world transforms, not exporter logs."""
    content=path.read_bytes()
    stair_faces=[] if path.stem=='promenade-honey-lift' else None
    def check(cond,message):
        if not cond:raise ValueError(message)
    magic,version,size=struct.unpack_from('<4sII',content,0)
    check((magic,version,size)==(b'glTF',2,len(content)),'Bad GLB header or total length')
    pos=12;chunks={}
    while pos<len(content):
        n,kind=struct.unpack_from('<I4s',content,pos);pos+=8
        check(pos+n<=len(content) and n%4==0,'Bad GLB chunk size')
        chunks[kind]=memoryview(content)[pos:pos+n];pos+=n
    data=json.loads(bytes(chunks[b'JSON']));blob=chunks[b'BIN\x00']
    roots=data['scenes'][data.get('scene',0)]['nodes'];check(len(roots)==1,'Expected one asset-local root')
    wrapper=data['nodes'][roots[0]];extras=wrapper.get('extras',{})
    check(extras.get('asset_id')==path.stem,'Asset-local root id differs from filename')
    check('anchor_blender_m' in extras and np.allclose(extras['anchor_blender_m'],anchor,atol=.001,rtol=0),
          'Asset-local root extras do not reproduce source anchor')
    check(len(data['buffers'])==1 and data['buffers'][0]['byteLength']<=len(blob),'Nonlocal or incomplete buffer')
    for thing in data['buffers']+data.get('images',[]):
        check('uri' not in thing or thing['uri'].startswith('data:'),'External resource')
    @lru_cache(maxsize=32)
    def array(i):
        a=data['accessors'][i];v=data['bufferViews'][a['bufferView']]
        check('sparse' not in a,'Sparse accessor not supported by this audit')
        t=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'<u1',5120:'i1',5122:'<i2'}[a['componentType']])
        n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        count=a['count'];stride=v.get('byteStride',t.itemsize*n);off=a.get('byteOffset',0)
        check(count>0 and stride>=t.itemsize*n and off+(count-1)*stride+t.itemsize*n<=v['byteLength'],'Accessor range')
        return np.ndarray((count,n),t,blob,offset=v.get('byteOffset',0)+off,strides=(stride,t.itemsize))
    def transform(n):
        if 'matrix' in n:return np.asarray(n['matrix'],float).reshape((4,4)).T
        xf=np.eye(4);xf[:3,3]=n.get('translation',[0]*3)
        x,y,z,w=n.get('rotation',[0,0,0,1])
        xf[:3,:3]=np.asarray([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],
            [2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],
            [2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]])*np.asarray(n.get('scale',[1,1,1]))
        return xf
    expected_wrapper=np.eye(4);expected_wrapper[:3,3]=[-anchor[0],-anchor[2],anchor[1]]
    root_error=float(np.max(np.abs(transform(wrapper)-expected_wrapper)))
    check(root_error<.0011,'Incorrect local translation or axis at GLB root')
    lo=np.full(3,np.inf);hi=-lo;nt=nm=nr=0;seen=set();node_boxes={}
    uv_stats=Counter();unmapped=set();textures=set();sizes=set();complete_sets=[];incomplete_sets=[]
    images=data.get('images',[])
    for img in images:
        if 'bufferView' in img:
            view=data['bufferViews'][img['bufferView']]
            start=view.get('byteOffset',0);n=view['byteLength']
            check(start+n<=len(blob) and n>=8,'Incomplete embedded image')
            fmt=img.get('mimeType','')
            if fmt=='image/png':
                check(bytes(blob[start:start+8])==b'\x89PNG\r\n\x1a\n','Invalid PNG signature')
                i=start+8;idat=False;iend=False
                while i<start+n:
                    length,k=struct.unpack_from('>I4s',blob,i)
                    check(i+length+12<=start+n,'Embedded PNG chunk exceeds its image')
                    crc=struct.unpack_from('>I',blob,i+length+8)[0]
                    check(zlib.crc32(blob[i+4:i+8+length])==crc,'Embedded PNG CRC mismatch')
                    if k==b'IHDR':
                        wh=struct.unpack_from('>II',blob,i+8);check(min(wh)>0,'Empty PNG');sizes.add(wh)
                    if k==b'IDAT':idat=True
                    if k==b'IEND':iend=True
                    i+=length+12
                check(idat and iend,'Truncated PNG data')
            if fmt=='image/jpeg':check(bytes(blob[start:start+2])==b'\xff\xd8','Invalid JPEG signature')
            textures.add(sha256(blob[start:start+n]).hexdigest())
    mat_uv={}
    for i,mat in enumerate(data.get('materials',[])):
        pbr=mat.get('pbrMetallicRoughness',{})
        tex=[s for s in [pbr.get('baseColorTexture'),pbr.get('metallicRoughnessTexture'),mat.get('normalTexture'),mat.get('occlusionTexture'),mat.get('emissiveTexture')] if s]
        if mat.get('extras',{}).get('lythomere_surface_set'):
            group=mat['extras']['lythomere_surface_set']
            (complete_sets if ('baseColorTexture' in pbr and 'metallicRoughnessTexture' in pbr and 'normalTexture' in mat) else incomplete_sets).append(group)
        if tex:
            mat_uv[i]={x.get('texCoord',0) for x in tex}
            for x in tex:
                texdef=data['textures'][x['index']]
                check(texdef.get('source',-1) in range(len(images)) or 'extensions' in texdef,'Unresolvable texture reference')
    def walk(idx,parent):
        nonlocal nt,nm,lo,hi,nr
        check(idx not in seen,'Repeated reference or cycle in node graph')
        seen.add(idx)
        n=data['nodes'][idx];xf=parent@transform(n)
        if 'mesh' in n:
            node_min=np.full(3,np.inf);node_max=-node_min
            nm+=1;nr+=int(n.get('name','').upper().startswith('ROOF_'))
            for p in data['meshes'][n['mesh']]['primitives']:
                check(p.get('mode',4)==4,'Non-triangle primitive')
                attrs=p['attributes'];co=array(attrs['POSITION'])
                check(co.shape[1]==3,'Wrong POSITION shape')
                if 'material' in p:
                    mi=p['material']
                    check(0<=mi<len(data.get('materials',[])),'Invalid material index')
                    if mi in mat_uv:
                        uv_stats['textured_primitives']+=1
                        for ix in mat_uv[mi]:
                            key='TEXCOORD_'+str(ix)
                            if key not in attrs:
                                uv_stats['missing_uv']+=1;unmapped.add(n.get('name','?'));continue
                            uv=array(attrs[key])
                            check(uv.shape==(len(co),2) and np.isfinite(uv).all(),'Bad UV array')
                            if float(np.ptp(uv,axis=0).max())<1.e-6:
                                uv_stats['constant_uv']+=1;unmapped.add(n.get('name','?'))

                if 'indices' in p:
                    ind=array(p['indices']);check(int(ind.max())<len(co) and int(ind.min())>=0,'Index out of bounds')
                    count=len(ind)
                else:count=len(co)
                check(count%3==0,'Incomplete triangle')
                nt+=count//3
                xyz=co@xf[:3,:3].T+xf[:3,3]
                check(np.isfinite(xyz).all(),'Non-finite transformed geometry')
                if stair_faces is not None:
                    pts=np.asarray(anchor)+xyz[:,(0,2,1)]*np.array([1.,-1.,1.])
                    if pts[:,1].min()<29.4:
                        stair_faces.append((pts[ind.reshape(-1)] if 'indices' in p else pts).reshape(-1,3,3))
                low=xyz.min(axis=0);high=xyz.max(axis=0)
                lo=np.minimum(lo,low);hi=np.maximum(hi,high)
                node_min=np.minimum(node_min,low);node_max=np.maximum(node_max,high)
            check(np.isfinite(node_min).all() and np.isfinite(node_max).all(),'Empty GLB node geometry')
            pmin=anchor+np.asarray([node_min[0],-node_max[2],node_min[1]])
            pmax=anchor+np.asarray([node_max[0],-node_min[2],node_max[1]])
            node_boxes[n.get('name','')]=np.r_[pmin,pmax]
        for sub in n.get('children',[]):walk(sub,xf)
    for idx in roots:walk(idx,np.eye(4))
    check(len(seen)==len(data['nodes']),'Detached unreferenced nodes in GLB')
    check(nt>0 and nm>0,'No mesh triangles')
    # Convert glTF (x,y,z) to Blender (x,-z,y), then restore project placement.
    bmin=np.asarray([lo[0],-hi[2],lo[1]])+anchor
    bmax=np.asarray([hi[0],-lo[2],hi[1]])+anchor
    color_drift=[]
    for mat in data.get('materials',[]):
        name=mat.get('name','')
        info=mat.get('pbrMetallicRoughness',{})
        actual=np.asarray(info.get('baseColorFactor',[1]*4))
        if colors and name in colors and 'baseColorTexture' not in info:
            if float(np.max(np.abs(actual-colors[name])))>.01:color_drift.append(name)
    motion=motion_glb(data,array,transform,anchor,source,clock or {},seen)
    return {'file':path.name,'bytes':size,'local_root_max_error_m':round(root_error,6),'pose_signature':pose_signature(node_boxes),'motion':motion,'textures':{'materials':len(mat_uv),'embedded_images':len(images),'unique_images':len(textures),
            'complete_pbr_sets':sorted(complete_sets),'incomplete_pbr_sets':sorted(incomplete_sets),'png_dimensions':sorted(sizes),
            **dict(uv_stats),'review_objects':sorted(unmapped)[:6]},'color_drift':color_drift,'sha256':sha256(content).hexdigest(),
            'mesh_nodes':nm,'triangles':nt,'materials':len(data.get('materials',[])),
            'roof_mesh_nodes':nr,'world_min':r3(bmin),'world_max':r3(bmax),
            **({'boarding_stairs':boarding_probe(stair_faces)} if stair_faces else {})}

def check_files(answer,folder):
    issues=[];results=[];details=[];ids={m['id'] for m in answer['modules']}
    files={p.stem:p for p in folder.glob('*.glb')}
    idx_path=folder.parent/'asset-index.json';idx_map={}
    if idx_path.exists():
        idx=json.loads(idx_path.read_text(encoding='utf-8'))['assets'];idx_map={m['id']:m for m in idx}
        if len(idx_map)!=len(idx) or set(idx_map)!=ids:issues.append('Asset index identifiers differ.')
    else:issues.append('No asset-index.json alongside assets folder')
    for m in answer['modules']:
        slug=m['id'];anchor=np.asarray(m['anchor'])
        if slug in idx_map:
            ix=idx_map[slug]
            if m['kind']=='prop' and ix.get('host_asset_id')!=m.get('host_asset_id'):issues.append(slug+' host differs from index')
            if m.get('member_objects',m['objects'])!=ix.get('objects'):issues.append(slug+' member object count differs from index')
            for key in ('kind','title','zone'):
                if ix[key]!=m[key]:issues.append(slug+' differs from index: '+key)
            if not np.allclose(anchor,ix['anchor_blender_m'],atol=.001):issues.append(slug+' index Blender anchor')
            if not np.allclose([anchor[0],anchor[2],-anchor[1]],ix['anchor_gltf_m'],atol=.001):issues.append(slug+' index glTF anchor')
        if slug not in files:continue
        try:
            result=verify_glb(files[slug],anchor,answer.get('pbr_base_colors_linear'),m.get('motion'),answer.get('animation_check'))
            if result['motion']['issues']:issues.append(slug+': '+str(result['motion']['issues']))
            if result['textures'].get('missing_uv',0):issues.append(slug+': textured primitive without UV')
            if result['textures'].get('constant_uv',0):details.append(slug+': constant UV '+str(result['textures']['constant_uv']))
            if result['textures']['incomplete_pbr_sets']:details.append(slug+': missing exported PBR channels: '+str(result['textures']['incomplete_pbr_sets']))
            if result['roof_mesh_nodes']!=m['roof_objects']:details.append(slug+': roof object count differs')
            if result['color_drift']:issues.append(slug+': base color drift '+str(result['color_drift']))
            change=max(abs(x-y) for x,y in zip(result['world_min']+result['world_max'],m['min']+m['max']))
            result['max_bounds_delta_m']=round(change,4)
            if change>.011:issues.append(slug+': geometry bounds differ >1.1 cm')
            if result['triangles']!=m['triangles']:details.append(slug+': triangle delta '+str(result['triangles']-m['triangles']))
            if result['mesh_nodes']!=m['objects']:details.append(slug+': mesh-node delta '+str(result['mesh_nodes']-m['objects']))
            sig=result.pop('pose_signature')
            if m.get('pose_signature'):
                p=m['pose_signature']
                if sig.get('named_nodes_sha256')!=p.get('named_nodes_sha256'):details.append(slug+': exported mesh names differ')
                else:
                    dr=float(np.max(np.abs(np.asarray(sig['signed_extrema_m'])-np.asarray(p['signed_extrema_m']))))
                    result['pose_moment_difference_m']=round(dr,6)
                    if dr>.004:details.append(slug+': inspect internal node transforms (signed extrema difference '+str(round(dr,5))+')')
            if not result['materials']:issues.append(slug+': no GLB materials')
            results.append(result)
        except Exception as e:issues.append(slug+': '+str(e))
    binary_ids=defaultdict(list)
    for result in results:binary_ids[result['sha256']].append(result['file'])
    report_path=folder.parent/'export-report.json'
    report_matches=0
    if report_path.exists():
        declared=json.loads(report_path.read_text(encoding='utf-8'))
        reported={q['id']:q for q in declared}
        if len(reported)!=len(declared) or set(reported)!=ids:
            issues.append('Export report contains missing, duplicate or stale module IDs.')
        for row in results:
            name=row['file'];key=Path(name).stem;rec=reported.get(key,{})
            if (rec.get('file')!='assets/'+name or rec.get('bytes')!=row['bytes'] or
                bool(rec.get('animated'))!=bool(row['motion']['validated_motion'])):
                issues.append('Export report path, byte count or motion flag mismatch: '+name)
            else:report_matches+=1
    elif answer.get('build_manifest',{}).get('complete_scope') and len(results)==len(ids):
        issues.append('Missing export report for complete release.')
    answer['glb_check']={
        'method':'Read GLB v2 headers, embedded buffers, accessors, index range, transformed geometry, scene graph, nominal color factors within 0.01 in linear RGB for named non-textured materials. Reapplied anchor and compared six extrema within 11 mm. Counts include all geometry instances; this is not a runtime frame-rate or material fidelity test.',
        'validated_moving_glbs':sum(r['motion']['validated_motion'] for r in results),
        'unique_complete_pbr_sets':sorted({n for r in results for n in r['textures']['complete_pbr_sets']}),
        'png_dimensions':sorted({s for r in results for s in r['textures']['png_dimensions']}),
        'matching_binary_files':groups(binary_ids),
        'local_root_max_error_m':max((r['local_root_max_error_m'] for r in results),default=None),
        'pose_check_method':'Six fixed name-hash sign projections of all per-object world bounds, scaled by sqrt(node count). Sensitive to displaced sub-parts; not per-vertex fidelity proof.',
        'pose_files_checked':sum('pose_moment_difference_m' in r for r in results),
        'max_pose_moment_difference_m':max((r['pose_moment_difference_m'] for r in results if 'pose_moment_difference_m' in r),default=None),
        'glbs_with_texture_images':sum(r['textures']['embedded_images']>0 for r in results),
        'witness_frame_checks':sum(r['motion'].get('samples',0) for r in results),
        'max_motion_support_delta_m':max((r['motion'].get('max_support_delta_m',0) for r in results),default=0),
        'decoded_files':len(results),'export_report_matches':report_matches,'missing':sorted(ids-set(files)),'unexpected':sorted(set(files)-ids),
        'errors':issues,'review':details,'total_bytes':sum(r['bytes'] for r in results),
        'total_triangles':sum(r['triangles'] for r in results),
        'max_bounds_delta_m':max((r['max_bounds_delta_m'] for r in results),default=None),
        'files':results}

def check_bundle(folder,reference=None):
    """Read-only post-pack verification, including independent temporary reassembly.
    Never invokes a script from the bundle, never extracts a ZIP, and never writes
    to the source or package. Supply --reference to verify byte-for-byte against out.
    """
    with tempfile.TemporaryDirectory(prefix='aurelune-bundle-qa-') as scratch:
        return _check_bundle(Path(folder),Path(reference) if reference else None,Path(scratch))

def _check_bundle(folder,reference,scratch):
    from pathlib import PurePosixPath
    from contextlib import nullcontext
    def read(p):return json.loads((folder/p).read_text(encoding='utf-8'))
    def safe(p):
        fp=PurePosixPath(p)
        return bool(fp.parts) and not fp.is_absolute() and '..' not in fp.parts and '\\' not in str(p) and ':' not in str(p)
    def local(p):
        if not safe(p):raise ValueError('Unsafe member path')
        q=folder/p
        if q.is_symlink() or folder.resolve() not in q.resolve().parents:raise ValueError('Unexpected path outside bundle: '+str(p))
        return q
    def logical(p):
        physical=local(p)
        return (scratch/p) if p in table else physical
    def same_bytes(f,g):
        with f.open('rb') as a,g.open('rb') as b:
            while True:
                x=a.read(1<<20);y=b.read(1<<20)
                if x!=y:return False
                if not x:return True
    def file_hash(z,member):
        h=sha256()
        ctx=(reference/member).open('rb') if reference else nullcontext()
        with z.open(member,'r') as f,ctx as orig:
            matched=True
            while b:=f.read(1<<20):
                h.update(b)
                if orig and orig.read(len(b))!=b:matched=False
            if orig:
                if not matched or orig.read(1):issues.append('GLB differs from source out: '+member)
                else:direct.append(member)
        return h.hexdigest()
    table=read('archive-parts.json') if (folder/'archive-parts.json').exists() else {}
    issues=[];parts=set();rebuilt=0;direct=[];verified_archives=0;stored_originals=[]
    for filename,desc in table.items():
        f=local(filename)
        dst=scratch/filename;dst.parent.mkdir(parents=True,exist_ok=True)
        h=sha256();size=0
        if not desc.get('parts'):raise ValueError('No parts listed for '+filename)
        with dst.open('xb') as out:
            for i,part in enumerate(desc['parts'],1):
                name=part['path']
                if name in parts or name!=filename+'.part%03d'%i:raise ValueError('Repeated or unordered part: '+name)
                parts.add(name)
                sub=sha256();n=0
                with local(name).open('rb') as src:
                    while block:=src.read(1<<20):
                        n+=len(block);sub.update(block);h.update(block);out.write(block)
                if n!=part['bytes'] or sub.hexdigest()!=part['sha256']:raise ValueError('Bad part length or digest: '+name)
                size+=n
        if size!=desc['bytes'] or h.hexdigest()!=desc['sha256'] or digestfile(dst)!=desc['sha256']:
            raise ValueError('Bad assembled size or digest: '+filename)
        if f.exists():
            stored_originals.append(filename)
            if not same_bytes(dst,f):issues.append('Existing local reconstruction differs: '+filename)
            if reference:issues.append('Original and parts both staged for delivery: '+filename)
        rebuilt+=size
    physical_parts={p.relative_to(folder).as_posix() for p in folder.rglob('*.part*') if re.search(r'\.part\d+$',p.name)}
    if physical_parts!=parts:issues.append('Missing or excess part files: '+str(sorted(physical_parts^parts)))
    if table and not local('reassemble.py').is_file():issues.append('No reconstruction tool included.')
    a=read('audit.json');ix=read('asset-index.json')['assets']
    modules={m['id']:m for m in a['modules']}
    files={m['file']:m for m in a.get('glb_check',{}).get('files',())}
    listing={m['id']:m for m in ix}
    if set(listing)!=set(modules) or len(ix)!=len(modules):issues.append('Bundle IDs differ from source audit.')
    if set(files)!={s+'.glb' for s in modules}:issues.append('Incomplete GLB scan in audit.json')
    if not safe(a['source']) or a['source_sha256']!=digestfile(logical(a['source'])):issues.append('Master differs from audit.json')
    identity=None
    if ('build_manifest' in a or (folder/'build-manifest.json').exists() or
        (reference and (reference/'build-manifest.json').exists()) or
        (a.get('schema')=='lythomere.park-audit.3' and (folder/'source'/'build_park.py').is_file())):
        mx=local('build-manifest.json')
        digest=a.get('build_manifest',{}).get('sha256')
        if not digest:issues.append('No build input snapshot hash bound to source audit.')
        if (folder/'source').is_symlink():raise ValueError('Unexpected source folder redirect.')
        identity=manifest_check(mx,folder/'source',a['source_sha256'],a['blender'],True,digest)
        issues.extend(identity['errors'])
        if reference:
            live=reference/'build-manifest.json'
            if not mx.is_file() or not live.is_file() or not same_bytes(mx,live):
                issues.append('Staged release manifest differs from original build output.')
    if reference:
        if not same_bytes(logical(a['source']),reference/a['source']):issues.append('Master differs from source out.')
        else:direct.append(a['source'])
        if (reference/'audit.json').exists() and not same_bytes(folder/'audit.json',reference/'audit.json'):issues.append('Pack contains a stale source audit.')
    if a['structural_errors'] or a.get('glb_check',{}).get('errors'):issues.append('Unresolved structural or GLB issues in audit.json')
    archives=defaultdict(list)
    for s,m in listing.items():
        if not all(safe(m.get(k,'')) and m.get(k,'') for k in ('pack','glb')):
            issues.append('Unsafe or absent packed path: '+s);continue
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',s) or m['glb']!='assets/'+s+'.glb':
            issues.append('Non-canonical asset member: '+s)
        archives[m['pack']].append(s)
    checked=Counter();total=0
    for pack,indices in sorted(archives.items()):
        if reference:
            original=reference/PurePosixPath(pack).name
            if not same_bytes(logical(pack),original):issues.append('Packed archive differs from source out: '+pack)
            else:verified_archives+=1
        with zipfile.ZipFile(logical(pack)) as z:
            if len(z.namelist())!=len(set(z.namelist())) or not all(map(safe,z.namelist())):issues.append('Non-unique or unsafe ZIP member: '+pack)
            inner=json.loads(z.read('asset-index.json'))['assets'];rows={m['id']:m for m in inner}
            if set(rows)!=set(indices) or len(inner)!=len(indices):issues.append('Zone index differs: '+pack)
            if {n for n in z.namelist() if n.lower().endswith('.glb')}!={listing[s]['glb'] for s in indices}:issues.append('Unlisted or missing GLB: '+pack)
            for s in indices:
                m=listing[s];name=m['glb'];report=files.get(PurePosixPath(name).name,{})
                size=z.getinfo(name).file_size;total+=size;checked[s]+=1
                h=file_hash(z,name)
                if (h!=report.get('sha256') or h!=m.get('sha256') or size!=report.get('bytes') or size!=m.get('bytes')):
                    issues.append('Binary mismatch: '+s)
                if s in modules:
                    src=modules[s]
                    if (any(m[k]!=src[k] for k in ('kind','zone','title')) or
                        not np.allclose(src['anchor'],m['anchor_blender_m'],atol=.001,rtol=0)):
                        issues.append('Bundle metadata differs from audit: '+s)
                    if src.get('host_asset_id')!=m.get('host_asset_id'):issues.append('Prop host link differs from audit: '+s)
                    if not np.allclose([src['anchor'][0],src['anchor'][2],-src['anchor'][1]],m['anchor_gltf_m'],atol=.001,rtol=0):
                        issues.append('Packed glTF anchor differs from source: '+s)
                    if 'world_bounds_blender_m' in m or 'local_bounds_gltf_m' in m:
                        low,high=np.asarray(src['min']),np.asarray(src['max'])
                        ax,ay,az=m['anchor_blender_m']
                        bbox=[[low[0]-ax,low[2]-az,ay-high[1]],[high[0]-ax,high[2]-az,ay-low[1]]]
                        if not np.allclose(m['world_bounds_blender_m'],[low,high],atol=.001,rtol=0):
                            issues.append('Packed world bounds differ: '+s)
                        if not np.allclose(m['local_bounds_gltf_m'],bbox,atol=.001,rtol=0):
                            issues.append('Packed local bounds differ: '+s)
                        if m.get('evaluated_triangles')!=src['triangles']:issues.append('Packed evaluated triangle count differs: '+s)
                for key in ('glb','kind','zone','title','anchor_blender_m','anchor_gltf_m','bytes','sha256',
                            'host_asset_id','prop_type','prop_category','mount','roof_objects','animated_objects',
                            'bearing_deg','camera_xyz','look_at','lens_mm','motion_notes','placement',
                            'local_bounds_gltf_m','world_bounds_blender_m','evaluated_triangles'):
                    if rows.get(s,{}).get(key)!=m.get(key):issues.append('Zone manifest mismatch: '+s+' / '+key)
    if set(checked)!=set(modules) or any(n!=1 for n in checked.values()):issues.append('Not all modules packed exactly once.')
    tex_count=0
    tex=logical('source/textures.zip')
    if tex.exists():
        with zipfile.ZipFile(tex) as z:
            if z.testzip() or not all(map(safe,z.namelist())):issues.append('Source texture ZIP integrity')
            maps=json.loads(z.read('textures/texture-index.json'))
            for entry in maps.values():
                for slot in ('base','roughness','normal'):
                    for tier in ('textures','textures_runtime'):
                        with z.open(tier+'/'+entry[slot]) as f:
                            if f.read(8)!=b'\x89PNG\r\n\x1a\n':issues.append('Unexpected texture signature: '+entry[slot])
                        tex_count+=1
    elif a.get('source_textures',{}).get('packed_maps'):issues.append('Missing source textures.zip; verify alternate rebuild source.')
    # Only compare source files if a full original build tree is provided.
    source_matches=0
    if reference and (reference.parent/'build_park.py').is_file():
        wanted={'build_park.py','render_park.py','export_assets.py','audit_park.py','surface_materials.py',
                'texture_kit.py','render_catalog.py','catalog_plates.py','render_motion.py','assemble_glb_scene.py','site_map.py',
                'run_export_batches.py','run_catalog_batches.py','run_render_batch.py','extract_assets.py'}
        for original in sorted(reference.parent.glob('*.py')):
            if not (original.name in wanted or original.name.startswith(('zone_','park_','motion_')) or
                    original.name.endswith('_detail.py')):continue
            included=logical('source/'+original.name)
            if not included.is_file() or not same_bytes(original,included):
                issues.append('Missing or mismatched build source: '+original.name)
            else:source_matches+=1
        if (reference.parent/'textures.zip').exists() and not same_bytes(reference.parent/'textures.zip',tex):
            issues.append('Packed source texture archive differs from release source.')
        if (reference.parent/'render_presets.json').exists() and not same_bytes(reference.parent/'render_presets.json',local('source/render_presets.json')):
            issues.append('Packed render settings differ from release source.')
        for name in ('audit-report.md','export-report.json'):
            if (reference/name).exists() and (not local(name).is_file() or not same_bytes(reference/name,local(name))):
                issues.append('Missing or stale final report: '+name)
    if (folder/'asset.json').exists():
        meta=read('asset.json')
        if not safe(meta.get('preview','')) or not local(meta['preview']).is_file():
            issues.append('Missing release preview.')
        if meta.get('asset_count')!=len(modules):issues.append('Release asset count differs from audit.')
        if local('README.md').exists():
            for target in re.findall(r'\]\(([^)]+)\)',local('README.md').read_text(encoding='utf-8')):
                if target.startswith(('https://','http://','#')):continue
                target=target.partition('#')[0]
                if not safe(target) or not local(target).is_file():
                    issues.append('Missing local README target: '+target)
        for label,key in meta.get('files',{}).items():
            if isinstance(key,str) and (not safe(key) or not (folder/key).is_file()):issues.append('Unresolved manifest member: '+label)
    return {'zone_packages':len(archives),'verified_glb_members':len(checked),'glb_bytes':total,
            'rebuild_maps':tex_count,'build_source_matches':source_matches,'build_manifest_check':identity,
            'split_files':len(table),'parts_checked':len(parts),'temporary_assembly_bytes':rebuilt,
            'also_present_as_whole':stored_originals,'reference_out_checked':bool(reference),
            'direct_master_match':a['source'] in direct,'direct_zone_zip_matches':verified_archives,
            'direct_glb_matches':sum(item.endswith('.glb') for item in direct),'errors':issues}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path)
    ap.add_argument('--bundle',type=Path,help='Check packaged ZIPs and split archives; temp-only reconstruction, no writes in the package')
    ap.add_argument('--reference',type=Path,help='With --bundle: compare directly against original out/ bytes and reject duplicate staged full archives')
    ap.add_argument('--from-json',type=Path,help='Reuse source scan, only evaluate exported GLBs')
    ap.add_argument('--source-tree',type=Path,default=Path(__file__).resolve().parent,
                    help='Exact source snapshot used to build the master (defaults to the audit script folder)')
    ap.add_argument('--assets',type=Path,help='Directory of separate GLB modules')
    ap.add_argument('--partial',action='store_true',help='Allow subset .blend and skip district handoff checks')
    ap.add_argument('--skip-overlap',action='store_true')
    opt=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    if opt.bundle:
        report=check_bundle(opt.bundle,opt.reference)
        print(json.dumps(report,indent=2,ensure_ascii=False),flush=True)
        if report['errors']:raise RuntimeError('Post-package verification failed')
        return
    if not opt.out:ap.error('Supply --out, or use --bundle to validate an existing package.')
    if opt.from_json:answer=json.loads(opt.from_json.read_text(encoding='utf-8'))
    else:answer=run_blender(opt)
    if opt.assets:
        source_path=opt.assets.parent/answer['source']
        if source_path.exists() and answer.get('source_sha256')!=digestfile(source_path):
            raise ValueError('Master changed after source scan. Please rerun on the current .blend.')
        if answer.get('build_manifest'):
            identity=manifest_check(opt.assets.parent/'build-manifest.json',opt.source_tree,
                        answer['source_sha256'],answer['blender'],answer['build_manifest']['complete_scope'],
                        answer['build_manifest']['sha256'])
            if identity['errors']:raise ValueError('; '.join(identity['errors']))
        check_files(answer,opt.assets)

    opt.out.write_text(json.dumps(answer,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print('AUDIT saved',opt.out,flush=True)
    print('AUDIT source issues:',answer['structural_errors'],answer['review_notes'][:5],flush=True)
    if opt.assets:
        print('AUDIT GLBs:',{k:v for k,v in answer['glb_check'].items() if k!='files'},flush=True)

if __name__=='__main__':main()
