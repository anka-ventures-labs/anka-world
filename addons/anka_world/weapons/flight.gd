extends RefCounted
# Bullets in the air. Each one is slowed by drag, pulled down, pushed by the wind and traced
# against the host's colliders along the way it really took. Nothing here is a physics body:
# Godot caps those at 500 m/s, and without continuous collision they pass through walls.
# Metres, seconds, kilograms, radians, +Y up.

# The first thing met. hit: position, normal, collider, shape, rid, face_index as Godot gives
# them, and speed, energy, direction, distance, time at that moment.
signal struck(shot: Dictionary, hit: Dictionary)
# Out of range, or older than `life`.
signal spent(shot: Dictionary)
# The bullet's own crack reaches `ear` in `wait` seconds from `place`. Never for a slow bullet,
# nor for an ear it did not pass.
signal cracked(shot: Dictionary, place: Vector3, wait: float)

# Drag of the two standard shapes against Mach number: G1 flat base, G7 long boat tail.
# Ballistic Research Laboratory, Aberdeen; public domain, by way of ballistics-engine (MIT).
const DRAG := {
	"G1": [[
		0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.7,
		0.725, 0.75, 0.775, 0.8, 0.825, 0.85, 0.875, 0.9, 0.925, 0.95, 0.975, 1.0, 1.025, 1.05,
		1.075, 1.1, 1.125, 1.15, 1.2, 1.25, 1.3, 1.35, 1.4, 1.45, 1.5, 1.55, 1.6, 1.65,
		1.7, 1.75, 1.8, 1.85, 1.9, 1.95, 2.0, 2.05, 2.1, 2.15, 2.2, 2.25, 2.3, 2.35,
		2.4, 2.45, 2.5, 2.6, 2.7, 2.8, 2.9, 3.0, 3.1, 3.2, 3.3, 3.4, 3.5, 3.6,
		3.7, 3.8, 3.9, 4.0, 4.2, 4.4, 4.6, 4.8, 5.0], [
		0.2629, 0.2558, 0.2487, 0.2413, 0.2344, 0.2278, 0.2214, 0.2155, 0.2104, 0.2061, 0.2032, 0.202, 0.2034, 0.2165,
		0.223, 0.2313, 0.2417, 0.2546, 0.2706, 0.2901, 0.3136, 0.3415, 0.3734, 0.4084, 0.4448, 0.4805, 0.5136, 0.5427,
		0.5677, 0.5883, 0.6053, 0.6191, 0.6393, 0.6518, 0.6589, 0.6621, 0.6625, 0.6607, 0.6573, 0.6528, 0.6474, 0.6413,
		0.6347, 0.628, 0.621, 0.6141, 0.6072, 0.6003, 0.5934, 0.5867, 0.5804, 0.5743, 0.5685, 0.563, 0.5577, 0.5527,
		0.5481, 0.5438, 0.5397, 0.5325, 0.5264, 0.5211, 0.5168, 0.5133, 0.5105, 0.5084, 0.5067, 0.5054, 0.504, 0.503,
		0.5022, 0.5016, 0.501, 0.5006, 0.4998, 0.4995, 0.4992, 0.499, 0.4988]],
	"G7": [[
		0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65,
		0.7, 0.725, 0.75, 0.775, 0.8, 0.825, 0.85, 0.875, 0.9, 0.925, 0.95, 0.975, 1.0, 1.025,
		1.05, 1.075, 1.1, 1.125, 1.15, 1.2, 1.25, 1.3, 1.35, 1.4, 1.5, 1.55, 1.6, 1.65,
		1.7, 1.75, 1.8, 1.85, 1.9, 1.95, 2.0, 2.05, 2.1, 2.15, 2.2, 2.25, 2.3, 2.35,
		2.4, 2.45, 2.5, 2.55, 2.6, 2.65, 2.7, 2.75, 2.8, 2.85, 2.9, 2.95, 3.0, 3.1,
		3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 3.8, 3.9, 4.0, 4.2, 4.4, 4.6, 4.8, 5.0], [
		0.1198, 0.1197, 0.1196, 0.1194, 0.1193, 0.1194, 0.1194, 0.1194, 0.1193, 0.1193, 0.1194, 0.1193, 0.1194, 0.1197,
		0.1202, 0.1207, 0.1215, 0.1226, 0.1242, 0.1266, 0.1306, 0.1368, 0.1464, 0.166, 0.2054, 0.2993, 0.3803, 0.4015,
		0.4043, 0.4034, 0.4014, 0.3987, 0.3955, 0.3884, 0.381, 0.3732, 0.3657, 0.358, 0.344, 0.3376, 0.3315, 0.326,
		0.3209, 0.316, 0.3117, 0.3078, 0.3042, 0.301, 0.298, 0.2951, 0.2922, 0.2892, 0.2864, 0.2835, 0.2807, 0.2779,
		0.2752, 0.2725, 0.2697, 0.267, 0.2643, 0.2615, 0.2588, 0.2561, 0.2533, 0.2506, 0.2479, 0.2451, 0.2424, 0.2368,
		0.2313, 0.2258, 0.2205, 0.2154, 0.2106, 0.206, 0.2017, 0.1975, 0.1935, 0.1861, 0.1793, 0.173, 0.1672, 0.1618]],
}
const POUNDS_PER_SQUARE_INCH := 703.0696 # kg/m2, the unit ballistic coefficients are printed in
const TICK := 1.0 / 60.0 # longest stretch traced as one straight line: it sags 0.3 mm

