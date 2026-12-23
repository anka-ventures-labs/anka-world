extends RefCounted
## A round caged bulkhead lamp, as fixed to piers, quays and tunnels.
##
## The lamp faces +Z and its back plate sits at the origin. Surface 0 is the
## painted casting and guard, surface 1 the glass. Glass alpha rises toward
## the lamp behind it, so a lit dome is brightest in the middle.

const Shapes := preload("shapes.gd")
const DEFAULT := {
	"diameter": 0.28, "depth": 0.15, "rim": 0.03,
	"case_color": "e9e6db", "glass_color": "e8c98a",
	# Guard bars across the glass, in degrees from level.
	"bars": [0.0, 90.0], "bar": 0.011,
}


static func profile(style: Dictionary) -> Dictionary:
	return DEFAULT.merged(style, true)


static func build(style: Dictionary, case: Material = null, glass: Material = null, sides := 28) -> ArrayMesh:
	var p := profile(style)
	var body := Shapes.new()
	var dome := Shapes.new()
	var r: float = p.diameter * 0.5
	var lip: float = p.depth * 0.42
	var paint := Color(p.case_color)
	var inner: float = r - p.rim
	body.turned(Transform3D.IDENTITY, PackedVector2Array([
		Vector2(r * 0.93, 0.0), Vector2(r * 0.95, lip * 0.55), Vector2(r, lip * 0.7), Vector2(r, lip * 0.95),
		Vector2(r - 0.006, lip + 0.004), Vector2(inner + 0.004, lip + 0.004), Vector2(inner, lip), Vector2(inner - 0.002, lip - 0.02)]), sides, paint)
	var bulge: float = p.depth - lip - p.bar * 2.0
	var rows := []
	var tints := []
	for j in 8:
		var a := PI * 0.5 * j / 7.0
		var ring := PackedVector3Array()
		var row := PackedColorArray()
		var tint := Color(p.glass_color)
		tint.a = 0.35 + 0.65 * sin(a)
		for k in sides + 1:
			var b := TAU * k / sides
			ring.append(Vector3(cos(b) * cos(a) * inner, sin(b) * cos(a) * inner, lip - 0.004 + sin(a) * bulge))
			row.append(tint)
		rows.append(ring)
		tints.append(row)
	dome.skin(rows, Color.WHITE, true, tints)
	for angle in p.bars:
		var across := Vector3.RIGHT.rotated(Vector3.BACK, deg_to_rad(angle))
		var path := PackedVector3Array()
		for k in 13:
			var a := PI * k / 12.0
			path.append(across * cos(a) * (r - p.rim * 0.4) + Vector3(0, 0, lip + sin(a) * (bulge + p.bar)))
		body.tube(path, PackedFloat32Array([p.bar * 0.5]), 6, paint)
	var mesh := ArrayMesh.new()
	body.add_to(mesh, case)
	dome.add_to(mesh, glass)
	return mesh
