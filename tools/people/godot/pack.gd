extends SceneTree
## Raw parts to Godot resources with distance levels:
## godot --headless --path STAGE --script pack.gd -- LIBRARY QUALITY [NAME ...]
## QUALITY is close (everything) or game (budgets below). Textures are shared.

const Part := preload("res://addons/anka_world/people/part.gd")
const Person := preload("res://addons/anka_world/people/person.gd")
## Triangles a surface may start with in the game version.
const BUDGET := {"head": 9000, "body": 13500, "eyes": 700, "lashes": 600, "top": 7000, "under": 5000, "bag": 3000, "legs": 5000, "feet": 4500,
	"cap": 9000, "ribbons": 11000, "piece": 3000}

var library: String
var game: bool


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	library = args[0]
	game = args[1] == "game"
	var out := library.path_join(args[1])
	DirAccess.make_dir_recursive_absolute(out)
	var sets := {}
	for file in DirAccess.get_files_at(library.path_join("raw")):
		if file.get_extension() != "part": continue
		var id := file.get_basename()
		if args.size() > 2 and not Array(args.slice(2)).any(func(a): return id.contains(a)): continue
		var raw := read(library.path_join("raw").path_join(file))
		if raw.is_empty():
			printerr("Unreadable part: ", file)
			quit(1)
			return
		if raw.head.kind == "clip":
			var set_name: String = raw.head.set
			if not sets.has(set_name): sets[set_name] = {library = AnimationLibrary.new(), about = {kind = "clips", clips = {}}}
			sets[set_name].library.add_animation(raw.head.name, clip(raw))
			var head: Dictionary = raw.head.duplicate()
			head.erase("arrays")
			head.erase("tracks")
			head.down = raw.down
			sets[set_name].about.clips[raw.head.name] = head
			continue
		var part := solid(raw)
		var error := ResourceSaver.save(part, out.path_join(id + ".res"), ResourceSaver.FLAG_COMPRESS)
		assert(error == OK)
	for set_name in sets:
		var part := Part.new()
		part.about = sets[set_name].about
		part.clips = sets[set_name].library
		ResourceSaver.save(part, out.path_join("clips.%s.res" % set_name), ResourceSaver.FLAG_COMPRESS)
		print("clips ", set_name, " ", part.clips.get_animation_list().size())
	quit()


static func read(path: String) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	var line: Variant = JSON.parse_string(file.get_line())
	if not line is Dictionary: return {}
	var head: Dictionary = line
	var start := file.get_position()
	var out := {"head": head}
	for a in head.arrays:
		file.seek(start + int(a.at))
		var bytes := file.get_buffer(int(a.bytes))
		var value: Variant = bytes
		match a.type:
			"float32":
				value = bytes.to_float32_array()
				if a.shape.size() == 2 and int(a.shape[1]) == 3: value = bytes.to_vector3_array()
				elif a.shape.size() == 2 and int(a.shape[1]) == 2: value = bytes.to_vector2_array()
			"int32": value = bytes.to_int32_array()
		out[a.name] = value
	return out


func solid(raw: Dictionary) -> Resource:
	var part := Part.new()
	part.about = raw.head.duplicate()
	part.about.erase("arrays")
	var names: Array = raw.head.get("bones", [])
	var meshes := {}
	for id: String in raw.head.surfaces:
		if game and raw.has("few/V") and id == "ribbons":
			for key: String in raw.keys():
				if key.begins_with("few/"): raw["ribbons/" + key.get_slice("/", 1)] = raw[key]
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = raw[id + "/V"]
		arrays[Mesh.ARRAY_NORMAL] = raw[id + "/N"]
		arrays[Mesh.ARRAY_TANGENT] = raw[id + "/tangent"]
		arrays[Mesh.ARRAY_TEX_UV] = raw[id + "/uv"]
		arrays[Mesh.ARRAY_INDEX] = raw[id + "/index"]
		if raw.has(id + "/bones"):
			arrays[Mesh.ARRAY_BONES] = raw[id + "/bones"]
			arrays[Mesh.ARRAY_WEIGHTS] = raw[id + "/weights"]
		if raw.has(id + "/color"):
			var colors := PackedColorArray()
			var c: PackedFloat32Array = raw[id + "/color"]
			for i in range(0, c.size(), 4): colors.append(Color(c[i], c[i + 1], c[i + 2], c[i + 3]))
			arrays[Mesh.ARRAY_COLOR] = colors
		meshes[id] = arrays
	shade(raw, meshes, names)
	for id: String in meshes:
		var budget: int = BUDGET.get(raw.head.get("slot", id) if id == "cloth" else id, 3000)
		part.surfaces[id] = levels(id, meshes[id], raw, budget, part)
		var lods: Dictionary = part.surfaces[id].lods
		print("%s.%s %s: %d triangles, levels %s" % [raw.head.kind, raw.head.name, id, part.surfaces[id].arrays[Mesh.ARRAY_INDEX].size() / 3,
			lods.values().map(func(l): return l.size() / 3)])
	if raw.has("cloth/extra"): part.about.extra = _extra
	if raw.has("cover"):
		part.cover = raw.cover
		part.rim = raw.rim
	return part


