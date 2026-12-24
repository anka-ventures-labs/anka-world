extends Node3D
# The arms of whoever plays, holding a weapon and working it. Knows no keys, sounds or weapons: it goes by the model's nodes, the sheet,
# and what `action.gd` or `blade.gd` is doing.
#
#   hands.wear("res://assets/hands/field")      whose arms: a folder that tools/weapons/hands.py made
#   hands.learn(model, sheet, id)               while loading: where each finger lies, felt out on the mesh, 0.06 to 1 s. Kept until the model is freed
#   hands.take(model)                           now it is in the hands. take(null): nothing, and the arms go down out of sight
#   hands.tick(dt, head, action, held)          every frame, after the model has its place and moves.gd has moved its parts
#
# How it is done: a hand is laid with its palm on the thing, and each finger closes joint by joint until it touches. Some thirty places are tried
# and the best is kept: fingers round it, palm on it, the wrist not broken, the sight free. That is done once. Each frame only the arm is bent,
# from a shoulder under the head to the hand, and what is lent to a moving part goes with that part. Between two holds a hand goes in
# an eased way. All follows from the action's phase, so the frame rate changes nothing, and a reload that is broken off is left from where it was.
#
# Metres, and degrees for joints. `holds.json` says, by weapon, where the hand should lie otherwise than it finds by itself.
const Aim := preload("res://addons/anka_world/weapons/aim.gd")
const Cases := preload("res://addons/anka_world/weapons/cases.gd")
const HOLDS := "res://addons/anka_world/weapons/holds.json"
const SWINGS := "res://addons/anka_world/weapons/swings.json"

signal let_go(place: Transform3D) # what was thrown leaves the hand here

const RIGHT := 0
const LEFT := 1
const BONES := 20 # of one arm: upper arm, forearm, two that share out its twist, hand, and three for each finger from the thumb on
const HAND := 4
const FULL := [85.0, 100.0, 62.0] # the three joints of a finger close at most so far from how they lie at rest. Textbooks say 90, 100 and 80
const OPEN := [0.0, 0.0, 4.0, 6.0, 0.0, 12.0, 14.0, 8.0, 0.0, 14.0, 16.0, 10.0, 0.0, 16.0, 18.0, 12.0, 0.0, 18.0, 20.0, 14.0] # a hand that holds nothing
const PINCH := [-15.0, -10.0, 0.0, 0.0, 0.0, 60.0, 30.0, 10.0, 0.0, 62.0, 34.0, 14.0, 0.0, 66.0, 48.0, 26.0, 0.0, 70.0, 54.0, 30.0] # one that brings a round
const PINCHED := Vector3(0.032, 0.078, 0.065) # where that round is, in the right hand: between the pads of thumb and index
const POINTS := 0.98 # and where it points: radians from the fingers towards the palm
const RANGE := 15.0 # degrees a joint may end from how it was measured: about what people differ by. Only to get out of the thing it opens further
const UNSEEN := 40.0 # and a joint that no photograph shows
const PRESS := 0.0015 # metres that flesh gives way
const ELBOW := 0.9 # radians it may swing to either side of where it hangs,
const SWING := 2.0 # and with a blade or a club, where it goes up and out
const EASY := 0.9 # of its length an arm is stretched before the shoulder goes along,
const LEAN := 0.17 # at most so many metres. A shoulder blade gives some 0.08 and the turn of the chest the rest. ESTIMATE
const FINE := 100.0
const PRESENT := 13.0 # 1/s, how fast a gun is brought up to be loaded. ESTIMATE
const POCKET := Vector3(0.17, -0.56, -0.1) # where a hand is that brings something or does nothing, from the eyes: below what one sees
const MOVE := 0.2 # seconds from one hold to another. ESTIMATE
const QUICK := 3.2 # m/s on the way at most, about twice that in the middle. ESTIMATE
const CARRY := Vector3(0.15, -0.19, -0.42) # where a thing to throw is held, from the eyes
# A throw: seconds, where the hand is then, and how far it is tipped back. The thing leaves it at the third. ESTIMATE by eye
const HURL := [[0.0, CARRY, 0.0], [0.34, Vector3(0.31, 0.03, -0.02), 55.0], [0.52, Vector3(0.13, 0.03, -0.56), -30.0], [0.74, Vector3(-0.02, -0.34, -0.46), -80.0], [1.05, Vector3(0.12, -0.6, -0.2), -60.0]]
const WOUND := [0.055, 0.14, 0.6, 0.705] # shares of a reload: a windlass comes out of the pocket, is on, comes off, is away. The sheet winds in between
const LEFT_AT := 0.38 # when in that the arm goes on from, if the game threw the thing itself


# How one hand lies on a thing.
class Hold:
	var side := 0
	var part: Node3D # what it goes with. Without one, the weapon itself
	var rest := Transform3D.IDENTITY # where that is in the model when nothing moves
	var second := false # it holds the other weapon of a pair
	var turns := 1.0 # how much the hand turns with the part. 0: it only goes along
	var anchor := Vector3.ZERO # about this point of the model
	var at := Transform3D.IDENTITY # the hand, in the model
	var bend := PackedFloat32Array(OPEN) # degrees of its joints: for each finger sideways, and three times closing
	var on := PackedFloat32Array() # the same with the finger on the trigger,
	var pulled := PackedFloat32Array() # and with the trigger back
	var squeezes := 8 # these are the index finger's, up to the angle before this one. 20: the whole hand's
	var slide := 0.0 # metres it may go back along a shaft when the arm is too short
	var score := 0.0 # the lower the better
	var spec := {}


# What is known of a weapon.
class Thing:
	var model: Node3D
	var other: Node3D # the second of a pair
	var sheet: Dictionary
	var kind := ""
	var points := {}
	var faces := PackedVector3Array()
	var solid: TriangleMesh
	var places := [] # where it is seen from the head when it is used
	var holds := [{}, {}] # for each hand, by name. "rest" is how it is held
	var plans := {} # what the hands do in a reload and a stroke of the bolt: [from, to, name] for each hand
	var shell: MeshInstance3D # a round in the fingers
	var tool := [] # what it is wound with: comes in the hand,
	var cords: Node3D # and its ropes
	var shown := [13.0, -26.0, 0.045, 0.0] # how `present()` turns and lifts it to be loaded: degrees up and over, metres up and back
	var nearer := 0.0 # metres that `aim.hip.z` should grow by, so that both arms reach at the hip without being stretched


var rig: Skeleton3D
var arms: MeshInstance3D
var look := ShaderMaterial.new()
var shoulder := Vector3(0.21, -0.258, 0.119) # the right one, from between the eyes. The person's own, once worn
var thing: Thing
var carries := true # places what is thrown itself, by `hurl()`. false: the game moves it, as a gun, and hides it when it leaves the hand
var eager := false # the finger goes to the trigger before it is pulled, as when aiming
var short := [0.0, 0.0] # metres that each arm falls short of what it should hold
var hurling := -1.0 # seconds into a throw
var _known := {}
var _overrides := {}
var _rest := [[], []] # each bone from the one before it
var _upper := 0.286
var _lower := 0.271
var _from := [[], []] # for each bone of the hand, points under its skin,
var _to := [[], []] # and the same on it, on the inside
var _ball := [PackedVector3Array(), PackedVector3Array()] # of the thumb, in the hand
var _places: PackedVector3Array # the mesh at rest,
var _joints: PackedInt32Array # four bones for each corner
var _weights: PackedFloat32Array # and how much each counts
var _binds := [[], []]
var _corners := [PackedInt32Array(), PackedInt32Array()] # of the triangles of each hand, without the sleeve
var _bent := [PackedFloat32Array(), PackedFloat32Array()] # what the fingers were set to last
var _was := [Transform3D.IDENTITY, Transform3D.IDENTITY] # each hand as it was drawn, from the weapon,
var _seen := [Transform3D.IDENTITY, Transform3D.IDENTITY] # and from the head
var _shape := [PackedFloat32Array(OPEN), PackedFloat32Array(OPEN)]
var _off := [Transform3D.IDENTITY, Transform3D.IDENTITY] # what is left of the way from an earlier hold,
var _off_bend := [PackedFloat32Array(OPEN), PackedFloat32Array(OPEN)]
var _since := [INF, INF] # seconds since it began
var _long := [MOVE, MOVE]
var _away := [1.0, 1.0] # 1: down and out of sight
var _doing := ""
var _phase := 0.0
var _loading := false # the arm that is bent now brings something
var _leg := [-1, -1] # which way between two holds each hand is on,
var _round := [Quaternion.IDENTITY, Quaternion.IDENTITY] # and the way round it takes there
var _squeeze := 0.0 # 0 beside the trigger, 1 on it, 2 pulled
var _new := true
var _present := 0.0
var _presents := 0.0
var _pushed := [] # parts that a hand has moved on from where moves.gd put them: [node, where to, from where]


func _init() -> void:
	if FileAccess.file_exists(HOLDS): _overrides = JSON.parse_string(FileAccess.get_file_as_string(HOLDS))


# --- whose arms

# The arms of a person, a folder like those in assets/hands. Holds that were learnt before are forgotten: another hand lies otherwise.
func wear(folder: String) -> bool:
	take(null)
	for t in _known.values(): _forget(t)
	_known.clear()
	if rig: rig.free()
	rig = null
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_buffer(FileAccess.get_file_as_bytes(folder.path_join("arms.glb.bin")), "", state) != OK:
		push_error("Cannot read the arms in " + folder)
		return false
	var scene := doc.generate_scene(state)
	rig = scene if scene is Skeleton3D else scene.find_children("*", "Skeleton3D", true, false)[0]
	arms = rig.find_children("*", "MeshInstance3D", true, false)[0]
	rig.owner = null
	arms.owner = null
	if rig != scene:
		rig.get_parent().remove_child(rig)
		scene.free()
	add_child(rig)
	look.shader = preload("res://addons/anka_world/weapons/hands.gdshader")
	for row in [["colour", "colour"], ["relief", "normal"], ["surface", "surface"]]:
		var image := Image.new()
		image.load_webp_from_buffer(FileAccess.get_file_as_bytes(folder.path_join(row[1] + ".webp.bin")))
		image.generate_mipmaps(row[0] == "relief")
		look.set_shader_parameter(row[0], ImageTexture.create_from_image(image))
	arms.material_override = look
	arms.custom_aabb = AABB(Vector3(-1.5, -1.5, -2), Vector3(3, 3, 3))
	var told: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("arms.json")))
	shoulder = Vector3(told.shoulder[0], told.shoulder[1], told.shoulder[2])
	for side in 2:
		_rest[side] = []
		_ball[side] = PackedVector3Array()
		for i in BONES: _rest[side].append(rig.get_bone_rest(side * BONES + i))
		_from[side] = range(BONES).map(func(_i): return PackedVector3Array())
		_to[side] = range(BONES).map(func(_i): return PackedVector3Array())
		var flip := Vector3(_sign(side), 1, 1)
		for row in told.touch:
			var on := Vector3(row[1], row[2], row[3]) * flip
			var out := Vector3(row[4], row[5], row[6]) * flip
			_from[side][int(row[0])].append(on - out * minf(row[7] + 0.003, 0.03 if int(row[0]) == HAND else 0.012))
			_to[side][int(row[0])].append(on)
		# The ball of the thumb lies on with the palm.
		for i in _to[side][HAND + 1].size():
			_ball[side].append(_rest[side][HAND + 1] * _to[side][HAND + 1][i])
		_bent[side] = PackedFloat32Array()
		_away[side] = 1.0
		_corners[side] = PackedInt32Array()
		_binds[side] = range(BONES).map(func(i): return arms.skin.get_bind_pose(side * BONES + i))
	var shape := arms.mesh.surface_get_arrays(0)
	_places = shape[Mesh.ARRAY_VERTEX]
	_joints = shape[Mesh.ARRAY_BONES]
	_weights = shape[Mesh.ARRAY_WEIGHTS]
	var faces: PackedInt32Array = shape[Mesh.ARRAY_INDEX]
	for i in range(0, faces.size(), 3):
		var inside := true
		for c in 3:
			var first := faces[i + c] * 4
			var most := first
			for k in range(first, first + 4):
				if _weights[k] > _weights[most]: most = k
			inside = inside and _joints[most] % BONES >= HAND
		if inside: _corners[_joints[faces[i] * 4] / BONES].append_array(faces.slice(i, i + 3))
	_upper = _rest[0][1].origin.length()
	_lower = _rest[0][HAND].origin.length()
	for side in 2: _hide(side)
	return true


