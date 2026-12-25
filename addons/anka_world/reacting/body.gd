extends Node
# Somebody who can be hit: rocks, steps to catch the fall, falls, gets up the way they lie, limps, dies. Stands on a pinned copy of
# godot-active-ragdoll in `ragdoll/`. Nothing is random and nobody is hurt here: the game says who limps, who dies and who stays down.
#
#   var body := Body.new(who, skeleton, load(".../clips.res"))     who: a CharacterBody3D with the skeleton somewhere under it, facing +Z
#   who.add_child(body)
#   func _physics_process(dt): body.go(want, dt)                   want: metres a second. It walks, stumbles and plays the clips
#   body.hit(place, way, newton_seconds)                           a bullet 3 to 12, a punch 10 to 30, a shove 60 to 200
#   body.pain("Chest", 1.0)   body.limp = "HurtLeg"   body.fall()   body.die()
#
# Standing people cost an animation and no more: the body becomes physical when it is hit and goes back when it has calmed down.
const Ragdoll := preload("res://addons/anka_world/reacting/ragdoll/active_ragdoll.gd")
const Profile := preload("res://addons/anka_world/reacting/ragdoll/ragdoll_profile.gd")
const Flinch := preload("res://addons/anka_world/reacting/flinch.gd")
const Bears := preload("res://addons/anka_world/reacting/bears.gd")
const Blow := preload("res://addons/anka_world/blow.gd")
const HEAD := 0.75 # how firmly the head keeps its place over the chest, 0 to 1. ESTIMATE, by eye
const SLOPE := 0.15 # how much of a car's push goes up. ESTIMATE
const CALM := 2.0 # seconds after the last blow until the body is only drawn again. ESTIMATE

signal stumbled(way: Vector3)
signal fell
signal stood_up
signal died

enum {STANDS, LIES, RISES, DEAD}

static var _fitted := {} # library and skeleton's name -> the clips
var state := STANDS
var who: CharacterBody3D
var skeleton: Skeleton3D
var ragdoll: Ragdoll
var player := AnimationPlayer.new()
var flinch := Flinch.new()
var _shown := Flinch.Shown.new()
var drama := 1.0 # what a blow is multiplied by. 1 is physics, and no bullet pushes anybody over. Films take 5 and more
var bears: Object = Bears.new() # says what a wound does: bears.gd, or a game's own. null: nothing but the push
var limp := "" # clip to walk with instead of "Walk": "HurtLeg", "HurtBadly" (bent down over the leg), "HurtStomach"
var lie_for := 1.2 # seconds on the ground before somebody unhurt gets up. Below 0: only when `rise` is called
var writhes := false # moves about while lying. Made up, not recorded
var walk := 1.4
var layer := 1 << 9: # of the limbs while they are physical. What shoots, looks or falls on people must look there too
	set(to):
		layer = to
		if ragdoll: _set_layer()
var _own_layer := 1
var _hidden := false
var _step := Vector3.ZERO
var _calm := 0.0
var _lies := 0.0
var _clip := ""
var _going := Vector3.ZERO
var _rise_left := 0.0
var _rise_long := 1.0
var _from := Vector3.ZERO
var _to := Vector3.ZERO
var _quicker: Tween
var _roll := {} # get-up clip -> how the pelvis lies when it starts


