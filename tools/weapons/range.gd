extends SceneTree
# A range to play on with every weapon that was built: guns, launchers, grenades and hand weapons. What they feel like can only be
# judged here.
#
#   godot --path . --script tools/weapons/range.gd -- MODELS [first weapon] [--quick]
#   godot --path . --script tools/weapons/range.gd --audio-driver Dummy --fixed-fps 60 --write-movie OUT.avi -- MODELS bolt_300wm --film
#
# MODELS is the folder that tools/weapons/build.py filled. The keys are shown on the screen. Every weapon is made ready at the start, or with
# `--quick` only when it is drawn, which stops the picture for a moment. `--film` plays by itself and ends; it
# fails if nothing is hit. `--break` does the same with the things that break,
# `--people` with people, `--cars` with cars. `--street TOWN [FRONTS]` is another place, a street whose houses break: see range_street.gd. With `--film` it plays by itself there. Steel hangs from 25 to 800 m, a wall of each surface stands
# to the left, posts to strike and things that break to the right. The land is in range_place.gd.
const Action := preload("res://addons/anka_world/weapons/action.gd")
const Aim := preload("res://addons/anka_world/weapons/aim.gd")
const Moves := preload("res://addons/anka_world/weapons/moves.gd")
const Flight := preload("res://addons/anka_world/weapons/flight.gd")
const Cases := preload("res://addons/anka_world/weapons/cases.gd")
const Flash := preload("res://addons/anka_world/weapons/flash.gd")
const Scope := preload("res://addons/anka_world/weapons/scope.gd")
const Wake := preload("res://addons/anka_world/weapons/wake.gd")
const Impact := preload("res://addons/anka_world/weapons/impact.gd")
const Report := preload("res://addons/anka_world/weapons/report.gd")
const Jolt := preload("res://addons/anka_world/weapons/jolt.gd")
const Trail := preload("res://addons/anka_world/weapons/trail.gd")
const Thrown := preload("res://addons/anka_world/weapons/thrown.gd")
const Blast := preload("res://addons/anka_world/weapons/blast.gd")
const Lands := preload("res://addons/anka_world/weapons/lands.gd")
const Burst := preload("res://addons/anka_world/weapons/burst.gd")
const Eruption := preload("res://addons/anka_world/weapons/eruption.gd")
const Blade := preload("res://addons/anka_world/weapons/blade.gd")
const Belt := preload("res://addons/anka_world/weapons/belt.gd")
const Hands := preload("res://addons/anka_world/weapons/hands.gd")
const ARMS := ["field", "denim", "gloves"]
const Bank := preload("res://addons/anka_world/audio/bank.gd")
const Place := preload("res://tools/weapons/range_place.gd")
const Street := preload("res://tools/weapons/range_street.gd")
const People := preload("res://tools/weapons/range_people.gd")
const Cars := preload("res://tools/weapons/range_cars.gd")
const SHEETS := "res://addons/anka_world/weapons/sheets/"
const WIDE := 72.0
const KINDS := ["gun", "launcher", "thrown", "blade"]
const HAND := Vector3(0.17, -0.17, -0.42) # where a thing to throw is held, from the eye
const TALL := [1.62, 1.1, 0.42] # metres of the eye: standing, kneeling, lying
const HELP := """Mouse look, W A S D walk, Shift run      Q E other weapon      1 guns   2 launchers and grenades   3 hand weapons
Guns        right button: aim      left button: fire. A bolt is worked when you let go      R reload      B selector
Scope      Shift: hold the breath      wheel: power      V: dial the distance under the cross      Up Down Left Right: turrets
Grenades  left button: pin out, let go: throw      right button: set off a charge that sticks
Blades      left button: strike, again and again: a row      F: heavy blow      right button: guard      X: fold a folding knife
C stand, kneel, lie      G other sleeves      [ ] weaker or stronger kick      T wind      M slow motion      K a car comes through, or in a street: get in and out      H this      Esc end"""

class Held:
	var kind: String # gun, launcher, thrown or blade
	var id: String
	var sheet: Dictionary
	var model: Node3D
	var twin: Node3D # the second of a pair
	var blade: RefCounted
	var sound := {}
	var belt: MultiMeshInstance3D
	var wanted := false # the player holds the button to aim
	var gripped := -1 # by which of ARMS its hold was learnt
	var shut := false # a folding knife that was folded away
	var up := 0.0 # radians a launcher is held higher, by V
	var action: RefCounted
	var aim: RefCounted
	var moves: RefCounted
	var flash: Node3D
	var brass: Node3D
	var scope: ColorRect
	var port: Node3D
	var zero := 0.0
	var spare := 200
	var moved := Transform3D.IDENTITY

var folder := ""
var guns: Array[String] = []
var gun: Held # what is in the hands
var kept := {}
var eye := Vector3(0, TALL[0], 0)
var yaw := 0.0
var pitch := 0.0
var turned := Vector2.ZERO
var stance := 0
var high: float = TALL[0] # of the eye over the feet, in a street
var held := false
var by_hand := -1.0
var camera := Camera3D.new()
var layer := CanvasLayer.new()
var words := Label.new()
var help := Label.new()
var flight := Flight.new()
var wake := Wake.new()
var impact: Node
var lands := Lands.new()
var report: Node
var ground := Place.new()
var street: Street # the ground, if it is one
var people := People.new()
var cars: Cars # not in a street
var thrown := Thrown.new()
var trail := Trail.new()
var jolt := Jolt.new()
var hands := Hands.new()
var arms := 0 # which of ARMS
var flying: Array[Dictionary] = [] # {item, sheet, seen}
var bursts: Array[Node] = []
var impact_fx := false
var eruptions: Array[Eruption] = []
var loops: Array = [] # [seconds, name, place, until]
var cooking := -1.0 # seconds since the pin was pulled
var next_one := 0.0 # seconds until the hand has another
var line := MeshInstance3D.new() # where a throw goes
var sets: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/weapons/swings.json"))
var rng := RandomNumberGenerator.new()
var last := ""
var slow := false
var filming := false
var clock := 0.0
var waits: Array = [] # [seconds, what to do]
var count := {"fired": 0, "struck": 0, "steel": 0, "bangs": 0, "pushed": 0, "broken": 0}
var ended := false
var blind := 0.0 # by a flash
var white := ColorRect.new()
var _thread: StandardMaterial3D
var _dusty := -1.0
var caught := false # the mouse
var busy := false # getting ready: nothing is played
var all_ready := false


func _initialize() -> void:
	start.call_deferred()