var air := air_at()
var wind := Vector3.ZERO # where it blows to
var gravity := Vector3(0, -9.80665, 0)
var reach := 3000.0
var life := 10.0
var ear = null # Vector3, or null for nobody
var shots: Array[Dictionary] = []


# Weather to density in kg/m3 and speed of sound in m/s. `hpa` is the pressure at the place, not
# the one reduced to sea level. `humidity` 0 to 1.
static func air_at(celsius := 15.0, hpa := 1013.25, humidity := 0.0) -> Dictionary:
	var kelvin := celsius + 273.15
	var vapour := humidity * 6.1078 * exp(17.27 * celsius / (celsius + 237.3)) # Tetens
	return {
		"density": 100.0 * ((hpa - vapour) / 287.05 + vapour / 461.5) / kelvin,
		# Vapour is lighter than air but springs back less: together 0.16 of its share.
		"sound": sqrt(1.4 * 287.05 * kelvin) * (1.0 + 0.16 * vapour / hpa),
	}


static func drag_at(shape: String, mach: float) -> float:
	var at: Array = DRAG[shape][0]
	var cd: Array = DRAG[shape][1]
	var i := clampi(at.bsearch(mach), 1, at.size() - 1)
	return lerpf(cd[i - 1], cd[i], clampf((mach - at[i - 1]) / (at[i] - at[i - 1]), 0.0, 1.0))


# `load` needs `mass`, `speed` at the muzzle, `bc` as printed (lb/in2) and `drag`, G1 or G7.
static func pull(load: Dictionary, velocity: Vector3, air_now: Dictionary, blow: Vector3, down: Vector3) -> Vector3:
	var through := velocity - blow
	var fast := through.length()
	var cd := drag_at(load.drag, fast / air_now.sound)
	return down - through * (fast * cd * air_now.density * PI / (8.0 * load.bc * POUNDS_PER_SQUARE_INCH))


# One Runge-Kutta step. Returns place and velocity.
static func step(load: Dictionary, at: Vector3, v: Vector3, dt: float, air_now: Dictionary, blow: Vector3, down: Vector3) -> Array:
	var a := pull(load, v, air_now, blow, down)
	var vb := v + a * dt * 0.5
	var b := pull(load, vb, air_now, blow, down)
	var vc := v + b * dt * 0.5
	var c := pull(load, vc, air_now, blow, down)
	var vd := v + c * dt
	var d := pull(load, vd, air_now, blow, down)
	return [at + (v + 2.0 * vb + 2.0 * vc + vd) * dt / 6.0, v + (a + 2.0 * b + 2.0 * c + d) * dt / 6.0]


