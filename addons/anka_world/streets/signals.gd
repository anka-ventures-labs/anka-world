extends Node3D
## Traffic lights: masts, arms and heads in the sizes of a road authority's drawings, and what they show. When they show it says signal_clock.gd or a town's traffic.
##
##   signals.setup([{"at": foot, "id": "pier", "arm": 13.7, "lamp": 4.57, "heads": [13.4, 5.8], "beside": [0.0], "walk": [0.0], "button": 90.0}, ...])
##   signals.show_as("pier", clock.lamp(), clock.walk(), clock.hand(), clock.left())
##
## A mast's foot is at its origin and the arm reaches towards -Z, over the road. Who the heads are for drives towards +X, as on the far right of a crossing where people drive on
## the right. `heads` say how far out on the arm each hangs, `beside` and `walk` which way a head on the mast turns from there, in degrees to the left: `walk` 0 looks across the road
## to whoever comes from over there. Without `arm` it is a post with its heads on it. `lamp` is a street lamp's arm on top. Everything of one `id` shows the same, but {"group": 1} on a
## row is the other road of a crossing, and has a name of its own: "pier/1".
##
## Where a road has a warning and no lights: `beacons`, single amber lamps on the arm that somebody else lets blink with show_as(id, "amber") and "", and `warns`, signs with a walker.
##
## One mesh a mast, and all lamps together are one draw. `lamps` are the places where street light comes out, looking down.

const Shapes := preload("../props/shapes.gd")
const StreetLamp := preload("../props/street_lamp.gd")
const Lens := preload("signal_lens.gdshader")
const STEEL := Color("9a9fa0")
const BLACK := Color("17181a")
# A side of the sign with the walker, 36 inches.
const SIGN := 0.914
const TONES := ["red", "amber", "green"]

## By name, as in signal_standards.json, or a table of your own that looks like one of its rows.
static var _tables := {}
var steel: Material
## Of the lamps' lenses: `props/lamp_glass.gdshader`, and turn it on at night.
var glass: Material
## How brightly a light burns, times a white card in the same scene. By night less is enough.
var power := 3.0: set = _burn
var lamps: Array[Transform3D] = []
## Posts for whoever must not walk or drive through one: [where the foot is, how thick].
var posts := []
var _look := ShaderMaterial.new()
var _many: MultiMesh
# id -> [instance, 0 to 2 for a lens or 3 for people]
var _of := {}
var _shown := {}


func _init() -> void:
	_look.shader = Lens
	_burn(power)


func _burn(value: float) -> void:
	power = value
	_look.set_shader_parameter("power", value)


static func standard(name) -> Dictionary:
	if name is Dictionary: return name
	if _tables.is_empty(): _tables = JSON.parse_string(FileAccess.get_file_as_string((Lens as Resource).resource_path.get_base_dir().path_join("signal_standards.json")))
	return _tables[name]


# A row of the table between two of its rows.
static func _between(rows: Array, reach: float) -> Dictionary:
	var k := 0
	while k < rows.size() - 2 and rows[k + 1].reach < reach: k += 1
	if rows.size() < 2: return rows[0].duplicate()
	var t := clampf(inverse_lerp(rows[k].reach, rows[k + 1].reach, reach), 0.0, 1.0)
	var out := {}
	for key in rows[k]: out[key] = lerpf(rows[k][key], rows[k + 1][key], t)
	return out


## How high the arm's middle is that far out from the mast. It leaves steeply and is nearly level at its end.
static func high_at(row: Dictionary, out: float) -> float:
	var arm := _between(standard(row.get("by", "caltrans")).arms, row.arm)
	var t := clampf(out / row.arm, 0.0, 1.0)
	var climbs: float = tan(deg_to_rad(arm.steep)) * row.arm
	return arm.leaves + climbs * t + (arm.end - arm.leaves - climbs) * t * t


