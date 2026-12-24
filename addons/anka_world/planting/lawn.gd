extends Node3D
## Blades of a mown lawn around the eye, wherever a map from above says that there is lawn. Level ground only.
##
##   lawn.setup(map, Vector4(x, z, width, depth), {"low": Color(...), "high": Color(...)})
##   lawn.update(eye)                                        # every frame

const Surroundings := preload("../vehicles/surroundings.gd")
const DEFAULTS := {"spacing": 0.13, "radius": 12.0, "tall": Vector2(0.03, 0.07), "ground": 0.125, "low": Color(0.2, 0.28, 0.1), "high": Color(0.42, 0.5, 0.2), "blades": 7}
var material := ShaderMaterial.new()
var _tiles: Array[MultiMeshInstance3D] = []


func setup(map: Texture2D, town: Vector4, more := {}) -> void:
	var p := DEFAULTS.merged(more, true)
	material.shader = preload("lawn.gdshader")
	material.set_shader_parameter("lawn", map)
	material.set_shader_parameter("town", town)
	for key in ["spacing", "radius", "tall", "ground", "low", "high"]: material.set_shader_parameter(key, p[key])
	var tuft := _tuft(p.blades)
	var n := ceili(p.radius / p.spacing)
	# In sixteen parts, so that those behind the eye are not drawn.
	var part := ceili(n * 2 / 4.0)
	for tile in 16:
		var spots: Array[Vector2i] = []
		for i in part:
			for j in part:
				var c := Vector2i(tile % 4 * part + i - n, tile / 4 * part + j - n)
				if Vector2(c).length() <= n: spots.append(c)
		if spots.is_empty(): continue
		var many := MultiMesh.new()
		many.transform_format = MultiMesh.TRANSFORM_3D
		many.mesh = tuft
		many.instance_count = spots.size()
		for k in spots.size(): many.set_instance_transform(k, Transform3D(Basis(), Vector3(spots[k].x, 0, spots[k].y)))
		var node := MultiMeshInstance3D.new()
		node.multimesh = many
		node.layers = Surroundings.SMALL
		node.material_override = material
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var low: Vector2 = Vector2(tile % 4 * part - n, tile / 4 * part - n) * p.spacing
		node.custom_aabb = AABB(Vector3(low.x - 0.3, 0.0, low.y - 0.3), Vector3(part * p.spacing + 0.6, 0.4, part * p.spacing + 0.6))
		node.set_meta("low", low)
		_tiles.append(node)
		add_child(node)
	visible = false


# A few blades from one spot, each two triangles that narrow to a point.
static func _tuft(blades: int) -> ArrayMesh:
	var dice := RandomNumberGenerator.new()
	dice.seed = 5
	var at := PackedVector3Array()
	for b in blades:
		var foot := Vector3(dice.randf_range(-0.5, 0.5), 0, dice.randf_range(-0.5, 0.5))
		var turn := dice.randf() * TAU
		var side := Vector3(cos(turn), 0, sin(turn)) * 0.028
		var lean := Vector3(dice.randfn(0, 0.16), 0, dice.randfn(0, 0.16))
		var high: float = dice.randf_range(0.6, 1.25)
		at.append_array([foot - side, foot + side, foot + lean + Vector3(0, high, 0)])
	var data := []
	data.resize(Mesh.ARRAY_MAX)
	data[Mesh.ARRAY_VERTEX] = at
	var up := PackedVector3Array()
	up.resize(at.size())
	up.fill(Vector3.UP)
	data[Mesh.ARRAY_NORMAL] = up
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, data)
	return mesh


func update(eye: Vector3) -> void:
	visible = eye.y < 9.0
	if not visible: return
	material.set_shader_parameter("eye", eye)
	# The grid stands still at the origin and its parts are looked for around the eye.
	for node in _tiles: node.custom_aabb.position = Vector3(eye.x + node.get_meta("low").x - 0.3, 0.0, eye.z + node.get_meta("low").y - 0.3)
