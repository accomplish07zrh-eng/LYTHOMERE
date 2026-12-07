class_name ResidentCrowd
extends Node3D
## GPU-Instanced MultiMesh Crowd Renderer for Aureth World Residents (Rev-3: 1 -> 10,000+ residents).
## - Groups all live residents sharing an atlas Texture2D page into ONE MultiMeshInstance3D draw call.
## - Zero per-instance shader uniforms -> completely eliminates Godot GLES3 4096 UBO hardware overflow!
## - World position stored in 32-bit MultiMesh instance transform (zero WebGL 2.0 FP16 rounding jitter).
## - 2D-tiled RGBAF data texture (STRIDE=1024 x 7*bands) -> 10,000 residents pack cleanly into 1024x70
##   (100% core OpenGL 3.3 / WebGL 2.0 MAX_TEXTURE_SIZE=4096 safe, ~1.1 MB total!).
## - Hardware-aware dual-tier shader: Occlusion-Aware Bidirectional Optical Flow on discrete GPU,
##   WorldLightCache-powered unshaded full-fidelity shader on Radeon 610M iGPU & Pure CPU!
## - Supports BOTH Node-based CharacterBillboard residents (100% zero-regression gameplay API)
##   AND flat data-oriented bulk updates (`bulk_update_page`) for 1 -> 10,000 crowd scalability.

const CROWD_SHADER := preload("res://characters/resident_crowd.gdshader")
const CROWD_SHADER_CPU := preload("res://characters/resident_crowd_cpu.gdshader")
const Finish := preload("res://assets/world/town_finish.gd")
const SuperMats := preload("res://assets/world/super_tile_materials.gd")
const Tier := preload("res://assets/world/render_tier.gd")
const AtlasPack := preload("res://characters/resident_atlas_pack.gd")

const DATA_ROWS := 7
const DATA_STRIDE := 1024
const FLOATS_PER_SLOT := DATA_ROWS * 4
const INITIAL_CAPACITY := 32

static var _unit_quad: QuadMesh

var _buckets: Dictionary = {}        # Texture2D -> Bucket
var _resident_bucket: Dictionary = {} # int(rid) -> Bucket
var riverside_motion_tick: int = 0


