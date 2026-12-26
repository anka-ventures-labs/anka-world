extends SceneTree
## Raw parts to Godot resources with distance levels:
## godot --headless --path STAGE --script pack.gd -- LIBRARY QUALITY [NAME ...]
## QUALITY is close (everything) or game (budgets below). Pictures are packed as
## parts named texture.NAME: sized, with their smaller copies, and compressed the way
## a desktop GPU reads them, so that a game neither unpacks nor holds them whole.
## That takes seconds a picture; NAME "body." or "clip." leaves them alone.

const Part := preload("res://addons/anka_world/people/part.gd")
const Person := preload("res://addons/anka_world/people/person.gd")
## Triangles a surface may start with in the game version.
const BUDGET := {"head": 9000, "body": 13500, "eyes": 700, "lashes": 600, "mouth": 1000, "top": 7000, "under": 7000, "over": 7000, "bag": 3000, "legs": 5000, "band": 800, "feet": 4500,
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
	for file in DirAccess.get_files_at(library.path_join("textures")):
		var id := "texture." + file.get_basename()
		if file.get_extension() != "webp" or args.size() > 2 and not Array(args.slice(2)).any(func(a): return id.contains(a)): continue
		var from := library.path_join("textures").path_join(file)
		var made := picture(Image.load_from_file(from), id, 2048 if game else 4096)
		# How long the source was, so that People notices one that has been made again since.
		made.set_meta("source", FileAccess.get_file_as_bytes(from).size())
		var error := ResourceSaver.save(made, out.path_join(id + ".res"), ResourceSaver.FLAG_COMPRESS)
		assert(error == OK)
		print(id, " ", made.get_width(), " ", made.get_image().get_data_size() / 1024, " KB in memory")
	quit()


## Relief keeps two channels at full precision (BC5; the shader finds the third), all
## else BC7, which holds skin tones and soft edges of hair within 1 or 2 of 255. A picture
## of a few pixels stays as it is.
static func picture(image: Image, id: String, largest: int) -> ImageTexture:
	if image.get_width() > largest: image.resize(largest, largest * image.get_height() / image.get_width(), Image.INTERPOLATE_LANCZOS)
	var relief := id.ends_with("_normal")
	image.generate_mipmaps(relief)
	if mini(image.get_width(), image.get_height()) >= 128:
		var error := image.compress(Image.COMPRESS_S3TC, Image.COMPRESS_SOURCE_NORMAL) if relief else image.compress(Image.COMPRESS_BPTC, Image.COMPRESS_SOURCE_GENERIC)
		assert(error == OK and image.is_compressed())
	return ImageTexture.create_from_image(image)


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
			if raw.head.has("levels"): raw.head.levels.ribbons = raw.head.levels.few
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
		var budget: int = raw.head.get("budget", BUDGET.get(raw.head.get("slot", id), 3000)) if id == "cloth" else BUDGET.get(id, 3000)
		part.surfaces[id] = levels(id, meshes[id], raw, budget, part)
		var lods: Dictionary = part.surfaces[id].lods
		print("%s.%s %s: %d triangles, levels %s" % [raw.head.kind, raw.head.name, id, part.surfaces[id].arrays[Mesh.ARRAY_INDEX].size() / 3,
			lods.values().map(func(l): return l.size() / 3)])
	if raw.has("cover"):
		part.cover = raw.cover
		part.rim = raw.rim
		part.cover_low = raw.get("cover_low", PackedByteArray())
		part.rim_low = raw.get("rim_low", PackedByteArray())
	part.off = raw.get("off", PackedByteArray())
	return part


## Open sky, curvature and eyeballs, from the body's own shape at rest.
func shade(raw: Dictionary, meshes: Dictionary, names: Array) -> void:
	if raw.head.kind == "body":
		var parts := {}
		for id in meshes:
			if id in ["lashes", "mouth"]: continue          # their light is given
			var mesh := ArrayMesh.new()
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, meshes[id])
			parts[id] = {"mesh": mesh, "solid": true}
		var baked := Person.bake(parts, names, {"up": Vector3.UP, "ahead": Vector3.BACK, "metre": 1.0}, ["LeftEye", "RightEye"], [])
		for id in parts: meshes[id][Mesh.ARRAY_COLOR] = paint(baked.parts[id].colors)
	elif raw.head.kind == "garment":
		var parts := {}
		for id in meshes:
			var mesh := ArrayMesh.new()
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, meshes[id])
			parts[id] = {"mesh": mesh, "solid": true}
		var bones := []
		for i in 80: bones.append(str(i))
		var baked := Person.bake(parts, bones, {"up": Vector3.UP, "ahead": Vector3.BACK, "metre": 1.0}, [], [])
		for id in parts: meshes[id][Mesh.ARRAY_COLOR] = paint(baked.parts[id].colors)