func start() -> void:
	var args := OS.get_cmdline_user_args()
	impact_fx = args.has("--impact-fx")
	filming = args.has("--film") or args.has("--break") or args.has("--people") or args.has("--cars")
	if args.is_empty() or not DirAccess.dir_exists_absolute(args[0]): return fail("Give the folder with the built models.")
	folder = args[0]
	for file in DirAccess.get_files_at(folder):
		var id := file.get_basename()
		if file.get_extension() != "gltf" or not FileAccess.file_exists(SHEETS + id + ".json"): continue
		var sheet: Dictionary = read(id)
		if kind_of(sheet) != "": guns.append(id)
	guns.sort_custom(func(a, b): return KINDS.find(kind_of(read(a))) < KINDS.find(kind_of(read(b))) if kind_of(read(a)) != kind_of(read(b)) else a < b)
	if guns.is_empty(): return fail("No gun in there that has a sheet.")
	var there := args.find("--street")
	if there > 0:
		if args.size() < there + 2: return fail("Give the folder of a town after --street.")
		street = Street.new()
		street.ruins.bending = impact_fx
		street.open(args[there + 1], args[there + 2] if args.size() > there + 2 and not args[there + 2].begins_with("--") else "")
		ground = street
	ground.build(root)
	if street and not street.ride.driver.drive: return fail("No street to stand in.")
	if not street: people.build(root)
	physics_frame.connect(func(): if not ended:
		if street:
			street.drive(1.0 / Engine.physics_ticks_per_second)
			return
		people.tick(1.0 / Engine.physics_ticks_per_second)
		cars.tick(1.0 / Engine.physics_ticks_per_second))
	if not street:
		cars = Cars.new()
		root.add_child(cars)
		cars.build()
	set_up()
	var first: String = args[1] if args.size() > 1 and guns.has(args[1]) else guns[0]
	root.window_input.connect(on_input)
	process_frame.connect(frame)
	all_ready = not filming and not args.has("--quick")
	if all_ready: await get_ready()
	if ended: return
	take(first)
	if street and filming: plan_street()
	elif args.has("--break") and gun.kind != "blade": plan_break()
	elif args.has("--people") and gun.kind != "blade": plan_people()
	elif args.has("--cars"): plan_cars()
	elif filming: plan()
	else: catch()


func fail(why: String) -> void:
	push_error(why)
	quit(1)


func kind_of(sheet: Dictionary) -> String:
	if sheet.has("feed"): return "gun" if sheet.get("load", {}).has("bc") else "launcher"
	return "thrown" if sheet.has("throw") else "blade" if sheet.has("blade") else ""


func read(id: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(SHEETS + id + ".json"))


func set_up() -> void:
	camera.near = 0.02
	camera.far = 4000.0
	root.add_child(camera)
	camera.make_current()
	root.add_child(wake)
	root.add_child(layer)
	white.set_anchors_preset(Control.PRESET_FULL_RECT)
	white.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(white)
	for label in [words, help]:
		label.add_theme_font_size_override("font_size", 17)
		label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
		label.add_theme_constant_override("outline_size", 5)
		label.position = Vector2(18, 12 if label == help else 150)
	help.text = HELP
	help.visible = not filming
	Impact.prepare()
	impact = Impact.new()
	root.add_child(impact)
	impact.set_process(false)
	report = Report.new()
	root.add_child(report)
	report.setup(Bank.open("res://assets/sounds/guns/sounds.json", "res://assets/sounds/guns/sounds.bin"))
	report.set_process(false) # slow motion slows the sound too
	report.air = flight.air
	report.room = 0.15
	lands.impact = impact
	lands.report = report
	if street:
		street.ruins.impact = impact
		street.ruins.report = report
		street.wrecks.impact = impact
		street.wrecks.report = report
		if impact_fx:
			var impacts := preload("res://addons/anka_world/audio/impact_kit/impacts.gd").new()
			root.add_child(impacts)
			street.ride.driver.crashed.connect(func(hit):
				var point: Vector3 = hit.at + Vector3.UP * street.ride.car.global_position.y
				impacts.crash(hit.merged({"at": point}, true))
				if hit.closing < 3.: return
				var fx := Eruption.new()
				root.add_child(fx)
				fx.floor_y = street.ride.car.global_position.y
				fx.crash(point, street.ride.driver.velocity(), clampf(hit.energy / 91000., .1, 1.))
				eruptions.append(fx))
	lands.walls = ground.BREAKS
	root.add_child(lands)
	lands.landed.connect(on_landed)
	flight.struck.connect(on_struck)
	for thing in ground.things: thing.broke.connect(lands.broke)
	root.add_child(trail)
	root.add_child(hands)
	hands.wear("res://assets/hands/" + ARMS[arms])
	hands.carries = false # `hold_thrown` moves a grenade
	thrown.went_off.connect(on_bang)
	thrown.lost.connect(func(item): forget(item))
	thrown.bounced.connect(func(_item, at, speed): if speed > 0.8: report.at("grenade_bounce", at))
	thrown.stuck.connect(func(_item, hit): report.at("grenade_bounce", hit.position))
	Burst.prepare()
	if impact_fx: Eruption.prepare()
	line.mesh = ImmediateMesh.new()
	line.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(line)


# --- what is in the hands

func take(id: String) -> void:
	if gun:
		# Lets go of everything first: a gun put away while firing would go on by itself.
		if gun.action: gun.action.release()
		if gun.aim:
			gun.wanted = false
			gun.aim.aiming = false
			gun.aim.steady = false
		if gun.blade:
			var fresh := Blade.new(gun.sheet, sets) # a blow that was begun does not go on when it is drawn again
			swap(gun, fresh)
		for m in [gun.model, gun.twin]: if m: m.hide()
		if gun.scope: gun.scope.hide()
	cooking = -1.0
	line.mesh.clear_surfaces()
	if not kept.has(id):
		var g := made(id)
		if not g: return
		kept[id] = g
	gun = kept[id]
	gun.model.visible = true
	if gun.twin: gun.twin.show()
	grip(gun)
	hands.take(gun.model)
	if gun.aim: gun.aim.ready = 0.0
	if folds():
		gun.moves.open = 1.0 # comes out of the pocket folded
		gun.shut = true
		unfold(true)
	held = false
	by_hand = -1.0
	for label in [words, help]:
		if label.get_parent(): layer.remove_child(label)
		layer.add_child(label) # over the eyepiece


func swap(g: Held, blade: RefCounted) -> void:
	if g.blade: for s: Signal in [g.blade.swung, g.blade.struck]: for c in s.get_connections(): s.disconnect(c.callable)
	g.blade = blade
	blade.swung.connect(func(_speed, _hand): report.near(g.sound.get("air", "")))
	blade.struck.connect(on_cut)
	blade.began.connect(func(_kind, _index): lands.swing())


