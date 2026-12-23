extends ReflectionProbe
## What a moving object's paint and glass mirror: the real street around it,
## photographed again as it goes. One face a frame, small, without shadows.
## Only what is on `LAYER` uses it, and nothing on `LAYER` is in the picture.
## A cabin goes on `INSIDE`: it lights itself, and is not in the picture either.

const LAYER := 1 << 9
const INSIDE := 1 << 1
## Metres travelled, or share of light changed, before the picture is stale.
var stride := 1.2
var _at := Vector3.INF
var _turn := Basis()
var _light := 0.0
var _rest := 0


## `extent` is the object's size in metres and `middle` its centre, both in
## the space of the node this is added to.
func setup(extent: Vector3, middle: Vector3) -> void:
	size = extent * Vector3(1.15, 1.5, 1.15) + Vector3.ONE * 0.4
	position = middle
	# Look out from just above the roof, clear of whoever sits inside.
	origin_offset = Vector3(0, extent.y * 0.5 + 0.15, 0)
	box_projection = false
	enable_shadows = false
	max_distance = 260.0
	mesh_lod_threshold = 6.0
	ambient_mode = AMBIENT_ENVIRONMENT
	blend_distance = 0.2
	update_mode = UPDATE_ONCE
	cull_mask = 0xFFFFF & ~(LAYER | INSIDE)
	reflection_mask = LAYER


## Put a model on the layer that uses this picture.
static func adopt(root: Node3D, layer := LAYER) -> void:
	for node in root.find_children("*", "MeshInstance3D", true, false):
		node.layers = layer


## Call each frame. `light` is any measure of how bright the scene is.
func sync(light: float, cut := false) -> void:
	_rest = maxi(0, _rest - 1)
	var here := global_position
	var moved := here.distance_to(_at) > stride or global_basis.z.dot(_turn.z) < 0.995
	var lit := absf(light - _light) > 0.02 * maxf(light, 0.01)
	if not cut and (_rest > 0 or not (moved or lit)): return
	_at = here
	_turn = global_basis
	_light = light
	# Six faces, then the blurred copies.
	_rest = 9
	# Any change to a one-shot probe asks for a new picture.
	max_distance = 261.0 if max_distance == 260.0 else 260.0
