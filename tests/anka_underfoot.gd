extends SceneTree
# What underfoot.gd says, kept by every ground of ours, and what holds where somebody's own answers less.
#   godot --script tests/anka_underfoot.gd -- [towns by tests/streets.py and coasts by tests/country.py]

const Underfoot := preload("res://addons/anka_world/underfoot.gd")
const Town := preload("res://addons/anka_world/streets/town.gd")
const Bridge := preload("res://addons/anka_world/streets/bridge.gd")
const Land := preload("res://addons/anka_world/landscape/land.gd")
const Network := preload("res://addons/anka_world/streets/network.gd")
const Traffic := preload("res://addons/anka_world/streets/traffic.gd")
const Driver := preload("res://addons/anka_world/streets/driver.gd")
const Walker := preload("res://addons/anka_world/walking/walker.gd")
const Wayfinder := preload("res://addons/anka_world/walking/wayfinder.gd")
const Ground := preload("res://addons/anka_world/walking/ground.gd")
const Footing := preload("res://addons/anka_world/streets/footing.gd")
const Road := preload("res://addons/anka_world/onward/road.gd")
const Heights := preload("res://addons/anka_world/landscape/heights.gd")
const HALF := Vector2(0.95, 2.4)

var failed := 0


# Somebody's own: solid, and no word of how high anything is.
class Walls:
	func body_clear(pose: Transform3D, _half: Vector2) -> bool: return pose.origin.x < 6.0


# Knows nothing beyond a line, and not who else might.
class Edge extends Walls:
	func knows(_x: float, z: float) -> bool: return z > -50.0


# Answers all that may be left out for wheels.
class Whole extends Edge:
	var elsewhere := func(x: float, _z: float) -> float: return 40.0 + x
	func base(x: float, _z: float) -> float: return 5.0 + x
	func ride(pose: Transform3D, axles: float, width: float) -> Transform3D: return pose.translated(Vector3(0, axles + width, 0))


# The same as something that can go away.
class Standing extends Node:
	func body_clear(_pose: Transform3D, _half: Vector2) -> bool: return true
	func height_at(_x: float, _z: float) -> float: return 7.0
	func floor_at(_x: float, _z: float) -> float: return 7.0


class Hill:
	func height_at(x: float, _z: float) -> float: return x * 0.1
	func floor_at(x: float, z: float) -> float: return height_at(x, z)


class Island extends Hill:
	func inside(x: float, _z: float) -> bool: return x < 100.0


class Lends extends Hill:
	var heights := Hill.new()


# `heights` is something else here.
class Counts extends Hill:
	var heights := PackedFloat32Array([1, 2])


# A floor and a wall, and no way along it.
class Floor:
	var blocks := {}
	func floor_height_at(_p: Vector3) -> float: return 0.0
	func opens(_from: Vector3, to: Vector3, _radius: float, _step: float) -> bool: return to.x < 1.0


class Rail extends Floor:
	func slide(from: Vector3, change: Vector3, _radius: float, _step: float) -> Vector3: return from + Vector3(0.5, 0, change.z)


# The same word for another question.
class Other:
	func floor_at(_p: Vector3) -> bool: return true
	func height_at(_x: float, _z: float) -> float: return 0.0


func check(good: bool, what: String) -> void:
	if good: return
	failed += 1
	push_error(what)


func _initialize() -> void: run.call_deferred()


func run() -> void:
	if OS.get_cmdline_user_args() == PackedStringArray(["mute"]):
		mute()
		return
	partial()
	told()
	ours()
	var asked := 0
	for folder in OS.get_cmdline_user_args(): asked += at(folder)
	if failed == 0: print("ANKA UNDERFOOT OK, %d places asked" % asked)
	quit(mini(failed, 1))