func folds() -> bool:
	return gun.kind == "blade" and gun.sheet.get("moves", {}).has("parts")


func unfold(out: bool) -> void:
	if not folds() or gun.shut != out: return
	gun.shut = not out
	gun.moves.flip(out)
	report.near("hammer_click")


func made(id: String) -> Held:
	var g := Held.new()
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(folder.path_join(id + ".gltf"), state) != OK:
		fail("Cannot read " + id)
		return null
	g.id = id
	g.sheet = read(id)
	g.kind = kind_of(g.sheet)
	g.model = doc.generate_scene(state)
	root.add_child(g.model)
	dress(g.model)
	g.moves = Moves.new(g.model, g.sheet.get("moves", {}))
	for scabbard in g.model.find_children("Scabbard", "", true, false): scabbard.hide()
	if g.kind == "blade":
		g.sound = g.sheet.get("sounds", {})
		swap(g, Blade.new(g.sheet, sets))
		if g.sheet.set == "twin":
			g.twin = g.model.duplicate()
			root.add_child(g.twin)
		return g
	if g.kind == "thrown":
		g.spare = 40
		return g
	g.action = Action.new(g.sheet)
	g.aim = Aim.new(g.sheet, g.model)
	var quiet: bool = g.sheet.get("load", {}).get("gas", 1.75) == 0.0
	var muzzle := g.model.find_child("SuppressedMuzzle" if quiet else "Muzzle", true, false) as Node3D
	if not muzzle: muzzle = g.model.find_child("Muzzle", true, false) as Node3D
	var can := g.model.find_child("Suppressor", true, false) as Node3D
	if can and not quiet: can.hide()
	g.flash = Flash.new(g.sheet.get("flash", [0.16, 0.6])[0], g.sheet.get("flash", [0.16, 0.6])[1])
	muzzle.add_child(g.flash)
	g.port = g.model.find_child("Ejection", true, false) as Node3D
	g.brass = Cases.new(g.sheet.get("case", [[0, 0.005], [0.02, 0.005]]), 60, 1, g.sheet.get("hull", {}))
	root.add_child(g.brass)
	if g.sheet.get("moves", {}).has("eject"): g.brass.away = Vector3(g.sheet.moves.eject[0], g.sheet.moves.eject[1], g.sheet.moves.eject[2])
	if g.sheet.has("scope"):
		g.scope = Scope.new(g.sheet.scope)
		layer.add_child(g.scope)
		g.scope.clicked.connect(func(_t, _m): report.near("scope_click"))
	if g.kind == "gun":
		g.zero = flight.zero(g.sheet.load, g.sheet.body.zero, g.sheet.body.sight)
		report.prepare(g.sheet)
	else: g.spare = 20
	g.action.fired.connect(on_fired if g.kind == "gun" else on_launched)
	g.action.ejected.connect(func(_live): if g.port and not g.sheet.feed.get("caseless", false): g.brass.throw(g.port.global_transform))
	g.action.spare.connect(func(n): g.spare += n)
	g.brass.landed.connect(func(at, speed): if speed > 1.0: report.at("case_fall", at))
	if g.sheet.has("belt"):
		g.belt = Belt.new(g.action, g.sheet)
		g.model.add_child(g.belt)
		root.add_child(g.belt.links)
		g.belt.links.landed.connect(func(at, speed): if speed > 1.0: report.at("case_fall", at))
	g.aim.held.connect(func(): report.near("breath_in"))
	g.aim.let_go.connect(func(_spent): report.near("breath_out"))
	g.action.fed.connect(func(): if not g.sheet.feed.get("self_loading", false): report.near("bolt_close"))
	g.action.loaded.connect(func(_n): report.near("magazine_in"))
	return g


func dress(model: Node3D) -> void:
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for i in part.mesh.get_surface_count():
			var surface := part.mesh.surface_get_material(i) as BaseMaterial3D
			surface.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
			for slot in [BaseMaterial3D.TEXTURE_ALBEDO, BaseMaterial3D.TEXTURE_NORMAL, BaseMaterial3D.TEXTURE_ROUGHNESS,
					BaseMaterial3D.TEXTURE_METALLIC, BaseMaterial3D.TEXTURE_AMBIENT_OCCLUSION]:
				var picture := surface.get_texture(slot)
				if not picture or picture.get_image().has_mipmaps(): continue
				var image := picture.get_image()
				image.generate_mipmaps(slot == BaseMaterial3D.TEXTURE_NORMAL)
				surface.set_texture(slot, ImageTexture.create_from_image(image))
			if surface.resource_name != "Glass": continue
			var lens := ShaderMaterial.new()
			lens.shader = preload("res://addons/anka_world/weapons/dot.gdshader")
			part.set_surface_override_material(i, lens)


func head() -> Transform3D:
	return Transform3D(Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, pitch), eye)


# --- what happens

func on_fired() -> void:
	count.fired += 1
	var at: Transform3D = head() * gun.aim.gun()
	var way: Vector3 = gun.scope.bore(at.basis, gun.zero) if gun.scope else (-at.basis.z).rotated(at.basis.x, gun.zero)
	var from: Vector3 = at * (gun.aim.points.Eye - Vector3(0, gun.sheet.body.sight, 0))
	var shots := flight.volley(from, way, gun.sheet.load, gun.sheet.body.group, rng)
	if shots.size() == 1 and gun.scope: wake.follow(shots[0])
	report.shot(gun.sheet, from, way, true)
	gun.flash.fire()
	gun.aim.fire(rng.randf_range(-0.6, 0.6))


func on_launched() -> void:
	count.fired += 1
	var at: Transform3D = head() * gun.aim.gun()
	var way := (-at.basis.z).rotated(at.basis.x, gun.up)
	var shown := gun.model.find_child("Round", true, false) as Node3D
	var muzzle: Node3D = gun.flash.get_parent()
	# From the bore under the eye, and never from behind a wall.
	send(gun.sheet, Transform3D(at.basis, muzzle.global_position), way, shown)
	report.shot({"sound": gun.sheet.get("shot", gun.sheet.sound), "load": gun.sheet.get("load", {})}, muzzle.global_position, way, true)
	gun.flash.fire()
	if gun.sheet.has("load"): gun.aim.fire(rng.randf_range(-0.6, 0.6))
	else: jolt.knock(30.0, Vector3(0, 0, 1)) # a rocket hardly pushes, but it is loud and near
	var vent := gun.model.find_child("Vent", true, false) as Node3D
	if vent and gun.sheet.has("behind"): show_burst(gun.sheet.behind, vent.global_transform * Vector3(0, 0, gun.sheet.behind.get("away", 0.0)), Vector3.ZERO)