static func _sign(side: int) -> float:
	return 1.0 if side == RIGHT else -1.0


# --- learning a weapon

# `id` finds what holds.json has for it, and `other` is the second of a pair, a model of its own.
func learn(model: Node3D, sheet: Dictionary, id := "", other: Node3D = null) -> Thing:
	for key in _known.keys(): # what was freed is forgotten
		if not is_instance_valid(_known[key].model): _known.erase(key)
	if _known.has(model.get_instance_id()): return _known[model.get_instance_id()]
	var t := Thing.new()
	t.model = model
	t.other = other
	t.sheet = sheet
	for name in ["Grip", "Fore", "Shoulder", "Eye", "Muzzle", "Base", "Tip", "Ejection"]:
		var node := model.find_child(name, true, false) as Node3D
		if node: t.points[name] = _within(node, model).origin
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		if part.mesh and String(part.name) not in ["Scabbard", "Round", "Pin", "Trigger"] + (["Windlass", "Ropes", "Crank"] if model.find_child("Windlass", true, false) else []): t.faces.append_array(_within(part, model) * part.mesh.get_faces())
	t.solid = _solid(t.faces)
	var told: Dictionary = _overrides.get(id, {})
	_kind(t)
	var specs := _specs(t)
	var before := thing
	thing = t # the shoulders ask for it
	for side in 2:
		var name: String = ["right", "left"][side]
		if told.has(name): specs[side] = null if told[name] == null else _merged(specs[side] if specs[side] else {}, told[name])
		if specs[side]: _rest_hold(t, side, _known_pose(side, specs[side], told.get(name, {})))
	if t.sheet.has("feed"): _works(t, told)
	thing = before
	_known[model.get_instance_id()] = t
	return t


# Takes the round for the fingers off the model again.
static func _forget(t: Thing) -> void:
	if t.shell and is_instance_valid(t.shell): t.shell.free()


# A part by its name, if it is there and has a shape.
static func _part(model: Node3D, name: String) -> MeshInstance3D:
	var node := model.find_child(name, true, false) as MeshInstance3D
	return node if node and node.mesh and node.mesh.get_surface_count() > 0 else null


static func _merged(spec: Dictionary, told: Dictionary) -> Dictionary:
	var out := spec.duplicate()
	for key in told: out[key] = Vector3(told[key][0], told[key][1], told[key][2]) if key in ["at", "up", "palm"] and told[key] is Array else told[key]
	return out


static func _within(node: Node3D, model: Node) -> Transform3D:
	var at := node.transform
	var above := node.get_parent()
	while above != model and above is Node3D:
		at = above.transform * at
		above = above.get_parent()
	return at


# What sort of thing it is, and where it is seen from the head when it is used: there the wrists are looked at.
func _kind(t: Thing) -> void:
	var p := t.points
	if t.sheet.has("feed"):
		var grip: Vector3 = p.get("Grip", Vector3(0, -0.08, 0.05))
		var fore: Vector3 = p.get("Fore", Vector3.INF)
		t.kind = "long" if p.has("Shoulder") else ("pistol" if fore != Vector3.INF and Vector2(fore.x - grip.x, fore.z - grip.z).length() < 0.035 else "short")
		if fore != Vector3.INF and absf(fore.x - grip.x) > 0.08 and absf(fore.z - grip.z) < 0.04: t.kind = "handles"
		var aim := Aim.new(t.sheet, t.model)
		for name in ["Grip", "Fore"]:
			if not p.has(name): continue
			var side := RIGHT if name == "Grip" else LEFT
			while t.nearer < 0.12 and (aim.gun() * p[name] + Vector3(0, -0.03, 0.06 + t.nearer)).distance_to(shoulder * Vector3(_sign(side), 1, 1)) > (_upper + _lower) * EASY + 0.07: t.nearer += 0.01
		aim.hip.z += t.nearer
		t.places = [aim.gun()]
		aim.ready = 1.0
		t.places.append(aim.gun())
	elif t.sheet.has("set"):
		t.kind = "pole" if t.sheet.set == "pole" else ("pair" if t.other else "blade")
		var row: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(SWINGS))[t.sheet.set]
		var poses := [row.idle.pose, row.idle.pose, row.idle.pose, row.guard.pose]
		for swing in row.light:
			for key in swing["keys"]: poses.append(key.slice(1))
		for q in poses: t.places.append(Transform3D(Basis.from_euler(Vector3(deg_to_rad(q[3]), deg_to_rad(q[4]), deg_to_rad(q[5]))), Vector3(q[0], q[1], q[2])))
	else:
		t.kind = "thrown"
		t.places = [Transform3D(Basis.IDENTITY, CARRY)]


# What a hand is asked for: a bar at `at` that runs to `up`, where the thumb is, and which way the palm looks. `round` turns the palm about the bar and
# `tilt` the hand about its palm, in degrees. `along` shifts it, and `deep` is how far from the wrist the bar lies in the hand, in metres.
# `search` is how many steps of each the best place may be away.
func _specs(t: Thing) -> Array:
	var p := t.points
	var grip: Vector3 = p.get("Grip", Vector3.ZERO)
	var fore: Vector3 = p.get("Fore", Vector3.INF)
	var right := {}
	if t.sheet.has("feed"):
		var bar := _axis(t.solid, grip, Vector3(0, 1, -0.3))
		# The fingers go forward and a little up, whichever way the grip leans. Round the wrist of a stock the hand comes from the side.
		var lean := rad_to_deg(atan2(-bar[0].z, bar[0].y))
		var stock := lean > 36.0
		right = {"at": bar[1], "up": bar[0], "palm": Vector3(-1, 0, 0), "round": -15.0 if stock else -40.0, "tilt": -clampf(lean + 6.0, 10.0, 60.0),
				"pose": "pistol_fire" if t.kind != "long" else ("stock_fire" if stock else ("mg_fire" if t.points.has("Shoulder") and t.sheet.feed.rounds >= 100 else "rifle_fire")),
				"index": "trigger", "thumb": "along" if t.kind == "pistol" or stock else "round", "search": [2.0, 1.5, 3.0, 2.5], "deep": 0.062, "fork": not stock}
		# The whole hand squeezes it against the stock. STAND-IN: the hold round the wrist of a rifle's stock, for no photograph at hand shows this one near by.
		# That all four fingers close on the lever, and the tilt, is an ESTIMATE.
		if _long_trigger(t):
			bar = _axis(t.solid, grip, Vector3.FORWARD)
			right = {"at": bar[1], "up": bar[0], "palm": Vector3(-1, 0, 0), "round": 0.0, "tilt": -40.0, "pose": "stock_fire", "lies_tilt": 20.0, "index": "lever", "search": [2.0, 1.5, 1.0, 2.0]}
		if fore == Vector3.INF: return [right, null]
		if t.kind == "handles": # two of them side by side at the back
			right.merge({"pose": "handles", "thumb": "round", "fork": false}, true)
			bar = _axis(t.solid, fore, Vector3(0, 1, -0.3))
			return [right, {"at": bar[1], "up": bar[0], "palm": Vector3(1, 0, 0), "round": 40.0, "tilt": -20.0, "pose": "handles"}]
		if t.kind == "pistol": # round the other hand
			return [right, {"at": bar[1] + Vector3(0, 0, -0.01), "up": bar[0], "palm": Vector3(1, 0, 0), "round": -15.0, "tilt": 25.0, "thumb": "along", "over": true, "pose": "pistol_support",
					"along": -0.012, "search": [2.0, 1.5, 2.0, 2.0]}]
		# A handle that hangs down, or the gun itself?
		var under := fore - Vector3(0, 0.012, 0)
		if _meets(t.solid, under - Vector3(0, 0, 0.045), under) < INF and _meets(t.solid, under + Vector3(0, 0, 0.045), under) < INF:
			bar = _axis(t.solid, fore, Vector3(0, 1, 0))
			return [right, {"at": bar[1], "up": bar[0], "palm": Vector3(1, 0, 0), "round": 20.0, "tilt": -10.0, "pose": "foregrip"}]
		return [right, {"at": fore + Vector3(0, 0.02, 0), "up": Vector3(0, 0, -1), "palm": Vector3(0, 1, 0), "round": 14.0, "tilt": -30.0,
				"pose": "pump" if t.sheet.get("moves", {}).get("parts", {}).has("Pump") else ("launcher_support" if _overrides.get("measured", {}).has("launcher_support") and t.sheet.has("throw") and t.points.has("Shoulder") and fore.z > 0.0 else "fore_under")}]
	if t.sheet.has("set"):
		# The knuckles go with the edge.
		right = {"at": grip, "up": Vector3(0, 0, -1), "palm": Vector3(-1, 0, 0), "tilt": -30.0, "search": [3.0, 2.0, 1.0, 1.5],
				"pose": "knife" if t.sheet.set == "knife" else ("club_one" if t.sheet.set == "club" else "sword_one")}
		if t.kind == "pair": return [right, _merged(right, {"palm": [1, 0, 0], "second": true})]
		if fore == Vector3.INF: return [right, null]
		var left := _merged(right, {"palm": [1, 0, 0], "at": fore})
		if t.kind == "pole":
			right.merge({"starts": 8, "tilt": 0.0, "pose": "pole_rear"}, true)
			left.merge({"starts": 8, "tilt": 0.0, "pose": "pole_front", "slide": fore.distance_to(grip) - 0.12}, true)
		else: # a club for two hands: the left one is at its end
			right.pose = "club_top"
			right.at = fore + (fore - grip).normalized() * 0.014
			left.at = grip
			left.pose = "club_bottom"
		return [right, left]
	# Something to throw, upright in the hand. What is too wide for one lies on both.
	var box := AABB(t.faces[0], Vector3.ZERO) if t.faces else AABB(Vector3.ONE * -0.03, Vector3.ONE * 0.06)
	for v in t.faces: box = box.expand(v)
	if minf(box.size.x, box.size.z) < 0.09:
		var c := box.get_center()
		return [{"at": Vector3(c.x, minf(c.y, 0.0), c.z), "up": Vector3.UP, "palm": Vector3(-1, 0, 0), "round": -35.0, "tilt": -8.0, "search": [2.0, 1.5, 1.0, 1.5], "pose": "grenade"}, null]
	var both := []
	for side in 2:
		both.append({"at": Vector3(box.end.x * 0.75 * _sign(side), box.get_center().y, box.get_center().z), "up": Vector3(0, 0, -1), "palm": Vector3(0, 1, 0),
				"round": -8.0 * _sign(side), "tilt": -35.0, "pose": "carry_box"})
	return both


