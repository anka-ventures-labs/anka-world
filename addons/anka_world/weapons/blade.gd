extends RefCounted
# A hand weapon being swung: where it is, what it strikes, and whether a blow is met. Knows no keys, sounds, models or
# damage: those follow the signals and `pose()`. `swings.json` holds the movements. Metres, seconds, kilograms, +Y up.
#
# The weapon has its origin at the grip, its tip to -Z and its cutting edge to -Y.
#
# Bodies are struck. A game whose hitboxes are Area3D sets `areas` and gives `tick` a mask that holds only those, or
# triggers and rooms are struck too.

signal began(kind: String, index: int) # a swing starts, for the voice and the body
signal swung(speed: float, hand: int) # it comes through. Top speed of the tip in m/s, for the sound of the air
signal struck(hit: Dictionary) # each collider once in a swing
signal rested # the swing is over and nothing follows it

const LOOK := 0.1 # metres the tip moves at most between two looks, 1.5 mm off its arc. The holder's own way comes on top
const APART := 0.04 # metres between the points of the striking part that are followed. Something wider is never missed
# People swing a heavier thing more slowly: speed goes with the moment of inertia to the power -0.27, above 0.03 kg m2.
# Rods swung flat out by four men, Cross and Bower 2006, Journal of Sports Sciences 24. As quoted by a search, page not opened.
const HEAVIER := 0.27
const LIGHTEST := 0.03
const REBOUND := 0.2 # share of its speed a stopped weapon comes back with. ESTIMATE

var sheet: Dictionary
var swings: Dictionary # the set this weapon uses
var areas := false # strike Area3D as well as bodies
var pace := 1.0 # all times of the set are multiplied by this. From the weight, and the game may change it
var doing := "" # "", "swing", "recoil" or "guard"
var clock := 0.0 # seconds since that began
var kind := "" # "light" or "heavy"
var index := 0 # which one of them
var guarding := false # the guard is held. `doing` says whether it is up yet

var _swing := {}
var _roads := [[], []] # for each hand, knots of [time, place, turn, speed, turning]
var _hands := [0] # which weapons of a pair strike in this swing
var _next := "" # an attack that was pressed early,
var _when := 0.0 # and the time at which it starts
var _seen := 0 # looks taken in this swing,
var _looks := 0 # of so many
var _apart := 0.0 # seconds between two
var _fast := [0.0, 0.0] # top speed of each tip in it
var _was := [Transform3D.IDENTITY, Transform3D.IDENTITY] # the weapons at the last look, in the world,
var _last := -1.0 # and when that was. -1 before the first
var _shown := 0.0 # what `clock` was when the last frame was drawn
var _met := {} # what this swing has struck,
var _held: Array[Dictionary] = [] # and what it began inside of and strikes yet
var _holder = null
var _time := 0.0 # of all ticks,
var _rested := 0.0 # and when the guard may parry again
var _asked := false # the guard was pressed for and has not been up since
var _parries := false # this one may


# `sheet` needs `set`, `kind`, `blade` {"base", "tip"} in metres before the grip, and `body` {"mass", "length",
# "balance"}: the balance is metres of the centre of gravity before the grip. `body.inertia`, in kg m2 about that
# centre, if it was measured; without it the weapon counts as an even rod. `kind` is "cut" or "blunt", or a list with
# "thrust" after it for one that also pierces. `sets` is what `swings.json` holds.
func _init(data: Dictionary, sets: Dictionary) -> void:
	sheet = data
	swings = sets[data.set]
	var turning: float = _inertia() + sheet.body.mass * pow(sheet.body.balance, 2)
	pace = pow(maxf(turning, LIGHTEST) / maxf(swings.inertia, LIGHTEST), HEAVIER)
	for hand in 2:
		var knot := _knot(_carried("idle", hand))
		_roads[hand] = [knot + [Vector3.ZERO, Vector4.ZERO]]


# Starts a swing. During one, a press while its `chain` window is open goes on to the next at once, and one up to
# `early` seconds before is remembered. After the window the row is over: the press is kept for the first swing again.
# False when nothing will come of it.
func attack(what := "light") -> bool:
	if not swings.has(what): return false
	if doing == "" or doing == "guard":
		_start(what, 0)
		return true
	var opens := _length()
	if doing == "swing":
		var chain: Array = _swing.chain
		if clock <= chain[1] * pace: opens = chain[0] * pace
		if clock >= opens:
			_start(what, _after(what))
			return true
	if clock < opens - swings.early: return false
	_next = what
	_when = opens
	return true