# Something flies: a grenade out of the hand, a round out of a tube.
func send(sheet: Dictionary, from: Transform3D, way: Vector3, shown: Node3D) -> void:
	var item: Dictionary = thrown.throw(from, way, sheet.throw, [], Vector3.ZERO, eye)
	var seen: Node3D
	if shown:
		seen = shown.duplicate()
		seen.visible = true
		for name in ["Pin", "Lever", "Scabbard"]:
			var part := seen.find_child(name, true, false) as Node3D
			if part: part.hide()
	else:
		seen = MeshInstance3D.new()
		seen.mesh = CapsuleMesh.new()
		seen.mesh.radius = sheet.throw.radius
		seen.mesh.height = sheet.throw.radius * 5.0
	root.add_child(seen)
	flying.append({"item": item, "sheet": sheet, "seen": seen})
	if sheet.has("trail"): trail.follow(item, sheet.trail, sheet.throw)


func forget(item: Dictionary) -> void:
	for f in flying.duplicate():
		if f.item != item: continue
		f.seen.queue_free()
		flying.erase(f)


func show_burst(settings: Dictionary, at: Vector3, normal: Vector3, explosion := false) -> void:
	if impact_fx and explosion and settings.has("fireball"):
		var fx := Eruption.new()
		fx.wind = flight.wind
		fx.fireball = settings.fireball
		if street:
			var y: float = street.town.footing.floor_height_at(at)
			fx.floor_y = y if is_finite(y) else at.y
		root.add_child(fx)
		fx.go(at, normal, count.bangs + 561)
		eruptions.append(fx)
		# Retain the original dust, smoke and veil. Never alter the shared sheet.
		settings = settings.duplicate()
		settings.erase("fireball")
	var burst := Burst.new(settings)
	burst.keep = true # let go of in `frame`
	burst.wind = flight.wind
	if impact_fx: burst.walls = 1 | ground.BREAKS
	root.add_child(burst)
	burst.go(at, normal)
	burst.set_process(false)
	bursts.append(burst)


func on_bang(item: Dictionary, at: Vector3, normal: Vector3) -> void:
	var sheet := {}
	for f in flying: if f.item == item: sheet = f.sheet
	if sheet.is_empty(): return
	count.bangs += 1
	show_burst(sheet.burst, at, normal, sheet.has("breaks"))
	report.at(sheet.sound, at)
	if sheet.has("loop"): loops.append([clock, sheet.loop, at, clock + sheet.burst.smoke.pour])
	var far := camera.global_position.distance_to(at)
	var flash: bool = sheet.blast.has("behind")
	last = "%s went off %.0f m away" % [sheet.get("title", "It").split(",")[0], far]
	jolt.blast(far, sheet.blast.radius * (0.4 if flash else 1.0))
	var space := root.world_3d.direct_space_state
	if flash:
		blind = maxf(blind, Blast.dazzle(space, at, camera.global_transform, sheet.blast))
		return
	var before: Array = ground.things.map(func(thing): return thing.bits.size())
	lands.bang(sheet, at, normal)
	for i in before.size():
		var thing: Node = ground.things[i]
		if thing.bits.size() != before[i] or not thing._late.is_empty() or not thing._blows.is_empty(): count.broken += 1


# Every blow, whoever gave it.
func on_landed(blow: Dictionary, came: Dictionary, _surface: String) -> void:
	if came.get("broke", false): count.broken += 1
	if came.has("part"): people.counts.hit += 1
	if blow.kind == "blast" and not came.has("part"): count.pushed += 1


func on_struck(shot: Dictionary, hit: Dictionary) -> void:
	count.struck += 1
	lands.shot(shot, hit)
	last = "%s at %.0f m after %.2f s" % [Lands.Blow.surface(hit.collider, hit.shape), hit.distance, hit.time]
	var plate := ground.plate(hit.collider)
	if plate.is_empty(): return
	count.steel += 1
	last = "STEEL at %d m after %.2f s, %.0f cm from the middle" % [plate.far, hit.time, 100.0 * hit.position.distance_to(plate.body.global_position)]


func on_cut(hit: Dictionary) -> void:
	count.struck += 1
	var surface := Lands.Blow.surface(hit.collider, hit.get("shape", -1))
	lands.cut(hit)
	report.near(gun.sound.get("hit", "") if surface != "metal" or gun.sound.get("hit") == "club_hit" else "blade_hit_metal")
	jolt.blow(hit.energy, head().basis.inverse() * hit.direction)
	last = "%s, %s, %.0f J at %.0f m/s" % [surface, hit.kind, hit.energy, hit.speed]
	# Wood and steel stop a weapon, a stuffed man lets it through.
	if surface != "cloth_body": gun.blade.stop()


# --- what the player does

func trigger(on: bool) -> void:
	if street and street.ride.seated: return
	held = on
	match gun.kind:
		"blade": if on:
			unfold(true)
			gun.blade.attack()
		"thrown":
			if on and gun.spare > 0 and cooking < 0.0 and next_one <= 0.0: cooking = 0.0
			elif not on and cooking >= 0.0: let_fly()
		_:
			if on: gun.action.trigger()
			else:
				gun.action.release()
				if gun.action.chamber == Action.Chamber.CASE and not gun.sheet.feed.get("self_loading", false): by_hand = 0.22


func second(on: bool) -> void:
	match gun.kind:
		"blade":
			if on: unfold(true)
			gun.blade.guard(on)
		"thrown": if on: for f in flying.duplicate(): if f.item.state == "stuck": thrown.set_off(f.item)
		_: gun.wanted = on


func let_fly() -> void:
	# As long as the pin is out it burns only when the lever is gone, so nothing goes off in the hand.
	cooking = -1.0
	line.mesh.clear_surfaces()
	count.fired += 1
	gun.spare -= 1
	next_one = 0.7
	var h := head()
	report.near("whoosh_light")
	send(gun.sheet, Transform3D(h.basis, h * HAND), aim_of_throw(), gun.model)


func aim_of_throw() -> Vector3:
	var h := head()
	return (h * Vector3(0, 0, -20.0) - h * HAND).normalized()


func catch() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	caught = true