func partial() -> void:
	var net := Network.new()
	net.setup({"side": "right", "lanes": [{"points": [0, 0, 0, 0, 0, -200], "next": [], "speed": 10.0, "width": 3.2, "kind": "residential", "road": 0}]})
	var small := {"length": 4.0, "width": 1.8, "axles": 2.5}
	var beside := Transform3D(Basis(), Vector3(3, 0, -40))
	# Where somebody stands who was set down at a height of 7, on the ground and where nobody knows it, and where a car off its lane does.
	for row in [[Walls.new(), 0.0, 0.0, 0.0], [Edge.new(), 0.0, 7.0, 0.0], [Whole.new(), 4.3, 41.0, 4.3]]:
		var ground: Object = row[0]
		var traffic := Traffic.new()
		traffic.setup(net, 1)
		var driver := Driver.new()
		driver.setup(ground, traffic, {}, {"length": 4.0, "width": 1.8, "axles": 2.5})
		check(driver.ground == ground and traffic.ground == ground, "The ground is another than was handed over")
		for k in 2:
			driver.place(Vector3(1, 7, [-20, -80][k]), 0.0)
			var y := driver.stand(0.1).origin
			check(y.is_equal_approx(Vector3(1, row[1 + k], [-20, -80][k])), "A driver stands at %s" % y)
		var loose := traffic.add_loose(small, beside)
		check(traffic.pose(loose).origin.is_equal_approx(Vector3(3, row[3], -40)), "A car off its lane is at %s" % traffic.pose(loose).origin)
	check(Underfoot.set_down(Walls.new(), Vector3(1, 7, 2)) == Vector3(1, 7, 2) and Underfoot.set_down(Whole.new(), Vector3(1, 7, 2)) == Vector3(1, 6, 2), "Set down at another height")
	# No ground, and one that is gone.
	var gone := Standing.new()
	for ground in [null, gone]:
		var alone := Traffic.new()
		alone.setup(net, 1)
		alone.ground = ground
		if ground: ground.free()
		var off := alone.add_loose(small, beside)
		check(alone.pose(off).origin.is_equal_approx(beside.origin), "Traffic without ground")

	var town := Footing.new()
	town.slope = {"x": 0.0, "z": 0.0, "cell": 10.0, "columns": 2, "rows": 2}
	town._heights = PackedFloat32Array([1, 1, 1, 1])
	town.beyond = Hill.new()
	check(town.knows(500, 500) and is_equal_approx(town.base(500, 500), 50.0) and town.base(5, 5) == 1.0, "Open country without inside() is known everywhere")
	town.beyond = Island.new()
	check(town.knows(50, 500) and not town.knows(500, 500), "Open country that ends does not end")
	gone = Standing.new()
	town.beyond = gone
	check(town.base(500, 500) == 7.0, "Open country is not asked")
	gone.free()
	check(town.base(500, 500) == 1.0, "Open country that is gone is asked")

	var hill := Hill.new()
	var lends := Lends.new()
	var counts := Counts.new()
	check(Underfoot.grid(hill) == hill and Underfoot.grid(lends) == lends.heights and Underfoot.grid(counts) == counts, "The wrong one is asked for many heights")

	for row in [[Floor.new(), Vector3(0, 0, 1)], [Rail.new(), Vector3(0.5, 0, 0.1)]]:
		var walker := Walker.new()
		walker.setup(row[0])
		walker.place(Vector3.ZERO)
		var end := walker.advance(Vector3.ZERO, Vector3(2, 0, row[1].z))
		check(walker.ground == row[0] and end.is_equal_approx(row[1]), "A walker on somebody's own floor gets to %s" % end)

	check(Underfoot.missing(Ground.new(), Underfoot.WHEELS) == ["body_clear"], "A room has no word for cars")
	check(Underfoot.missing(Other.new(), Underfoot.COUNTRY) == ["floor_at"], "The same word for another question is taken for an answer")
	check(Underfoot.missing(Hill.new(), Underfoot.FEET) == ["floor_height_at", "opens", "blocks"], "What is missing for feet")
	check(Underfoot.missing(Floor.new(), Underfoot.WAY) == ["opens", "level", "floors"], "What is missing for a way to a point")


# Everybody who is handed a ground that lacks something says so by name, and only once. In a Godot of its own, since an error here is a fault.
func mute() -> void:
	var net := Network.new()
	net.setup({"side": "right", "lanes": []})
	# Both keep it, and it is still one ground.
	Driver.new().setup(Other.new(), Traffic.new())
	Driver.new().ground = Other.new()
	# One that lacks two things, handed to and fro.
	var traffic := Traffic.new()
	var walker := Walker.new()
	var other := Other.new()
	for i in 3:
		traffic.ground = other
		walker.ground = other
	var town := Footing.new()
	town.beyond = Other.new()
	Underfoot.grid(Ground.new())
	Wayfinder.new().setup(Hill.new(), {"cell": 0.1})
	print("SAID")
	quit()


func told() -> void:
	var said := []
	OS.execute(OS.get_executable_path(), ["--headless", "--path", ProjectSettings.globalize_path("res://"), "--quit-after", "60", "--script", get_script().resource_path, "--", "mute"], said, true)
	var lacks := {"body_clear": 3, "floor_at": 1, "floor_height_at, opens, blocks": 1, "height_at": 1, "floor_height_at, opens, level, blocks, floors": 1}
	for lack in lacks:
		check(said[0].count("does not answer %s. See underfoot.gd" % lack) == lacks[lack], "%s is not named once for each: %s" % [lack, said[0].right(600).replace("ERROR", "error")])


# Ours answer everything that they are asked for.
func ours() -> void:
	var land := Land.new()
	var road := Road.new()
	var heights := Heights.new({"cell": 1.0, "x": 0.0, "z": 0.0, "columns": 2, "rows": 2}, PackedFloat32Array([0, 0, 0, 0]))
	for row in [[Ground.new(), [Underfoot.FEET, Underfoot.WAY]], [Footing.new(), [Underfoot.FEET, Underfoot.WAY, Underfoot.WHEELS]], [land, [Underfoot.HEIGHT, Underfoot.COUNTRY]], [road, [Underfoot.HEIGHT]], [heights, [Underfoot.HEIGHT]]]:
		for needed in row[1]: check(Underfoot.missing(row[0], needed).is_empty(), "%s does not answer %s" % [row[0].get_script().resource_path, Underfoot.missing(row[0], needed)])
	land.free()
	road.free()