# Raises or lowers the guard. It breaks off a swing that is still winding up or already over, and waits for one that is
# coming through.
func guard(on: bool) -> void:
	if on == guarding: return
	guarding = on
	_asked = on
	if on:
		_next = ""
		if doing != "swing" or clock < _swing.hit[0] * pace or clock > _swing.hit[1] * pace: _raise()
	elif doing == "guard":
		_go("", [[_carried("idle", 0, _guard("raise"))], [_carried("idle", 1, _guard("raise"))]])


# Is a blow met that comes from this way? `from` points from the holder to where it comes from, in the world.
func blocks(from: Vector3) -> bool:
	if doing != "guard" or from == Vector3.ZERO: return false
	var ahead: Vector3 = -(_holder.basis.z if _holder else Vector3.BACK)
	return ahead.angle_to(from) <= deg_to_rad(_guard("arc"))


# In the first `parry` seconds once the guard is up, `raise` after the press, when a blow it blocks is turned aside. Only for
# a guard that was pressed for, and not within `rest` seconds of lowering one that had been up: tapping gains nothing.
func parrying() -> bool:
	var since := clock - _guard("raise")
	return doing == "guard" and _parries and since >= 0.0 and since < _guard("parry")


# The weapon met something that does not give way, or a guard was hit. A swing ends and springs back, a guard gives a little.
# Meant to be called from `struck`, and as good a moment later.
func stop() -> void:
	if doing == "guard":
		for hand in 2:
			var now := _state(hand, clock)
			var held := _knot(_carried("guard", hand, 0.25))
			_roads[hand] = _road([now[0], now[1], Vector3(0, 0, 1.2), Vector4.ZERO], [held], clock)
		return
	if doing != "swing": return
	var roads := [[], []]
	var starts := []
	for hand in 2:
		var now := _state(hand, clock)
		var before := _state(hand, maxf(clock - 0.06 * pace, 0.0))
		starts.append([now[0], now[1], now[2] * -REBOUND, now[3] * -REBOUND])
		roads[hand] = [[0.12 * pace, before[0], before[1]], _knot(_carried("idle", hand, 0.4 * pace))]
	_go("recoil", roads, starts)


# 0 to 1 through a swing or a recoil.
func phase() -> float:
	return clampf(clock / _length(), 0.0, 1.0) if doing == "swing" or doing == "recoil" else 0.0


# Where the grip is as seen from the holder's eye. The model goes to `eye.global_transform * pose()`. `pose(1)` is the
# second weapon of a pair.
func pose(hand := 0) -> Transform3D:
	return _place(hand, clock)


# Call each physics frame. `holder` is the eye in the world, looking to -Z, without scale. Without a `space` nothing is struck.
func tick(dt: float, holder: Transform3D, space: PhysicsDirectSpaceState3D = null, mask := 0xFFFFFFFF, exclude: Array[RID] = []) -> void:
	if dt <= 0.0: return
	var from: Transform3D = holder if _holder == null else _holder
	_holder = holder
	var left := dt
	_shown = clock
	var before := _time
	# A long frame may hold several looks, the end of a swing and the start of the next.
	while true:
		var due := _due()
		var looking := doing == "swing" and _seen <= _looks
		if clock + left < due:
			clock += left
			left = 0.0
			_time = before + dt
			# One more look where the frame ends, so that nothing is drawn beyond what it has met.
			if looking and _seen > 0: left = _look(from, holder, 1.0, dt, space, mask, exclude, true)
			if left <= 0.0: return
			continue
		left -= due - clock
		clock = due
		_time = before + dt - left
		if looking:
			_seen += 1
			left += _look(from, holder, 1.0 - left / dt, dt, space, mask, exclude)
			if doing == "swing" and _seen > _looks and guarding and _next == "": _raise()
		elif _next != "": _start(_next, _after(_next) if doing == "swing" and clock < _length() else 0)
		elif guarding: _raise()
		else:
			_go("", [[], []])
			rested.emit()


# When the next thing happens, on `clock`.
func _due() -> float:
	if doing == "swing" and _seen <= _looks: return _swing.hit[0] * pace + _seen * _apart
	if doing != "swing" and doing != "recoil": return INF
	return _when if _next != "" else _length()


