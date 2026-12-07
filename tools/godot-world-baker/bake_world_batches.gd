## Offline Spatial Super-Tile & Rigid Dynamic Asset Compiler for Brumère World.
## Compiles:
##   1) All 294 static placements into fine-grained 28m Texture2DArray spatial super-tiles
##      (plus 44m shadow-off terrain tiles) using UV2 material LUTs (zero CUSTOM attributes).
##   2) All 14 rigid dynamic assets (3 train cars, 5 cutaway buildings split cleanly into
##      interior + removable-exterior shell, 5 skiffs, and mill-wheel) into local-space
##      baked ArrayMesh .res files, collapsing ~600 dynamic draw calls to ~50.
##
## Usage:
##   Godot --headless --path godot --script res://tools/bake_world_batches.gd
extends SceneTree

const Layout := preload("res://assets/world/town_layout.gd")
const RailTransit := preload("res://assets/world/rail_transit.gd")
const DetailMotion := preload("res://assets/world/detail_motion.gd")
const Cutaway := preload("res://assets/world/cutaway.gd")
const WaterSurface := preload("res://assets/world/water_surface.gd")
const SuperMats := preload("res://assets/world/super_tile_materials.gd")

const OUT_DIR := "res://assets/world/baked"
const NOISE_LUT_PATH := "res://assets/world/surveys/noise-lut.png"
const TILE_SIZE := 36.0
const TERRAIN_TILE_SIZE := 48.0
const NO_SHADOW_ASSETS := [
	"landscape/deposit-terrain",
	"streets/street-surfaces",
	"streets/build-neighbourhood-routes",
	"landscape/ground-details",
]
const FOUNTAIN_ASSET := "landmarks/build-orbital-fountain"
const REFLECT_Z_MIN := -36.0
const REFLECT_Z_MAX := 44.0

const FAMILY_ORDER := [
	"opaque", "two_sided", "leaf", "emissive", "sign",
	"atelier_bindery", "atelier_bakery", "atelier_boatshop",
	"glass", "coach_glass_0", "coach_glass_1", "coach_glass_2", "civic_lamp"
]


class SurfaceBuilder:
	var family: String
	var needs_tangent: bool
	var needs_uv2: bool
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var tangs := PackedFloat32Array()
	var uvs := PackedVector2Array()
	var uv2s := PackedVector2Array()
	var cols := PackedColorArray()
	var indices := PackedInt32Array()

	func _init(fam: String) -> void:
		family = fam
		needs_tangent = fam in ["opaque", "two_sided"]
		needs_uv2 = fam in ["opaque", "leaf", "two_sided", "emissive"]

	func commit_to(mesh: ArrayMesh) -> void:
		if indices.is_empty():
			return
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = verts
		arrays[Mesh.ARRAY_NORMAL] = norms
		if needs_tangent:
			arrays[Mesh.ARRAY_TANGENT] = tangs
		arrays[Mesh.ARRAY_TEX_UV] = uvs
		if needs_uv2:
			arrays[Mesh.ARRAY_TEX_UV2] = uv2s
		arrays[Mesh.ARRAY_COLOR] = cols
		arrays[Mesh.ARRAY_INDEX] = indices
		var surf_idx := mesh.get_surface_count()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		mesh.surface_set_name(surf_idx, family)


var _lut_maps := {"opaque": {}, "two_sided": {}, "emissive": {}}
var _luts := {
	"opaque": {"c0": [], "c1": []},
	"two_sided": {"c0": [], "c1": []},
	"emissive": {"c0": [], "c1": []},
}


func _init() -> void:
	run.call_deferred()


static func is_dynamic_asset(asset: String) -> bool:
	return RailTransit.owns_asset(asset) \
		or DetailMotion.owns_asset(asset) \
		or asset == WaterSurface.RIVER_ASSET \
		or asset == FOUNTAIN_ASSET \
		or asset in Cutaway.SUPPORTED_ASSETS


static func is_baked_rigid_dynamic(asset: String) -> bool:
	return RailTransit.owns_asset(asset) \
		or asset in Cutaway.SUPPORTED_ASSETS \
		or asset in DetailMotion.SKIFFS \
		or asset == DetailMotion.WHEEL


