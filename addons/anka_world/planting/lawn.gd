extends Node3D
## Blades of a mown lawn around the eye, wherever a map from above says that there is lawn. Level ground only.
##
##   lawn.setup(map, Vector4(x, z, width, depth), {"low": Color(...), "high": Color(...)})
##   lawn.update(eye)                                        # every frame
##
## With `"turf": "res://..."`, a folder of tools/planting/turf.py, the blades are photographs of scanned grass, short and thin over the picture of the ground, in the mean colour of the ground below: `low` and `high` as the ground's row has them, and `drift` as Paving.drift_of() of that row. `drifts` and `drifts_town` are the paving's own, if it has them.

const Surroundings := preload("../surroundings.gd")
const Grove := preload("grove.gd")
const DEFAULTS := {"spacing": 0.13, "radius": 12.0, "tall": Vector2(0.03, 0.07), "ground": 0.125, "low": Color(0.2, 0.28, 0.1), "high": Color(0.42, 0.5, 0.2), "blades": 7, "turf": "", "worn": 0.35, "drift": Vector4.ZERO, "drifts": null, "drifts_town": Vector4(0, 0, 1, 1)}
const TURF := {"spacing": 0.08, "radius": 12.0}
var material := ShaderMaterial.new()
var _tiles: Array[MultiMeshInstance3D] = []


func setup(map: Texture2D, town: Vector4, more := {}) -> void:
	var scanned: bool = more.get("turf", "") != ""
	var p := (DEFAULTS.merged(TURF, true) if scanned else DEFAULTS).merged(more, true)
	material.shader = preload("turf.gdshader") if scanned else preload("lawn.gdshader")
	var tuft := _card() if scanned else _tuft(p.blades)
	if scanned:
		var told: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(p.turf.path_join("turf.json")))
		material.set_shader_parameter("turf", Grove.picture(p.turf.path_join("turf.bin")))
		material.set_shader_parameter("strip", Vector4(told.across, told.down, told.wide, told.high))
		material.set_shader_parameter("means", PackedColorArray(told.means.map(func(m): return Color(m[0], m[1], m[2]))))
		material.set_shader_parameter("worn", p.worn)
	material.set_shader_parameter("lawn", map)
	material.set_shader_parameter("town", town)
	for key in ["spacing", "radius", "tall", "ground", "low", "high"]: material.set_shader_parameter(key, p[key])
	material.set_shader_parameter("tinge", p.drift)
	if p.drifts:
		material.set_shader_parameter("drifts", p.drifts)
		material.set_shader_parameter("drifts_town", p.drifts_town)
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


# One strip of turf. The shader turns it and leans it over.
static func _card() -> ArrayMesh:
	var at := PackedVector3Array()
	var uv := PackedVector2Array()
	for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
		at.append(Vector3(c.x - 0.5, 1.0 - c.y, 0))
		uv.append(c)
	var up := PackedVector3Array()
	up.resize(at.size())
	up.fill(Vector3.UP)
	var data := []
	data.resize(Mesh.ARRAY_MAX)
	data[Mesh.ARRAY_VERTEX] = at
	data[Mesh.ARRAY_NORMAL] = up
	data[Mesh.ARRAY_TEX_UV] = uv
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, data)
	return mesh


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
