extends RefCounted
## Plain things to hold and to sit in, for tests and pictures. The measures of
## the car are Wanderlust's (metres, driver's side -x, forward -z).

const CAR := {"wheel": Vector3(-0.398, 1.031, -0.392), "tilt": -0.29, "radius": 0.18, "section": 0.0185,
	"seat": Vector3(-0.394, 0.62, 0.083), "left": PI - 0.273, "right": 0.273,
	"pedals": {"Left": Vector3(-0.539, 0.32, -0.47), "Right": Vector3(-0.251, 0.32, -0.47)}, "sill": Vector3(-0.881, 1.06, -0.255)}
## A paper cup: half its thickness where it is held, the height and radius of the rim.
const CUP := {"radius": 0.036, "rim": Vector3(0, 0.104, 0), "mouth": 0.041, "grip": Vector3(0, 0.055, 0)}


static func paint(color: Color, rough := 0.6) -> StandardMaterial3D:
	var out := StandardMaterial3D.new()
	out.albedo_color = color
	out.roughness = rough
	return out


static func solid(mesh: Mesh, color: Color, at := Transform3D.IDENTITY, rough := 0.6) -> MeshInstance3D:
	var out := MeshInstance3D.new()
	out.mesh = mesh
	out.material_override = paint(color, rough)
	out.transform = at
	return out


static func cup() -> Node3D:
	var out := Node3D.new()
	out.name = "Cup"
	var side := CylinderMesh.new()
	side.height = CUP.rim.y
	side.top_radius = CUP.mouth - 0.001
	side.bottom_radius = 0.029
	side.cap_top = false
	out.add_child(solid(side, Color("e9e2d5"), Transform3D(Basis(), Vector3(0, CUP.rim.y / 2, 0))))
	out.get_child(0).material_override.cull_mode = BaseMaterial3D.CULL_DISABLED
	var lip := TorusMesh.new()
	lip.inner_radius = CUP.mouth - 0.003
	lip.outer_radius = CUP.mouth + 0.001
	out.add_child(solid(lip, Color("e9e2d5"), Transform3D(Basis(), CUP.rim)))
	var drink := CylinderMesh.new()
	drink.height = 0.002
	drink.top_radius = 0.037
	drink.bottom_radius = 0.037
	out.add_child(solid(drink, Color("2b1608"), Transform3D(Basis(), Vector3(0, 0.082, 0)), 0.1))
	var band := CylinderMesh.new()
	band.height = 0.045
	band.top_radius = 0.0368
	band.bottom_radius = 0.0335
	band.cap_top = false
	band.cap_bottom = false
	out.add_child(solid(band, Color("8a5a34"), Transform3D(Basis(), Vector3(0, 0.055, 0)), 0.9))
	return out


static func chair() -> Node3D:
	var out := Node3D.new()
	out.name = "Chair"
	var top := BoxMesh.new()
	top.size = Vector3(0.46, 0.04, 0.44)
	out.add_child(solid(top, Color("7a5638"), Transform3D(Basis(), Vector3(0, -0.02, 0.03))))
	var rest := BoxMesh.new()
	rest.size = Vector3(0.46, 0.4, 0.03)
	out.add_child(solid(rest, Color("7a5638"), Transform3D(Basis(), Vector3(0, 0.27, -0.2))))
	return out


static func car() -> Node3D:
	var out := Node3D.new()
	out.name = "Car"
	var cushion := BoxMesh.new()
	cushion.size = Vector3(0.5, 0.12, 0.5)
	out.add_child(solid(cushion, Color("3b3d42"), Transform3D(Basis(), CAR.seat + Vector3(0, -0.06, -0.08))))
	var back := BoxMesh.new()
	back.size = Vector3(0.48, 0.66, 0.1)
	out.add_child(solid(back, Color("3b3d42"), Transform3D(Basis(Vector3.RIGHT, 0.3), CAR.seat + Vector3(0, 0.3, 0.28))))
	var wheel := Node3D.new()
	wheel.name = "Wheel"
	wheel.transform = Transform3D(Basis(Vector3.RIGHT, CAR.tilt), CAR.wheel)
	out.add_child(wheel)
	var rim := TorusMesh.new()
	rim.inner_radius = CAR.radius - CAR.section
	rim.outer_radius = CAR.radius + CAR.section
	rim.rings = 96
	wheel.add_child(solid(rim, Color("1d1e21"), Transform3D(Basis(Vector3.RIGHT, PI / 2), Vector3.ZERO), 0.5))
	var spoke := BoxMesh.new()
	spoke.size = Vector3(CAR.radius * 2, 0.03, 0.012)
	wheel.add_child(solid(spoke, Color("1d1e21"), Transform3D(Basis(), Vector3(0, 0, -0.01)), 0.5))
	var pan := BoxMesh.new()
	pan.size = Vector3(0.7, 0.02, 0.5)
	out.add_child(solid(pan, Color("55575c"), Transform3D(Basis(Vector3.RIGHT, 0.45), Vector3(-0.395, 0.29, -0.49))))
	return out


