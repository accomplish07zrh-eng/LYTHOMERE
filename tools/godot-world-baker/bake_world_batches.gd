extends SceneTree
## Offline Spatial Super-Tile + Rigid/Cutaway Dynamic Compiler (Rev 2 — Open Multi-Scale PBR + Shadow/Reflection Decoupling).
## - Uses UV2 -> Open 2D RGBAF Material LUT (zero CUSTOM vertex attributes, unlimited materials, 100% WebGL 2.0 proof).
## - Routes 480K+ micro-detail triangles (grass, petals, enclosed inner props) into shadow-off / reflect-off `micro_*` tiles
##   preserving 100% of every visible blade & petal while slashing shadow + reflection vertex/draw cost.
## - Automatically computes world-space box-projected UVs & orthonormal tangents for all previously untextured GLB meshes
##   (`iron`, `brass`, `paint`, `ceramic`, `paper`, `inner`, `grass`, `petal`, `springWater`, `glass`) so all 41 authored
##   high-precision PBR materials render crisp normal/roughness/cavity-AO/height micro-detail without stretching.
##
## Run:
##   Godot --headless --path godot --script res://tools/bake_world_batches.gd

const Layout := preload("res://assets/world/town_layout.gd")
const SuperMats := preload("res://assets/world/super_tile_materials.gd")
const Cutaway := preload("res://assets/world/cutaway.gd")

const TILE_SIZE := 36.0
const TERRAIN_TILE_SIZE := 64.0
const MICRO_TILE_SIZE := 48.0
const REFLECT_Z_MIN := -32.0
const REFLECT_Z_MAX := 52.0
const OUT_DIR := "res://assets/world/baked"
const NOISE_LUT_PATH := "res://assets/world/surveys/noise-lut.png"

const NO_SHADOW_ASSETS := [
	"landscape/deposit-terrain",
	"streets/street-surfaces",
	"streets/build-neighbourhood-routes",
	"landscape/ground-details",
]

const MICRO_NO_SHADOW_STEMS := ["grass", "petal", "inner"]

const BAKED_RIGID_ASSETS := [
	"railway/leading-car",
	"railway/middle-car",
	"railway/trailing-car",
	"waterfront/mill-wheel",
	"waterfront/skiff-1",
	"waterfront/skiff-2",
	"waterfront/skiff-3",
	"waterfront/skiff-4",
	"waterfront/skiff-5",
]

const FAMILY_ORDER := [
	"opaque", "leaf", "two_sided", "emissive", "glass", "sign", "civic_lamp",
	"coach_glass_0", "coach_glass_1", "coach_glass_2",
	"atelier_bindery", "atelier_bakery", "atelier_boatshop",
]

# Open dynamic 3-row LUT tables (unlimited entries -> uploaded as RGBAF texture!)
var _luts := {
	"opaque": {"keys": {}, "c0": [], "c1": [], "c2": []},
	"two_sided": {"keys": {}, "c0": [], "c1": [], "c2": []},
	"emissive": {"keys": {}, "c0": [], "c1": []},
}


func _init() -> void:
	call_deferred("run")


class SurfaceBuilder:
	var family: String
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var tangs := PackedFloat32Array()
	var uvs := PackedVector2Array()
	var uv2s := PackedVector2Array()
	var cols := PackedColorArray()
	var indices := PackedInt32Array()
	var needs_tangent: bool
	var needs_uv2: bool

	func _init(fam: String) -> void:
		family = fam
		needs_tangent = fam in ["opaque", "two_sided"]
		needs_uv2 = fam in ["opaque", "leaf", "two_sided", "emissive"]

	func commit_to(mesh: ArrayMesh) -> void:
		if verts.is_empty() or indices.is_empty():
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
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)


static func is_dynamic_asset(asset: String) -> bool:
	return asset in [
		"water/river-surface",
		"landmarks/build-orbital-fountain",
		"waterfront/dock",
		"waterfront/boatyard",
		"waterfront/mill-wheel",
		"waterfront/skiff-1",
		"waterfront/skiff-2",
		"waterfront/skiff-3",
		"waterfront/skiff-4",
		"waterfront/skiff-5",
		"railway/leading-car",
		"railway/middle-car",
		"railway/trailing-car",
		"buildings/lot-05-bindery",
		"buildings/lot-08-bakery",
		"buildings/lot-36-boatshop",
		"buildings/lot-43-stationhouse",
		"buildings/lot-55-hillgallery",
		"buildings/lot-75-gaugehouse",
	]