class Bucket extends RefCounted:
	var page: Texture2D
	var mmi: MultiMeshInstance3D
	var mm: MultiMesh
	var mat: ShaderMaterial
	var capacity: int = INITIAL_CAPACITY
	var tex_w: int = INITIAL_CAPACITY
	var tex_h: int = DATA_ROWS
	var count: int = 0
	var floats: PackedFloat32Array
	var img: Image
	var tex: ImageTexture
	var rid_to_slot: Dictionary = {} # int -> int
	var slot_to_rid: PackedInt64Array
	var positions: PackedVector3Array
	var pos_init: PackedByteArray
	var dirty: bool = false
	var bounds_dirty: bool = false

	func _init(p_page: Texture2D, unit_quad: QuadMesh, parent: Node3D) -> void:
		page = p_page
		_recompute_dims(capacity)
		floats = PackedFloat32Array()
		floats.resize(tex_w * tex_h * 4)
		slot_to_rid = PackedInt64Array()
		slot_to_rid.resize(capacity)
		positions = PackedVector3Array()
		positions.resize(capacity)
		pos_init = PackedByteArray()
		pos_init.resize(capacity)
		img = Image.create_from_data(tex_w, tex_h, false, Image.FORMAT_RGBAF, floats.to_byte_array())
		tex = ImageTexture.create_from_image(img)

		var fast_tier := Tier.is_cpu() or Tier.is_igpu()
		mat = ShaderMaterial.new()
		mat.shader = CROWD_SHADER_CPU if fast_tier else CROWD_SHADER
		mat.set_shader_parameter("atlas_tex", page)
		mat.set_shader_parameter("crowd_data", tex)
		if fast_tier:
			SuperMats.register_light_cache_material(mat)
		else:
			mat.set_shader_parameter("shelter_map", Finish.SHELTER)
			mat.set_shader_parameter("sky_map", Finish.SKY)
			mat.set_shader_parameter("lamp_map", Finish.LAMPS)
			mat.set_shader_parameter("shift_map", Finish.SHIFTS)
			Finish._bind_room_lights(mat)

		mm = MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = unit_quad
		mm.instance_count = capacity
		mm.visible_instance_count = 0
		mm.custom_aabb = AABB(Vector3(-120.0, -4.0, -100.0), Vector3(260.0, 48.0, 200.0))

		mmi = MultiMeshInstance3D.new()
		mmi.name = "CrowdPage_%d" % page.get_instance_id()
		mmi.multimesh = mm
		mmi.material_override = mat
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED if Tier.is_gpu() else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mmi.extra_cull_margin = 2.0
		mmi.layers = 1 | AtlasPack.CHARACTER_LIGHT_LAYER
		mmi.visible = false
		parent.add_child(mmi)

	func _recompute_dims(cap: int) -> void:
		tex_w = mini(cap, DATA_STRIDE)
		var bands := maxi(1, ceili(float(cap) / float(DATA_STRIDE)))
		tex_h = bands * DATA_ROWS

	func ensure_capacity(needed: int) -> void:
		if needed <= capacity:
			return
		var new_cap := capacity
		while new_cap < needed:
			new_cap = maxi(new_cap * 2, DATA_STRIDE if new_cap >= 512 else new_cap * 2)
		if new_cap > DATA_STRIDE:
			# Align multi-band capacities cleanly to multiples of DATA_STRIDE (1024)
			new_cap = ceili(float(new_cap) / float(DATA_STRIDE)) * DATA_STRIDE
		var old_w := tex_w
		var new_w := mini(new_cap, DATA_STRIDE)
		var new_bands := maxi(1, ceili(float(new_cap) / float(DATA_STRIDE)))
		var new_h := new_bands * DATA_ROWS
		var new_floats := PackedFloat32Array()
		new_floats.resize(new_w * new_h * 4)
		for s in count:
			var col := s & 1023
			var band := s >> 10
			var base_row := band * DATA_ROWS
			for row in DATA_ROWS:
				var o := ((base_row + row) * old_w + col) * 4
				var n := ((base_row + row) * new_w + col) * 4
				new_floats[n] = floats[o]
				new_floats[n + 1] = floats[o + 1]
				new_floats[n + 2] = floats[o + 2]
				new_floats[n + 3] = floats[o + 3]
		floats = new_floats
		slot_to_rid.resize(new_cap)
		positions.resize(new_cap)
		pos_init.resize(new_cap)
		capacity = new_cap
		tex_w = new_w
		tex_h = new_h
		mm.instance_count = new_cap
		for s in count:
			mm.set_instance_transform(s, Transform3D(Basis.IDENTITY, positions[s]))
		img = Image.create_from_data(tex_w, tex_h, false, Image.FORMAT_RGBAF, floats.to_byte_array())
		tex = ImageTexture.create_from_image(img)
		mat.set_shader_parameter("crowd_data", tex)
		dirty = true

	func write_slot(slot: int, world_pos: Vector3, r0: Vector4, r1: Vector4, r2: Vector4,
			r3: Vector4, r4: Vector4, r5: Vector4, r6: Vector4) -> void:
		var moved := (pos_init[slot] == 0) or ((positions[slot] - world_pos).length_squared() > 0.00001)
		if moved:
			pos_init[slot] = 1
			positions[slot] = world_pos
			mm.set_instance_transform(slot, Transform3D(Basis.IDENTITY, world_pos))
			bounds_dirty = true
		var col := slot & 1023
		var base_row := (slot >> 10) * DATA_ROWS
		_set_row_xy(col, base_row + 0, r0)
		_set_row_xy(col, base_row + 1, r1)
		_set_row_xy(col, base_row + 2, r2)
		_set_row_xy(col, base_row + 3, r3)
		_set_row_xy(col, base_row + 4, r4)
		_set_row_xy(col, base_row + 5, r5)
		_set_row_xy(col, base_row + 6, r6)
		dirty = true

	func _set_row_xy(col: int, row_y: int, v: Vector4) -> void:
		var off := (row_y * tex_w + col) * 4
		floats[off] = v.x
		floats[off + 1] = v.y
		floats[off + 2] = v.z
		floats[off + 3] = v.w

	func remove_rid(rid: int) -> void:
		if not rid_to_slot.has(rid):
			return
		var slot: int = rid_to_slot[rid]
		rid_to_slot.erase(rid)
		var last := count - 1
		if slot != last:
			var moved_rid := slot_to_rid[last]
			slot_to_rid[slot] = moved_rid
			rid_to_slot[moved_rid] = slot
			positions[slot] = positions[last]
			pos_init[slot] = pos_init[last]
			mm.set_instance_transform(slot, Transform3D(Basis.IDENTITY, positions[slot]))
			var d_col := slot & 1023
			var d_base := (slot >> 10) * DATA_ROWS
			var s_col := last & 1023
			var s_base := (last >> 10) * DATA_ROWS
			for row in DATA_ROWS:
				var dst := ((d_base + row) * tex_w + d_col) * 4
				var src := ((s_base + row) * tex_w + s_col) * 4
				floats[dst] = floats[src]
				floats[dst + 1] = floats[src + 1]
				floats[dst + 2] = floats[src + 2]
				floats[dst + 3] = floats[src + 3]
		pos_init[last] = 0
		count = last
		dirty = true
		bounds_dirty = true

	func flush() -> void:
		if not dirty:
			return
		dirty = false
		mm.visible_instance_count = count
		if count <= 0:
			mmi.visible = false
			return
		mmi.visible = true
		img.set_data(tex_w, tex_h, false, Image.FORMAT_RGBAF, floats.to_byte_array())
		tex.update(img)
		if bounds_dirty:
			bounds_dirty = false
			var p0 := positions[0]
			var lo := p0
			var hi := p0
			for s in range(1, count):
				var p := positions[s]
				lo.x = minf(lo.x, p.x); lo.y = minf(lo.y, p.y); lo.z = minf(lo.z, p.z)
				hi.x = maxf(hi.x, p.x); hi.y = maxf(hi.y, p.y); hi.z = maxf(hi.z, p.z)
			mm.custom_aabb = AABB(lo - Vector3(2.5, 1.0, 2.5), (hi - lo) + Vector3(5.0, 4.5, 5.0))