func _lut_index(fam: String, c0: Array, c1: Array) -> int:
	var key := "%.4f,%.4f,%.4f,%.4f|%.4f,%.4f,%.4f,%.4f" % [
		c0[0], c0[1], c0[2], c0[3], c1[0], c1[1], c1[2], c1[3]]
	var map: Dictionary = _lut_maps[fam]
	if map.has(key):
		return int(map[key])
	var idx: int = (_luts[fam]["c0"] as Array).size()
	map[key] = idx
	(_luts[fam]["c0"] as Array).append(c0)
	(_luts[fam]["c1"] as Array).append(c1)
	return idx


func _tile_key_for_pos(pos: Vector3, is_terrain: bool) -> String:
	if is_terrain:
		var tx := clampi(floori(pos.x / TERRAIN_TILE_SIZE), -3, 3)
		var tz := clampi(floori(pos.z / TERRAIN_TILE_SIZE), -3, 3)
		return "terrain_%d_%d" % [tx, tz]
	var gx := clampi(floori(pos.x / TILE_SIZE), -4, 4)
	var gz := clampi(floori(pos.z / TILE_SIZE), -4, 4)
	return "tile_%d_%d" % [gx, gz]


func _strip_variant(label: String) -> String:
	var idx := label.find("-variant-")
	return label.substr(0, idx) if idx >= 0 else label


func _classify_material(base: BaseMaterial3D) -> Dictionary:
	var label := base.resource_name
	var stem := _strip_variant(label)
	if label.begins_with("coach-glazing-"):
		var car := label.get_slice("-", 2).to_int()
		return {"family": "coach_glass_%d" % car}
	var em_slot := SuperMats.emissive_slot_for_name(stem)
	if em_slot >= 0:
		var orig_em: Color = base.emission
		var c0 := [orig_em.r, orig_em.g, orig_em.b, float(em_slot)]
		var c1 := [base.roughness, base.metallic, base.metallic_specular, base.emission_energy_multiplier]
		var mid := _lut_index("emissive", c0, c1)
		return {"family": "emissive", "mat_idx": float(mid)}
	if stem == "greenGlass":
		return {"family": "glass", "alpha_override": base.albedo_color.a}
	if label == "Reflected civic lamplight":
		return {"family": "civic_lamp"}
	var tex_path := base.albedo_texture.resource_path if base.albedo_texture != null else ""
	var atelier := SuperMats.atelier_family_for_path(tex_path)
	if not atelier.is_empty():
		return {"family": atelier}
	if label.begins_with("leafCard") or label.begins_with("flowerCard"):
		return {"family": "leaf", "leaf_layer": float(SuperMats.leaf_layer_for_path(tex_path))}
	var is_two_sided := base.cull_mode == BaseMaterial3D.CULL_DISABLED \
			and stem in ["leaf", "grass", "petal", "cloth", "linen", "paper"]
	if is_two_sided:
		var ts_layer := float(SuperMats.two_sided_layer_for_path(tex_path))
		var norm_scale := base.normal_scale if base.normal_enabled else 0.0
		var retention: float = 1.16 if stem == "grass" else 1.08
		var flags_f := 1.0 if stem == "linen" else (2.0 if stem in ["leaf", "grass", "petal"] else 0.0)
		var mid := _lut_index("two_sided",
			[base.roughness, base.metallic, base.metallic_specular, norm_scale],
			[ts_layer, 0.96, retention, flags_f])
		return {"family": "two_sided", "mat_idx": float(mid)}
	if tex_path.get_file() == "sign-base-color.png":
		return {"family": "sign"}
	var op_layer := SuperMats.opaque_layer_for_path(tex_path)
	if op_layer >= 0:
		var norm_scale := base.normal_scale if base.normal_enabled else 0.0
		var roof := stem in ["roof", "clayTile", "zinc"]
		var polish := stem in ["zinc", "iron", "brass", "glass", "ceramic", "springWater"]
		var retention: float = {"macadam": 0.67, "setts": 0.74, "pave": 0.83, "zinc": 0.83, "grass": 1.16}.get(stem, 1.08)
		var absorb := 0.11 if roof else 0.96
		var mid := _lut_index("opaque",
			[base.roughness, base.metallic, base.metallic_specular, norm_scale],
			[float(op_layer), absorb, retention, 1.0 if polish else 0.0])
		return {"family": "opaque", "mat_idx": float(mid)}
	return {}