## The seat's frame for a driver, who faces -Z in the car.
static func driver() -> Transform3D:
	return Transform3D(Basis(Vector3.UP, PI) * Basis(Vector3.RIGHT, -0.16), CAR.seat)


static func scene(kind: String, into: Node3D, who: Node3D) -> void:
	if "cup" in kind:
		var held := cup()
		into.add_child(held)
		who.carry(held, Transform3D(Basis(), CUP.grip), CUP.radius, {"rim": CUP.rim, "mouth": CUP.mouth})
	if "chair" in kind:
		var where := chair()
		where.position = Vector3(0, 0.45, 0)
		into.add_child(where)
		who.sit(where)
	if kind == "car":
		var where := car()
		where.position = Vector3(0.398, 0, 0)
		where.rotation.y = PI
		where.position = Vector3(-0.394, 0, 0)
		into.add_child(where)
		who.drive(where, driver(), where.get_node("Wheel"), {"radius": CAR.radius, "section": CAR.section,
			"hands": {"Left": CAR.left, "Right": CAR.right}, "pedals": CAR.pedals, "pitch": -0.45})


## Turn the wheel, radians to the driver's right.
static func steer(into: Node3D, angle: float) -> void:
	var wheel: Node3D = into.get_node("Car/Wheel")
	wheel.basis = Basis(Vector3.RIGHT, CAR.tilt) * Basis(Vector3.BACK, -angle)


## Height of the ground by the car: street, sill, then the car's floor, with
## slopes for the feet to find their way over.
static func ground(car_at: Transform3D) -> Callable:
	var back := car_at.affine_inverse()
	return func(p: Vector3) -> float:
		var x := (back * p).x
		var out := smoothstep(-1.12, -0.93, x) * 0.40
		return lerpf(out, 0.30, smoothstep(-0.66, -0.5, x)) * (1.0 if absf((back * p).z + 0.2) < 1.0 else 0.0)


## Longer actions at a moment `t`, for pictures and measurements.
static func act(kind: String, into: Node3D, who: Node3D, t: float) -> void:
	var where: Node3D = into.get_node_or_null("Car")
	match kind:
		"board", "leave":
			if where == null:
				where = car()
				where.transform = Transform3D(Basis(Vector3.UP, PI), Vector3(-0.394, 0, 0))
				into.add_child(where)
				var sill := BoxMesh.new()
				sill.size = Vector3(0.24, 0.12, 1.1)
				where.add_child(solid(sill, Color("8c2f24"), Transform3D(Basis(), Vector3(-0.78, 0.325, -0.1))))
				var pan := BoxMesh.new()
				pan.size = Vector3(0.6, 0.02, 1.0)
				where.add_child(solid(pan, Color("55575c"), Transform3D(Basis(), Vector3(-0.38, 0.29, -0.3))))
			who.floor_at = ground(where.global_transform)
			who.board(where, driver(), t, "BoardIn" if kind == "board" else "BoardOut")
		"window":       # hand off the wheel, on the sill, reaching out, leaning out
			var stage := clampi(int(t), 0, 4)
			who.lean = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3(-0.05, 0.15, -0.3), Vector3(-0.12, 0.25, -0.6)][stage]
			var wheel: Node3D = where.get_node("Wheel")
			if stage == 0: who.hold_wheel("Left", wheel, CAR.left, CAR.radius, CAR.section)
			elif stage == 1: who.reach("Left", where, Transform3D(Basis(), CAR.sill + Vector3(0.1, 0.16, 0.05)), 0.03, {"flat": true})
			else: who.reach("Left", where, Transform3D(Basis(), CAR.sill + Vector3([0, 0, 0.0, -0.09, -0.14][stage], 0, [0, 0, 0.0, -0.1, -0.09][stage])), 0.03, {"flat": true})
			who.hold_wheel("Right", wheel, CAR.right if stage < 3 else [1.48, 2.2][stage - 3], CAR.radius, CAR.section)
		"drive_sip":
			if not who.hands.has("Right") or not who.hands.Right.carry:
				var held := cup()
				into.add_child(held)
				who.carry(held, Transform3D(Basis(), CUP.grip), CUP.radius, {"rim": CUP.rim, "mouth": CUP.mouth})
			who.sip_at(t)
		"pick_up", "put_down":
			if into.get_child_count() == 0:
				var slab := BoxMesh.new()
				slab.size = Vector3(1.6, 0.05, 0.5)
				into.add_child(solid(slab, Color("b9b2a6"), Transform3D(Basis(), Vector3(0, 1.045, 0.62))))
				var held := cup()
				held.position = Vector3(-0.18, 1.07, 0.52)
				into.add_child(held)
				if kind == "pick_up": who.pick_up(held, Transform3D(Basis(), CUP.grip), CUP.radius, {"rim": CUP.rim, "mouth": CUP.mouth})
				else:
					who.carry(held, Transform3D(Basis(), CUP.grip), CUP.radius, {"rim": CUP.rim, "mouth": CUP.mouth})
					who.put_down(Transform3D(Basis(), Vector3(-0.1, 1.07, 0.66)))