static func _get_unit_quad() -> QuadMesh:
	if _unit_quad == null:
		_unit_quad = QuadMesh.new()
		_unit_quad.size = Vector2(1.0, 1.0)
	return _unit_quad


func upsert_resident(rid: int, page: Texture2D, world_pos: Vector3,
		r0_quad: Vector4, r1_uv_a: Vector4, r2_uv_b: Vector4, r3_shift_b: Vector4,
		r4_anim: Vector4, r5_tint_turn: Vector4, r6_life: Vector4) -> void:
	if page == null:
		unregister_resident(rid)
		return
	var prev_bucket: Bucket = _resident_bucket.get(rid)
	var bucket: Bucket = _buckets.get(page)
	if bucket == null:
		bucket = Bucket.new(page, _get_unit_quad(), self)
		_buckets[page] = bucket
	if prev_bucket != null and prev_bucket != bucket:
		prev_bucket.remove_rid(rid)
	var slot: int
	if bucket.rid_to_slot.has(rid):
		slot = bucket.rid_to_slot[rid]
		if world_pos.z >= -26.0 and world_pos.z <= 46.0:
			if (bucket.positions[slot] - world_pos).length_squared() > 0.0025:
				riverside_motion_tick += 1
	else:
		bucket.ensure_capacity(bucket.count + 1)
		slot = bucket.count
		bucket.count += 1
		bucket.rid_to_slot[rid] = slot
		bucket.slot_to_rid[slot] = rid
		_resident_bucket[rid] = bucket
		bucket.bounds_dirty = true
		if world_pos.z >= -26.0 and world_pos.z <= 46.0:
			riverside_motion_tick += 1
	bucket.write_slot(slot, world_pos, r0_quad, r1_uv_a, r2_uv_b, r3_shift_b, r4_anim, r5_tint_turn, r6_life)