func _append_subtree_to_builders(root_node: Node3D, root_xf: Transform3D, skip_child_name: String,
		tile_bucket_fn: Callable, tiles_dict: Dictionary, stats_ref: Dictionary) -> void:
	var stack: Array = [[root_node, Transform3D.IDENTITY]]
	while not stack.is_empty():
		var pair: Array = stack.pop_back()
		var nd: Node = pair[0]
		var local_xf: Transform3D = pair[1]
		if nd != root_node and not skip_child_name.is_empty() and nd.name == skip_child_name:
			continue
		if nd is Node3D and nd != root_node:
			local_xf = local_xf * (nd as Node3D).transform
		for ch in nd.get_children():
			stack.append([ch, local_xf])
		if not (nd is MeshInstance3D):
			continue
		var mi := nd as MeshInstance3D
		var m := mi.mesh
		if m == null or not mi.visible:
			continue
		var world_xf := root_xf * local_xf
		var basis := world_xf.basis
		var flipped := basis.determinant() < 0.0
		var norm_basis := basis.inverse().transposed()
		var rot_tan_basis := basis

		for s in m.get_surface_count():
			var mat := mi.material_override if mi.material_override != null else mi.get_surface_override_material(s)
			if mat == null:
				mat = m.surface_get_material(s)
			if not (mat is BaseMaterial3D):
				stats_ref["unhandled"] = int(stats_ref["unhandled"]) + 1
				push_warning("Bake: non-BaseMaterial3D on %s surf %d" % [nd.name, s])
				continue
			var bm := mat as BaseMaterial3D
			var info := _classify_material(bm)
			if info.is_empty():
				stats_ref["unhandled"] = int(stats_ref["unhandled"]) + 1
				push_warning("Bake: unclassified material %s on %s" % [bm.resource_name, nd.name])
				continue
			var family: String = info["family"]
			var arrays := m.surface_get_arrays(s)
			var src_v: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			if src_v.is_empty():
				continue
			var src_n: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL] if arrays[Mesh.ARRAY_NORMAL] != null else PackedVector3Array()
			var src_t: PackedFloat32Array = arrays[Mesh.ARRAY_TANGENT] if arrays[Mesh.ARRAY_TANGENT] != null else PackedFloat32Array()
			var src_uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV] if arrays[Mesh.ARRAY_TEX_UV] != null else PackedVector2Array()
			var src_c: PackedColorArray = arrays[Mesh.ARRAY_COLOR] if arrays[Mesh.ARRAY_COLOR] != null else PackedColorArray()
			var src_idx: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()

			var vcount := src_v.size()
			var has_n := src_n.size() == vcount
			var has_t := src_t.size() == vcount * 4
			var has_uv := src_uv.size() == vcount
			var has_c := src_c.size() == vcount
			var tint_lin := bm.albedo_color.srgb_to_linear()
			var alpha_ovr: float = float(info.get("alpha_override", -1.0))
			var uv_scale := Vector2(bm.uv1_scale.x, bm.uv1_scale.y)
			var uv_off := Vector2(bm.uv1_offset.x, bm.uv1_offset.y)
			var mat_idx: float = float(info.get("mat_idx", 0.0))
			var leaf_layer: float = float(info.get("leaf_layer", 0.0))

			var wverts := PackedVector3Array()
			wverts.resize(vcount)
			var wnorms := PackedVector3Array()
			wnorms.resize(vcount)
			for vi in vcount:
				wverts[vi] = world_xf * src_v[vi]
				wnorms[vi] = (norm_basis * src_n[vi]).normalized() if has_n else Vector3.UP

			var tri_count := (src_idx.size() / 3) if not src_idx.is_empty() else (vcount / 3)
			var per_tile_tris: Dictionary = {}
			for ti in tri_count:
				var i0 := src_idx[ti * 3] if not src_idx.is_empty() else ti * 3
				var i1 := src_idx[ti * 3 + 1] if not src_idx.is_empty() else ti * 3 + 1
				var i2 := src_idx[ti * 3 + 2] if not src_idx.is_empty() else ti * 3 + 2
				var centroid := (wverts[i0] + wverts[i1] + wverts[i2]) / 3.0
				var tkey: String = tile_bucket_fn.call(centroid)
				if not per_tile_tris.has(tkey):
					per_tile_tris[tkey] = PackedInt32Array()
				var arr: PackedInt32Array = per_tile_tris[tkey]
				arr.append(i0)
				if flipped:
					arr.append(i2)
					arr.append(i1)
				else:
					arr.append(i1)
					arr.append(i2)
			stats_ref["tris"] = int(stats_ref["tris"]) + tri_count

			for tkey: String in per_tile_tris:
				if not tiles_dict.has(tkey):
					tiles_dict[tkey] = {"builders": {}, "aabb": AABB(), "has_aabb": false, "shadow": not tkey.begins_with("terrain_")}
				var td: Dictionary = tiles_dict[tkey]
				var bmap: Dictionary = td["builders"]
				if not bmap.has(family):
					bmap[family] = SurfaceBuilder.new(family)
				var sb: SurfaceBuilder = bmap[family]
				var local_remap: Dictionary = {}
				var tri_indices: PackedInt32Array = per_tile_tris[tkey]
				for k in tri_indices.size():
					var vi := tri_indices[k]
					if not local_remap.has(vi):
						var new_vi := sb.verts.size()
						local_remap[vi] = new_vi
						var wp := wverts[vi]
						if not stats_ref.get("inst_has_aabb", false):
							stats_ref["inst_aabb"] = AABB(wp, Vector3.ZERO)
							stats_ref["inst_has_aabb"] = true
						else:
							stats_ref["inst_aabb"] = (stats_ref["inst_aabb"] as AABB).expand(wp)
						sb.verts.append(wp)
						if not td["has_aabb"]:
							td["aabb"] = AABB(wp, Vector3.ZERO)
							td["has_aabb"] = true
						else:
							td["aabb"] = (td["aabb"] as AABB).expand(wp)
						sb.norms.append(wnorms[vi])
						if sb.needs_tangent:
							if has_t:
								var tvec := (rot_tan_basis * Vector3(src_t[vi * 4], src_t[vi * 4 + 1], src_t[vi * 4 + 2])).normalized()
								var tw := src_t[vi * 4 + 3] * (-1.0 if flipped else 1.0)
								sb.tangs.append(tvec.x)
								sb.tangs.append(tvec.y)
								sb.tangs.append(tvec.z)
								sb.tangs.append(tw)
							else:
								var wn := wnorms[vi]
								var ref_axis := Vector3.RIGHT if absf(wn.x) < 0.9 else Vector3.FORWARD
								var tvec := wn.cross(ref_axis).normalized()
								sb.tangs.append(tvec.x)
								sb.tangs.append(tvec.y)
								sb.tangs.append(tvec.z)
								sb.tangs.append(1.0)
						var uv := src_uv[vi] * uv_scale + uv_off if has_uv else Vector2.ZERO
						sb.uvs.append(uv)
						if sb.needs_uv2:
							if family == "leaf":
								sb.uv2s.append(Vector2(leaf_layer, clampf(absf(src_v[vi].y) * 0.13, 0.0, 1.0)))
							else:
								sb.uv2s.append(Vector2(mat_idx, 0.0))
						var vc := src_c[vi] if has_c else Color.WHITE
						var out_c := Color(vc.r * tint_lin.r, vc.g * tint_lin.g, vc.b * tint_lin.b,
							alpha_ovr if alpha_ovr >= 0.0 else vc.a * bm.albedo_color.a)
						sb.cols.append(out_c)
					sb.indices.append(int(local_remap[vi]))


