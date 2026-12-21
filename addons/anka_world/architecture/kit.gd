extends RefCounted
## Collects flat-faced solids into one triangle surface.
##
## Every solid is given in a frame's own metres, so a member is written
## once and stands wherever its opening does. Vertex colour carries the
## finish: rgb is the tint, alpha says how metallic it is.

var points := PackedVector3Array()
var normals := PackedVector3Array()
var colors := PackedColorArray()
var indices := PackedInt32Array()
## Solids added so far.
var solids := 0

# Corner k of a solid has bit 0 set on its high x, bit 1 on y, bit 2 on z.
const FACES := [
	[0, 2, 6, 4], [1, 5, 7, 3],  # low x, high x
	[0, 4, 5, 1], [2, 3, 7, 6],  # low y, high y
	[0, 1, 3, 2], [4, 6, 7, 5],  # low z, high z
]
## Face bits for `skip`.
const LOW_X := 1
const HIGH_X := 2
const LOW_Y := 4
const HIGH_Y := 8
const LOW_Z := 16
const HIGH_Z := 32


## A block between two corners. `fall` lowers the top's high-z edge, for a
## sill that sheds water. `skip` leaves out faces nothing can see.
func block(frame: Transform3D, lo: Vector3, hi: Vector3, tint: Color, skip := 0, fall := 0.0) -> void:
	if hi.x - lo.x < 1e-4 or hi.y - lo.y < 1e-4 or hi.z - lo.z < 1e-4:
		return
	var corners := PackedVector3Array()
	corners.resize(8)
	for k in 8:
		var p := Vector3(hi.x if k & 1 else lo.x, hi.y if k & 2 else lo.y, hi.z if k & 4 else lo.z)
		if fall > 0.0 and k & 2 and k & 4:
			p.y -= minf(fall, (hi.y - lo.y) * 0.8)
		corners[k] = frame * p
	var centre := frame * ((lo + hi) * 0.5)
	for f in 6:
		if skip & (1 << f):
			continue
		var a := corners[FACES[f][0]]
		var b := corners[FACES[f][1]]
		var c := corners[FACES[f][2]]
		var d := corners[FACES[f][3]]
		var normal := (b - a).cross(c - a).normalized()
		var out := normal.dot((a + c) * 0.5 - centre) > 0.0
		if not out:
			normal = -normal
		var first := points.size()
		points.append_array([a, b, c, d])
		normals.append_array([normal, normal, normal, normal])
		colors.append_array([tint, tint, tint, tint])
		# The renderer's front faces wind clockwise.
		if out:
			indices.append_array([first, first + 2, first + 1, first, first + 3, first + 2])
		else:
			indices.append_array([first, first + 1, first + 2, first, first + 2, first + 3])
	solids += 1


func is_empty() -> bool:
	return indices.is_empty()


func triangles() -> int:
	return indices.size() / 3


func mesh() -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_INDEX] = indices
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return out