func _after(what: String) -> int:
	return (index + 1) % swings[what].size() if what == kind else 0


func _length() -> float:
	return _swing.end * pace if doing == "swing" else 0.4 * pace


func _start(what: String, which: int) -> void:
	kind = what
	index = which
	_swing = swings[what][which]
	_hands = _swing.get("hands", [0]).map(func(hand): return int(hand)) # JSON has no whole numbers
	_next = ""
	_met = {}
	_held = []
	_seen = 0
	_last = -1.0
	var roads := [[], []]
	for hand in 2:
		for key in _swing["second" if hand == 1 and _swing.has("second") else "keys"]:
			roads[hand].append(_knot(key, pace))
		roads[hand].append(_knot(_carried("idle", hand, _swing.end), pace))
	_go("swing", roads)
	# So many looks that the tip never goes further than LOOK between two, the same at any frame rate.
	var long: float = (_swing.hit[1] - _swing.hit[0]) * pace
	_fast = _top()
	_looks = maxi(1, ceili(long * _fast.max() / LOOK))
	_apart = long / _looks
	began.emit(what, which)


# Top speed of each tip in the hitting window.
func _top() -> Array:
	var top := [0.0, 0.0]
	var short: float = (_swing.hit[1] - _swing.hit[0]) * pace / 24.0
	for hand in _hands:
		var last := Vector3.ZERO
		for i in 25:
			var tip := _place(hand, _swing.hit[0] * pace + i * short) * Vector3(0, 0, -sheet.blade.tip)
			if i > 0: top[hand] = maxf(top[hand], tip.distance_to(last) / short)
			last = tip
	return top


func _raise() -> void:
	var up := _guard("raise")
	_parries = _asked and _time >= _rested
	_asked = false
	_go("guard", [[_carried("guard", 0, up)], [_carried("guard", 1, up)]])


# Follows points of the striking part, and in a cut or a blow of the shaft before it, from the last look to `clock`, and
# looks along them. The holder went `share` of the way in this frame, and `between` is a look for
# the end of a frame. Gives back the time that is left over when the swing was stopped on the way.
func _look(from: Transform3D, to: Transform3D, share: float, dt: float, space: PhysicsDirectSpaceState3D, mask: int, exclude: Array[RID], between := false) -> float:
	var holder := from.interpolate_with(to, share)
	var due := clock
	var first := _last < 0.0
	var span := 0.0 if first else due - _last
	var before := _last
	var was := _was
	_was = [holder * _place(0, due), holder * _place(1, due)]
	_last = due
	if first:
		for hand in _hands: swung.emit(_fast[hand], hand)
	if space == null or doing != "swing": return 0.0
	var ray := PhysicsRayQueryParameters3D.new()
	ray.collision_mask = mask
	ray.collide_with_areas = areas
	var skip := exclude.duplicate()
	for rid in _met: skip.append(rid)
	# The striking part, and in a cut or a blow the shaft from in front of the hands. A thrust slides along its shaft.
	var base: float = sheet.blade.base
	var parts := [[base, sheet.blade.tip, true]]
	if swings.has("shaft") and swings.shaft < base and not _swing.get("thrust", false): parts.append([swings.shaft, base, false])
	var now := _was
	if first:
		for hand in _hands: _hold(space, ray, now[hand], skip, hand, holder, from, to, dt)
		_let_go(space, ray, exclude, holder, from, to, dt)
		return 0.0
	while true: # once more after a hit, for what stands behind it
		ray.exclude = skip
		var found := {}
		for hand in _hands:
			for part in parts:
				_ray(space, ray, now[hand] * Vector3(0, 0, -part[0]), now[hand] * Vector3(0, 0, -part[1]), hand, part, true, found)
				var points := ceili((part[1] - part[0]) / APART)
				for i in points + 1:
					var reach := lerpf(part[0], part[1], float(i) / points)
					_ray(space, ray, was[hand] * Vector3(0, 0, -reach), now[hand] * Vector3(0, 0, -reach), hand, part, false, found, reach)
		if found.is_empty(): break
		var hits := found.values()
		hits.sort_custom(func(a, b): return a.share < b.share)
		for hit in hits:
			# The blade may still come before the shaft in the whole of this look, so it is taken again with the rest.
			if between and not hit.part[2]:
				_was = was
				_last = before
				return 0.0
			_met[hit.rid] = true
			skip.append(hit.rid)
			clock = _moment(hit, due - span, due) if hit.share < 1.0 else due
			_describe(hit, holder, from, to, dt)
			clock = maxf(clock, _shown) # never back to before what was drawn
			var over := due - clock
			var swing := _swing
			# What is held nearer along the weapon comes first: it may be a wall, and this behind it.
			for held in _held.duplicate():
				if held.hand == hit.hand and held.reach >= hit.along: continue
				_describe(held, holder, from, to, dt)
				if not _strike(held): return over
			struck.emit(hit)
			if doing != "swing" or _swing != swing: return over
			clock = due
	if not between and not _held.is_empty(): _let_go(space, ray, exclude, holder, from, to, dt)
	return 0.0


