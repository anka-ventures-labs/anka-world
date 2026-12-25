extends Node3D
## A crowd of a few characters: two draws for each, near and far, however many people wear it. Made by tools/people/crowd.py.
##
##   var crowd := Crowd.new()
##   add_child(crowd)
##   crowd.open("res://assets/people")
##   crowd.show_people(camera.position, [{"who": 2, "at": Transform3D(...), "clip": "walk", "phase": 0.4, "helmet": true, "tint": Color(...)}])
##
## `phase` is the share of the clip that has gone by. For a walk, add metres walked / travel("walk", who), and the soles do not
## slide. People look along -Z and stand on their origin. Nobody casts a shadow past `shade` metres.

const Surroundings := preload("../vehicles/surroundings.gd")
const Pictures := preload("../pictures.gd")
const Look := preload("crowd.gdshader")
const FAR := 26.0
const INSET := 0.012

var people: Array = []
var credit := ""
## Metres past which nobody is drawn.
var reach := 220.0
var _near: Array[MultiMeshInstance3D] = []
var _far: Array[MultiMeshInstance3D] = []
var _shades: Array[MultiMeshInstance3D] = []
## Near people throw the shadow of their far form, a quarter of the triangles in each of four shadow maps, drawn in by `INSET` metres so that it stays inside the
## body that it falls from. False: their own, to compare.
var light_shadows := true:
	set(value):
		light_shadows = value
		for node in _near: node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if value else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		for node in _shades: node.visible = value


var _looks: Array[ShaderMaterial] = []


## The shade of a town, environment/still.gd: whoever walks between houses gets as much of the sky as the street does. After open().
func stand_in(still: RefCounted) -> void:
	for look in _looks: still.bind(look)


func open(folder: String) -> bool:
	_looks.clear()
	var read = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("crowd.json"))) if FileAccess.file_exists(folder.path_join("crowd.json")) else null
	if not read is Dictionary or read.get("version") != 1.0: return false
	credit = read.credit
	people = read.people
	for one in people:
		var data := FileAccess.get_file_as_bytes(folder.path_join(one.person + ".crowd.bin"))
		var file := folder.path_join(one.person + ".page.bin")
		var page := Pictures.one([file], func():
			var image := Image.new()
			if image.load_webp_from_buffer(FileAccess.get_file_as_bytes(file)) != OK: return null
			image.generate_mipmaps()
			return image)
		if page == null: return false
		var rows := Image.create_from_data(int(one.bones) * 3, int(one.rows), false, Image.FORMAT_RGBAH, FileAccess.get_file_as_bytes(folder.path_join(one.person + ".bones.bin")))
		var look := ShaderMaterial.new()
		look.shader = Look
		_looks.append(look)
		look.set_shader_parameter("page", page)
		look.set_shader_parameter("bones", ImageTexture.create_from_image(rows))
		for i in 2:
			var node := MultiMeshInstance3D.new()
			node.layers = Surroundings.SMALL
			node.multimesh = MultiMesh.new()
			node.multimesh.transform_format = MultiMesh.TRANSFORM_3D
			node.multimesh.use_colors = true
			node.multimesh.use_custom_data = true
			node.multimesh.mesh = _mesh(data, one.levels[i])
			node.material_override = look
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if i == 0 and not light_shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			# They are where their transforms say, which the engine would have to add up each frame.
			node.custom_aabb = AABB(Vector3.ONE * -1e5, Vector3.ONE * 2e5)
			add_child(node)
			(_near if i == 0 else _far).append(node)
		var shade: MultiMeshInstance3D = _far[-1].duplicate()
		shade.multimesh = _far[-1].multimesh.duplicate()
		shade.material_override = look.duplicate()
		shade.material_override.set_shader_parameter("inset", INSET)
		shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		shade.visible = light_shadows
		add_child(shade)
		_shades.append(shade)
	return true


static func _mesh(data: PackedByteArray, level: Dictionary) -> ArrayMesh:
	var part := func(key: String) -> PackedByteArray: return data.slice(int(level[key][0]), int(level[key][0] + level[key][1]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = _three(part.call("position").to_float32_array())
	arrays[Mesh.ARRAY_NORMAL] = _three(part.call("normal").to_float32_array())
	arrays[Mesh.ARRAY_TEX_UV] = _two(part.call("uv").to_float32_array())
	arrays[Mesh.ARRAY_INDEX] = part.call("index").to_int32_array()
	arrays[Mesh.ARRAY_CUSTOM0] = part.call("joints")
	arrays[Mesh.ARRAY_CUSTOM1] = part.call("weights")
	var hat := PackedVector2Array()
	var marks: PackedByteArray = part.call("helmet")
	for i in marks.size() / 4: hat.append(Vector2(marks[i * 4] / 255.0, 0))
	arrays[Mesh.ARRAY_TEX_UV2] = hat
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT))
	return mesh


static func _three(a: PackedFloat32Array) -> PackedVector3Array:
	var out := PackedVector3Array()
	out.resize(a.size() / 3)
	for i in out.size(): out[i] = Vector3(a[i * 3], a[i * 3 + 1], a[i * 3 + 2])
	return out


static func _two(a: PackedFloat32Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	out.resize(a.size() / 2)
	for i in out.size(): out[i] = Vector2(a[i * 2], a[i * 2 + 1])
	return out


## Metres that one round of a clip moves somebody on.
func travel(clip: String, who: int) -> float:
	return people[who].clips.get(clip, {}).get("travel", 0.0)


func seconds(clip: String, who: int) -> float:
	return people[who].clips.get(clip, {}).get("seconds", 1.0)


## Everybody to be seen now. Returns how many were near and far enough to be drawn.
func show_people(eye: Vector3, all: Array) -> Vector2i:
	var rows := [[], []]
	for level in 2:
		for i in people.size(): rows[level].append([])
	var count := Vector2i.ZERO
	for one in all:
		var away: float = eye.distance_to(one.at.origin)
		if away > reach: continue
		var level := 0 if away < FAR else 1
		count[level] += 1
		rows[level][one.who].append(one)
	for level in 2:
		for i in people.size(): _write((_near if level == 0 else _far)[i].multimesh, rows[level][i], people[i])
	if light_shadows:
		for i in people.size(): _write(_shades[i].multimesh, rows[0][i], people[i])
	return count


func _write(to: MultiMesh, rows: Array, person: Dictionary) -> void:
	# Room for more is made in steps, since it empties the buffer.
	if to.instance_count < rows.size(): to.instance_count = rows.size() + 8
	to.visible_instance_count = rows.size()
	for i in rows.size():
		var one: Dictionary = rows[i]
		var clip: Dictionary = person.clips.get(one.clip, person.clips.values()[0])
		var t: float = fposmod(one.get("phase", 0.0), 1.0) * clip.frames
		var a := int(t) % int(clip.frames)
		var b := (a + 1) % int(clip.frames)
		to.set_instance_transform(i, one.at)
		to.set_instance_custom_data(i, Color(clip.from + a, clip.from + b, t - floorf(t), 1.0 if one.get("helmet", false) else (2.0 if one.get("hat", false) else 0.0)))
		to.set_instance_color(i, one.get("tint", Color(1, 1, 1, 0)))
