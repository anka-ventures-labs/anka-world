extends RefCounted
# The kick. Momentum decides how fast the gun comes back, the hold how far. Both springs are
# critically damped and solved exactly, so the frame rate does not change them.

var back := 0.0 # metres into the shoulder
var rise := 0.0 # radians the muzzle is up
var turn := 0.0 # radians to the right
var _back := 0.0
var _rise := 0.0
var _turn := 0.0
var hold: Dictionary


# `hold` needs `shoulder` and `aim`, how fast the body takes up the push and the hands bring the
# muzzle down, in 1/s, and `lever`, metres of the bore above the middle of the butt.
func _init(data: Dictionary) -> void:
	hold = data


# Momentum of bullet and powder gas in N s. SAAMI takes the gas of a rifle at 1.75 times the
# bullet's speed. `load.gas` is that number, and 0 where a suppressor or brake holds it back.
static func impulse(load: Dictionary) -> float:
	return load.speed * (load.mass * load.get("pellets", 1) + load.powder * load.get("gas", 1.75))


# `mass` of the gun as carried and `length` in metres from butt to muzzle. `lean` from -1 to 1 is
# how much of the rise goes sideways this time.
func kick(load: Dictionary, mass: float, length: float, lean := 0.0) -> void:
	var push := impulse(load)
	_back += push / mass
	# A rod turning about the shoulder.
	var spin: float = push * hold.lever / (mass * length * length / 3.0)
	_rise += spin
	_turn += spin * lean


func tick(dt: float) -> void:
	var s := _settle(back, _back, hold.shoulder, dt)
	back = s.x
	_back = s.y
	s = _settle(rise, _rise, hold.aim, dt)
	rise = s.x
	_rise = s.y
	s = _settle(turn, _turn, hold.aim, dt)
	turn = s.x
	_turn = s.y


static func _settle(x: float, v: float, w: float, dt: float) -> Vector2:
	var k := v + w * x
	var fade := exp(-w * dt)
	return Vector2((x + k * dt) * fade, (v - w * k * dt) * fade)