# Adds what was measured from photographs of such a hold, turned into what this hand's own bones do. What holds.json tells about the weapon goes before it.
func _known_pose(side: int, spec: Dictionary, told: Dictionary) -> Dictionary:
	var from: Dictionary = _overrides.get("measured", {}).get(spec.get("pose", ""), {})
	if from.is_empty(): return spec
	var flip := Vector3(1 if (from.hand == "right") == (side == RIGHT) else -1, 1, 1)
	var bones := []
	for row in from.bones: bones.append(Vector3(row[0], row[1], row[2]) * flip)
	spec.bend = _measured(side, bones)
	spec.loose = []
	for i in 20: spec.loose.append(RANGE if from.count[i] > 0 else UNSEEN)
	if from.has("index"):
		spec.index_known = []
		for what in ["along", "on"]:
			var own := bones.duplicate()
			var ways := _ways(side, from.index.get(what, from.index.along))
			for j in 3: own[3 + j] = ways[j]
			spec.index_known.append(Array(_measured(side, own).slice(4, 8)))
	elif spec.get("index", "") == "trigger": spec.index_known = [Array(spec.bend.slice(4, 8)), Array(spec.bend.slice(4, 8))]
	if from.has("lies"):
		var y := Vector3(from.lies.y[0], from.lies.y[1], from.lies.y[2]) * flip
		var z := Vector3(from.lies.z[0], from.lies.z[1], from.lies.z[2]) * flip
		y = (y - z * y.dot(z)).normalized()
		spec.lies = Basis(y.cross(z.normalized()), y, z.normalized())
		if from.get("turns", false): spec.starts = spec.get("starts", 0) # which way round the shaft is not known
		else: spec.erase("starts")
		for key in [["round", 0.0], ["tilt", spec.get("lies_tilt", 0.0)], ["search", [2.5 if from.get("turns", false) else 1.0, 1.0, 3.0, 2.5]]]: spec[key[0]] = told.get(key[0], key[1])
	if from.has("wrist"): spec.wrist = Vector2(from.wrist[0] if from.wrist[0] != null else -12.0, from.wrist[1] if from.wrist[1] != null else -8.0)
	return spec


func _rest_hold(t: Thing, side: int, spec: Dictionary) -> void:
	var solid := t.solid
	if spec.has("only"): # the bar alone, for a hand that goes inside a guard
		var bar := PackedVector3Array()
		for i in range(0, t.faces.size(), 3):
			var near := true
			for k in 3:
				var off: Vector3 = t.faces[i + k] - spec.at
				near = near and (off - spec.up.normalized() * off.dot(spec.up.normalized())).length() < spec.only
			if near: bar.append_array(t.faces.slice(i, i + 3))
		solid = _solid(bar)
	if t.kind in ["long", "short"] and side == LEFT and spec.up.z < -0.9: # no farther out on a fore-end than the arm reaches from the hip
		var back := 0.0
		var near := _under(solid, spec.at, 0.0)
		while back < 0.18 and absf(_under(solid, spec.at, back + 0.02) - near) < 0.012 \
				and (t.places[0] * (spec.at + Vector3(-0.05, -0.05, 0.05 + back))).distance_to(_shoulder(side, t.places[0])) > (_upper + _lower) * 0.97 + LEAN: back += 0.02
		spec.at += Vector3(0, 0, back)
	if spec.get("over", false) and t.holds[RIGHT].has("rest"): solid = _solid(t.faces + skin(RIGHT, t.holds[RIGHT].rest.at, t.holds[RIGHT].rest.bend))
	var trigger: MeshInstance3D = null
	if spec.get("index", "") == "trigger": trigger = _part(t.model, "Trigger")
	var front := _front(t, trigger) if trigger else Vector3.ZERO
	if spec.get("index", "") == "lever":
		solid = _solid(t.faces + _trigger_faces(t, false))
		spec.lever = _solid(_trigger_faces(t, false))
	var guard := _part(t.model, "Trigger")
	if guard and not spec.has("ceiling"): spec.ceiling = (_within(guard, t.model) * guard.get_aabb()).end.y + 0.012
	var judge := func(hold: Hold) -> float:
		var sum := 0.0
		for place in t.places:
			if spec.get("second", false): place = _mirrored(place)
			sum += _strain(side, _shoulder(side, place), place * hold.at, spec.get("wrist", Vector2(-12, -8))) * (9.0 if spec.has("lies") else 14.0) / t.places.size()
		if trigger:
			var root: Vector3 = hold.at * _rest[side][HAND + 4].origin
			# The root of the finger is a finger's length behind the trigger, and hardly higher.
			var far := root.distance_to(front)
			sum += absf(far - 0.064) * 400.0 + maxf(0.0, far - 0.074) * 3000.0
			sum += (maxf(0.0, root.y - front.y - 0.024) + maxf(0.0, front.y - root.y - 0.004)) * 1500.0
			# The gun's back lies in the fork of the hand: the thumb is on the other side of it.
			var fork: Vector3 = hold.at * _rest[side][HAND + 1] * _rest[side][HAND + 2].origin
			if spec.get("fork", false): sum += maxf(0.0, 0.01 + (fork.x - spec.at.x) * _sign(side)) * 2500.0
		if t.sheet.has("feed"): sum += _blocks(side, t.places[1] * hold.at) * 1500.0
		return sum
	var hold := grasp(solid, side, spec, judge)
	hold.second = spec.get("second", false)
	hold.slide = spec.get("slide", 0.0)
	hold.anchor = hold.at.origin
	if side == LEFT: _lend(t, hold)
	if trigger: _pull(t, hold, trigger, front)
	if spec.get("index", "") == "lever": # the fingers go with it
		hold.squeezes = 20
		hold.on = hold.bend
		hold.pulled = _press_all(_solid(t.faces + _trigger_faces(t, true)), side, hold.at, spec)
		for k in 4: hold.pulled[k] = hold.bend[k]
	for name in spec.get("joints", {}): # by hand, where feeling does not find it: {"thumb": [sideways, 1, 2, 3], ...}
		var f := ["thumb", "index", "middle", "ring", "little"].find(name)
		for k in 4: hold.bend[f * 4 + k] = spec.joints[name][k]
	t.holds[side].rest = hold


# How far over a place 8 cm under `at` the thing begins, so much further back.
static func _under(solid: TriangleMesh, at: Vector3, back: float) -> float:
	at += Vector3(0, -0.08, back)
	return minf(_meets(solid, at, at + Vector3(0, 0.15, 0)), 1.0)


# A pair is held alike on both sides.
static func _mirrored(place: Transform3D) -> Transform3D:
	var flip := Basis.from_scale(Vector3(-1, 1, 1))
	return Transform3D(flip * place.basis * flip, place.origin * Vector3(-1, 1, 1))


# How much of a hand stands in the way of the sight: metres above a line that falls 11 degrees from just under the eye.
func _blocks(side: int, hand: Transform3D) -> float:
	var most := 0.0
	for f in 5:
		var p: Vector3 = hand * (_rest[side][HAND + 1 + f * 3].origin if f else (_rest[side][HAND + 1] * _rest[side][HAND + 2]).origin)
		if p.z < 0.02: most = maxf(most, p.y + 0.032 - p.z * -0.2)
	return most


# Finds the part of the weapon that most of the fingers of the left hand lie on, if it is one that moves: a pump, barrels that break open.
func _lend(t: Thing, hold: Hold) -> void:
	var most := 2
	for name in t.sheet.get("moves", {}).get("parts", {}).keys() + ["Bolt", "Magazine"]:
		var node := _part(t.model, name)
		if not node or name in ["Trigger", "Round", "Lever"]: continue
		var rest := _within(node, t.model)
		var solid := _solid(rest * node.mesh.get_faces())
		var count := 0
		for f in range(1, 5):
			if _gap(solid, hold.side, f, hold.at, hold.bend) < 0.002: count += 1
		if count > most:
			most = count
			hold.part = node
			hold.rest = rest


# --- what the hands do in a reload and at the bolt

