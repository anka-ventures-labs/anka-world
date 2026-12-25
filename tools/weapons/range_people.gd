extends RefCounted
# People on the range, to see what a blow does to them. How much somebody bears is reacting/bears.gd.
const Body := preload("res://addons/anka_world/reacting/body.gd")
const FROM := "res://assets/walkers/rocketbox/"
const HOMES := [[4.5, -9.0, "m01", 0.0], [7.5, -10.5, "f01", 0.0], [5.5, -14.0, "f01", 0.0], [6.3, -17.0, "m01", 1.6], [7.0, -20.0, "f01", 2.2]] # clear of the lines to the steel and to the crates. right, away, who, metres walked to and fro
const DRAMA := 3.0 # a bullet pushes nobody over. Three times as hard as real, so that one sees it from here
const AGAIN := 9.0 # seconds until a dead one stands there again

var all: Array[Body] = []
var counts := {"hit": 0, "fell": 0, "died": 0, "rose": 0}


func build(world: Node) -> void:
	var clips: AnimationLibrary = load(FROM + "clips.res")
	for home in HOMES:
		var who := CharacterBody3D.new()
		var shape := CollisionShape3D.new()
		shape.shape = CapsuleShape3D.new()
		shape.shape.height = 1.75
		shape.shape.radius = 0.24
		shape.position.y = 0.88
		who.add_child(shape)
		var state := GLTFState.new()
		var file := GLTFDocument.new()
		file.append_from_buffer(FileAccess.get_file_as_bytes(FROM + home[2] + ".glb.bin"), "", state)
		who.add_child(file.generate_scene(state))
		who.position = Vector3(home[0], 0, home[1])
		world.add_child(who)
		var body := Body.new(who, who.find_children("*", "Skeleton3D", true, false)[0], clips)
		body.drama = DRAMA
		who.add_child(body)
		body.set_meta("home", home)
		body.set_meta("dead", 0.0)
		body.fell.connect(func(): counts.fell += 1)
		body.died.connect(func(): counts.died += 1)
		body.stood_up.connect(func(): counts.rose += 1)
		all.append(body)


func tick(dt: float) -> void:
	for body in all:
		var home: Array = body.get_meta("home")
		var want := Vector3.ZERO
		if home[3] > 0.0 and body.state == Body.STANDS:
			var side: float = body.get_meta("side", 1.0)
			if (body.who.position.x - home[0]) * side > home[3]: side = -side
			body.set_meta("side", side)
			want = Vector3(side, 0, clampf((home[1] - body.who.position.z) * 0.5, -0.5, 0.5)) * (0.9 if body.limp else body.walk)
		body.go(want, dt)
		if body.state != Body.DEAD: continue
		body.set_meta("dead", body.get_meta("dead") + dt)
		if body.get_meta("dead") < AGAIN: continue
		body.set_meta("dead", 0.0)
		body.who.position = Vector3(home[0], 0, home[1])
		body.reset()