func _save_builders(bmap: Dictionary, file_path: String) -> Dictionary:
	var mesh := ArrayMesh.new()
	var surf_fams: Array = []
	for fam: String in FAMILY_ORDER:
		if bmap.has(fam):
			var sb: SurfaceBuilder = bmap[fam]
			if not sb.indices.is_empty():
				sb.commit_to(mesh)
				surf_fams.append(fam)
	if mesh.get_surface_count() == 0:
		return {}
	var err := ResourceSaver.save(mesh, file_path, ResourceSaver.FLAG_COMPRESS)
	if err != OK:
		push_error("Bake: failed saving %s err=%d" % [file_path, err])
		return {}
	return {
		"path": file_path,
		"surfaces": surf_fams,
		"bytes": FileAccess.get_file_as_bytes(file_path).size(),
	}


func _sanitize_key(asset: String) -> String:
	return asset.replace("/", "_").replace("-", "_")


func run() -> void:
	var t0 := Time.get_ticks_msec()
	var abs_out := ProjectSettings.globalize_path(OUT_DIR)
	DirAccess.make_dir_recursive_absolute(abs_out)
	# Remove stale .res tiles from previous grid sizes
	var d := DirAccess.open(abs_out)
	if d != null:
		for f in d.get_files():
			if f.ends_with(".res"):
				d.remove(f)

	var tiles: Dictionary = {}
	var dynamics_manifest: Dictionary = {}
	var big_idxs: Array[int] = []
	var stats := {"tris": 0, "unhandled": 0}
	var static_count := 0
	var baked_dyn_count := 0
	var raw_dyn_count := 0
	var dyn_bytes := 0
	var dyn_surfaces := 0

	for i in Layout.COUNT:
		var asset: String = Layout.get_asset(i)
		var res_path: String = Layout.get_res_path(i)
		if is_dynamic_asset(asset):
			if not is_baked_rigid_dynamic(asset):
				raw_dyn_count += 1
				continue
			if dynamics_manifest.has(asset):
				continue
			baked_dyn_count += 1
			var scene := load(res_path) as PackedScene
			var inst := scene.instantiate() as Node3D
			var skey := _sanitize_key(asset)
			if asset in Cutaway.SUPPORTED_ASSETS:
				var shell := inst.find_child(Cutaway.SHELL_NAME, true, false) as Node3D
				var int_dict := {}
				_append_subtree_to_builders(inst, Transform3D.IDENTITY, Cutaway.SHELL_NAME,
					func(_c: Vector3) -> String: return "int", int_dict, stats)
				var int_saved := _save_builders(int_dict.get("int", {}).get("builders", {}),
					OUT_DIR.path_join("dyn_%s_int.res" % skey))
				var shell_saved := {}
				if shell != null:
					var sh_xf := Transform3D.IDENTITY
					var cur: Node = shell
					var chain: Array[Node3D] = []
					while cur != null and cur != inst:
						if cur is Node3D:
							chain.append(cur as Node3D)
						cur = cur.get_parent()
					chain.reverse()
					for c3 in chain:
						sh_xf = sh_xf * c3.transform
					var sh_dict := {}
					_append_subtree_to_builders(shell, sh_xf, "",
						func(_c: Vector3) -> String: return "sh", sh_dict, stats)
					shell_saved = _save_builders(sh_dict.get("sh", {}).get("builders", {}),
						OUT_DIR.path_join("dyn_%s_shell.res" % skey))
				dynamics_manifest[asset] = {
					"kind": "cutaway",
					"interior": int_saved,
					"shell": shell_saved,
				}
				dyn_bytes += int(int_saved.get("bytes", 0)) + int(shell_saved.get("bytes", 0))
				dyn_surfaces += (int_saved.get("surfaces", []) as Array).size() + (shell_saved.get("surfaces", []) as Array).size()
			else:
				var rig_dict := {}
				_append_subtree_to_builders(inst, Transform3D.IDENTITY, "",
					func(_c: Vector3) -> String: return "body", rig_dict, stats)
				var body_saved := _save_builders(rig_dict.get("body", {}).get("builders", {}),
					OUT_DIR.path_join("dyn_%s.res" % skey))
				dynamics_manifest[asset] = {
					"kind": "rigid",
					"body": body_saved,
				}
				dyn_bytes += int(body_saved.get("bytes", 0))
				dyn_surfaces += (body_saved.get("surfaces", []) as Array).size()
			inst.free()
			continue

		static_count += 1
		var is_terrain := (asset in NO_SHADOW_ASSETS)
		var scene := load(res_path) as PackedScene
		if scene == null:
			push_error("Bake: failed to load %s" % res_path)
			quit(1)
			return
		var inst := scene.instantiate() as Node3D
		var placement_xf: Transform3D = Layout.get_transform(i)
		stats["inst_has_aabb"] = false
		_append_subtree_to_builders(inst, placement_xf, "",
			func(c: Vector3) -> String: return _tile_key_for_pos(c, is_terrain), tiles, stats)
		if bool(stats.get("inst_has_aabb", false)):
			var ibb: AABB = stats["inst_aabb"]
			if ibb.size.x > 12.0 or ibb.size.z > 12.0:
				big_idxs.append(i)
		inst.free()

	var manifest_tiles: Array = []
	var total_surfaces := 0
	var total_bytes := dyn_bytes
	var sorted_keys := tiles.keys()
	sorted_keys.sort()

	for tkey: String in sorted_keys:
		var td: Dictionary = tiles[tkey]
		var saved := _save_builders(td["builders"], OUT_DIR.path_join(tkey + ".res"))
		if saved.is_empty():
			continue
		total_bytes += int(saved["bytes"])
		total_surfaces += (saved["surfaces"] as Array).size()
		var box: AABB = td["aabb"]
		var in_reflect := box.position.z <= REFLECT_Z_MAX and (box.position.z + box.size.z) >= REFLECT_Z_MIN
		manifest_tiles.append({
			"key": tkey,
			"path": saved["path"],
			"surfaces": saved["surfaces"],
			"shadow": bool(td["shadow"]),
			"reflect": in_reflect,
			"aabb": [box.position.x, box.position.y, box.position.z, box.size.x, box.size.y, box.size.z],
			"bytes": saved["bytes"],
		})

	var manifest := {
		"format": "brumere.super_tiles",
		"version": 2,
		"tile_size": TILE_SIZE,
		"terrain_tile_size": TERRAIN_TILE_SIZE,
		"static_placements": static_count,
		"baked_dynamic_assets": baked_dyn_count,
		"raw_dynamic_assets": raw_dyn_count,
		"total_surfaces": total_surfaces,
		"dynamic_surfaces": dyn_surfaces,
		"total_triangles": int(stats["tris"]),
		"total_bytes": total_bytes,
		"luts": _luts,
		"big_idxs": big_idxs,
		"tiles": manifest_tiles,
		"dynamics": dynamics_manifest,
	}
	var mf := FileAccess.open(OUT_DIR.path_join("manifest.json"), FileAccess.WRITE)
	mf.store_string(JSON.stringify(manifest, "\t"))
	mf.close()
	_bake_noise_lut()
	print("BAKE_DONE in %d ms | static=%d baked_dyn=%d raw_dyn=%d unhandled=%d | tiles=%d static_surfs=%d dyn_surfs=%d tris=%d | LUTs=(op:%d ts:%d em:%d) | total=%.2f MB" % [
		Time.get_ticks_msec() - t0, static_count, baked_dyn_count, raw_dyn_count, int(stats["unhandled"]),
		manifest_tiles.size(), total_surfaces, dyn_surfaces, int(stats["tris"]),
		(_luts["opaque"]["c0"] as Array).size(), (_luts["two_sided"]["c0"] as Array).size(), (_luts["emissive"]["c0"] as Array).size(),
		total_bytes / 1048576.0])
	quit(0 if int(stats["unhandled"]) == 0 else 1)