# Where a shot stands after `distance` of level ground with nothing in its way: `height` over the
# muzzle, `drift` to the right, `time`, `speed`. For sights, range cards and tests.
# {} if it does not get that far.
func solve(load: Dictionary, distance: float, elevation := 0.0, crosswind := 0.0) -> Dictionary:
	var at := Vector3.ZERO
	var v: Vector3 = Vector3(0, sin(elevation), -cos(elevation)) * load.speed
	var down := Vector3(0, -gravity.length(), 0)
	var time := 0.0
	while time < 60.0 and v.z < 0.0:
		var next := step(load, at, v, TICK, air, Vector3(crosswind, 0, 0), down)
		if -next[0].z >= distance:
			# Shorten the last step until it ends there.
			var part := TICK * clampf((distance + at.z) / (at.z - next[0].z), 0.0, 1.0)
			for i in 3:
				next = step(load, at, v, part, air, Vector3(crosswind, 0, 0), down)
				part += (distance + next[0].z) / -next[1].z
			next = step(load, at, v, part, air, Vector3(crosswind, 0, 0), down)
			return {"height": next[0].y, "drift": next[0].x, "time": time + part, "speed": next[1].length()}
		at = next[0]
		v = next[1]
		time += TICK
	return {}


# How far the barrel points above the line of sight so that both meet at `distance`. `sight` is
# the height of the sight over the bore. The difference of two of these is what a scope is dialled.
func zero(load: Dictionary, distance: float, sight := 0.0) -> float:
	var up := 0.0
	for i in 6:
		var there := solve(load, distance, up)
		if there.is_empty(): return NAN
		up += (sight - there.height) / distance
	return up


# Turns a direction by chance. `moa` is the usual size of a five-shot group, corner to corner,
# in minutes of angle: 3.07 times the spread along either axis.
static func scatter(direction: Vector3, moa: float, rng: RandomNumberGenerator) -> Vector3:
	var side := direction.cross(Vector3.UP if absf(direction.y) < 0.9 else Vector3.RIGHT).normalized()
	var sigma := deg_to_rad(moa / 60.0) / 3.07
	return (direction + side * rng.randfn(0.0, sigma) + side.cross(direction) * rng.randfn(0.0, sigma)).normalized()


static func energy(load: Dictionary, speed: float) -> float:
	return 0.5 * load.mass * speed * speed


# Seconds a sound takes, for the muzzle, for a hit, for anything.
func lag(from: Vector3, to: Vector3) -> float:
	return from.distance_to(to) / air.sound


# `from` is the muzzle, in world space, and `direction` the bore. `mask` and `exclude` are those
# of Godot's ray. `carried` is the muzzle's own velocity.
func fire(from: Vector3, direction: Vector3, load: Dictionary, mask := 0xFFFFFFFF, exclude: Array[RID] = [], carried := Vector3.ZERO) -> Dictionary:
	var v: Vector3 = direction.normalized() * load.speed + carried
	var shot := {
		"load": load, "from": from, "position": from, "velocity": v, "time": 0.0, "travelled": 0.0,
		"mask": mask, "exclude": exclude, "trail": PackedVector3Array([from]),
		"times": PackedFloat64Array([0.0]), "loud": v.length() > air.sound,
	}
	shots.append(shot)
	return shot


# One pull: the group's chance for the whole load, and for shot `load.pellets` of them, each of `load.mass`, spread by
# `load.spread` minutes of angle about it, or at the fixed places of `load.pattern`: degrees [right, up] for each. Every bullet or pellet comes back as from `fire`.
func volley(from: Vector3, direction: Vector3, load: Dictionary, moa: float, rng: RandomNumberGenerator, mask := 0xFFFFFFFF,
		exclude: Array[RID] = [], carried := Vector3.ZERO) -> Array[Dictionary]:
	var way := scatter(direction.normalized(), moa, rng)
	var out: Array[Dictionary] = []
	var right := way.cross(Vector3.UP if absf(way.y) < 0.99 else Vector3.BACK).normalized()
	for i in int(load.get("pellets", 1)):
		var one := way
		if load.has("pattern"):
			one = way.rotated(right, deg_to_rad(load.pattern[i][1])).rotated(right.cross(way), -deg_to_rad(load.pattern[i][0]))
		elif load.has("spread"): one = scatter(way, load.spread, rng)
		out.append(fire(from, one, load, mask, exclude, carried))
		if i > 0: out[i].loud = false # a load of pellets is heard as one crack
	return out