## Open sky, curvature and eyeballs, from the body's own shape at rest.
func shade(raw: Dictionary, meshes: Dictionary, names: Array) -> void:
	if raw.head.kind == "body":
		var parts := {}
		for id in meshes:
			if id == "lashes": continue
			var mesh := ArrayMesh.new()
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, meshes[id])
			parts[id] = {"mesh": mesh, "solid": true}
		var baked := Person.bake(parts, names, {"up": Vector3.UP, "ahead": Vector3.BACK, "metre": 1.0}, ["LeftEye", "RightEye"], [])
		for id in parts: meshes[id][Mesh.ARRAY_COLOR] = paint(baked.parts[id].colors)
	elif raw.head.kind == "garment":
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, meshes.cloth)
		var bones := []
		for i in 80: bones.append(str(i))
		var baked := Person.bake({"cloth": {"mesh": mesh, "solid": true}}, bones, {"up": Vector3.UP, "ahead": Vector3.BACK, "metre": 1.0}, [], [])
		meshes.cloth[Mesh.ARRAY_COLOR] = paint(baked.parts.cloth.colors)


static func paint(bytes: PackedByteArray) -> PackedColorArray:
	var out := PackedColorArray()
	for i in range(0, bytes.size(), 4): out.append(Color8(bytes[i], bytes[i + 1], bytes[i + 2], bytes[i + 3]))
	return out


func levels(id: String, arrays: Array, raw: Dictionary, budget: int, part: Resource) -> Dictionary:
	var ids := PackedInt32Array(raw.get(id + "/ids", PackedInt32Array()))
	_extra = raw.get("cloth/extra", PackedByteArray())
	var shapes := {}
	for key: String in raw:
		if key.begins_with(id + "/shape/"): shapes[key.get_slice("/", 2)] = raw[key]
	var lods := chain(arrays)
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	if game and index.size() / 3 > budget:
		# The first level within budget becomes the whole mesh.
		var base := index
		for edge in lods:
			base = lods[edge]
			if base.size() / 3 <= budget * 1.15: break
		var used := {}
		var order := PackedInt32Array()
		var fresh := PackedInt32Array()
		for v in base:
			if not used.has(v):
				used[v] = order.size()
				order.append(v)
			fresh.append(used[v])
		for slot in arrays.size():
			if slot == Mesh.ARRAY_INDEX or arrays[slot] == null: continue
			arrays[slot] = pick(arrays[slot], order, arrays[slot].size() / count(arrays, slot))
		arrays[Mesh.ARRAY_INDEX] = fresh
		for key in shapes: shapes[key] = pick(shapes[key], order, 1)
		if not ids.is_empty(): ids = pick(ids, order, 1)
		if not _extra.is_empty(): _extra = pick(_extra, order, 1)
		lods = chain(arrays)
	if not ids.is_empty(): part.ids[id] = ids
	return {"arrays": arrays, "shapes": shapes, "lods": lods}


var _count := 0
var _extra := PackedByteArray()


func count(arrays: Array, slot: int) -> int:
	if slot == Mesh.ARRAY_VERTEX: _count = arrays[slot].size()
	return _count


static func pick(from: Variant, order: PackedInt32Array, width: int) -> Variant:
	var out: Variant = from.duplicate()
	out.resize(order.size() * width)
	for i in order.size():
		for k in width: out[i * width + k] = from[order[i] * width + k]
	return out


## Godot's own simplifier, the one the importer uses.
static func chain(arrays: Array) -> Dictionary:
	var importer := ImporterMesh.new()
	importer.add_surface(Mesh.PRIMITIVE_TRIANGLES, arrays)
	importer.generate_lods(60.0, 25.0, [])
	var out := {}
	for i in importer.get_surface_lod_count(0): out[importer.get_surface_lod_size(0, i)] = importer.get_surface_lod_indices(0, i)
	return out


static func clip(raw: Dictionary) -> Animation:
	var out := Animation.new()
	var frames := int(raw.head.frames)
	var fps: float = raw.head.fps
	out.length = (frames - 1) / fps
	out.loop_mode = Animation.LOOP_LINEAR if raw.head.loop else Animation.LOOP_NONE
	var track := out.add_track(Animation.TYPE_POSITION_3D)
	out.track_set_path(track, "Skeleton3D:Hips")
	for f in frames: out.position_track_insert_key(track, f / fps, raw.hips[f])
	var tracks: Array = raw.head.tracks
	for i in tracks.size():
		track = out.add_track(Animation.TYPE_ROTATION_3D)
		out.track_set_path(track, "Skeleton3D:" + tracks[i])
		for f in frames:
			var at := (f * tracks.size() + i) * 4
			out.rotation_track_insert_key(track, f / fps, Quaternion(raw.q[at], raw.q[at + 1], raw.q[at + 2], raw.q[at + 3]).normalized())
	out.optimize(0.001, 0.002)
	return out