func _bake_noise_lut() -> void:
	const GRID := 32
	const RES := 256
	const STEP := RES / GRID
	var lattice := PackedFloat32Array()
	lattice.resize(GRID * GRID)
	for gy in GRID:
		for gx in GRID:
			var ax := fposmod(float(gx) * 0.1031, 1.0)
			var ay := fposmod(float(gy) * 0.1031, 1.0)
			var az := ax
			var d := ax * (ay + 33.33) + ay * (az + 33.33) + az * (ax + 33.33)
			ax += d; ay += d; az += d
			lattice[gy * GRID + gx] = fposmod((ax + ay) * az, 1.0)
	var bytes := PackedByteArray()
	bytes.resize(RES * RES * 4)
	var off := 0
	for py in RES:
		var gy0 := py / STEP
		var gy1 := (gy0 + 1) & (GRID - 1)
		var fy := float(py % STEP) / float(STEP)
		var uy := fy * fy * (3.0 - 2.0 * fy)
		var dy_f := 6.0 * fy * (1.0 - fy)
		var row0 := gy0 * GRID
		var row1 := gy1 * GRID
		for px in RES:
			var gx0 := px / STEP
			var gx1 := (gx0 + 1) & (GRID - 1)
			var fx := float(px % STEP) / float(STEP)
			var ux := fx * fx * (3.0 - 2.0 * fx)
			var dx_f := 6.0 * fx * (1.0 - fx)
			var a := lattice[row0 + gx0]
			var b := lattice[row0 + gx1]
			var c := lattice[row1 + gx0]
			var dd := lattice[row1 + gx1]
			var v := lerpf(lerpf(a, b, ux), lerpf(c, dd, ux), uy)
			var grad_x := lerpf(b - a, dd - c, uy) * dx_f
			var grad_y := lerpf(c - a, dd - b, ux) * dy_f
			bytes[off] = clampi(roundi(v * 255.0), 0, 255)
			bytes[off + 1] = clampi(roundi(clampf(0.5 + grad_x / 3.2, 0.0, 1.0) * 255.0), 0, 255)
			bytes[off + 2] = clampi(roundi(clampf(0.5 + grad_y / 3.2, 0.0, 1.0) * 255.0), 0, 255)
			bytes[off + 3] = 255
			off += 4
	var img := Image.create_from_data(RES, RES, false, Image.FORMAT_RGBA8, bytes)
	img.save_png(ProjectSettings.globalize_path(NOISE_LUT_PATH))
