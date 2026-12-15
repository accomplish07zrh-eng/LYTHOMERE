extends SceneTree
# Read just the ArrayMesh resources. Never start the game or import anything.
var root_dir: String
var job: Dictionary
var failures := 0
var results := {}
var surfaces_seen := 0

func check(ok: bool, what: String) -> void:
	if not ok:
		if failures < 10:
			printerr("FAIL ", what)
		failures += 1

func digest(bytes: PackedByteArray) -> String:
	var ctx := HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	ctx.update(bytes)
	return ctx.finish().hex_encode()

func dump_json(file: String, obj: Dictionary) -> void:
	var f := FileAccess.open(root_dir+file, FileAccess.WRITE)
	f.store_string(JSON.stringify(obj,"\t",true,true)+"\n")
	f.close()

func mesh(path: String, expected: String) -> ArrayMesh:
	check(FileAccess.get_sha256(path)==expected, "input changed "+path)
	return ResourceLoader.load(path,"ArrayMesh",ResourceLoader.CACHE_MODE_IGNORE) as ArrayMesh

func read_pair(row: Dictionary) -> Array:
	var a := mesh(row.path,row.old_sha)
	var b := mesh(root_dir+"stage/"+row.rel,row.after_sha) if row.has("after_sha") else a
	return [a,b]

func measure(row: Dictionary, a: ArrayMesh, b: ArrayMesh) -> void:
	var key: String = row.key
	var orig: Array = a.get("_surfaces")
	var made: Array = b.get("_surfaces")
	var s: Dictionary = orig[0]
	var t: Dictionary = made[0]
	check(orig.size()==made.size() and not a.shadow_mesh and not b.shadow_mesh, key+" layouts")
	check(digest(s.vertex_data)==row.vertex_hash and digest(t.vertex_data)==row.get("new_vertex_hash",row.vertex_hash),key+" serialized XYZ and frame")
	check(!(t.format & Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES) and not t.has("lods"),key+" surface format")
	var n := 0
	var m := 0
	for i in orig.size():
		surfaces_seen += 1
		check(a.surface_get_material(i)==b.surface_get_material(i) and a.surface_get_name(i)==b.surface_get_name(i),key+" material")
		for k in orig[i]:
			if i!=0 or k not in ["vertex_data","attribute_data","index_data","aabb","index_count","vertex_count"]:
				check(orig[i][k]==made[i][k],key+" changed "+str(k))
		n += int(orig[i].index_count/3)
		m += int(made[i].index_count/3)
	check(m==n+int(row.added)-int(row.removed), key+" counts")
	if row.has("after_sha"):
		var arrays := b.surface_get_arrays(0)
		check(arrays[Mesh.ARRAY_VERTEX].size()==int(row.new_count) and arrays[Mesh.ARRAY_INDEX].size()==int(row.new_indices)*3,key+" mesh arrays")
		check(arrays[Mesh.ARRAY_VERTEX].to_byte_array()==t.vertex_data.slice(0,t.vertex_count*12),key+" loaded XYZ")
	results[key]={"before":hash(s.vertex_data)&0xffffffff,"after":hash(t.vertex_data)&0xffffffff,"n0":s.vertex_count,"n1":t.vertex_count,"tris0":n,"tris1":m}

func _init() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size()!=2 or DisplayServer.get_name()!="headless" or Engine.get_version_info().hex!=0x040702 or not ("id_"+args[1].replace("-","_")).is_valid_ascii_identifier():
		quit(2)
		return
	root_dir=ProjectSettings.globalize_path("res://").path_join("../runs/"+args[1]+"/").simplify_path()+"/"
	job=JSON.parse_string(FileAccess.get_file_as_string(root_dir+"job.json"))
	if args[0]=="native":
		for row: Dictionary in job.files:
			var ab := read_pair(row)
			measure(row,ab[0],ab[1])
		if failures==0:dump_json("hashes.json",results)
	else:
		quit(2)
		return
	if failures==0:
		print("PASS ",args[0]," meshes=",results.size()," surfaces=",surfaces_seen)
	quit(int(failures>0))
