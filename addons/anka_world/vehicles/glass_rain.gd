extends Node3D
## The wipers of a car and the water that whoever sits in it looks through.
## What is on which pane stands in the car's sheet, under cabin.rain:
##   wipers  [[spindle x, y, rubber from, to], ...] in metres on the windscreen's chart
##   arc     [resting angle, half stroke], radians from the right. Below zero the stroke goes clockwise, as on a car made for the other side
##   panes   [{part, finish, across, up, drift, opens}], `across` and `up` say how a point becomes metres on the pane

const Wipers := preload("wipers.gd")
const Windscreen := preload("windscreen.gd")
const Water := preload("glass_rain.gdshader")

var state := Wipers.new()
var glass := Windscreen.new()
var front: MeshInstance3D
# Every sheet of water, on the pane it runs down.
var panes: Array[MeshInstance3D] = []
var _side: Array[Dictionary] = []
var _drawn := INF
var _wind := 0.0
## Whether the eye is in the car.
var inside := false


func setup(body, screen: Dictionary, plan: Dictionary) -> void:
	glass.setup(screen)
	if plan.has("arc"):
		state.park = plan.arc[0]
		state.throw = plan.arc[1]
	var water := _water(not plan.get("wipers", []))
	# Without a wiper nothing is swept.
	for i in 2 if plan.get("wipers", []) else 0:
		var row: Array = plan.wipers[mini(i, plan.wipers.size() - 1)]
		water.set_shader_parameter(["left_pivot", "right_pivot"][i], Vector4(row[0], row[1], row[2], row[3]))
	water.set_shader_parameter("arc", Vector2(state.park, state.throw))
	front = _sheet(self, glass.sheet_mesh(), water)
	for row in plan.get("wipers", []): add_child(glass.wiper(Vector4(row[0], row[1], row[2], row[3])))
	for row in plan.get("panes", []):
		var pane: MeshInstance3D = body.node(row.part, row.finish)
		assert(pane, "No pane %s_%s" % [row.part, row.finish])
		var mat := _water(true)
		mat.set_shader_parameter("drift", row.drift)
		if row.get("opens", false):
			mat.set_shader_parameter("driver", true)
			for key in ["axis", "travel", "belt"]: mat.set_shader_parameter(key, body.finishes[row.finish].get_shader_parameter(key))
		_wet(pane, mat, _axis(row.across), _axis(row.up))
		_side.append({"mat": mat, "drift": float(row.drift), "finish": row.finish, "body": body, "flat": row.get("flat", false)})
	_sweep()


## Once a step of the simulation. `mode` is one of Wipers.MODES.
func step(dt: float, mode: int, rain: float, speed: float) -> void:
	state.advance(dt, mode, rain, speed)
	follow(speed)


## For a game that steps `state` itself, or puts its own there: afterwards, instead of `step`.
func follow(speed: float) -> void:
	_sweep()
	_wind = minf(1.0, absf(speed) * 0.041)


## Every drawn frame. From the street the glass shows its own beads.
func show_at(seated: bool, rain: float) -> void:
	inside = seated
	for pane in panes: pane.visible = inside and rain > 0.0
	if not inside or rain <= 0.0: return
	var water: ShaderMaterial = front.material_override
	water.set_shader_parameter("travel_phase", state.front_travel)
	water.set_shader_parameter("sweep", Vector4(state.phase, state.rate, state.park_age, state.last_rate))
	water.set_shader_parameter("drift", lerpf(-0.74, 1.36, _wind))
	for row in _side:
		# On a roof only the wind moves it.
		row.mat.set_shader_parameter("travel_phase", state.wind_seconds if row.flat else state.seconds * row.drift)
		if row.flat: row.mat.set_shader_parameter("drift", _wind)
		var open = row.body.finishes[row.finish].get_shader_parameter("open")
		row.mat.set_shader_parameter("open", open if open != null else 0.0)
	for mat in [water] + _side.map(func(r): return r.mat):
		mat.set_shader_parameter("seconds", state.seconds)
		mat.set_shader_parameter("rain", rain)


func _water(unswept: bool) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = Water
	# Above the tint of the same pane.
	mat.render_priority = 1
	mat.set_shader_parameter("unswept", unswept)
	return mat


static func _axis(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


func _wet(pane: MeshInstance3D, mat: ShaderMaterial, across: Vector3, up: Vector3) -> void:
	var arrays := pane.mesh.surface_get_arrays(0)
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var uv := PackedVector2Array()
	uv.resize(points.size())
	for i in points.size(): uv[i] = Vector2(points[i].dot(across), points[i].dot(up))
	var plain := []
	plain.resize(Mesh.ARRAY_MAX)
	plain[Mesh.ARRAY_VERTEX] = points
	plain[Mesh.ARRAY_TEX_UV] = uv
	plain[Mesh.ARRAY_INDEX] = arrays[Mesh.ARRAY_INDEX]
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, plain)
	_sheet(pane, mesh, mat)


func _sheet(parent: Node3D, mesh: Mesh, mat: ShaderMaterial) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = mat
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visible = false
	parent.add_child(node)
	panes.append(node)
	return node


func _sweep() -> void:
	if state.angle == _drawn: return
	_drawn = state.angle
	glass.sweep(_drawn)