func _works(t: Thing, told: Dictionary) -> void:
	var moves: Dictionary = t.sheet.get("moves", {})
	var parts: Dictionary = moves.get("parts", {})
	var feed: Dictionary = t.sheet.feed
	var node := func(name: String) -> MeshInstance3D: return _part(t.model, name)
	# Does this part move then?
	var turns := func(name: String, on: String) -> bool:
		if not node.call(name): return false
		for track in parts.get(name, []):
			if track.on == on or track.on == "empty" and on == "reload": return true
		return false
	var bolt := [[], []]
	var reload := [[], []]
	if not feed.get("self_loading", false) and not feed.get("chambers", false):
		if turns.call("Lever", "bolt"):
			var lever := _on(t, t.holds[RIGHT].rest, node.call("Lever"))
			for i in range(4, 20):
				if i % 4: lever.bend[i] *= 0.85
			t.holds[RIGHT].lever = lever
			bolt[RIGHT] = [[0.0, 1.0, "lever"]]
		elif not turns.call("Pump", "bolt") and node.call("Bolt"):
			t.holds[RIGHT].bolt = _knob(t, RIGHT, node.call("Bolt"), 0.35, told.get("bolt", {}))
			bolt[RIGHT] = [[0.0, 1.0, "bolt"]]
	var ejection: Vector3 = t.points.get("Ejection", Vector3.ZERO)
	if feed.get("tube", false):
		# One by one from below, or at the side of a lever gun, which the right hand does.
		var side := RIGHT if node.call("Lever") else LEFT
		var grip: Vector3 = t.points.get("Grip", Vector3.ZERO)
		var trigger: Vector3 = _within(node.call("Trigger"), t.model).origin if node.call("Trigger") else grip + Vector3(0, 0.03, -0.07)
		var port := Vector3(0.02, trigger.y + 0.02, trigger.z - 0.07) if side == RIGHT else Vector3(0, trigger.y + 0.005, trigger.z - 0.1)
		t.holds[side].round = _bring(side, port, Vector3(-0.45, 0.1, -1) if side == RIGHT else Vector3(0.0, 0.35, -1), Vector3(0, -1, 0))
		reload[side] = [[0.0, 0.03, "pocket"], [0.5, 0.64, "round"], [1.0, 1.0, "pocket"]]
	elif turns.call("Cylinder", "reload"):
		var cylinder: MeshInstance3D = node.call("Cylinder")
		var c := _middle(t, cylinder)
		t.holds[LEFT].cylinder = _part_hold(t, LEFT, cylinder, {"at": c, "up": Vector3(0, 0, -1), "palm": Vector3(0.5, 1, 0), "tilt": -20.0, "search": [2.0, 2.0, 1.0, 1.0]}, t.solid, 0.0)
		t.holds[LEFT].round = _on(t, _bring(LEFT, c + Vector3(0, 0, 0.045), Vector3(0, 0, -1), Vector3(-0.4, -1, 0)), cylinder, 0.0)
		reload[LEFT] = [[0.0, 0.0, "rest"], [0.05, 0.38, "cylinder"], [0.5, 0.52, "pocket"], [0.6, 0.72, "round"], [0.78, 0.94, "cylinder"], [1.0, 1.0, "rest"]]
	elif turns.call("Barrels", "reload"):
		var on := "rest"
		var barrels: MeshInstance3D = node.call("Barrels")
		if t.holds[LEFT].has("rest") and t.holds[LEFT].rest.part != barrels:
			on = "barrels"
			t.holds[LEFT].barrels = _part_hold(t, LEFT, barrels, {"at": _middle(t, barrels), "up": Vector3(0, 0, -1), "palm": Vector3(1, 0.1, 0), "tilt": -20.0}, null, 0.6)
		var round: MeshInstance3D = node.call("Round")
		if round: # a thick one of the model's own is taken round its rear end, from the side
			t.holds[LEFT].round = _part_hold(t, LEFT, round, {"at": _middle(t, round) + Vector3(0, 0, 0.02), "up": Vector3(-0.2, 0.7, -0.7), "palm": Vector3(1, 0.4, 0.2), "tilt": 0.0, "search": [1.5, 1.5, 0.5, 1.0]}, null, 1.0)
		else: t.holds[LEFT].round = _on(t, _bring(LEFT, ejection + Vector3(0, 0, 0.03), Vector3(0, 0, -1), Vector3(-1, -0.5, 0)), barrels, 1.0)
		reload[LEFT] = [[0.0, 0.0, "rest"], [0.06, 0.27, on], [0.4, 0.41, "pocket"], [0.54, 0.6, "round"], [0.71, 0.86, on], [1.0, 1.0, "rest"]]
	elif turns.call("Crank", "reload"):
		t.holds[RIGHT].crank = _knob(t, RIGHT, node.call("Crank"), 0.0, told.get("crank", {}))
		reload[RIGHT] = [[0.0, 0.0, "rest"], [0.08, 0.6, "crank"], [0.72, 1.0, "rest"]]
		if node.call("Windlass"): # fitted first, and taken off after
			t.tool = [node.call("Windlass"), node.call("Crank")]
			t.cords = node.call("Ropes")
			reload[RIGHT] = [[0.0, 0.0, "rest"], [WOUND[0], WOUND[0] + 0.01, "pocket"], [WOUND[1], WOUND[2], "crank"], [WOUND[3] - 0.01, WOUND[3], "pocket"], [0.84, 1.0, "rest"]]
		if node.call("Round"):
			t.holds[LEFT].round = _part_hold(t, LEFT, node.call("Round"), {"at": _within(node.call("Round"), t.model).origin + Vector3(0, 0, 0.07), "up": Vector3(0, 0, -1), "palm": Vector3(0.6, -1, 0), "tilt": -30.0}, null, 1.0)
			reload[LEFT] = [[0.0, 0.58, "rest"], [0.67, 0.68, "pocket"], [0.75, 0.9, "round"], [1.0, 1.0, "rest"]]
	elif node.call("Magazine"):
		var out := 0.08
		var back := 0.86
		var moving := not parts.has("Magazine")
		for track in parts.get("Magazine", []):
			if track.on != "reload": continue
			out = track.out[0] if not moving else minf(out, track.out[0])
			back = track.back[1] if not moving else maxf(back, track.back[1])
			moving = true
		if moving:
			t.holds[LEFT].magazine = _magazine(t, node.call("Magazine"), told.get("magazine", {}))
			reload[LEFT] = [[0.0, 0.0, "rest"], [out, back, "magazine"], [1.0, 1.0, "rest"]]
	elif turns.call("Round", "reload"):
		var at := _within(node.call("Round"), t.model).origin
		t.holds[LEFT].round = _part_hold(t, LEFT, node.call("Round"), {"at": at + Vector3(0, 0, -0.06), "up": Vector3(0, 0, -1), "palm": Vector3(0.6, 1, 0), "tilt": -30.0}, null, 1.0)
		reload[LEFT] = [[0.0, 0.0, "rest"], [0.25, 0.4, "pocket"], [0.55, 0.86, "round"], [1.0, 1.0, "rest"]]
		# Loaded at the muzzle, so it comes back until an arm reaches the round where it is farthest out.
		var out := t.holds[LEFT].round.at.origin as Vector3
		for track in parts.Round: out.z += minf(track.get("move", [0, 0, 0])[2], 0.0)
		t.shown = [10.0, 0.0, -0.04, 0.0]
		while t.shown[3] < 0.5 and (t.places[0] * _shown(t, 1.0) * out).distance_to(_shoulder(LEFT, t.places[0] * _shown(t, 1.0))) > (_upper + _lower) * 0.99 + LEAN - 0.03: t.shown[3] += 0.02
	# A handle that is pulled at the end, by the hand on its side. The left one lets the magazine go a little early for it.
	if turns.call("Handle", "reload"):
		var handle: MeshInstance3D = node.call("Handle")
		var track: Dictionary = parts.Handle[0]
		var side := RIGHT if _far(t, handle).x > 0.02 else LEFT
		t.holds[side].handle = _knob(t, side, handle, 1.0, told.get("handle", {}))
		var row := [track.out[0], track.back[0] + 0.01, "handle"]
		if side == LEFT and reload[LEFT].size() == 3:
			reload[LEFT][1][1] = minf(reload[LEFT][1][1], track.out[0] - 0.075)
			reload[LEFT].insert(2, row)
		else: reload[side] = [[0.0, track.out[0] - 0.1, "rest"], row, [1.0, 1.0, "rest"]]
	if t.kind == "pistol": t.shown = [26.0, -14.0, 0.075, 0.0]
	# One that breaks open goes down: its chambers lie on top and near the eye.
	elif t.holds[LEFT].has("round") and feed.get("chambers", false) and t.shown[3] == 0.0: t.shown = [4.0, 0.0, -0.07, -0.08]
	t.plans = {"bolt": bolt, "reload": reload, "wait": bolt}
	for side in 2:
		if told.get("reload", {}).has(["right", "left"][side]): reload[side] = told.reload[["right", "left"][side]]
	var profile: Array = t.sheet.get("case", [])
	if (t.holds[LEFT].has("round") or t.holds[RIGHT].has("round")) and not node.call("Round") and not profile.is_empty():
		t.shell = MeshInstance3D.new()
		t.shell.mesh = Cases.lathe(profile, 14, t.sheet.get("hull", {}))
		t.shell.visible = false
		t.model.add_child(t.shell, false, Node.INTERNAL_MODE_BACK)


# The same hold, but going with a part.
func _on(t: Thing, hold: Hold, part: Node3D, turns := 1.0) -> Hold:
	var out := Hold.new()
	out.side = hold.side
	out.at = hold.at
	out.bend = hold.bend.duplicate()
	out.part = part
	out.rest = _within(part, t.model)
	out.turns = turns
	out.anchor = hold.anchor
	out.score = hold.score
	out.spec = hold.spec
	return out


func _part_hold(t: Thing, side: int, part: MeshInstance3D, spec: Dictionary, solid: TriangleMesh, turns: float) -> Hold:
	var judge := func(hold: Hold) -> float: return _strain(side, _shoulder(side, t.places[0]), t.places[0] * hold.at) * 6.0
	var hold := grasp(solid if solid else _solid(_within(part, t.model) * part.mesh.get_faces()), side, spec, judge)
	hold.anchor = spec.at
	return _on(t, hold, part, turns)


# A hand that brings a round, held between thumb and index, to `place`. It goes in along `ahead`, and the fingers point away from `back`.
func _bring(side: int, place: Vector3, ahead: Vector3, back: Vector3) -> Hold:
	var hold := Hold.new()
	hold.side = side
	var way := ahead.normalized()
	var other := (back - way * back.dot(way)).normalized()
	var y := way * cos(POINTS) - other * sin(POINTS)
	var z := way * sin(POINTS) + other * cos(POINTS)
	var b := Basis(y.cross(z), y, z)
	hold.at = Transform3D(b, place - b * (PINCHED * Vector3(_sign(side), 1, 1)))
	hold.bend = PackedFloat32Array(PINCH)
	hold.anchor = place
	return hold


func _middle(t: Thing, part: MeshInstance3D) -> Vector3:
	return _within(part, t.model) * part.get_aabb().get_center()


# The end of a handle: what of a part is farthest from the bore's line.
func _far(t: Thing, part: MeshInstance3D) -> Vector3:
	var faces := _within(part, t.model) * part.mesh.get_faces()
	var most := 0.0
	for p in faces: most = maxf(most, Vector2(p.x, p.y).length())
	var sum := Vector3.ZERO
	var count := 0
	for p in faces:
		if Vector2(p.x, p.y).length() < most - 0.012 or p.x < 0.0 and most > 0.1: continue # of a crank with two ends the right one
		sum += p
		count += 1
	return sum / maxi(count, 1)


# A hand on the knob of a bolt or a handle: between thumb and index, from the side, so that the rest of the hand is clear of the gun.
func _knob(t: Thing, side: int, part: MeshInstance3D, turns: float, told: Dictionary) -> Hold:
	var at: Vector3 = _merged({"at": _far(t, part)}, told).at
	var s := _sign(side)
	var best: Hold = null
	for yaw in told.get("yaw", [0.0, 20.0, 40.0, 60.0]): # the fingers go forward and in,
		for pitch in told.get("pitch", [-20.0, 5.0, 30.0]): # and up
			for roll in told.get("roll", [-50.0, -25.0, 0.0, 25.0]): # 0: the palm looks to the gun. Below that it looks down
				var hold := Hold.new()
				hold.side = side
				var b := Basis(Vector3.UP, deg_to_rad(yaw * s)) * Basis(Vector3.RIGHT, deg_to_rad(pitch)) * Basis(Vector3.BACK, deg_to_rad(-roll * s)) \
						* Basis(Vector3(0, s, 0), Vector3.FORWARD, Vector3(-s, 0, 0))
				hold.at = Transform3D(b, at - b * (PINCHED * Vector3(s, 1, 1)))
				hold.bend = PackedFloat32Array(PINCH)
				hold.score = _strain(side, _shoulder(side, t.places[0]), t.places[0] * hold.at) * 6.0 + absf(roll + 10.0) * 0.1
				hold.score += _sunk(t.solid, side, hold.at, hold.bend) * 1000.0
				if not best or hold.score < best.score: best = hold
	var own := _solid(_within(part, t.model) * part.mesh.get_faces())
	for f in [1, 2]: _close(own, side, f, best.at, best.bend, [PINCH[f * 4 + 1] - 22.0, PINCH[f * 4 + 2] - 12.0, 4.0], [PINCH[f * 4 + 1] + 12.0, PINCH[f * 4 + 2] + 12.0, 24.0])
	_close(own, side, 0, best.at, best.bend, [-24.0, -12.0, -5.0], [10.0, 16.0, 24.0])
	best.anchor = at
	return _on(t, best, part, turns)


# How deep the hand lies in something, all bones taken together.
func _sunk(solid: TriangleMesh, side: int, hand: Transform3D, bend: PackedFloat32Array) -> float:
	var sum := _deep(solid, side, HAND, hand)
	for f in 5:
		var place := hand
		for j in 3:
			place *= _turned(side, f, j, bend)
			sum += _deep(solid, side, HAND + 1 + f * 3 + j, place)
	return sum


func _magazine(t: Thing, part: MeshInstance3D, told: Dictionary) -> Hold:
	var faces := _within(part, t.model) * part.mesh.get_faces()
	var box := _within(part, t.model) * part.get_aabb()
	var c := box.get_center()
	var spec: Dictionary
	if c.y > 0.01: # one that lies on top is taken from above
		t.shown = [4.0, 16.0, -0.09, -0.12] # and one looks at the top
		spec = {"at": Vector3(c.x, c.y, box.end.z - 0.07), "up": Vector3(0, 0, -1), "palm": Vector3(0.8, -1, 0), "tilt": -20.0}
	elif box.size.y > 0.11 and t.kind != "pistol" and box.size.x < 0.09: # a long one is gripped
		var bar := _axis(_solid(faces), _inside(faces, box.position.y + minf(box.size.y * 0.42, 0.075)), Vector3.UP)
		spec = {"at": bar[1], "up": bar[0], "palm": Vector3(1, 0, 0), "round": 10.0, "tilt": -10.0, "search": [2.0, 1.5, 1.0, 1.5], "pose": "magazine"}
	else: # a short one, or one inside a grip, is pushed home with the palm under its floor
		var floor := _inside(faces, box.position.y + 0.004)
		spec = {"at": Vector3(floor.x, box.position.y + 0.012, floor.z), "up": Vector3(0.35, 0, -1), "palm": Vector3(0.15, 1, -0.15), "tilt": -35.0, "deep": 0.07, "search": [1.0, 2.0, 1.0, 1.0]}
	return _part_hold(t, LEFT, part, _known_pose(LEFT, _merged(spec, told), told), t.solid, 0.7)


# The middle of a mesh at a height, from the corners near it.
static func _inside(faces: PackedVector3Array, height: float) -> Vector3:
	var low := Vector3.INF
	var high := -Vector3.INF
	var by := 0.012
	while low == Vector3.INF and by < 1.0:
		for v in faces:
			if absf(v.y - height) > by: continue
			low = low.min(v)
			high = high.max(v)
		by *= 2.0
	return Vector3((low.x + high.x) / 2.0, height, (low.z + high.z) / 2.0)


