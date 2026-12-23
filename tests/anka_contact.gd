extends SceneTree
## Cars that touch things, on made-up ground: nothing here knows a road.

const Contact := preload("res://addons/anka_world/vehicles/contact.gd")
const WayBack := preload("res://addons/anka_world/vehicles/way_back.gd")
const HALF := Vector2(1.0, 2.4)
var failed := false


func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func pose(x: float, z: float, yaw := 0.0) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, yaw), Vector3(x, 0, z))


## Clear of a wall along x = `wall`, on its left.
func beside(wall: float) -> Callable:
	return func(t: Transform3D) -> bool:
		return t.origin.x + absf(t.basis.x.x) * HALF.x + absf(t.basis.z.x) * HALF.y < wall


## Clear of a thin post at the origin.
func round_post(t: Transform3D) -> bool:
	var at := Vector3.ZERO * t
	return Vector2(maxf(absf(at.x) - HALF.x, 0), maxf(absf(at.z) - HALF.y, 0)).length() > 0.1


func _initialize() -> void:
	var open := func(_t): return true
	var o := Contact.overlap(pose(0, 0), pose(1.5, 0.3), HALF)
	check(absf(o.depth - 0.5) < 0.0001 and o.normal.is_equal_approx(Vector3.RIGHT), "Side by side")
	check(Contact.overlap(pose(0, 0), pose(0, -5), HALF).depth < -0.19, "Apart")
	o = Contact.overlap(pose(0, 0), pose(0, -4), HALF, Vector2(1.2, 3.0))
	check(absf(o.depth - 1.4) < 0.0001 and o.normal.is_equal_approx(Vector3.FORWARD), "A longer one ahead")

	# Fast, slow, forwards and backwards into standing and moving cars.
	for speed: float in [30.0, 6.0, 1.0, -4.0]:
		for other: Vector3 in [Vector3.ZERO, Vector3(0, 0, -8), Vector3(0, 0, 14)]:
			var ahead := pose(0.4, -4.7 * signf(speed), 0.2)
			o = Contact.overlap(pose(0, 0), ahead, HALF)
			var hit := Contact.impact(pose(0, 0), Vector3.FORWARD, speed, 2000, ahead, other, 1700, o.normal)
			check(hit.speed * speed > 0 and absf(hit.speed) >= 0.739 * absf(speed), "Never stopped or turned back")
			check(absf(hit.speed) <= absf(speed), "Never sped up")
			if hit.closing > 0.1: check(hit.velocity.dot(o.normal) > other.dot(o.normal) * 0.45, "Shoved away")
			if hit.closing > 0.1: check(hit.velocity.dot(Vector3.RIGHT) > 0.5, "And off to the side it was on")
			var free := beside(3.0)
			var out := Contact.push_aside(pose(0, 0), Vector3.FORWARD * signf(speed), speed, ahead, HALF, free)
			check(not out.is_empty() and Contact.overlap(pose(0, 0), out.pose, HALF).depth < 0, "Out of the way")
			var state := {"velocity": out.velocity, "spin": out.spin}
			var at: Transform3D = out.pose
			for i in 400:
				at = Contact.coast(at, state, 1.0 / 60, free)
				check(free.call(at), "Stays off the wall")
			check(state.velocity == Vector3.ZERO, "Comes to rest")
	check(Contact.push_aside(pose(0, 0), Vector3.FORWARD, 5, pose(0, -4.7), HALF, func(_t): return false).is_empty(), "Pinned")

	# Full throttle at a wall from every angle, both gears, at 30 and 120 frames.
	for rate in [30, 120]:
		for gear: float in [1.0, -1.0]:
			for degrees in range(-88, 89, 8):
				var free := beside(4.0)
				var yaw := -PI / 2 + deg_to_rad(degrees)
				if gear < 0: yaw += PI
				var at := pose(0, 0, yaw)
				var from := at.origin
				var speed := 9.0
				var along := 0.0 if absf(angle_difference(yaw + (PI if gear < 0 else 0.0), 0)) < PI / 2 else PI
				if gear < 0: along += PI
				for i in rate * 4:
					speed = minf(9.0, speed + 4.0 / rate)
					var way := Contact.forward(at.basis.get_euler().y) * gear
					var next := Transform3D(at.basis, at.origin + way * speed / rate)
					if not free.call(next):
						var slid := Contact.brush(at, way * speed / rate, along, 1.0 / rate, free)
						check(not slid.is_empty(), "A way on at %d degrees" % degrees)
						if slid.is_empty(): break
						next = slid.pose
						speed *= slid.share
					check(free.call(next), "Never through the wall")
					at = next
				check(absf(at.origin.z - from.z) > (2.4 if absi(degrees) < 4 else 6.0), "Not stuck at %d degrees, %d Hz: %.1f m" % [degrees, rate, absf(at.origin.z - from.z)])

	# A post dead ahead, and off centre.
	for off: float in [0.0, 0.3, -0.7, 0.98]:
		var at := pose(off, 6)
		var speed := 8.0
		for i in 60 * 5:
			speed = minf(8.0, speed + 4.0 / 60)
			var way := Contact.forward(at.basis.get_euler().y)
			var next := Transform3D(at.basis, at.origin + way * speed / 60)
			if not round_post(next):
				var slid := Contact.brush(at, way * speed / 60, 0.0, 1.0 / 60, round_post)
				if slid.is_empty(): continue
				next = slid.pose
				speed *= slid.share
			at = next
		check(at.origin.z < -4, "Round a post %.2f off centre: %.1f" % [off, at.origin.z])

	# Nose against a wall across the road: back out and rejoin the lane.
	var street := func(t: Transform3D) -> bool:
		for corner in [Vector3(1, 0, 2.4), Vector3(-1, 0, 2.4), Vector3(1, 0, -2.4), Vector3(-1, 0, -2.4)]:
			var p: Vector3 = t * corner
			if absf(p.x) > 6: return false
		return true
	var clear := func(_t): return false
	for yaw: float in [-1.5, 1.5, 3.0, 0.6]:
		var back := WayBack.new()
		var car := pose(3.4 * -signf(sin(yaw)), 0, yaw)
		check(street.call(car), "Starts clear")
		back.start(car, pose(2, 0), 0.6, street, clear)
		var frames := 0
		while not back.think(12): frames += 1
		check(frames < 30 and not back.plan.is_empty(), "A way back from %.1f" % yaw)
		var speed := 0.0
		for i in 60 * 40:
			if back.plan.is_empty(): break
			var now := back.drive(car, speed, 1.0 / 60)
			car = now.pose
			speed = now.speed
			check(street.call(car), "Drives where it looked")
		check(back.plan.is_empty() and absf(car.origin.x - 2) < 0.7, "Back in lane")
		check(absf(angle_difference(car.basis.get_euler().y, 0)) < 0.3, "Facing along it")
	var none := WayBack.new()
	none.start(pose(0, 0, 1.5), pose(2, 0), 0.6, func(_t): return false, clear)
	check(none.think() and none.plan.is_empty(), "Says so when there is no way")
	check(open.call(pose(0, 0)), "Open ground")
	if not failed: print("anka contact passed")
	quit(1 if failed else 0)