static func is_baked_rigid_dynamic(asset: String) -> bool:
	return (asset in BAKED_RIGID_ASSETS) or (asset in Cutaway.SUPPORTED_ASSETS)


func _tile_key_for_pos(p: Vector3, bucket: String) -> String:
	var sz := TERRAIN_TILE_SIZE if bucket == "terrain" else (MICRO_TILE_SIZE if bucket == "micro" else TILE_SIZE)
	var gx := floori(p.x / sz)
	var gz := floori(p.z / sz)
	return "%s_%d_%d" % [bucket, gx, gz]


func _lut_index(fam: String, c0: Array, c1: Array, c2: Array = []) -> int:
	var entry: Dictionary = _luts[fam]
	var key := "%s|%s|%s" % [
		str(c0.map(func(x): return snappedf(float(x), 0.002))),
		str(c1.map(func(x): return snappedf(float(x), 0.002))),
		str(c2.map(func(x): return snappedf(float(x), 0.002))),
	]
	if entry["keys"].has(key):
		return int(entry["keys"][key])
	var idx: int = (entry["c0"] as Array).size()
	entry["keys"][key] = idx
	(entry["c0"] as Array).append(c0)
	(entry["c1"] as Array).append(c1)
	if entry.has("c2"):
		(entry["c2"] as Array).append(c2)
	return idx


func _strip_variant(label: String) -> String:
	var idx := label.find("-variant-")
	return label.substr(0, idx) if idx >= 0 else label


func _box_uv_and_tangent(wp: Vector3, wn: Vector3, freq: float) -> Dictionary:
	var an := Vector3(absf(wn.x), absf(wn.y), absf(wn.z))
	var uv: Vector2
	var tan_v: Vector3
	if an.y >= an.x and an.y >= an.z:
		uv = Vector2(wp.x, wp.z) * freq
		tan_v = Vector3(1.0, 0.0, 0.0)
	elif an.x >= an.z:
		uv = Vector2(wp.z, wp.y) * freq
		tan_v = Vector3(0.0, 0.0, 1.0 if wn.x >= 0.0 else -1.0)
	else:
		uv = Vector2(wp.x, wp.y) * freq
		tan_v = Vector3(1.0 if wn.z >= 0.0 else -1.0, 0.0, 0.0)
	tan_v = (tan_v - wn * wn.dot(tan_v)).normalized()
	return {"uv": uv, "tan": tan_v}


func _box_freq_for_material(mat_id: String) -> float:
	if mat_id.begins_with("metal_") or mat_id in ["ceramic_glazed_terracotta", "paper_parchment_rag", "leather_bookbind"]:
		return 1.35
	if mat_id.begins_with("foliage_"):
		return 1.25
	if mat_id.begins_with("fabric_"):
		return 1.15
	return 0.72