# --- every frame

# `model` was learnt before, or is learnt now.
func take(model: Node3D, sheet := {}, id := "", other: Node3D = null) -> void:
	_undo()
	if thing:
		for node in thing.tool + [thing.cords]: # as it was found
			if is_instance_valid(node): node.show()
	if thing and thing.shell and is_instance_valid(thing.shell): thing.shell.hide()
	thing = learn(model, sheet, id, other) if model else null
	hurling = -1.0
	_new = true


# Throws what is held. `let_go` says when and from where it flies; until then the hands carry the model.
func hurl() -> bool:
	if not thing or thing.kind != "thrown" or hurling >= 0.0: return false
	hurling = 0.0
	return true


# How the gun is best held to be seen while it is loaded: `model.global_transform = head * aim.gun() * hands.present(dt, action)`, before `tick`.
# Up, with the muzzle up and the underside turned to the middle. A game may leave it out. By eye
func present(dt: float, action: RefCounted) -> Transform3D:
	var busy := 0.0
	if thing and action and action.doing == "reload":
		var phase: float = action.phase()
		busy = 1.0 if action.sheet.feed.get("tube", false) else smoothstep(0.0, 0.12, phase) - smoothstep(0.84, 1.0, phase)
	# The same at any frame rate: a spring that does not swing, solved exactly.
	var gap := _present - busy
	var k := _presents + PRESENT * gap
	var fade := exp(-PRESENT * dt)
	_present = busy + (gap + k * dt) * fade
	_presents = (_presents - PRESENT * k * dt) * fade
	if not thing or not thing.points.has("Grip"): return Transform3D.IDENTITY
	return _shown(thing, _present) if thing.kind != "handles" else Transform3D.IDENTITY # nobody lifts that


static func _shown(t: Thing, share: float) -> Transform3D:
	var turn := Basis(Vector3.RIGHT, deg_to_rad(t.shown[0]) * share) * Basis(Vector3.BACK, deg_to_rad(t.shown[1]) * share)
	var grip: Vector3 = t.points.Grip
	return Transform3D(turn, grip - turn * grip + Vector3(-0.02, t.shown[2], t.shown[3]) * share)


# `head` is where the eyes are, without the shake of a kick. `held`: the trigger is back. Without an `action` the thing is only held.
func tick(dt: float, head: Transform3D, action: RefCounted = null, held := false) -> void:
	if not rig: return
	head = head.orthonormalized()
	if is_inside_tree(): global_transform = head
	else: transform = head
	if thing and (not is_instance_valid(thing.model) or thing.other != null and not is_instance_valid(thing.other)): thing = null
	if not thing:
		visible = _away[0] < 1.0 or _away[1] < 1.0
		for side in 2: _down(side, dt)
		return
	visible = thing.kind == "thrown" or thing.model.is_visible_in_tree()
	var to := head.affine_inverse()
	var place := (to * _placed(thing.model)).orthonormalized()
	if thing.kind == "thrown":
		if carries: place = _carry(dt, head)
		elif thing.model.is_visible_in_tree():
			_new = _new or hurling >= 0.0
			hurling = -1.0
		else: # it has left: the arm goes through with the throw
			_new = _new or hurling < 0.0
			hurling = LEFT_AT if hurling < 0.0 else hurling + dt
			place = _hurled(hurling)
		if not thing: return # whoever heard that it left took something else
		if hurling > HURL[-1][0]:
			for side in 2: _down(side, dt)
			return
	var second := (to * _placed(thing.other)).orthonormalized() if thing.other else place
	var doing := ""
	var phase := 0.0
	var gone := 0.0 # seconds of this frame since the last thing began
	var ended := true # what went on before came to its end
	if action:
		doing = action.doing
		phase = action.phase()
		if doing != "": gone = minf(action.clock, dt)
		# Fired and not yet worked: the hand is on its way to the bolt.
		elif action.chamber == 2 and not held and not action.sheet.feed.get("self_loading", false): doing = "wait"
		if _doing in ["bolt", "reload"]:
			var whole: float = action.sheet.feed.bolt_time if _doing == "bolt" else action.sheet.feed.reload_time
			ended = _phase * whole + dt >= whole - 1e-4
			if not ended and doing == "": gone = dt # broken off between two frames
	var changed := doing != _doing or phase < _phase
	if changed or _new: _leg = [-1, -1]
	_undo()
	_dip(doing, phase)
	_trigger(dt, held, doing)
	for side in 2:
		var hold: Hold = thing.holds[side].get("rest")
		if not hold:
			_down(side, dt)
			continue
		var from := second if hold.second else place
		var plan: Array = thing.plans.get(doing, [[], []])[side]
		var before: Array = thing.plans.get(_doing, [[], []])[side]
		if _new: _was[side] = from.affine_inverse() * _seen[side]
		var goal := _along(side, plan, phase, from)
		var now: Transform3D = goal[0]
		var bend: PackedFloat32Array = goal[1]
		if _new or changed and (not ended or (before[-1][2] if before else "rest") != (plan[0][2] if plan else "rest")):
			_since[side] = gone
			# A bolt that is worked at once waits for nobody.
			_long[side] = clampf(0.09 * action.sheet.feed.bolt_time, 0.07, MOVE) if doing == "bolt" else MOVE
			_off[side] = Transform3D(_was[side].basis * now.basis.inverse(), _was[side].origin - now.origin)
			_long[side] = maxf(_long[side], _off[side].origin.length() / QUICK) # from the pocket it is far
			_off_bend[side] = _shape[side]
		else: _since[side] += dt
		if _since[side] < _long[side]:
			var left := 1.0 - _eased(_since[side] / _long[side])
			now = Transform3D(Basis.IDENTITY.slerp(_off[side].basis.orthonormalized(), left) * now.basis, now.origin + _off[side].origin * left)
			bend = bend.duplicate()
			for i in 20: bend[i] = lerpf(bend[i], _off_bend[side][i], left)
		_was[side] = now
		_shape[side] = bend
		_loading = doing == "reload" and side == LEFT
		_draw(side, from, hold, now, bend, dt)
		_loading = false
	if thing.shell: _show_shell(doing, phase)
	if thing.tool: _wind(doing, phase)
	_doing = doing
	_phase = phase
	_new = false


# Where something is in the world, also before it is put into the tree.
static func _placed(node: Node3D) -> Transform3D:
	return node.global_transform if node.is_inside_tree() else node.transform


static func _put_at(node: Node3D, place: Transform3D) -> void:
	if node.is_inside_tree(): node.global_transform = place
	else: node.transform = place


# Bends the arm, slides along a shaft if it is too short, or lets go.
func _draw(side: int, place: Transform3D, hold: Hold, hand: Transform3D, bend: PackedFloat32Array, dt: float) -> void:
	var from := _shoulder(side, place)
	var goal := place * hand
	var far := (_upper + _lower) * 0.99 + LEAN
	var over := goal.origin.distance_to(from) - far
	if over > 0.0 and hold.slide > 0.0:
		var a := goal.origin - from
		var b := a.dot(place.basis.z) # back along the shaft
		var c := b * b - a.length_squared() + far * far
		goal.origin += place.basis.z * clampf(-b - sqrt(maxf(c, 0.0)), 0.0, hold.slide)
		over = goal.origin.distance_to(from) - far
	short[side] = maxf(over, 0.0)
	# Nobody lets go of a blade in the middle of a blow: the body goes with it. swings.json keeps within the arm, so that is a last resort.
	var fast := thing.sheet.has("set")
	if fast and over > 0.0: from += (goal.origin - from).normalized() * over
	_away[side] = move_toward(_away[side], float(over > 0.02 and not fast), dt / 0.3)
	if _away[side] >= 1.0:
		_down(side, 0.0)
		return
	if _away[side] > 0.0: goal = goal.interpolate_with(_pocket(side), _eased(_away[side]))
	_seen[side] = goal
	_reach(side, from, goal)
	_fingers(side, bend)


func _down(side: int, dt: float) -> void:
	_away[side] = move_toward(_away[side], 1.0, dt / 0.3)
	if _away[side] >= 1.0:
		_seen[side] = _pocket(side)
		_hide(side)
		return
	_seen[side] = _seen[side].interpolate_with(_pocket(side), 1.0 - exp(-dt * 12.0))
	_reach(side, shoulder * Vector3(_sign(side), 1, 1), _seen[side])
	_fingers(side, PackedFloat32Array(OPEN))


# All of the arm in one point behind the back.
func _hide(side: int) -> void:
	rig.set_bone_pose(side * BONES, Transform3D(Basis.from_scale(Vector3.ONE * 1e-4), Vector3(0, -0.4, 0.4)))


func _pocket(side: int) -> Transform3D:
	return _lay(side, POCKET * Vector3(_sign(side), 1, 1), Vector3(0, 0.8, -0.5), Vector3(-_sign(side), 0, 0), 30.0, 0.0)


static func _eased(x: float) -> float:
	x = clampf(x, 0.0, 1.0)
	return x * x * x * (x * (x * 6.0 - 15.0) + 10.0)


# A turn can be made two ways round. The one that `before` went, or the shorter one at the start, when that is none.
static func way_round(turn: Quaternion, before := Quaternion.IDENTITY) -> Quaternion:
	return -turn if turn.dot(before) < 0.0 else turn


# Where a hand is at `phase` of what is done, from the weapon, and its fingers.
func _along(side: int, plan: Array, phase: float, place: Transform3D) -> Array:
	var i := plan.size() - 1
	while i > 0 and phase < plan[i][0]: i -= 1
	if i < 0 or phase <= plan[i][1] or i + 1 >= plan.size():
		_leg[side] = -1
		return _at(side, plan[i][2] if plan else "rest", place)
	var from := _at(side, plan[i][2], place)
	var to := _at(side, plan[i + 1][2], place)
	var s := _eased((phase - plan[i][1]) / maxf(plan[i + 1][0] - plan[i][1], 1e-4))
	var way := sin(PI * s)
	# The way round is chosen when it sets off and kept: where two holds are half a turn apart the shorter one changes with the least movement.
	var turn := (from[0].basis.inverse() * to[0].basis as Basis).orthonormalized().get_rotation_quaternion()
	turn = way_round(turn, _round[side] if _leg[side] == i else Quaternion.IDENTITY)
	_leg[side] = i
	_round[side] = turn
	var angle := 2.0 * acos(clampf(turn.w, -1.0, 1.0))
	var axis := Vector3(turn.x, turn.y, turn.z)
	var out := Transform3D((from[0].basis as Basis).orthonormalized() * (Basis(axis.normalized(), angle * s) if axis.length() > 1e-6 else Basis.IDENTITY), (from[0].origin as Vector3).lerp(to[0].origin, s))
	# A little away from the gun, not through it, and with open fingers.
	out.origin += Vector3(0.22 * _sign(side), -0.12, 0.0) * from[0].origin.distance_to(to[0].origin) * way
	var bend := PackedFloat32Array()
	bend.resize(20)
	for k in 20: bend[k] = lerpf(lerpf(from[1][k], to[1][k], s), OPEN[k], way * 0.6)
	return [out, bend]


func _at(side: int, name: String, place: Transform3D) -> Array:
	if name == "pocket": return [place.affine_inverse() * _pocket(side), PackedFloat32Array(PINCH)]
	var hold: Hold = thing.holds[side].get(name, thing.holds[side].rest)
	var bend := hold.bend
	if name == "rest" and not hold.on.is_empty() and _squeeze > 0.0:
		bend = bend.duplicate()
		for i in range(4, hold.squeezes): bend[i] = lerpf(hold.bend[i], hold.on[i], _squeeze) if _squeeze <= 1.0 else lerpf(hold.on[i], hold.pulled[i], _squeeze - 1.0)
	if not hold.part: return [hold.at, bend]
	var moved := _within(hold.part, thing.model) * hold.rest.affine_inverse()
	if hold.turns >= 1.0: return [moved.orthonormalized() * hold.at, bend]
	var turn := Basis.IDENTITY.slerp(moved.basis.orthonormalized(), hold.turns)
	return [Transform3D(turn, moved * hold.anchor) * Transform3D(Basis.IDENTITY, -hold.anchor) * hold.at, bend]