# The same answers from every side, on a town or a coast.
func at(folder: String) -> int:
	var town := Town.new()
	root.add_child(town)
	check(town.open(folder), folder + " does not open")
	var ground: Footing = town.footing
	var land: Land = null
	if town.plan.get("land"):
		land = Land.new()
		root.add_child(land)
		check(land.open(town.plan.land, folder), "No land in " + folder)
		land.water = 0.0
		ground.beyond = land
	var bridge := Bridge.new()
	root.add_child(bridge)
	var deck := folder.get_base_dir().path_join("bridge")
	if land and DirAccess.dir_exists_absolute(deck): check(bridge.open(deck, ground), "No bridge in " + deck)
	var box := Rect2()
	for i in town.plan.sections.size():
		var p := Vector2(town.plan.sections[i].at[0], town.plan.sections[i].at[1])
		box = Rect2(p, Vector2.ZERO) if i == 0 else box.expand(p)
	# And a way beyond it, where the map ends.
	box = box.grow(ground.size * 2.0)
	if land: box = land.frame().grow(100.0)
	var dice := RandomNumberGenerator.new()
	dice.seed = 7
	var stood := 0
	var slid := 0
	var outside := 0
	var under := 0
	for n in 3000:
		var x := dice.randf_range(box.position.x, box.end.x)
		var z := dice.randf_range(box.position.y, box.end.y)
		var here := "%s at %.2f, %.2f: " % [folder.get_file(), x, z]
		var base := ground.base(x, z)
		check(is_finite(base), here + "base() has no number")
		if land:
			check(is_finite(land.height_at(x, z)) and land.height_at(x, z) == land.heights.height_at(x, z), here + "the land and its grid differ")
			var stands := land.floor_at(x, z)
			if not land.inside(x, z): outside += 1
			check(is_nan(stands) or stands == land.height_at(x, z), here + "floor_at() is neither the ground nor NAN")
			check(land.inside(x, z) or is_nan(stands), here + "one stands where the land knows nothing")
			if land.inside(x, z): check(ground.knows(x, z), here + "the town does not know what the land knows")
		var p := Vector3(x, base, z)
		var y := ground.floor_height_at(p)
		if not is_nan(y):
			stood += 1
			# On the street itself, on a kerb, or on the land beside and below a deck.
			var near: bool = absf(y - base) <= ground.kerb + 1e-3
			check(near or (land and is_equal_approx(y, land.height_at(x, z))), here + "one stands %.2f m from any ground" % (y - base))
		check(not ground.opens(p, p, 0.18, 0.2) or not is_nan(y), here + "one gets to where nobody stands")
		# Every third beside a wall and into it.
		var change := Vector3(dice.randf_range(-0.2, 0.2), 0, dice.randf_range(-0.2, 0.2))
		if n % 3 == 0 and ground._walls:
			var wall := ground.wall(dice.randi() % (ground._walls.size() / 5))
			var out: Vector2 = (wall[1] - wall[0]).orthogonal().normalized() * (0.2 if dice.randf() < 0.5 else -0.2)
			var by: Vector2 = wall[0].lerp(wall[1], dice.randf_range(0.2, 0.8)) + out
			p = Vector3(by.x, ground.base(by.x, by.y), by.y)
			var into := (-out).rotated(dice.randf_range(-1.4, 1.4))
			change = Vector3(into.x, 0, into.y)
			here = "%s beside a wall at %.2f, %.2f: " % [folder.get_file(), by.x, by.y]
		if land and land.height_at(p.x, p.z) < ground.base(p.x, p.z) - Footing.UNDER:
			# Whoever is below a deck stays there, and whoever is on it too.
			under += 1
			var low := Vector3(p.x, land.height_at(p.x, p.z), p.z)
			var foot := ground.floor_height_at(low)
			check(is_nan(foot) or is_equal_approx(foot, low.y), here + "somebody below the bridge is lifted onto it")
			check(ground.below(low) and not ground.below(p), here + "the bridge and what is below it are taken for each other")
		var end := ground.slide(p, change, 0.18, 0.2)
		if end != p: slid += 1
		check(end == p or ground.opens(p, end, 0.18, 0.2), here + "sliding goes through something")
		check(Vector2(end.x - p.x, end.z - p.z).length() <= change.length() + 1e-4, here + "sliding is faster than walking")
		var pose := Transform3D(Basis(Vector3.UP, dice.randf() * TAU), Vector3(x, 0, z))
		var rides := ground.ride(pose, 2.8, 1.6)
		check(is_equal_approx(rides.origin.x, x) and is_equal_approx(rides.origin.z, z) and is_finite(rides.origin.y), here + "a car is moved by standing it on its wheels")
		check(absf(rides.basis.determinant() - 1.0) < 1e-3, here + "a car changes its size")
	check(stood > 300 and (slid > 100) and ((outside > 100 and under > 30) or not land), "Too few of the hard ones in %s: %d stood, %d slid, %d outside, %d on a bridge" % [folder, stood, slid, outside, under])
	bridge.free()
	town.free()
	if land: land.free()
	return 3000
