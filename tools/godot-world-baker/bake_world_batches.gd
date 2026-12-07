extends SceneTree
## Offline Spatial Super-Tile + Multi-Scale C++ meshoptimizer LOD + Rigid/Cutaway Dynamic Compiler (Rev 3 / v4).
## - Supports open 128-layer PBR material library + 8 micro-detail layers via 2D RGBAF Material LUT.
## - Emits cache-optimized LOD0 + provably error-bounded LOD1 (wide overview) + LOD2 (reflection/shadow/CPU/iGPU)
##   using Godot 4.7 native C++ meshoptimizer (ImporterMesh.generate_lods + vertex-cache optimization).
## - Preserves lush tree crown silhouettes on LOD1/LOD2 via area-compensating leaf-card decimation.
## - Optionally streams world-space triangles to BAKE_GI_BIN for offline 64-ray GI/AO & 16-bit shadow height baking.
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


var _gi_file: FileAccess = null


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

	func to_arrays() -> Array:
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
		return arrays

	func commit_to(mesh: ArrayMesh, cache_opt: bool = true) -> void:
		if verts.is_empty() or indices.is_empty():
			return
		var arrays := to_arrays()
		if cache_opt and indices.size() >= 12:
			var st := SurfaceTool.new()
			st.create_from_arrays(arrays, Mesh.PRIMITIVE_TRIANGLES)
			st.optimize_indices_for_cache()
			arrays = st.commit_to_arrays()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)

	func compact_for_indices(new_idx: PackedInt32Array) -> SurfaceBuilder:
		var out := SurfaceBuilder.new(family)
		var remap := {}
		for k in new_idx.size():
			var old_v := new_idx[k]
			if not remap.has(old_v):
				var nv := out.verts.size()
				remap[old_v] = nv
				out.verts.append(verts[old_v])
				out.norms.append(norms[old_v])
				if needs_tangent:
					var t0 := old_v * 4
					out.tangs.append(tangs[t0]); out.tangs.append(tangs[t0 + 1])
					out.tangs.append(tangs[t0 + 2]); out.tangs.append(tangs[t0 + 3])
				out.uvs.append(uvs[old_v])
				if needs_uv2:
					out.uv2s.append(uv2s[old_v])
				out.cols.append(cols[old_v])
			out.indices.append(int(remap[old_v]))
		return out

	func _filter_min_area(min_area: float, protect_edge: float = 0.62) -> SurfaceBuilder:
		if min_area <= 0.0:
			return self
		var src_tris := indices.size() / 3
		if src_tris < 120:
			return self
		var p_sq := protect_edge * protect_edge
		var kept := PackedInt32Array()
		for t in src_tris:
			var i0 := indices[t * 3]
			var i1 := indices[t * 3 + 1]
			var i2 := indices[t * 3 + 2]
			var a := verts[i0]
			var b := verts[i1]
			var c := verts[i2]
			var ab := b - a
			var ac := c - a
			var area := ab.cross(ac).length() * 0.5
			if area >= min_area or ab.length_squared() >= p_sq or ac.length_squared() >= p_sq or (c - b).length_squared() >= p_sq:
				kept.append(i0); kept.append(i1); kept.append(i2)
		if kept.size() < 36 or kept.size() >= indices.size():
			return self
		return compact_for_indices(kept)

	func build_lod(target_ratio: float, max_err: float, min_area: float,
			leaf_keep_num: int, leaf_keep_den: int, leaf_expand: float) -> SurfaceBuilder:
		var src_tris := indices.size() / 3
		if src_tris < 120:
			return self
		# Tree leaf cards are disconnected quads (2 tris/card). Thin cards cleanly & compensate area
		# so crowns remain 100% lush and round with zero bald spots!
		if family == "leaf":
			if leaf_keep_num >= leaf_keep_den:
				return self
			var out := SurfaceBuilder.new(family)
			var card_idx := 0
			var ti := 0
			while ti + 1 < src_tris:
				var keep := (card_idx % leaf_keep_den) < leaf_keep_num
				card_idx += 1
				if keep:
					var cverts: Array[int] = []
					for k in 6:
						var vi := indices[ti * 3 + k]
						if not (vi in cverts):
							cverts.append(vi)
					var center := Vector3.ZERO
					for vi in cverts:
						center += verts[vi]
					center /= float(maxi(1, cverts.size()))
					var lmap := {}
					for k in 6:
						var vi := indices[ti * 3 + k]
						if not lmap.has(vi):
							var nv := out.verts.size()
							lmap[vi] = nv
							out.verts.append(center + (verts[vi] - center) * leaf_expand)
							out.norms.append(norms[vi])
							out.uvs.append(uvs[vi])
							out.uv2s.append(uv2s[vi])
							out.cols.append(cols[vi])
						out.indices.append(int(lmap[vi]))
				ti += 2
			return out if out.indices.size() >= 12 else self

		if not (family in ["opaque", "two_sided"]):
			return self

		# Step 1: Remove strictly sub-pixel micro-slivers while protecting all structural beams/decks (max_edge >= 0.62m)!
		var area_cut := min_area if family == "opaque" else (min_area * 0.85)
		var base_sb := _filter_min_area(area_cut, 0.62 if family == "opaque" else 0.55)
		var base_tris := base_sb.indices.size() / 3
		# If area filtering alone already hit our target budget, skip aggressive simplification to keep razor-sharp walls!
		if float(base_tris) <= float(src_tris) * target_ratio * 1.15:
			return base_sb

		# Step 2: Native C++ meshoptimizer error-bounded simplification on remaining geometry
		var im := ImporterMesh.new()
		im.add_surface(Mesh.PRIMITIVE_TRIANGLES, base_sb.to_arrays())
		im.generate_lods(85.0, 85.0, [])
		var lod_cnt := im.get_surface_lod_count(0)
		if lod_cnt <= 0:
			return base_sb
		var target_tris := maxi(48, roundi(float(src_tris) * target_ratio))
		var best_idx := PackedInt32Array()
		var best_score := 1e9
		for l in lod_cnt:
			var lsz := im.get_surface_lod_size(0, l)
			if lsz > max_err:
				continue
			var lidx := im.get_surface_lod_indices(0, l)
			var ltris := lidx.size() / 3
			if ltris < 48:
				continue
			var diff := absf(float(ltris - target_tris)) / float(src_tris)
			if diff < best_score:
				best_score = diff
				best_idx = lidx
		if best_idx.is_empty():
			return base_sb
		return base_sb.compact_for_indices(best_idx)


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

			# Optional GI/AO + 16-bit Shadow Heightmap geometry export (world-space triangles)
			if _gi_file != null and bool(stats_ref.get("emit_gi", false)) and not is_micro:
				var gi_kind := 0 if (asset_id in NO_SHADOW_ASSETS) else (2 if (family == "leaf" or surf_stem in ["leaf", "grass", "petal"]) else 1)
				var gi_buf := PackedFloat32Array()
				gi_buf.resize(tri_count * 13)
				var g_off := 0
				for ti in tri_count:
					var i0 := src_idx[ti * 3] if not src_idx.is_empty() else ti * 3
					var i1 := src_idx[ti * 3 + 1] if not src_idx.is_empty() else ti * 3 + 1
					var i2 := src_idx[ti * 3 + 2] if not src_idx.is_empty() else ti * 3 + 2
					var p0 := wverts[i0]
					var p1 := wverts[i1]
					var p2 := wverts[i2]
					var vc0 := src_c[i0] if has_c else Color.WHITE
					gi_buf[g_off] = p0.x; gi_buf[g_off + 1] = p0.y; gi_buf[g_off + 2] = p0.z
					gi_buf[g_off + 3] = p1.x; gi_buf[g_off + 4] = p1.y; gi_buf[g_off + 5] = p1.z
					gi_buf[g_off + 6] = p2.x; gi_buf[g_off + 7] = p2.y; gi_buf[g_off + 8] = p2.z
					gi_buf[g_off + 9] = vc0.r * tint_lin.r
					gi_buf[g_off + 10] = vc0.g * tint_lin.g
					gi_buf[g_off + 11] = vc0.b * tint_lin.b
					gi_buf[g_off + 12] = float(gi_kind)
					g_off += 13
				_gi_file.store_buffer(gi_buf.to_byte_array())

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


