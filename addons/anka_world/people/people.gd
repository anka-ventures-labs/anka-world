extends RefCounted
## Makes people out of a library of parts (see tools/people).
##
##   var people := People.new("res://people", "game")
##   var mara := people.person({body = "mara", hair = "long", top = "sweater",
##       legs = "blue_jeans", feet = "trainers", hair_color = Color("2a1c14"),
##       dye = {top = Color("31456b")}, wear = ["glasses"]})
##   add_child(mara)
##   mara.play("Idle")

const Part := preload("res://addons/anka_world/people/part.gd")
const Person := preload("res://addons/anka_world/people/person.gd")
const Actor := preload("res://addons/anka_world/people/actor.gd")
## From the skin outwards. An outer garment hides what it covers of an inner one.
const SLOTS := ["under", "feet", "legs", "top", "over", "bag"]
## Hidden skin starts this far inside a garment's edge, in millimetres.
const EDGE := 14

var folder: String
var version: String
var size: int
var _parts := {}
var _textures := {}
var _tones := {}


## version is "close" or "game". The game version halves the pictures too.
func _init(library: String, which := "game") -> void:
	folder = library
	version = which
	size = 4096 if which == "close" else 2048
	var path := folder.path_join("textures/tones.json")
	if FileAccess.file_exists(path): _tones = JSON.parse_string(FileAccess.get_file_as_string(path))


## Names on offer: kind is "body", "garment", "hair" or "piece".
func names(kind: String) -> Array:
	var out := {}
	for file in DirAccess.get_files_at(folder.path_join(version)):
		if file.begins_with(kind + "."): out[file.get_slice(".", 1)] = true
	return out.keys()


func part(id: String) -> Resource:
	if not _parts.has(id):
		var path := folder.path_join(version).path_join(id + ".res")
		_parts[id] = ResourceLoader.load(path) if ResourceLoader.exists(path) else null
		if _parts[id] == null: push_error("No such part of a person: " + path)
	return _parts[id]


func texture(name: String) -> Texture2D:
	if _textures.has(name): return _textures[name]
	var path := folder.path_join("textures/" + name + ".webp")
	var out: Texture2D
	if ResourceLoader.exists(path):
		out = load(path)
	elif FileAccess.file_exists(path):
		var image := Image.load_from_file(path)
		if image.get_width() > size: image.resize(size, size, Image.INTERPOLATE_LANCZOS)
		image.generate_mipmaps(name.ends_with("_normal"))
		out = ImageTexture.create_from_image(image)
	_textures[name] = out
	return out


func maps(name: String) -> Dictionary:
	var out := {}
	for map in ["albedo", "normal", "surface", "flow"]:
		var found := texture(name + "_" + map)
		if found: out[map] = found
	return out


## A person ready to be added to the scene. Unknown parts are left out with an error.
func person(look: Dictionary) -> Actor:
	var body := part("body." + look.body)
	if body == null: return null
	var out := Actor.new()
	out.name = look.get("name", String(look.body).capitalize())
	var rig := Skeleton3D.new()
	rig.name = "Skeleton3D"
	var skin := Skin.new()
	var about: Dictionary = body.about
	for i in about.bones.size():
		rig.add_bone(about.bones[i])
		var at := _vector(about.at[i])
		var up := int(about.parents[i])
		rig.set_bone_parent(i, up)
		rig.set_bone_rest(i, Transform3D(Basis.IDENTITY, at - (_vector(about.at[up]) if up >= 0 else Vector3.ZERO)))
		skin.add_named_bind(about.bones[i], Transform3D(Basis.IDENTITY, -at))
	rig.reset_bone_poses()
	rig.motion_scale = about.at[0][1]
	out.add_child(rig)

	var dyes: Dictionary = look.get("dye", {})
	var worn := {}
	for slot in SLOTS:
		if not look.has(slot): continue
		var garment := part("garment.%s.%s" % [look[slot], look.body])
		if garment: worn[slot] = garment
	for id in body.surfaces:
		var hidden := PackedByteArray()
		if body.ids.has(id): hidden = _hidden(body.ids[id], worn.values())
		var kind := "card" if id == "lashes" else "surface"
		var iris := Vector4(about.iris[0], about.iris[1], about.iris[2], about.iris[3]) if id == "eyes" else Vector4.ZERO
		var material := _material(kind, about.textures.get(id, ""), iris)
		if look.has("hair_color") and id == "head": _dye(material, look.hair_color, look.get("root_tone", 0.02))
		_add(out, rig, skin, id, body.surfaces[id], material, hidden)
	for slot in worn:
		var garment: Resource = worn[slot]
		var over := []
		for other in worn:
			if SLOTS.find(other) > SLOTS.find(slot): over.append(worn[other])
		var gone := _hidden(garment.ids.cloth, over)
		if slot == "legs" and not worn.has("top") and garment.about.has("extra"):
			for v in gone.size():
				if garment.about.extra[v]: gone[v] = 1
		var material := _material("cloth", garment.about.textures.cloth)
		if dyes.has(slot): _dye(material, dyes[slot], _tones.get(garment.about.textures.cloth, 0.2))
		_add(out, rig, skin, slot, garment.surfaces.cloth, material, gone)
		out.lift = maxf(out.lift, garment.about.get("lift", 0.0))
		out.under = maxf(out.under, garment.about.get("under", 0.0))
	if look.has("hair"):
		var hair := part("hair.%s.%s" % [look.hair, look.body])
		if hair:
			for id in hair.surfaces:
				var name: String = hair.about.textures[id]
				var material := _material("card" if id == "ribbons" else "surface", name)
				if look.has("hair_color"): _dye(material, look.hair_color, _tones.get(name, 0.05))
				_add(out, rig, skin, id, hair.surfaces[id], material, _pressed(hair.surfaces[id], look))
	for id in look.get("wear", []):
		var piece := part("piece.%s.%s" % [id, look.body])
		if piece: out.wear(id, piece, _piece(piece, dyes.get(id)))
	out.setup(about, part("clips." + look.get("moves", "f")))
	return out


