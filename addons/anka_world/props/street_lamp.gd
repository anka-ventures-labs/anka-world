extends RefCounted
## A street lamp: a tapered pole, a bent arm and a flat head, from a few measures. The foot is at the origin and the arm reaches towards -Z.
##
##   var mesh := StreetLamp.build({"height": 9.5, "arm": 2.3}, steel, glass)      # props/lamp_glass.gdshader for the glass
##   light.transform = place * StreetLamp.lens({"height": 9.5, "arm": 2.3})       # a SpotLight3D shines out of it, down
##
## Read the height and the arm's end off a laser survey: a post stands out of it as a row of points.

const Shapes := preload("shapes.gd")
const STYLE := {
	"height": 9.5, "arm": 2.3, "rise": 0.55, "foot": 0.105, "top": 0.055, "base": Vector2(0.36, 0.045), "head": Vector3(0.32, 0.09, 0.62), "tint": Color("8d9293"),
}


static func build(style := {}, steel: Material = null, glass: Material = null) -> ArrayMesh:
	var row: Dictionary = STYLE.merged(style, true)
	var solid := Shapes.new()
	var bend: float = row.height - row.rise
	solid.bar(Transform3D(Basis.IDENTITY, Vector3(0, row.base.y * 0.5, 0)), Vector3(row.base.x, row.base.y, row.base.x), row.tint, 0.006)
	solid.tube(PackedVector3Array([Vector3(0, row.base.y, 0), Vector3(0, bend, 0)]), PackedFloat32Array([row.foot, row.top]), 14, row.tint)
	reach_out(solid, row)
	var mesh := ArrayMesh.new()
	solid.add_to(mesh, steel)
	var pane := Shapes.new()
	pane.bar(Transform3D(Basis.IDENTITY, lens(style).origin + Vector3(0, 0.004, 0)), Vector3(row.head.x * 0.8, 0.012, row.head.z * 0.7), Color.WHITE, 0.003)
	pane.add_to(mesh, glass)
	return mesh


## Only the arm and its head, for a lamp on a mast that carries other things too, such as the lights of streets/signals.gd.
static func reach_out(solid: Shapes, style := {}) -> void:
	var row: Dictionary = STYLE.merged(style, true)
	var bend: float = row.height - row.rise
	var path := PackedVector3Array()
	var radii := PackedFloat32Array()
	for i in 9:
		var t := i / 8.0
		# Up out of the pole and level at the head.
		path.append(Vector3(0, bend + row.rise * sin(t * PI * 0.5), -row.arm * (1.0 - cos(t * PI * 0.5)) * 0.35 - row.arm * 0.65 * t))
		radii.append(lerpf(row.top * 0.8, 0.024, t))
	solid.tube(path, radii, 10, row.tint)
	var head: Vector3 = row.head
	solid.bar(Transform3D(Basis.IDENTITY, Vector3(0, row.height, -row.arm - head.z * 0.5 + 0.1)), head, row.tint, 0.02)


## Where the light comes out, looking down.
static func lens(style := {}) -> Transform3D:
	var row: Dictionary = STYLE.merged(style, true)
	return Transform3D(Basis(Vector3.RIGHT, -PI * 0.5), Vector3(0, row.height - row.head.y * 0.5 - 0.006, -row.arm - row.head.z * 0.5 + 0.1))