func _classify_material(base: BaseMaterial3D, asset_id: String) -> Dictionary:
	var label := base.resource_name
	var stem := _strip_variant(label)
	if label.begins_with("coach-glazing-"):
		var car := label.get_slice("-", 2).to_int()
		return {"family": "coach_glass_%d" % car, "stem": stem, "needs_box_uv": false}
	var em_slot := SuperMats.emissive_slot_for_name(stem)
	if em_slot >= 0:
		var orig_em: Color = base.emission
		var c0 := [orig_em.r, orig_em.g, orig_em.b, float(em_slot)]
		var c1 := [base.roughness, base.metallic, base.metallic_specular, base.emission_energy_multiplier]
		var mid := _lut_index("emissive", c0, c1)
		return {"family": "emissive", "mat_idx": float(mid), "stem": stem, "needs_box_uv": false}
	if stem == "greenGlass":
		return {"family": "glass", "alpha_override": base.albedo_color.a, "stem": stem, "needs_box_uv": false}
	if label == "Reflected civic lamplight":
		return {"family": "civic_lamp", "stem": stem, "needs_box_uv": false}
	var tex_path := base.albedo_texture.resource_path if base.albedo_texture != null else ""
	var atelier := SuperMats.atelier_family_for_path(tex_path)
	if not atelier.is_empty():
		return {"family": atelier, "stem": stem, "needs_box_uv": false}
	if label.begins_with("leafCard") or label.begins_with("flowerCard"):
		return {"family": "leaf", "leaf_layer": float(SuperMats.leaf_layer_for_path(tex_path)), "stem": stem, "needs_box_uv": false}
	if tex_path.get_file() == "sign-base-color.png":
		return {"family": "sign", "stem": stem, "needs_box_uv": false}

	# Open 41+ physical PBR semantic resolver!
	var sem_id := SuperMats.resolve_semantic_id(stem, asset_id, base.albedo_color)
	var spec := SuperMats.material_spec(sem_id)
	var pbr_layer := int(spec.get("layer", 0))
	var det_layer := float(spec.get("detail_layer", 0))
	var spec_nscale := float(spec.get("normal_scale", 0.7))
	var had_tex := not tex_path.is_empty()
	var is_two_sided := base.cull_mode == BaseMaterial3D.CULL_DISABLED \
			and stem in ["leaf", "grass", "petal", "cloth", "linen", "paper"]

	if is_two_sided:
		var norm_s := base.normal_scale if (had_tex and base.normal_enabled) else spec_nscale * 0.75
		var rough := lerpf(base.roughness, float(spec.get("default_roughness", base.roughness)), 0.45)
		var retention: float = float(spec.get("snow_retention", 1.16 if stem == "grass" else 1.08))
		var flags_f := 1.0 if stem == "linen" else (2.0 if stem in ["leaf", "grass", "petal"] else 0.0)
		var mid := _lut_index("two_sided",
			[rough, base.metallic, base.metallic_specular, norm_s],
			[float(pbr_layer), float(spec.get("water_absorb", 0.96)), retention, flags_f],
			[det_layer, 0.5, 0.65, 0.0])
		return {
			"family": "two_sided", "mat_idx": float(mid), "stem": stem,
			"needs_box_uv": not had_tex, "box_freq": _box_freq_for_material(sem_id),
			"is_micro": stem in MICRO_NO_SHADOW_STEMS,
		}

	# Opaque PBR surface (using our 41-material open library!)
	var norm_s := maxf(base.normal_scale if (had_tex and base.normal_enabled) else 0.0, spec_nscale)
	var rough := lerpf(base.roughness, float(spec.get("default_roughness", base.roughness)), 0.35 if had_tex else 0.55)
	var metal := maxf(base.metallic, float(spec.get("default_metallic", 0.0)) * (0.85 if not had_tex else 1.0))
	var polish := maxf(float(spec.get("polish", 0.0)), 1.0 if stem in ["zinc", "iron", "brass", "glass", "ceramic", "springWater"] else 0.0)
	var absorb := float(spec.get("water_absorb", 0.11 if stem in ["roof", "clayTile", "zinc"] else 0.96))
	var retention := float(spec.get("snow_retention", 1.08))
	var det_str := 0.85 if pbr_layer > 0 else 0.0
	var cav_str := 0.80 if pbr_layer > 0 else 0.0
	var mid := _lut_index("opaque",
		[rough, metal, base.metallic_specular, norm_s],
		[float(pbr_layer), absorb, retention, polish],
		[det_layer, det_str, cav_str, 0.0])
	return {
		"family": "opaque", "mat_idx": float(mid), "stem": stem,
		"needs_box_uv": not had_tex, "box_freq": _box_freq_for_material(sem_id),
		"is_micro": stem in MICRO_NO_SHADOW_STEMS,
	}