func on_input(event: InputEvent) -> void:
	if busy and event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE: leave()
	if filming or ended or busy: return
	if event is InputEventMouseMotion and caught:
		# As fast on the picture whatever the power.
		turned += Vector2(event.relative.x, -event.relative.y) * 0.0022 * tan(deg_to_rad(camera.fov) / 2.0) / tan(deg_to_rad(WIDE) / 2.0)
	elif event is InputEventMouseButton:
		if not caught:
			catch()
			return
		match event.button_index:
			MOUSE_BUTTON_LEFT: trigger(event.pressed)
			MOUSE_BUTTON_RIGHT: second(event.pressed)
			MOUSE_BUTTON_WHEEL_UP: if gun.scope and event.pressed: gun.scope.zoom(1)
			MOUSE_BUTTON_WHEEL_DOWN: if gun.scope and event.pressed: gun.scope.zoom(-1)
	elif event is InputEventKey and event.pressed:
		if gun.scope:
			match event.keycode:
				KEY_UP: gun.scope.dial(1)
				KEY_DOWN: gun.scope.dial(-1)
				KEY_RIGHT: gun.scope.dial(0, 1)
				KEY_LEFT: gun.scope.dial(0, -1)
		if event.echo: return
		match event.keycode:
			KEY_R: reload()
			KEY_B: if gun.action: gun.action.mode = (gun.action.mode + 1) % gun.sheet.feed.get("modes", [1]).size()
			KEY_C: stance = (stance + 1) % 3
			KEY_E: take(guns[(guns.find(gun.id) + 1) % guns.size()])
			KEY_Q: take(guns[posmod(guns.find(gun.id) - 1, guns.size())])
			KEY_1: take_kind(["gun"])
			KEY_2: take_kind(["launcher", "thrown"])
			KEY_3: take_kind(["blade"])
			KEY_F: if gun.blade:
				unfold(true)
				gun.blade.attack("heavy")
			KEY_X: if gun.blade and gun.blade.doing == "": unfold(gun.shut) # not in the middle of a blow
			KEY_V: range_it()
			KEY_BRACKETLEFT: if gun.aim: gun.aim.feel = maxf(gun.aim.feel - 0.2, 0.0)
			KEY_BRACKETRIGHT: if gun.aim: gun.aim.feel += 0.2
			KEY_G:
				arms = (arms + 1) % ARMS.size()
				dress_arms()
			KEY_T: flight.wind = Vector3.ZERO if flight.wind.x else Vector3(4, 0, 0)
			KEY_M: slow = not slow
			KEY_K:
				if street: street.seat(camera)
				else: cars.send()
			KEY_H: help.visible = not help.visible
			KEY_ESCAPE: leave()


# Other arms forget what they learnt, so every weapon that was out is learnt again.
func dress_arms() -> void:
	# Nobody hears a button that is let go meanwhile. A grenade stays in the hand.
	cooking = -1.0
	line.mesh.clear_surfaces()
	if gun.kind != "thrown": trigger(false)
	second(false)
	hands.wear("res://assets/hands/" + ARMS[arms])
	if all_ready: await get_ready()
	if ended: return
	grip(gun)
	hands.take(gun.model)


# How a weapon is held is worked out once for each pair of arms, with every part at rest and a knife open.
func grip(g: Held) -> void:
	if g.gripped == arms: return
	var open: Variant = g.moves.open
	g.moves.open = 0.0 if g.kind == "blade" else false
	g.moves.pose("", 0.0)
	var thing: Object = hands.learn(g.model, g.sheet, g.id, g.twin)
	if g.aim: g.aim.hip.z = Aim.new(g.sheet, g.model).hip.z + thing.nearer # as near as both arms can reach
	g.moves.open = open
	g.gripped = arms


# Everything is brought and learnt before one plays, or each weapon would stop the picture for a moment when it is first drawn.
func get_ready() -> void:
	busy = true
	for i in guns.size():
		words.text = "Getting ready: %d of %d" % [i + 1, guns.size()]
		await process_frame
		if ended: return
		if not kept.has(guns[i]):
			var g := made(guns[i])
			if not g: return
			kept[guns[i]] = g
			for m in [g.model, g.twin]: if m: m.hide()
		grip(kept[guns[i]])
	busy = false


# The next weapon of these kinds.
func take_kind(kinds: Array) -> void:
	var here := guns.find(gun.id)
	for i in guns.size():
		var id := guns[(here + 1 + i) % guns.size()]
		if kind_of(read(id)) in kinds: return take(id)


func reload() -> void:
	if not gun.action: return
	var busy: bool = gun.action.doing == "reload"
	gun.spare = gun.action.reload(gun.spare)
	if gun.action.doing == "reload" and not busy: report.near("magazine_out")


# How far it is to what lies under the middle.
func distance() -> float:
	var h := camera.global_transform # and not the head: the cross wanders
	var ray := PhysicsRayQueryParameters3D.create(h.origin, h.origin - h.basis.z * 1500.0)
	var hit := root.world_3d.direct_space_state.intersect_ray(ray)
	return h.origin.distance_to(hit.position) if hit else 0.0


# Sets the sight, or how high a launcher is held, for what lies under the cross.
func range_it() -> void:
	var far := distance()
	if far < 10.0: return
	if gun.scope:
		var want: Vector2i = Scope.clicks_for(flight, gun.sheet, far, flight.wind.x, gun.scope.click)
		gun.scope.dial(want.x - roundi(gun.scope.up / gun.scope.click), want.y - roundi(gun.scope.right / gun.scope.click))
	elif gun.kind == "launcher":
		gun.up = 0.0
		for i in 8:
			var way := Vector3(0, sin(gun.up), -cos(gun.up))
			var path := thrown.path(Transform3D.IDENTITY, way, gun.sheet.throw, 6.0)
			var j := 1
			while j < path.size() - 1 and path[j].z > -far: j += 1
			if path[j].z > -far: break # it does not reach
			var there: float = path[j - 1].lerp(path[j], (-far - path[j - 1].z) / (path[j].z - path[j - 1].z)).y
			gun.up = clampf(gun.up - there / far, -0.2, 0.75)


# --- every frame