## Every head of a mast: {"at": middle of its front, -Z is where it looks, "people": whether it is for them}
static func faces(row: Dictionary) -> Array:
	var by := standard(row.get("by", "caltrans"))
	var out := []
	var ahead := Basis(Vector3.UP, PI / 2)
	for far in row.get("heads", []): out.append({"at": Transform3D(ahead, Vector3(-0.26, high_at(row, far), -far)), "people": false})
	for far in row.get("beacons", []): out.append({"at": Transform3D(ahead, Vector3(-0.26, high_at(row, far), -far)), "people": false, "one": true})
	for far in row.get("warns", []): out.append({"at": Transform3D(ahead, Vector3(-0.2, high_at(row, far), -far)), "people": false, "warns": true})
	var tall: float = by.head.section * 3.0
	for k in row.get("beside", []).size():
		# On its side of the mast, away from the traffic it is for.
		var turned := Basis(Vector3.UP, deg_to_rad(row.beside[k])) * ahead
		out.append({"at": Transform3D(turned, Vector3(0, by.beside + tall * 0.5, 0) + turned * Vector3(0.0, 0, -0.18 - _mast(row, by).foot * 0.5 - by.head.deep)), "people": false})
	for turn in row.get("walk", []):
		var turned := Basis(Vector3.UP, deg_to_rad(turn))
		out.append({"at": Transform3D(turned, Vector3(0, by.walk + 0.23, 0) + turned * Vector3(0.44, 0, -0.12)), "people": true})
	return out


## Where somebody presses, on the mast, its -Z towards them. An empty Transform3D without a button.
static func button(row: Dictionary) -> Transform3D:
	if not row.has("button"): return Transform3D()
	var by := standard(row.get("by", "caltrans"))
	var turned := Basis(Vector3.UP, deg_to_rad(row.button))
	return Transform3D(turned, Vector3(0, by.button, 0) + turned * Vector3(0, 0, -_mast(row, by).foot * 0.5 - 0.03))


static func _mast(row: Dictionary, by: Dictionary) -> Dictionary:
	if row.has("arm"): return by.mast.merged({"high": by.mast.high if row.has("lamp") else by.mast.bare}, true)
	return by.post


## The mast with everything on it but the lenses. Surfaces: what is painted or galvanised, and the glass of a street lamp if it has one.
static func build(row: Dictionary, steel_: Material = null, glass_: Material = null) -> ArrayMesh:
	var by := standard(row.get("by", "caltrans"))
	var solid := Shapes.new()
	var mast := _mast(row, by)
	solid.bar(Transform3D(Basis(), Vector3(0, 0.025, 0)), Vector3(mast.plate, 0.05, mast.plate), STEEL, 0.008)
	solid.tube(PackedVector3Array([Vector3(0, 0.05, 0), Vector3(0, mast.high, 0)]), PackedFloat32Array([mast.foot * 0.5, mast.top * 0.5]), 16, STEEL)
	solid.turned(Transform3D(Basis(Vector3.RIGHT, -PI / 2), Vector3(0, mast.high, 0)), PackedVector2Array([Vector2(mast.top * 0.5, 0), Vector2(mast.top * 0.34, 0.03), Vector2(0.0, 0.045)]), 16, STEEL)
	if row.has("arm"):
		var thick: float = _between(by.arms, row.arm).thick
		var path := PackedVector3Array()
		var radii := PackedFloat32Array()
		for i in 13:
			var far: float = row.arm * i / 12.0
			path.append(Vector3(0, high_at(row, far), -far))
			radii.append(maxf(thick - by.taper * far, 0.08) * 0.5)
		solid.tube(path, radii, 12, STEEL)
		# The plates that hold it.
		solid.bar(Transform3D(Basis(Vector3.RIGHT, deg_to_rad(_between(by.arms, row.arm).steep)), Vector3(0, path[0].y + 0.07, -mast.foot * 0.5 - 0.04)), Vector3(0.36, 0.36, 0.07), STEEL, 0.006)
	var mesh := ArrayMesh.new()
	var style := _lamp(row, by)
	if style: StreetLamp.reach_out(solid, style)
	for face in faces(row): _head(solid, face, by.head)
	if row.has("button"):
		var press := button(row)
		solid.bar(press, Vector3(0.127, 0.33, 0.06), BLACK, 0.012)
		solid.turned(press * Transform3D(Basis(Vector3.UP, PI), Vector3(0, -0.09, -0.03)), PackedVector2Array([Vector2(0.034, 0.0), Vector2(0.032, 0.012), Vector2(0.0, 0.016)]), 14, STEEL)
	solid.add_to(mesh, steel_)
	if style:
		var pane := Shapes.new()
		pane.bar(Transform3D(Basis(), StreetLamp.lens(style).origin + Vector3(0, 0.004, 0)), Vector3(0.26, 0.012, 0.43), Color.WHITE, 0.003)
		pane.add_to(mesh, glass_)
	return mesh


static func _lamp(row: Dictionary, by: Dictionary) -> Dictionary:
	if not row.has("lamp") or by.lamps.is_empty(): return {}
	var arm := _between(by.lamps, row.lamp)
	return {"height": arm.high, "arm": row.lamp, "rise": arm.rise, "top": 0.062, "tint": STEEL}


