extends SceneTree
# Rooms and bounce volumes without a renderer: gathering, placement,
# adaptation, the hook in the light rig and the fallback.
# Rendered light is checked by anka_room_views.gd.
const DIR := "res://addons/anka_world/environment/"
const Room := preload("res://addons/anka_world/environment/room.gd")
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const PLACES := [
	{"name": "shop", "frame": Transform3D.IDENTITY, "daylight": 0.1,
		"bounce": {"boxes": [{"low": [-3.0, 0.0, -4.0], "high": [3.0, 3.0, 4.0], "spacing": 0.6}]},
		"inside": {"low": [-3.0, 0.0, -4.0], "high": [3.0, 3.0, 4.0]}},
	{"name": "cellar", "frame": Transform3D(Basis(Vector3.UP, 2.1), Vector3(-4200.0, 61.0, 900.0)), "daylight": 0.03,
		"bounce": {"boxes": [{"low": [2.0, -0.4, -8.0], "high": [6.0, 2.2, 10.0], "spacing": 1.0},
				{"low": [6.2, -0.4, -2.0], "high": [9.0, 2.2, 2.0], "spacing": 0.7}], "margin": [2.0, 1.0, 2.0]},
		"inside": {"low": [2.0, -0.4, -8.0], "high": [6.0, 2.2, 10.0]}},
]
var failed := false

