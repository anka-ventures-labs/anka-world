extends Node
## Live mirrors for whoever sits in the car. One is drawn each frame, those in view first, so three cost about as much as one.
## A row of the sheet's cabin.mirrors: {part, center, span, yaw, tilt, fov, toe} with angles in degrees and `toe` in radians, 0 for the
## one in the middle. The glass itself is the body's <part>_mirror.

const Surroundings := preload("../surroundings.gd")
const Glass := preload("mirror.gdshader")
# How far the outer ones look down at the kerb while reversing, radians.
const DIP := 0.215

var views := []
var dips := true
var _index := 0
var _dip := 0.0
var _inside := false


func setup(body, rows: Array, across := 320) -> void:
	for row in rows:
		var viewport := SubViewport.new()
		viewport.size = Vector2i(across, roundi(across * row.span[1] / row.span[0]))
		viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
		add_child(viewport)
		var camera := Camera3D.new()
		# The middle one looks back through the car, past its seats.
		camera.cull_mask = 1 | Surroundings.LAYER | Surroundings.SMALL | (0 if row.toe != 0 else Surroundings.INSIDE)
		camera.near = 0.12
		camera.far = 650
		camera.fov = row.fov
		viewport.add_child(camera)
		var glass := ShaderMaterial.new()
		glass.shader = Glass
		glass.set_shader_parameter("rear_view", viewport.get_texture())
		glass.set_shader_parameter("curvature", 0.175 if row.toe != 0 else 0.025)
		glass.set_shader_parameter("shaped", true)
		var pane: MeshInstance3D = body.node(row.part, "mirror")
		assert(pane, "No glass called %s_mirror" % row.part)
		pane.mesh = charted(pane.mesh)
		var angles := Vector3(deg_to_rad(row.tilt), PI + deg_to_rad(row.yaw), 0)
		views.append({
			"viewport": viewport, "camera": camera, "glass": glass, "pane": pane, "plain": pane.material_override,
			"mount": Transform3D(Basis.from_euler(angles), Vector3(row.center[0], row.center[1], row.center[2])),
			# The glass toes in, whichever way its camera looks.
			"across": Vector3.RIGHT.rotated(Vector3.UP, row.toe) * (row.span[0] * 0.5), "up": Vector3.UP * (row.span[1] * 0.5),
			"side": row.toe != 0, "dirty": true})


# A pane with the picture's own coordinates on it, across as a mirror has it.
static func charted(mesh: Mesh) -> ArrayMesh:
	var arrays := mesh.surface_get_arrays(0)
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var box := mesh.get_aabb()
	var uv := PackedVector2Array()
	for p in points: uv.append(Vector2((box.end.x - p.x) / box.size.x, (p.y - box.position.y) / box.size.y))
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_COLOR] = null
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return out


## The cameras whose pictures somebody in the car sees, for whoever has to know what is looked at: streets/fleet.gd's `eyes`. None from the street.
func eyes() -> Array: return views.map(func(view): return view.camera) if _inside else []


## False when all four corners lie outside one side of the picture.
func in_view(view: Dictionary, car: Transform3D, planes: Array[Plane]) -> bool:
	for plane in planes:
		var extent := absf(plane.normal.dot(car.basis * view.across)) + absf(plane.normal.dot(car.basis * view.up))
		if plane.distance_to(car * view.mount.origin) > extent: return false
	return true


## Every frame. `inside` while the eye is in the car, and `cut` when it has just jumped: then all are drawn at once.
func sync(car: Transform3D, camera: Camera3D, inside: bool, reversing := false, dt := 0.0, cut := false, daylight := 1.0) -> void:
	cut = cut or not _inside
	if inside != _inside:
		# From the street a mirror shows the street, like the rest of the car.
		for view in views: view.pane.material_override = view.glass if inside else view.plain
	_inside = inside
	if not inside or views.is_empty(): return
	var target := DIP if reversing and dips else 0.0
	_dip = target if cut else lerpf(_dip, target, 1.0 - exp(-8.0 * dt))
	if cut:
		for view in views: _refresh(view, car, daylight)
		return
	var planes := camera.get_frustum()
	var chosen := -1
	for offset in views.size():
		var i := (_index + offset) % views.size()
		var view: Dictionary = views[i]
		if not in_view(view, car, planes): view.dirty = true
		# One that comes back into view may take the turn of another.
		elif view.dirty and (chosen < 0 or not views[chosen].dirty): chosen = i
		elif offset == 0: chosen = i
	if chosen >= 0: _refresh(views[chosen], car, daylight)
	_index = (_index + 1) % views.size()


func _refresh(view: Dictionary, car: Transform3D, daylight: float) -> void:
	var mount: Transform3D = view.mount
	if view.side: mount = mount.rotated_local(Vector3.RIGHT, -_dip)
	view.camera.global_transform = car * mount
	# The correction belongs to the light of this picture.
	view.glass.set_shader_parameter("night", 1.0 - daylight)
	view.viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
	view.dirty = false