## Hair under a cap is left out. The cap says how high it stands over the head
## in every direction: rings from its rim to the top.
func _pressed(from: Dictionary, look: Dictionary) -> PackedByteArray:
	var out := PackedByteArray()
	for id in look.get("wear", []):
		var piece := part("piece.%s.%s" % [id, look.body])
		if piece == null or not piece.about.has("dome"): continue
		var at := _vector(piece.about.dome[0])
		var rings: Array = piece.about.dome[1]
		var places: PackedVector3Array = from.arrays[Mesh.ARRAY_VERTEX]
		out.resize(places.size())
		for v in places.size():
			var d := places[v] - at
			var ring := asin(clampf(d.normalized().y, -1.0, 1.0)) / (PI / 2) * (rings.size() - 1)
			if ring < 0.4: continue
			var around: Array = rings[mini(roundi(ring), rings.size() - 1)]
			if d.length() < around[roundi(fposmod(atan2(d.x, d.z), TAU) / TAU * (around.size() - 1))] + 0.05: out[v] = 1
	return out


## Per vertex: 0 bare, 1 under cloth and gone, 2 under the edge of the cloth and drawn in.
static func _hidden(ids: PackedInt32Array, garments: Array) -> PackedByteArray:
	var out := PackedByteArray()
	out.resize(ids.size())
	for garment in garments:
		var cover: PackedByteArray = garment.cover
		var rim: PackedByteArray = garment.rim
		for v in ids.size():
			if cover[ids[v]] and out[v] != 1: out[v] = 1 if rim[ids[v]] > EDGE else 2
	return out


func _material(kind: String, name: String, iris := Vector4.ZERO) -> ShaderMaterial:
	var out := Person.material(kind == "card", maps(name), iris)
	if kind == "cloth": out.shader = Person.shader("cloth")
	# Cloth under cloth gives way further than skin does.
	out.set_shader_parameter("tuck", 0.014 if kind == "cloth" else 0.004)
	if out.next_pass: out.next_pass.set_shader_parameter("tuck", 0.0)
	return out


static func _dye(material: Material, color: Color, tone: float) -> void:
	while material:
		material.set_shader_parameter("dye", Color(color.r, color.g, color.b, 1.0))
		material.set_shader_parameter("dye_from", tone)
		material = material.next_pass


func _piece(piece: Resource, color: Variant) -> Dictionary:
	var out := {}
	for id in piece.surfaces:
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, piece.surfaces[id].arrays)
		var how: Dictionary = piece.about.materials[id]
		var material := StandardMaterial3D.new()
		material.albedo_color = Color(how.color)
		if color is Color and how.get("dye", false): material.albedo_color = color
		material.roughness = how.get("rough", 0.6)
		material.metallic = how.get("metal", 0.0)
		if how.has("alpha"):
			material.albedo_color.a = how.alpha
			material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		material.cull_mode = BaseMaterial3D.CULL_DISABLED
		mesh.surface_set_material(0, material)
		out[id] = mesh
	return out


static func _add(out: Node3D, rig: Skeleton3D, skin: Skin, id: String, from: Dictionary, material: Material, hidden: PackedByteArray) -> void:
	var arrays: Array = from.arrays.duplicate()
	var lods: Dictionary = from.lods
	if hidden.size() > 0:
		arrays[Mesh.ARRAY_INDEX] = _seen(arrays[Mesh.ARRAY_INDEX], hidden)
		if arrays[Mesh.ARRAY_INDEX].is_empty(): return
		var kept := {}
		for edge in lods:
			var index := _seen(lods[edge], hidden)
			if not index.is_empty(): kept[edge] = index
		lods = kept
		var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR].duplicate()
		for v in hidden.size():
			if hidden[v]: colors[v].a = 1.0
		arrays[Mesh.ARRAY_COLOR] = colors
	var mesh := ArrayMesh.new()
	var shapes: Array[Array] = []
	if not from.shapes.is_empty():
		mesh.blend_shape_mode = Mesh.BLEND_SHAPE_MODE_RELATIVE
		var still := PackedVector3Array()
		still.resize(arrays[Mesh.ARRAY_VERTEX].size())
		var flat := PackedFloat32Array()
		flat.resize(still.size() * 4)
		for name in from.shapes:
			mesh.add_blend_shape(name)
			var shape := []
			shape.resize(Mesh.ARRAY_MAX)
			shape[Mesh.ARRAY_VERTEX] = from.shapes[name]
			shape[Mesh.ARRAY_NORMAL] = still
			shape[Mesh.ARRAY_TANGENT] = flat
			shapes.append(shape)
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, shapes, lods)
	mesh.surface_set_material(0, material)
	var node := MeshInstance3D.new()
	node.name = id.capitalize()
	node.mesh = mesh
	node.skin = skin
	rig.add_child(node)
	node.skeleton = NodePath("..")
	if id == "lashes": node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


static func _seen(index: PackedInt32Array, hidden: PackedByteArray) -> PackedInt32Array:
	var out := PackedInt32Array()
	for t in range(0, index.size(), 3):
		if hidden[index[t]] != 1 or hidden[index[t + 1]] != 1 or hidden[index[t + 2]] != 1:
			out.append(index[t])
			out.append(index[t + 1])
			out.append(index[t + 2])
	return out


static func _vector(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])
