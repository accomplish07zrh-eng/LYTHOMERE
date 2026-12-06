extends Node2D

const SAMPLE := [
	["whale-maid", "idle", "front-left"],
	["whale-maid", "wave", "front-left"],
	["whale-maid", "idle", "front-left"],
	["whale-maid", "walk", "front"],
	["whale-maid", "run", "right"],
	["whale-maid", "curtsey", "front-left"],
	["wenxin-wheelchair", "run", "front-left"],
	["gpt", "idle", "back-right"],
]
const INDEX_FORMAT := "lythomere.godot-resident-runtime"
const CLIP_FORMAT := "lythomere.godot-resident-clip"

var root: String
var on_web := OS.has_feature("web")
var pages: Array[Texture2D] = []
var sprite: Sprite2D
var caption: Label
var clip_count := 0
var frame_count := 0
var page_count := 0


func _ready() -> void:
	if on_web:
		root = JavaScriptBridge.eval("new URL('resident-runtime/', location.href).href")
	else:
		var args := OS.get_cmdline_user_args()
		if args.is_empty():
			fail("Pass the resident-runtime directory after --")
			return
		root = args[0]
	var index := await read_json(root.path_join("index.json"))
	if index.get("format") != INDEX_FORMAT or index.get("version") != 1:
		fail("Incorrect index format")
		return
	var characters: Dictionary = index.characters
	if characters.has("wenxin") and characters.has("wenxin-wheelchair") and (characters.wenxin.variants.wheelchair != "wenxin-wheelchair" or characters["wenxin-wheelchair"].variant_of != "wenxin"):
		fail("Invalid optional wheelchair link")
		return
	if on_web:
		await play_samples(characters)
	else:
		await validate_all(characters)


func _draw() -> void:
	draw_rect(Rect2(0, 0, 350, 440), Color("233442"))
	draw_rect(Rect2(350, 0, 350, 440), Color("ccd7dc"))
	draw_line(Vector2(0, 366), Vector2(700, 366), Color("819498"), 1.0)


func fail(detail: String) -> void:
	printerr("RESIDENT_PROBE_FAILED " + detail)
	if not on_web:
		get_tree().quit(1)


func read_bytes(path: String) -> PackedByteArray:
	if not on_web:
		return FileAccess.get_file_as_bytes(path)
	var request := HTTPRequest.new()
	add_child(request)
	var start := request.request(path)
	if start != OK:
		request.queue_free()
		return PackedByteArray()
	var response: Array = await request.request_completed
	request.queue_free()
	if response[0] != HTTPRequest.RESULT_SUCCESS or response[1] != 200:
		return PackedByteArray()
	return response[3]


func read_json(path: String) -> Dictionary:
	var data := await read_bytes(path)
	var value: Variant = JSON.parse_string(data.get_string_from_utf8())
	return value if value is Dictionary else {}


func digest(bytes: PackedByteArray) -> String:
	var hash := HashingContext.new()
	hash.start(HashingContext.HASH_SHA256)
	hash.update(bytes)
	return hash.finish().hex_encode()


func load_clip(path: String, identity: Array, upload: bool) -> Dictionary:
	var clip := await read_json(root.path_join(path))
	if clip.get("format") != CLIP_FORMAT or clip.get("version") != 1 or [clip.character_id, clip.action, clip.direction] != identity:
		fail("Incorrect clip at " + path)
		return {}
	pages.clear()
	var page_sizes: Array[Vector2i] = []
	for atlas: Dictionary in clip.atlases:
		var bytes := await read_bytes(root.path_join(path.get_base_dir()).path_join(atlas.file))
		var image := Image.new()
		var size := Vector2i(atlas.size[0], atlas.size[1])
		if bytes.size() != int(atlas.bytes) or digest(bytes) != atlas.sha256:
			fail("WebP bytes differ at " + path)
			return {}
		if image.load_webp_from_buffer(bytes) != OK or image.get_size() != size or image.has_mipmaps() or image.get_format() != Image.FORMAT_RGBA8:
			fail("Godot could not decode the RGBA page at " + path)
			return {}
		page_sizes.append(size)
		if upload:
			pages.append(ImageTexture.create_from_image(image))
		page_count += 1
	var duration := 0.0
	for frame: Dictionary in clip.frames:
		var rect := Rect2i(frame.rect[0], frame.rect[1], frame.rect[2], frame.rect[3])
		var page := int(frame.page)
		if page >= page_sizes.size() or page < 0 or not Rect2i(Vector2i.ZERO, page_sizes[page]).encloses(rect):
			fail("Invalid atlas page or rectangle at " + path)
			return {}
		duration += float(frame.duration_ms)
		frame_count += 1
	if absf(duration - float(clip.duration_ms)) > 0.000001:
		fail("Frame times disagreed at " + path)
		return {}
	clip_count += 1
	return clip


func validate_all(characters: Dictionary) -> void:
	for character: String in characters:
		var clips: Dictionary = characters[character].clips
		for action: String in clips:
			for direction: String in clips[action]:
				if (await load_clip(clips[action][direction], [character, action, direction], false)).is_empty():
					return
	print("RESIDENT_PROBE_OK desktop clips=%d pages=%d frames=%d" % [clip_count, page_count, frame_count])
	get_tree().quit()


func play_samples(characters: Dictionary) -> void:
	caption = Label.new()
	sprite = Sprite2D.new()
	caption.position = Vector2(20, 20)
	add_child(caption)
	sprite.centered = false
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	add_child(sprite)
	var regions := AtlasTexture.new()
	regions.filter_clip = true
	sprite.texture = regions
	for identity: Array in SAMPLE:
		var character: String = identity[0]
		var action: String = identity[1]
		var direction: String = identity[2]
		var path: String = characters[character].clips[action][direction]
		var clip := await load_clip(path, identity, true)
		if clip.is_empty():
			return
		if action == "wave" and (clip.loop or clip.frames.size() != 62 or clip.duration_ms != 2550):
			fail("Unexpected wave timing or loop")
			return
		var frame_total: int = clip.frames.size() if not clip.loop else mini(4, clip.frames.size())
		var scale_to_screen := 124.0 / float(clip.pixels_per_metre)
		var pivot := Vector2(clip.pivot[0], clip.pivot[1])
		sprite.scale = Vector2.ONE * scale_to_screen
		caption.text = "%s / %s / %s" % [character, action, direction]
		for index in range(frame_total):
			var frame: Dictionary = clip.frames[index]
			regions.atlas = pages[int(frame.page)]
			regions.region = Rect2(frame.rect[0], frame.rect[1], frame.rect[2], frame.rect[3])
			sprite.position = Vector2(350, 366) + (Vector2(frame.offset[0], frame.offset[1]) - pivot) * scale_to_screen
			if index == frame_total / 2:
				print("RESIDENT_PROBE_DRAW " + caption.text)
			await get_tree().create_timer(float(frame.duration_ms) / 1000.0).timeout
	print("RESIDENT_PROBE_OK web clips=%d pages=%d frames=%d" % [clip_count, page_count, frame_count])