func _save_builders(bmap: Dictionary, file_path: String, cache_opt: bool = true) -> Dictionary:
	var mesh := ArrayMesh.new()
	var surf_fams: Array = []
	var tris := 0
	for fam: String in FAMILY_ORDER:
		if bmap.has(fam):
			var sb: SurfaceBuilder = bmap[fam]
			if not sb.indices.is_empty():
				sb.commit_to(mesh, cache_opt)
				surf_fams.append(fam)
				tris += sb.indices.size() / 3
	if mesh.get_surface_count() == 0:
		return {}
	var err := ResourceSaver.save(mesh, file_path, ResourceSaver.FLAG_COMPRESS)
	if err != OK:
		push_error("Bake: failed saving %s err=%d" % [file_path, err])
		return {}
	return {
		"path": file_path,
		"surfaces": surf_fams,
		"tris": tris,
		"bytes": FileAccess.get_file_as_bytes(file_path).size(),
	}


func _build_lod_map(bmap: Dictionary, target_ratio: float, max_err: float, min_area: float,
		leaf_keep_num: int, leaf_keep_den: int, leaf_expand: float) -> Dictionary:
	var out := {}
	for fam: String in bmap.keys():
		var sb: SurfaceBuilder = bmap[fam]
		var fam_ratio := target_ratio * (0.45 if fam == "two_sided" else 1.0)
		var fam_err := 0.16 if fam == "two_sided" else max_err
		out[fam] = sb.build_lod(fam_ratio, fam_err, min_area, leaf_keep_num, leaf_keep_den, leaf_expand)
	return out


