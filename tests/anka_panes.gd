extends SceneTree
## Glass in an upright window and a shop front on another street.
const Lands := preload("res://addons/anka_world/weapons/lands.gd")
const Pane := preload("res://addons/anka_world/breaking/pane.gd")
const Blow := preload("res://addons/anka_world/blow.gd")
const Chunk := preload("res://addons/anka_world/breaking/chunk.gd")
const Town := preload("res://addons/anka_world/streets/town.gd")
const Solid := preload("res://addons/anka_world/streets/solid.gd")
const Fronts := preload("res://addons/anka_world/fronts/fronts.gd")
const Ruins := preload("res://addons/anka_world/streets/ruins.gd")
var failed := false

func check(ok: bool, message: String) -> void:
	if ok: return
	push_error(message)
	failed = true

func _initialize() -> void: run.call_deferred()

func sight(pane: Pane, local: Vector3) -> Dictionary:
	var ray := PhysicsRayQueryParameters3D.create(pane.to_global(local + Vector3.BACK), pane.to_global(local + Vector3.FORWARD))
	return pane.get_world_3d().direct_space_state.intersect_ray(ray)

func run() -> void:
	for angle in [0.0, -1.1]:
		var pane := Pane.new(Vector2(2.6, 1.9), 42)
		pane.threaded = false
		pane.position = Vector3(3, 4, -2)
		pane.rotation.y = angle
		root.add_child(pane)
		await physics_frame
		var point := Vector3(-0.27, 1.1, 0)
		var world := pane.to_global(point)
		var way := -pane.global_basis.z
		check(not pane.strike(world, way, 2.0) and not pane.cracked, "Weak touch marked a pane")
		check(not pane.strike(world + Vector3.UP * 5.0, way, 500.0), "A miss broke glass")
		var hit := sight(pane, point)
		check(not hit.is_empty() and Blow.surface(hit.get("collider")) == "glass", "Intact sheet is invisible to traces")
		var then := Time.get_ticks_usec()
		var landed := Blow.land(Blow.of(world, way, 25.0, 0.3, "shot", {"on": hit.get("collider")}))
		var micro := Time.get_ticks_usec() - then
		for i in 4: await physics_frame
		check(landed.get("broke", false) and pane.cracked and not pane.shattered and pane.standing() >= 10, "First blow failed to leave a star in its frame")
		check(not sight(pane, point).is_empty(), "A cracked sheet should still block objects")
		var gaps := 0
		for i in 20:
			for j in 16:
				if sight(pane, Vector3(i * 0.12 - 1.14, j * 0.10 + 0.2, 0)).is_empty(): gaps += 1
		check(gaps == 0, "Rays passed through %d seams before release" % gaps)
		var count := pane.standing()
		check(pane.strike(world, way, 500.0), "A second blow was ignored")
		for i in 2: await physics_frame
		check(pane.shattered and pane.standing() == 0 and pane.chunks.size() == count and count <= Pane.LIMIT, "Shards and cracks must agree")
		var mass := 0.0
		var kinetic := 0.0
		var momentum := Vector3.ZERO
		for body in pane.chunks:
			mass += body.mass
			kinetic += 0.5 * body.mass * body.linear_velocity.length_squared()
			momentum += body.mass * body.linear_velocity
		check(absf(mass - 2.6 * 1.9 * 0.006 * 2500) < 0.25, "Glass lost mass")
		check(momentum.dot(way) > 10.0 and kinetic < 220.0, "Unphysical shard speeds or direction")
		print("Pane cut %d us, %d shards, %.1f kg, %.1f J" % [micro, count, mass, kinetic])
		for i in 65: await physics_frame
		check(sight(pane, point).is_empty(), "Invisible collision remained across the opening")
		pane.free()
	var limit := Chunk.most
	Chunk.most = 9
	var back := Pane.new(Vector2(1.4, 1.5), 94)
	root.add_child(back)
	await physics_frame
	back.blast(Vector3(0, 1.4, 2), 1.0, 8000.0)
	check(not back.cracked and back._late.is_empty(), "Blast ignored radius")
	back.blast(Vector3(0, 1.4, 2), 5.0, 8000.0)
	for i in 150:
		OS.delay_msec(1) # A fixed-fps headless run can outrun a worker.
		await physics_frame
		if back.shattered and back.standing() == 0: break
	check(back.shattered and back.standing() == 0, "Blast failed to shatter the sheet")
	check(Chunk.loose.size() <= 9, "Shard cap exceeded")
	back.free()
	Chunk.most = limit
	check(Chunk.loose.is_empty(), "Freed glass still consumes the debris limit")
	await row_of_windows()
	var args := OS.get_cmdline_user_args()
	for place in args.slice(1):
		await facade(args[0], place, false)
		await facade(args[0], place, true)
	if not failed: print("ANKA PANES OK")
	quit(int(failed))

