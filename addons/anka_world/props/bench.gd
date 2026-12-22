extends RefCounted
## A slatted bench on cast ends, the kind found on piers, promenades and
## station platforms.
##
## Built from a record, so a town's own bench is a measured outline and a
## few sizes. The sitter faces +Z. x runs along the bench. The origin is on
## the ground under the middle of the seat.

const Shapes := preload("shapes.gd")
const DEFAULT := {
	# Bays between supports, and the length of each.
	"bays": 1, "bay": 1.2,
	# Top of the seat at its front edge, and how far it falls to the back.
	"seat_height": 0.45, "seat_fall": 2.5,
	"end_width": 0.09, "end_color": "c9c2b4",
	# Outline of a cast end as [z, y].
	"end": [[-0.30, 0.0], [-0.30, 0.86], [-0.22, 0.88], [-0.14, 0.44], [0.30, 0.45], [0.34, 0.0], [0.2, 0.0], [0.12, 0.18], [-0.08, 0.18], [-0.16, 0.0]],
	# Slats: width, thickness and the front edge of each on the seat (z) and
	# the lower edge on the back (y).
	"slat_color": "24508a", "slat_overhang": 0.03,
	"seat_slats": {"width": 0.13, "thick": 0.038, "at": [0.31, 0.165, 0.02]},
	"back_slats": {"width": 0.12, "thick": 0.038, "at": [0.52, 0.65, 0.77], "foot": [-0.14, 0.44], "head": [-0.22, 0.88]},
}


static func profile(style: Dictionary) -> Dictionary:
	return DEFAULT.merged(style, true)


## Where the seat meets a sitter's hips: x along, on top of the slats.
static func seat(style: Dictionary, x := 0.0) -> Vector3:
	var p := profile(style)
	return Vector3(x, p.seat_height - 0.14 * tan(deg_to_rad(p.seat_fall)), p.seat_slats.at[1] - p.seat_slats.width * 0.5)


## Total length including the outer ends.
static func length(style: Dictionary) -> float:
	var p := profile(style)
	return p.bays * p.bay + p.end_width


## Surface 0 is the cast ends, surface 1 the slats. Slat alpha is 1 where
## people wear the paint: the seat and the top of the back.
static func build(style: Dictionary, cast: Material = null, paint: Material = null) -> ArrayMesh:
	var p := profile(style)
	var ends := Shapes.new()
	var slats := Shapes.new()
	var outline := PackedVector2Array()
	for q in p.end:
		outline.append(Vector2(q[0], q[1]))
	var left: float = -0.5 * p.bays * p.bay
	for i in p.bays + 1:
		ends.plate(Transform3D(Basis.IDENTITY, Vector3(left + i * p.bay, 0, 0)), outline, p.end_width, Color(p.end_color), 0.012)
	var tint := Color(p.slat_color)
	var long: float = p.bay - 0.006
	var fall := deg_to_rad(p.seat_fall)
	for i in p.bays:
		var x: float = left + (i + 0.5) * p.bay
		for front in p.seat_slats.at:
			var z: float = front - p.seat_slats.width * 0.5
			var y: float = p.seat_height - (p.seat_slats.at[0] - z) * tan(fall) - p.seat_slats.thick * 0.5
			tint.a = 1.0
			_slat(slats, Transform3D(Basis(Vector3.RIGHT, -fall), Vector3(x, y, z)), Vector3(long, p.seat_slats.thick, p.seat_slats.width), tint, Vector3.UP, p.end_width)
		var foot := Vector2(p.back_slats.foot[0], p.back_slats.foot[1])
		var head := Vector2(p.back_slats.head[0], p.back_slats.head[1])
		var rise := (head - foot).normalized()
		# Along the rake, and out of it toward the sitter.
		var up := Vector3(0, rise.y, rise.x)
		var out := Vector3(0, -rise.x, rise.y)
		var row := 0
		for low in p.back_slats.at:
			var along: float = (low - foot.y) / rise.y + p.back_slats.width * 0.5
			var c: Vector3 = Vector3(0, foot.y, foot.x) + up * along + out * p.back_slats.thick * 0.5
			row += 1
			tint.a = 0.75 if row == p.back_slats.at.size() else 0.35
			_slat(slats, Transform3D(Basis(Vector3.RIGHT, up, Vector3.RIGHT.cross(up)), c + Vector3(x, 0, 0)), Vector3(long, p.back_slats.width, p.back_slats.thick), tint, Vector3.BACK, p.end_width)
	var mesh := ArrayMesh.new()
	ends.add_to(mesh, cast)
	slats.add_to(mesh, paint)
	return mesh


# One slat and the plugs over its two bolts.
static func _slat(slats: Shapes, frame: Transform3D, size: Vector3, tint: Color, face: Vector3, support: float) -> void:
	slats.bar(frame, size, tint, 0.006)
	var dark := tint.darkened(0.65)
	dark.a = 0.0
	var turn := Basis.IDENTITY if face == Vector3.BACK else Basis(Vector3.RIGHT, -PI / 2)
	var lift := (size.z if face == Vector3.BACK else size.y) * 0.5
	for side in [-1.0, 1.0]:
		var at: Vector3 = Vector3(side * (size.x - support * 0.6) * 0.5, 0, 0) + face * lift
		slats.turned(frame * Transform3D(turn, at), PackedVector2Array([Vector2(0.011, 0.0), Vector2(0.010, 0.0012), Vector2(0.0, 0.0012)]), 8, dark)