func _trigger(dt: float, held: bool, doing: String) -> void:
	var want := 2.0 if held and doing != "reload" else (1.0 if eager and doing not in ["reload", "wait"] else 0.0)
	_squeeze = move_toward(_squeeze, want, dt / (0.05 if want == 2.0 or _squeeze > 1.0 else 0.13))


# An empty magazine goes on down to the pocket and a full one comes from there, instead of hanging in the air.
func _dip(doing: String, phase: float) -> void:
	var hold: Hold = thing.holds[LEFT].get("magazine")
	if doing != "reload" or not hold: return
	var share := smoothstep(0.34, 0.47, phase) - smoothstep(0.49, 0.62, phase)
	if share > 0.0: _push(hold.part, Transform3D(hold.part.basis, hold.part.position + Vector3(-0.1, -0.24, 0.16) * share))


# What a crossbow is wound with is brought by the hand that turns it, and taken off again: nobody shoots with it on. Its ropes run out to the
# string and back.
func _wind(doing: String, phase: float) -> void:
	var on := doing == "reload" and phase > WOUND[0] and phase < WOUND[3]
	for node in thing.tool: node.visible = on
	if thing.cords: thing.cords.visible = on and phase > WOUND[1] and phase < WOUND[2]
	if not on: return
	var with: Transform3D = _was[RIGHT] * thing.holds[RIGHT].crank.at.affine_inverse()
	if phase < WOUND[1] or phase > WOUND[2]:
		for node in thing.tool: _push(node, with * node.transform)
	elif thing.cords:
		var share := smoothstep(WOUND[1], WOUND[1] + 0.05, phase) - smoothstep(WOUND[2] - 0.05, WOUND[2], phase)
		_push(thing.cords, thing.cords.transform * Transform3D(Basis.from_scale(Vector3(1, 1, maxf(share, 0.01))), Vector3.ZERO))


func _push(node: Node3D, to: Transform3D) -> void:
	_pushed.append([node, to, node.transform])
	node.transform = to
	_pushed[-1][1] = node.transform # as it reads back


# Takes all that back, where nobody has moved the part since.
func _undo() -> void:
	for row in _pushed:
		if is_instance_valid(row[0]) and row[0].transform == row[1]: row[0].transform = row[2]
	_pushed.clear()


func _show_shell(doing: String, phase: float) -> void:
	thing.shell.visible = false
	if doing != "reload": return
	for side in 2:
		var plan: Array = thing.plans.reload[side]
		for i in range(1, plan.size()):
			if plan[i][2] != "round" or phase < plan[i - 1][1] or phase > plan[i][1]: continue
			var hand: Transform3D = _was[side]
			# Pushed home in the end.
			var way := hand.basis * Vector3(0, cos(POINTS), sin(POINTS))
			var pushed := smoothstep(plan[i][0], plan[i][1], phase) * 0.03
			thing.shell.transform = Transform3D(Basis(Quaternion(Vector3.FORWARD, way)), hand * (PINCHED * Vector3(_sign(side), 1, 1)) + way * (pushed - thing.shell.get_aabb().get_center().length()))
			thing.shell.visible = true


# A thing to throw is where the hand is, not the other way round. Gives that place, also when the thing has left.
func _carry(dt: float, head: Transform3D) -> Transform3D:
	var leaves: float = HURL[2][0]
	var before := hurling
	if hurling >= 0.0: hurling += dt
	var place := _hurled(maxf(hurling, 0.0))
	if hurling < leaves: _put_at(thing.model, head * place)
	elif before < leaves:
		_put_at(thing.model, head * _hurled(leaves))
		let_go.emit(_placed(thing.model))
	return place


# Smooth through its places, and fast where it lets go.
func _hurled(time: float) -> Transform3D:
	var i := 1
	while i < HURL.size() - 1 and HURL[i][0] < time: i += 1
	var a: Array = HURL[i - 1]
	var b: Array = HURL[i]
	var c: Array = HURL[maxi(i - 2, 0)]
	var d: Array = HURL[mini(i + 1, HURL.size() - 1)]
	var long: float = b[0] - a[0]
	var s: float = clampf((time - a[0]) / long, 0.0, 1.0)
	var at: Vector3 = a[1].cubic_interpolate_in_time(b[1], c[1], d[1], s, long, c[0] - a[0], d[0] - a[0])
	var tip: float = cubic_interpolate_in_time(a[2], b[2], c[2], d[2], s, long, c[0] - a[0], d[0] - a[0])
	return Transform3D(Basis(Vector3.RIGHT, deg_to_rad(tip)), at)


# --- arms

# How a hand would have to bend at the wrist, in degrees: towards the palm, and towards the thumb.
func wrist(side: int, from: Vector3, hand: Transform3D) -> Vector2:
	_reach(side, from, hand)
	return bent(side)


func bent(side: int) -> Vector2:
	var fore: Basis = rig.get_bone_global_pose(side * BONES + 1).basis
	var hand: Basis = rig.get_bone_global_pose(side * BONES + HAND).basis
	var ahead := hand.inverse() * fore.y
	return Vector2(rad_to_deg(atan2(-ahead.z, ahead.y)), rad_to_deg(atan2(-ahead.x, ahead.y)) * (1.0 if side == RIGHT else -1.0))


func _strain(side: int, from: Vector3, hand: Transform3D, middle := Vector2(-12, -8)) -> float:
	var w := wrist(side, from, hand)
	# People can go to some 80 and 70 degrees, and 20 to the thumb and 35 away from it. They like half of that.
	var a := (w.x - middle.x) / 45.0
	var b := (w.y - middle.y) / 18.0
	return a * a + b * b + 200.0 * maxf(0.0, (hand.origin - from).length() - (_upper + _lower) * 0.97 - LEAN)


# Where the shoulders are, seen from the head. The one at the butt comes to it.
func _shoulder(side: int, place: Transform3D) -> Vector3:
	var at := shoulder * Vector3(_sign(side), 1, 1)
	if not thing or not thing.points.has("Shoulder"): return at
	# Behind a long gun one stands a little sideways: the left shoulder comes forward.
	at = Basis(Vector3.UP, deg_to_rad(-20.0)) * at
	if side == RIGHT: at += (place * thing.points.Shoulder + Vector3(0.05, -0.03, 0.02) - at).limit_length(0.08)
	return at


# Bends an arm from `shoulder` so that its hand lies at `hand`. Both in the space of the head. Returns how far it falls short.
func _reach(side: int, from: Vector3, hand: Transform3D) -> float:
	var way := hand.origin - from
	var far := way.length()
	var long := _upper + _lower
	# Nobody holds a gun with a straight arm: the shoulder comes along, and the chest turns.
	var lean := clampf(far - long * EASY, 0.0, LEAN)
	from += way * (lean / far)
	way = hand.origin - from
	far = way.length()
	var short := maxf(0.0, far - long * 0.995)
	far = clampf(far, 0.06, long * 0.995)
	var ahead := way.normalized()
	var s := 1.0 if side == RIGHT else -1.0
	# The elbow hangs, and a little out. From there it goes towards where the forearm is in line with the hand, but never far up.
	# With both hands on a pistol the elbows stand out, or one sleeve would be in the other.
	var pistol: bool = thing != null and thing.kind == "pistol"
	var hang := Vector3((0.65 if pistol else 0.4) * s, -1.0, 0.1)
	hang = (hang - ahead * hang.dot(ahead)).normalized()
	var wish := hand.origin - hand.basis.y * _lower - from
	wish -= ahead * wish.dot(ahead)
	var swing := atan2(hang.cross(wish).dot(ahead), hang.dot(wish) + 0.35 * _lower)
	var most := SWING if thing and thing.sheet.has("set") else (ELBOW * 0.65 if pistol else ELBOW)
	# It comes back to hanging before it would flip over to the other side.
	var pole := hang.rotated(ahead, signf(swing) * minf(minf(absf(swing), most), (PI - absf(swing)) * 1.5))
	# Beside the head an elbow goes out and back, and one that crosses before the face goes down: not through the eyes.
	if _loading or thing and thing.sheet.has("set"):
		var line := from + ahead * clampf(-from.dot(ahead), 0.0, far) # where the arm would pass the eyes
		var out := Vector3(s, 0.0, 0.5)
		if not _loading: pole = _towards(pole, out, ahead, smoothstep(-0.4, -0.12, hand.origin.z) * smoothstep(-0.2, 0.0, hand.origin.y) * smoothstep(0.05, 0.2, line.x * s))
		pole = _towards(pole, Vector3(-0.5, -1, 0.2) if _loading else line + Vector3(0, -0.08, -0.04), ahead, smoothstep(0.32 if _loading else 0.25, 0.1, line.length()))
	var along := (_upper * _upper + far * far - _lower * _lower) / (2.0 * far)
	var elbow := from + ahead * along + pole * sqrt(maxf(_upper * _upper - along * along, 0.0))
	var wrist := from + ahead * far
	var a := (elbow - from).normalized()
	var b := (wrist - elbow).normalized()
	var upper := Transform3D(_framed(a, -pole), from)
	var fore := Transform3D(_framed(b, -pole), elbow)
	var o := side * BONES
	_put(o, upper)
	rig.set_bone_pose_scale(o, Vector3.ONE) # it may have been hidden
	_put(o + 1, upper.affine_inverse() * fore)
	# The hand's turn about the forearm is shared out over the sleeve.
	var turn: Basis = fore.basis.inverse() * hand.basis * _rest[side][HAND].basis.inverse()
	var q := turn.get_rotation_quaternion()
	var roll := wrapf(2.0 * atan2(q.y, q.w), -PI, PI)
	for k in [2, 3]: rig.set_bone_pose_rotation(o + k, _rest[side][k].basis.get_rotation_quaternion() * Quaternion(Vector3.UP, roll * (0.5 if k == 2 else 1.0)))
	_put(o + HAND, fore.affine_inverse() * Transform3D(hand.basis, wrist))
	return short


# An elbow's direction, brought a share of the way to another, square to the arm.
static func _towards(pole: Vector3, to: Vector3, ahead: Vector3, share: float) -> Vector3:
	return pole if share <= 0.0 else pole.lerp((to - ahead * to.dot(ahead)).normalized(), share).normalized()


static func _framed(along: Vector3, bend: Vector3) -> Basis:
	var z := (bend - along * bend.dot(along)).normalized()
	return Basis(along.cross(z), along, z)


func _put(bone: int, place: Transform3D) -> void:
	rig.set_bone_pose_position(bone, place.origin)
	rig.set_bone_pose_rotation(bone, place.basis.get_rotation_quaternion())


func _fingers(side: int, bend: PackedFloat32Array) -> void:
	if bend == _bent[side]: return
	_bent[side] = bend.duplicate()
	for f in 5:
		for j in 3: rig.set_bone_pose_rotation(side * BONES + HAND + 1 + f * 3 + j, _turned(side, f, j, bend).basis.get_rotation_quaternion())


# --- where the bones of a hand are

# How a joint is turned. The thumb's first one goes sideways and across the palm.
func _turned(side: int, finger: int, joint: int, bend: PackedFloat32Array) -> Transform3D:
	var rest: Transform3D = _rest[side][HAND + 1 + finger * 3 + joint]
	var turn := Basis(Vector3.RIGHT, deg_to_rad(bend[finger * 4 + 1 + joint]))
	if joint == 0: turn = Basis(Vector3.BACK, deg_to_rad(bend[finger * 4]) * (1 if side == RIGHT else -1)) * turn
	return Transform3D(rest.basis * turn, rest.origin)