# Use an unopened front. An actual ray must land on the town mesh first,
# then directly on the cracked glass, then completely through the opening.
func facade(folder: String, place: String, blast: bool) -> void:
	var town := Town.new()
	root.add_child(town)
	town.open(place)
	town.fill(Vector3.ZERO)
	var solid := Solid.new()
	root.add_child(solid)
	solid.take(town)
	var ruins := Ruins.new()
	root.add_child(ruins)
	ruins.take(town, solid)
	var fronts := Fronts.new()
	root.add_child(fronts)
	fronts.breaks = true
	check(fronts.setup(JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("fronts-styles.json"))), folder.path_join(place.get_file())), "No front styles")
	fronts.fill(Vector3.ZERO)
	ruins.fronts = fronts
	for i in 3: await physics_frame
	var done := false
	for wall in ruins._walls:
		for bay in ruins._walls[wall].many:
			var key := Vector3i(wall, bay, 0)
			var patch := ruins._place(key)
			if ruins._shut(key): continue
			for slot in fronts.seen.callv(patch).get("openings", []):
				if not slot.glass or slot.open: continue
				var centre: Vector2 = slot.rect.get_center()
				var where: Vector3 = patch[0] * Vector3(centre.x, centre.y, 0)
				var axis: Vector3 = patch[0].basis.z
				var ray := PhysicsRayQueryParameters3D.create(where + axis * 0.4, where - axis * 0.4)
				var hit := root.world_3d.direct_space_state.intersect_ray(ray)
				if hit.is_empty() or Blow.feeler(hit.collider) != ruins: continue
				if blast:
					ruins.blast(where + axis * 1.5, 3.8, 2400.0, 1)
					for i in 150:
						OS.delay_msec(1)
						await physics_frame
						if ruins.bays.has(key) and ruins.bays[key].panes.any(func(node): return node is Pane and node.shattered): break
					check(ruins.bays.size() == 1 and ruins.bays.has(key), "A distant blast opened the wrong wall")
					if ruins.bays.has(key):
						var row: Dictionary = ruins.bays[key]
						check(row.panes.any(func(node): return node is Pane and node.shattered), "A weak blast missed exposed glass")
						check(row.thing.standing() == row.parts, "A weak blast took out masonry too")
					done = true
					break
				var lands := Lands.new()
				var surfaces := []
				lands.landed.connect(func(_blow, _came, surface): surfaces.append(surface))
				hit.direction = -axis
				hit.energy = 25.0
				var came := lands.shot({}, hit)
				lands.free()
				check(surfaces == ["glass"], "A first hit on glass sounded like plaster")
				check(came.get("broke", false) and ruins.bays.has(key), "A window hit on a whole wall missed")
				for i in 150:
					OS.delay_msec(1)
					await physics_frame
					if ruins.bays.has(key) and ruins.bays[key].panes.any(func(node): return node is Pane and node.cracked): break
				await physics_frame
				hit = root.world_3d.direct_space_state.intersect_ray(ray)
				var pane = Blow.feeler(hit.get("collider"))
				check(pane is Pane and pane.cracked and not pane.shattered, "Cracked window did not replace the wall")
				if pane is Pane:
					Blow.land(Blow.of(hit.position, -axis, 500.0, 0.3, "shot", {"on": hit.collider, "shape": hit.shape}))
					for i in 70: await physics_frame
					check(pane.shattered and root.world_3d.direct_space_state.intersect_ray(ray).is_empty(), "The pane stopped a ray after shattering")
				done = true
				break
			if done: break
		if done: break
	check(done, "No suitable window in " + place.get_file())
	for node in [fronts, ruins, solid, town]: node.queue_free()
	for i in 3: await physics_frame

# Several nearby windows can be struck by a single shock wave. Delay the
# first tick until every cut is ready to exercise the main-thread budget.
func row_of_windows() -> void:
	var windows := []
	for i in 6:
		var pane := Pane.new(Vector2(1.4,1.1), 201+i)
		pane.most = 20
		pane.position = Vector3(i*2.,1.,0.)
		root.add_child(pane)
		pane.strike(pane.position + Vector3.UP * .6, Vector3.FORWARD, 500.)
		windows.append(pane)
	for attempt in 1000:
		if windows.all(func(p): return p._late and WorkerThreadPool.is_task_completed(p._late[0][0])): break
		OS.delay_msec(1)
	var last := 0
	for i in 10:
		await physics_frame
		var released := windows.filter(func(p): return p.shattered).size()
		check(released-last <= 1, "Several threaded sheets installed together")
		last = released
	check(last==6,"A window waited indefinitely for other glass")
	for pane in windows: pane.free()
