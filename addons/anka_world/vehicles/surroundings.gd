extends ReflectionProbe
## What a moving object's paint and glass mirror: the real street around it,
## photographed again as it goes. One face a frame, small, without shadows.
## Only what is on `LAYER` uses it, and nothing on `LAYER` is in the picture.
## A cabin goes on `INSIDE`: it lights itself, and is not in the picture either.

const LAYER := 1 << 9
const INSIDE := 1 << 1
## Vehicles of others, besides `LAYER`: whoever looks back over his own car's tail sees them, and still no picture for paint has them in it.
const OTHERS := 1 << 10
## What is too fine to be missed in paint, in place of layer 1: people, blades of grass, goods, litter, wires. Of nine million triangles round a street of Saigon they were a third. Cameras see all
## layers unless told otherwise. One with a `cull_mask` of its own has to name this one as well.
const SMALL := 1 << 11
## Only for paint: the light copy of whatever stands so near that the eye has a richer one. Cameras see twenty layers unless told otherwise, and this is the one past them.
const PAINT := 1 << 20
## Metres travelled, or share of light changed, before the picture is stale.
var stride := 1.2
var _at := Vector3.INF
var _turn := Basis()
var _light := 0.0
var _rest := 0
var _spots := PackedVector3Array()
var _keep := Vector3.INF
var _odd := false
# Six faces, then the blurred copies: whole with the eighth picture that the renderer draws with this place in view. One more, and one for a notice that comes a picture late.
const WHOLE := 10
var _left := WHOLE
var _hidden := true
var _asked := false
var _there: VisibleOnScreenNotifier3D


## False until the picture that was asked for last is there. A capture goes on drawing until then.
func whole() -> bool: return _left <= 0


func _enter_tree() -> void: RenderingServer.frame_post_draw.connect(_drew)


func _exit_tree() -> void: RenderingServer.frame_post_draw.disconnect(_drew)


# Before its first picture is whole a probe holds whatever lay in that piece of the card's memory, and paint would mirror that: cars glowed white over half a street. So until then nothing uses
# it, and paint mirrors the sky. Only what was really drawn counts, by any camera that has this place in view. Nothing goes on while it is hidden or behind everybody.
func _drew() -> void:
	if _left > 0 and _there and _there.is_on_screen(): _went_on()


func _went_on() -> void:
	_left -= 1
	if _left > 0 or not _hidden: return
	_hidden = false
	reflection_mask = LAYER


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
	cull_mask = (0xFFFFF | PAINT) & ~(LAYER | INSIDE | OTHERS | SMALL)
	reflection_mask = 0
	if _there == null:
		_there = VisibleOnScreenNotifier3D.new()
		add_child(_there)
	_there.aabb = AABB(-size * 0.5, size)


## One picture for all vehicles up to `reach` metres to each side, in place of one for a single car. It is taken over the roof of whoever stands nearest to the eye, for that one is looked at most:
## `offer` every whole vehicle each frame, then `about`. Farther out paint mirrors the sky alone, as it does without. Atum World counts one texture for 64 probes at the start of a program,
## 250 MB, so set `rendering/reflections/reflection_atlas/reflection_count` to 2 in project.godot.
func share(reach := 22.0, depth := 260.0, every := 1.2) -> void:
	setup(Vector3.ONE, Vector3.ZERO)
	top_level = true
	size = Vector3(reach * 2.0, 14.0, reach * 2.0)
	_there.aabb = AABB(-size * 0.5, size)
	origin_offset = Vector3.ZERO
	blend_distance = 5.0
	stride = every
	max_distance = depth


## The spot over the roof of a whole vehicle, in the world.
func offer(roof: Vector3) -> void: _spots.append(roof)


## Each frame after the last offer. `light` and `cut` as in sync().
func about(eye: Vector3, light: float, cut := false) -> void:
	var best := eye
	var least := INF
	for spot in _spots:
		# Whoever was nearest stays it until another is so by a metre and a half.
		var away := spot.distance_to(eye) - (1.5 if spot.distance_to(_keep) < 1.0 else 0.0)
		if away < least:
			least = away
			best = spot
	_spots.clear()
	_keep = best
	_renew(best, Basis(), light, cut)


## Put a model on the layer that uses this picture.
static func adopt(root: Node3D, layer := LAYER) -> void:
	for node in root.find_children("*", "MeshInstance3D", true, false):
		node.layers = layer


## Call each frame. `light` is any measure of how bright the scene is. `cut` after a leap in place or time: nothing of the old picture is mirrored any more.
func sync(light: float, cut := false) -> void: _renew(global_position, global_basis, light, cut)


func _renew(here: Vector3, turn: Basis, light: float, cut: bool) -> void:
	_rest = maxi(0, _rest - 1)
	var moved := here.distance_to(_at) > stride or turn.z.dot(_turn.z) < 0.995
	var lit := absf(light - _light) > 0.02 * maxf(light, 0.01)
	if not cut and (_rest > 0 or not (moved or lit)): return
	_at = here
	_turn = turn
	if top_level: position = here
	_light = light
	# Six faces, then the blurred copies.
	_rest = 9
	# One that is at work finishes first.
	_left = clampi(_left, 0, WHOLE) + WHOLE if _asked else WHOLE
	_asked = true
	if cut:
		_hidden = true
		reflection_mask = 0
	# Any change to a one-shot probe asks for a new picture.
	max_distance += -1.0 if _odd else 1.0
	_odd = not _odd