# `radii`: metres of the capsules by bone, where the body is not of common build.
func _init(of: CharacterBody3D, on: Skeleton3D, clips: AnimationLibrary, radii := {}) -> void:
	who = of
	skeleton = on
	skeleton.motion_scale = skeleton.get_bone_global_rest(skeleton.find_bone("Hips")).origin.y
	player.add_animation_library("", fitted(clips, String(skeleton.name)))
	var profile := Profile.humanoid()
	for bone: String in radii: profile.bones[bone].radius = radii[bone]
	ragdoll = Ragdoll.create(skeleton, profile)
	_set_layer()
	ragdoll.collision_mask = 1
	ragdoll.wall_mask = 1
	ragdoll.lateral_steps = true
	# A first step starts 0.25 s after a push on average and 0.16 s at the earliest, as a study of a moved floor found.
	ragdoll.stumble_reflex = 0.2
	for body in ragdoll.bones.values() + [who]:
		body.set_meta("reacting", self)
		Blow.feel(body, self)
		if not body.has_meta("surface"): body.set_meta("surface", "cloth_body")
	skeleton.add_child(flinch)
	skeleton.move_child(flinch, 0)
	_shown.of = flinch
	skeleton.add_child(_shown) # behind all others
	for clip in ["HurtStomach", "HurtBadly"]: flinch.take(player, clip)
	# The neck holds the head, or a push from behind throws it back like a doll's.
	ragdoll.pin_override.Head = HEAD
	ragdoll.balance_lost.connect(func(): fall())
	ragdoll.settled.connect(func(): if writhes and state == LIES: ragdoll.writhe())
	for name in player.get_animation_list():
		if name.begins_with("Up"): _roll[name] = roll_of(Ragdoll.clip_pose(skeleton, player.get_animation(name), "Hips").basis)


func _ready() -> void:
	add_child(player)
	player.root_node = player.get_path_to(skeleton.get_parent())
	play("Idle", 0.0)
	player.advance(0.0)


func _set_layer() -> void:
	ragdoll.collision_layer = layer
	for limb: PhysicalBone3D in ragdoll.bones.values():
		if limb.collision_layer == 0: continue
		limb.collision_layer = layer
		limb.collision_mask = ragdoll.collision_mask | layer # each other


# The same clips for a skeleton of another name. Everybody shares them.
static func fitted(clips: AnimationLibrary, name: String) -> AnimationLibrary:
	var key := "%d %s" % [clips.get_instance_id(), name]
	if _fitted.has(key) and _fitted[key].get_ref(): return _fitted[key].get_ref()
	var out := AnimationLibrary.new()
	for clip in clips.get_animation_list():
		var a: Animation = clips.get_animation(clip)
		if a.get_track_count() and String(a.track_get_path(0)).get_slice(":", 0) != name:
			a = a.duplicate()
			for t in a.get_track_count(): a.track_set_path(t, NodePath(name + ":" + a.track_get_path(t).get_concatenated_subnames()))
		out.add_animation(clip, a)
	_fitted[key] = weakref(out)
	return out


# --- what happens to them

# As blow.gd says. What it does to somebody beyond a push, `bears` decides.
func struck(blow: Dictionary) -> Dictionary:
	var part := ""
	match blow.kind:
		"blast":
			part = "UpperChest"
			if state == DEAD or not bears: hit(blow.at, blow.way, blow.push)
		"car":
			# The front takes the whole body along, from the hips.
			part = "Hips"
			var fast: float = blow.push / maxf(mass(), 1.0)
			if state in [STANDS, RISES]: who.velocity = blow.way * fast
		_: part = hit(blow.at, blow.way, blow.push)
	if part and state != DEAD and bears: bears.felt(self, blow, part)
	if blow.kind == "blast" and state == STANDS and bears: hit(blow.at, blow.way, blow.push)
	return {"part": part} if part else {}


# The front of a car goes on pushing. A front is stiff and somebody is not, so each limb that lies in it goes as fast as the car, and a little up: it slopes.
func carried(way: Vector3, speed: float, box: Vector3, place: Transform3D) -> void:
	var to := place.affine_inverse()
	var room := AABB(-box * 0.5, box).grow(0.1)
	if state == RISES: fall()
	if state == STANDS:
		# On their feet they are shoved along, and nobody is driven through.
		var middle := who.global_position + Vector3.UP * (place.origin.y - who.global_position.y)
		if room.grow(0.2).has_point(to * middle):
			var dt := get_physics_process_delta_time()
			if who.move_and_collide(way * speed * dt):
				# Something is behind them: out to the nearer side, or down.
				var side := way.cross(Vector3.UP).normalized()
				if side.dot(middle - place.origin) < 0.0: side = -side
				if who.move_and_collide(side * maxf(speed, 1.0) * 2.0 * dt): fall()
		return
	if not ragdoll.is_running(): return
	for limb: PhysicalBone3D in ragdoll.bones.values():
		var lacks := speed - limb.linear_velocity.dot(way)
		if lacks > 0.0 and room.has_point(to * limb.global_position): limb.linear_velocity += (way + Vector3.UP * SLOPE) * lacks