# What the weapon is in as the window opens is not struck by a weapon that hardly moves yet. It is held, with the point of
# the weapon that is in it, until that point goes as fast as it will, or leaves. Even the hand may be in it, so a ray that
# starts inside counts too.
func _hold(space: PhysicsDirectSpaceState3D, ray: PhysicsRayQueryParameters3D, now: Transform3D, skip: Array[RID], hand: int, holder: Transform3D, from: Transform3D, to: Transform3D, dt: float) -> void:
	var base: float = sheet.blade.base
	var tip: float = sheet.blade.tip
	var blade := _along(space, ray, now, base, tip, skip)
	var all := _along(space, ray, now, 0.0, tip, skip)
	var back := _along(space, ray, now, tip, 0.0, skip)
	all.merge(blade) # a sharp corner may be met by one ray and not the other
	for rid in all:
		if _met.has(rid): continue
		_met[rid] = true
		var hit: Dictionary = all[rid]
		# The blade goes before the shaft, and right behind the blade of a short weapon is the hand.
		hit.part = [base, tip, true] if blade.has(rid) or not swings.has("shaft") else [minf(swings.shaft, base), base, false]
		hit.hand = hand
		hit.along = clampf(blade[rid].reach if blade.has(rid) else hit.reach, hit.part[0], hit.part[1])
		# Where the blade begins inside it, it cuts with as much of itself as is in there: up to where it comes out.
		if blade.has(rid) and blade[rid].normal == Vector3.ZERO and back.has(rid): hit.along = clampf(back[rid].reach, base, tip)
		hit.share = 1.0
		# At which look that point is fastest.
		hit.best = 0
		var top := 0.0
		for look in _looks + 1:
			var speed := _own(hand, hit.along, _swing.hit[0] * pace + look * _apart).length()
			if speed > top * 1.0001:
				top = speed
				hit.best = look
		if hit.normal == Vector3.ZERO: # the hand is in it: the place is where the weapon comes out, or the point if it does not
			var out: Dictionary = back.get(rid, hit)
			hit.position = out.position if out.normal != Vector3.ZERO else now * Vector3(0, 0, -hit.along)
			hit.normal = out.normal if out.normal != Vector3.ZERO else now.basis.z
		_describe(hit, holder, from, to, dt)
		_held.append(hit)
	_held.sort_custom(func(a, b): return a.reach < b.reach)


# Everything a weapon goes through between two places on it, each with the place where it goes in.
func _along(space: PhysicsDirectSpaceState3D, ray: PhysicsRayQueryParameters3D, now: Transform3D, start: float, end: float, skip: Array[RID]) -> Dictionary:
	var all := {}
	var without := skip.duplicate()
	ray.from = now * Vector3(0, 0, -start)
	ray.to = now * Vector3(0, 0, -end)
	ray.hit_from_inside = true
	while true:
		ray.exclude = without
		var hit := space.intersect_ray(ray)
		if hit.is_empty(): break
		hit.reach = start + signf(end - start) * ray.from.distance_to(hit.position)
		all[hit.rid] = hit
		without.append(hit.rid)
	ray.hit_from_inside = false
	return all