## A street lamp of the same maker, for props/street_lamp.gd.
static func lamp_style(reach: float, name := "caltrans") -> Dictionary:
	var by := standard(name)
	var arm := _between(by.lamps, reach)
	return {"height": arm.high, "arm": reach, "rise": arm.rise, "foot": by.lamp_post.foot, "top": by.lamp_post.top, "base": Vector2(by.lamp_post.base, 0.04), "tint": STEEL}


static func _head(solid: Shapes, face: Dictionary, size: Dictionary) -> void:
	var at: Transform3D = face.at
	if face.people:
		solid.bar(at * Transform3D(Basis(), Vector3(0, 0, 0.11)), Vector3(0.47, 0.42, 0.2), BLACK, 0.02)
		# A brow against the sun.
		solid.bar(at * Transform3D(Basis(Vector3.RIGHT, deg_to_rad(-6)), Vector3(0, 0.2, -0.08)), Vector3(0.46, 0.008, 0.2), BLACK, 0.002)
		for up in [-0.14, 0.14]: solid.tube(PackedVector3Array([at * Vector3(-0.2, up, 0.12), at * Vector3(-0.42, up, 0.12)]), PackedFloat32Array([0.02, 0.02]), 8, BLACK)
		return
	if face.has("warns"):
		var half := SIGN * 0.7071
		solid.plate(at * Transform3D(Basis(Vector3.UP, PI / 2), Vector3(0, 0, 0.012)), PackedVector2Array([Vector2(half, 0), Vector2(0, half), Vector2(-half, 0), Vector2(0, -half)]), 0.004, STEEL, 0.0)
		solid.bar(at * Transform3D(Basis(), Vector3(0, 0, 0.07)), Vector3(0.09, 0.6, 0.1), STEEL, 0.01)
		return
	var many := 1 if face.has("one") else 3
	var tall: float = size.section * many
	solid.bar(at * Transform3D(Basis(), Vector3(0, 0, size.deep * 0.5)), Vector3(size.section, tall, size.deep), BLACK, 0.015)
	if size.backplate > 0.0: _plate(solid, at * Transform3D(Basis(), Vector3(0, 0, 0.03)), Vector2(size.section, tall) + Vector2.ONE * size.backplate * 2.0, size.round)
	for k in many: _visor(solid, at * Transform3D(Basis(Vector3.RIGHT, deg_to_rad(-size.tilt)), Vector3(0, size.section * ((many - 1) / 2 - k), 0)), size.lens * 0.5 + 0.012, size.visor)
	# What it hangs on.
	solid.bar(at * Transform3D(Basis(), Vector3(0, 0, size.deep + 0.04)), Vector3(0.09, tall * 0.5, 0.1), BLACK, 0.01)


static func _plate(solid: Shapes, at: Transform3D, size: Vector2, round_: float) -> void:
	var edge := PackedVector2Array()
	for k in 4:
		var corner := Vector2(1 if k in [0, 3] else -1, 1 if k < 2 else -1) * (size * 0.5 - Vector2.ONE * round_)
		for i in 4: edge.append(corner + Vector2.from_angle(PI / 2 * k + PI / 6 * i) * round_)
	solid.plate(at * Transform3D(Basis(Vector3.UP, PI / 2), Vector3.ZERO), edge, 0.004, BLACK, 0.0)


# A tunnel with a slit below, seen from outside and from inside.
static func _visor(solid: Shapes, at: Transform3D, radius: float, long: float) -> void:
	for inside in [false, true]:
		var rows := []
		for z in [0.0, -long]:
			var ring := PackedVector3Array()
			for i in 13:
				var a := deg_to_rad(-50.0 + 280.0 * i / 12.0)
				ring.append(at * Vector3(cos(a) * (radius - 0.003 * int(inside)), sin(a) * (radius - 0.003 * int(inside)), z))
			rows.append(ring)
		if inside: rows.reverse()
		solid.skin(rows, BLACK)