# A blow at a place in the world, going `way`, in newton seconds: mass times speed of what hits, and up to twice that if it bounces off.
# Says which part was hit.
func hit(at: Vector3, way: Vector3, impulse: float) -> String:
	if not (at.is_finite() and way.is_finite() and is_finite(impulse)) or way.is_zero_approx() or impulse <= 0.0: return ""
	var part := part_at(at, way)
	var by := way.normalized() * impulse * drama
	_calm = 0.0
	match state:
		LIES, DEAD: ragdoll.knock(part, by, "limp", Vector3.ZERO, at)
		RISES when by.slide(Vector3.UP).length() / mass() > ragdoll.stumble_min_speed: fall(by / drama, part) # on no feet yet, nothing to catch it with
		_:
			_wake()
			# What sends the whole body off is caught by steps or not at all. The rest only rocks what it hits.
			if by.slide(Vector3.UP).length() / mass() > ragdoll.stumble_min_speed:
				ragdoll.puppet_hit(part, by, 1.0, 0.6, 0.3, at)
				stumbled.emit(by)
			else: ragdoll.puppet_hit(part, by, 0.95, -1.0, 0.0, at)
	return part


# It hurts there: a hand goes to the belly, or they bend down over the leg, as somebody recorded did. `much`: 0 to 1.
func pain(part: String, much: float) -> void:
	if state == STANDS: flinch.go("HurtBadly" if part.ends_with("Leg") or part.ends_with("Foot") else "HurtStomach", clampf(much, 0.0, 1.0))


# Down they go. `by`: a push in newton seconds that takes them off their feet.
func fall(by := Vector3.ZERO, part := "Hips") -> void:
	if state in [LIES, DEAD]:
		_shift(by, part)
		return
	_down("fall", by, part)
	state = LIES
	_lies = 0.0
	fell.emit()


func die(by := Vector3.ZERO, part := "UpperChest") -> void:
	if state == DEAD:
		_shift(by, part)
		return
	if state == LIES:
		ragdoll.collapse()
		_shift(by, part)
	else: _down("die", by, part)
	state = DEAD
	ragdoll.writhe_time = 0.0
	died.emit()


# Whoever lies is moved by it.
func _shift(by: Vector3, part: String) -> void: if not by.is_zero_approx(): ragdoll.knock(part, by * drama, "limp")


func _down(how: String, by: Vector3, part: String) -> void:
	flinch.stop()
	_hide()
	_step = Vector3.ZERO
	_stop_rising()
	ragdoll.knock(part, by * drama, how, who.velocity)
	who.velocity = Vector3.ZERO


# Up, by the recording that starts most like they lie. False if they do not lie, have no such clip, or no room to stand.
func rise() -> bool:
	if state != LIES or _roll.is_empty(): return false
	var limb: PhysicalBone3D = ragdoll.bones.Hips
	var lies := roll_of((limb.global_transform * limb.body_offset.affine_inverse()).basis)
	var best := ""
	var off := INF
	for name: String in _roll:
		var d := absf(angle_difference(lies, _roll[name]))
		if d < off:
			off = d
			best = name
	var clip := player.get_animation(best)
	var to := ragdoll.get_up_transform(who, Ragdoll.clip_pose(skeleton, clip, "Hips"))
	var spot := _room(limb.global_position, to)
	if spot == Transform3D(): return false
	# In this tick the drawn body still counts from where the character was.
	_shown.stay(limb.global_transform * limb.body_offset.affine_inverse())
	# It starts where the recording fits the body, and comes to the place with room as they rise.
	_from = Vector3(to.origin.x, spot.origin.y, to.origin.z)
	_to = spot.origin
	who.global_transform = Transform3D(spot.basis, _from)
	who.velocity = Vector3.ZERO
	state = RISES
	_clip = best
	# The body first has to come to where the clip begins.
	player.speed_scale = 0.4
	player.play(best, 0.0)
	player.seek(0.0, true)
	_stop_rising()
	_quicker = create_tween()
	_quicker.tween_property(player, "speed_scale", 1.0, 0.5).set_ease(Tween.EASE_IN)
	_rise_left = clip.length + 0.35
	_rise_long = _rise_left
	ragdoll.get_up(_rise_left, 0.35)
	return true