static func paint(bytes: PackedByteArray) -> PackedColorArray:
	var out := PackedColorArray()
	for i in range(0, bytes.size(), 4): out.append(Color8(bytes[i], bytes[i + 1], bytes[i + 2], bytes[i + 3]))
	return out


func levels(id: String, arrays: Array, raw: Dictionary, budget: int, part: Resource) -> Dictionary:
	var ids := PackedInt32Array(raw.get(id + "/ids", PackedInt32Array()))
	var shapes := {}
	for key: String in raw:
		if key.begins_with(id + "/shape/"): shapes[key.get_slice("/", 2)] = raw[key]
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	if raw.head.get("levels", {}).has(id):
		# Hair cards: simplifying would melt them. Fewer whole ones instead.
		var shares := {}
		for level in raw.head.levels[id]: shares[level[0]] = index.slice(0, int(level[1]) * 3)
		return {"arrays": arrays, "shapes": shapes, "lods": shares}
	var lods := chain(arrays)
	if game and index.size() / 3 > budget * 1.2:
		# The first level within budget becomes the whole mesh. This frays open
		# edges, so garments are better made at their size in cloth.py.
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
		lods = {}
	if raw.head.kind == "garment" and id == "cloth" and float(raw.head.get("thick", 0.0)) > 0.0:
		var out: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL].duplicate()
		var source := hemmed(arrays, raw.head.thick, raw.head.get("turned", 0.008))
		if not ids.is_empty():
			for v in source: ids.append(ids[v])
		for v in source: out.append(out[v])
		part.out = out
		lods = {}
	elif raw.has(id + "/out"): part.out = raw[id + "/out"]
	if lods.is_empty(): lods = chain(arrays)
	if not ids.is_empty(): part.ids[id] = ids
	return {"arrays": arrays, "shapes": shapes, "lods": lods}


