extends SceneTree
# Isolated Godot 4.7.2 worker. Absolute source paths are always read-only.
const Packed = preload("res://packed.gd")
var workdir: String
var job: Dictionary
var grid := {}
var failure := ""
var result := []
var seen_vertices := 0
var seen_surfaces := 0
var hits := 0

func fail(message: String) -> bool:
    failure = message
    return false

func vec(a) -> Vector3:
    return Vector3(a[0], a[1], a[2])

func bounds(box: AABB) -> Array:
    return [box.position.x,box.position.y,box.position.z,box.size.x,box.size.y,box.size.z]

func digest(b: PackedByteArray) -> String:
    var ctx := HashingContext.new()
    ctx.start(HashingContext.HASH_SHA256)
    ctx.update(b)
    return ctx.finish().hex_encode()

func read_mesh(path: String) -> ArrayMesh:
    return ResourceLoader.load(path, "ArrayMesh", ResourceLoader.CACHE_MODE_IGNORE) as ArrayMesh

func _init():
    var args := OS.get_cmdline_user_args()
    if args.size()!=2 or DisplayServer.get_name()!="headless" or Engine.get_version_info().hex!=0x040702:
        printerr("Use Godot 4.7.2 headless with mode and run name")
        quit(2)
        return
    var mode = args[0]
    var key = args[1]
    if not key.replace("-","_").is_valid_ascii_identifier() and not ("id_"+key.replace("-","_")).is_valid_ascii_identifier():
        quit(2)
        return
    workdir = ProjectSettings.globalize_path("res://").path_join("../runs/"+key+"/").simplify_path()+"/"
    job = JSON.parse_string(FileAccess.get_file_as_string(workdir+"job.json"))
    var good := false
    if mode=="scan":
        good = scan()
    elif mode=="apply" or mode=="audit":
        good = process_plan(mode)
    if not good:
        printerr("FAIL ",mode," ",failure)
        quit(1)
        return
    var out := FileAccess.open(workdir+mode+".json",FileAccess.WRITE)
    if not out:
        quit(1)
        return
    var info = {"mode":mode,"engine":Engine.get_version_info().string,"display":DisplayServer.get_name(),
        "vertices":seen_vertices,"surfaces":seen_surfaces,"hits":hits,"files":result}
    out.store_string(JSON.stringify(info,"",false,true))
    out.close()
    print("PASS ",mode," files=",result.size()," surfaces=",seen_surfaces," vertices=",seen_vertices," hits=",hits," peak_engine_bytes=",OS.get_static_memory_peak_usage())
    quit(0)

func scan() -> bool:
    # Include neighbouring cells for coordinates near a grid boundary.
    var margin := Vector3.ONE * 0.00032
    for raw in job.seeds:
        var centre := vec(raw)
        var lo := Vector3i(((centre-margin)*1000.0).floor())
        var hi := Vector3i(((centre+margin)*1000.0).floor())
        for x in range(lo.x,hi.x+1):
            for y in range(lo.y,hi.y+1):
                for z in range(lo.z,hi.z+1):
                    var cell := Vector3i(x,y,z)
                    if not grid.has(cell):
                        grid[cell] = []
                    grid[cell].append(centre)
    for tile in job.tiles:
        if not scan_file(tile):
            return false
    return true

func scan_file(tile: Dictionary) -> bool:
    if FileAccess.get_sha256(tile.path)!=tile.sha:
        return fail("input drift "+tile.file)
    var mesh := read_mesh(tile.path)
    if not mesh:
        return fail("cannot load "+tile.file)
    var surfaces: Array = mesh.get("_surfaces")
    var record = {"file":tile.file,"surfaces":[],"aabb":bounds(mesh.get_aabb())}
    for si in surfaces.size():
        var sf: Dictionary = surfaces[si]
        var a := mesh.surface_get_arrays(si)
        var p: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
        seen_surfaces += 1
        seen_vertices += p.size()
        var selected := PackedInt32Array()
        for i in p.size():
            var v := p[i]
            var cell := Vector3i((v*1000.0).floor())
            if not grid.has(cell):
                continue
            for ref in grid[cell]:
                if v.distance_squared_to(ref) < 0.00030*0.00030:
                    selected.append(i)
                    break
        var item = {"si":si,"n":p.size(),"indices":sf.index_count,"format":sf.format,"hash":hash(sf.vertex_data)&0xffffffff,
                    "bounds":bounds(sf.aabb),"hits":selected.size()}
        if not selected.is_empty():
            if not valid_layout(sf,a):
                return fail("unexpected layout "+tile.file+"/"+str(si))
            item.merge(extract(a,selected))
            hits += selected.size()
        record.surfaces.append(item)
    result.append(record)
    return true

func valid_layout(sf: Dictionary, a: Array) -> bool:
    var n: int = sf.vertex_count
    return sf.primitive==Mesh.PRIMITIVE_TRIANGLES and (sf.format&Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)==0 and sf.vertex_data.size()==20*n and a[Mesh.ARRAY_VERTEX].size()==n and a[Mesh.ARRAY_NORMAL].size()==n and a[Mesh.ARRAY_TANGENT].size()==n*4 and a[Mesh.ARRAY_TEX_UV2]!=null and a[Mesh.ARRAY_TEX_UV2].size()==n and a[Mesh.ARRAY_INDEX].size()%3==0 and a[Mesh.ARRAY_VERTEX]==sf.vertex_data.slice(0,12*n).to_vector3_array()

