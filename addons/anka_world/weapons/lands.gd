extends Node
# What comes of a shot, a blade, a grenade: whoever is hit feels it (blow.gd), a mark is left and it is heard. A game connects its weapons to this and need not know what they meet.
#
#   lands.impact = impact   lands.report = report                  either may be left out
#   flight.struck.connect(lands.shot)
#   blade.struck.connect(lands.cut)   blade.began.connect(func(_kind, _index): lands.swing())
#   thrown.went_off.connect(func(item, at, normal): lands.bang(sheets[item], at, normal))
#   breakable.broke.connect(lands.broke)
#   lands.landed.connect(func(blow, came, surface): ...)            each blow, after it: points, blood, who did it
#
# Not here: what the player feels (jolt.gd), whom a flash blinds (Blast.dazzle) and how an explosion looks (burst.gd).
const Blow := preload("../blow.gd")
const Blast := preload("blast.gd")
const PUSH := 110.0 # N s that a blast gives somebody in its core, who shows it MAN m2. What shows it less is pushed less. ESTIMATE
const MAN := 0.7
const HEAP := 60.0 # and a thing that hangs or stands and says so by feeling it. ESTIMATE
const MARKS := 24 # fragments of one grenade that leave a mark and are heard, at most EACH_MARKS on one body, and none in the crater
const EACH_MARKS := 8
const CRATER := 0.6 # m
const EACH := 12 # fragments that one body feels, the hardest first: more change nothing but the time it takes
const DUSTY := 0.05 # s. A wall that comes down breaks in many places at once, and one of them is seen and heard

signal landed(blow: Dictionary, came: Dictionary, surface: String)

var impact: Node # impact.gd
var report: Node # report.gd
var by: Object # who did it, for the blows
var walls := 0 # layers of what is in the group BLASTS and has bodies by the hundred. A blast does not look for people among them
var rng := RandomNumberGenerator.new()
var _met := {} # who felt this swing already
var _dusty := -1.0
var _clock := 0.0


func _physics_process(dt: float) -> void: _clock += dt


# As flight.gd tells it.
func shot(_shot: Dictionary, hit: Dictionary) -> Dictionary: return _land(Blow.out_of(hit, "shot", {"by": by}), hit.energy)


# A swing begins, blade.gd's `began`.
func swing() -> void: _met.clear()


# As blade.gd tells it: `hit.kind` is cut, thrust or blunt.
func cut(hit: Dictionary) -> Dictionary:
	# Somebody who is struck turns from one body into fifteen limbs, and still feels one swing once.
	var who := Blow.feeler(hit.collider)
	if who and not (who is Node and who.is_in_group(Blow.BLASTS)):
		if _met.has(who): return _mark(Blow.out_of(hit, hit.kind, {"by": by}), {}, hit.energy, false)
		_met[who] = true
	return _land(Blow.out_of(hit, hit.kind, {"by": by}), hit.energy, false)


func _land(blow: Dictionary, energy: float, heard := true) -> Dictionary:
	var surface := Blow.surface(blow.on, blow.shape)
	var came := Blow.land(blow)
	# A complete facade can have a glass window behind its shared wall mesh.
	surface = came.get("surface", surface)
	_mark(blow, came, energy, heard, surface)
	landed.emit(blow, came, surface)
	return came


func _mark(blow: Dictionary, came: Dictionary, energy: float, heard := true, surface := Blow.surface(blow.on, blow.shape)) -> Dictionary:
	# What breaks away takes no mark along.
	var how: String = "blunt" if came.get("broke", false) else blow.kind if blow.kind in ["cut", "thrust", "blunt"] else "shot"
	if impact: impact.strike(blow.at, blow.normal if blow.normal != Vector3.ZERO else -blow.way, blow.way, energy, surface, blow.on, how)
	if report and heard: report.strike(surface, blow.at, energy)
	return came