# Where to stand up: as near as can be to where the recording wants it, on the ground they lie on, on their side of any wall, and with room
# for all of them. An empty Transform3D if there is none.
func _room(hips: Vector3, to: Transform3D) -> Transform3D:
	var space := who.get_world_3d().direct_space_state
	var turn := to.basis.scaled(who.scale)
	var ray := PhysicsRayQueryParameters3D.create(Vector3.ZERO, Vector3.ZERO, ragdoll.collision_mask, [who.get_rid()])
	var goal := Vector3(to.origin.x, hips.y, to.origin.z)
	var spots := [goal, hips]
	for share in [0.75, 0.5, 0.25]: spots.append(hips.lerp(goal, share))
	for far in [0.35, 0.7]: for i in 8: spots.append(hips + Vector3(far, 0, 0).rotated(Vector3.UP, TAU * i / 8.0))
	spots.sort_custom(func(a, b): return a.distance_squared_to(goal) < b.distance_squared_to(goal))
	for at: Vector3 in spots:
		var walled := false
		for high in [0.15, 0.8]:
			ray.from = hips + Vector3.UP * high
			ray.to = at + Vector3.UP * high
			if at != hips and space.intersect_ray(ray): walled = true
		if walled: continue
		ray.from = at + Vector3.UP * 0.45
		ray.to = at + Vector3.DOWN * 0.9 # who sits against a wall has the hips higher
		var under := space.intersect_ray(ray)
		if under.is_empty() or under.normal.y < 0.6: continue
		var spot := Transform3D(turn, under.position + Vector3.UP * 0.05)
		if _fits(space, spot): return spot
	return Transform3D()


func _fits(space: PhysicsDirectSpaceState3D, spot: Transform3D) -> bool:
	for id in who.get_shape_owners():
		if who.is_shape_owner_disabled(id): continue
		for n in who.shape_owner_get_shape_count(id):
			var query := PhysicsShapeQueryParameters3D.new()
			query.shape = who.shape_owner_get_shape(id, n)
			query.transform = spot * who.shape_owner_get_transform(id)
			query.collision_mask = who.collision_mask
			query.exclude = [who.get_rid()]
			if not space.intersect_shape(query, 1).is_empty(): return false
	return true


# Nothing of a rise goes on once it is over or broken off.
func _stop_rising() -> void:
	if _quicker: _quicker.kill()
	_quicker = null
	ragdoll.stop_rising()


# How a pelvis lies: 0 on its back, plus or minus PI on its front, between them on a side.
static func roll_of(pelvis: Basis) -> float:
	return atan2(pelvis.x.normalized().y, pelvis.z.normalized().y)


func mass() -> float:
	var out := 0.0
	for limb: PhysicalBone3D in ragdoll.bones.values(): out += limb.mass
	return out


# --- standing and walking

# Every physics tick, with the velocity the game wants. Moves the character.
func go(want: Vector3, dt: float) -> void:
	_calm += dt
	_shown.off = state != STANDS or ragdoll.stumbling()
	if state != STANDS:
		who.velocity = Vector3(0, who.velocity.y - 9.81 * dt if state == RISES and not who.is_on_floor() else 0.0, 0)
		if state == RISES:
			_rise_left -= dt
			var k := (1.0 - _rise_left / _rise_long) / 0.6
			if k < 1.0:
				who.velocity = Vector3.ZERO
				who.global_position = _from.lerp(_to, smoothstep(0.0, 1.0, k))
			else: who.move_and_slide()
			if _rise_left <= 0.0: _stand()
		elif state == LIES:
			_lies = _lies + dt if ragdoll.hips_speed() < 0.4 else 0.0
			if lie_for >= 0.0 and _lies > lie_for and not rise(): _lies = lie_for - 0.5 # no room yet
		return
	var flat := Vector3(who.velocity.x, 0, who.velocity.z)
	flat = flat.move_toward(Vector3(want.x, 0, want.z), 8.0 * dt)
	if ragdoll.stumbling(): flat = ragdoll.stumble_velocity()
	var down: float = 0.0 if who.is_on_floor() else who.velocity.y - 9.81 * dt
	# The hips were knocked off their place: step under them, or the feet stay and the body folds.
	_step = (_step + ragdoll.drift() * 18.0 * dt) * exp(-4.0 * dt) if ragdoll.is_puppet() and not ragdoll.stumbling() else _step * exp(-4.0 * dt)
	who.velocity = flat + _step + Vector3.UP * down
	who.move_and_slide()
	_going = flat + _step
	who.velocity -= _step
	if want.length() > 0.1 and not ragdoll.stumbling():
		who.rotation.y = lerp_angle(who.rotation.y, atan2(want.x, want.z), 1.0 - exp(-10.0 * dt))
	_walk()
	if ragdoll.is_puppet() and _calm > CALM and not ragdoll.stumbling() and ragdoll.drift().length() < 0.03: _rest(dt)