func extract(a: Array, selected: PackedInt32Array) -> Dictionary:
    var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
    var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
    var t: PackedFloat32Array = a[Mesh.ARRAY_TANGENT]
    var u: PackedVector2Array = a[Mesh.ARRAY_TEX_UV2]
    var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
    var flags := PackedByteArray()
    flags.resize(v.size())
    var rows := []
    for i in selected:
        flags[i]=1
        rows.append([i,v[i].x,v[i].y,v[i].z,n[i].x,n[i].y,n[i].z,t[4*i],t[4*i+1],t[4*i+2],t[4*i+3],u[i].x,u[i].y])
    var triangles := []
    for k in range(0,ix.size(),3):
        var x := ix[k]
        var y := ix[k+1]
        var z := ix[k+2]
        if flags[x] or flags[y] or flags[z]:
            triangles.append([k/3,x,y,z,v[x].x,v[x].y,v[x].z,v[y].x,v[y].y,v[y].z,v[z].x,v[z].y,v[z].z])
    return {"rows":rows,"triangles":triangles}

func process_plan(mode: String) -> bool:
    var paths := {}
    for tile in job.tiles:
        paths[tile.file]=tile
    var plan = JSON.parse_string(FileAccess.get_file_as_string(workdir+"plan.json"))
    if not plan is Array or plan.size()!=27:
        return fail("incomplete plan")
    if mode=="apply":
        if DirAccess.make_dir_recursive_absolute(workdir+"stage/baked")!=OK:
            return fail("stage directory")
    for entry in plan:
        var name: String = entry.file
        if not paths.has(name) or name!=name.get_file() or not name.begins_with("tile_") or not name.ends_with(".res"):
            return fail("bad tile name")
        if not handle(paths[name],entry,mode):
            printerr("tile ",name)
            return false
    return true

func safe_mesh(m: ArrayMesh) -> bool:
    return m!=null and m.shadow_mesh==null and m.get_blend_shape_count()==0 and m.custom_aabb==AABB() and m.resource_name.is_empty() and m.get_meta_list().is_empty()

