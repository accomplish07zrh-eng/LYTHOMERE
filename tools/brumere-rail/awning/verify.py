"""Rebuild the selection without trusting the edit plan. Audit a second Godot process's disk reads."""
import json
import math
import struct
from pathlib import Path

from .art import need, sha, dot, triangle_index, f32, mul, unit, sub, cross
from .metadata import patch_metadata
from .select_points import make_plan, grid_for, near, resolve_faces
from .workspace import MANIFEST, RAIL, frozen, load, save, source, table


def disk_chunks(path):
    data = path.read_bytes()
    magic,codec,block,size = struct.unpack_from('<4sIII',data)
    need((magic,codec,block)==(b'RSCC',2,4096) and data[-4:]==magic,'unexpected resource format')
    count = size//block+1
    offset = 16+4*count
    view = memoryview(data)
    chunks = []
    for (length,) in struct.iter_unpack('<I',view[16:offset]):
        chunks.append(view[offset:offset+length])
        offset += length
    need(offset+4==len(data),'bad resource length table')
    return size,chunks


def verify_chunks(src, target, proof, entry):
    size,old = disk_chunks(src)
    new_size,new = disk_chunks(target)
    need(size==new_size==proof['uncompressed'] and len(old)==len(new)==proof['blocks'], 'raw layout changed')
    touched = [i for i,(a,b) in enumerate(zip(old,new)) if a!=b]
    need(proof['touched']==touched and proof['verified_bytes']==20*entry['n'],'unlisted block change')
    allowed=set()
    if entry['state']=='old':
        for m in entry['moves']:
            pos = proof['vertex_offset'] + m['i']*12
            allowed.update((pos//4096,(pos+11)//4096))
            if m['spin']:
                rot = proof['vertex_offset'] + 12*entry['n'] + 8*m['i']
                allowed.update((rot//4096,(rot+7)//4096))
    need(set(touched)<=allowed and bool(touched)==bool(allowed),'changed block outside declared edits')
    return touched


def check_file(run, d, tile, old, disk, entry, refs, grid, adj, manifest, vertices, surfaces):
    file = tile['file']
    lod = entry['level']
    si = entry['si']
    name = 'baked/'+file
    skip = entry['state']=='new'
    path = source(d,name) if skip else run/'stage'/name
    need(file==old['file']==disk['file']==entry['file'] and disk['state']==entry['state'], 'file order')
    touched = verify_chunks(source(d,name),path,disk['blocks'],entry)
    need(sha(path)==disk['sha'] and path.stat().st_size==disk['size'],file+' stale verification')
    need((tile['sha']==disk['sha'])==skip,'unexpected whole-file SHA '+file)
    need(disk['protected']==entry['protected'] and disk['old_hash']==entry['hash'],file+' rail precondition')
    need(len(disk['surfaces'])==len(old['surfaces']) and disk['box']==disk['prior_box']==old['aabb'],file+' bounds')
    need(sum(z['indices'] for z in disk['surfaces'])==3*manifest[tile['key']][f'lod{lod}_tris'],file+' triangle count')
    for prev,current in zip(old['surfaces'],disk['surfaces']):
        changed = current['si']==si and not skip
        need((current['si'],current['vertices'],current['indices'])==(prev['si'],prev['n'],prev['indices']),file+' layout')
        need(current['aabb_before']==current['aabb_after']==prev['bounds'],file+' surface bounds')
        need((current['vertex_after']!=current['vertex_before'])==changed,file+' unrelated vertex buffer')
        surfaces.append(dict(file=file,level=lod,si=prev['si'],matched=prev['hits'],format=prev['format'],
                            vertices=prev['n'],indices=prev['indices'],vertex_before=current['vertex_before'],
                            vertex_after=current['vertex_after'],unchanged_attributes=current['attributes'],
                            unchanged_index=current['index_data'],unchanged_bounds=json.dumps(prev['bounds'])))
    fresh = disk['rows']
    candidates = {}
    for row in fresh:
        candidates[row[0]],state = near(row,grid,refs)
        need(state=='new','old position remains')
    mapping,faces,_ = resolve_faces(disk['triangles'],candidates,refs,adj)
    need(mapping=={m['i']:m['ref'] for m in entry['moves']},file+' GLB corner identity')
    src = old['surfaces'][si]
    need(len(fresh)==len(src['rows'])==len(entry['moves'])==disk['count'],file+' edit count')
    need(len(disk['triangles'])==len(src['triangles'])==len(faces),file+' touched triangles')
    need(disk['spin']==sum(m['spin'] for m in entry['moves']) and disk['direction_records_changed']==(0 if skip else disk['spin']),file+' direction count')
    vmap = {row[0]:row for row in fresh}
    metrics = []
    for a,b in zip(src['triangles'],disk['triangles']):
        need(a[:4]==b[:4],file+' triangle indices')
        p = [a[i:i+3] for i in (4,7,10)]
        q = [b[i:i+3] for i in (4,7,10)]
        for k,i in enumerate(a[1:4]):
            need(q[k]==(vmap[i][1:4] if i in vmap else p[k]),file+' triangle coordinates')
        v = cross(sub(p[1],p[0]),sub(p[2],p[0]))
        w = cross(sub(q[1],q[0]),sub(q[2],q[0]))
        area = math.hypot(*w)*.5
        cosine = dot(unit(v),unit(w))
        need(area>1e-12 and cosine>0,file+' degenerate or reversed')
        metrics.append((area,cosine))
    for oldrow,row,m in zip(src['rows'],fresh,entry['moves']):
        i = m['i']
        r = refs[m['ref']]
        p0,n0,t0 = oldrow[1:4],oldrow[4:7],oldrow[7:11]
        p,n,t = row[1:4],row[4:7],row[7:11]
        need(i==oldrow[0]==row[0] and oldrow[11:]==row[11:] and t0[3]==t[3],file+' identity or W')
        need(tuple(p)==f32(r['new']),file+' non-exact world position')
        pe,ne = math.dist(p,r['new']),math.dist(n,r['n1'])
        nd,td = math.dist(n,m['n']),math.dist(t,m['t'])
        ortho = abs(dot(n,t))
        need(nd<.00025 and td<.00035 and ne<.0005 and ortho<.00035,file+' frame error')
        frame = r['frame']
        if not skip and m['spin']:
            # Independent dual check. For a correct inverse transpose, A^T*n1 points along n0.
            back = unit(mul(tuple(zip(*frame['A'])),n))
            need(math.dist(back,n0)<.00065,file+' normal did not transform covariantly')
            geometric = unit(mul(frame['A'],t0[:3]))
            need(math.dist(geometric,t[:3])<.0007,file+' tangent orientation')
        else:
            need(n==n0 and t==t0,file+' translation changed direction')
        for k in range(3):
            lo = src['bounds'][k]
            hi = lo + src['bounds'][k+3]
            need(lo-.00001<=p[k]<=hi+.00001,file+' vertex outside surface bounds')
        vertices.append(dict(file=file,level=lod,surface=si,index=i,slot=int(row[11]),lot=r['lot'],material=r['material'],
                         action=r['action'],node=r['node'],mesh=r['mesh'],primitive=r['prim'],glb_vertex=r['vertex'],
                         spin=int(m['spin']),x=p[0],y=p[1],z=p[2],old_glb_error_mm=math.dist(p0,r[entry['state']])*1000,
                         target_glb_error_mm=pe*1000,normal_error=ne,normal_pack_error=nd,tangent_pack_error=td,
                         abs_dot_nt=ortho,tangent_w=t[3]))
    return dict(file=file,level=lod,surface=si,family='opaque',state=entry['state'],count=len(fresh),spun=disk['spin'],
                surface_vertices=entry['n'],surface_count=len(disk['surfaces']),protected=disk['protected'],triangles=len(metrics),
                min_area_m2=min(x[0] for x in metrics),min_orientation_cos=min(x[1] for x in metrics),
                bytes_before=tile['size'],bytes_after=disk['size'],sha_before=tile['sha'],sha_after=disk['sha'],
                blocks=disk['blocks']['blocks'], changed_blocks=len(touched), block_ids=' '.join(map(str,touched)),
                hash_before=disk['old_hash'],hash_after=disk['hash'],bounds_changed=False)


def verify(run, emit):
    d = load(run/'job.json')
    frozen(d)
    scan,commit,readback = (load(run/(key+'.json')) for key in ('scan','apply','audit'))
    need(commit['mode']=='apply' and readback['mode']=='audit' and commit['engine']==readback['engine']==scan['engine']
         and commit['display']==readback['display']=='headless','mismatched Godot runs')
    plan,refs,triangles = make_plan(run,d,scan,emit=False)
    need(plan==load(run/'plan.json'),'edit plan was modified')
    need(len(plan)==len(readback['files'])==len(commit['files'])==27,'missing files')
    grid = grid_for(refs)
    adj = triangle_index(Path(d['art']),refs)
    tiles = {t['file']:t for t in d['tiles']}
    inputs = {t['file']:t for t in scan['files']}
    manifest = {t['key']:t for t in load(source(d,MANIFEST))['tiles']}
    vertices,surfaces,batches = [],[],[]
    for entry,applied,final in zip(plan,commit['files'],readback['files']):
        need({k:v for k,v in final.items() if k not in ('rows','triangles')}==applied,'disk changed after first readback')
        name = entry['file']
        batches.append(check_file(run,d,tiles[name],inputs[name],final,entry,refs,grid,adj,manifest,vertices,surfaces))
    need([sum(x['level']==level for x in vertices) for level in range(4)]==[1388,980,500,168],'vertex totals')
    need(len(surfaces)==readback['surfaces']==commit['surfaces'] and sum(x['spin'] for x in vertices)==1568, 'surface or frame inventory')
    before_manifest,before_rail = [source(d,k).read_bytes() for k in (MANIFEST,RAIL)]
    manifest_data,rail_data,meta = patch_metadata(before_manifest,before_rail,batches)
    files = ['baked/'+r['file'] for r in batches if r['state']=='old']
    for name,old,new in [(MANIFEST,before_manifest,manifest_data),(RAIL,before_rail,rail_data)]:
        if old==new:
            continue
        if emit:
            save(run/'stage'/name,new)
        need((run/'stage'/name).read_bytes()==new,'sidecar mismatch '+name)
        files.append(name)
    need(set(files)=={p.relative_to(run/'stage').as_posix() for p in (run/'stage').rglob('*') if p.is_file()},'unexpected install files')
    installs = [dict(path=name, before_sha256=sha(source(d,name)), after_sha256=sha(run/'stage'/name),
                     before_bytes=source(d,name).stat().st_size, after_bytes=(run/'stage'/name).stat().st_size) for name in sorted(files)]
    res_bytes = sum(x['size'] for x in d['inputs'] if x['path'].endswith('.res'))
    meta.update(actual_res_bytes_before=res_bytes, actual_res_bytes_after=res_bytes+meta['delta'],
                existing_total_difference=res_bytes-meta['total_before'])
    summary = dict(engine=scan['engine'],headless=True, static_files=len(scan['files']),static_surfaces=scan['surfaces'],
        scanned_vertices=scan['vertices'],selected_batches=len(batches),changed_batches=sum(r['state']=='old' for r in batches),
        readback_surfaces=len(surfaces),matched_vertices=len(vertices),written_vertices=sum(x['count'] for x in batches if x['state']=='old'),
        written_frames=sum(x['spun'] for x in batches if x['state']=='old'),
        lod=[dict(level=k,files=sum(r['level']==k for r in batches),vertices=sum(r['level']==k for r in vertices),
                  direction_vertices=sum(r['spin'] for r in vertices if r['level']==k),triangles=sum(r['triangles'] for r in batches if r['level']==k)) for k in range(4)],
        compressed_blocks=sum(x['blocks'] for x in batches),reencoded_blocks=sum(x['changed_blocks'] for x in batches),
        changed_attributes=0, changed_indices=0,changed_tangent_w=0,unplanned_bytes=0, protected_rail_vertices=sum(x['protected'] for x in batches),
        matched_triangles=len(triangles),degenerate=0,reversed=0,min_area_m2=min(x['min_area_m2'] for x in batches),
        min_orientation_cos=min(x['min_orientation_cos'] for x in batches),
        max_errors={k:max(x[k] for x in vertices) for k in ('old_glb_error_mm','target_glb_error_mm','normal_error','normal_pack_error','tangent_pack_error','abs_dot_nt')},
        manifest_delta=meta['delta'],rail_updates=len(meta['rail_hashes']),candidates=len(installs),
        candidate_res_bytes=sum(r['after_bytes']for r in installs if r['path'].endswith('.res')))
    frozen(d)
    for name,data in [('vertices',vertices),('surfaces',surfaces),('batches',batches)]:
        table(run/f'evidence/{name}.csv',data,check=not emit)
    if emit:
        save(run/'evidence/metadata.json',meta)
        save(run/'evidence/summary.json',summary)
        save(run/'install.json',installs)
    else:
        need(load(run/'install.json')==installs and load(run/'evidence/metadata.json')==meta
             and load(run/'evidence/summary.json')==summary,'evidence mismatch')
    print('PASS',json.dumps(summary,separators=(',',':')))
    return summary