func frame() -> void:
	if ended or busy or not gun: return
	var dt := minf(root.get_process_delta_time(), 0.1) * (0.2 if slow else 1.0)
	clock += dt
	while waits.size() and clock >= waits[0][0]: waits.pop_front()[1].call()
	if ended: return
	var speed := move(dt)
	var h := head()
	match gun.kind:
		"blade": hold_blade(dt, h)
		"thrown": hold_thrown(dt, h)
		_: hold_gun(dt, speed)
	if street and street.ride.seated:
		camera.global_transform = street.ride.eye(dt, 0.0, pitch)
		gun.model.visible = false
		if gun.twin: gun.twin.visible = false
		hands.visible = false
		line.visible = false
	jolt.tick(dt)
	if jolt.busy(): camera.global_transform = camera.global_transform * jolt.view()
	var space := root.world_3d.direct_space_state
	flight.tick(dt, space)
	thrown.tick(dt, space)
	for f in flying.duplicate():
		f.seen.global_transform = f.item.place
		if f.item.state == "gone": forget(f.item)
	trail.wind = flight.wind
	trail.tick(dt)
	step_bursts(dt)
	for l in loops.duplicate():
		if clock >= l[3]: loops.erase(l)
		elif clock >= l[0]:
			report.at(l[1], l[2])
			l[0] += 3.8
	for g: Held in kept.values():
		if g.brass: g.brass.tick(dt, space)
		if g.belt: g.belt.tick(dt, space)
	wake.tick(dt, camera, flight.wind)
	report.listen(camera.global_transform)
	report.tick(dt)
	impact.wind = flight.wind
	impact.tick(dt)
	ground.tick(dt)
	blind = maxf(blind - dt * 0.22, 0.0)
	white.color = Color(1, 1, 1, smoothstep(0.0, 0.7, blind))
	white.visible = blind > 0.0
	if not filming: tell()


func step_bursts(dt: float) -> void:
	for fx in eruptions.duplicate():
		fx.tick(dt)
		if fx.finished:
			eruptions.erase(fx)
			fx.queue_free()
	for burst in bursts.duplicate():
		if burst.has_meta("drawn"): burst.tick(dt)
		else: burst.set_meta("drawn", true) # its first frame holds the flash
		if burst.visible: continue
		bursts.erase(burst)
		burst.queue_free()


# The feet and the look. Returns how fast one goes.
func move(dt: float) -> float:
	var walk := Vector2.ZERO
	var run := false
	if not filming:
		walk = Vector2(float(Input.is_key_pressed(KEY_D)) - float(Input.is_key_pressed(KEY_A)), float(Input.is_key_pressed(KEY_W)) - float(Input.is_key_pressed(KEY_S)))
		var shift := Input.is_key_pressed(KEY_SHIFT)
		var aiming: bool = gun.aim != null and gun.aim.aiming
		run = shift and not aiming and stance == 0
		if gun.aim: gun.aim.steady = shift and aiming
	var speed: float = [4.5 if run else 1.5, 1.0, 0.4][stance] * walk.limit_length().length()
	if street:
		yaw -= turned.x
		pitch = clampf(pitch + turned.y, -1.4, 1.4)
		high = lerpf(high, TALL[stance], 1.0 - exp(-dt * 9.0))
		if not street.ride.seated: street.walk(dt, walk, yaw, speed / maxf(walk.limit_length().length(), 0.01))
		eye = street.walker.body + Vector3.UP * (high - street.walker.rise)
		return 0.0 if street.ride.seated else speed
	var step := Basis(Vector3.UP, yaw) * Vector3(walk.x, 0, -walk.y).limit_length() * speed * dt
	eye.x = clampf(eye.x + step.x, -28.0, 28.0)
	eye.z = clampf(eye.z + step.z, -9.0, 3.0)
	for post in ground.posts: # round the posts, never into them
		var off := Vector2(eye.x - post.position.x, eye.z - post.position.z)
		if off.length() < 0.5:
			off = off.normalized() * 0.5 if off.length() > 0.01 else Vector2(0, 0.5)
			eye.x = post.position.x + off.x
			eye.z = post.position.z + off.y
	eye.y = lerpf(eye.y, TALL[stance], 1.0 - exp(-dt * 9.0))
	yaw -= turned.x
	pitch = clampf(pitch + turned.y, -1.4, 1.4)
	return speed


func hold_gun(dt: float, speed: float) -> void:
	var a := gun.action
	if by_hand >= 0.0:
		by_hand -= dt
		if by_hand < 0.0 and a.work():
			report.near("bolt_open")
			gun.aim.nudge(Vector2(0.35, -0.25)) # the hand on the bolt moves the gun
	a.tick(dt)
	gun.aim.aiming = gun.wanted and a.doing != "reload" # one looks at the gun while loading it, and not through a scope
	gun.aim.speed = speed
	gun.aim.stance = stance
	gun.aim.tick(dt, turned)
	turned = Vector2.ZERO
	var by: Vector2 = gun.aim.moved()
	yaw -= by.x
	pitch += by.y
	gun.moves.follow(a, held)
	var h := head()
	gun.model.global_transform = h * gun.aim.gun() * hands.present(dt, a)
	var share := 0.0
	if gun.scope:
		gun.scope.look(camera, gun.aim, WIDE, dt)
		share = gun.scope.shown
	else: camera.fov = gun.aim.field(WIDE, 50.0)
	gun.model.visible = share < 0.5
	hands.eager = gun.aim.aiming
	hands.tick(dt, h, a, held)
	hands.visible = share < 0.5
	camera.global_transform = h * gun.aim.through(share)


func hold_thrown(dt: float, h: Transform3D) -> void:
	turned = Vector2.ZERO
	camera.fov = WIDE
	camera.global_transform = h
	var pin := gun.model.find_child("Pin", true, false) as Node3D
	if pin: pin.visible = cooking < 0.25
	next_one = maxf(next_one - dt, 0.0)
	gun.model.visible = gun.spare > 0 and next_one < 0.3
	line.mesh.clear_surfaces()
	var back := 0.0
	if cooking >= 0.0:
		cooking += dt
		back = smoothstep(0.1, 0.45, cooking)
		var path := thrown.path(Transform3D(h.basis, h * HAND), aim_of_throw(), gun.sheet.throw, 2.5, root.world_3d.direct_space_state, [], Vector3.ZERO, eye)
		if path.size() > 6:
			line.mesh.surface_begin(Mesh.PRIMITIVE_LINE_STRIP, thread())
			for p in path: line.mesh.surface_add_vertex(p)
			line.mesh.surface_end()
	var rises := Vector3(0, -0.3, 0.1) * smoothstep(0.0, 0.3, next_one)
	gun.model.global_transform = h * Transform3D(Basis(Vector3.UP, 0.5) * Basis(Vector3.RIGHT, 0.15 + 0.6 * back), HAND + Vector3(0.09, 0.1, 0.34) * back + rises)
	hands.visible = true
	hands.tick(dt, h)


func thread() -> StandardMaterial3D:
	if not _thread:
		_thread = StandardMaterial3D.new()
		_thread.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_thread.albedo_color = Color(1, 0.95, 0.7, 0.55)
		_thread.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	return _thread


