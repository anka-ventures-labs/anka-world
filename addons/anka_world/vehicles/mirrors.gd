extends Node
## The three mirrors of a car, drawn in turn, one a frame, and only those in sight. From Wanderlust's Malibu, for any car whose sheet
## lists cabin.mirrors: {part, center, span, yaw, tilt, fov, toe}.
##
##   var mirrors := Mirrors.new()
##   car.add_child(mirrors)
##   mirrors.setup(car)
##   mirrors.follow(camera, in_the_seat, night)        # every frame

const Surroundings := preload("surroundings.gd")
const LOOK := preload("mirror.gdshader")
const WIDE := 320

var views: Array[Dictionary] = []
var _next := 0
var _was := false
var _car


func setup(car) -> bool:
	_car = car
	for lens in car.sheet.get("cabin", {}).get("mirrors", []):
		var pane: MeshInstance3D = car.body.node(lens.part, "mirror")
		if not pane: continue
		var view := SubViewport.new()
		view.size = Vector2i(WIDE, maxi(48, roundi(WIDE * lens.span[1] / lens.span[0])))
		view.render_target_update_mode = SubViewport.UPDATE_DISABLED
		view.world_3d = car.get_world_3d()
		add_child(view)
		var camera := Camera3D.new()
		# The middle one looks back through the car, past its seats.
		camera.cull_mask = 1 | Surroundings.LAYER | (0 if lens.toe != 0 else Surroundings.INSIDE)
		camera.near = 0.12
		camera.fov = lens.fov
		camera.far = 650.0
		view.add_child(camera)
		var glass := ShaderMaterial.new()
		glass.shader = LOOK
		glass.set_shader_parameter("rear_view", view.get_texture())
		glass.set_shader_parameter("curvature", 0.175 if lens.toe != 0 else 0.025)
		pane.mesh = charted(pane.mesh)
		var middle := Vector3(lens.center[0], lens.center[1], lens.center[2])
		views.append({"view": view, "camera": camera, "pane": pane, "glass": glass, "plain": pane.material_override, "at": middle,
			"mount": Transform3D(Basis.from_euler(Vector3(deg_to_rad(lens.tilt), PI + deg_to_rad(lens.yaw), 0)), middle)})
	return not views.is_empty()


# A pane with the picture's own coordinates on it, across as a mirror has it.
static func charted(mesh: Mesh) -> ArrayMesh:
	var arrays := mesh.surface_get_arrays(0)
	var box := mesh.get_aabb()
	var uv := PackedVector2Array()
	for p in arrays[Mesh.ARRAY_VERTEX]: uv.append(Vector2((box.end.x - p.x) / box.size.x, (p.y - box.position.y) / box.size.y))
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_COLOR] = null
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return out


func follow(eye: Camera3D, seated: bool, night := 0.0, all := false) -> void:
	if seated != _was:
		# From the street a mirror shows the street, like the rest of the car.
		for one in views: one.pane.material_override = one.glass if seated else one.plain
		all = true
	_was = seated
	if not seated: return
	for go in views.size():
		var one := views[(_next + go) % views.size()]
		if not all and not eye.is_position_in_frustum(_car.shell.global_transform * one.at): continue
		one.camera.global_transform = _car.shell.global_transform * one.mount
		one.glass.set_shader_parameter("night", night)
		one.view.render_target_update_mode = SubViewport.UPDATE_ONCE
		if all: continue
		_next = (_next + go + 1) % views.size()
		return
