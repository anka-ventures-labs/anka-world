extends RefCounted
## Dresses a loaded character in the shared skin, hair, eye and cloth
## shading. Everything it needs is baked: maps by tools/person_maps.py,
## vertex light and garments by bake.gd and drape.gd.

const BODY := "res://addons/anka_world/people/person.gdshaderinc"
const Bake := preload("res://addons/anka_world/people/bake.gd")
const Body := preload("res://addons/anka_world/people/body.gd")
const Drape := preload("res://addons/anka_world/people/drape.gd")
const Refine := preload("res://addons/anka_world/people/refine.gd")

static var _shaders := {}


## kind is "surface", "cloth" (seen from both sides), "card" or "fringe".
static func shader(kind: String) -> Shader:
	if not _shaders.has(kind):
		var mode: String = {"surface": "cull_back", "cloth": "cull_disabled", "card": "cull_disabled", "fringe": "cull_disabled, depth_draw_never"}[kind]
		var define: String = {"surface": "", "cloth": "", "card": "#define ANKA_HAIR_CARD\n", "fringe": "#define ANKA_HAIR_FRINGE\n"}[kind]
		var out := Shader.new()
		out.code = "shader_type spatial;\nrender_mode %s;\n%s#include \"%s\"\n" % [mode, define, BODY]
		_shaders[kind] = out
	return _shaders[kind]


## maps: albedo, and any of normal, surface and flow. Returns the material.
## Hair cards carry their soft edge as a second pass.
static func material(card: bool, maps: Dictionary, iris := Vector4.ZERO, normal_scale := 1.0) -> ShaderMaterial:
	var out := ShaderMaterial.new()
	out.shader = shader("card" if card else "surface")
	_fill(out, maps, iris, normal_scale)
	if card:
		var fringe := ShaderMaterial.new()
		fringe.shader = shader("fringe")
		_fill(fringe, maps, iris, normal_scale)
		out.next_pass = fringe
	return out


static func _fill(out: ShaderMaterial, maps: Dictionary, iris: Vector4, normal_scale: float) -> void:
	for map in maps: out.set_shader_parameter("texture_" + map, maps[map])
	out.set_shader_parameter("has_normal", maps.has("normal"))
	out.set_shader_parameter("normal_scale", normal_scale)
	out.set_shader_parameter("iris", iris)


## Bones by name in the order the skin's vertices use them.
static func bone_names(skin: Skin, rig: Skeleton3D) -> Array:
	var out := []
	for i in skin.get_bind_count():
		var bone := skin.get_bind_bone(i)
		out.append(String(rig.get_bone_name(bone)) if bone >= 0 else String(skin.get_bind_name(i)))
	return out


## Bake a whole character. parts maps a name to {mesh, solid}: solid parts
## shade the others, hair cards do not. frame gives up, ahead and metre in
## mesh space. cut, if given, is called with a Drape to lay clothes on `on`.
## A part may ask to be rounded where it is seen close up, with
## close: {region: [bone words], levels}.
static func bake(parts: Dictionary, names: Array, frame: Dictionary, eyes: Array, limbs: Array, on := "", cut := Callable()) -> Dictionary:
	var shape := Body.new()
	var drawn := {}
	for id in parts:
		drawn[id] = parts[id].mesh.surface_get_arrays(0)
		if parts[id].has("close"): drawn[id] = Refine.surface(drawn[id], names, parts[id].close.region, parts[id].close.levels)
		if parts[id].solid: shape.add(drawn[id], names)
	shape.finish()
	var out := {"version": 2, "parts": {}, "iris": Vector4.ZERO}
	for id in parts:
		var arrays: Array = drawn[id]
		var part := {"surface": _signature(parts[id].mesh.surface_get_arrays(0))}
		if parts[id].has("close"): part.arrays = arrays.duplicate()
		if not parts[id].solid:
			part.normals = Bake.scalp(shape, arrays, frame.metre)
			arrays[Mesh.ARRAY_NORMAL] = part.normals
		var colors := Bake.surface(shape, arrays, names, eyes, frame.metre, 0.0015 if parts[id].solid else 0.006)
		var found := Bake.iris(arrays, colors, frame.ahead, frame.metre)
		if found.w > 0.0: out.iris = found
		part.count = colors.size()
		part.colors = colors
		out.parts[id] = part
	if cut.is_valid():
		var trunk := Body.new()
		trunk.add(drawn[on], names, limbs)
		trunk.finish()
		var drape := Drape.new(trunk, frame.up, frame.ahead, frame.metre)
		cut.call(drape)
		out.garment = drape.arrays()
		Drape.cover(out.garment, drawn[on], out.parts[on].colors, 0.03 * frame.metre)
	for id in out.parts:
		var bytes := PackedByteArray()
		for c in out.parts[id].colors:
			bytes.append_array([roundi(c.r * 255), roundi(c.g * 255), roundi(c.b * 255), roundi(c.a * 255)])
		out.parts[id].colors = bytes
	return out


# A vertex count alone cannot distinguish a re-export with the same
# topology but different vertex order, shape, UVs or skin weights.
static func _signature(arrays: Array) -> int:
	return hash([arrays[Mesh.ARRAY_VERTEX], arrays[Mesh.ARRAY_NORMAL], arrays[Mesh.ARRAY_TEX_UV],
		arrays[Mesh.ARRAY_INDEX], arrays[Mesh.ARRAY_BONES], arrays[Mesh.ARRAY_WEIGHTS]])


## The original mesh signals rejection. Callers must keep its original
## material too: the shader interprets unbaked vertex colours as shade.
static func shaded(mesh: ArrayMesh, part: Dictionary) -> ArrayMesh:
	var arrays := mesh.surface_get_arrays(0)
	var known: bool = part.get("surface") == _signature(arrays)
	if known and part.get("arrays") is Array and part.arrays.size() == Mesh.ARRAY_MAX and part.arrays[Mesh.ARRAY_VERTEX] is PackedVector3Array:
		arrays = part.arrays.duplicate()
	var count: int = arrays[Mesh.ARRAY_VERTEX].size()
	if mesh.get_surface_count() != 1 or mesh.get_blend_shape_count() != 0 \
			or not known or part.get("count") != count \
			or not part.get("colors") is PackedByteArray or part.colors.size() != count * 4 \
			or (part.has("normals") and (not part.normals is PackedVector3Array or part.normals.size() != count)):
		push_warning("Cannot apply character shade to this mesh. Check the source and bake again.")
		return mesh
	var colors := PackedColorArray()
	var bytes: PackedByteArray = part.colors
	for v in part.count: colors.append(Color8(bytes[v * 4], bytes[v * 4 + 1], bytes[v * 4 + 2], bytes[v * 4 + 3]))
	arrays[Mesh.ARRAY_COLOR] = colors
	if part.has("normals"): arrays[Mesh.ARRAY_NORMAL] = part.normals
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	out.surface_set_material(0, mesh.surface_get_material(0))
	return out


## A garment on the same skeleton as `wearer`.
static func dress(wearer: MeshInstance3D, arrays: Array, color: Color) -> MeshInstance3D:
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var cloth := ShaderMaterial.new()
	cloth.shader = preload("res://addons/anka_world/people/cloth.gdshader")
	cloth.set_shader_parameter("color", color)
	mesh.surface_set_material(0, cloth)
	var out := MeshInstance3D.new()
	out.name = "Garment"
	out.mesh = mesh
	out.skin = wearer.skin
	wearer.get_parent().add_child(out)
	out.transform = wearer.transform
	out.skeleton = out.get_path_to(wearer.get_node(wearer.skeleton))
	return out