## Cloth is a sheet without thickness, so an open edge looks cut from paper. This
## turns every open edge in: a wall as thick as the cloth, then a facing that
## runs back behind it. Changes arrays and returns, for each vertex added, the
## one it was copied from. Seams of the texture are not edges. Thin cloth, under
## 1.8 mm, gets the facing alone: its wall is never wider than a line.
static func hemmed(arrays: Array, thick: float, turned: float) -> PackedInt32Array:
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var same := {}
	var weld := PackedInt32Array()
	for p in at:
		var key := Vector3i((p * 20000.0).round())
		if not same.has(key): same[key] = same.size()
		weld.append(same[key])
	var once := {}
	for t in range(0, index.size(), 3):
		for k in 3:
			var a := index[t + k]
			var b := index[t + (k + 1) % 3]
			var way := Vector2i(mini(weld[a], weld[b]), maxi(weld[a], weld[b]))
			once[way] = null if once.has(way) else [a, b, index[t + (k + 2) % 3]]
	# Per welded corner: the normal and the way into the cloth.
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var up := {}
	var back := {}
	var beside := {}
	for way in once:
		if once[way] == null: continue
		var e: Array = once[way]
		var along := (at[e[1]] - at[e[0]]).normalized()
		var inward := at[e[2]] - at[e[0]]
		inward = (inward - along * inward.dot(along)).normalized()
		for k in 2:
			var w := weld[e[k]]
			up[w] = up.get(w, Vector3.ZERO) + normals[e[k]]
			back[w] = back.get(w, Vector3.ZERO) + inward
			beside[w] = beside.get(w, []) + [weld[e[1 - k]]]
	for w in up: up[w] = up[w].normalized()
	# Evened out along the edge, or the facing ends in teeth.
	for i in 4:
		var even := {}
		for w in back: even[w] = beside[w].reduce(func(sum, o): return sum + back[o].normalized(), back[w].normalized() * 1.5)
		back = even
	var source := PackedInt32Array()
	var made := {}
	var fresh := [PackedVector3Array(), PackedVector3Array()]
	var thin := thick < 0.0018
	var wall := func(v: int) -> int:
		if made.has(v): return made[v]
		var n: Vector3 = up[weld[v]]
		var into: Vector3 = back[weld[v]]
		into = (into - n * into.dot(n)).normalized()
		made[v] = at.size() + source.size()
		var rows := [[Vector3.ZERO, (n - into).normalized()], [-n * thick, (-n - into).normalized()], [-n * thick * 0.4 + into * turned, -n]]
		if thin: rows.remove_at(1)
		for row in rows:
			source.append(v)
			fresh[0].append(at[v] + row[0])
			fresh[1].append(row[1])
		return made[v]
	for way in once:
		if once[way] == null: continue
		var a: int = wall.call(once[way][0])
		var b: int = wall.call(once[way][1])
		for row in 1 if thin else 2:
			index.append_array([b + row, a + row, a + row + 1, b + row, a + row + 1, b + row + 1])
	if source.is_empty(): return source
	var first := at.size()
	for slot in arrays.size():
		if slot == Mesh.ARRAY_INDEX or arrays[slot] == null: continue
		var width: int = arrays[slot].size() / first
		var more: Variant = pick(arrays[slot], source, width)
		if slot == Mesh.ARRAY_VERTEX: more = fresh[0]
		elif slot == Mesh.ARRAY_NORMAL: more = fresh[1]
		var whole: Variant = arrays[slot]
		whole.append_array(more)
		arrays[slot] = whole
	arrays[Mesh.ARRAY_INDEX] = index
	return source


var _count := 0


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
		var turns: Array[Quaternion] = []
		for f in frames:
			var at := (f * tracks.size() + i) * 4
			turns.append(Quaternion(raw.q[at], raw.q[at + 1], raw.q[at + 2], raw.q[at + 3]).normalized())
		var small: bool = ["Index", "Middle", "Ring", "Little", "Thumb"].any(func(n): return n in tracks[i])
		for f in needed(turns, deg_to_rad(1.0 if small else (0.4 if "Arm" in tracks[i] or "Hand" in tracks[i] or "Toes" in tracks[i] else 0.2))): out.rotation_track_insert_key(track, f / fps, turns[f])
	if raw.has("root"):        # the way over the ground, for AnimationMixer's root motion
		var way := out.add_track(Animation.TYPE_POSITION_3D)
		out.track_set_path(way, ".")
		var turn := out.add_track(Animation.TYPE_ROTATION_3D)
		out.track_set_path(turn, ".")
		for f in frames:
			var at: Vector3 = raw.root[f]
			out.position_track_insert_key(way, f / fps, Vector3(at.x, 0.0, at.y))
			out.rotation_track_insert_key(turn, f / fps, Quaternion(Vector3.UP, at.z))
	return out


## The frames to keep so that turning evenly between them stays within `slack`
## radians. Animation.optimize only looks at neighbours and leaves captured
## motion whole, and Animation.compress was up to 64 degrees wrong on these clips.
static func needed(turns: Array[Quaternion], slack: float) -> PackedInt32Array:
	var keep := {0: true, turns.size() - 1: true}
	var open := [[0, turns.size() - 1]]
	while not open.is_empty():
		var span: Array = open.pop_back()
		var worst := slack
		var at := -1
		for f in range(span[0] + 1, span[1]):
			var off := turns[span[0]].slerp(turns[span[1]], float(f - span[0]) / (span[1] - span[0])).angle_to(turns[f])
			if off > worst:
				worst = off
				at = f
		if at >= 0:
			keep[at] = true
			open.append([span[0], at])
			open.append([at, span[1]])
	var out := PackedInt32Array(keep.keys())
	out.sort()
	return out