func check(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		failed = true

func _initialize(): run.call_deferred()

func run():
	for file in ["bounce.gd", "bounce_kernel.gd", "room.gd"]:
		var text := FileAccess.get_file_as_string(DIR + file).to_lower()
		for word in ["res://", "malibu", "moonbucks", "user://"]:
			check(not text.contains(word), file + " mentions " + word)
	for place in PLACES:
		var room := Room.new()
		root.add_child(room)
		var data: Dictionary = place.duplicate()
		data.lamps = [
			{"at": [3.0, 2.0, 0.0], "color": "ffd9a0", "day": 0.1, "night": 0.8, "range": 4.0, "angle": 60.0},
			{"at": [4.0, 2.0, 1.0], "color": "ffffff", "day": 0.0, "night": 0.5, "range": 6.0},
		]
		room.setup(place.frame, data)
		var region: AABB = room.bounce._region
		# One mesh in the middle, one across the edge, one well outside, and
		# one too small to matter.
		var box := BoxMesh.new()
		var speck := BoxMesh.new()
		speck.size = Vector3.ONE * 0.02
		for row in [[box, 0.0], [box, 0.5], [box, 2.0], [speck, 0.0]]:
			var at := region.get_center() + Vector3(region.size.x * row[1], 0.0, 0.0)
			room.add_mesh(row[0], place.frame * Transform3D(Basis.IDENTITY, at), Color(0.5, 0.25, 0.1))
		check(room.bounce.triangles == 22, "%s kept %d of 22 triangles" % [place.name, room.bounce.triangles])
		# Vertex colour is the paint.
		var tool := SurfaceTool.new()
		tool.begin(Mesh.PRIMITIVE_TRIANGLES)
		for p in [Vector3.ZERO, Vector3.RIGHT, Vector3.UP]:
			tool.set_color(Color(0.8, 0.4, 0.2))
			tool.add_vertex(p)
		room.add_mesh(tool.commit(), place.frame * Transform3D(Basis.IDENTITY, region.get_center()), Color(0.5, 1.0, 1.0), true)
		var paint: PackedFloat32Array = room.bounce._tris.slice(22 * 12)
		check(absf(paint[3] - 0.4) < 0.01 and absf(paint[7] - 0.4) < 0.01 and absf(paint[11] - 0.2) < 0.01, place.name + " paint")
		# Every triangle is in the grid cell under its middle, once.
		var grid: Dictionary = room.bounce._grid()
		var side: float = room.bounce._grid_cell
		for i in room.bounce.triangles:
			var f: PackedFloat32Array = room.bounce._tris.slice(i * 12, i * 12 + 12)
			var middle_ := Vector3(f[0], f[1], f[2]) + (Vector3(f[4], f[5], f[6]) + Vector3(f[8], f[9], f[10])) / 3.0
			var c := Vector3i(((middle_ - grid.low) / side).floor())
			if c.clamp(Vector3i.ZERO, grid.n - Vector3i.ONE) != c: continue
			var id: int = c.x + grid.n.x * (c.y + grid.n.y * c.z)
			check(grid.refs.slice(grid.cells[id], grid.cells[id + 1]).count(i) == 1, place.name + " grid")
		check(not room.build() and not room.bounce.active(), place.name + " must fall back without a device")
		var material := ShaderMaterial.new()
		room.bind(material)
		check(material.get_shader_parameter("anka_bounce_boxes") == 0, place.name + " fallback")
		var low := Room._vector(place.inside.low)
		var high := Room._vector(place.inside.high)
		var middle: Vector3 = place.frame * ((low + high) * 0.5)
		var street: Vector3 = place.frame * Vector3(low.x - 0.5, 1.0, 0.0)
		check(room.inside(middle) == 1.0 and room.inside(street) == 0.0, place.name + " inside")
		check(room.inside(place.frame * Vector3((low.x + high.x) * 0.5, high.y + 0.5, 0.0)) == 0.0, place.name + " roof")
		var door := room.inside(place.frame * Vector3(low.x + 0.6, (low.y + high.y) * 0.5, 0.0))
		check(door > 0.2 and door < 0.8, place.name + " doorway")
		# Adaptation takes time, ends at the same place at any frame rate.
		var ends := []
		for fps in [30, 144]:
			room.adapt(street, 0.0, true)
			check(is_equal_approx(room.level, 1.0), place.name + " outside")
			for i in fps:
				room.adapt(middle, 1.0 / fps)
			ends.append(room.level)
		check(ends[0] > place.daylight and ends[0] < 0.6 and is_equal_approx(ends[0], ends[1]), place.name + " adaptation")
		check(is_equal_approx(room.adapt(middle, 0.0, true), place.daylight), place.name + " returned level")
		room.update(middle, 0.0, Vector3.UP, Vector3.ONE, Vector3.ONE)
		check(is_equal_approx(room.level, place.daylight), place.name + " cut")
		check(room.lamps[0].visible and is_equal_approx(room.lamps[0].light_energy, 0.1) and not room.lamps[1].visible, place.name + " day lamps")
		room.update(middle, 1.0, Vector3.UP, Vector3.ONE, Vector3.ONE)
		check(room.lamps[1].visible and is_equal_approx(room.lamps[1].light_energy, 0.5), place.name + " night lamps")
		check((-room.lamps[0].global_basis.z).is_equal_approx(Vector3.DOWN), place.name + " downlight")
		room.update(middle + Vector3(500.0, 0.0, 0.0), 1.0, Vector3.UP, Vector3.ONE, Vector3.ONE)
		check(not room.active and not room.lamps[0].visible, place.name + " far away")
		room.free()

	# Exposure opens indoors by day and not at night, and defaults change nothing.
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup({"adaptation": 0.5})
	rig.sun_direction = Vector3(0.0, 0.9, 0.436)
	rig.update_light()
	var open: float = rig.environment.tonemap_exposure
	rig.local_level = 0.25
	rig.update_light()
	check(is_equal_approx(rig.environment.tonemap_exposure, open * 2.0), "Indoor exposure")
	rig.sun_direction = Vector3(0.0, -0.9, 0.436)
	rig.update_light()
	var night: float = rig.environment.tonemap_exposure
	rig.local_level = 1.0
	rig.update_light()
	check(is_equal_approx(rig.environment.tonemap_exposure, night), "Night exposure")

	if failed:
		quit(1)
		return
	print("ANKA ROOM OK")
	quit()