func _append_subtree_to_builders(root_node: Node3D, root_xf: Transform3D, skip_child_name: String,
		asset_id: String, tile_bucket_fn: Callable, tiles_dict: Dictionary, stats_ref: Dictionary) -> void:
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
			var info := _classify_material(bm, asset_id)
			if info.is_empty():
				stats_ref["unhandled"] = int(stats_ref["unhandled"]) + 1
				push_warning("Bake: unclassified material %s on %s" % [bm.resource_name, nd.name])
				continue
			var family: String = info["family"]
			var is_micro: bool = bool(info.get("is_micro", false))
			var needs_box_uv: bool = bool(info.get("needs_box_uv", false))
			var box_freq: float = float(info.get("box_freq", 0.8))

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

			# Detect 90-degree rotated wall UVs on masonry surfaces (e.g. chamfered corner brick bays)
			# where UV.x runs vertically along world Y instead of horizontally, and normalize cleanly at bake time.
			var swap_masonry_uv := false
			var surf_stem := String(info.get("stem", ""))
			if has_uv and not needs_box_uv and surf_stem in ["brick", "stone"]:
				var sum_u_y := 0.0
				var sum_v_y := 0.0
				var check_tris := mini((src_idx.size() / 3) if not src_idx.is_empty() else (vcount / 3), 256)
				for ti in check_tris:
					var i0 := src_idx[ti * 3] if not src_idx.is_empty() else ti * 3
					var i1 := src_idx[ti * 3 + 1] if not src_idx.is_empty() else ti * 3 + 1
					var i2 := src_idx[ti * 3 + 2] if not src_idx.is_empty() else ti * 3 + 2
					if absf(wnorms[i0].y) > 0.35:
						continue
					var dy1 := absf(wverts[i1].y - wverts[i0].y)
					var dy2 := absf(wverts[i2].y - wverts[i0].y)
					if dy1 > 0.05:
						var duv1 := (src_uv[i1] - src_uv[i0]) * uv_scale
						sum_u_y += absf(duv1.x) * dy1
						sum_v_y += absf(duv1.y) * dy1
					if dy2 > 0.05:
						var duv2 := (src_uv[i2] - src_uv[i0]) * uv_scale
						sum_u_y += absf(duv2.x) * dy2
						sum_v_y += absf(duv2.y) * dy2
				if sum_u_y > sum_v_y * 1.65 and sum_u_y > 0.01:
					swap_masonry_uv = true

			var tri_count := (src_idx.size() / 3) if not src_idx.is_empty() else (vcount / 3)
			var per_tile_tris: Dictionary = {}
			for ti in tri_count:
				var i0 := src_idx[ti * 3] if not src_idx.is_empty() else ti * 3
				var i1 := src_idx[ti * 3 + 1] if not src_idx.is_empty() else ti * 3 + 1
				var i2 := src_idx[ti * 3 + 2] if not src_idx.is_empty() else ti * 3 + 2
				var centroid := (wverts[i0] + wverts[i1] + wverts[i2]) / 3.0
				var tkey: String = tile_bucket_fn.call(centroid, is_micro)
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
			if is_micro:
				stats_ref["micro_tris"] = int(stats_ref.get("micro_tris", 0)) + tri_count

			for tkey: String in per_tile_tris:
				if not tiles_dict.has(tkey):
					var cast_sh := (not tkey.begins_with("terrain_")) and (not tkey.begins_with("micro_"))
					var allow_refl := not tkey.begins_with("micro_")
					tiles_dict[tkey] = {"builders": {}, "aabb": AABB(), "has_aabb": false, "shadow": cast_sh, "allow_reflect": allow_refl}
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
						var wn := wnorms[vi]
						sb.norms.append(wn)
						var uv: Vector2
						var box_tan := Vector3.ZERO
						if needs_box_uv or not has_uv:
							var proj := _box_uv_and_tangent(wp, wn, box_freq)
							uv = proj["uv"]
							box_tan = proj["tan"]
						else:
							uv = src_uv[vi] * uv_scale + uv_off
							if swap_masonry_uv:
								uv = Vector2(uv.y, uv.x)
								box_tan = wn.cross(Vector3.UP).normalized()
						if sb.needs_tangent:
							if needs_box_uv or swap_masonry_uv or not has_t:
								var tvec := box_tan if box_tan.length_squared() > 0.01 else wn.cross(Vector3.RIGHT if absf(wn.x) < 0.9 else Vector3.FORWARD).normalized()
								sb.tangs.append(tvec.x); sb.tangs.append(tvec.y); sb.tangs.append(tvec.z); sb.tangs.append(1.0)
							else:
								var tvec := (rot_tan_basis * Vector3(src_t[vi * 4], src_t[vi * 4 + 1], src_t[vi * 4 + 2])).normalized()
								var tw := src_t[vi * 4 + 3] * (-1.0 if flipped else 1.0)
								sb.tangs.append(tvec.x); sb.tangs.append(tvec.y); sb.tangs.append(tvec.z); sb.tangs.append(tw)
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
	SuperMats.ensure_registry()
	var abs_out := ProjectSettings.globalize_path(OUT_DIR)
	DirAccess.make_dir_recursive_absolute(abs_out)
	var d := DirAccess.open(abs_out)
	if d != null:
		for f in d.get_files():
			if f.ends_with(".res"):
				d.remove(f)

	var tiles: Dictionary = {}
	var dynamics_manifest: Dictionary = {}
	var big_idxs: Array[int] = []
	var stats := {"tris": 0, "micro_tris": 0, "unhandled": 0}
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
				_append_subtree_to_builders(inst, Transform3D.IDENTITY, Cutaway.SHELL_NAME, asset,
					func(_c: Vector3, _m: bool) -> String: return "int", int_dict, stats)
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
					_append_subtree_to_builders(shell, sh_xf, "", asset,
						func(_c: Vector3, _m: bool) -> String: return "sh", sh_dict, stats)
					shell_saved = _save_builders(sh_dict.get("sh", {}).get("builders", {}),
						OUT_DIR.path_join("dyn_%s_shell.res" % skey))
				dynamics_manifest[asset] = {"kind": "cutaway", "interior": int_saved, "shell": shell_saved}
				dyn_bytes += int(int_saved.get("bytes", 0)) + int(shell_saved.get("bytes", 0))
				dyn_surfaces += (int_saved.get("surfaces", []) as Array).size() + (shell_saved.get("surfaces", []) as Array).size()
			else:
				var rig_dict := {}
				_append_subtree_to_builders(inst, Transform3D.IDENTITY, "", asset,
					func(_c: Vector3, _m: bool) -> String: return "body", rig_dict, stats)
				var body_saved := _save_builders(rig_dict.get("body", {}).get("builders", {}),
					OUT_DIR.path_join("dyn_%s.res" % skey))
				dynamics_manifest[asset] = {"kind": "rigid", "body": body_saved}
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
		_append_subtree_to_builders(inst, placement_xf, "", asset,
			func(c: Vector3, is_micro: bool) -> String:
				var b := "micro" if is_micro else ("terrain" if is_terrain else "tile")
				return _tile_key_for_pos(c, b), tiles, stats)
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
		var in_reflect := bool(td.get("allow_reflect", true)) \
				and box.position.z <= REFLECT_Z_MAX and (box.position.z + box.size.z) >= REFLECT_Z_MIN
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
		"version": 3,
		"material_registry": SuperMats.REGISTRY_PATH,
		"material_library_count": SuperMats.registry_material_count(),
		"tile_size": TILE_SIZE,
		"terrain_tile_size": TERRAIN_TILE_SIZE,
		"micro_tile_size": MICRO_TILE_SIZE,
		"static_placements": static_count,
		"baked_dynamic_assets": baked_dyn_count,
		"raw_dynamic_assets": raw_dyn_count,
		"total_surfaces": total_surfaces,
		"dynamic_surfaces": dyn_surfaces,
		"total_triangles": int(stats["tris"]),
		"micro_decoupled_triangles": int(stats["micro_tris"]),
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
	print("BAKE_DONE in %d ms | static=%d baked_dyn=%d raw_dyn=%d unhandled=%d | tiles=%d static_surfs=%d dyn_surfs=%d tris=%d micro_decoupled=%d | LUTs=(op:%d ts:%d em:%d) | mat_lib=%d | total=%.2f MB" % [
		Time.get_ticks_msec() - t0, static_count, baked_dyn_count, raw_dyn_count, int(stats["unhandled"]),
		manifest_tiles.size(), total_surfaces, dyn_surfaces, int(stats["tris"]), int(stats["micro_tris"]),
		(_luts["opaque"]["c0"] as Array).size(), (_luts["two_sided"]["c0"] as Array).size(), (_luts["emissive"]["c0"] as Array).size(),
		SuperMats.registry_material_count(), total_bytes / 1048576.0])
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
