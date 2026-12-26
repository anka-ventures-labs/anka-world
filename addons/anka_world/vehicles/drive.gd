extends RefCounted
## How a car answers the pedal, the wheel and the handbrake: pull that ends in power, tyres that share their grip between
## braking and turning, weight that moves, slides that can be held, and true rolling at parking speed.
## It proposes a pose on flat ground, -Z forward. The caller decides whether the car may go there (contact.gd).
##
##   var drive := Drive.new(sheet)
##   var next := drive.step(car, pedal, wheel, handbrake, dt)      # pedal and wheel from -1 to 1, wheel 1 is left
##   if free(next): car = next
##   else: drive.stop()

# An electric family car (Tesla Model Y Performance, 2025). From the maker: `axle`, `mass`, `power`, `top`.
# `turn` is the front wheels' lock. The rest was set by driving it: `authority` is what the tyres hold in m/s².
const CAR := {"axle": 2.89, "turn": 0.54, "mass": 1980.0, "power": 350460.0, "top": 69.3, "pull": 7.76, "reverse": 10.0, "backwards": 4.4, "brake": 10.1, "handbrake": 11.2,
	"coast": 1.88, "drag": 0.000162, "roll": 0.127, "authority": 13.4, "bite": 10.0, "front_drive": 0.39, "lever": 0.56}

var car: Dictionary
## Metres a second, below zero when it goes backwards.
var speed := 0.0
## Where it moves to, which differs from where it points when it slides.
var heading := 0.0
var steer := 0.0
var slide := 0.0
# Independent yaw and slip following a collision, managed by driver.gd.
var spin := 0.0
var skidding := false
## Of the front wheels, for the drawing.
var wheel_angle := 0.0


func _init(sheet := {}) -> void:
	car = CAR.merged(sheet, true)


static func forward(yaw: float) -> Vector3:
	return Vector3(-sin(yaw), 0, -cos(yaw))


## 1 where the rear tyres simply roll along the car's middle, 0 from 27 km/h on.
static func parking(at: float) -> float:
	return 1.0 - smoothstep(4.2, 7.5, absf(at))


func stop(yaw := heading) -> void:
	speed = 0.0
	slide = 0.0
	spin = 0.0
	skidding = false
	heading = yaw


## `wet` from 0 to 1. Above `limit` it slows down by itself, as with a tired driver or a flat battery.
func step(pose: Transform3D, pedal: float, wheel: float, hand: bool, dt: float, wet := 0.0, limit := INF) -> Transform3D:
	if dt <= 0.0: return pose
	var rate := 20.0 if wheel == 0.0 else (14.0 if steer * wheel < 0.0 else 8.0)
	steer = wheel + (steer - wheel) * exp(-rate * dt)
	var v := absf(speed)
	var grip := 1.0 - 0.24 * wet
	var brake: float = car.roll + car.drag * v * v + (8.0 if v > minf(limit, car.top) else 0.0)
	var pull := 0.0
	if hand: brake += car.handbrake * grip
	elif pedal * speed < 0.0: brake += car.brake * grip
	elif pedal == 0.0: brake += minf(v * 2.0, car.coast)
	else: pull = pedal * (minf(car.pull * grip, car.power / car.mass / maxf(v, 1.0)) if pedal > 0.0 else float(car.backwards))
	var to := clampf(move_toward(speed, 0.0, dt * brake) + dt * pull, -car.reverse, car.top)
	var gained := (to - speed) / dt
	var carry := slide * steer > 0.0 and pedal > 0.0
	var target := 0.0
	if hand or carry: target = signf(steer) * clampf((absf(steer) - 0.16) / 0.42, 0.0, 1.0) * clampf((speed - 4.0) / 5.0, 0.0, 1.0)
	rate = 12.0 if hand else (5.0 if carry else (16.0 if slide * steer < 0.0 else 8.0))
	slide = target + (slide - target) * exp(-rate * dt)
	if absf(slide) < 0.012: slide = 0.0
	var sliding := absf(slide)
	v = absf(to)
	# The faster, the less a turned wheel can do.
	var lock := tan(car.turn)
	var ratio: float = v * v * lock / (car.authority * car.axle)
	wheel_angle = steer * atan(lock / sqrt(1.0 + ratio * ratio))
	var capacity: float = car.authority * (1.0 - 0.21 * wet)
	var front := capacity * (0.5 - clampf(gained * car.lever / (9.81 * car.axle), -0.27, 0.27))
	var rear := capacity - front
	var share: float = 0.37 if hand else (0.68 if gained * to < 0.0 else float(car.front_drive))
	var a := minf(front, absf(gained) * share)
	var b := minf(rear, absf(gained) * (1.0 - share))
	var lateral := sqrt(maxf(0.0, front * front - a * a)) + sqrt(maxf(0.0, rear * rear - b * b)) * (0.12 if hand else 1.0 - 0.82 * sliding)
	var available := maxf(capacity * 0.48, lateral)
	var cap := (capacity * 1.55 if hand else available + capacity * 0.76 * sliding) / maxf(5.0, v)
	var omega: float = to * tan(wheel_angle) / car.axle
	var was := pose.basis.get_euler().y
	var yaw := was + clampf(omega * (1.65 if hand else 1.0 + 0.48 * sliding), -cap, cap) * dt
	var slip := angle_difference(heading, yaw)
	# Once stopped, relax the slip without turning the parked car.
	if not hand and to != 0.0 and absf(slip) > 0.045:
		var correction := (slip - clampf(slip, -0.045, 0.045)) * (1.0 - exp(-4.5 * (1.0 - absf(steer)) * dt))
		yaw -= correction
		slip -= correction
	var response: float = 3.0 if hand else (10.0 + car.bite) * (1.0 - 0.22 * wet)
	var follow := (slip - (0.0 if hand else slide * 0.265)) * (1.0 - exp(-response * dt))
	var most := (capacity * 0.43 if hand else available * 1.55) * dt / maxf(3.0, v)
	heading += slip - clampf(slip - clampf(follow, -most, most), -0.38, 0.38)
	to += (signf(gained) * (a + b) - gained) * dt
	speed = to * exp(-absf(sin(slip)) * dt * (1.2 if hand else 0.38 - 0.17 * sliding))
	var travel := speed * dt
	var motion := forward(heading) * travel
	var weight := parking(speed) * (1.0 - sliding)
	if weight > 0.0 and not hand:
		# Integrate at the rear axle, then return to the middle. The midpoint avoids dividing by a radius.
		var half := (yaw - was) * 0.5
		var chord := sin(half) / half if absf(half) > 0.00001 else 1.0
		motion = motion.lerp(forward(was + half) * travel * chord + (forward(yaw) - forward(was)) * (car.axle * 0.5), weight)
	return Transform3D(Basis(Vector3.UP, yaw), pose.origin + motion)