# Strikes what has been held long enough, the nearest first. Whatever is still held when a swing is stopped was behind
# that and is safe.
func _let_go(space: PhysicsDirectSpaceState3D, ray: PhysicsRayQueryParameters3D, exclude: Array[RID], holder: Transform3D, from: Transform3D, to: Transform3D, dt: float) -> void:
	var touched := {}
	for hand in _hands: touched[hand] = _along(space, ray, _was[hand], 0.0, sheet.blade.tip, exclude)
	var due := []
	for held in _held:
		var still: bool = touched[held.hand].has(held.rid)
		if still:
			var place: Dictionary = touched[held.hand][held.rid]
			if place.normal != Vector3.ZERO: # else the hand is in it, and the skin is where it was
				held.position = place.position
				held.normal = place.normal
			_describe(held, holder, from, to, dt)
		if not still or _seen > held.best: due.append(held)
	for held in due:
		for nearer in _held.duplicate():
			if nearer.hand != held.hand or nearer.reach >= held.reach: continue
			if not _strike(nearer): return
		if held in _held and not _strike(held): return


# False when the swing was ended by whoever heard of it. Somebody else may have done away with what was held.
func _strike(held: Dictionary) -> bool:
	var swing := _swing
	_held.erase(held)
	if is_instance_valid(held.collider): struck.emit(held)
	return doing == "swing" and _swing == swing


# `along` marks a ray that looks along the weapon, not after a point of it. The nearest is kept for each thing, but the
# blade goes before the shaft.
func _ray(space: PhysicsDirectSpaceState3D, ray: PhysicsRayQueryParameters3D, from: Vector3, to: Vector3, hand: int, part: Array, along: bool, found: Dictionary, reach := 0.0) -> void:
	ray.from = from
	ray.to = to
	var hit := space.intersect_ray(ray)
	if hit.is_empty(): return
	var way := from.distance_to(hit.position)
	hit.share = 1.0 if along else way / maxf(from.distance_to(to), 1e-6)
	hit.hand = hand
	hit.part = part
	hit.spot = reach
	var other = found.get(hit.rid)
	if other == null or (part[2] and not other.part[2]) or (part[2] == other.part[2] and hit.share < other.share): found[hit.rid] = hit


# When the point that struck had gone that share of its way between two looks. It does not go evenly: a thrust slows down at its end.
func _moment(hit: Dictionary, from: float, to: float) -> float:
	var spot := Vector3(0, 0, -hit.spot)
	var a := _place(hit.hand, from) * spot
	var way := _place(hit.hand, to) * spot - a
	var low := from
	var high := to
	for i in 10:
		var middle := (low + high) / 2.0
		if (_place(hit.hand, middle) * spot - a).dot(way) < hit.share * way.length_squared(): low = middle
		else: high = middle
	return (low + high) / 2.0


# How fast the weapon goes at the point that struck, and the mass behind it there. A free body hit off its centre gives
# way by turning, so the tip strikes with less than the whole weight and a thrust with all of it.
func _describe(hit: Dictionary, holder: Transform3D, from: Transform3D, to: Transform3D, dt: float) -> void:
	var there := holder * _place(hit.hand, clock)
	if not hit.has("along"): hit.along = clampf((hit.position - there.origin).dot(-there.basis.z), hit.part[0], hit.part[1])
	var here := _place(hit.hand, clock) * Vector3(0, 0, -hit.along)
	# Its own way, and what the holder's walking and turning add.
	var speed: Vector3 = holder.basis * _own(hit.hand, hit.along, clock)
	speed += (to.origin - from.origin + to.basis * here - from.basis * here) / dt
	hit.speed = speed.length()
	hit.direction = speed.normalized()
	var arm: Vector3 = -there.basis.z * (hit.along - sheet.body.balance)
	hit.mass = 1.0 / (1.0 / sheet.body.mass + arm.cross(hit.direction).length_squared() / _inertia())
	hit.energy = 0.5 * hit.mass * speed.length_squared()
	var kinds: Array = sheet.kind if sheet.kind is Array else [sheet.kind]
	if not hit.part[2]: hit.kind = "blunt"
	else: hit.kind = "thrust" if _swing.get("thrust", false) and "thrust" in kinds else kinds[0]
	hit.swing = _swing.name


# The way of a point of the weapon in m/s, as the holder sees it.
func _own(hand: int, along: float, time: float) -> Vector3:
	var spot := Vector3(0, 0, -along)
	return (_place(hand, time + 0.001) * spot - _place(hand, time - 0.001) * spot) / 0.002


func _inertia() -> float:
	return sheet.body.get("inertia", sheet.body.mass * pow(sheet.body.length, 2) / 12.0)


# A number of the guard, from the weapon's sheet or else from its set.
func _guard(what: String) -> float:
	return sheet.get("guard", {}).get(what, swings.guard[what])