# The skin of one hand as triangles, three corners each, with the hand at `hand`: what the other hand lies on, and what the tests measure.
func skin(side: int, hand: Transform3D, bend: PackedFloat32Array) -> PackedVector3Array:
	var at: Array[Transform3D] = []
	at.resize(BONES)
	at.fill(hand * _binds[side][HAND])
	for f in 5:
		var place := hand
		for j in 3:
			place *= _turned(side, f, j, bend)
			at[HAND + 1 + f * 3 + j] = place * _binds[side][HAND + 1 + f * 3 + j]
	var out := PackedVector3Array()
	for i in _corners[side]:
		var p := Vector3.ZERO
		for k in range(i * 4, i * 4 + 4):
			if _weights[k] > 0.0: p += _weights[k] * (at[_joints[k] - side * BONES] * _places[i])
		out.append(p)
	return out


# --- a finger that closes until it touches

# How far from `a` a line to `b` meets something, or INF. The mesh is kept in centimetres: Godot takes a triangle of a few square millimetres for
# none at all when it is given in metres, and most of a gun is made of those.
static func _meets(solid: TriangleMesh, a: Vector3, b: Vector3) -> float:
	if not solid: return INF
	var hit := solid.intersect_segment(a * FINE, b * FINE)
	return a.distance_to(hit.position / FINE) if hit else INF


static func _solid(faces: PackedVector3Array) -> TriangleMesh:
	if faces.is_empty(): return null # a model of empty nodes
	var out := TriangleMesh.new()
	out.create_from_faces(Transform3D(Basis.from_scale(Vector3.ONE * FINE)) * faces)
	return out


func _deep(solid: TriangleMesh, side: int, bone: int, place: Transform3D) -> float:
	var most := 0.0
	var from: PackedVector3Array = _from[side][bone]
	var to: PackedVector3Array = _to[side][bone]
	for i in from.size():
		most = maxf(most, from[i].distance_to(to[i]) - _meets(solid, place * from[i], place * to[i]))
	return most


# Closes one finger of a hand that lies at `hand`. Writes its angles into `bend`.
func _close(solid: TriangleMesh, side: int, finger: int, hand: Transform3D, bend: PackedFloat32Array, start: Array, full: Array) -> void:
	var i := finger * 4 + 1
	for j in 3: bend[i + j] = start[j]
	var free := 0 # joints before this one are stopped
	const STEPS := 22
	for step in STEPS:
		var before := [bend[i], bend[i + 1], bend[i + 2]]
		for j in range(free, 3): bend[i + j] = minf(bend[i + j] + (full[j] - start[j]) / STEPS, full[j])
		var hit := _met(solid, side, finger, hand, bend, free)
		if hit < 0: continue
		# Half back, and again, until it only presses.
		var low := 0.0
		var high := 1.0
		var now := [bend[i], bend[i + 1], bend[i + 2]]
		for k in 4:
			var mid := (low + high) / 2.0
			for j in range(free, 3): bend[i + j] = lerpf(before[j], now[j], mid)
			if _met(solid, side, finger, hand, bend, free) >= 0: high = mid
			else: low = mid
		for j in range(free, 3): bend[i + j] = lerpf(before[j], now[j], low)
		free = hit + 1
		if free == 3: return


# The outermost bone from `free` on that presses into something, or -1.
func _met(solid: TriangleMesh, side: int, finger: int, hand: Transform3D, bend: PackedFloat32Array, free: int) -> int:
	var places: Array[Transform3D] = []
	var place := hand
	for j in 3:
		place *= _turned(side, finger, j, bend)
		places.append(place)
	for j in range(2, free - 1, -1):
		if _presses(solid, side, HAND + 1 + finger * 3 + j, places[j]): return j
	return -1


# Whether a bone lies in something by more than flesh gives way.
func _presses(solid: TriangleMesh, side: int, bone: int, place: Transform3D) -> bool:
	var from: PackedVector3Array = _from[side][bone]
	var to: PackedVector3Array = _to[side][bone]
	for i in from.size():
		if from[i].distance_to(to[i]) - _meets(solid, place * from[i], place * to[i]) > PRESS: return true
	return false


# How far the pads of a finger's last bone are from what they should touch.
func _gap(solid: TriangleMesh, side: int, finger: int, hand: Transform3D, bend: PackedFloat32Array, most := 0.02) -> float:
	var place := hand
	for j in 3: place *= _turned(side, finger, j, bend)
	return _air(solid, side, HAND + 3 + finger * 3, place, most)


func _air(solid: TriangleMesh, side: int, bone: int, place: Transform3D, most: float) -> float:
	var least := most
	var from: PackedVector3Array = _from[side][bone]
	var to: PackedVector3Array = _to[side][bone]
	for i in from.size():
		var a := place * from[i]
		var b := place * to[i]
		var way := (b - a).normalized()
		least = minf(least, maxf(0.0, _meets(solid, a, b + way * most) - a.distance_to(b)))
	return least


# --- laying a hand on something

# A hand whose thumb side looks to `up` and whose palm looks to `palm`, its middle at `at`.
func _lay(side: int, at: Vector3, up: Vector3, palm: Vector3, tilt: float, deep: float) -> Transform3D:
	var z := palm.normalized()
	var x := (up - z * up.dot(z)).normalized() * (1.0 if side == RIGHT else -1.0)
	var b := Basis(x, z.cross(x), z) * Basis(Vector3.BACK, deg_to_rad(tilt) * (1.0 if side == RIGHT else -1.0))
	return Transform3D(b, at - b * Vector3(0, deep, 0))


# Moves a hand along where its palm looks until it lies on something.
func _settle(solid: TriangleMesh, side: int, hand: Transform3D) -> Transform3D:
	const BACK := 0.09
	var way := hand.basis.z
	var steps := PackedFloat32Array()
	var to: PackedVector3Array = _to[side][HAND] + _ball[side]
	for p in to:
		var a := hand * p - way * BACK
		var far := _meets(solid, a, a + way * BACK * 2.0)
		if far < INF: steps.append(far - BACK)
	if steps.is_empty(): return hand
	steps.sort()
	return Transform3D(hand.basis, hand.origin + way * minf(steps[0] + PRESS * 2.5, steps[mini(1, steps.size() - 1)] + PRESS))


func _press_all(solid: TriangleMesh, side: int, hand: Transform3D, spec: Dictionary) -> PackedFloat32Array:
	var bend := PackedFloat32Array(OPEN)
	for f in range(1, 5): _press(solid, side, f, hand, bend, spec)
	return bend


func _press(solid: TriangleMesh, side: int, finger: int, hand: Transform3D, bend: PackedFloat32Array, spec: Dictionary) -> void:
	if finger == 1 and spec.get("index", "round") == "trigger": return
	if spec.has("bend"): _feel(solid, side, finger, hand, bend, spec)
	else:
		bend[finger * 4] = 0.0
		_close(solid, side, finger, hand, bend, [-14.0, -8.0, -4.0], FULL)


# A finger that starts from how it was measured, and closes or opens a little until it touches.
func _feel(solid: TriangleMesh, side: int, finger: int, hand: Transform3D, bend: PackedFloat32Array, spec: Dictionary) -> void:
	var i := finger * 4
	var start := []
	var full := []
	bend[i] = spec.bend[i]
	for j in 3:
		var loose: float = spec.loose[i + 1 + j]
		start.append(maxf(spec.bend[i + 1 + j] - loose, -28.0))
		full.append(minf(spec.bend[i + 1 + j] + loose, FULL[j] + 12.0))
	for turn in 5: # still inside: the thing is thicker than what was in the photographs
		for j in 3: bend[i + 1 + j] = start[j]
		if _met(solid, side, finger, hand, bend, 0) < 0: break
		start = [maxf(start[0] - 8.0, -28.0), maxf(start[1] - 10.0, -14.0), maxf(start[2] - 6.0, -8.0)]
	_close(solid, side, finger, hand, bend, start, full)
	if _gap(solid, side, finger, hand, bend, 0.02) > 0.01: # nothing there: as it was measured, unless that lies in the thing
		var felt := bend.slice(i, i + 4)
		for j in 3: bend[i + 1 + j] = spec.bend[i + 1 + j]
		if _met(solid, side, finger, hand, bend, 0) >= 0:
			for k in 4: bend[i + k] = felt[k]


# What was measured of a hand, as turns of this one's joints. `row` has the directions of the bones or, for one finger, its four angles.
func _measured(side: int, bones: Array) -> PackedFloat32Array:
	var out := PackedFloat32Array(OPEN)
	for f in bones.size() / 3:
		var place := Basis.IDENTITY
		for j in 3:
			var rest: Basis = _rest[side][HAND + 1 + f * 3 + j].basis
			var way := (place * rest).inverse() * bones[f * 3 + j] as Vector3
			if j == 0:
				out[f * 4] = rad_to_deg(atan2(-way.x * _sign(side), way.y))
				out[f * 4 + 1] = rad_to_deg(asin(clampf(way.z, -1.0, 1.0)))
			else: out[f * 4 + 1 + j] = rad_to_deg(atan2(way.z, way.y))
			place *= _turned(side, f, j, out).basis
	return out


# The directions of a finger's bones from its four angles.
static func _ways(side: int, angles: Array) -> Array:
	var root := Basis(Vector3.BACK, deg_to_rad(angles[0]) * _sign(side))
	return [root * Basis(Vector3.RIGHT, deg_to_rad(angles[1])) * Vector3.UP, root * Basis(Vector3.RIGHT, deg_to_rad(angles[1] + angles[2])) * Vector3.UP,
			root * Basis(Vector3.RIGHT, deg_to_rad(angles[1] + angles[2] + angles[3])) * Vector3.UP]


# How well one finger lies: its tip on the thing, nothing of it inside, round it, and near how it was measured.
func _finger(solid: TriangleMesh, side: int, f: int, hand: Transform3D, bend: PackedFloat32Array, spec: Dictionary, middle: Vector3) -> float:
	var sum := 0.0
	if spec.has("lever"): sum += _gap(spec.lever, side, f, hand, bend, 0.03) * 1200.0
	if f == 1 and spec.get("index", "round") != "round": return sum
	var place := hand
	var past := -INF # how far round the thing the finger goes
	for j in 3:
		place *= _turned(side, f, j, bend)
		sum += maxf(0.0, _deep(solid, side, HAND + 1 + f * 3 + j, place) - PRESS * 2.0) * 3000.0
		past = maxf(past, (place.origin - middle).dot(hand.basis.z))
	sum += _air(solid, side, HAND + 3 + f * 3, place, 0.02) * 1000.0
	sum += maxf(0.0, 0.012 - past) * (300.0 if spec.has("bend") else 1000.0)
	if spec.has("bend"):
		for j in 3: sum += maxf(0.0, absf(bend[f * 4 + 1 + j] - spec.bend[f * 4 + 1 + j]) - 5.0) * 0.12
	return sum


# How much of the palm lies on.
func _palm(solid: TriangleMesh, side: int, hand: Transform3D) -> float:
	var sum := 0.0
	var way := hand.basis.z
	for p in _to[side][HAND] as PackedVector3Array:
		var a := hand * p
		var off := minf(_meets(solid, a - way * 0.02, a + way * 0.015) - 0.02, 0.015)
		sum += (off if off > 0.0 else -off * 4.0) * 1000.0 * 0.12
	return sum


