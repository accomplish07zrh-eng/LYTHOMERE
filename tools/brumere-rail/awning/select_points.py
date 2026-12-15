"""Resolve material, position, split normal and incident GLB triangle before editing."""
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
import json
import hashlib
import math
from .art import need, triangle_index, rows, directions, unit, sub, dot, cross, f32
from .workspace import artwork, load, save, table, source, MANIFEST

# Known semantic layers in the opaque lookup table. The slot is validated against the loaded LUT.
SLOTS = {'iron':(8,79),'zinc':(9,84),'paint':(22,62),'brass':(31,82),'wood':(37,61),'timber':(36,60)}
TOL = .00025


def grid_for(refs):
    grid = defaultdict(list)
    for j,r in enumerate(refs):
        for state in ('old','new'):
            cells = [{math.floor((v-d)*1000) for d in (TOL,-TOL)} for v in r[state]]
            for group in product(*cells):
                grid[group].append((j,state))
    return grid


def near(row, grid, refs):
    p,n,t,uv = row[1:4],row[4:7],row[7:11],row[11:13]
    tags = grid.get(tuple(math.floor(x*1000) for x in p),())
    possible = []
    for j, state in tags:
        r = refs[j]
        if math.dist(p,r[state]) > TOL:
            continue
        slot = SLOTS['timber' if r['material']=='wood' and r['lot']==21 else r['material']][0]
        if uv != [slot,0] or math.dist(n,r['n0' if state=='old' else 'n1']) > .00065:
            continue
        possible.append((j,state))
    need(possible and len({s for _,s in possible})==1, f'unmatched or mixed GLB point {row[0]} at {p}, slot {uv}')
    candidates = {j for j,_ in possible}
    state = possible[0][1]
    need(len({(refs[j]['action'],refs[j]['old'],refs[j]['new']) for j in candidates})==1,
         'conflicting seam edits')
    need(abs(math.hypot(*n)-1)<1e-5 and abs(math.hypot(*t[:3])-1)<1e-5 and abs(t[3])==1 and abs(dot(n,t))<.001,
         'invalid input tangent frame')
    if state == 'new':
        need(tuple(p)==f32(refs[possible[0][0]]['new']), 'partially transformed input')
    return candidates, state


def resolve_faces(tris, candidates, refs, adj):
    resolved = {}
    triangles = {}
    other_max = 0.
    for tri in tris:
        ids = tri[1:4]
        k = next(k for k,i in enumerate(ids) if i in candidates)
        anchor = ids[k]
        options = []
        for j in candidates[anchor]:
            for tri_id, vertices, positions in adj[j]:
                fixed = 0.
                for h in range(3):
                    corner = (k+h)%3
                    i = ids[corner]
                    if i in candidates:
                        if vertices[h] not in candidates[i]:
                            break
                    else:
                        # The unmoved edge exists only on a shortened eave.
                        xyz = tri[4+corner*3:7+corner*3]
                        fixed = max(fixed, math.dist(xyz,positions[h]))
                        if vertices[h] is not None or fixed>TOL or not refs[j]['action'].endswith('/eave_front'):
                            break
                else:
                    options.append((tri_id, vertices, fixed))
        need(len(options)==1, f'GLB triangle correspondence failed {tri[:4]} / {options} / {refs[min(candidates[anchor])]["action"]}')
        face, verts, err = options[0]
        other_max = max(other_max,err)
        actions = set()
        for h,j in enumerate(verts):
            if j is None:
                continue
            i = ids[(k+h)%3]
            need(resolved.setdefault(i,j)==j, 'merged seam or contradictory face')
            actions.add(refs[j]['action'])
        need(len(actions)==1, 'mixed action on triangle')
        triangles[tri[0]] = (face, actions.pop())
    need(set(resolved)==set(candidates) and len(set(resolved.values()))==len(resolved),'duplicate or missing corner')
    return resolved, triangles, other_max


def measure_faces(tris, moves):
    out = []
    for tri in tris:
        src = [tri[x:x+3] for x in (4,7,10)]
        dst = [moves[i]['p'] if i in moves else src[k] for k,i in enumerate(tri[1:4])]
        def area(a,b,c):
            return cross(sub(b,a),sub(c,a))
        prev, cur = area(*src), area(*dst)
        a,b = math.hypot(*prev)/2,math.hypot(*cur)/2
        need(min(a,b)>1e-12, 'degenerate triangle')
        cosine = dot(unit(prev),unit(cur))
        need(cosine>0, 'flipped triangle')
        out.append((a,b,cosine))
    return out