func _walk() -> void:
	var speed := _going.length()
	if speed < 0.15 or ragdoll.side_stepping() or ragdoll.wall_bracing() and speed < 0.75:
		play("Idle")
		player.speed_scale = 1.0
		return
	var clip := limp if limp and player.has_animation(limp) else "Run" if speed > 2.2 else "Walk"
	play(clip)
	var ahead := _going.dot(who.global_basis.z) >= -0.05
	player.speed_scale = clampf(speed / maxf(player.get_animation(clip).get_meta("speed", 1.4), 0.1), 0.4, 2.0) * (1.0 if ahead else -1.0)


func play(clip: String, blend := 0.25) -> void:
	if _clip == clip: return
	_clip = clip
	player.play(clip, blend)


func _wake() -> void:
	ragdoll.simulator.influence = 1.0
	if ragdoll.is_puppet(): return
	ragdoll.puppet(true)
	_hide()


# The limbs are there now and take what comes. The character itself is nobody's target.
func _hide() -> void:
	if not _hidden: _own_layer = who.collision_layer
	_hidden = true
	who.collision_layer = 0


# Its own layer again, or the one that the game has given it meanwhile.
func _unhide() -> void:
	if _hidden and who.collision_layer == 0: who.collision_layer = _own_layer
	_hidden = false


# Fades from the physical body into the drawn one, which stands in the same pose.
func _rest(dt: float) -> void:
	ragdoll.simulator.influence -= dt * 4.0
	if ragdoll.simulator.influence > 0.0: return
	ragdoll.puppet(false)
	_unhide()


func _stand() -> void:
	state = STANDS
	_calm = 0.0
	_stop_rising()
	player.speed_scale = 1.0
	play("Idle", 0.4)
	stood_up.emit()


# Back on the feet at once, as after a load.
func reset() -> void:
	ragdoll.stop()
	_stop_rising()
	player.speed_scale = 1.0
	flinch.stop()
	_unhide()
	who.velocity = Vector3.ZERO
	_step = Vector3.ZERO
	state = STANDS
	_clip = ""
	limp = ""
	if bears: bears.new_life()
	play("Idle", 0.0)


# --- which part

# The limb that a line through `at` along `way` meets first, or passes nearest to.
func part_at(at: Vector3, way: Vector3) -> String:
	way = way.normalized()
	var from := at - way * 0.6
	var best := "UpperChest"
	var score := INF
	for bone: String in ragdoll.bones:
		var limb: PhysicalBone3D = ragdoll.bones[bone]
		var place := limb.global_transform
		if not ragdoll.is_running(): place = skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone(bone)) * limb.body_offset
		var half: Vector3 = place.basis.z.normalized() * float(limb.get_meta("ragdoll_length")) * 0.5
		var near := Geometry3D.get_closest_points_between_segments(from, from + way * 1.6, place.origin - half, place.origin + half)
		var past: float = maxf(near[0].distance_to(near[1]) - float(limb.get_meta("ragdoll_radius")), 0.0)
		# Any that is met comes before one that is missed.
		var here := from.distance_to(near[0]) + past * 100.0
		if here < score:
			score = here
			best = bone
	return best
