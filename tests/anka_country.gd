extends SceneTree
## Open country without a graphics device, on the two coasts and the plants that tests/country.py and tests/planting.py made in the folder that follows `--`:
## the ground is where it was measured, feet go over the bridge and not through its railing, nobody walks in the sea, and every plant stands on the ground once.

const Town := preload("res://addons/anka_world/streets/town.gd")
const Bridge := preload("res://addons/anka_world/streets/bridge.gd")
const Land := preload("res://addons/anka_world/landscape/land.gd")
const Sea := preload("res://addons/anka_world/water/sea.gd")
const Growth := preload("res://addons/anka_world/planting/growth.gd")
const Thicket := preload("res://addons/anka_world/planting/thicket.gd")
var failed := 0


func expect(ok: bool, what: String) -> void:
	if ok: return
	failed += 1
	push_error(what)


func _init() -> void:
	var work: String = OS.get_cmdline_user_args()[0]
	for shader in ["landscape/ground", "water/sea", "planting/far", "planting/leaf", "planting/stem"]:
		var look: Shader = load("res://addons/anka_world/%s.gdshader" % shader)
		expect(look.get_shader_uniform_list().size() > 3, "Unreadable shader " + shader)
	for name in ["coast_right", "coast_left"]: coast(work.path_join(name), work.path_join("planting/plants"))
	if failed == 0: print("ANKA COUNTRY OK")
	quit(1 if failed else 0)


func read(path: String) -> Dictionary: return JSON.parse_string(FileAccess.get_file_as_string(path))


func coast(folder: String, plants: String) -> void:
	var known := read(folder.path_join("known.json"))
	var town := Town.new()
	root.add_child(town)
	expect(town.open(folder.path_join("town")), "The town does not open")
	var land := Land.new()
	root.add_child(land)
	expect(land.open(town.plan.land, folder.path_join("town")), "The land does not open")
	land.water = 0.0
	town.footing.beyond = land
	land.fill(Vector3.ZERO)
	expect(land.complete() and land.pieces.size() == 16, "%d pieces of land" % land.pieces.size())
	var bridge := Bridge.new()
	root.add_child(bridge)
	expect(bridge.open(folder.path_join("bridge"), town.footing), "The bridge does not open")

	# Along the road, over the gorge, in steps as feet take them.
	var last := NAN
	var road := []
	for p in known.road: road.append(Vector2(p[0], p[1]))
	for i in road.size() - 1:
		for k in 20:
			var at: Vector2 = road[i].lerp(road[i + 1], k / 20.0)
			var y: float = town.footing.floor_height_at(Vector3(at.x, known.deck, at.y))
			expect(is_finite(y) and (is_nan(last) or absf(y - last) < 0.5), "No footing on the road at %s: %.2f after %.2f" % [at, y, last])
			last = y
	var middle: Vector2 = road[road.size() / 2]
	expect(absf(town.footing.floor_height_at(Vector3(middle.x, known.deck, middle.y)) - known.deck) < 0.5, "The deck is not where it was measured")
	expect(land.height_at(middle.x, middle.y) < known.deck - 40.0, "No gorge below the bridge")
	expect(town.footing.hit(Vector3(middle.x, known.deck, middle.y), Vector3(middle.x + 8.0, known.deck, middle.y), 0.2) >= 0, "One walks through the railing")
	expect(is_nan(land.floor_at(known.sea[0], known.sea[1])) and land.height_at(known.sea[0], known.sea[1]) < -5.0, "One walks on the bed of the sea")
	expect(is_nan(land.floor_at(9999, 0)) and not land.inside(9999, 0), "There is ground where none was measured")

	var beyond := Land.new()
	root.add_child(beyond)
	expect(beyond.open(read(folder.path_join("far.json")), folder), "The hills beyond do not open")
	expect(beyond.taken(0, 0) and not beyond.taken(1500, 1500), "The hills have no opening, or it is elsewhere")
	beyond.fill(Vector3.ZERO)
	expect(beyond.complete(), "The hills beyond are not drawn")
	beyond.free()

	var sea := Sea.new()
	root.add_child(sea)
	sea.setup(0.0, land.picture(), land.frame())
	sea.blow(7.0, Vector2(3, 4))
	sea.show_at(0.5, Vector3(100, 30, -50))
	expect(is_equal_approx(sea.clock, 0.5) and is_equal_approx(Vector2(sea.water.get_shader_parameter("swell_way")).length(), 1.0), "The sea stands still")
	sea.free()

	var growth := Growth.new()
	expect(growth.open(folder.path_join("growth.json"), land), "The plants do not open")
	expect(growth.count == known.trees, "%d trees" % growth.count)
	# The same squares side by side hold each plant once.
	var trees := 0
	var bushes := 0
	for i in range(-5, 5):
		for j in range(-5, 5):
			var part := Rect2(i * 90.0, j * 90.0, 90, 90)
			var rows := growth.trees(part)
			trees += rows.size() / Thicket.ROW
			bushes += growth.scrub(part).size() / Thicket.ROW
			for n in range(0, rows.size(), Thicket.ROW):
				expect(absf(rows[n + 2] - land.height_at(rows[n + 1], rows[n + 3])) < 0.7, "A tree floats, or is buried")
	expect(trees == known.trees and bushes == known.scrub, "%d trees and %d bushes out of %d and %d" % [trees, bushes, known.trees, known.scrub])
	var scrub := Thicket.new()
	root.add_child(scrub)
	expect(scrub.open(plants, {"far": 150.0, "mid": 50.0, "near": 15.0}), "The scrub does not open")
	scrub.take(growth, "scrub", growth.low)
	var eye := Vector3(road[-1].x, known.deck + 2.0, road[-1].y)
	scrub.fill(eye)
	var first := scrub.counts()
	expect(first.plants > 500 and first.near > 0 and first.mid > first.near, "The scrub does not grow: %s" % first)
	scrub.fill(eye)
	expect(scrub.counts() == first, "It grows twice")
	scrub.fill(eye + Vector3(5000, 0, 0))
	expect(scrub.counts().plants == 0 and scrub.counts().near == 0, "Scrub stays behind, out of sight")
	for one in [scrub, bridge, town, land]: one.free()