func handle(tile: Dictionary, entry: Dictionary, mode: String) -> bool:
    var name: String = tile.file
    var src: String = tile.path
    if FileAccess.get_sha256(src)!=tile.sha:
        return fail("base SHA changed")
    var m := read_mesh(src)
    if not safe_mesh(m):
        return fail("unexpected source metadata")
    var si := int(entry.si)
    var original: Array = m.get("_surfaces")
    var sf: Dictionary = original[si]
    var arrays := m.surface_get_arrays(si)
    if si!=0 or tile.families[si]!="opaque" or not valid_layout(sf,arrays) or sf.vertex_count!=entry.n or (hash(sf.vertex_data)&0xffffffff)!=int(entry.hash):
        return fail("source surface signature")
    var flags := PackedByteArray()
    flags.resize(sf.vertex_count)
    var selected := PackedInt32Array()
    var rotated := 0
    for row in entry.moves:
        var i := int(row.i)
        if i<0 or i>=flags.size() or flags[i]:
            return fail("invalid index")
        flags[i] = 2 if row.spin else 1
        selected.append(i)
        if row.spin:
            rotated+=1
    var base_key = name.get_basename()
    var protected_set := {}
    if job.rail.has(base_key):
        var rail: Array = job.rail[base_key]
        if int(rail[0])!=int(entry.hash) or int(rail[1])!=flags.size():
            return fail("rail precondition")
        for group in rail[2]:
            for idx in group:
                var index := int(idx)
                if index<0 or index>=flags.size() or flags[index]:
                    return fail("protected rail vertex")
                protected_set[index]=true
    if protected_set.size()!=entry.protected:
        return fail("rail count")
    var target := workdir+"stage/baked/"+name
    var unchanged: bool = entry.state=="new"
    if unchanged:
        if FileAccess.file_exists(target):
            return fail("output exists for already-installed batch")
        target=src
    elif mode=="apply":
        if FileAccess.file_exists(target):
            return fail("refusing to overwrite an existing candidate")
        if not write_patched(m,arrays,entry,src,target):
            return false
    if not FileAccess.file_exists(target):
        return fail("missing candidate")
    var final := read_mesh(target)
    if not safe_mesh(final) or final.get_surface_count()!=original.size():
        return fail("output structure")
    if ResourceLoader.get_resource_uid(src)!=ResourceLoader.get_resource_uid(target):
        return fail("resource UID changed")
    var after: Array = final.get("_surfaces")
    var evidence := []
    for j in original.size():
        var a: Dictionary = original[j]
        var b: Dictionary = after[j]
        if a.size()!=b.size():
            return fail("surface fields")
        for k in a:
            if not b.has(k):
                return fail("missing surface field")
            if j==si and k in ["vertex_data","aabb"]:
                continue
            if a[k]!=b[k]:
                return fail("changed field "+str(j)+" "+k)
        if a.attribute_data!=b.attribute_data or a.index_data!=b.index_data:
            return fail("attribute or index data changed")
        evidence.append({"si":j,"vertices":a.vertex_count,"indices":a.index_count,"vertex_before":digest(a.vertex_data),
            "vertex_after":digest(b.vertex_data),"attributes":digest(a.attribute_data),"index_data":digest(a.index_data),
            "aabb_before":bounds(a.aabb),"aabb_after":bounds(b.aabb)})
        seen_vertices+=a.vertex_count
        seen_surfaces+=1
    var out_arrays := final.surface_get_arrays(si)
    if not valid_layout(after[si],out_arrays):
        return fail("candidate layout")
    var raw: PackedByteArray = sf.vertex_data
    var changed: PackedByteArray = after[si].vertex_data
    if raw.size()!=changed.size():
        return fail("vertex buffer size")
    var masked: PackedByteArray = changed.duplicate()
    var records := 0
    for row in entry.moves:
        var i := int(row.i)
        if out_arrays[Mesh.ARRAY_VERTEX][i] != vec(row.p):
            return fail("position readback "+str(i))
        if not unchanged:
            var pos := i*12
            if changed.slice(pos,pos+12)==raw.slice(pos,pos+12):
                return fail("unmoved vertex")
            for k in 12:
                masked[pos+k]=raw[pos+k]
            if row.spin:
                var addr: int = 12*sf.vertex_count+i*8
                if changed.slice(addr,addr+8)!=raw.slice(addr,addr+8):
                    records+=1
                for k in 8:
                    masked[addr+k]=raw[addr+k]
    if masked!=raw:
        return fail("unplanned byte changes")
    for i in protected_set:
        var at := int(i)*12
        var tangent_at := 12*flags.size()+int(i)*8
        if changed.slice(at,at+12)!=raw.slice(at,at+12) or changed.slice(tangent_at,tangent_at+8)!=raw.slice(tangent_at,tangent_at+8):
            return fail("rail readback")
    var proof := Packed.sync(src,target,raw,changed,false)
    if not proof:
        return fail("serialized block audit")
    var rec := {"blocks":proof,"file":name,"size":FileAccess.get_size(target),"sha":FileAccess.get_sha256(target),
        "hash":hash(changed)&0xffffffff,"old_hash":hash(raw)&0xffffffff,"uid":ResourceLoader.get_resource_uid(target),
        "protected":protected_set.size(),"spin":rotated,"direction_records_changed":records,"surfaces":evidence,
        "box":bounds(final.get_aabb()),"prior_box":bounds(m.get_aabb()),"state":entry.state,"count":selected.size()}
    if mode=="audit":
        rec.merge(extract(out_arrays,selected))
    hits+=selected.size()
    result.append(rec)
    return true

func write_patched(m: ArrayMesh, arrays: Array, entry: Dictionary, src: String, path: String) -> bool:
    var surfaces: Array = m.get("_surfaces")
    var sf: Dictionary = surfaces[int(entry.si)]
    var buf: PackedByteArray = sf.vertex_data.duplicate()
    var positions: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
    var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
    var tangents: PackedFloat32Array = arrays[Mesh.ARRAY_TANGENT]
    var spun := PackedInt32Array()
    for row in entry.moves:
        var i := int(row.i)
        var q := vec(row.p)
        if not q.is_finite() or q.distance_to(positions[i])>0.41:
            return fail("invalid movement")
        positions[i]=q
        for j in 3:
            buf.encode_float(i*12+j*4,q[j])
        if not row.spin:
            continue
        var n := vec(row.n)
        var t := vec(row.t)
        if not n.is_normalized() or not t.is_normalized() or absf(n.dot(t))>0.00001 or tangents[4*i+3]!=float(row.t[3]):
            return fail("invalid normal or tangent")
        normals[i]=n
        for j in 3:
            tangents[4*i+j]=t[j]
        spun.append(i)
    if not spun.is_empty():
        # Delegate octahedral encoding to the same Godot version. Copy only selected direction records.
        arrays[Mesh.ARRAY_VERTEX]=positions
        arrays[Mesh.ARRAY_NORMAL]=normals
        arrays[Mesh.ARRAY_TANGENT]=tangents
        var encoder := ArrayMesh.new()
        encoder.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
        var encoded: PackedByteArray = encoder.get("_surfaces")[0].vertex_data
        if encoded.size()!=buf.size():
            return fail("encoder layout")
        for i in spun:
            var addr := positions.size()*12+i*8
            for j in 8:
                buf[addr+j]=encoded[addr+j]
    var box: AABB = sf.aabb
    for i in entry.moves:
        if not box.grow(0.00001).has_point(positions[int(i.i)]):
            return fail("updated vertex would expand bounds")
    if not Packed.sync(src,path,sf.vertex_data,buf,true):
        return fail("only stock 4.7.2 compressed tiles with exact surface-0 bytes are supported")
    return true
