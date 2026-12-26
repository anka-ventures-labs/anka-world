extends RefCounted
## Traffic where somebody can see it. A town holds thousands of lanes and a player sees a few of them, so the same vehicles
## turn up ahead, out of sight, and leave once they are far behind.
##
##   var around := Around.new()
##   around.setup(traffic, [{"length": 4.5, "width": 1.85, "share": 2.0, "model": "van"}], 7)
##   around.count = 80
##   around.fill(camera.position)                    # at once, for a first picture
##   around.step(dt, camera.position)                # every frame, before traffic.step()
##
## Traffic asks `traffic.unseen` where nobody looks, and so does this. Vehicles that others added, such as the player's own
## car or a bus on its route, are left alone.

const Traffic := preload("traffic.gd")
# Metres of lane between two places where one may turn up.
const APART := 18.0
const CELL := 64.0

signal came(vehicle: Dictionary)
signal left(vehicle: Dictionary)

var traffic: Traffic
var kinds: Array = []
## How many there should be, and how far from the eye they turn up and leave.
var count := 60
var near := 70.0
var far := 380.0
## How much busier one sort of road is than another, by the map's `kind` of it.
var busy := {}
## Those that are here because of this.
var mine: Array[Dictionary] = []
var turned_up := 0
var _random := RandomNumberGenerator.new()
var _spots := {}
var _total := 0.0
var _most := 1.0
var _turn := 0


func setup(among: Traffic, sorts: Array, seed_ := 1) -> void:
	traffic = among
	kinds = sorts.map(func(k): return Traffic.kind(k))
	_random.seed = seed_
	mine.clear()
	_spots.clear()
	_total = 0.0
	for k in kinds:
		_total += k.share
		# Finding out where it fits takes a while the first time.
		traffic.fits(0, k)
	_most = 0.001
	var net := traffic.net
	for id in net.lanes.size():
		if net.is_turn(id) or net.length(id) < 8.0: continue
		var weight: float = busy.get(net.lanes[id].get("kind", ""), 1.0)
		if weight <= 0.0: continue
		_most = maxf(_most, weight)
		var n := maxi(1, floori(net.length(id) / APART))
		for i in n:
			var s := (i + 0.5) * net.length(id) / n
			var p := net.point(id, s)
			var cell := Vector2i(floori(p.x / CELL), floori(p.z / CELL))
			if not _spots.has(cell): _spots[cell] = []
			_spots[cell].append([id, s, weight, p])


func pick() -> Dictionary:
	var at := _random.randf() * _total
	for k in kinds:
		at -= k.share
		if at < 0.0: return k
	return kinds[-1]


# One more, between two distances from the eye. Nothing if no place was found in a few tries.
func _one(eye: Vector3, low: float, high: float, hidden: bool) -> bool:
	for go in 12:
		var k := pick()
		# Evenly over the ground, so that a crossing does not get more than a street.
		var out := sqrt(lerpf(low * low, high * high, _random.randf()))
		var p := eye + Vector3(out, 0, 0).rotated(Vector3.UP, _random.randf() * TAU)
		var spots: Array = _spots.get(Vector2i(floori(p.x / CELL), floori(p.z / CELL)), [])
		if spots.is_empty(): continue
		var spot: Array = spots[_random.randi() % spots.size()]
		if _random.randf() * _most > spot[2] or not traffic.fits(spot[0], k): continue
		var away := Vector2(spot[3].x - eye.x, spot[3].z - eye.z).length()
		if away < low or away > high or (hidden and not traffic.unseen.call(spot[3])): continue
		var v := traffic.add(k, spot[0], spot[1])
		if v.is_empty(): continue
		mine.append(v)
		turned_up += 1
		came.emit(v)
		return true
	return false


func fill(eye: Vector3) -> void:
	_leave(eye, true)
	for i in count * 6:
		if mine.size() >= count: break
		_one(eye, 12.0, far, false)


func step(_dt: float, eye: Vector3) -> void:
	_leave(eye, false)
	# One a frame is soon enough, and is never felt.
	if mine.size() < count: _one(eye, near, far, true)


func _leave(eye: Vector3, at_once: bool) -> void:
	_turn += 1
	for i in range(mine.size() - 1, -1, -1):
		var v := mine[i]
		# Whoever is far enough off has been so for a while: an eighth of them is asked in each frame, and whoever is away already at once.
		if not at_once and not v.away and (v.id + _turn) % 8: continue
		var p := traffic.pose(v).origin
		var away := Vector2(p.x - eye.x, p.z - eye.z).length()
		if not v.away:
			if away < far + 40.0 and (mine.size() <= count or away < near): continue
			if not at_once and not traffic.unseen.call(p): continue
		mine.remove_at(i)
		traffic.remove(v)
		left.emit(v)
