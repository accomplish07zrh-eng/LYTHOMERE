class_name ResidentCrowd
extends Node3D
## GPU-Instanced MultiMesh Crowd Renderer for Aureth World Residents (1 -> 1,000+ residents).
## - Groups all live residents sharing an atlas Texture2D page into ONE MultiMeshInstance3D draw call.
## - Zero per-instance shader uniforms -> completely eliminates Godot GLES3 4096 UBO hardware overflow!
## - World position stored in 32-bit MultiMesh instance transform (zero WebGL 2.0 FP16 rounding jitter).
## - Frame rects, optical-flow alignment, secondary motion & bespoke per-resident life signatures
##   packed into a compact (capacity x 7) RGBAF data texture updated via single ImageTexture.update().
## - Supports live river reflections (layer 1), directional shadows, and full world 3D optical fusion.

const CROWD_SHADER := preload("res://characters/resident_crowd.gdshader")
const Finish := preload("res://assets/world/town_finish.gd")
const AtlasPack := preload("res://characters/resident_atlas_pack.gd")

const DATA_ROWS := 7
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
	var count: int = 0
	var floats: PackedFloat32Array
	var img: Image
	var tex: ImageTexture
	var rid_to_slot: Dictionary = {} # int -> int
	var slot_to_rid: PackedInt64Array
	var positions: PackedVector3Array
	var dirty: bool = false
	var bounds_dirty: bool = false

	func _init(p_page: Texture2D, unit_quad: QuadMesh, parent: Node3D) -> void:
		page = p_page
		floats = PackedFloat32Array()
		floats.resize(capacity * FLOATS_PER_SLOT)
		slot_to_rid = PackedInt64Array()
		slot_to_rid.resize(capacity)
		positions = PackedVector3Array()
		positions.resize(capacity)
		img = Image.create_from_data(capacity, DATA_ROWS, false, Image.FORMAT_RGBAF, floats.to_byte_array())
		tex = ImageTexture.create_from_image(img)

		mat = ShaderMaterial.new()
		mat.shader = CROWD_SHADER
		mat.set_shader_parameter("atlas_tex", page)
		mat.set_shader_parameter("crowd_data", tex)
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
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		mmi.extra_cull_margin = 2.0
		mmi.layers = 1 | AtlasPack.CHARACTER_LIGHT_LAYER
		mmi.visible = false
		parent.add_child(mmi)

	func ensure_capacity(needed: int) -> void:
		if needed <= capacity:
			return
		var new_cap := capacity
		while new_cap < needed:
			new_cap *= 2
		# Re-pack row-major (width=capacity, height=DATA_ROWS) into (width=new_cap, height=DATA_ROWS)
		var new_floats := PackedFloat32Array()
		new_floats.resize(new_cap * FLOATS_PER_SLOT)
		for row in DATA_ROWS:
			var old_row_off := row * capacity * 4
			var new_row_off := row * new_cap * 4
			for s in count:
				var o := old_row_off + s * 4
				var n := new_row_off + s * 4
				new_floats[n] = floats[o]
				new_floats[n + 1] = floats[o + 1]
				new_floats[n + 2] = floats[o + 2]
				new_floats[n + 3] = floats[o + 3]
		floats = new_floats
		slot_to_rid.resize(new_cap)
		positions.resize(new_cap)
		capacity = new_cap
		mm.instance_count = new_cap
		# Restore existing 3D transforms after MultiMesh resize
		for s in count:
			mm.set_instance_transform(s, Transform3D(Basis.IDENTITY, positions[s]))
		img = Image.create_from_data(capacity, DATA_ROWS, false, Image.FORMAT_RGBAF, floats.to_byte_array())
		tex = ImageTexture.create_from_image(img)
		mat.set_shader_parameter("crowd_data", tex)
		dirty = true

	func write_slot(slot: int, world_pos: Vector3, r0: Vector4, r1: Vector4, r2: Vector4,
			r3: Vector4, r4: Vector4, r5: Vector4, r6: Vector4) -> void:
		var moved := (positions[slot] - world_pos).length_squared() > 0.00001
		positions[slot] = world_pos
		mm.set_instance_transform(slot, Transform3D(Basis.IDENTITY, world_pos))
		_set_row(slot, 0, r0)
		_set_row(slot, 1, r1)
		_set_row(slot, 2, r2)
		_set_row(slot, 3, r3)
		_set_row(slot, 4, r4)
		_set_row(slot, 5, r5)
		_set_row(slot, 6, r6)
		dirty = true
		if moved:
			bounds_dirty = true

	func _set_row(slot: int, row: int, v: Vector4) -> void:
		var off := (row * capacity + slot) * 4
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
			mm.set_instance_transform(slot, Transform3D(Basis.IDENTITY, positions[slot]))
			for row in DATA_ROWS:
				var dst := (row * capacity + slot) * 4
				var src := (row * capacity + last) * 4
				floats[dst] = floats[src]
				floats[dst + 1] = floats[src + 1]
				floats[dst + 2] = floats[src + 2]
				floats[dst + 3] = floats[src + 3]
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
		img.set_data(capacity, DATA_ROWS, false, Image.FORMAT_RGBAF, floats.to_byte_array())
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
	return _resident_bucket.size()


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
			per_page.append({"count": b.count, "capacity": b.capacity})
	return {"total_residents": total, "active_buckets": per_page.size(), "buckets": per_page}