func setup(rows: Array) -> void:
	for child in get_children(): child.queue_free()
	lamps.clear()
	posts.clear()
	_of.clear()
	_shown.clear()
	var lenses := []
	for row in rows:
		var by := standard(row.get("by", "caltrans"))
		var node := MeshInstance3D.new()
		node.mesh = build(row, steel if steel else _plain(), glass)
		node.transform = row.at
		node.visibility_range_end = 900.0
		add_child(node)
		posts.append([row.at.origin, _mast(row, by).foot * 0.5])
		var style := _lamp(row, by)
		if style: lamps.append(row.at * StreetLamp.lens(style))
		var id := name_of(row)
		if not _of.has(id): _of[id] = []
		for face in faces(row):
			var front: Transform3D = row.at * face.at * Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0, -0.006))
			if face.people:
				_of[id].append([lenses.size(), 3])
				lenses.append(front.scaled_local(Vector3(0.4, 0.35, 1.0)))
				continue
			if face.has("warns"):
				_of[id].append([lenses.size(), 4])
				lenses.append(front.scaled_local(Vector3(SIGN, SIGN, 1.0) * 1.4142))
				continue
			if face.has("one"):
				_of[id].append([lenses.size(), 1])
				lenses.append(front.scaled_local(Vector3(by.head.lens, by.head.lens, 1.0)))
				continue
			for k in 3:
				_of[id].append([lenses.size(), k])
				lenses.append(front * Transform3D(Basis.from_scale(Vector3(by.head.lens, by.head.lens, 1.0)), Vector3(0, by.head.section * (1 - k), 0)))
	_many = MultiMesh.new()
	_many.transform_format = MultiMesh.TRANSFORM_3D
	_many.use_custom_data = true
	_many.mesh = QuadMesh.new()
	_many.instance_count = lenses.size()
	for i in lenses.size(): _many.set_instance_transform(i, lenses[i])
	var all := MultiMeshInstance3D.new()
	all.multimesh = _many
	all.material_override = _look
	all.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(all)
	for id in _of: show_as(id, "red")


## Posts for a town's lights: one where each road has to stop, on the side that people drive on, `out` metres from the edge of its outermost lane. Then in every frame `follow(traffic)`.
## The map knows which crossings have lights and not where their posts stand.
static func of_town(network, by := "plain", out := 0.7) -> Array:
	var right := 1.0 if network.side == "right" else -1.0
	var found := {}
	for id in network.lanes.size():
		if network.is_turn(id): continue
		for turn in network.lanes[id].next:
			var row: Dictionary = network.lanes[turn]
			if int(row.get("phase", -1)) < 0: continue
			var end: Vector3 = network.point(id, network.length(id))
			var way: Vector3 = network.way(id, network.length(id))
			var beside := way.cross(Vector3.UP) * right
			var at: Vector3 = end + beside * (float(network.lanes[id].width) * 0.5 + out)
			var key := "%d/%d/%d" % [row.junction, row.phase, roundi(atan2(way.x, way.z) / (PI / 4))]
			if found.has(key) and (at - found[key].at.origin).dot(beside) <= 0.0: continue
			# Its own +X is the way that they drive.
			found[key] = {"at": Transform3D(Basis(Vector3.UP, atan2(-way.z, way.x)), at), "by": by, "beside": [0.0], "id": "turn %d" % turn, "turn": turn}
			break
	return found.values()


func follow(traffic) -> void:
	for id in _of:
		if id.begins_with("turn "): show_as(id, traffic.light(int(id.trim_prefix("turn "))))


static func name_of(row: Dictionary) -> String:
	return str(row.get("id", "")) + ("/%d" % row.group if row.get("group", 0) else "")


static func _plain() -> StandardMaterial3D:
	var look := StandardMaterial3D.new()
	look.vertex_color_use_as_albedo = true
	look.roughness = 0.55
	return look


## What all heads of that name show. `lamp` is "red", "amber", "green" or "" for none, `walk` "walk", "hurry" or "wait", `hand` whether the hand is lit in this instant, `left` the
## seconds to be read beside it. Costs nothing while nothing changes, so call it in every frame.
func show_as(id: String, lamp: String, walk := "wait", hand := true, left := 0.0) -> void:
	if not _of.has(id): return
	var seconds := ceili(left) if walk == "hurry" else -1
	var now := [lamp, walk, hand, seconds]
	if _shown.get(id) == now: return
	_shown[id] = now
	for row in _of[id]:
		if row[1] < 3: _many.set_instance_custom_data(row[0], Color(row[1], 1.0 if TONES[row[1]] == lamp else 0.0, 0, 0))
		elif row[1] == 4: _many.set_instance_custom_data(row[0], Color(4, 0, 0, 0))
		else: _many.set_instance_custom_data(row[0], Color(3, 1.0, 2.0 if walk == "walk" else (1.0 if hand else 0.0), seconds))


## What they show now: [lamp, walk, hand, seconds].
func shown(id: String) -> Array:
	return _shown.get(id, [])