func hold_blade(dt: float, h: Transform3D) -> void:
	turned = Vector2.ZERO
	camera.fov = WIDE
	camera.global_transform = h
	var part := jolt.slow(dt)
	gun.blade.tick(part, h, root.world_3d.direct_space_state)
	if folds():
		gun.moves.tick(dt)
		gun.moves.pose("", 0.0)
	gun.model.global_transform = h * gun.blade.pose()
	if gun.twin: gun.twin.global_transform = h * gun.blade.pose(1)
	hands.visible = true
	hands.tick(part, h)


func tell() -> void:
	var text := gun.id + "   "
	if gun.action:
		var a := gun.action
		var modes: Array = gun.sheet.feed.get("modes", [1])
		text += "%d + %d   %s   " % [a.count(), gun.spare, {0: "automatic", 1: "single"}.get(int(modes[a.mode]), "burst")]
	elif gun.kind == "thrown": text += "%d left   " % gun.spare
	text += ["standing", "kneeling", "lying"][stance]
	text += "\n%.0f m under the cross   wind %.0f m/s" % [distance(), flight.wind.x]
	if gun.aim: text += "   kick %.1f   breath %d%%" % [gun.aim.feel, gun.aim.air * 100.0]
	if gun.scope: text += "\n%.0fx   up %.1f   right %.1f mil" % [gun.scope.power, gun.scope.up, gun.scope.right]
	words.text = text + "\n" + last
	words.position.y = 190.0 if help.visible else 12.0


# --- by itself

func aim_at(to: Vector3) -> void:
	to -= eye
	yaw = atan2(-to.x, -to.z)
	pitch = asin(to.normalized().y)


func plan() -> void:
	match gun.kind:
		"blade": plan_blade()
		"thrown": plan_throw()
		"launcher": plan_launch()
		_: plan_shots()


# What is thrown by hand is laid down beside its goal and set off there: nobody is meant to find out here how well this script throws.
func lay(at: Vector3) -> void:
	send(gun.sheet, Transform3D(Basis.IDENTITY, at), Vector3.DOWN, gun.model)
	var item: Dictionary = flying[-1].item
	item.velocity = Vector3.ZERO
	waits.push_front([clock + 0.5, func(): thrown.set_off(item)])


# `--break`: up to the things that break, one shot at each, and says which gave way. Glass and plaster break for whatever hits hard, a
# wall, a slab and a crate only for some. Launchers must break the wall and a crate.
func plan_break() -> void:
	var bangs: bool = gun.sheet.has("blast")
	eye = Vector3(9.0, TALL[0], 9.0) if bangs else Vector3(17.0, TALL[0], -2.5)
	var named := {}
	for thing in ground.things: if not thing.lies: named[thing.material] = thing
	var goals := [[named.glass, Vector3(0.1, 0.05, 0)], [named.plaster, Vector3(0, 1.2, 0)], [named.concrete, Vector3(0.1, 0.9, 0)], [named.brick, Vector3(0.2, 1.1, 0)], [ground.things[0], Vector3.ZERO]]
	if bangs: goals = [goals[3], goals[4]]
	var gave := func(goal: Array) -> bool: return goal[0].bits.size() > goal[0].parts.size() or goal[0].chunks.size() > 1
	var t := 0.6
	waits.append([t, func(): if goals.any(gave): end("Something broke by itself.", false)])
	for goal in goals:
		if gun.kind == "thrown":
			waits.append([t, func(): lay(goal[0].global_transform * goal[1] + Vector3(0, -0.4, 1.2))])
			t += 4.0
			continue
		waits.append([t, func():
			aim_at(goal[0].global_transform * goal[1])
			gun.wanted = true])
		if bangs: waits.append([t + 0.7, func(): range_it()])
		waits.append([t + 1.0, func(): trigger(true)])
		waits.append([t + 1.9, func(): trigger(false)])
		waits.append([t + 2.4, func(): if gun.action.count() < 2: reload()])
		t += 7.5
	waits.append([t, func():
		print("broken: ", ", ".join(goals.filter(gave).map(func(goal): return goal[0].material)))
		# What reaches a few metres only, such as a stun gun, must leave all of it whole.
		var short: bool = gun.sheet.load.get("reach", INF) < 6.0 if gun.sheet.has("load") else not gun.sheet.has("breaks")
		end("Not what should break.", not goals.any(gave) if short else goals.slice(0, 2).all(gave))])


# `--people`: a leg, a belly and a head, or one bang between them, and says what it did.
func plan_people() -> void:
	var bangs: bool = gun.sheet.has("blast")
	eye = Vector3(6.0, TALL[0], 2.9 if bangs else 0.0) # a launched grenade arms after 14 m, so it is meant for one farther back
	var t := 0.8
	var spins: bool = not bangs and gun.sheet.feed.has("spin_up")
	for goal in ([[2, "LeftFoot"]] if bangs else [[0, "LeftLowerLeg"], [1, "Spine"], [2, "Head"]]):
		var body: Node = people.all[goal[0]]
		if gun.kind == "thrown":
			waits.append([t, func(): lay(body.who.global_position + Vector3(0, 0.3, 3.0))])
			t += 6.0
			continue
		waits.append([t, func():
			aim_at(body.skeleton.global_transform * body.skeleton.get_bone_global_pose(body.skeleton.find_bone(goal[1])).origin + (Vector3.UP * 0.1 if goal[1] == "Head" else Vector3.ZERO))
			gun.wanted = true])
		if bangs: waits.append([t + 0.7, func(): range_it()])
		waits.append([t + 1.0, func(): trigger(true)])
		waits.append([t + (1.9 if spins else 1.1), func(): trigger(false)])
		waits.append([t + 1.6, func(): if gun.action.count() < 2: reload()])
		t += 7.5
	waits.append([t, func():
		print("people: ", people.counts, " ", people.all.map(func(body): return [body.state, body.limp]))
		# What reaches a few metres only must leave them alone.
		var short: bool = gun.sheet.load.get("reach", INF) < 6.0 if gun.sheet.has("load") else not gun.sheet.has("breaks")
		end("Not what should happen to them.", people.counts.hit == 0 if short else people.counts.hit >= (1 if bangs else 3) and people.counts.died + people.counts.fell >= 1)])


# `--cars`: at the one that stands there, and then one through the people, the wall, the crates and into concrete.
func plan_cars() -> void:
	waits.append([0.5, func():
		aim_at(cars.stands.global_position + Vector3.UP * 0.7)
		if gun.kind == "thrown": lay(cars.stands.global_position + Vector3(0, 0.3, 3.0))
		else: trigger(true)])
	waits.append([1.2, func(): if gun.kind != "thrown": trigger(false)])
	for i in 4: waits.append([2.0 + i * 5.5, func(): cars.send()])
	waits.append([25.0, func():
		print("cars: ", cars.told, "  people: ", people.counts)
		end("Not what a car should do.", not cars.told.shot.is_empty() and cars.told.crush > 0.35 and cars.told.stopped > 0 and cars.told.broken and cars.told.hit >= 2 and cars.told.broke >= 2 and people.counts.died + people.counts.fell >= 2 and not people.all.any(func(body): return body.skeleton.global_position.length() > 200.0))])