# Once per physics frame, with `get_world_3d().direct_space_state`.
func tick(dt: float, space: PhysicsDirectSpaceState3D) -> void:
	for shot in shots.duplicate():
		var left := dt
		while left > 1e-9:
			var h := minf(left, TICK)
			left -= h
			if _advance(shot, h, space): continue
			shots.erase(shot)
			break


func _advance(shot: Dictionary, h: float, space: PhysicsDirectSpaceState3D) -> bool:
	var most: float = shot.load.get("reach", reach)
	if shot.travelled >= most or shot.time >= life:
		spent.emit(shot)
		return false
	var a: Vector3 = shot.position
	h = minf(h, life - shot.time)
	var next := step(shot.load, a, shot.velocity, h, air, wind, gravity)
	var length := a.distance_to(next[0])
	var remaining: float = most - shot.travelled
	var part := remaining / length if length > remaining else 1.0
	var end: Vector3 = a.lerp(next[0], part) if part < 1.0 else next[0]
	var ray := PhysicsRayQueryParameters3D.create(a, end, shot.mask, shot.exclude)
	ray.hit_from_inside = true
	var hit := space.intersect_ray(ray)
	if hit: part = a.distance_to(hit.position) / maxf(length, 1e-9)
	shot.velocity = shot.velocity.lerp(next[1], part)
	shot.position = hit.position if hit else end
	shot.time += h * part
	shot.travelled += a.distance_to(shot.position)
	if shot.loud: _listen(shot)
	if hit:
		hit.speed = shot.velocity.length()
		hit.energy = energy(shot.load, hit.speed)
		hit.direction = shot.velocity.normalized()
		hit.distance = shot.travelled
		hit.time = shot.time
		struck.emit(shot, hit)
		return false
	if length >= remaining or shot.time >= life:
		spent.emit(shot)
		return false
	return true


# The crack leaves every point of the fast part of the way. An ear hears it when the earliest of
# those sounds arrives. While they still arrive sooner and sooner the bullet has not passed.
func _listen(shot: Dictionary) -> void:
	if shot.velocity.length() <= air.sound:
		shot.loud = false # it slowed down before it came past
		return
	shot.trail.append(shot.position)
	shot.times.append(shot.time)
	if ear == null: return
	var n: int = shot.trail.size()
	# Arrival can reach its minimum and start rising within a single step, even
	# the one that hits a wall. Check its slope at the end of the step.
	var offset: Vector3 = ear - shot.position
	var segment: Vector3 = shot.position - shot.trail[n - 2]
	var elapsed: float = shot.time - shot.times[n - 2]
	if segment.dot(offset) > air.sound * elapsed * offset.length(): return
	var low := maxf(0.0, n - 3.0)
	var high := n - 1.0
	for i in 24:
		var third := (high - low) / 3.0
		if _arrival(shot, low + third) < _arrival(shot, high - third): high -= third
		else: low += third
	shot.loud = false
	if low < 0.001: return # earliest from the muzzle: this ear is behind the cone
	var i := int(low)
	var place: Vector3 = shot.trail[i].lerp(shot.trail[i + 1], low - i)
	cracked.emit(shot, place, maxf(0.0, _arrival(shot, low) - shot.time))


func _arrival(shot: Dictionary, k: float) -> float:
	var i := mini(int(k), shot.trail.size() - 2)
	return lerpf(shot.times[i], shot.times[i + 1], k - i) + lag(shot.trail[i].lerp(shot.trail[i + 1], k - i), ear)