# The pose a set gives for "idle" or "guard", as a key at `time`.
func _carried(what: String, hand: int, time := 0.0) -> Array:
	var from: Dictionary = swings[what]
	return [time] + from["second" if hand == 1 and from.has("second") else "pose"]


# --- The way of a hand: smooth through its knots in place and speed, and never past them.

func _go(what: String, roads: Array, starts := []) -> void:
	if doing == "guard" and what != "guard" and clock >= _guard("raise"): _rested = _time + _guard("rest")
	for hand in 2:
		if roads[hand].is_empty(): # stays where it is
			var now := _state(hand, clock)
			_roads[hand] = [[0.0, now[0], now[1], Vector3.ZERO, Vector4.ZERO]]
			continue
		var knots: Array = roads[hand].map(func(key): return key if key.size() == 3 else _knot(key))
		_roads[hand] = _road(_state(hand, clock) if starts.is_empty() else starts[hand], knots)
	doing = what
	clock = 0.0
	_shown = 0.0


# [time, x, y, z, up, left, roll] in seconds, metres and degrees to [time, place, turn].
func _knot(key: Array, slower := 1.0) -> Array:
	var turn := Quaternion(Basis.from_euler(Vector3(deg_to_rad(key[4]), deg_to_rad(key[5]), deg_to_rad(key[6]))))
	return [key[0] * slower, Vector3(key[1], key[2], key[3]), Vector4(turn.x, turn.y, turn.z, turn.w)]


func _road(start: Array, knots: Array, after := 0.0) -> Array:
	var road := [[after] + start]
	for knot in knots:
		var turn: Vector4 = knot[2]
		if turn.dot(road[-1][2]) < 0.0: turn = -turn # the short way round
		road.append([after + knot[0], knot[1], turn, Vector3.ZERO, Vector4.ZERO])
	for i in range(1, road.size() - 1):
		var a: Array = road[i - 1]
		var b: Array = road[i]
		var c: Array = road[i + 1]
		for axis in 3: b[3][axis] = _slope(b[0] - a[0], c[0] - b[0], b[1][axis] - a[1][axis], c[1][axis] - b[1][axis])
		for axis in 4: b[4][axis] = _slope(b[0] - a[0], c[0] - b[0], b[2][axis] - a[2][axis], c[2][axis] - b[2][axis])
	return road


# Fritsch and Carlson's rule: flat where the way turns back, otherwise the weighted harmonic mean of both sides.
static func _slope(t: float, u: float, x: float, y: float) -> float:
	if x * y <= 0.0: return 0.0
	return 3.0 * (t + u) / ((t + 2.0 * u) * t / x + (2.0 * t + u) * u / y)


# [place, turn, speed, turning] at a time.
func _state(hand: int, time: float) -> Array:
	var road: Array = _roads[hand]
	var i := 1
	while i < road.size() and road[i][0] < time: i += 1
	if i >= road.size(): return [road[-1][1], road[-1][2], Vector3.ZERO, Vector4.ZERO]
	var a: Array = road[i - 1]
	var b: Array = road[i]
	var h: float = b[0] - a[0]
	var s: float = clampf((time - a[0]) / h, 0.0, 1.0)
	var over := s * s * (3.0 - 2.0 * s)
	var out := s * (1.0 - s) * (1.0 - s) * h
	var in_ := s * s * (s - 1.0) * h
	var over_ := 6.0 * s * (1.0 - s) / h
	var out_ := (1.0 - s) * (1.0 - 3.0 * s)
	var in__ := s * (3.0 * s - 2.0)
	var turn: Vector4 = a[2] + (b[2] - a[2]) * over + a[4] * out + b[4] * in_
	var turning: Vector4 = (b[2] - a[2]) * over_ + a[4] * out_ + b[4] * in__
	var size := turn.length()
	turn /= size
	turning = (turning - turn * turn.dot(turning)) / size
	return [a[1] + (b[1] - a[1]) * over + a[3] * out + b[3] * in_, turn, (b[1] - a[1]) * over_ + a[3] * out_ + b[3] * in__, turning]


func _place(hand: int, time: float) -> Transform3D:
	var at := _state(hand, time)
	return Transform3D(Basis(Quaternion(at[1].x, at[1].y, at[1].z, at[1].w)), at[0])