# The thumb has more ways to go than a finger: its four angles are looked for together. It touches with its pad, lies in nothing with either side,
# keeps to how it was measured, and if it lies along the gun it points to the muzzle and stays under `ceiling`, out of the way of slide and sight.
func _thumb(solid: TriangleMesh, side: int, hand: Transform3D, bend: PackedFloat32Array, spec: Dictionary) -> void:
	var along: bool = spec.get("thumb", "round") == "along"
	var known: Array = Array(spec.bend.slice(0, 4)) if spec.has("bend") else []
	var ceiling: float = spec.get("ceiling", INF)
	var low := [-55.0, -28.0, -14.0, -12.0]
	var high := [50.0, 45.0, 50.0, 70.0]
	# What costs no ray comes first, and one that is already worse than `most` is given up.
	var worth := func(most: float) -> float:
		var sum := 0.0
		var places: Array[Transform3D] = []
		var place := hand
		for j in 3:
			place *= _turned(side, 0, j, bend)
			places.append(place)
		for k in known.size(): sum += absf(bend[k] - known[k]) * 0.04 + maxf(0.0, absf(bend[k] - known[k]) - RANGE) * 0.15
		if along:
			sum += rad_to_deg(place.basis.y.angle_to(Vector3.FORWARD)) * 0.12
			sum += maxf(0.0, (place * Vector3(0, 0.024, 0)).y + 0.006 - ceiling) * 900.0
		elif known.is_empty(): sum -= (bend[2] + bend[3]) * 0.03 # round it
		for j in [2, 1, 0]:
			if sum >= most: return sum
			sum += maxf(0.0, _deep(solid, side, HAND + 1 + j, places[j]) - PRESS) * 3000.0
			if j == 0: continue
			for y in [0.006, 0.02]: # its back, under what hangs over the grip
				sum += maxf(0.0, 0.008 - _meets(solid, places[j] * Vector3(0, y, 0), places[j] * Vector3(0, y, -0.008))) * 3000.0
		return sum if sum >= most else sum + minf(_air(solid, side, HAND + 3, place, 0.03) * 700.0, 14.0)
	var best := INF
	var kept := bend.slice(0, 4)
	for start in ([known] if known else []) + [[-30.0, -10.0, 0.0, 0.0], [0.0, 0.0, 10.0, 10.0], [25.0, 10.0, 0.0, 0.0]]:
		for k in 4: bend[k] = start[k]
		var now: float = worth.call(INF)
		var by := 14.0
		while by > 1.0:
			var better := false
			for k in 4:
				for sign in [1.0, -1.0]:
					var old := bend[k]
					bend[k] = clampf(old + by * sign, low[k], high[k])
					var next: float = worth.call(now)
					if next < now - 1e-3:
						now = next
						better = true
						break
					bend[k] = old
			if not better: by *= 0.5
		if now < best:
			best = now
			kept = bend.slice(0, 4)
	for i in 4: bend[i] = kept[i]


# Tries places near the one that is asked for and keeps the best.
func grasp(solid: TriangleMesh, side: int, spec: Dictionary, judge := Callable()) -> Hold:
	var up: Vector3 = spec.up.normalized()
	var now := [spec.get("round", 0.0), spec.get("tilt", 0.0), spec.get("along", 0.0), spec.get("deep", 0.07)]
	var first := now.duplicate()
	var by := [14.0, 12.0, 0.012, 0.009]
	var free: Array = spec.get("search", [2.0, 2.0, 2.0, 1.5]) # how many of these steps it may go from what is asked for
	var far := range(4).map(func(k): return by[k] * free[k] * 1.4 + 1e-6)
	var best := _try(solid, side, spec, up, now, judge, first)
	# A bar one may take from any side: first which way round.
	for k in range(1, int(spec.get("starts", 0))):
		var other := [now[0] + 360.0 * k / spec.starts, now[1], now[2], now[3]]
		var held := _try(solid, side, spec, up, other, judge, other, best.score)
		if held.score >= best.score: continue
		best = held
		first = other.duplicate()
	now = first.duplicate()
	for turn in 3:
		for k in 4:
			for way in [1.0, -1.0]:
				var next := now.duplicate()
				next[k] += by[k] * way
				if absf(next[k] - first[k]) > far[k]: continue
				var other := _try(solid, side, spec, up, next, judge, first, best.score)
				if other.score < best.score:
					best = other
					now = next
					break
		for k in 4: by[k] *= 0.55
	_thumb(solid, side, best.at, best.bend, spec)
	best.spec = spec.duplicate()
	best.spec.merge({"round": now[0], "tilt": now[1], "along": now[2], "deep": now[3]}, true)
	return best


func _try(solid: TriangleMesh, side: int, spec: Dictionary, up: Vector3, now: Array, judge: Callable, first: Array, best := INF) -> Hold:
	var out := Hold.new()
	out.side = side
	var at: Vector3 = spec.at + up * now[2]
	if spec.has("lies"): # as it was measured, turned about the bar and about the palm
		var b: Basis = Basis(up, deg_to_rad(now[0])) * spec.lies * Basis(Vector3.BACK, deg_to_rad(now[1]) * _sign(side))
		out.at = _settle(solid, side, Transform3D(b, at - b * Vector3(0, now[3], 0)))
	else: out.at = _settle(solid, side, _lay(side, at, up, spec.palm.rotated(up, deg_to_rad(now[0])), now[1], now[3]))
	# All of these only add up, so a place that is worse than the `best` is given up at once: that saves most of the time.
	out.score = absf(now[0] - first[0]) * 0.1 + absf(now[1] - first[1]) * 0.1 + absf(now[2] - first[2]) * 300.0
	if judge.is_valid(): out.score += judge.call(out)
	if out.score < best: out.score += _palm(solid, side, out.at)
	for f in range(1, 5):
		if out.score >= best: return out
		_press(solid, side, f, out.at, out.bend, spec)
		out.score += _finger(solid, side, f, out.at, out.bend, spec, at)
	return out


# Which way a bar runs that `at` lies in, and its middle there, felt from inside.
func _axis(solid: TriangleMesh, at: Vector3, guess: Vector3, far := 0.045) -> Array:
	var up := guess.normalized()
	var middle := at
	for turn in 3:
		var side := up.cross(Vector3.RIGHT if absf(up.x) < 0.8 else Vector3.UP).normalized()
		var other := up.cross(side)
		var spots := []
		for level in [-0.022, -0.011, 0.0, 0.011, 0.022]:
			var here: Vector3 = middle + up * level
			var sum := Vector3.ZERO
			var pairs := 0
			for k in 4:
				var way := side.rotated(up, k * PI / 4.0)
				var a := _meets(solid, here, here + way * far)
				var b := _meets(solid, here, here - way * far)
				if a == INF or b == INF: continue
				sum += way * (a - b) / 2.0
				pairs += 1
			if pairs >= 2: spots.append(here + sum / pairs)
		if spots.size() < 2: break
		var mean := Vector3.ZERO
		for s in spots: mean += s
		mean /= spots.size()
		var way := Vector3.ZERO
		for s in spots: way += (s - mean) * signf((s - mean).dot(up))
		if way.length() > 0.01: up = way.normalized()
		middle = mean
	return [up, middle]


# The finger at the trigger: along the gun above it, on it, and with it pulled.
func _pull(t: Thing, hold: Hold, node: MeshInstance3D, front: Vector3) -> void:
	var s := _sign(hold.side)
	# Beside the frame, over the guard and a little ahead of the trigger.
	var top := (_within(node, t.model) * node.get_aabb()).end.y
	var beside := Vector3(0.06 * s, top + 0.004, front.z - 0.012)
	var far := _meets(t.solid, beside, beside - Vector3(0.06 * s, 0, 0))
	if far < INF: beside.x -= far * s
	else: beside.x = 0.012 * s
	var known: Array = hold.spec.get("index_known", [[], []]) # as it was measured, along the gun and on the trigger
	hold.bend = _point(t.solid, hold.side, hold.at, hold.bend, beside, Vector3(-s, 0, 0), 0.6, known[0])
	hold.on = _point(t.solid, hold.side, hold.at, hold.bend, front, Vector3(0, 0, 1), 0.25, known[1])
	# What the sheet says of how the trigger goes.
	var moves: Dictionary = t.sheet.get("moves", {})
	var back := front
	var track: Array = moves.get("parts", {}).get("Trigger", [])
	if track.is_empty():
		var root := _within(node, t.model)
		back = root * (Basis(Vector3.RIGHT, deg_to_rad(-moves.get("pull", 12.0))) * (root.affine_inverse() * front))
	else: back.z += track[0].get("move", [0, 0, 0.003])[2]
	hold.pulled = _point(t.solid, hold.side, hold.at, hold.on, back, Vector3(0, 0, 1), 0.25, known[1])


# Bends the index finger so that its pad comes to `goal` looking along `way`. `flat` is how much that counts. It starts from the `known` angles
# and goes farther from them than RANGE only if it cannot get there otherwise.
func _point(solid: TriangleMesh, side: int, hand: Transform3D, from: PackedFloat32Array, goal: Vector3, way: Vector3, flat: float, known: Array) -> PackedFloat32Array:
	var bend := from.duplicate()
	var low := [-14.0, -20.0, 0.0, 0.0]
	var high := [14.0, 85.0, 100.0, 60.0]
	var pads: PackedVector3Array = _to[side][HAND + 6]
	var worth := func(b: PackedFloat32Array, most: float) -> float: # as with the thumb
		var places: Array[Transform3D] = []
		var place := hand
		for j in 3:
			place *= _turned(side, 1, j, b)
			places.append(place)
		var sum := (place * pads[0]).distance_to(goal) * 1000.0 + flat * rad_to_deg(place.basis.z.angle_to(way)) * 0.15
		for k in known.size(): sum += absf(b[4 + k] - known[k]) * 0.03 + maxf(0.0, absf(b[4 + k] - known[k]) - RANGE) * 0.25
		for j in [2, 1, 0]:
			if sum >= most: break
			sum += maxf(0.0, _deep(solid, side, HAND + 4 + j, places[j]) - PRESS) * 1500.0
		return sum
	var best := INF
	var kept := bend
	for start in ([known] if known else []) + [[0.0, 5.0, 5.0, 5.0], [0.0, 25.0, 45.0, 20.0], [0.0, 50.0, 30.0, 10.0]]:
		for k in 4: bend[4 + k] = start[k]
		var now: float = worth.call(bend, INF)
		var by := 12.0
		while by > 0.4:
			var better := false
			for k in 4:
				for sign in [1.0, -1.0]:
					var old := bend[4 + k]
					bend[4 + k] = clampf(old + by * sign, low[k], high[k])
					var next: float = worth.call(bend, now)
					if next < now - 1e-4:
						now = next
						better = true
						break
					bend[4 + k] = old
			if not better: by *= 0.5
		if now < best:
			best = now
			kept = bend.duplicate()
	return kept


# A lever under the stock, as crossbows have, and no trigger for one finger.
static func _long_trigger(t: Thing) -> bool:
	var node := _part(t.model, "Trigger")
	return node != null and node.get_aabb().size.z > 0.1


# Its triangles in the model, let go or pulled as the sheet says.
static func _trigger_faces(t: Thing, pulled: bool) -> PackedVector3Array:
	var node := _part(t.model, "Trigger")
	var turn := Transform3D(Basis(Vector3.RIGHT, deg_to_rad(-t.sheet.get("moves", {}).get("pull", 12.0) if pulled else 0.0)), Vector3.ZERO)
	return _within(node, t.model) * turn * node.mesh.get_faces()


# Where the finger touches the trigger.
func _front(t: Thing, node: MeshInstance3D) -> Vector3:
	var box := _within(node, t.model) * node.get_aabb()
	var solid := _solid(_within(node, t.model) * node.mesh.get_faces())
	var c := box.get_center() - Vector3(0, box.size.y * 0.1, 0)
	var from := Vector3(c.x, c.y, box.position.z - 0.01)
	var far := _meets(solid, from, Vector3(c.x, c.y, box.end.z + 0.01))
	return from + Vector3(0, 0, far) if far < INF else c