## Data-Oriented Bulk Update API (Rev-3): drives 1 -> 10,000+ live animated agents on a single atlas page
## using flat PackedArrays with ZERO per-agent Node3D or Dictionary overhead!
## `xform_buf` holds 12 floats/agent (row-major 3x4 Transform3D), `data_rows` holds 7 contiguous rows per slot.
func bulk_set_page_agents(page: Texture2D, agent_count: int, xform_buf: PackedFloat32Array,
		r0s: PackedVector4Array, r1s: PackedVector4Array, r2s: PackedVector4Array,
		r3s: PackedVector4Array, r4s: PackedVector4Array, r5s: PackedVector4Array,
		r6s: PackedVector4Array, bounds: AABB) -> void:
	if page == null or agent_count <= 0:
		return
	var bucket: Bucket = _buckets.get(page)
	if bucket == null:
		bucket = Bucket.new(page, _get_unit_quad(), self)
		_buckets[page] = bucket
	bucket.ensure_capacity(agent_count)
	bucket.count = agent_count
	var tw := bucket.tex_w
	var fl := bucket.floats
	for s in agent_count:
		var col := s & 1023
		var base_row := (s >> 10) * DATA_ROWS
		var v0 := r0s[s]; var o0 := ((base_row + 0) * tw + col) * 4
		fl[o0] = v0.x; fl[o0 + 1] = v0.y; fl[o0 + 2] = v0.z; fl[o0 + 3] = v0.w
		var v1 := r1s[s]; var o1 := ((base_row + 1) * tw + col) * 4
		fl[o1] = v1.x; fl[o1 + 1] = v1.y; fl[o1 + 2] = v1.z; fl[o1 + 3] = v1.w
		var v2 := r2s[s]; var o2 := ((base_row + 2) * tw + col) * 4
		fl[o2] = v2.x; fl[o2 + 1] = v2.y; fl[o2 + 2] = v2.z; fl[o2 + 3] = v2.w
		var v3 := r3s[s]; var o3 := ((base_row + 3) * tw + col) * 4
		fl[o3] = v3.x; fl[o3 + 1] = v3.y; fl[o3 + 2] = v3.z; fl[o3 + 3] = v3.w
		var v4 := r4s[s]; var o4 := ((base_row + 4) * tw + col) * 4
		fl[o4] = v4.x; fl[o4 + 1] = v4.y; fl[o4 + 2] = v4.z; fl[o4 + 3] = v4.w
		var v5 := r5s[s]; var o5 := ((base_row + 5) * tw + col) * 4
		fl[o5] = v5.x; fl[o5 + 1] = v5.y; fl[o5 + 2] = v5.z; fl[o5 + 3] = v5.w
		var v6 := r6s[s]; var o6 := ((base_row + 6) * tw + col) * 4
		fl[o6] = v6.x; fl[o6 + 1] = v6.y; fl[o6 + 2] = v6.z; fl[o6 + 3] = v6.w
	if xform_buf.size() == bucket.capacity * 12:
		bucket.mm.buffer = xform_buf
	else:
		var padded := PackedFloat32Array()
		padded.resize(bucket.capacity * 12)
		var copy_n := mini(xform_buf.size(), padded.size())
		for k in copy_n:
			padded[k] = xform_buf[k]
		bucket.mm.buffer = padded
	bucket.mm.visible_instance_count = agent_count
	bucket.mm.custom_aabb = bounds
	bucket.mmi.visible = true
	bucket.img.set_data(bucket.tex_w, bucket.tex_h, false, Image.FORMAT_RGBAF, fl.to_byte_array())
	bucket.tex.update(bucket.img)
	bucket.dirty = false
	bucket.bounds_dirty = false


func clear_all_buckets() -> void:
	for b: Bucket in _buckets.values():
		if is_instance_valid(b.mmi):
			b.mmi.queue_free()
	_buckets.clear()
	_resident_bucket.clear()


func unregister_resident(rid: int) -> void:
	var bucket: Bucket = _resident_bucket.get(rid)
	if bucket == null:
		return
	bucket.remove_rid(rid)
	_resident_bucket.erase(rid)


func flush() -> void:
	var dead_pages: Array = []
	for page_key in _buckets.keys():
		var b: Bucket = _buckets[page_key]
		if b.count <= 0:
			if is_instance_valid(b.mmi):
				b.mmi.queue_free()
			dead_pages.append(page_key)
		else:
			b.flush()
	for page_key in dead_pages:
		_buckets.erase(page_key)


func _process(_delta: float) -> void:
	flush()


func active_resident_count() -> int:
	var total := 0
	for b: Bucket in _buckets.values():
		total += b.count
	return total


func active_bucket_count() -> int:
	var n := 0
	for b: Bucket in _buckets.values():
		if b.count > 0:
			n += 1
	return n


func bucket_stats() -> Dictionary:
	var per_page := []
	var total := 0
	for b: Bucket in _buckets.values():
		if b.count > 0:
			total += b.count
			per_page.append({
				"count": b.count,
				"capacity": b.capacity,
				"tex_size": [b.tex_w, b.tex_h],
			})
	return {"total_residents": total, "active_buckets": per_page.size(), "buckets": per_page}
