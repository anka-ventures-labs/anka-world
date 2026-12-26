extends RefCounted
## The inside of a car whose surfaces are kind "inside" in its sheet. It takes
## its daylight from the panes listed there, and its night light from the car's
## own light lines and screen. The body dresses the meshes; this lights them.

const Bodywork := preload("../dressing/bodywork.gd")
const Windows := preload("../interior/windows.gd")

var materials: Array[ShaderMaterial] = []
var plan: Dictionary
var corners := PackedVector3Array()
var passing := PackedFloat32Array()


## `plan` is the sheet's "cabin": openings [[share, corner x4]...], lines
## [[from, to]...] and display {center, right, up, size}.
func setup(body: Bodywork, cabin: Dictionary) -> void:
	plan = cabin
	for pane in plan.get("openings", []):
		passing.append(pane[0])
		for i in 4: corners.append(vector(pane[i + 1]))
	var from := PackedVector3Array()
	var to := PackedVector3Array()
	for line in plan.get("lines", []):
		from.append(vector(line[0]))
		to.append(vector(line[1]))
	for finish in body.finishes:
		if body.sheet.finishes[finish].kind != "inside": continue
		var mat: ShaderMaterial = body.finishes[finish]
		materials.append(mat)
		glaze(mat)
		mat.set_shader_parameter("line_from", from)
		mat.set_shader_parameter("line_to", to)
		mat.set_shader_parameter("lines", from.size())
		if plan.has("display"):
			mat.set_shader_parameter("panel_corner", _screen(plan.display))
			mat.set_shader_parameter("panel_back", plan.display.get("bounce", 0.0))


## Tell any material that uses interior/windows.gdshaderinc which panes let
## the light in, such as the skin and clothes of whoever sits here.
func glaze(mat: ShaderMaterial) -> void:
	Windows.glaze(mat, corners, passing)


## Put a copy of the one modelled seat at each place in the sheet.
static func seat(body: Bodywork, places: Array) -> void:
	var first: Array = body.parts.get("seat", []).duplicate()
	for i in places.size():
		var at := vector(places[i])
		for node: MeshInstance3D in first:
			var copy := node if i == 0 else node.duplicate() as MeshInstance3D
			if i:
				copy.name = String(node.name) + "_%d" % (i + 1)
				node.get_parent().add_child(copy)
			copy.position = at
			copy.set_instance_shader_parameter("place", at)


static func vector(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


## Corners round the picture, seen from the seats.
static func _screen(display: Dictionary) -> PackedVector3Array:
	var middle := vector(display.center)
	var x: Vector3 = vector(display.right) * display.size[0] * 0.5
	var y: Vector3 = vector(display.up) * display.size[1] * 0.5
	return PackedVector3Array([middle - x - y, middle + x - y, middle + x + y, middle - x + y])


## The screen itself, one unit quad with its picture the right way up.
static func screen_mesh(display: Dictionary) -> ArrayMesh:
	var corner := _screen(display)
	var facing := vector(display.right).cross(vector(display.up)).normalized()
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = corner
	arrays[Mesh.ARRAY_NORMAL] = PackedVector3Array([facing, facing, facing, facing])
	arrays[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 1), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0)])
	arrays[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 2, 1, 0, 3, 2])
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


## Light outside: of the sky on a level white card, of the sun on a card
## facing it, which way the sun is in body space, and the ground's colour.
func daylight(sky: Vector3, sun: Vector3, toward: Vector3, shining: bool, ground := Vector3.ONE * 0.2) -> void:
	var road := (sky + (sun * maxf(toward.y, 0.0) if shining else Vector3.ZERO)) * ground
	for mat in materials:
		mat.set_shader_parameter("groundlight", road)
		mat.set_shader_parameter("skylight", sky)
		mat.set_shader_parameter("sunlight", sun)
		mat.set_shader_parameter("sun", Vector4(toward.x, toward.y, toward.z, 1.0 if shining else 0.0))


## What the town throws in by night, on a card outside: its windows, signs and glowing sky.
func nightlight(town: Vector3) -> void:
	for mat in materials: mat.set_shader_parameter("nightlight", town)


## How far the eye has opened to the cabin, 1 for not at all, and how much
## further it makes out its darkest corners, 0 for no further.
func adapt(gain: float, lift := 0.0) -> void:
	for mat in materials:
		mat.set_shader_parameter("adapted", gain)
		mat.set_shader_parameter("lifted", lift)


## What the light lines and the screen give off. `spill` is about how much of
## it falls on whoever sits here.
var spill := Vector3.ZERO

func glow(lines: Vector3, screen: Vector3) -> void:
	spill = lines * 0.03 + screen * 0.05
	for mat in materials:
		mat.set_shader_parameter("line_glow", lines)
		mat.set_shader_parameter("panel_glow", screen)


## Where a part turned about the sheet's own axis stands, such as the wheel.
static func turned(part: Dictionary, angle: float) -> Transform3D:
	var pivot := vector(part.pivot)
	var basis := Basis(vector(part.axis).normalized(), angle)
	return Transform3D(basis, pivot - basis * pivot)