# Something goes off. `sheet` is a weapon's: `blast`, or `pressure` and `fragments` for what bursts into pieces, and `breaks`. Returns how many bodies felt it.
func bang(sheet: Dictionary, at: Vector3, normal := Vector3.UP, exclude: Array[RID] = []) -> int:
	if sheet.get("blast", {}).get("radius", 0.0) <= 0.0 or sheet.blast.has("behind"): return 0
	var space := get_viewport().find_world_3d().direct_space_state
	var out := normal if normal != Vector3.ZERO else Vector3.UP
	# Whom it reaches is seen before anything breaks: a wall that falls has done its work.
	var met := Blast.reach(space, at + out * 0.05, sheet.pressure if sheet.has("fragments") else sheet.blast, ~walls, exclude)
	var flying: Array[Dictionary] = []
	if sheet.has("fragments"): flying = Blast.fragments(space, at + out * 0.05, sheet.fragments, rng, 0xFFFFFFFF, exclude)
	var below := space.intersect_ray(PhysicsRayQueryParameters3D.create(at + out * 0.1, at - out * 0.5, ~walls, exclude))
	if sheet.has("breaks"):
		for thing in get_tree().get_nodes_in_group(Blow.BLASTS): thing.blast(at + out * 0.1, sheet.breaks.radius, sheet.breaks.energy, 1 | walls)
	var felt := {}
	for hit in met:
		var who: Object = Blow.feeler(hit.collider)
		var key: Object = who if who else hit.collider
		if who == null and not hit.collider is RigidBody3D: continue
		if felt.has(key) or hit.collider.is_in_group(Blow.BLASTS) or who and who is Node and who.is_in_group(Blow.BLASTS): continue
		felt[key] = true
		var strong: float = minf(hit.area / MAN, 3.0) * PUSH if hit.collider is RigidBody3D and who == null else HEAP if who and not (hit.collider is RigidBody3D or hit.collider is CharacterBody3D or hit.collider is PhysicalBone3D) else PUSH
		var blow := Blow.of(hit.position, hit.way + Vector3.UP * 0.33, 0.0, hit.share * strong, "blast", {"on": hit.collider, "by": by, "share": hit.share, "open": hit.open, "from": at})
		# The sheet can tune vehicle motion independently of the force on a
		# single panel. Both receive the same cover and distance attenuation.
		if hit.collider.has_meta("car"):
			var scale: float = sheet.blast.get("vehicle_impulse", 1400.0)
			blow.vehicle_push = maxf(0., scale) * hit.share
		landed.emit(blow, Blow.land(blow), Blow.surface(hit.collider))
	_scatter(flying, felt)
	if impact: impact.strike(at, out, -out, 20000.0, Blow.surface(below.get("collider"), below.get("shape", -1), "earth"))
	return felt.size()


func _scatter(flying: Array[Dictionary], felt: Dictionary) -> void:
	flying.sort_custom(func(a, b): return a.energy > b.energy)
	var took := {}
	for hit in flying:
		var who: Object = Blow.feeler(hit.collider)
		var key: Object = who if who else hit.collider
		took[key] = took.get(key, 0) + 1
		var blow := Blow.out_of(hit, "fragment", {"by": by})
		if took[key] <= EACH and (who or hit.collider is RigidBody3D):
			felt[key] = true
			var came := Blow.land(blow)
			hit.surface = came.get("surface", Blow.surface(hit.collider, hit.shape))
			landed.emit(blow, came, hit.surface)
			hit.broke = came.get("broke", false)
	# Which of them is seen is left to chance, or all would lie where the grenade lay.
	var seen := 0
	var on := {}
	for i in flying.size():
		if seen >= MARKS: break
		var k := rng.randi_range(i, flying.size() - 1)
		var hit: Dictionary = flying[k]
		flying[k] = flying[i]
		on[hit.collider] = on.get(hit.collider, 0) + 1
		if hit.distance < CRATER or on[hit.collider] > EACH_MARKS: continue
		seen += 1
		_mark(Blow.out_of(hit, "fragment"), {"broke": hit.get("broke", false)}, hit.energy, true, hit.get("surface", Blow.surface(hit.collider, hit.shape)))


# Something came apart, by a blow or where it landed.
func broke(at: Vector3, material: String, energy: float, _pieces: int) -> void:
	if _clock < _dusty + DUSTY: return
	_dusty = _clock
	if impact: impact.strike(at, Vector3.UP, Vector3.DOWN, clampf(energy, 100.0, 6000.0), material, null, "blunt")
	if report: report.strike(material, at, clampf(energy, 60.0, 4000.0))