func plan_shots() -> void:
	stance = 2
	eye.y = TALL[2]
	var scoped := gun.scope != null
	var goals := ([6, 4] if gun.sheet.body.group <= 2.0 else [3, 2] if gun.sheet.body.group <= 4.0 else [2, 1]) if scoped else ([1, 0] if gun.sheet.feed.rounds > 1 and not gun.sheet.load.has("pellets") else [0, 0])
	var t := 0.5
	for i in goals.size():
		var p: Dictionary = ground.plates[goals[i]]
		waits.append([t, func():
			aim_at(p.body.global_position)
			gun.wanted = true])
		if scoped: waits.append([t + 0.8, func():
			range_it()
			gun.scope.zoom(3)])
		waits.append([t + 0.9, func(): gun.aim.steady = true])
		waits.append([t + 2.3, func(): trigger(true)])
		waits.append([t + 3.6, func(): trigger(false)])
		waits.append([t + 5.0, func(): gun.aim.steady = false])
		t += 5.4
	var near: float = gun.sheet.load.get("reach", INF) # some only reach a few metres
	var many: bool = gun.sheet.feed.rounds > 1 and not gun.sheet.load.has("pellets")
	waits.append([t + 0.6, func(): end("The steel was missed.", count.steel >= (2 if many else 1) if near > 60.0 else count.struck >= 1)])


# In a street: at a wall, then through the next one by car, out again, and last the first house comes down.
func plan_street() -> void:
	var bangs: bool = gun.sheet.has("blast") and gun.sheet.has("breaks")
	var goal := street.target(18.0 if gun.kind == "launcher" else 7.0)
	if goal.is_empty(): return end("No wall to shoot at.", false)
	street.walker.place(goal.from)
	waits.append([0.6, func():
		if street.told.broke: end("Something broke by itself.", false)
		aim_at(goal.at)
		gun.wanted = true])
	waits.append([1.4, func(): if gun.kind == "launcher": range_it()])
	waits.append([1.8, func():
		if gun.kind == "thrown": lay(goal.at + goal.out * 0.15)
		else: trigger(true)])
	waits.append([2.4, func(): if gun.kind != "thrown": trigger(false)])
	waits.append([6.0, func():
		if (street.ruins.bays.size() > 0) != bangs: end("A wall %s." % ("stands" if bangs else "breaks for what breaks none"), false)
		if not street.start_at(goal.wall): end("No room for a car.", false)
		street.ride.enter(camera)
		street.wish = Vector2(0, 1)])
	waits.append([8.5, func(): street.wish = Vector2(0, -1)])
	waits.append([12.0, func():
		street.wish = Vector2.ZERO
		if street.told.broke == 0: end("The car broke no wall.", false)
		street.ride.driver.drive.stop()
		street.seat(camera)])
	waits.append([13.0, func():
		aim_at(goal.at + Vector3.UP * 3.0)
		if street.ride.seated: end("Nobody gets out.", false)
		street.ruins.fall(goal.house)])
	waits.append([20.0, func():
		print("street: ", street.told)
		end("The house stands.", street.told.fell == 1)])


func plan_launch() -> void:
	var far: Vector3 = ground.things[2].position + Vector3(0, 0, -0.1)
	waits.append([0.4, func():
		aim_at(far)
		gun.wanted = true])
	waits.append([1.4, func(): range_it()])
	waits.append([1.8, func(): trigger(true)])
	waits.append([2.0, func(): trigger(false)])
	waits.append([2.6, func(): reload()])
	waits.append([8.0, func(): end("It hit nothing that moves.", count.bangs == 1 and count.broken > 0 and gun.action.count() > 0)])


func plan_throw() -> void:
	var sticks: bool = gun.sheet.throw.get("sticks", false)
	eye.x = ground.posts[2].position.x if sticks else 12.0
	eye.z = 1.0
	if sticks: waits.append([0.3, func(): aim_at(ground.posts[2].position + Vector3(0, 0.4, 0))])
	else: waits.append([0.3, func(): pitch = 0.16])
	waits.append([0.9, func(): trigger(true)])
	waits.append([1.8, func(): trigger(false)])
	if sticks:
		waits.append([3.0, func(): eye.z = 3.0])
		waits.append([3.4, func(): second(true)])
	waits.append([9.5, func(): end("It did not go off.", count.bangs == 1 and count.fired == 1)])


func plan_blade() -> void:
	var t := 0.5
	for i in 3:
		var post := ground.posts[i]
		waits.append([t, func():
			eye.x = post.position.x
			eye.z = post.position.z + clampf(0.35 + gun.sheet.blade.tip * 0.8, 0.55, 1.7) + 0.14
			yaw = 0.0
			pitch = 0.0])
		for k in 3: waits.append([t + 0.4 + k * 0.45, func(): trigger(true)])
		waits.append([t + 2.6, func(): gun.blade.attack("heavy")])
		t += 4.4
	waits.append([t, func(): second(true)])
	waits.append([t + 0.6, func(): second(false)])
	waits.append([t + 0.9, func(): end("It struck too little.", count.struck >= 6)])


# Lets go of what holds each other, so that nothing is reported as left behind.
func leave() -> void:
	if ended and not gun: return
	ended = true
	waits.clear()
	for g: Held in kept.values():
		var all: Array[Signal] = []
		if g.action: all.append_array([g.action.fired, g.action.ejected, g.action.spare, g.action.fed, g.action.loaded, g.aim.held, g.aim.let_go, g.brass.landed])
		if g.belt: all.append(g.belt.links.landed)
		if g.blade: all.append_array([g.blade.swung, g.blade.struck, g.blade.began])
		for s in all: for c in s.get_connections(): s.disconnect(c.callable)
	for s: Signal in [flight.struck, thrown.went_off, thrown.lost, thrown.bounced, thrown.stuck]:
		for c in s.get_connections(): s.disconnect(c.callable)
	for child in root.get_children(): child.queue_free()
	flying.clear()
	bursts.clear()
	eruptions.clear()
	kept.clear()
	gun = null
	quit()


func end(why: String, good: bool) -> void:
	ended = true
	print(count, " ", last)
	if filming and not good:
		push_error(why)
		quit(1)
		return
	print("ANKA RANGE OK")
	leave()