def make_plan(run, d, scan, emit=True):
    refs,frames,versions = artwork(d)
    art = Path(d['art'])
    adj = triangle_index(art,refs)
    if not emit:
        need(load(run/'evidence/frames.json')==json.loads(json.dumps(frames)), 'changed frames')
        table(run/'evidence/inputs.csv',d['inputs'],check=True)
        original = rows(run/'evidence/art.csv')
        need(len(original)==len(versions) and all(row['file']==v['file'] and row['target_sha256']==v['target_sha256']
             and int(row['placement'])==v['placement'] and int(row['rows'])==v['rows'] for row,v in zip(original,versions)),
             'changed GLB evidence')
    grid = grid_for(refs)
    lut = load(source(d,MANIFEST))['luts']['opaque']['c1']
    for material,(slot,semantic) in SLOTS.items():
        need(lut[slot][0]==semantic, 'opaque layer changed '+material)
    tiles = {r['file']:r for r in d['tiles']}
    need(scan['mode']=='scan' and scan['display']=='headless' and len(scan['files'])==len(tiles)
         and {r['file'] for r in scan['files']}==set(tiles), 'incomplete static scan')
    seen,counts = [set() for _ in range(4)], Counter()
    out,inventory,triangles,slots = [],[],[],Counter()
    for record in scan['files']:
        name = record['file']
        tile = tiles[name]
        lod = tile['level']
        for surf in record['surfaces']:
            si = surf['si']
            inventory.append(dict(file=name, level=lod, surface=si, vertices=surf['n'], indices=surf['indices'],
                                  vertex_hash=surf['hash'], matched=surf['hits']))
            need(surf['hits']==len(surf.get('rows',())), 'scan count '+name)
            if not surf['hits']:
                continue
            need(si==0 and tile['families'][si]=='opaque' and tile['key'].startswith('tile_'), 'family '+name)
            protected = set()
            rail = d['rail'].get(name[:-4])
            if rail:
                need(rail[:2]==[surf['hash'],surf['n']] and len(rail[2])==8,'stale base rail table '+name)
                protected = {i for group in rail[2] for i in group}
                need(all(0<=i<surf['n'] for i in protected),'invalid rail index')
            selected = {}
            states = set()
            for v in surf['rows']:
                need(v[0] not in selected and v[0] not in protected, 'duplicate or rail hit '+name)
                selected[v[0]],state = near(v,grid,refs)
                states.add(state)
            need(len(states)==1,'partially updated surface '+name)
            state = states.pop()
            mapping, faces, fixed = resolve_faces(surf['triangles'],selected,refs,adj)
            edits = {}
            for v in surf['rows']:
                i = v[0]
                j = mapping[i]
                need(j not in seen[lod], 'duplicate art reference within LOD')
                seen[lod].add(j)
                r = refs[j]
                counts[(name,si,r['lot'],r['material'])] += 1
                slots[(lod,r['lot'],r['material'],int(v[11]))] += 1
                frame = r['frame']
                n,t = v[4:7],v[7:11]
                # Use the exact, unquantized source normal, with the current baked tangent.
                # The input normal also has to agree after applying the full derivative.
                if frame['rotate'] and state=='old':
                    nn,tt = directions(frame['A'],frame['normal'],r['n0'],t)
                    raw_n,_ = directions(frame['A'],frame['normal'],n,t)
                    need(math.dist(nn,r['n1'])<2e-7 and math.dist(raw_n,nn)<.0005,'transformed normals disagree')
                else:
                    nn,tt = n,t
                q = f32(r['new'])
                need(state=='new' or tuple(v[1:4])!=q, 'unexpected stationary vertex')
                edits[i] = dict(i=i, ref=j, p=list(q), spin=frame['rotate'], n=list(nn), t=list(tt))
            metrics = measure_faces(surf['triangles'],edits)
            for f,(before,after,cos) in zip(surf['triangles'],metrics):
                face,action = faces[f[0]]
                anchor = refs[mapping[next(i for i in f[1:4] if i in mapping)]]
                triangles.append(dict(file=name,surface=si,triangle=f[0],action=action,mesh=anchor['mesh'],
                                      primitive=anchor['prim'],glb_triangle=face,old_area_m2=before,new_area_m2=after,
                                      cosine=cos,area_ratio=after/before))
            out.append(dict(file=name, si=si, state=state, hash=surf['hash'], n=surf['n'], protected=len(protected),
                            level=lod, fixed_max=fixed, triangles=len(metrics), moves=list(edits.values())))
    # Lock the per-file, per-surface, lot and material counts without shipping a point map.
    tally = sorted((*key, value) for key, value in counts.items())
    digest = hashlib.sha256(json.dumps(tally, separators=(',', ':')).encode()).hexdigest()
    need(digest == '4dbc7c11dadd6b697f4b2c16e40d8f2f59a3a98bd47ece51c303affd26e2fbfe', 'surface, lot or material count mismatch')
    need([len(v) for v in seen]==[1388,980,500,168] and len(out)==27 and len(triangles)==1582,'LOD coverage')
    need(len({r['file'] for r in out})==len(out), 'unexpected multi-surface')
    if emit:
        save(run/'plan.json',out)
    table(run/'evidence/scanned.csv',inventory,check=not emit)
    table(run/'evidence/triangles.csv',triangles,check=not emit)
    table(run/'evidence/slots.csv',[dict(level=k[0],lot=k[1],material=k[2],opaque_slot=k[3],count=v) for k,v in sorted(slots.items())],check=not emit)
    if emit:
        print('Selected',len(out),'surfaces,',sum(counts.values()),'vertices,',len(triangles),'uniquely matched GLB triangles.')
        print('Base state',dict(Counter(r['state'] for r in out)),'rail protected',sum(r['protected'] for r in out))
        print('Minimum area m2',min(t['new_area_m2']for t in triangles),'minimum orientation cosine',min(t['cosine']for t in triangles))
    return out,refs,triangles