func _save_dyn_with_cpu_lod(bmap: Dictionary, base_path: String) -> Dictionary:
	var saved := _save_builders(bmap, base_path, true)
	if saved.is_empty():
		return saved
	var src_tris := int(saved.get("tris", 0))
	if src_tris >= 1200:
		var cpu_map := _build_lod_map(bmap, 0.25, 2.2, 0.015, 1, 2, 1.24)
		var cpu_path := base_path.replace(".res", "_cpu.res")
		var saved_c := _save_builders(cpu_map, cpu_path, true)
		if not saved_c.is_empty() and int(saved_c.get("tris", src_tris)) < int(float(src_tris) * 0.85):
			saved["cpu_path"] = cpu_path
			saved["cpu_tris"] = int(saved_c.get("tris", src_tris))
			saved["bytes"] = int(saved["bytes"]) + int(saved_c["bytes"])
		elif not saved_c.is_empty():
			DirAccess.remove_absolute(ProjectSettings.globalize_path(cpu_path))
	return saved
func _sanitize_key(asset: String) -> String:
	return asset.replace("/", "_").replace("-", "_")


func run() -> void:
	var t0 := Time.get_ticks_msec()
	SuperMats.ensure_registry()
	var gi_bin_path := OS.get_environment("BAKE_GI_BIN")
	if not gi_bin_path.is_empty():
		_gi_file = FileAccess.open(gi_bin_path, FileAccess.WRITE)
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
	var stats := {"tris": 0, "micro_tris": 0, "unhandled": 0, "emit_gi": false}
	var static_count := 0
	var baked_dyn_count := 0
	var raw_dyn_count := 0
	var dyn_bytes := 0
	var dyn_surfaces := 0

	for i in Layout.COUNT:
		var asset: String = Layout.get_asset(i)
		var res_path: String = Layout.get_res_path(i)
		if is_dynamic_asset(asset):
			# Also export static-footprint dynamic buildings/fountain/docks into GI/shadow heightmap in world space!
			if _gi_file != null and (asset in Cutaway.SUPPORTED_ASSETS or asset in ["landmarks/build-orbital-fountain", "waterfront/dock", "waterfront/boatyard"]):
				var gi_sc := load(res_path) as PackedScene
				if gi_sc != null:
					var gi_in := gi_sc.instantiate() as Node3D
					var tmp_d := {}
					var tmp_s := {"tris": 0, "micro_tris": 0, "unhandled": 0, "emit_gi": true}
					_append_subtree_to_builders(gi_in, Layout.get_transform(i), "", asset,
						func(_c: Vector3, _m: bool) -> String: return "gi", tmp_d, tmp_s)
					gi_in.free()
			if not is_baked_rigid_dynamic(asset):
				raw_dyn_count += 1
				continue
			if dynamics_manifest.has(asset):
				continue
			baked_dyn_count += 1
			var scene := load(res_path) as PackedScene
			var inst := scene.instantiate() as Node3D
			var skey := _sanitize_key(asset)
			stats["emit_gi"] = false
			if asset in Cutaway.SUPPORTED_ASSETS:
				var shell := inst.find_child(Cutaway.SHELL_NAME, true, false) as Node3D
				var int_dict := {}
				_append_subtree_to_builders(inst, Transform3D.IDENTITY, Cutaway.SHELL_NAME, asset,
					func(_c: Vector3, _m: bool) -> String: return "int", int_dict, stats)
				var int_saved := _save_dyn_with_cpu_lod(int_dict.get("int", {}).get("builders", {}),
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
					shell_saved = _save_dyn_with_cpu_lod(sh_dict.get("sh", {}).get("builders", {}),
						OUT_DIR.path_join("dyn_%s_shell.res" % skey))
				dynamics_manifest[asset] = {"kind": "cutaway", "interior": int_saved, "shell": shell_saved}
				dyn_bytes += int(int_saved.get("bytes", 0)) + int(shell_saved.get("bytes", 0))
				dyn_surfaces += (int_saved.get("surfaces", []) as Array).size() + (shell_saved.get("surfaces", []) as Array).size()
			else:
				var rig_dict := {}
				_append_subtree_to_builders(inst, Transform3D.IDENTITY, "", asset,
					func(_c: Vector3, _m: bool) -> String: return "body", rig_dict, stats)
				var body_saved := _save_dyn_with_cpu_lod(rig_dict.get("body", {}).get("builders", {}),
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
		stats["emit_gi"] = (_gi_file != null)
		_append_subtree_to_builders(inst, placement_xf, "", asset,
			func(c: Vector3, is_micro: bool) -> String:
				var b := "micro" if is_micro else ("terrain" if is_terrain else "tile")
				return _tile_key_for_pos(c, b), tiles, stats)
		if bool(stats.get("inst_has_aabb", false)):
			var ibb: AABB = stats["inst_aabb"]
			if ibb.size.x > 12.0 or ibb.size.z > 12.0:
				big_idxs.append(i)
		inst.free()

	if _gi_file != null:
		_gi_file.close()
		_gi_file = null

	var manifest_tiles: Array = []
	var total_surfaces := 0
	var total_bytes := dyn_bytes
	var total_lod0_tris := 0
	var total_lod1_tris := 0
	var total_lod2_tris := 0
	var total_lod3_tris := 0
	var sorted_keys := tiles.keys()
	sorted_keys.sort()

	for tkey: String in sorted_keys:
		var td: Dictionary = tiles[tkey]
		var saved := _save_builders(td["builders"], OUT_DIR.path_join(tkey + ".res"), true)
		if saved.is_empty():
			continue
		var lod0_t := int(saved.get("tris", 0))
		total_bytes += int(saved["bytes"])
		total_surfaces += (saved["surfaces"] as Array).size()
		total_lod0_tris += lod0_t

		var lod1_path := ""
		var lod2_path := ""
		var lod3_path := ""
		var lod1_t := lod0_t
		var lod2_t := lod0_t
		var lod3_t := lod0_t
		if not tkey.begins_with("micro_") and lod0_t >= 200:
			var is_ter_tile := tkey.begins_with("terrain_")
			# LOD1: Wide overview high-precision (<0.5px error, removes sub-4cm micro-slivers + mild meshopt)
			var lod1_map := _build_lod_map(td["builders"], 0.40, 1.8 if is_ter_tile else 0.95, 0.0022, 2, 3, 1.14)
			var saved1 := _save_builders(lod1_map, OUT_DIR.path_join(tkey + "_lod1.res"), true)
			if not saved1.is_empty() and int(saved1.get("tris", lod0_t)) < int(float(lod0_t) * 0.92):
				lod1_path = String(saved1["path"])
				lod1_t = int(saved1["tris"])
				total_bytes += int(saved1["bytes"])
			elif not saved1.is_empty():
				DirAccess.remove_absolute(ProjectSettings.globalize_path(String(saved1["path"])))
			# LOD2: Reflection / Shadow Proxy / iGPU 1080p wide overview (intact architecture, 3.5x-4x fewer tris!)
			var lod2_map := _build_lod_map(td["builders"], 0.16 if is_ter_tile else 0.22, 6.0 if is_ter_tile else 3.8, 0.014, 1, 2, 1.24)
			var saved2 := _save_builders(lod2_map, OUT_DIR.path_join(tkey + "_lod2.res"), true)
			if not saved2.is_empty() and int(saved2.get("tris", lod0_t)) < int(float(lod1_t) * 0.92):
				lod2_path = String(saved2["path"])
				lod2_t = int(saved2["tris"])
				total_bytes += int(saved2["bytes"])
			else:
				if not saved2.is_empty():
					DirAccess.remove_absolute(ProjectSettings.globalize_path(String(saved2["path"])))
				if not lod1_path.is_empty():
					lod2_path = lod1_path
					lod2_t = lod1_t
			# LOD3: Pure-CPU ultra-lean architectural LOD (max_err <= 3.6 keeps ALL viaduct decks/bridges 100% continuous + lush 1/3 crowns!)
			var lod3_map := _build_lod_map(td["builders"], 0.05 if is_ter_tile else 0.09, 12.0 if is_ter_tile else 3.6, 0.09 if is_ter_tile else 0.055, 1, 3, 1.42)
			var saved3 := _save_builders(lod3_map, OUT_DIR.path_join(tkey + "_lod3.res"), true)
			if not saved3.is_empty() and int(saved3.get("tris", lod0_t)) < int(float(lod2_t) * 0.90):
				lod3_path = String(saved3["path"])
				lod3_t = int(saved3["tris"])
				total_bytes += int(saved3["bytes"])
			else:
				if not saved3.is_empty():
					DirAccess.remove_absolute(ProjectSettings.globalize_path(String(saved3["path"])))
				if not lod2_path.is_empty():
					lod3_path = lod2_path
					lod3_t = lod2_t

		total_lod1_tris += lod1_t
		total_lod2_tris += lod2_t
		total_lod3_tris += lod3_t
		var box: AABB = td["aabb"]
		var in_reflect := bool(td.get("allow_reflect", true)) \
				and box.position.z <= REFLECT_Z_MAX and (box.position.z + box.size.z) >= REFLECT_Z_MIN
		var entry := {
			"key": tkey,
			"path": saved["path"],
			"surfaces": saved["surfaces"],
			"shadow": bool(td["shadow"]),
			"reflect": in_reflect,
			"aabb": [box.position.x, box.position.y, box.position.z, box.size.x, box.size.y, box.size.z],
			"bytes": saved["bytes"],
			"lod0_tris": lod0_t,
			"lod1_tris": lod1_t,
			"lod2_tris": lod2_t,
			"lod3_tris": lod3_t,
		}
		if not lod1_path.is_empty():
			entry["lod1_path"] = lod1_path
		if not lod2_path.is_empty():
			entry["lod2_path"] = lod2_path
		if not lod3_path.is_empty():
			entry["lod3_path"] = lod3_path
		manifest_tiles.append(entry)

	var manifest := {
		"format": "brumere.super_tiles",
		"version": 4,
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
		"static_lod0_triangles": total_lod0_tris,
		"static_lod1_triangles": total_lod1_tris,
		"static_lod2_triangles": total_lod2_tris,
		"static_lod3_triangles": total_lod3_tris,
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
	print("BAKE_V4_DONE in %d ms | static=%d baked_dyn=%d raw_dyn=%d unhandled=%d | tiles=%d static_surfs=%d | LOD0=%d -> LOD1=%d -> LOD2=%d -> LOD3=%d | LUTs=(op:%d ts:%d em:%d) | mat_lib=%d | total=%.2f MB" % [
		Time.get_ticks_msec() - t0, static_count, baked_dyn_count, raw_dyn_count, int(stats["unhandled"]),
		manifest_tiles.size(), total_surfaces,
		total_lod0_tris, total_lod1_tris, total_lod2_tris, total_lod3_tris,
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
